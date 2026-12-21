# Phase 4 Execution Summary: Track B Nonlinear Dynamics, Limit Cycles & Behavioral Fatigue

**Project**: Endogenous Behavioral Feedback in Compartmental Epidemic Models  
**Execution Phase**: Phase 4 (Week 13: Track B Nonlinear Dynamics, Limit Cycles & Behavioral Fatigue)  
**Primary Target Geographies**:
- Primary Analysis Arena: State of Maryland (`MD`, FIPS 24, $N = 6,177,224$)
- Empirical Cross-State Validation: Maryland (`MD`) and California (`CA`, FIPS 06, $N = 39,538,223$)  
**Reference Severity Normalization**: $A_{\text{ref}} = 10 \times (N / 10^5) = 10^{-4} N$ (flow-calibrated admissions scale per Phase 3 Methodological Audit)  
**Primary Deliverables Completed**:
1. Extended ODE Modeling Engine in `src/models.py`: added Model 4B **`FatigueSIRSHF`** (open waning-immunity 5D-independent system $[S, I, H, R, M, F]$ with vectorized 2D `rhs`, flow-calibrated default $A_{\text{ref}} = 10^{-4} N$, non-negative `admissions` output, `t_eval=None` guard, and `Radau` stiff solver fallback across `EndogenousSEIRH`, `FatigueSEIRHF`, and `FatigueSIRSHF`).
2. Implemented Nonlinear Dynamics & Bifurcation Engine in `src/analysis.py`: wave/trough detection, dynamical regime classifier (`allow_endemic` closed vs. open guard + slow-period limit-cycle and non-extinct transient checks), closed-system transient rebound checker, cancellation-free multi-scale equilibria solver `compute_sirs_hf_equilibria`, exact 5D Jacobian + Routh-Hurwitz $\Delta_1\dots\Delta_4$ solver, $M^*$-manifold Hopf continuation `find_exact_hopf_thresholds` (handling multi-root saddle-node fold regimes), 2D/3D sweep engines (with 4,500-day default horizon for open SIRS systems), and analytical thresholds.
3. Extended Calibration Engine in `src/calibration.py` to support full 8-parameter `FatigueSEIRHF` optimization ($\beta_0, k, \eta, \rho, I_0, \mu, \theta, \lambda$, with $\lambda < 0$ guard), 8/9-parameter `FatigueSIRSHF` calibration, and 3-parameter `FunkAwarenessSEIR` bounds.
4. Implemented Publication-Grade Plotting Module in `src/visualization.py` (with NaN-broken Hopf segment plotting eliminating cross-bubble chords and safe 1D/flat fallback in `plot_2d_regime_heatmap`).
5. Executed and verified Jupyter Notebook: `notebooks/09_behavioral_fatigue_bifurcation.ipynb` (generated via `scripts/generate_notebook_09.py`, 13 cells executed top-to-bottom via Jupyter `ExecutePreprocessor`, 0 errors).
6. Six high-resolution 300 DPI figures saved to `figures/`:
   - `figures/09_closed_fatigue_transient_waves.png`
   - `figures/09_fatigue_2d_phase_sweeps.png` (3x2 closed + open regime atlas)
   - `figures/09_fatigue_3d_sweep_summary.png`
   - `figures/09_sirs_hopf_bifurcation_diagram.png`
   - `figures/09_sirs_limit_cycle_phase_portrait.png`
   - `figures/09_empirical_fatigue_validation.png`
7. Expanded automated verification suite (`tests/test_models.py` + `tests/test_analysis.py`): **68 / 68 tests passing** repository-wide in `115.644s`.

---

## 1. Executive Summary & Core Scientific Findings

Phase 4 resolved **Audit-8** and mathematically differentiated **transient multi-wave rebounds** in closed populations from **authentic supercritical Hopf limit cycles** in open waning-immunity populations:

