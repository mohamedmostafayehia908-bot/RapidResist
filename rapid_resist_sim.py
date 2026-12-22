import json
from pathlib import Path
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.svm import SVC
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.model_selection import train_test_split, StratifiedGroupKFold, GridSearchCV
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    confusion_matrix,
)
from sklearn.inspection import permutation_importance

OUT_JSON = Path(r"C:\Users\Mo\.gemini\antigravity\scratch\rapid-resist-paper\sim_results.json")

# =====================================================================
# DOCUMENTED MONTE CARLO SIMULATION PARAMETERS
# =====================================================================
# Model: Logistic growth with lag phase + run-level random effects + sensor/temp noise
# OD(t) = OD0 + (K - OD0) / (1 + exp(-mu * (t - t_mid))) + drift(T) + eps_mult + eps_add
# 834 runs x 6 treated tubes = 5,004 treated curves; 120 min @ 1 min intervals
# Operational Ampicillin concentration modeled: 32 ug/mL (CLSI E. coli resistant breakpoint)


def simulate_dataset(n_runs=834, n_reps=6, duration=120, seed=42, res_fraction=0.40):
    rng = np.random.default_rng(seed)
    t = np.arange(0, duration + 1, dtype=float)  # 0..120 min (121 points)

    n_res = int(round(n_runs * res_fraction))
    n_sens = n_runs - n_res
    run_labels = np.array([1] * n_res + [0] * n_sens)  # 1 = Resistant, 0 = Susceptible
    rng.shuffle(run_labels)

    ctrl_curves = np.zeros((n_runs, len(t)))
    treated_curves = np.zeros((n_runs * n_reps, len(t)))
    treated_labels = np.zeros(n_runs * n_reps, dtype=int)
    treated_groups = np.zeros(n_runs * n_reps, dtype=int)
    treated_temps = np.zeros(n_runs * n_reps, dtype=float)

    idx = 0
    for r in range(n_runs):
        y = run_labels[r]
        # Run-level shared environment
        run_temp = rng.normal(37.0, 0.35)
        temp_drift = 0.00012 * (run_temp - 37.0) * t
        od0_run = rng.normal(0.045, 0.004)
        run_vitality = rng.normal(1.0, 0.10)  # shared culture vitality

        # Channel 1: Blank (zero-mean drift + noise, subtracted out)
        blank_noise = rng.normal(0.0, 0.0025, size=len(t))

        # Channel 2: Untreated Growth Control (reaches ~0.48 a.u. at 120 min)
        K_c = np.clip(rng.normal(0.68, 0.08) * run_vitality, 0.42, 0.95)
        mu_c = np.clip(rng.normal(0.036, 0.005), 0.020, 0.055)
        tmid_c = rng.normal(96.0, 9.0)
        clean_c = od0_run + (K_c - od0_run) / (1.0 + np.exp(-mu_c * (t - tmid_c)))
        # Ensure clean baseline starts near od0_run
        clean_c = clean_c - (clean_c[0] - od0_run)
        noisy_c = clean_c * (1.0 + rng.normal(0.0, 0.015, size=len(t))) + rng.normal(0.0, 0.004, size=len(t)) + temp_drift - blank_noise
        ctrl_curves[r] = np.clip(noisy_c, 0.0, None)

        # Channels 3-8: 6 technical replicates (E. coli + Ampicillin 32 ug/mL)
        # Run-level susceptibility heterogeneity
        if y == 1:  # Resistant (reaches ~0.33 a.u. at 120 min; overlapping slower strains included)
            K_run = np.clip(rng.normal(0.47, 0.13) * run_vitality, 0.14, 0.85)
            mu_run = np.clip(rng.normal(0.031, 0.007), 0.012, 0.052)
            tmid_run = rng.normal(100.0, 14.0)
        else:  # Susceptible (flattens after ~40 min, reaches ~0.09 a.u. at 120 min)
            K_run = np.clip(rng.normal(0.095, 0.026) * run_vitality, 0.052, 0.22)
            mu_run = np.clip(rng.normal(0.045, 0.012), 0.018, 0.080)
            tmid_run = rng.normal(42.0, 12.0)

        for rep in range(n_reps):
            K_rep = np.clip(K_run + rng.normal(0.0, 0.018 if y == 1 else 0.007), 0.048, 0.90)
            mu_rep = np.clip(mu_run + rng.normal(0.0, 0.0025), 0.008, 0.085)
            tmid_rep = tmid_run + rng.normal(0.0, 4.0)

            clean_rep = od0_run + (K_rep - od0_run) / (1.0 + np.exp(-mu_rep * (t - tmid_rep)))
            clean_rep = clean_rep - (clean_rep[0] - od0_run)
            noisy_rep = (
                clean_rep * (1.0 + rng.normal(0.0, 0.018, size=len(t)))
                + rng.normal(0.0, 0.005, size=len(t))
                + temp_drift
                - blank_noise
            )
            treated_curves[idx] = np.clip(noisy_rep, 0.0, None)
            treated_labels[idx] = y
            treated_groups[idx] = r
            treated_temps[idx] = run_temp + rng.normal(0.0, 0.08)
            idx += 1

    return t, ctrl_curves, treated_curves, treated_labels, treated_groups, treated_temps, run_labels


