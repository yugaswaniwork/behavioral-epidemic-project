# Behavioral Change in Compartmental Epidemic Models

A unified, empirically calibrated computational framework studying **endogenous human risk perception**, **behavioral fatigue limit cycles**, and **vaccine risk compensation (the "Seatbelt Paradox")** across Maryland (`MD`, $N = 6,177,224$) and California (`CA`, $N = 39,538,223$) from March 1, 2020 to October 15, 2021.

---

## Key Scientific Findings (Phases 1–6 Summary)

1. **Track A — Endogenous Feedback Beats Phone GPS Out-of-Sample (Phase 3)**:
   - Frozen parameters trained on March–September 2020 Maryland data forecast the Winter 2020–2021 hospital wave with **MAE = 90.70 admissions/day** (`-87.7%` error vs. Google Community Mobility `738.02/day`, $\Delta\mathrm{AIC} = 909.58$).
   - Behavioral sensitivity transfers zero-shot between Maryland and California ($k_{\mathrm{MD}}/k_{\mathrm{CA}} = 1.000$).
2. **Track B — Pandemic Fatigue Turns Fear Brakes into Multi-Wave Loops (Phase 4)**:
   - Closed immunity (`FatigueSEIRHF`) produces transient rebound surges (e.g., Wave 2 at `868.0/day`, $2.8\times$ Wave 1) before asymptotic extinction (`0/418` perpetual limit cycles).
   - Open waning immunity (`FatigueSIRSHF`) undergoes exact 5D Routh-Hurwitz supercritical Hopf bifurcations ($\mu_{c1} = 0.0371$, $\mu_{c2} = 0.0607\text{ d}^{-1}$), placing **35.8% (29/81)** of tested scenarios in sustained limit cycles and matching longitudinal YouGov crowd-avoidance surveys (`MD` $r = 0.7590$, `CA` $r = 0.7448\text{–}0.7797$).
3. **Track C — The Vaccine Seatbelt Paradox Safety Threshold $\mathcal{E}^*(M)$ (Phase 5)**:
   - Proven analytical threshold $\mathcal{E}^*(M) = \frac{(k_S - k_V)M}{1 + k_S M}$ matches Brent crossover checks to $1.11 \times 10^{-16}$.
   - Across 361 $(\mathcal{E}, k_V/k_S)$ scenarios, **22.2%** exhibit paradoxical excess infections when relaxed mask vigilance offsets partial transmission blocking; calibrated 2021 OWID fits detect real post-vaccine caution drops in `MD` ($k_V/k_S = 0.649$) and `CA` ($k_V/k_S = 0.348$).

---

## Project Structure

```text
behavioral-epidemic-project/
├── data/
│   ├── raw/                             # Cached feeds (Delphi CTIS/HHS/JHU, YouGov, Google, OxCGRT, OWID)
│   └── processed/
│       └── master_epidemic_behavior_panel.csv   # 1,188 rows x 24 synchronized columns (MD & CA)
├── src/
│   ├── data_ingestion.py                # Live REST/Git dataset downloaders & cache validators
│   ├── preprocessing.py                 # CTIS Savitzky-Golay splicing, YouGov kernel smoothing, OWID fusion
│   ├── models.py                        # Vectorized ODE suite (Baseline, Endogenous, Exogenous, Fatigue SEIR/SIRS, SVIR, Funk Awareness)
│   ├── calibration.py                   # Differential Evolution + L-BFGS-B joint MLE calibration & AIC/BIC scoring
│   ├── analysis.py                      # Wave detection, 5D Routh-Hurwitz Hopf solver, 2D/3D sweeps, safety threshold E*(M)
│   ├── visualization.py                 # 300 DPI publication-grade bifurcation & SVIR contour templates
│   └── simulator.py                     # Headless scenario engine with blueprint presets & JSON/PNG export
├── notebooks/
│   ├── 01_growth_and_decay.ipynb ... 05_Perceived_risk_and_behavioral_memory.ipynb
│   ├── 06_awareness_model.ipynb                     # Phase III: Funk et al. (2009) dynamic awareness model
│   ├── 08_endogenous_vs_exogenous_calibration.ipynb # Track A: Out-of-sample "Blindfolded Exam" & MD->CA transfer
│   ├── 09_behavioral_fatigue_bifurcation.ipynb      # Track B: 2D/3D sweeps, Hopf limit cycles & YouGov validation
│   └── 10_vaccine_risk_compensation.ipynb           # Track C: E*(M) safety threshold, Seatbelt contours & OWID validation
├── scripts/
│   ├── generate_notebook_06.py
│   ├── generate_notebook_08.py
│   ├── generate_notebook_09.py
│   └── generate_notebook_10.py
├── figures/                             # 300 DPI PNG figures from executed notebooks (06_*, 08_*, 09_*, 10_*)
├── tests/
│   ├── test_ingestion.py                # Raw feed validation
│   ├── test_fusion.py                   # Master panel dimensions, continuity & invariants
│   ├── test_models.py                   # Conservation, nonnegativity, asymptotic & Blueprint Track B/C assertions
│   ├── test_calibration.py              # DE/L-BFGS optimization & Track A AIC/MAE ranking
│   ├── test_analysis.py                 # 5D Jacobian, Routh-Hurwitz Hopf, SVIR sweeps & visualizations
│   └── test_simulator.py                # Phase 6 headless CLI presets, JSON/PNG telemetry & PDF integrity
├── report/
│   ├── research_workflow_blueprint.md   # Full mathematical & engineering specification
│   ├── manuscript_draft.tex             # Reproducible academic manuscript draft (Epidemics / Dialogues in Health)
│   ├── combined_phase2_phase3_simple_guide.pdf
│   ├── combined_phase4_phase5_simple_findings.pdf
│   └── phase_1_execution_summary.md ... phase_6_execution_summary.md
├── run_simulator.py                     # Interactive CLI entrypoint
└── requirements.txt
```

---

## Quickstart & Reproducibility

### 1. Environment Installation
```bash
pip install -r requirements.txt
```

### 2. Run Interactive Scenario Simulator CLI (`run_simulator.py`)
Supports all ODE models (`baseline`, `endogenous`, `fatigue`, `fatigue-sirs`, `svir`, `awareness`) plus the four Blueprint presets (`billiard-ball`, `thermostat`, `fatigue-resurgence`, `seatbelt-paradox`) with sub-5-second JSON and 300 DPI PNG export:
```bash
python run_simulator.py --preset seatbelt-paradox --state MD --out-fig figures/cli_seatbelt.png --out-json report/cli_seatbelt.json
python run_simulator.py --preset fatigue-resurgence --state CA --out-fig figures/cli_fatigue.png
python run_simulator.py --state MD --model endogenous --k 20.0 --eta 0.05 --days 300
```

### 3. Run Full Automated Verification Suite
```bash
python -m unittest discover -s tests -v
```

### 4. Re-Execute Milestone Notebooks Headlessly
```bash
python scripts/generate_notebook_08.py
python scripts/generate_notebook_09.py
python scripts/generate_notebook_10.py
```

---

## Author
Yugaswani (Research Advisement: Dr. Sergey Lapin)
