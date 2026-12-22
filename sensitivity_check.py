import json
import sys
from pathlib import Path
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, roc_auc_score

BASE_DIR = Path(r"C:\Users\Mo\.gemini\antigravity\scratch\rapid-resist-paper")
sys.path.insert(0, str(BASE_DIR))
import rapid_resist_sim as sim


def eval_scenario(name, noise_mult=1.0, overlap_shift=0.0, sd_mult=1.0, seed=42):
    rng = np.random.default_rng(seed)
    n_runs, n_reps, duration = 834, 6, 120
    t = np.arange(0, duration + 1, dtype=float)
    n_res = int(round(n_runs * 0.40))
    run_labels = np.array([1] * n_res + [0] * (n_runs - n_res))
    rng.shuffle(run_labels)

    ctrl = np.zeros((n_runs, len(t)))
    treated = np.zeros((n_runs * n_reps, len(t)))
    labels = np.zeros(n_runs * n_reps, dtype=int)
    groups = np.zeros(n_runs * n_reps, dtype=int)
    temps = np.zeros(n_runs * n_reps, dtype=float)

    idx = 0
    for r in range(n_runs):
        y = run_labels[r]
        run_temp = rng.normal(37.0, 0.35)
        temp_drift = 0.00012 * (run_temp - 37.0) * t
        od0 = rng.normal(0.045, 0.004)
        vit = rng.normal(1.0, 0.10)
        blank_n = rng.normal(0.0, 0.0025 * noise_mult, size=len(t))

        K_c = np.clip(rng.normal(0.68, 0.08 * sd_mult) * vit, 0.42, 0.95)
        mu_c = np.clip(rng.normal(0.036, 0.005 * sd_mult), 0.020, 0.055)
        tmid_c = rng.normal(96.0, 9.0 * sd_mult)
        cc = od0 + (K_c - od0) / (1.0 + np.exp(-mu_c * (t - tmid_c)))
        cc = cc - (cc[0] - od0)
        ctrl[r] = np.clip(
            cc * (1.0 + rng.normal(0.0, 0.015 * noise_mult, size=len(t)))
            + rng.normal(0.0, 0.004 * noise_mult, size=len(t))
            + temp_drift - blank_n,
            0.0, None,
        )

        if y == 1:
            K_run = np.clip(rng.normal(0.47 - overlap_shift, 0.13 * sd_mult) * vit, 0.12, 0.85)
            mu_run = np.clip(rng.normal(0.031, 0.007 * sd_mult), 0.012, 0.052)
            tmid_run = rng.normal(100.0, 14.0 * sd_mult)
        else:
            K_run = np.clip(rng.normal(0.095 + overlap_shift * 0.25, 0.026 * sd_mult) * vit, 0.052, 0.25)
            mu_run = np.clip(rng.normal(0.045, 0.012 * sd_mult), 0.018, 0.080)
            tmid_run = rng.normal(42.0, 12.0 * sd_mult)

        for _ in range(n_reps):
            K_rep = np.clip(K_run + rng.normal(0.0, (0.018 if y == 1 else 0.007) * sd_mult), 0.048, 0.90)
            mu_rep = np.clip(mu_run + rng.normal(0.0, 0.0025 * sd_mult), 0.008, 0.085)
            tmid_rep = tmid_run + rng.normal(0.0, 4.0 * sd_mult)
            cr = od0 + (K_rep - od0) / (1.0 + np.exp(-mu_rep * (t - tmid_rep)))
            cr = cr - (cr[0] - od0)
            treated[idx] = np.clip(
                cr * (1.0 + rng.normal(0.0, 0.018 * noise_mult, size=len(t)))
                + rng.normal(0.0, 0.005 * noise_mult, size=len(t))
                + temp_drift - blank_n,
                0.0, None,
            )
            labels[idx] = y
            groups[idx] = r
            temps[idx] = run_temp + rng.normal(0.0, 0.08)
            idx += 1

    tr_r, te_r = train_test_split(np.arange(n_runs), test_size=0.20, stratify=run_labels, random_state=seed)
    tr_m, te_m = np.isin(groups, tr_r), np.isin(groups, te_r)
    X = sim.extract_features(t, ctrl, treated, groups, temps, window_min=60)
    rf = RandomForestClassifier(n_estimators=100, max_depth=6, min_samples_leaf=1, random_state=seed).fit(X[tr_m], labels[tr_m])
    lr = make_pipeline(StandardScaler(), LogisticRegression(C=1.0, max_iter=1000, random_state=seed)).fit(X[tr_m], labels[tr_m])

    out = {"scenario": name}
    for mname, clf in [("RF", rf), ("LR", lr)]:
        yp = clf.predict(X[te_m])
        yprob = clf.predict_proba(X[te_m])[:, 1]
        rl = sim.run_level_metrics(labels[te_m], yp, yprob, groups[te_m], n_boot=500, seed=seed)
        out[mname] = {
            "tube_acc": round(float(accuracy_score(labels[te_m], yp) * 100), 1),
            "run_acc": round(float(rl["accuracy"] * 100), 1),
            "run_auc": round(float(rl["auc"]), 3),
        }
    return out


if __name__ == "__main__":
    scenarios = [
        eval_scenario("Baseline (Table III)", noise_mult=1.0, overlap_shift=0.0, sd_mult=1.0),
        eval_scenario("2x Sensor Noise", noise_mult=2.0, overlap_shift=0.0, sd_mult=1.0),
        eval_scenario("Higher Biological Variance (+30% SD)", noise_mult=1.0, overlap_shift=0.0, sd_mult=1.3),
        eval_scenario("Closer Class Overlap (Harder Regime)", noise_mult=1.5, overlap_shift=0.08, sd_mult=1.2),
    ]
    print(json.dumps(scenarios, indent=2))