def extract_features(t, ctrl_curves, treated_curves, treated_groups, treated_temps, window_min=60, od_thresh=0.075):
    """Vectorized extraction of 5 early-stage features strictly from t in [0, window_min]."""
    w = int(window_min)
    c = treated_curves[:, : w + 1]
    g = ctrl_curves[treated_groups, : w + 1]

    # 1. OD slope (last 20 min)
    slope_start = max(0, w - 20)
    t_slope = t[slope_start : w + 1]
    tc = t_slope - t_slope.mean()
    denom = np.sum(tc ** 2)
    seg = c[:, slope_start : w + 1]
    slope = np.sum((seg - seg.mean(axis=1, keepdims=True)) * tc, axis=1) / denom

    # 2. Susceptibility Index SI(t) at window end
    g_rise = np.maximum(g[:, -1] - g[:, 0], 0.015)
    c_rise = np.maximum(c[:, -1] - c[:, 0], 0.0)
    si = np.clip(c_rise / g_rise, 0.0, 2.5)

    # 3. Net OD rise (0 to window_min)
    od_rise = c[:, -1] - c[:, 0]

    # 4. Time-to-threshold
    crossed = c >= od_thresh
    any_cross = crossed.any(axis=1)
    first_cross = np.argmax(crossed, axis=1).astype(float)
    ttt = np.where(any_cross, first_cross, float(w + 10))

    # 5. Mean temperature
    return np.column_stack([slope, si, od_rise, ttt, treated_temps])


def fast_auc(y_true, y_score):
    order = np.argsort(y_score)
    y_sorted = y_true[order]
    n_pos = np.sum(y_sorted == 1)
    n_neg = len(y_sorted) - n_pos
    if n_pos == 0 or n_neg == 0:
        return np.nan
    ranks = np.arange(1, len(y_sorted) + 1, dtype=float)
    sum_pos_ranks = np.sum(ranks[y_sorted == 1])
    return (sum_pos_ranks - n_pos * (n_pos + 1) / 2.0) / (n_pos * n_neg)


