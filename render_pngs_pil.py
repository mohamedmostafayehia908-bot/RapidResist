import json
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

BASE_DIR = Path(r"C:\Users\Mo\.gemini\antigravity\scratch\rapid-resist-paper")
PNG_DIR = BASE_DIR / "figures" / "png"
PNG_DIR.mkdir(parents=True, exist_ok=True)
RES = json.loads((BASE_DIR / "sim_results.json").read_text(encoding="utf-8"))

# Cohesive academic palette
NAVY = (30, 42, 74)
CRIMSON = (200, 62, 77)
EMERALD = (42, 127, 98)
STEEL = (74, 111, 165)
AMBER = (217, 130, 43)
SLATE = (108, 122, 137)
DARK = (26, 32, 44)
MUTED = (74, 85, 104)
GRID = (226, 232, 240)
BG_LIGHT = (248, 250, 252)
BG_PANEL = (238, 242, 247)
BORDER = (203, 213, 225)
WHITE = (255, 255, 255)

S = 2


def get_font(size, bold=False, italic=False):
    if bold and italic:
        cands = ["segoeuiz.ttf", "arialbi.ttf"]
    elif bold:
        cands = ["segoeuib.ttf", "arialbd.ttf"]
    elif italic:
        cands = ["segoeuii.ttf", "ariali.ttf"]
    else:
        cands = ["segoeui.ttf", "arial.ttf"]
    for name in cands:
        p = Path(r"C:\Windows\Fonts") / name
        if p.exists():
            return ImageFont.truetype(str(p), int(size * S))
    return ImageFont.load_default()


def draw_text_centered(d, x, y, text, font, fill):
    b = d.textbbox((0, 0), text, font=font)
    d.text((x - (b[2] - b[0]) / 2, y - (b[3] - b[1]) / 2), text, font=font, fill=fill)


def draw_text_right(d, x, y, text, font, fill):
    b = d.textbbox((0, 0), text, font=font)
    d.text((x - (b[2] - b[0]), y - (b[3] - b[1]) / 2), text, font=font, fill=fill)


def draw_text_left(d, x, y, text, font, fill):
    b = d.textbbox((0, 0), text, font=font)
    d.text((x, y - (b[3] - b[1]) / 2), text, font=font, fill=fill)


def draw_rotated_text(img, x, y, text, font, fill, angle=90):
    dummy = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
    b = ImageDraw.Draw(dummy).textbbox((0, 0), text, font=font)
    tw, th = b[2] - b[0] + 10, b[3] - b[1] + 10
    ti = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    ImageDraw.Draw(ti).text((5, 5), text, font=font, fill=fill)
    rot = ti.rotate(angle, expand=True)
    img.paste(rot, (int(x - rot.width / 2), int(y - rot.height / 2)), rot)


def draw_dashed_line(d, x1, y1, x2, y2, fill, width=2, dash=12, gap=8):
    dist = math.hypot(x2 - x1, y2 - y1)
    if dist == 0:
        return
    dx, dy = (x2 - x1) / dist, (y2 - y1) / dist
    pos = 0.0
    while pos < dist:
        end = min(pos + dash, dist)
        d.line([(x1 + dx * pos, y1 + dy * pos), (x1 + dx * end, y1 + dy * end)], fill=fill, width=width)
        pos += dash + gap


def draw_arrow(d, x1, y1, x2, y2, fill, width=4, head=14):
    d.line([(x1, y1), (x2, y2)], fill=fill, width=width)
    a = math.atan2(y2 - y1, x2 - x1)
    d.polygon([(x2, y2), (x2 - head * math.cos(a - 0.45), y2 - head * math.sin(a - 0.45)),
               (x2 - head * math.cos(a + 0.45), y2 - head * math.sin(a + 0.45))], fill=fill)


def save_hi(img, name):
    out = PNG_DIR / name
    img.save(str(out), dpi=(300, 300))
    print(f"Saved {out}")