1. **Closed `FatigueSEIRHF` ($dS/dt \le 0$) Generates Transient Wave Bursts Only (Assertion 4.1)**:
   - Under baseline parameters ($N = 6,177,224$, $\beta_0 = 0.45$, $\gamma = 0.10$, $\sigma = 0.20$, $\rho = 0.035$, $k = 25.0$, $\eta = 0.02\text{ d}^{-1}$, $\theta = 0.01\text{ d}^{-1}$, $\lambda = 1.5$, $A_{\text{ref}} = 10^{-4} N$), delayed risk memory and cumulative fatigue create distinct secondary wave bursts.
   - At $\mu = 0.040\text{ d}^{-1}$, Wave 1 peaks at Day 64 ($311.5\text{ admissions/day}$), subsides to an inter-wave trough at Day 130 ($S/N = 0.895 > 1/\mathcal{R}_0 = 0.222$, $\mathcal{R}_{\text{eff}} = 1.028 > 1$), and rebounds due to adherence burnout ($e^{-\lambda F(t)}$) into a **2.8x larger Wave 2** peaking at Day 387 ($868.0\text{ admissions/day}$) before converging monotonically to the disease-free manifold ($I(2000\text{ d}) = 0.0$).
   - Across **338 closed 2D sweep simulations** ($13 \times 13$ over $(k, \mu)$ and $13 \times 13$ over $(\eta, \lambda)$) and **80 3D sweep trajectories** ($k \times \eta \times \mu$), **zero perpetual limit cycles** occur in closed `FatigueSEIRHF` (51 single-wave extinctions, 29 damped multi-wave bursts in the 3D tensor; all trajectories extinguish below $10^{-4} N$ by $t = 10,000\text{ d}$). Conversely, an **81-point open `FatigueSIRSHF` $(\mu, \lambda)$ 2D sweep** yields $35.8\%$ ($29/81$) sustained limit cycles.

2. **Open `FatigueSIRSHF` ($\omega R$ Waning Immunity) Undergoes Authentic Supercritical Hopf Bifurcations (Assertion 4.2)**:
   - With immunity waning ($\omega = 0.003\text{ d}^{-1}$, $\beta_0 = 0.45$, $\gamma = 0.10$, $\rho = 0.035$, $\delta = 0.10$, $k = 20.0$, $\eta = 0.10$, $\theta = 0.02$, $\lambda = 2.0$, $A_{\text{ref}} = 10^{-4} N$), the system admits a unique interior endemic equilibrium $(S^*, I^*, H^*, M^*, F^*)$ across $\mu \in [0.015, 0.068]\text{ d}^{-1}$.
   - Exact $M^*$-manifold continuation and 5D Routh-Hurwitz stability analysis identifies a **supercritical Hopf bifurcation bubble** bounded by:
     - **Destabilizing threshold**: $\mu_{c1} = \mathbf{0.037077\text{ d}^{-1}}$ ($M^* = 0.3654$, $I^*/N = 1.04\%$, $\omega_0 = 0.00461\text{ rad/d}$, linear period $1361.7\text{ d}$, $\Delta_1 = 0.2246 > 0$, $\Delta_2 = 3.951\times 10^{-3} > 0$, $\Delta_3 = 3.649\times 10^{-6} > 0$, $\Delta_4 = 1.63\times 10^{-27} \approx 0$, $\max\text{Re}(\lambda) = -2.71\times 10^{-19}$).
     - **Restabilizing threshold**: $\mu_{c2} = \mathbf{0.060705\text{ d}^{-1}}$ ($M^* = 0.7576$, $I^*/N = 2.16\%$, $\omega_0 = 0.01659\text{ rad/d}$, linear period $378.7\text{ d}$, $\Delta_4 = 3.71\times 10^{-26} \approx 0$). At high burnout ($\mu > \mu_{c2}$), behavioral adherence saturates near zero ($e^{-\lambda F^*} \to 0$) and the system reverts to a classical high-prevalence stable SIRS equilibrium.
   - Even in multi-root saddle-node fold regimes ($k = 60, \lambda = 3.0$), $M^*$-manifold continuation cleanly recovers both lower-branch ($\mu_{c1} = 0.051448$) and upper-branch ($\mu_{c2} = 0.052839$) Hopf crossings without branch jumps.
   - Inside $(\mu_{c1}, \mu_{c2})$, numerical integration over 6,000 days confirms sustained **stable limit cycles** with peak-to-trough amplitude strictly bounded inside $[0.01 N, 0.15 N]$ (ranging from $0.0657 N$ at $\mu = 0.0386$ up to $0.1086 N$ at $\mu = 0.0503$, and $0.1020 N$ at $\mu = 0.045$).