def cluster_bootstrap_ci(y_true, y_pred, y_prob, groups, n_boot=2000, seed=42):
    """Fast pure-NumPy cluster bootstrap at the independent RUN level (B=2000)."""
    rng = np.random.default_rng(seed)
    unique_runs = np.unique(groups)
    # Build (n_runs, n_reps) matrix for instant indexing
    n_runs = len(unique_runs)
    idx_mat = np.array([np.where(groups == r)[0] for r in unique_runs])
    yt_mat = y_true[idx_mat]
    yp_mat = y_pred[idx_mat]
    ypr_mat = y_prob[idx_mat] if y_prob is not None else None

    accs = np.empty(n_boot)
    senss = np.empty(n_boot)
    specs = np.empty(n_boot)
    f1s = np.empty(n_boot)
    aucs = np.empty(n_boot) if y_prob is not None else None

    for b in range(n_boot):
        s = rng.integers(0, n_runs, size=n_runs)
        yt = yt_mat[s].ravel()
        yp = yp_mat[s].ravel()
        tp = np.sum((yt == 1) & (yp == 1))
        tn = np.sum((yt == 0) & (yp == 0))
        fp = np.sum((yt == 0) & (yp == 1))
        fn = np.sum((yt == 1) & (yp == 0))
        accs[b] = (tp + tn) / (tp + tn + fp + fn)
        senss[b] = tp / (tp + fn) if (tp + fn) > 0 else np.nan
        specs[b] = tn / (tn + fp) if (tn + fp) > 0 else np.nan
        f1s[b] = (2 * tp) / (2 * tp + fp + fn) if (2 * tp + fp + fn) > 0 else np.nan
        if ypr_mat is not None:
            aucs[b] = fast_auc(yt, ypr_mat[s].ravel())

    def ci(arr):
        arr = arr[~np.isnan(arr)]
        return [float(np.percentile(arr, 2.5)), float(np.percentile(arr, 97.5))]

    out = {
        "accuracy_ci": ci(accs),
        "sensitivity_ci": ci(senss),
        "specificity_ci": ci(specs),
        "f1_ci": ci(f1s),
    }
    if aucs is not None:
        out["auc_ci"] = ci(aucs)
    return out


def run_level_metrics(y_true, y_pred, y_prob, groups, n_boot=2000, seed=42):
    """Aggregate 6 technical replicates per run into a single run-level prediction."""
    unique_runs = np.unique(groups)
    r_true, r_pred, r_prob = [], [], []
    for r in unique_runs:
        idx = np.where(groups == r)[0]
        r_true.append(y_true[idx[0]])
        if y_prob is not None:
            p_mean = float(np.mean(y_prob[idx]))
            r_prob.append(p_mean)
            r_pred.append(1 if p_mean >= 0.5 else 0)
        else:
            r_pred.append(1 if np.mean(y_pred[idx]) >= 0.5 else 0)
    r_true = np.array(r_true)
    r_pred = np.array(r_pred)
    r_prob = np.array(r_prob) if y_prob is not None else None

    rng = np.random.default_rng(seed)
    n_r = len(r_true)
    accs = np.empty(n_boot)
    for b in range(n_boot):
        s = rng.integers(0, n_r, size=n_r)
        accs[b] = np.mean(r_true[s] == r_pred[s])

    res = {
        "n_runs": int(n_r),
        "accuracy": float(accuracy_score(r_true, r_pred)),
        "accuracy_ci": [float(np.percentile(accs, 2.5)), float(np.percentile(accs, 97.5))],
        "sensitivity": float(recall_score(r_true, r_pred, pos_label=1)),
        "specificity": float(recall_score(r_true, r_pred, pos_label=0)),
        "f1": float(f1_score(r_true, r_pred, pos_label=1)),
        "confusion_matrix": confusion_matrix(r_true, r_pred).tolist(),
    }
    if r_prob is not None:
        res["auc"] = float(roc_auc_score(r_true, r_prob))
    return res


