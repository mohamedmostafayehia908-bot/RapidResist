# RapidResist

**A Low-Cost 8-Channel Optical Sensing Prototype and Machine Learning Framework for Early Antimicrobial Susceptibility Assessment**

**Author:** Mohamed Mostafa Yehia Ahmed  
**Affiliation:** STEM School for Science and Technology – Sharqia, Egypt  
**Contact:** `mohamed.stemsharkya.2028@gmail.com`

---

## Overview

RapidResist pairs a low-cost (~$30 estimated BOM), 8-channel optical density (OD) reader—using 525 nm green LEDs, BPW34 photodiodes, stabilized LM358 transimpedance amplifiers ($R_f = 1\text{ M}\Omega$, $C_f \approx 22\text{ pF}$, $f_c \approx 7.2\text{ kHz}$), an ESP32 microcontroller running MicroPython, and DS18B20/DHT22 environmental sensors—with a leakage-free machine learning pipeline for early antimicrobial susceptibility testing (AST).

> **Important Status Note:** The 8-channel sensing hardware has been constructed and electrically stabilized; all machine learning results in this repository are derived from a deterministic Monte Carlo simulation (`rapid_resist_sim.py`, `seed = 42`) modeling *Escherichia coli* exposed to Ampicillin ($32\text{ }\mu\text{g/mL}$, CLSI M100 34th ed. resistant breakpoint) across 834 independent runs (5,004 treated tubes).

---

## Repository Structure

```text
rapid-resist-paper/
├── rapid_resist_sim.py              # Deterministic Monte Carlo simulation & ML evaluation (seed = 42)
├── sensitivity_check.py             # 4-regime stress test (2x noise, +30% SD, closer class overlap)
├── sim_results.json                 # Exact numerical output backing Tables III–VII and Figures 2–5
├── render_pngs_pil.py               # Generates high-DPI (300 DPI) manuscript figures
├── build_final_human_docx.py        # Builds the formatted Word manuscript
├── RapidResist_Final_Formatted.docx # Publication-ready formatted Word manuscript
├── Benchtop_Calibration_Protocol.md # Non-bacterial optical metrology calibration protocol
├── figures/                         # Vector SVG and 300-DPI PNG figures
├── requirements.txt                 # Python dependencies
└── LICENSE                          # MIT License
```

---

## Reproducing All Numerical Results

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Run the main simulation and statistical evaluation (run-level stratified 80/20 split, 5-fold `StratifiedGroupKFold` CV, run-level Cluster Bootstrap $B = 2,000$, and 15-repeat test-set Permutation Importance):
   ```bash
   python rapid_resist_sim.py
   ```
3. Run the 4-regime sensitivity analysis:
   ```bash
   python sensitivity_check.py
   ```

---

## Key Computational Findings (60-Minute Early Window)

| Model | Tube-Level Acc (95% Cluster CI) | Run-Level Acc (95% CI) | Run ROC-AUC |
| :--- | :---: | :---: | :---: |
| **Logistic Regression** | 90.4% (86.4–93.6%) | **92.8%** (88.6–96.4%) | **0.971** |
| **Random Forest** | 88.1% (84.1–91.7%) | **91.6%** (87.1–95.2%) | **0.970** |
| **SVM (RBF)** | 89.8% (85.8–93.4%) | 91.6% (87.4–95.2%) | 0.968 |
| Static $\text{SI} \le 0.2$ Rule | 63.5% (56.7–69.5%) | 62.3% (54.5–69.5%) | — |

---

## License

This project is released under the [MIT License](LICENSE).