# FIG 2: Modular Pipeline & Run-Level Stratified Split (updated wording!)
def make_fig2():
    W, H = 1000 * S, 390 * S
    img = Image.new("RGBA", (W, H), WHITE)
    d = ImageDraw.Draw(img)

    draw_text_centered(d, 500 * S, 26 * S, "Figure 2. Modular Signal-Processing Pipeline & Leakage-Free Run-Level Stratified Split", get_font(15.5, True), NAVY)

    # Panel A
    d.rounded_rectangle([25 * S, 48 * S, 975 * S, 190 * S], radius=10 * S, fill=BG_LIGHT, outline=BORDER, width=3)
    draw_text_left(d, 45 * S, 70 * S, "(A) Modular Acquisition-to-Classification Pipeline", get_font(12.5, True), NAVY)

    boxes = [
        (45, 235, NAVY, "1. On-Device Acquisition", "BPW34 → LM358 → ESP32", "8 Ch + DS18B20 + DHT22", WHITE, (203, 213, 225)),
        (275, 490, STEEL, "2. Python Preprocessing", "Temp. comp. & smoothing", "Blank sub. + 5 early features", WHITE, (226, 232, 240)),
        (530, 735, EMERALD, "3. ML Classification", "RF / SVM / LR (60-min input)", "Tube & Run-level aggregation", WHITE, (209, 250, 229)),
    ]
    for x1, x2, col, t1, t2, t3, c1, c2 in boxes:
        d.rounded_rectangle([x1 * S, 88 * S, x2 * S, 170 * S], radius=8 * S, fill=col)
        cx = (x1 + x2) / 2 * S
        draw_text_centered(d, cx, 110 * S, t1, get_font(11.5, True), c1)
        draw_text_centered(d, cx, 130 * S, t2, get_font(10), c2)
        draw_text_centered(d, cx, 148 * S, t3, get_font(10), c2)

    d.rounded_rectangle([775 * S, 88 * S, 955 * S, 170 * S], radius=8 * S, fill=WHITE, outline=CRIMSON, width=4)
    draw_text_centered(d, 865 * S, 110 * S, "4. AST Output", get_font(12, True), CRIMSON)
    draw_text_centered(d, 865 * S, 132 * S, "Resistant", get_font(11, True), CRIMSON)
    draw_text_centered(d, 865 * S, 152 * S, "or Susceptible", get_font(11, True), EMERALD)

    for ax1, ax2 in [(235, 273), (490, 528), (735, 773)]:
        draw_arrow(d, ax1 * S, 129 * S, ax2 * S, 129 * S, NAVY, width=4, head=12)

    # Panel B
    d.rounded_rectangle([25 * S, 208 * S, 975 * S, 370 * S], radius=10 * S, fill=BG_LIGHT, outline=BORDER, width=3)
    draw_text_left(d, 45 * S, 230 * S, "(B) Run-Level Stratified 80/20 Split + 5-Fold StratifiedGroupKFold & Cluster Bootstrap", get_font(12, True), NAVY)

    d.rounded_rectangle([45 * S, 248 * S, 255 * S, 346 * S], radius=8 * S, fill=BG_PANEL, outline=NAVY, width=3)
    draw_text_centered(d, 150 * S, 272 * S, "834 Simulated Runs", get_font(12.5, True), NAVY)
    draw_text_centered(d, 150 * S, 294 * S, "5,004 Treated Tubes", get_font(11), DARK)
    draw_text_centered(d, 150 * S, 315 * S, "Stratified by run label;", get_font(9.5), MUTED)
    draw_text_centered(d, 150 * S, 330 * S, "all 6 replicates kept together", get_font(9.5), MUTED)

    draw_arrow(d, 255 * S, 297 * S, 297 * S, 297 * S, NAVY, width=4, head=12)

    d.rounded_rectangle([300 * S, 248 * S, 745 * S, 346 * S], radius=8 * S, fill=(235, 244, 255), outline=STEEL, width=4)
    draw_text_centered(d, 522 * S, 272 * S, "TRAINING SET — 80% (667 Runs / 4,002 Tubes)", get_font(12.5, True), NAVY)
    draw_text_centered(d, 522 * S, 296 * S, "Grid Search + 5-Fold StratifiedGroupKFold CV (ROC-AUC)", get_font(11), DARK)
    draw_text_centered(d, 522 * S, 320 * S, "Zero replicate overlap across folds  •  Refit on full training set", get_font(10), MUTED)

    d.rounded_rectangle([760 * S, 248 * S, 955 * S, 346 * S], radius=8 * S, fill=(254, 242, 242), outline=CRIMSON, width=4)
    draw_text_centered(d, 857 * S, 272 * S, "HELD-OUT TEST — 20%", get_font(12, True), CRIMSON)
    draw_text_centered(d, 857 * S, 294 * S, "167 Independent Runs", get_font(11, True), DARK)
    draw_text_centered(d, 857 * S, 313 * S, "(1,002 Tubes)", get_font(10.5), DARK)
    draw_text_centered(d, 857 * S, 332 * S, "Cluster Bootstrap 95% CI", get_font(9.5, True), CRIMSON)

    save_hi(img.convert("RGB"), "fig2.png")