3. **Empirical Alignment With YouGov Fatigue Survey Microdata (Assertion 4.3)**:
   - Over the active YouGov longitudinal tracking horizon (`2020-04-02` to `2021-10-15`, 562 days—noting a 148-day national YouGov survey hiatus between `2020-09-29` and `2021-02-23` linearly bridged in `master_epidemic_behavior_panel.csv`), simulated cumulative fatigue $F_{\text{sim}}(t)$ correlates positively and significantly with empirical `behavioral_fatigue_index_F`:
     - **Maryland (`MD`)**: Benchmark Pearson $r = \mathbf{0.6747}$; cross-state multi-wave vector ($\beta_0=0.42, k=20.0, \eta=0.05, \rho=0.035, \mu=0.025, \theta=0.01, \lambda=1.5$) reproduces the Spring + Winter 2020–2021 surge ($\text{Winter peak} = 179.3\text{ persons/d}$, $\text{MAE}=71.2\text{ /d}$) and achieves **$r = 0.7590$ ($p = 1.85\times 10^{-106}$)**—exceeding the naive calendar-time drift baseline $r(t, F_{\text{obs}}) = 0.7036$. A high-vigilance fit ($k=35, \mu=0.04$) lowers admissions MAE to $45.3\text{ /d}$ ($r = 0.7592$).
     - **California (`CA`)**: Benchmark Pearson $r = \mathbf{0.7351}$; the same multi-wave vector captures the Winter resurgence ($\text{Winter peak} = 1,147.6\text{ persons/d}$, $\text{MAE}=569.4\text{ /d}$) with **$r = 0.7448$ ($p = 1.78\times 10^{-100}$)**, while high-vigilance ($k=35, \mu=0.04$) achieves $\text{MAE}=357.4\text{ /d}$ and $r = 0.7797$ (vs. time-drift baseline $r(t, F_{\text{obs}}) = 0.7852$).
   - 8-parameter `calibrate_model` DE verification on Maryland's in-sample training partition (`2020-03-01` to `2020-09-30`) achieves $\text{Train MAE} = 8.16\text{ persons/day}$.

---

## 2. Methodological Audit: Exact 5D Hopf Threshold vs. Blueprint Formula & Finite-Horizon Classification

1. **Exact 5D Routh-Hurwitz vs. `analytical_hopf_threshold`**:
   - The blueprint's closed-form formula `analytical_hopf_threshold(R0, gamma, eta, theta, lam, k, M_star)` yields $\mu_c^{\text{approx}} = 0.01479\text{ d}^{-1}$ at $\mu_{c1}$ because it omits immunity waning ($\omega$), hospitalization dwell ($\delta$), and the $\mu$-dependence of $M^*(\mu)$.
   - While `analytical_hopf_threshold` is preserved in `src/analysis.py` for API compatibility, exact bifurcation analysis requires solving the 5D Routh-Hurwitz minor $\Delta_4(\mu) = 0$ on the coupled Jacobian $J(S^*, I^*, H^*, M^*, F^*)$ (`find_exact_hopf_thresholds`, yielding $\mu_{c1} = 0.037077\text{ d}^{-1}$). The analytical Jacobian was independently verified against central finite differences across all 25 entries (`rtol=1e-5, atol=1e-6`).
2. **Scale Normalization $A_{\text{ref}}$**:
   - Confirming the Phase 3 Audit, $A_{\text{ref}} = 100 \times (N/10^5) = 10^{-3} N$ compresses equilibrium risk $M^*$ to $\sim 0.10$, suppressing canonical Hopf regimes inside $\mu \in [0.005, 0.05]\text{ d}^{-1}$. Using the flow-consistent reference $A_{\text{ref}} = 10 \times (N/10^5) = 10^{-4} N$ restores $M^* \sim \mathcal{O}(1)$ and reveals clean Hopf bubbles inside standard parameter bounds.
3. **Closed-System Plateau Classification Guard (`allow_endemic`)**:
   - Over finite $T = 1000\text{ d}$ horizons, strong fear sensitivity ($k \ge 35$) slows transmission in closed `FatigueSEIRHF` into a quasi-steady plateau ($I(1000\text{ d}) > 10^{-4} N$) that superficially resembles an equilibrium. `classify_epidemic_regime(..., allow_endemic=False)` prevents closed systems from being mislabeled as `endemic_equilibrium`.

---

## 3. Quantitative Results Summary

### 3.1 Closed `FatigueSEIRHF` Transient Rebound Table ($T = 2000\text{ d}$, $k = 25.0, \eta = 0.02$)

| $\mu$ ($\text{d}^{-1}$) | Wave Peaks | Peak Days | Peak Admissions ($\text{d}^{-1}$) | Final $I(2000\text{ d})$ | Final $I(10000\text{ d})$ | Attack Rate | Inter-Wave Trough Condition |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **0.000** | 2 | `[62, 274]` | `[298.6, 97.3]` | $8.64\times 10^3$ | $156.5$ | 50.25% | $t_{\text{tr}}=170\text{d}, S/N=0.913>0.222, \mathcal{R}_{\text{eff}}=1.025>1$ |
| **0.015** | 2 | `[63, 261]` | `[303.1, 117.1]` | $7.57\times 10^3$ | $112.5$ | 56.08% | $t_{\text{tr}}=161\text{d}, S/N=0.904>0.222, \mathcal{R}_{\text{eff}}=1.025>1$ |
| **0.025** | 2 | `[63, 251]` | `[306.3, 155.0]` | $6.00\times 10^3$ | $83.7$ | 61.21% | $t_{\text{tr}}=150\text{d}, S/N=0.898>0.222, \mathcal{R}_{\text{eff}}=1.022>1$ |
| **0.040** | 2 | `[64, 387]` | `[311.5, 868.0]` | $0.00$ | $0.00$ | 87.56% | $t_{\text{tr}}=130\text{d}, S/N=0.895>0.222, \mathcal{R}_{\text{eff}}=1.028>1$ |