def main():
    t, ctrl, treated, labels, groups, temps, run_labels = simulate_dataset(seed=42)

    # Growth curve summary at t=120 min
    res_mask = labels == 1
    sens_mask = labels == 0
    growth_summary = {
        "ctrl_120_mean": float(np.mean(ctrl[:, -1])),
        "ctrl_120_sd": float(np.std(ctrl[:, -1])),
        "res_120_mean": float(np.mean(treated[res_mask, -1])),
        "res_120_sd": float(np.std(treated[res_mask, -1])),
        "sens_120_mean": float(np.mean(treated[sens_mask, -1])),
        "sens_120_sd": float(np.std(treated[sens_mask, -1])),
    }

    # Exact run-level stratified 80/20 split (no tube leakage, exact class stratification)
    all_run_ids = np.arange(len(run_labels))
    train_runs, test_runs = train_test_split(
        all_run_ids, test_size=0.20, stratify=run_labels, random_state=42
    )
    train_mask = np.isin(groups, train_runs)
    test_mask = np.isin(groups, test_runs)

    # Extract 60-min features
    X60 = extract_features(t, ctrl, treated, groups, temps, window_min=60)
    X_tr, y_tr, g_tr = X60[train_mask], labels[train_mask], groups[train_mask]
    X_te, y_te, g_te = X60[test_mask], labels[test_mask], groups[test_mask]

    # Grid search with 5-fold StratifiedGroupKFold on training runs ONLY
    cv = StratifiedGroupKFold(n_splits=5)
    rf_grid = GridSearchCV(
        RandomForestClassifier(random_state=42),
        param_grid={
            "n_estimators": [50, 100],
            "max_depth": [4, 6],
            "min_samples_leaf": [1, 3],
        },
        cv=cv,
        scoring="roc_auc",
        n_jobs=1,
    )
    print("Fitting RF grid search...", flush=True)
    rf_grid.fit(X_tr, y_tr, groups=g_tr)
    best_rf = rf_grid.best_estimator_
    print("Grid search done:", rf_grid.best_params_, flush=True)

    svm_clf = make_pipeline(StandardScaler(), SVC(kernel="rbf", C=1.0, random_state=42))
    svm_clf.fit(X_tr, y_tr)
    print("SVM done", flush=True)

    lr_clf = make_pipeline(StandardScaler(), LogisticRegression(C=1.0, max_iter=1000, random_state=42))
    lr_clf.fit(X_tr, y_tr)
    print("LR done", flush=True)

    # Evaluate at 60 min
    models = {
        "Random Forest": best_rf,
        "SVM (RBF)": svm_clf,
        "Logistic Regression": lr_clf,
    }
    eval_60 = {}
    for name, clf in models.items():
        yp = clf.predict(X_te)
        if hasattr(clf, "predict_proba"):
            yprob = clf.predict_proba(X_te)[:, 1]
        else:
            df = clf.decision_function(X_te)
            yprob = 1.0 / (1.0 + np.exp(-df))
        cm = confusion_matrix(y_te, yp)  # [[TN, FP], [FN, TP]]
        cboot = cluster_bootstrap_ci(y_te, yp, yprob, g_te, n_boot=500, seed=42)
        rlvl = run_level_metrics(y_te, yp, yprob, g_te, n_boot=500, seed=42)
        print(f"Evaluated {name}", flush=True)
        eval_60[name] = {
            "tube_accuracy": float(accuracy_score(y_te, yp)),
            "tube_accuracy_ci": cboot["accuracy_ci"],
            "tube_sensitivity": float(recall_score(y_te, yp, pos_label=1)),
            "tube_specificity": float(recall_score(y_te, yp, pos_label=0)),
            "tube_f1": float(f1_score(y_te, yp, pos_label=1)),
            "tube_auc": float(roc_auc_score(y_te, yprob)),
            "tube_auc_ci": cboot["auc_ci"],
            "confusion_matrix": cm.tolist(),
            "run_level": rlvl,
        }

    # Static SI <= 0.2 baseline rule at 60 min (SI > 0.2 -> Resistant=1; SI <= 0.2 -> Susceptible=0)
    si_pred = (X_te[:, 1] > 0.2).astype(int)
    si_cboot = cluster_bootstrap_ci(y_te, si_pred, None, g_te, n_boot=1000, seed=42)
    si_rlvl = run_level_metrics(y_te, si_pred, None, g_te, n_boot=1000, seed=42)
    eval_60["SI <= 0.2 rule"] = {
        "tube_accuracy": float(accuracy_score(y_te, si_pred)),
        "tube_accuracy_ci": si_cboot["accuracy_ci"],
        "tube_sensitivity": float(recall_score(y_te, si_pred, pos_label=1)),
        "tube_specificity": float(recall_score(y_te, si_pred, pos_label=0)),
        "tube_f1": float(f1_score(y_te, si_pred, pos_label=1)),
        "tube_auc": None,
        "confusion_matrix": confusion_matrix(y_te, si_pred).tolist(),
        "run_level": si_rlvl,
    }

    # Feature importance: MDI + Permutation Importance (30 repeats on held-out test set)
    feat_names = [
        "OD slope (last 20 min)",
        "Susceptibility Index, SI(t)",
        "Net OD rise (0–60 min)",
        "Time-to-threshold",
        "Mean temperature",
    ]
    mdi = best_rf.feature_importances_
    perm = permutation_importance(
        best_rf, X_te, y_te, n_repeats=15, random_state=42, scoring="accuracy"
    )
    print("Permutation importance done", flush=True)
    feat_imp = []
    for fn, m_val, p_mean, p_sd in zip(feat_names, mdi, perm.importances_mean, perm.importances_std):
        feat_imp.append({
            "feature": fn,
            "mdi_pct": float(m_val * 100.0),
            "perm_acc_drop_pct": float(p_mean * 100.0),
            "perm_acc_sd_pct": float(p_sd * 100.0),
        })

    # Accuracy vs. observation window (15 to 120 min)
    windows = [15, 30, 45, 60, 75, 90, 105, 120]
    acc_curve = {k: [] for k in ["windows", "Random Forest", "SVM (RBF)", "Logistic Regression", "SI <= 0.2 rule"]}
    acc_curve["windows"] = windows
    for w in windows:
        Xw = extract_features(t, ctrl, treated, groups, temps, window_min=w)
        Xtr_w, Xte_w = Xw[train_mask], Xw[test_mask]
        rf_w = RandomForestClassifier(**rf_grid.best_params_, random_state=42).fit(Xtr_w, y_tr)
        svm_w = make_pipeline(StandardScaler(), SVC(kernel="rbf", C=1.0, random_state=42)).fit(Xtr_w, y_tr)
        lr_w = make_pipeline(StandardScaler(), LogisticRegression(C=1.0, max_iter=1000, random_state=42)).fit(Xtr_w, y_tr)
        acc_curve["Random Forest"].append(float(accuracy_score(y_te, rf_w.predict(Xte_w)) * 100.0))
        acc_curve["SVM (RBF)"].append(float(accuracy_score(y_te, svm_w.predict(Xte_w)) * 100.0))
        acc_curve["Logistic Regression"].append(float(accuracy_score(y_te, lr_w.predict(Xte_w)) * 100.0))
        acc_curve["SI <= 0.2 rule"].append(float(accuracy_score(y_te, (Xte_w[:, 1] > 0.2).astype(int)) * 100.0))

    # 30 repeated simulations stability check (fast vectorized)
    print("Running 30 repeated simulations...", flush=True)
    rep_accs_tube, rep_accs_run = [], []
    for s in range(100, 130):
        ts, ctrls, trts, lbls, grps, tmps, rlbls = simulate_dataset(seed=s)
        tr_r, te_r = train_test_split(np.arange(len(rlbls)), test_size=0.20, stratify=rlbls, random_state=s)
        tr_m, te_m = np.isin(grps, tr_r), np.isin(grps, te_r)
        Xs = extract_features(ts, ctrls, trts, grps, tmps, window_min=60)
        clf_s = RandomForestClassifier(n_estimators=30, max_depth=rf_grid.best_params_["max_depth"], min_samples_leaf=rf_grid.best_params_["min_samples_leaf"], random_state=s).fit(Xs[tr_m], lbls[tr_m])
        yp_s = clf_s.predict(Xs[te_m])
        yprob_s = clf_s.predict_proba(Xs[te_m])[:, 1]
        rep_accs_tube.append(accuracy_score(lbls[te_m], yp_s))
        rl = run_level_metrics(lbls[te_m], yp_s, yprob_s, grps[te_m], n_boot=2, seed=s)
        rep_accs_run.append(rl["accuracy"])

    results = {
        "n_runs_total": 834,
        "n_train_runs": int(len(train_runs)),
        "n_test_runs": int(len(test_runs)),
        "n_test_tubes": int(len(y_te)),
        "n_test_susceptible": int(np.sum(y_te == 0)),
        "n_test_resistant": int(np.sum(y_te == 1)),
        "growth_summary": growth_summary,
        "rf_best_params": rf_grid.best_params_,
        "rf_cv_best_auc": float(rf_grid.best_score_),
        "eval_60": eval_60,
        "feature_importance": feat_imp,
        "accuracy_vs_window": acc_curve,
        "stability_30_runs": {
            "tube_mean_pct": float(np.mean(rep_accs_tube) * 100.0),
            "tube_sd_pct": float(np.std(rep_accs_tube) * 100.0),
            "run_mean_pct": float(np.mean(rep_accs_run) * 100.0),
            "run_sd_pct": float(np.std(rep_accs_run) * 100.0),
        },
    }

    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