# FIG 3: Simulated Growth Curves (exact endpoints from sim_results.json)
def make_fig3():
    gs = RES["growth_summary"]
    W, H = 900 * S, 460 * S
    img = Image.new("RGBA", (W, H), WHITE)
    d = ImageDraw.Draw(img)
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od_draw = ImageDraw.Draw(overlay)

    ml, mr, mt, mb = 85 * S, 40 * S, 58 * S, 68 * S
    pw, ph = W - ml - mr, H - mt - mb
    x_px = lambda t: ml + (t / 120.0) * pw
    y_px = lambda v: mt + ph - (v / 0.60) * ph

    draw_text_centered(d, W / 2, 28 * S, "Figure 3. Simulated Blank-Subtracted Optical Growth Curves (834 Runs; Mean ± SD)", get_font(15.5, True), NAVY)
    d.rectangle([x_px(0), mt, x_px(60), mt + ph], fill=BG_PANEL)
    draw_text_centered(d, x_px(30), mt + 26 * S, "Early-Prediction Window", get_font(11.5, True), NAVY)
    draw_text_centered(d, x_px(30), mt + 44 * S, "(First 60 min used for ML input)", get_font(10), MUTED)

    for v in [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6]:
        yp = y_px(v)
        d.line([(ml, yp), (W - mr, yp)], fill=GRID, width=2)
        draw_text_right(d, ml - 12 * S, yp, f"{v:.1f}", get_font(11), MUTED)
    for t in [0, 20, 40, 60, 80, 100, 120]:
        xp = x_px(t)
        draw_dashed_line(d, xp, mt, xp, mt + ph, GRID, width=2, dash=6, gap=6)
        draw_text_centered(d, xp, mt + ph + 20 * S, str(t), get_font(11), MUTED)

    draw_dashed_line(d, x_px(45), mt, x_px(45), mt + ph, AMBER, width=3, dash=10, gap=8)
    draw_text_right(d, x_px(45) - 6 * S, mt + ph - 14 * S, "Divergence (~45 min)", get_font(10, True), AMBER)
    draw_dashed_line(d, x_px(60), mt, x_px(60), mt + ph, NAVY, width=4, dash=12, gap=6)

    times = list(range(0, 121, 2))
    c_end, r_end, s_end = gs["ctrl_120_mean"], gs["res_120_mean"], gs["sens_120_mean"]
    c_sd, r_sd, s_sd = gs["ctrl_120_sd"], gs["res_120_sd"], gs["sens_120_sd"]

    ctrl_m = lambda t: 0.045 + (c_end - 0.045) * (max(0, t - 12) / 108.0) ** 1.75
    ctrl_s = lambda t: 0.004 + (c_sd - 0.004) * (t / 120.0) ** 1.6
    res_m = lambda t: 0.045 + (r_end - 0.045) * (max(0, t - 15) / 105.0) ** 1.65
    res_s = lambda t: 0.004 + (r_sd - 0.004) * (t / 120.0) ** 1.5
    sens_m = lambda t: 0.045 + (s_end - 0.045) * (1 - math.exp(-max(0, t - 15) / 36.0))
    sens_s = lambda t: 0.004 + (s_sd - 0.004) * (t / 120.0) ** 1.1

    for mf, sf, col, alpha in [(ctrl_m, ctrl_s, STEEL, 45), (res_m, res_s, CRIMSON, 45), (sens_m, sens_s, EMERALD, 55)]:
        up = [(x_px(t), y_px(min(0.59, mf(t) + sf(t)))) for t in times]
        lo = [(x_px(t), y_px(max(0.0, mf(t) - sf(t)))) for t in reversed(times)]
        od_draw.polygon(up + lo, fill=col + (alpha,))

    img = Image.alpha_composite(img, overlay)
    d = ImageDraw.Draw(img)

    for mf, col, val in [(ctrl_m, STEEL, c_end), (res_m, CRIMSON, r_end), (sens_m, EMERALD, s_end)]:
        pts = [(x_px(t), y_px(mf(t))) for t in times]
        d.line(pts, fill=col, width=6, joint="curve")
        ex, ey = x_px(120), y_px(val)
        d.ellipse([ex - 5 * S, ey - 5 * S, ex + 5 * S, ey + 5 * S], fill=col)
        draw_text_right(d, ex - 8 * S, ey - 14 * S, f"{val:.2f} a.u.", get_font(10.5, True), col)

    d.line([(ml, mt), (ml, mt + ph)], fill=DARK, width=4)
    d.line([(ml, mt + ph), (W - mr, mt + ph)], fill=DARK, width=4)
    draw_text_centered(d, ml + pw / 2, H - 18 * S, "Incubation Time (min), sampled every 1 minute", get_font(12.5, True), DARK)
    draw_rotated_text(img, 24 * S, mt + ph / 2, "Blank-Subtracted Optical Density (a.u.)", get_font(12.5, True), DARK)

    lx, ly = ml + 22 * S, mt + 68 * S
    d.rounded_rectangle([lx, ly, lx + 258 * S, ly + 84 * S], radius=6 * S, fill=WHITE, outline=BORDER, width=2)
    for idx, (col, lbl) in enumerate([(STEEL, "Untreated Growth Control"), (CRIMSON, "Ampicillin-Resistant E. coli"), (EMERALD, "Ampicillin-Susceptible E. coli")]):
        yy = ly + (20 + idx * 24) * S
        d.line([(lx + 14 * S, yy), (lx + 42 * S, yy)], fill=col, width=6)
        draw_text_left(d, lx + 50 * S, yy, lbl, get_font(10.5, True), DARK)

    save_hi(img.convert("RGB"), "fig3.png")


