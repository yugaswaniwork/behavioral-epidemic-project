# Phase 5 Execution Summary: Track C Vaccine Risk Compensation & Safety Thresholds

**Project**: Endogenous Behavioral Feedback in Compartmental Epidemic Models  
**Execution Phase**: Phase 5 (Week 14: Track C Vaccine Risk Compensation & Safety Thresholds)  
**Primary Target Geographies**:
- Primary Analysis Arena: State of Maryland (`MD`, FIPS 24, $N = 6,177,224$)
- Empirical OWID Rollout & Counterfactual Validation: Maryland (`MD`) and California (`CA`, FIPS 06, $N = 39,538,223$)  
**Reference Scale Normalization**: Flow-calibrated $A_{\text{ref}} = 10 \times (N / 10^5) = 10^{-4} N$ contrasted directly with blueprint scale $A_{\text{ref}} = 10^{-3} N$  
**Primary Deliverables Completed**:
1. Hardened `SVIRRiskCompensation` in [`src/models.py`](file:///C:/Users/neema/OneDrive/Documents/behavioral-epidemic-project/src/models.py): added vectorized `forces_of_infection(M)` helper, `Radau` stiff solver fallback, `t_eval=None` guard, and non-negative `admissions` clamping while preserving full backward compatibility.
2. Expanded Track C Analysis Engine in [`src/analysis.py`](file:///C:/Users/neema/OneDrive/Documents/behavioral-epidemic-project/src/analysis.py): vectorized scalar/array support in `analytical_vaccine_safety_threshold`, exact hazard crossover evaluator `check_vaccine_safety_crossover`, Brent numerical solver `find_numerical_safety_threshold`, 2D contour sweep `run_svir_risk_compensation_sweep` over $(\mathcal{E}, k_V / k_S)$, and rollout speed monotonicity sweep `run_svir_rollout_velocity_sweep`.
3. Extended Calibration Pipeline in [`src/calibration.py`](file:///C:/Users/neema/OneDrive/Documents/behavioral-epidemic-project/src/calibration.py): added full 5- and 7-parameter `SVIRRiskCompensation` support (`beta0, kS, kV, epsilon, eta, rho, I0`), `vax_rate_func`, and `y0_override` across `joint_loss` and `calibrate_model`.
4. Added Track C Contour Visualization in [`src/visualization.py`](file:///C:/Users/neema/OneDrive/Documents/behavioral-epidemic-project/src/visualization.py): implemented `plot_svir_risk_compensation_contours` with zero-centered diverging colormaps, `0%` break-even separatrices, analytical $\mathcal{E}^*(M)$ curve overlays, and 1D/empty-grid guards.
5. Executed and verified Jupyter Notebook: [`notebooks/10_vaccine_risk_compensation.ipynb`](file:///C:/Users/neema/OneDrive/Documents/behavioral-epidemic-project/notebooks/10_vaccine_risk_compensation.ipynb) (generated via [`scripts/generate_notebook_10.py`](file:///C:/Users/neema/OneDrive/Documents/behavioral-epidemic-project/scripts/generate_notebook_10.py), all 11 cells executed top-to-bottom via Jupyter `ExecutePreprocessor` with 0 errors).
6. Four high-resolution 300 DPI figures saved to `figures/`:
   - `figures/10_safety_threshold_surface.png`
   - `figures/10_seatbelt_paradox_trajectories.png`
   - `figures/10_risk_compensation_2d_contours.png`
   - `figures/10_empirical_owid_svir_counterfactuals.png`
7. Expanded automated verification suite ([`tests/test_models.py`](file:///C:/Users/neema/OneDrive/Documents/behavioral-epidemic-project/tests/test_models.py) + [`tests/test_analysis.py`](file:///C:/Users/neema/OneDrive/Documents/behavioral-epidemic-project/tests/test_analysis.py)): **74 / 74 tests passing** repository-wide in `120.915s`.

---

## 1. Executive Summary & Core Scientific Findings

Phase 5 mathematically derived, numerically verified, and empirically grounded the **"Seatbelt Paradox"** (Peltzman behavioral disinhibition effect following vaccination):

1. **Exact Crossover Law Verified (`Assertion 5.1`)**:
   - Comparing cohort hazards $\lambda_S(M) = \frac{\beta_0}{1 + k_S M}$ and $\lambda_V(M) = (1 - \mathcal{E}) \frac{\beta_0}{1 + k_V M}$ yields the safety condition $\mathcal{E} > \mathcal{E}^*(M) = \frac{(k_S - k_V) M}{1 + k_S M}$.
   - Across all 15 cells of the Blueprint Sec 4.5 policy decision matrix ($k_S = 15.0$, $k_V / k_S \in \{1.00, 0.75, 0.50, 0.25, 0.00\}$, $M \in \{0.20, 0.50, 1.00\}$), `analytical_vaccine_safety_threshold` matches Brent root finding (`find_numerical_safety_threshold`) with maximum error **$1.110 \times 10^{-16} < 10^{-6}$**.

2. **Perverse Surge Below Threshold (`Assertion 5.2`)**:
   - In Maryland-scale simulations ($N = 6,177,224, k_S = 20.0, A_{\text{ref}} = 10^{-4} N, M_0 = 0.25$), baseline zero-rollout ($\nu = 0$) reaches `182.5 persons/day` peak admissions and `15.37%` cumulative attack rate.
   - When vaccinated cohorts discard precautions ($k_V = 0$) at moderate efficacy $\mathcal{E} = 0.45 < \mathcal{E}^*(M)$, rapid rollout ($\nu = 0.005\text{ d}^{-1}$) drives peak admissions to **`533.8 persons/day`** (+192%) and cumulative attack rate to **`52.66%`** (+37.29 percentage points over zero vaccination).
   - At high protective efficacy $\mathcal{E} = 0.88 > \mathcal{E}^*(M)$, rollout cuts peak admissions to `127.0 persons/day` and attack rate to `6.98%`.

3. **Rollout Velocity Polarity Inversion (`Assertion 5.3`)**:
   - Sweeping vaccination speed $\nu \in [0.0, 0.002, 0.005, 0.010, 0.015]\text{ d}^{-1}$ ($k_S = 20.0, k_V = 2.0$):
     - Above threshold ($\mathcal{E} = 0.85$): peak admissions and cumulative infections **strictly decrease** at every rollout step (`182.47 -> 43.82 persons/day`).
     - Below threshold ($\mathcal{E} = 0.45$): peak admissions and cumulative infections **strictly increase** at every rollout step (`182.47 -> 386.12 persons/day`).

4. **2D Parameter Space Topology & $A_{\text{ref}}$ Scale Sensitivity**:
   - Across the $19 \times 19$ grid ($\mathcal{E} \in [0.30, 0.95]$, $k_V/k_S \in [0.00, 1.00]$, 722 trajectories in `33.1s`), **22.2%** of the parameter plane sits inside the perverse surge region under flow-calibrated $A_{\text{ref}} = 10^{-4} N$ ($\Delta\text{CumInf} \in [-10.97\%, +43.86\%]$), compared to **6.9%** under $A_{\text{ref}} = 10^{-3} N$ ($\Delta\text{CumInf} \in [-42.90\%, +6.13\%]$).

5. **Empirical 2021 OWID Rollout & Counterfactual Validation (`MD` & `CA`)**:
   - Converting OWID unconditional population velocity $\nu_{\text{pop}}(t)$ into the conditional per-unvaccinated hazard $\nu_{\text{cond}}(t) = \frac{\nu_{\text{pop}}(t)}{\max(0.10, \, 1 - V_{\text{obs}}(t)/N)}$ aligns susceptible depletion with actual 2021 uptake (`71.82%` observed in `MD`, `73.13%` in `CA`), whereas raw $\nu_{\text{pop}}(t)$ stalls at `41.07%` (`MD`) / `40.37%` (`CA`).
   - 7-parameter bounded DE calibration over `2021-01-12` to `2021-10-15` estimates empirical disinhibition in both states: **`MD`** ($k_V/k_S = 0.649$, $\mathcal{E} = 0.513$, `Adm MAE = 84.5 /d`, `Mask MAE = 0.0991`) and **`CA`** ($k_V/k_S = 0.348$, $\mathcal{E} = 0.721$, `Adm MAE = 439.2 /d`, `Mask MAE = 0.0612`).
   - Counterfactual policy runs driven by actual OWID rollout show severe disinhibition paired with lower efficacy ($k_V/k_S = 0.05, \mathcal{E} = 0.50$) induces **+8.57% population excess cumulative infections** in both `MD` and `CA` relative to cautious vaccination ($k_V/k_S = 1.0, \mathcal{E} = 0.85$).

---

## 2. Analytical Decision Matrix ($k_S = 15.0$)

| $k_V / k_S$ | Profile | $\mathcal{E}^*(M=0.20)$ | $\mathcal{E}^*(M=0.50)$ | $\mathcal{E}^*(M=1.00)$ | Max $\|\mathcal{E}^*_{\text{ana}} - \mathcal{E}^*_{\text{num}}\|$ |
| :---: | :--- | :---: | :---: | :---: | :---: |
| **1.00** | No Disinhibition | 0.00% | 0.00% | 0.00% | $0.00\times 10^0$ |
| **0.75** | Mild Disinhibition | 18.75% | 22.06% | 23.44% | $5.55\times 10^{-17}$ |
| **0.50** | Moderate Disinhibition | 37.50% | 44.12% | 46.88% | $5.55\times 10^{-17}$ |
| **0.25** | Severe Disinhibition | 56.25% | 66.18% | 70.31% | $1.11\times 10^{-16}$ |
| **0.00** | Total Abandonment | 75.00% | 88.24% | 93.75% | $1.11\times 10^{-16}$ |

---

## 3. Verification Record (`tests/` & CLI)

- **`python -m unittest discover -s tests -v`**: **74 / 74 tests passed in 120.915s (`OK`)** — 0 failures, 0 errors across all 5 test modules (`test_models.py`, `test_analysis.py`, `test_calibration.py`, `test_fusion.py`, `test_ingestion.py`).
- **`python run_simulator.py --state MD --model svir --days 300 --vax-disinhibition 0.15 --vax-efficacy 0.60`**: Exited `0` (`Peak Admissions: 2086.7 persons/day at Day 50`).
- **AST & Style Checks**: 0 unused imports, 0 trailing whitespace lines, and 0 lines over 120 characters across [`src/models.py`](file:///C:/Users/neema/OneDrive/Documents/behavioral-epidemic-project/src/models.py), [`src/analysis.py`](file:///C:/Users/neema/OneDrive/Documents/behavioral-epidemic-project/src/analysis.py), [`src/calibration.py`](file:///C:/Users/neema/OneDrive/Documents/behavioral-epidemic-project/src/calibration.py), [`src/visualization.py`](file:///C:/Users/neema/OneDrive/Documents/behavioral-epidemic-project/src/visualization.py), and [`tests/test_analysis.py`](file:///C:/Users/neema/OneDrive/Documents/behavioral-epidemic-project/tests/test_analysis.py).

---

## 4. Readiness for Phase 6

With Tracks A (Phase 3), B (Phase 4), and C (Phase 5) completed and verified, only **Phase 6 (Weeks 15–16: Synthesis, Scenario Simulator CLI verification, and Final Manuscript / PDF Deliverables)** remains.
