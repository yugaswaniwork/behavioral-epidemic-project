# Behavioral Change in Compartmental Epidemic Models

A reproducible, empirically calibrated computational framework studying **endogenous human risk perception**, **behavioral fatigue limit cycles**, and **vaccine risk compensation (the "Seatbelt Paradox")** across Maryland (`MD`, $N = 6,177,224$) and California (`CA`, $N = 39,538,223$) from March 1, 2020 to October 15, 2021.

---

## Key Scientific Findings (Phases 1-6)

1. **Track A: Endogenous Feedback vs. Phone GPS Mobility (Phase 3 + Rebalanced Audit)**
   - Original precision-weighted run (`A_ref = 10^-3 N`): frozen March-September 2020 parameters forecast Winter 2020-2021 Maryland admissions with **MAE = 90.70/day** (`-87.7%` vs. Google Community Mobility `738.02/day`, $\Delta\mathrm{AICc} = 909.58$), though survey-dominated weighting saturated `k = 50.00` and `eta = 0.1500` at upper bounds.
   - Rebalanced variance-normalized run (`A_ref = 10^-4 N`, `scripts/rerun_journal_calibration.py`): four of five Maryland parameters land in the interior (`beta0 = 0.4372`, `k = 33.15`, `eta = 0.0804`, `rho = 0.0186`), cutting training MAE from `194.97` to **`9.49/day`** (`R^2 = 0.696`), while exogenous mobility still diverges out-of-sample (`456.90/day` vs. `101.05/day` endogenous and `87.68/day` baseline).
2. **Track B: Behavioral Fatigue and Supercritical Hopf Limit Cycles (Phase 4 + Sensitivity)**
   - Closed immunity (`FatigueSEIRHF`) yields transient rebound waves (Wave 2 at `868.0/day`, `2.8x` Wave 1 at `mu = 0.040/d`) before extinction (`0/418` perpetual limit cycles).
   - Open waning immunity (`FatigueSIRSHF`) undergoes exact 5D Routh-Hurwitz supercritical Hopf bifurcations (`mu_c1 = 0.037077`, `mu_c2 = 0.060705/d`), with `35.8%` (`29/81`) of swept points oscillating and `7/7` sensitivity checks preserving both crossings. Simulated fatigue aligns with YouGov crowd-avoidance surveys in `MD` (`r = 0.7590`, vs. time drift `0.7036`) and `CA` (`r = 0.7448-0.7797`, vs. drift `0.7852`).
3. **Track C: Vaccine Risk Compensation Threshold (Phase 5 + Converged 2021 OWID Fits)**
   - Proven threshold $\mathcal{E}^*(M) = \frac{(k_S - k_V)M}{1 + k_S M}$ matches Brent root finding to $1.11 \times 10^{-16}$.
   - Across 361 $(\mathcal{E}, k_V/k_S)$ scenarios, `22.2%` sit in the perverse surge zone at `A_ref = 10^-4 N` (`6.9%` at `10^-3 N`); pairing `E = 0.50` with severe abandonment (`k_V/k_S = 0.05`) under 2021 OWID schedules adds `+8.57%` excess population infections in both states.

---

## Project Structure