### 3.2 Open `FatigueSIRSHF` Hopf Spectrum & Limit Cycle Amplitude ($T = 6000\text{ d}$)

| $\mu$ ($\text{d}^{-1}$) | $M^*$ | $I^*/N$ (%) | Leading $\text{Re}(\lambda)$ | Hurwitz $\Delta_4$ | Tail Amplitude ($\Delta I / N$) | Dynamical Regime |
| :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **0.0150** | 0.1772 | 0.506 | $-0.00431$ | $+4.948\times 10^{-11}$ | 0.0000 | Stable Endemic |
| **0.0327** | 0.2838 | 0.811 | $-0.00280$ | $+1.815\times 10^{-11}$ | 0.0000 | Stable Endemic |
| **0.0371 ($\mu_{c1}$)** | **0.3654** | **1.044** | **$0.00000$** | **$-9.18\times 10^{-23}$** | — | **Hopf Bifurcation (Onset)** |
| **0.0386** | 0.4103 | 1.172 | $+0.00120$ | $-8.165\times 10^{-12}$ | **0.0657** | Limit Cycle ($\in [0.01, 0.15]$) |
| **0.0444** | 0.6071 | 1.734 | $+0.00436$ | $-2.486\times 10^{-11}$ | **0.1004** | Limit Cycle ($\in [0.01, 0.15]$) |
| **0.0503** | 0.6979 | 1.994 | $+0.00376$ | $-1.539\times 10^{-11}$ | **0.1086** | Limit Cycle ($\in [0.01, 0.15]$) |
| **0.0582** | 0.7486 | 2.139 | $+0.00103$ | $-2.698\times 10^{-12}$ | **0.0683** | Limit Cycle ($\in [0.01, 0.15]$) |
| **0.0607 ($\mu_{c2}$)** | **0.7576** | **2.165** | **$0.00000$** | **$+3.31\times 10^{-24}$** | — | **Hopf Bifurcation (Restabilization)** |
| **0.0680** | 0.7739 | 2.211 | $-0.00290$ | $+4.939\times 10^{-12}$ | 0.0000 | Stable Endemic |

---

## 4. Verification Record (`tests/`)

Full repository verification executed via `python -m unittest discover -s tests -v`:
- **Total Tests**: **68 / 68 passed in 115.644s (`OK`)** — 0 failures, 0 errors.
- **Phase 4 Coverage**:
  - `tests/test_models.py`: `FatigueSIRSHF` conservation/nonnegativity, 7-model 2D vectorized `rhs`, `t_eval=None` & non-negative admissions tests, 10,000-day asymptotic extinction checks across $\mu \in \{0.0, 0.015, 0.025\}$, and explicit Blueprint **Assertions 4.1, 4.2, and 4.3**.
  - `tests/test_analysis.py`: 12 test suites covering wave/trough edge cases, all 5 dynamical regimes + `allow_endemic=False` guard + slow-period limit-cycle detection, rebound condition algebra, cancellation-free high-$\mu$ and 3-root fold equilibrium checks, exact 5D Jacobian vs. finite-difference cross-checks, $M^*$-manifold Routh-Hurwitz $\Delta_4 = 0$ Hopf detection across saddle-node folds, closed & open 2D/3D sweeps, visualization 1D/flat grid tests, 8-param `FatigueSEIRHF` + `FatigueSIRSHF` calibration + negative $\lambda$ rejection, and vaccine safety helper edge cases.

---

## 5. Readiness & Handoff to Phase 5 (Track C: Vaccine Risk Compensation)

With Phase 4 complete and `analytical_vaccine_safety_threshold` already verified in `src/analysis.py` and `tests/test_analysis.py`, the repository is ready for **Phase 5 (Week 14, Track C)**: `notebooks/10_vaccine_risk_compensation.ipynb` evaluating `SVIRRiskCompensation` under empirical OWID vaccination rollout $\nu(t)$, mapping $(\mathcal{E}, k_V / k_S)$ contour surfaces, and verifying the perverse risk-compensation threshold $\mathcal{E}^*(M)$.