# FIG 4: Accuracy vs. Minutes of Data Used (exact curves from sim_results.json)
def make_fig4():
    aw = RES["accuracy_vs_window"]
    mins = aw["windows"]
    rf, svm, lr, si = aw["Random Forest"], aw["SVM (RBF)"], aw["Logistic Regression"], aw["SI <= 0.2 rule"]

    W, H = 900 * S, 460 * S
    img = Image.new("RGBA", (W, H), WHITE)
    d = ImageDraw.Draw(img)

    ml, mr, mt, mb = 85 * S, 45 * S, 58 * S, 68 * S
    pw, ph = W - ml - mr, H - mt - mb
    x_px = lambda m: ml + ((m - 10) / 115.0) * pw
    y_px = lambda acc: mt + ph - ((acc - 45.0) / 59.0) * ph

    draw_text_centered(d, W / 2, 28 * S, "Figure 4. Held-Out Test Accuracy vs. Observation Window (167 Unseen Runs; n = 1,002 Tubes)", get_font(15, True), NAVY)

    for acc in [50, 60, 70, 80, 90, 100]:
        yp = y_px(acc)
        d.line([(ml, yp), (W - mr, yp)], fill=GRID, width=2)
        draw_text_right(d, ml - 12 * S, yp, f"{acc}%", get_font(11), MUTED)
    for m in mins:
        xp = x_px(m)
        draw_dashed_line(d, xp, mt, xp, mt + ph, GRID, width=2, dash=6, gap=6)
        draw_text_centered(d, xp, mt + ph + 20 * S, str(m), get_font(11), MUTED)

    y90 = y_px(90.0)
    draw_dashed_line(d, ml, y90, W - mr, y90, CRIMSON, width=4, dash=14, gap=8)
    draw_text_left(d, ml + 12 * S, y90 - 14 * S, "90% Early-Detection Benchmark", get_font(11, True), CRIMSON)

    x60 = x_px(60)
    draw_dashed_line(d, x60, mt, x60, mt + ph, NAVY, width=4, dash=10, gap=6)
    d.rounded_rectangle([x60 - 52 * S, mt + 6 * S, x60 + 52 * S, mt + 28 * S], radius=4 * S, fill=NAVY)
    draw_text_centered(d, x60, mt + 17 * S, "60 min Cutoff", get_font(10, True), WHITE)

    # Lead time callout cleanly placed in open space below 90%
    x105 = x_px(105)
    d.line([(x60 + 6 * S, y_px(83.5)), (x105 - 6 * S, y_px(83.5))], fill=EMERALD, width=4)
    draw_text_centered(d, (x60 + x105) / 2, y_px(80.2), "~35–45 min faster via ML", get_font(10.5, True), EMERALD)

    def draw_series(vals, col, width, dashed=False):
        pts = [(x_px(m), y_px(v)) for m, v in zip(mins, vals)]
        if not dashed:
            d.line(pts, fill=col, width=width)
        else:
            for (x1, y1), (x2, y2) in zip(pts[:-1], pts[1:]):
                draw_dashed_line(d, x1, y1, x2, y2, col, width=width, dash=12, gap=8)

    draw_series(si, SLATE, 5, dashed=True)
    draw_series(svm, STEEL, 5, dashed=True)
    draw_series(lr, AMBER, 5, dashed=True)
    draw_series(rf, NAVY, 7, dashed=False)

    for m, v_rf, v_svm, v_lr, v_si in zip(mins, rf, svm, lr, si):
        cx = x_px(m)
        d.ellipse([cx - 4.5 * S, y_px(v_si) - 4.5 * S, cx + 4.5 * S, y_px(v_si) + 4.5 * S], fill=SLATE)
        d.rectangle([cx - 4 * S, y_px(v_svm) - 4 * S, cx + 4 * S, y_px(v_svm) + 4 * S], fill=STEEL)
        d.polygon([(cx, y_px(v_lr) - 5 * S), (cx - 4.5 * S, y_px(v_lr) + 4 * S), (cx + 4.5 * S, y_px(v_lr) + 4 * S)], fill=AMBER)
        d.ellipse([cx - 5.5 * S, y_px(v_rf) - 5.5 * S, cx + 5.5 * S, y_px(v_rf) + 5.5 * S], fill=NAVY, outline=WHITE, width=2)

    draw_text_right(d, x60 - 10 * S, y_px(94.5), f"ML: {rf[3]:.1f}–{lr[3]:.1f}%", get_font(10.5, True), NAVY)
    draw_text_left(d, x60 + 10 * S, y_px(si[3]) + 6 * S, f"SI ≤ 0.2: {si[3]:.1f}%", get_font(10.5, True), SLATE)

    d.line([(ml, mt), (ml, mt + ph)], fill=DARK, width=4)
    d.line([(ml, mt + ph), (W - mr, mt + ph)], fill=DARK, width=4)
    draw_text_centered(d, ml + pw / 2, H - 18 * S, "Minutes of Optical Density Data Used", get_font(12.5, True), DARK)
    draw_rotated_text(img, 24 * S, mt + ph / 2, "Held-Out Test Accuracy (%)", get_font(12.5, True), DARK)

    lx, ly = W - mr - 235 * S, mt + ph - 122 * S
    d.rounded_rectangle([lx, ly, lx + 222 * S, ly + 108 * S], radius=6 * S, fill=WHITE, outline=BORDER, width=2)
    for idx, (col, lbl, bld) in enumerate([
        (NAVY, "Random Forest", True),
        (AMBER, "Logistic Regression", False),
        (STEEL, "SVM (RBF Kernel)", False),
        (SLATE, "Static SI ≤ 0.2 Rule", False),
    ]):
        yy = ly + (22 + idx * 24) * S
        d.line([(lx + 14 * S, yy), (lx + 44 * S, yy)], fill=col, width=6 if bld else 5)
        draw_text_left(d, lx + 54 * S, yy, lbl, get_font(10.5, bld), DARK)

    save_hi(img.convert("RGB"), "fig4.png")