```text
behavioral-epidemic-project/
├── data/
│   ├── raw/                                         # Cached public feeds (Delphi, YouGov, Google, OxCGRT, OWID)
│   └── processed/
│       ├── master_epidemic_behavior_panel.csv       # 1,188 rows x 24 synchronized columns (MD & CA)
│       └── journal_calibration_results.json         # Rebalanced Track A, Track B sensitivity, converged Track C
├── src/
│   ├── data_ingestion.py                            # Live REST/Git dataset downloaders & cache validators
│   ├── preprocessing.py                             # CTIS splicing, YouGov kernel smoothing, OWID fusion
│   ├── models.py                                    # Vectorized ODE suite (7 compartmental systems)
│   ├── calibration.py                               # DE + L-BFGS-B joint MLE calibration & AICc/BIC scoring
│   ├── analysis.py                                  # Wave detection, 5D Hopf solver, sweeps, E*(M) threshold
│   ├── visualization.py                             # 300 DPI bifurcation & SVIR contour plotting
│   └── simulator.py                                 # Headless scenario engine with presets & JSON/PNG export
├── notebooks/
│   ├── 01_growth_and_decay.ipynb ... 05_Perceived_risk_and_behavioral_memory.ipynb
│   ├── 06_awareness_model.ipynb                     # Funk et al. (2009) dynamic awareness benchmark
│   ├── 08_endogenous_vs_exogenous_calibration.ipynb # Track A out-of-sample holdout & MD->CA transfer
│   ├── 09_behavioral_fatigue_bifurcation.ipynb      # Track B fatigue sweeps, Hopf cycles & YouGov alignment
│   └── 10_vaccine_risk_compensation.ipynb           # Track C E*(M), Seatbelt contours & OWID validation
├── scripts/
│   └── rerun_journal_calibration.py                 # Reproduces journal recalibration, CIs, sensitivity & plots
├── figures/                                         # Final 300 DPI PNG figures (06_*, 08_*, 09_*, 10_*, journal_*)
├── tests/
│   ├── test_ingestion.py                            # Raw feed validation
│   ├── test_fusion.py                               # Master panel dimensions, continuity & invariants
│   ├── test_models.py                               # Conservation, nonnegativity & asymptotic checks
│   ├── test_calibration.py                          # DE/L-BFGS optimization & Track A ranking
│   ├── test_analysis.py                             # 5D Jacobian, Hopf continuation & SVIR sweeps
│   └── test_simulator.py                            # CLI presets, JSON/PNG telemetry & PDF glyph checks
├── report/
│   ├── research_paper_journal_v2.pdf                # Final monochrome journal manuscript (linked Contents & Index)
│   ├── research_paper.tex                           # Overleaf-ready LaTeX source with \tableofcontents & \printindex
│   ├── research_paper_journal.pdf                   # Earlier monochrome journal build
│   ├── research_paper.pdf                           # Earlier accented research paper build
│   ├── behavioral_epidemic_research_proposal.pdf
│   ├── behavioral_epidemic_project_workflow_guide.pdf
│   ├── behavioral_epidemic_technical_workflow_blueprint.pdf
│   ├── phase_2_execution_report.pdf
│   ├── combined_phase2_phase3_simple_guide.pdf
│   ├── combined_phase4_phase5_simple_findings.pdf
│   ├── combined_phase4_5_6_and_paper_roadmap.pdf
│   ├── summaries/                                   # Phase 1-6 execution summaries & workflow blueprint (.md)
│   └── presentations/                               # Page-by-page presentation scripts (.md)
├── resources_used/                                  # Reference literature PDFs & RESOURCES_GUIDE.md
├── run_simulator.py                                 # Interactive CLI entrypoint
└── requirements.txt
```

---

## Quickstart & Reproducibility

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Run the Scenario Simulator CLI
Supports `baseline`, `endogenous`, `fatigue`, `fatigue-sirs`, `svir`, and `awareness`, plus presets `billiard-ball`, `thermostat`, `fatigue-resurgence`, and `seatbelt-paradox`:
```bash
python run_simulator.py --preset seatbelt-paradox --state MD --out-fig figures/cli_seatbelt.png --out-json report/cli_seatbelt.json
python run_simulator.py --preset fatigue-resurgence --state CA --out-fig figures/cli_fatigue.png
python run_simulator.py --state MD --model endogenous --k 20.0 --eta 0.05 --days 300
```

### 3. Run the Full Automated Verification Suite
```bash
python -m unittest discover -s tests -v
```

### 4. Reproduce Journal Recalibration & Repaired Figures
```bash
python scripts/rerun_journal_calibration.py
```

### 5. Re-execute Milestone Notebooks
```bash
jupyter nbconvert --to notebook --execute --inplace notebooks/06_awareness_model.ipynb
jupyter nbconvert --to notebook --execute --inplace notebooks/08_endogenous_vs_exogenous_calibration.ipynb
jupyter nbconvert --to notebook --execute --inplace notebooks/09_behavioral_fatigue_bifurcation.ipynb
jupyter nbconvert --to notebook --execute --inplace notebooks/10_vaccine_risk_compensation.ipynb
```

---

## Author
Yug Aswani (Research Advisement: Dr. Sergey Lapin)