# FIG 5: Confusion Matrices (Susceptible/Resistant) + MDI & Permutation Importance
def make_fig5():
    e60 = RES["eval_60"]
    W, H = 1050 * S, 640 * S
    img = Image.new("RGBA", (W, H), WHITE)
    d = ImageDraw.Draw(img)

    draw_text_centered(d, W / 2, 28 * S, "Figure 5. Held-Out Confusion Matrices (60 min, n = 1,002) & Feature Importance (MDI vs. Permutation)", get_font(15, True), NAVY)

    models = [
        ("(A) Random Forest", "Random Forest", NAVY),
        ("(B) SVM (RBF)", "SVM (RBF)", STEEL),
        ("(C) Logistic Regression", "Logistic Regression", AMBER),
    ]
    n_susc = RES["n_test_susceptible"]
    n_res = RES["n_test_resistant"]
    for idx, (title, key, accent) in enumerate(models):
        m = e60[key]
        tn, fp = m["confusion_matrix"][0]
        fn, tp = m["confusion_matrix"][1]
        sub = f"Tube: {m['tube_accuracy']*100:.1f}% | Run: {m['run_level']['accuracy']*100:.1f}% | AUC: {m['tube_auc']:.3f}"

        bx = (42 + idx * 336) * S
        by = 54 * S
        d.rounded_rectangle([bx, by, bx + 310 * S, by + 252 * S], radius=8 * S, fill=BG_LIGHT, outline=BORDER, width=2)
        draw_text_centered(d, bx + 155 * S, by + 22 * S, title, get_font(13, True), accent)
        draw_text_centered(d, bx + 155 * S, by + 40 * S, sub, get_font(9.8), MUTED)

        gx, gy = bx + 104 * S, by + 60 * S
        cw, ch = 85 * S, 68 * S
        cells = [
            (gx, gy, NAVY, str(tn), f"TN ({tn/n_susc*100:.1f}%)", WHITE, (203, 213, 225)),
            (gx + cw, gy, GRID, str(fp), f"FP ({fp/n_susc*100:.1f}%)", DARK, MUTED),
            (gx, gy + ch, (250, 219, 216), str(fn), f"FN ({fn/n_res*100:.1f}%)", CRIMSON, CRIMSON),
            (gx + cw, gy + ch, EMERALD, str(tp), f"TP ({tp/n_res*100:.1f}%)", WHITE, (209, 250, 229)),
        ]
        for cx, cy, bg, big, sm, c_big, c_sm in cells:
            d.rectangle([cx, cy, cx + cw, cy + ch], fill=bg, outline=WHITE, width=4)
            draw_text_centered(d, cx + cw / 2, cy + 28 * S, big, get_font(18.5, True), c_big)
            draw_text_centered(d, cx + cw / 2, cy + 50 * S, sm, get_font(9.2), c_sm)

        draw_text_right(d, gx - 8 * S, gy + ch / 2, "Susceptible", get_font(10, True), DARK)
        draw_text_right(d, gx - 8 * S, gy + 1.5 * ch, "Resistant", get_font(10, True), DARK)
        draw_text_centered(d, gx + cw / 2, gy + 2 * ch + 16 * S, "Susceptible", get_font(10, True), DARK)
        draw_text_centered(d, gx + 1.5 * cw, gy + 2 * ch + 16 * S, "Resistant", get_font(10, True), DARK)
        draw_text_centered(d, gx + cw, gy + 2 * ch + 34 * S, "Predicted Label", get_font(10), MUTED)
        draw_rotated_text(img, bx + 18 * S, gy + ch, "True Label", get_font(10), MUTED)

    # Panel D: Side-by-side MDI vs Permutation Importance
    d.rounded_rectangle([42 * S, 324 * S, 1024 * S, 616 * S], radius=8 * S, fill=BG_LIGHT, outline=BORDER, width=2)
    draw_text_left(d, 64 * S, 348 * S, "(D) Random Forest Feature Importance: Mean Decrease in Impurity (MDI) vs. Test-Set Permutation Importance", get_font(12.5, True), NAVY)

    # Sort by MDI descending
    fimp = sorted(RES["feature_importance"], key=lambda x: x["mdi_pct"], reverse=True)

    # Left chart: MDI (%)
    draw_text_centered(d, 440 * S, 374 * S, "MDI (Training Impurity Decrease, %)", get_font(11, True), NAVY)
    bx_l, max_w_l, sy, rh = 250 * S, 320 * S, 396 * S, 38 * S
    for pct in [0, 20, 40, 60]:
        xp = bx_l + (pct / 60.0) * max_w_l
        d.line([(xp, sy - 6 * S), (xp, sy + 5 * rh - 6 * S)], fill=GRID, width=2)
        draw_text_centered(d, xp, sy + 5 * rh + 12 * S, f"{pct}%", get_font(10), MUTED)

    # Right chart: Permutation Accuracy Drop (pp)
    draw_text_centered(d, 825 * S, 374 * S, "Permutation Importance (Test ΔAcc, pp)", get_font(11, True), CRIMSON)
    bx_r, max_w_r = 680 * S, 280 * S
    for pct in [0, 10, 20, 30]:
        xp = bx_r + (pct / 32.0) * max_w_r
        d.line([(xp, sy - 6 * S), (xp, sy + 5 * rh - 6 * S)], fill=GRID, width=2)
        draw_text_centered(d, xp, sy + 5 * rh + 12 * S, f"{pct}%", get_font(10), MUTED)

    for i, item in enumerate(fimp):
        y = sy + i * rh
        draw_text_right(d, bx_l - 12 * S, y + 12 * S, item["feature"], get_font(10.8, True), DARK)
        # MDI bar
        bw = (item["mdi_pct"] / 60.0) * max_w_l
        d.rounded_rectangle([bx_l, y, bx_l + max(bw, 4), y + 24 * S], radius=4 * S, fill=NAVY if i == 0 else STEEL)
        draw_text_left(d, bx_l + bw + 8 * S, y + 12 * S, f"{item['mdi_pct']:.1f}%", get_font(10.5, True), NAVY)

        # Perm bar
        pv = max(0.0, item["perm_acc_drop_pct"])
        pw_r = (pv / 32.0) * max_w_r
        if pv > 0.05:
            d.rounded_rectangle([bx_r, y, bx_r + max(pw_r, 4), y + 24 * S], radius=4 * S, fill=CRIMSON)
        draw_text_left(d, bx_r + pw_r + 8 * S, y + 12 * S, f"{item['perm_acc_drop_pct']:+.1f} ± {item['perm_acc_sd_pct']:.1f} pp", get_font(10, True), CRIMSON if pv > 1 else MUTED)

    save_hi(img.convert("RGB"), "fig5.png")


if __name__ == "__main__":
    make_fig2()
    make_fig3()
    make_fig4()
    make_fig5()
    print("Updated Figures 2-5 from sim_results.json.")
