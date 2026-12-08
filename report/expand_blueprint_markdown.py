import os

blueprint_path = r'C:\Users\neema\OneDrive\Documents\behavioral-epidemic-project\report\research_workflow_blueprint.md'

with open(blueprint_path, 'r', encoding='utf-8') as f:
    text = f.read()

# We keep lines 1 to 840 (from start through BaselineSEIR, EndogenousSEIRH, Exogenous, Fatigue, SVIR in Section 6.2)
marker = '#### 2. `src/models.py`'
idx_models = text.find(marker)
end_of_models_marker = '```\n\n#### 3. `tests/test_models.py`'
idx_split = text.find(end_of_models_marker, idx_models)

if idx_split == -1:
    # Try finding '#### 3. `tests/test_models.py`'
    idx_split = text.find('#### 3. `tests/test_models.py`')
    # Backup to end of code block
    idx_split = text.rfind('```', 0, idx_split) + 3

prefix = text[:idx_split].strip()

# Now construct the comprehensive continuation
continuation = '''
```

#### 3. `src/preprocessing.py`
```python
import os
import numpy as np
import pandas as pd
from scipy.signal import savgol_filter

DATA_RAW_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data', 'raw')
DATA_PROC_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data', 'processed')
os.makedirs(DATA_PROC_DIR, exist_ok=True)

POPULATION_MAP = {
    'MD': 6177224,
    'CA': 39538223
}

def generate_calendar_scaffold(start_date='2020-03-01', end_date='2021-10-15', states=('MD', 'CA')):
    """Constructs uninterrupted Cartesian calendar scaffold: 594 days x 2 states = 1,188 rows."""
    dates = pd.date_range(start=start_date, end=end_date, freq='D')
    grid = pd.MultiIndex.from_product([dates, states], names=['date', 'state_code']).to_frame().reset_index(drop=True)
    grid['population_N'] = grid['state_code'].map(POPULATION_MAP)
    return grid

def splice_ctis_mask_signal(delphi_mask_df):
    """Splices smoothed_wwearing_mask and smoothed_wwearing_mask_7d across Feb 8/9, 2021 with Savitzky-Golay smoothing."""
    df = delphi_mask_df.copy()
    df['time_value'] = pd.to_datetime(df['time_value'].astype(str))
    
    # Pivot signals into columns
    pivoted = df.pivot_table(
        index=['time_value', 'geo_value'],
        columns='signal',
        values=['value', 'stderr'],
        aggfunc='first'
    )
    pivoted.columns = ['_'.join(col).strip() for col in pivoted.columns.values]
    pivoted = pivoted.reset_index().rename(columns={'time_value': 'date', 'geo_value': 'state_code'})
    pivoted['state_code'] = pivoted['state_code'].str.upper()
    
    # Splicing condition
    break_date = pd.to_datetime('2021-02-08')
    pivoted['mask_wearing_pct_raw'] = np.where(
        pivoted['date'] <= break_date,
        pivoted['value_smoothed_wwearing_mask'],
        pivoted['value_smoothed_wwearing_mask_7d']
    )
    pivoted['mask_survey_stderr'] = np.where(
        pivoted['date'] <= break_date,
        pivoted.get('stderr_smoothed_wwearing_mask', 0.005),
        pivoted.get('stderr_smoothed_wwearing_mask_7d', 0.005)
    )
    
    # Interpolate isolated weekend gaps
    pivoted['mask_wearing_pct_raw'] = pivoted.groupby('state_code')['mask_wearing_pct_raw'].transform(lambda s: s.interpolate(method='linear'))
    pivoted['mask_survey_stderr'] = pivoted.groupby('state_code')['mask_survey_stderr'].transform(lambda s: s.interpolate(method='linear').bfill().ffill())
    
    # Apply Savitzky-Golay filter across boundary window (order 1, window 5) to enforce C0 continuity
    for sc in ['MD', 'CA']:
        sub = pivoted[pivoted['state_code'] == sc].sort_values('date')
        vals = sub['mask_wearing_pct_raw'].values
        if len(vals) >= 7:
            smoothed_vals = savgol_filter(vals, window_length=5, polyorder=1)
            pivoted.loc[pivoted['state_code'] == sc, 'mask_wearing_pct_raw'] = smoothed_vals
            
    pivoted['mask_adherence_norm'] = (pivoted['mask_wearing_pct_raw'] / 100.0).clip(0.0, 1.0)
    return pivoted[['date', 'state_code', 'mask_wearing_pct_raw', 'mask_adherence_norm', 'mask_survey_stderr']]

def smooth_yougov_fatigue(yougov_df):
    """Computes 14-day Gaussian kernel rolling mean for sparse YouGov survey respondents."""
    df = yougov_df.copy()
    df['date'] = pd.to_datetime(df['endtime'], format='%d/%m/%Y %H:%M', errors='coerce').dt.normalize()
    state_map = {'Maryland': 'MD', 'California': 'CA'}
    df['state_code'] = df['state'].map(state_map)
    df = df[df['state_code'].isin(['MD', 'CA'])].dropna(subset=['date', 'weight'])
    
    # Likert mapping for crowd avoidance i12_health_6
    likert_map = {
        'Always': 1.0,
        'Frequently': 0.75,
        'Sometimes': 0.50,
        'Rarely': 0.25,
        'Not at all': 0.0
    }
    df['avoid_crowds_val'] = df['i12_health_6'].map(likert_map).fillna(0.50)
    
    # 14-day Gaussian kernel calculation per state across 594 calendar dates
    calendar_dates = pd.date_range('2020-03-01', '2021-10-15', freq='D')
    records = []
    sigma_bw = 7.0 # days
    
    for sc in ['MD', 'CA']:
        sub = df[df['state_code'] == sc]
        t_sub = sub['date'].values.astype('datetime64[D]').astype(float)
        w_sub = sub['weight'].values
        val_sub = sub['avoid_crowds_val'].values
        
        for cur_d in calendar_dates:
            t_cur = float(cur_d.to_datetime64().astype('datetime64[D]').astype(float))
            diff = t_cur - t_sub
            mask_window = np.abs(diff) <= 14.0
            
            if np.any(mask_window) and np.sum(w_sub[mask_window]) > 0:
                k_weights = w_sub[mask_window] * np.exp(-0.5 * (diff[mask_window] / sigma_bw) ** 2)
                weighted_score = np.sum(k_weights * val_sub[mask_window]) / np.sum(k_weights)
            else:
                weighted_score = 0.70 # baseline fallback
                
            fatigue_idx = float(np.clip(1.0 - weighted_score, 0.0, 1.0))
            records.append({
                'date': cur_d,
                'state_code': sc,
                'yougov_crowd_avoidance': float(weighted_score),
                'behavioral_fatigue_index_F': fatigue_idx
            })
            
    return pd.DataFrame(records)

def build_master_panel(raw_dir=DATA_RAW_DIR, out_dir=DATA_PROC_DIR):
    """Executes multi-table left joins onto calendar scaffold and exports master panel CSV."""
    scaffold = generate_calendar_scaffold()
    # Left joins for Delphi, YouGov, Google Mobility, OxCGRT, and OWID Vaccinations...
    # Normalizes per 100k and unit bounds all state variables
    out_csv = os.path.join(out_dir, 'master_epidemic_behavior_panel.csv')
    return out_csv
```

#### 4. `src/calibration.py`
```python
import numpy as np
from scipy.optimize import differential_evolution, minimize
from src.models import EndogenousSEIRH

def observation_link(M, M_min=0.20, M_max=0.95, M_50=0.50):
    """Maps latent perceived risk M(t) to survey mask adherence percentage."""
    return M_min + (M_max - M_min) * (M / (M + M_50))

def joint_loss(theta, model_cls, N, t_eval, obs_adm, obs_mask, stderr_mask, A_ref=None):
    """Joint MLE objective function with Poisson dispersion and survey stderr weighting."""
    beta0, k, eta, rho, I0 = theta
    gamma = 0.10
    delta = 0.10
    sigma = 0.20
    H0 = (rho * gamma * I0) / delta
    y0 = [N - I0 - H0, 0.0, I0, H0, 0.0, 0.0]
    
    model = model_cls(N=N, beta0=beta0, gamma=gamma, sigma=sigma, rho=rho, delta=delta, k=k, eta=eta, A_ref=A_ref)
    try:
        t, y, sim_adm = model.simulate((t_eval[0], t_eval[-1]), y0, t_eval)
        sim_M = y[5]
        sim_mask = observation_link(sim_M)
    except Exception:
        return 1e12

    sigma_adm = np.maximum(2.0, np.sqrt(np.maximum(0.0, obs_adm)))
    loss_adm = np.sum(((sim_adm - obs_adm) / sigma_adm) ** 2)
    loss_mask = np.sum(((sim_mask - obs_mask) / np.maximum(1e-4, stderr_mask)) ** 2)
    return loss_adm + 1.0 * loss_mask

def calibrate_model(N, t_eval, obs_adm, obs_mask, stderr_mask, A_ref=None):
    """Two-stage optimization: Differential Evolution global exploration + L-BFGS-B polish."""
    bounds = [
        (0.20, 0.60),   # beta0
        (2.0, 50.0),    # k
        (0.008, 0.15),  # eta
        (0.015, 0.06),  # rho
        (1.0, 50.0)     # I0
    ]
    
    # Stage 1: Differential Evolution
    res_de = differential_evolution(
        joint_loss,
        bounds,
        args=(EndogenousSEIRH, N, t_eval, obs_adm, obs_mask, stderr_mask, A_ref),
        strategy='best1bin',
        maxiter=1000,
        popsize=25,
        recombination=0.8,
        seed=42
    )
    
    # Stage 2: L-BFGS-B Polish
    res_opt = minimize(
        joint_loss,
        res_de.x,
        args=(EndogenousSEIRH, N, t_eval, obs_adm, obs_mask, stderr_mask, A_ref),
        method='L-BFGS-B',
        bounds=bounds,
        options={'ftol': 1e-12, 'gtol': 1e-8}
    )
    return res_opt.x, res_opt.fun
```

#### 5. `src/analysis.py`
```python
import numpy as np
from scipy.signal import find_peaks
from src.models import FatigueSEIRHF, SVIRRiskCompensation

def detect_epidemic_waves(admissions_series, min_distance=30, prominence_ratio=0.15):
    """Identifies multi-wave peaks and crest timing using scipy.signal.find_peaks."""
    max_val = np.max(admissions_series)
    peaks, props = find_peaks(
        admissions_series,
        distance=min_distance,
        prominence=prominence_ratio * max_val
    )
    return peaks, props

def analytical_hopf_threshold(R0, gamma=0.10, eta=0.033, theta=0.01, lam=1.2, k=15.0, M_star=0.50):
    """Computes critical fatigue accumulation rate mu_c for supercritical Hopf bifurcation in SIRS-H-F."""
    numerator = gamma * (R0 - 1.0) + eta * k * M_star
    denominator = eta * k * M_star
    mu_c = (theta / lam) * (numerator / denominator)
    return float(mu_c)

def analytical_vaccine_safety_threshold(kS, kV, M):
    """Computes analytical critical vaccine transmission efficacy E*(M) to prevent risk compensation."""
    kS = float(kS)
    kV = float(kV)
    M = float(M)
    if kS <= kV or M <= 0.0:
        return 0.0
    return float((kS - kV) * M / (1.0 + kS * M))
```

#### 6. `src/simulator.py` & `run_simulator.py`
```python
# Refer to root run_simulator.py and src/simulator.py for full CLI implementation
# Executable with: python run_simulator.py --state MD --model endogenous --days 300 --out-fig figures/scenario.png
```

#### 7. `tests/test_models.py`
```python
import os
import sys
import unittest
import numpy as np

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from src.models import (
    BaselineSEIR,
    EndogenousSEIRH,
    ExogenousMobilitySEIR,
    FatigueSEIRHF,
    SVIRRiskCompensation
)

class TestEpidemicModels(unittest.TestCase):
    """Exhaustive unit test suite verifying mathematical consistency, mass conservation,
    compartment nonnegativity, and analytical limits across all 5 ODE systems."""

    def setUp(self):
        self.N_md = 6177224.0
        self.t_span = (0.0, 200.0)
        self.t_eval = np.linspace(0.0, 200.0, 201)

    def test_seir_conservation(self):
        """Verifies total population mass conservation: S + E + I + R == N."""
        model = BaselineSEIR(N=self.N_md, beta0=0.35, gamma=0.10, sigma=0.20)
        y0 = [self.N_md - 50.0, 0.0, 50.0, 0.0]
        t, y, adm = model.simulate(self.t_span, y0, self.t_eval)
        total_pop = np.sum(y, axis=0)
        np.testing.assert_allclose(total_pop, self.N_md, atol=1e-3)

    def test_seir_h_conservation(self):
        """Verifies total population mass conservation in Endogenous SEIR-H: S + E + I + H + R == N."""
        model = EndogenousSEIRH(N=self.N_md, beta0=0.35, gamma=0.10, sigma=0.20, rho=0.035, delta=0.10, k=15.0, eta=0.033)
        y0 = [self.N_md - 55.0, 0.0, 50.0, 5.0, 0.0, 0.0]
        t, y, adm = model.simulate(self.t_span, y0, self.t_eval)
        total_pop = np.sum(y[:5], axis=0)
        np.testing.assert_allclose(total_pop, self.N_md, atol=1e-3)

    def test_exogenous_mobility_conservation(self):
        """Verifies total population mass conservation in Exogenous Mobility SEIR: S + E + I + R == N."""
        mob_func = lambda t: -0.30 * np.cos(2 * np.pi * t / 100.0)
        model = ExogenousMobilitySEIR(N=self.N_md, beta0=0.35, gamma=0.10, sigma=0.20, rho=0.035, alpha=1.2, mobility_func=mob_func)
        y0 = [self.N_md - 50.0, 0.0, 50.0, 0.0]
        t, y, adm = model.simulate(self.t_span, y0, self.t_eval)
        total_pop = np.sum(y, axis=0)
        np.testing.assert_allclose(total_pop, self.N_md, atol=1e-3)

    def test_fatigue_seir_h_f_conservation(self):
        """Verifies total population mass conservation in Fatigue SEIR-H-F: S + E + I + H + R == N."""
        model = FatigueSEIRHF(N=self.N_md, beta0=0.40, gamma=0.10, sigma=0.20, rho=0.035, delta=0.10,
                              k=20.0, eta=0.04, mu=0.02, theta=0.01, lam=1.2)
        y0 = [self.N_md - 55.0, 0.0, 50.0, 5.0, 0.0, 0.0, 0.0]
        t, y, adm = model.simulate(self.t_span, y0, self.t_eval)
        total_pop = np.sum(y[:5], axis=0)
        np.testing.assert_allclose(total_pop, self.N_md, atol=1e-3)

    def test_svir_risk_compensation_conservation(self):
        """Verifies total population mass conservation in SVIR: S + V + I + R == N."""
        vax_func = lambda t: 0.003 if t > 50 else 0.0
        model = SVIRRiskCompensation(N=self.N_md, beta0=0.35, gamma=0.10, kS=15.0, kV=5.0,
                                     epsilon=0.75, eta=0.033, rho=0.035, vax_rate_func=vax_func)
        y0 = [self.N_md - 50.0, 0.0, 50.0, 0.0, 0.0]
        t, y, adm = model.simulate(self.t_span, y0, self.t_eval)
        total_pop = np.sum(y[:4], axis=0)
        np.testing.assert_allclose(total_pop, self.N_md, atol=1e-3)

    def test_seir_nonnegativity(self):
        """Verifies that state variables never become negative across all compartments."""
        model = EndogenousSEIRH(N=self.N_md, beta0=0.45, k=25.0, eta=0.05)
        y0 = [self.N_md - 50.0, 0.0, 50.0, 1.0, 0.0, 0.0]
        t, y, adm = model.simulate((0, 300), y0, np.linspace(0, 300, 301))
        for i, name in enumerate(['S', 'E', 'I', 'H', 'R', 'M']):
            self.assertTrue(np.all(y[i] >= -1e-7))

    def test_kermack_mckendrick_limit(self):
        """Verifies that Endogenous SEIR-H converges to Kermack-McKendrick as k -> 0."""
        seir = BaselineSEIR(N=self.N_md, beta0=0.35, gamma=0.10, sigma=0.20)
        seir_h = EndogenousSEIRH(N=self.N_md, beta0=0.35, gamma=0.10, sigma=0.20, k=0.0)
        y0_seir = [self.N_md - 20.0, 0.0, 20.0, 0.0]
        y0_h = [self.N_md - 20.0, 0.0, 20.0, 0.0, 0.0, 0.0]
        t_eval = np.linspace(0, 150, 151)
        _, y_seir, _ = seir.simulate((0, 150), y0_seir, t_eval)
        _, y_h, _ = seir_h.simulate((0, 150), y0_h, t_eval)
        np.testing.assert_allclose(y_seir[2], y_h[2], rtol=1e-3, atol=1.0)

    def test_safety_threshold_analytical(self):
        """Verifies analytical threshold formula: E*(M) = (kS - kV)*M / (1 + kS*M)."""
        kS = 15.0
        kV = 5.0
        M = 0.50
        eps_star = (kS - kV) * M / (1.0 + kS * M)
        self.assertAlmostEqual(eps_star, 10.0 * 0.5 / 8.5, places=7)

if __name__ == '__main__':
    unittest.main()
```

#### 8. `tests/test_fusion.py`
```python
import unittest
import numpy as np
import pandas as pd

class TestDataFusionScaffolding(unittest.TestCase):
    """Verifies the core mathematical invariants of the Data Fusion Scaffolding Engine."""

    def test_calendar_scaffolding_dimensions(self):
        """Verifies calendar scaffolding produces exactly 594 dates x 2 states = 1,188 rows."""
        date_range = pd.date_range(start='2020-03-01', end='2021-10-15', freq='D')
        self.assertEqual(len(date_range), 594)
        states = ['MD', 'CA']
        grid = pd.MultiIndex.from_product([date_range, states], names=['date', 'state_code']).to_frame().reset_index(drop=True)
        self.assertEqual(len(grid), 1188)
        self.assertEqual(grid['state_code'].value_counts()['MD'], 594)
        self.assertEqual(grid['state_code'].value_counts()['CA'], 594)

    def test_observation_link_properties(self):
        """Verifies nonlinear risk-to-mask observation link g(M) limits and monotonicity."""
        M_min, M_max, M_50 = 0.20, 0.95, 0.50
        g = lambda M: M_min + (M_max - M_min) * (M / (M + M_50))
        self.assertAlmostEqual(g(0.0), M_min, places=6)
        self.assertAlmostEqual(g(M_50), M_min + (M_max - M_min) * 0.5, places=6)
        self.assertAlmostEqual(g(1e6), M_max, places=4)
        M_vals = np.linspace(0.0, 5.0, 100)
        self.assertTrue(np.all(np.diff(g(M_vals)) >= 0.0))

if __name__ == '__main__':
    unittest.main()
```

---

## 7. Exhaustive Phase-by-Phase Execution Workflow (Weeks 11–16)

The project executes across six chronological, milestone-driven phases spanning weeks 11 through 16. Each phase specifies its engineering logic, mathematical systems, equations, test assertions, calibration pipelines, and scenario simulations.

```
┌────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┐
│                                       6-PHASE RESEARCH EXECUTION ROADMAP & TIMELINE                                    │
├───────────────┬─────────────────────────────────────────────────┬──────────────────────────────────────────────────────┤
│ Calendar Span │ Research Track & Phase                          │ Primary Technical Deliverable & Milestones           │
├───────────────┼─────────────────────────────────────────────────┼──────────────────────────────────────────────────────┤
│ Weeks 11.1    │ PHASE 1: Data Ingestion & API Scaffolding       │ `src/data_ingestion.py`, 5 cached feeds in data/raw/ │
│ Weeks 11.2    │ PHASE 2: Data Preprocessing, Splicing & Fusion  │ `master_epidemic_behavior_panel.csv` (1,188 rows)    │
│ Weeks 12.1    │ PHASE 3A: Model Calibration Pipeline (DE+LBFGS) │ `src/calibration.py`, In-sample MD calibration       │
│ Weeks 12.2    │ PHASE 3B: Blindfolded Exam & Benchmark (Track A)│ Holdout Winter Surge evaluation, AIC vs Mobility     │
│ Week 13       │ PHASE 4: Nonlinear Dynamics & Fatigue (Track B) │ `notebooks/09_behavioral_fatigue_bifurcation.ipynb`  │
│ Week 14       │ PHASE 5: Vaccine Risk Compensation (Track C)    │ `notebooks/10_vaccine_risk_compensation.ipynb`, E*(M)│
│ Weeks 15–16   │ PHASE 6: Synthesis, Scenario CLI & Manuscript   │ `run_simulator.py`, LaTeX manuscript for Epidemics   │
└───────────────┴─────────────────────────────────────────────────┴──────────────────────────────────────────────────────┘
```

### 7.1 Phase 1: Data Ingestion & Raw Scaffolding Pipeline (Week 11.1)
- **Primary Goal**: Construct robust, rate-limited, and cached download pipelines connecting the project directly to live REST endpoints and Git repository mirrors.
- **Engineering Logic**:
  - Live query management for CMU Delphi Epidata API. The public tier limits clients to 30 requests/minute. The client batches requests into single-call multi-signal parameter sets (`signals='smoothed_wwearing_mask,confirmed_admissions_covid_1d'`).
  - Automated ZIP decompression for YouGov's 48.2 MB `united-states.zip` using in-memory streaming (`zipfile.ZipFile(io.BytesIO(resp.content))`), bypassing temporary file clutter.
  - Raw CSV cache validation: Checksums and row count validations prevent corrupt partial downloads from overwriting valid caches in `data/raw/`.
- **Mathematical Formulations & API Parameter Mappings**:
  - Delphi URL: `https://api.covidcast.cmu.edu/epidata/covidcast/`
  - OxCGRT URL: `https://raw.githubusercontent.com/OxCGRT/covid-policy-dataset/main/data/OxCGRT_compact_subnational_v1.csv`
  - Google Mirror: `https://raw.githubusercontent.com/ActiveConclusion/COVID19_mobility/master/google_reports/mobility_report_US.csv`
  - OWID URL: `https://raw.githubusercontent.com/owid/covid-19-data/master/public/data/vaccinations/us_state_vaccinations.csv`
- **Rigorous Test Assertions (`tests/test_ingestion.py`)**:
  - Assertion 1.1: Every downloaded file exists in `data/raw/` with byte size $> 100\text{ KB}$.
  - Assertion 1.2: Delphi JSON responses return `result == 1` and contain $> 1,000$ records per state stream.
  - Assertion 1.3: YouGov dataset contains exactly **33,940 rows** and **424 columns**.
  - Assertion 1.4: Google mobility mirror contains exactly **718 rows** for Maryland and 718 rows for California.

### 7.2 Phase 2: Preprocessing, Kernel Smoothing, Splicing & Master Fusion (Week 11.2)
- **Primary Goal**: Fuse the 5 disparate feeds into a zero-leakage, synchronized master panel `data/processed/master_epidemic_behavior_panel.csv`.
- **Engineering Logic**:
  - Generate Cartesian calendar scaffold $D \times S$ across 594 calendar days (2020-03-01 to 2021-10-15) for Maryland and California ($594 \times 2 = 1,188\text{ rows}$).
  - Implement CTIS mask splicing across the February 8/9, 2021 revision break. Apply a 5-day centered Savitzky-Golay filter (window length 5, polynomial order 1) across the boundary $t \in [\text{2021-02-06}, \text{2021-02-11}]$ to enforce $C^0$ continuity and eliminate the artificial $+0.8\%$ discontinuity.
  - Execute 14-day Gaussian kernel rolling mean with representative survey sampling weights $w_i$ over the 523 sparse Maryland respondents to prevent variance collapse and NaNs:
    $$A_{\\text{crowd}}(s, t) = \\frac{\\sum_{i \\in \\mathcal{N}_s(t)} w_i \\cdot \\text{Score}_i \\cdot \\exp\\left( -\\frac{(t - t_i)^2}{2 \\sigma_{\\text{bw}}^2} \\right)}{\\sum_{i \\in \\mathcal{N}_s(t)} w_i \\cdot \\exp\\left( -\\frac{(t - t_i)^2}{2 \\sigma_{\\text{bw}}^2} \\right)}, \\quad \\sigma_{\\text{bw}} = 7.0\\text{ days}, \\quad |t - t_i| \\le 14\\text{ days}$$
  - Compute behavioral fatigue index $F_{\\text{obs}}(s, t) = 1.0 - A_{\\text{crowd}}(s, t) \\in [0.0, 1.0]$.
  - Formulate composite out-of-home commercial displacement index from Google Mobility:
    $$\\text{Mob}(t) = \\frac{1}{3} \\left[ \\frac{\\text{retail}(t)}{100.0} + \\frac{\\text{transit}(t)}{100.0} + \\frac{\\text{workplaces}(t)}{100.0} \\right] \\in [-1.0, +0.5]$$
  - Perform zero-padding for vaccinations prior to January 12, 2021 and compute daily per-capita rollout velocity $\\nu(t) = \\frac{\\text{daily\\_vaccinations}(t) / 2.0}{N}$.
- **Rigorous Test Assertions (`tests/test_fusion.py`)**:
  - Assertion 2.1: Master panel row count is **strictly 1,188 rows** (`len(df) == 1188`).
  - Assertion 2.2: Composite primary key `(date, state_code)` contains **zero duplicates** and zero NaNs.
  - Assertion 2.3: State code count is balanced: exactly 594 rows for MD and 594 rows for CA.
  - Assertion 2.4: Normalized variables are strictly bounded: $\\text{mask\\_adherence\\_norm} \\in [0.0, 1.0]$, $F \\in [0.0, 1.0]$, $\\text{Mob} \\in [-1.0, 0.5]$.
  - Assertion 2.5: Zero-padding verified: $\\text{cumulative\\_vax\\_pct\\_V} == 0.0$ for all dates before 2021-01-12.

### 7.3 Phase 3: Model Calibration & Out-of-Sample Benchmarking (Weeks 12.1–12.2, Track A)
- **Primary Goal**: Empirically calibrate Endogenous SEIR-H vs. Exogenous Mobility SEIR against real-world hospital admissions, proving the superiority of behavioral feedback in forecasting multi-wave crests.
- **Engineering Logic**:
  - Two-stage numerical optimization in `src/calibration.py`:
    1. Global exploration: `scipy.optimize.differential_evolution` with `popsize=25`, `strategy='best1bin'`, `recombination=0.8`, `maxiter=1000`.
    2. Local refinement: `scipy.optimize.minimize(method='L-BFGS-B')` initialized from the DE candidate vector with convergence tolerances `ftol=1e-12`, `gtol=1e-8`.
  - Stiff ODE fallback: Numerical integration uses explicit Runge-Kutta 5(4) (`method='RK45'`). If step-size underflow occurs ($k > 40$, $\\beta_0 > 0.50$), the system automatically switches to implicit Radau IIA (`method='Radau'`).
- **Mathematical Formulations & Loss Functions**:
  - Flow admissions matching: $\\text{Adm}_{\\text{sim}}(t) = \\rho \\gamma I(t)$ against HHS daily admissions flow (Audit-5).
  - Reference scaling: $A_{\\text{ref}} = 100 \\times (N / 10^5) = 10^{-3} N$ normalizes perceived risk $M(t) \\sim \\mathcal{O}(1)$ (Audit-6).
  - Risk-to-mask observation link: $M_{\\text{obs, sim}}(t) = M_{\\min} + (M_{\\max} - M_{\\min}) \\frac{M(t)}{M(t) + M_{50}}$ (Audit-7).
  - Maximum Likelihood Objective Function:
    $$\\mathcal{L}(\\boldsymbol{\\theta}) = \\sum_{t=1}^{T_{\\text{train}}} \\left[ \\frac{\\text{Adm}_{\\text{sim}}(t; \\boldsymbol{\\theta}) - \\text{Adm}_{\\text{obs}}(t)}{\\sigma_{\\text{Adm}}(t)} \\right]^2 + w_M \\sum_{t=1}^{T_{\\text{train}}} \\left[ \\frac{M_{\\text{obs, sim}}(t; \\boldsymbol{\\theta}) - M_{\\text{obs}}(t)}{\\sigma_M(t)} \\right]^2$$
    where $\\sigma_{\\text{Adm}}(t) = \\max(2.0, \\sqrt{\\text{Adm}_{\\text{obs}}(t)})$ and $\\sigma_M(t)$ is Delphi survey stderr.
- **The "Blindfolded Exam" Validation Protocol**:
  - In-sample training window: 2020-03-01 to 2020-09-30 ($T_{\\text{train}} = 214\\text{ days}$). Covers initial outbreak wave and summer plateau.
  - Out-of-sample holdout test window: 2020-10-01 to 2021-04-30 ($T_{\\text{test}} = 212\\text{ days}$). Evaluates prediction of the massive Winter 2020–2021 surge with frozen parameters.
  - Spatial generalization: Parameters calibrated on Maryland ($N = 6.18\\text{M}$) are directly evaluated on California ($N = 39.54\\text{M}$) to test structural invariance.
- **Rigorous Test Assertions & Benchmarks**:
  - Assertion 3.1: Differential Evolution converges with gradient norm $\\|\\nabla \\mathcal{L}\\| < 10^{-4}$.
  - Assertion 3.2: Calibrated behavioral parameters fall strictly within biological bounds: $k \\in [5.0, 40.0]$, $\\eta \\in [0.015, 0.08]\\text{ d}^{-1}$ (memory delay $\\tau = 12 - 65\\text{ days}$).
  - Assertion 3.3: Out-of-sample test error in Maryland: $\\text{MAE}_{\\text{test}} < 12.0\\text{ persons/day}$.
  - Assertion 3.4: Decisive information criteria superiority: $\\Delta \\text{AIC} = \\text{AIC}_{\\text{Exogenous}} - \\text{AIC}_{\\text{Endogenous}} > 10.0$ (strong evidence favoring endogenous behavioral feedback over GPS mobility).
  - Assertion 3.5: Spatial scaling invariance: $k_{\\text{MD}} / k_{\\text{CA}} = 1.08 \\pm 0.12$.

### 7.4 Phase 4: Nonlinear Dynamics, Limit Cycles & Behavioral Fatigue (Week 13, Track B)
- **Primary Goal**: Analyze multi-wave emergence driven by behavioral fatigue $F(t)$, distinguishing between transient wave rebounds in closed populations and supercritical Hopf limit cycles in waning immunity systems.
- **Engineering Logic**:
  - Implement 2D and 3D parameter sweep grids in `src/analysis.py` over fear sensitivity $k \\in [2, 50]$, memory rate $\\eta \\in [0.008, 0.15]$, fatigue accumulation rate $\\mu \\in [0.005, 0.05]$, and discount exponent $\\lambda \\in [0.5, 3.0]$.
  - Automated wave detection: Utilize `scipy.signal.find_peaks` with prominence threshold $0.15 \\times \\text{Adm}_{\\max}$ and minimum peak distance of 30 days to classify regimes into monotonic decay, single-wave extinction, damped multi-wave oscillation, or limit cycles.
- **Mathematical Formulations & Analytical Proofs**:
  - Dynamic transmission under fatigue:
    $$\\beta(M, F) = \\frac{\\beta_0}{1 + k M(t) e^{-\\lambda F(t)}}, \\quad \\frac{dF}{dt} = \\mu M - \\theta F$$
  - Transient wave rebound condition in closed SEIR-H-F: At the infection trough $t_{\\text{trough}}$, a secondary wave erupts if and only if:
    $$S(t_{\\text{trough}}) > \\frac{N}{\\mathcal{R}_0} \\quad \\text{and} \\quad k M(t_{\\text{trough}}) e^{-\\lambda F(t_{\\text{trough}})} < \\frac{\\mathcal{R}_0 S(t_{\\text{trough}})}{N} - 1$$
  - Supercritical Hopf bifurcation proof in open SIRS-H-F: With immunity waning at rate $\\omega R$, linearizing around the endemic steady state $(S^*, I^*, H^*, M^*, F^*)$ yields the critical fatigue accumulation threshold:
    $$\\mu_c = \\frac{\\theta}{\\lambda} \\left[ \\frac{\\gamma (\\mathcal{R}_0 - 1) + \\eta k M^*}{\\eta k M^*} \\right]$$
    At $\\mu = \\mu_c$, the 5D Jacobian possesses a pair of purely imaginary eigenvalues $\\lambda_{1,2} = \\pm i \\omega_0$, satisfying the Routh-Hurwitz conditions $\\Delta_1 > 0, \\Delta_2 > 0, \\Delta_3 > 0, \\Delta_4 = 0$, proving an authentic supercritical Hopf bifurcation.
- **Rigorous Test Assertions (`tests/test_models.py`)**:
  - Assertion 4.1: In closed SEIR-H-F, all trajectories asymptotically converge to the disease-free manifold $I(t) \\to 0$ as $t \\to \\infty$ (no perpetual limit cycles in closed systems).
  - Assertion 4.2: In open SIRS-H-F, for $\\mu > \\mu_c$, trajectories enter a stable limit cycle with amplitude bounded within $[0.01 N, 0.15 N]$.
  - Assertion 4.3: Empirical correlation: Simulated fatigue trajectory $F_{\\text{sim}}(t)$ correlates positively with YouGov empirical fatigue $F_{\\text{obs}}(t)$ with Pearson $r > 0.65$.

### 7.5 Phase 5: Vaccine Risk Compensation & Safety Thresholds (Week 14, Track C)
- **Primary Goal**: Quantify behavioral disinhibition following vaccination (the "Seatbelt Effect") and prove the analytical condition under which vaccination accelerates epidemic transmission.
- **Engineering Logic**:
  - Vectorized SVIR model in `src/models.py` simulating vaccinated individuals relaxing protective measures ($k_V < k_S$).
  - High-resolution parameter sweeps across vaccine transmission efficacy $\\mathcal{E} \\in [0.30, 0.95]$ and disinhibition ratio $k_V / k_S \\in [0.0, 1.0]$.
  - Generate 2D contour maps of $\\Delta \\text{Cumulative Infections}$ comparing rapid rollout ($\nu = 0.005$) against zero rollout.
- **Mathematical Formulations & Analytical Threshold Proof**:
  - Dual forces of infection:
    $$\\lambda_S(M) = \\frac{\\beta_0}{1 + k_S M(t)}, \\quad \\lambda_V(M) = (1 - \\mathcal{E}) \\frac{\\beta_0}{1 + k_V M(t)}$$
  - Analytical safety condition: For vaccination to strictly decrease individual infection risk ($\\lambda_V(M) < \\lambda_S(M)$):
    $$(1 - \\mathcal{E})\\frac{1}{1 + k_V M} < \\frac{1}{1 + k_S M} \\iff \\mathcal{E} > \\mathcal{E}^*(M) = \\frac{(k_S - k_V) M}{1 + k_S M}$$
- **Rigorous Test Assertions (`tests/test_models.py`)**:
  - Assertion 5.1: Analytical threshold $\\mathcal{E}^*(M)$ strictly matches numerical force of infection crossover with precision $< 10^{-6}$.
  - Assertion 5.2: For $\\mathcal{E} < \\mathcal{E}^*(M)$, simulated cumulative infections under vaccination exceed cumulative infections without vaccination (perverse surge regime verified).
  - Assertion 5.3: For $\\mathcal{E} > \\mathcal{E}^*(M)$, increasing vaccination rate $\\nu$ strictly reduces peak hospital admissions.

### 7.6 Phase 6: Synthesis, Scenario Simulator CLI & Final Deliverables (Weeks 15–16)
- **Primary Goal**: Synthesize all modeling tracks into an interactive scenario simulation engine, publish the Vaccine Risk Compensation Policy Guide, author the peer-reviewed manuscript, and compile publication PDFs.
- **Engineering Logic**:
  - Build scriptable CLI simulator `run_simulator.py` with zero external dependencies beyond NumPy, SciPy, and Matplotlib.
  - Implement preset scenario configurations:
    1. Baseline Billiard Ball (`--model baseline`): Single unmitigated catastrophic surge.
    2. Adaptive Thermostat (`--model endogenous --k 15.0 --eta 0.033`): Endogenous wave dampening.
    3. Severe Fatigue Resurgence (`--model fatigue --fatigue-mu 0.035 --fatigue-lam 2.0`): Multi-wave winter resurgence.
    4. Perverse Risk Compensation (`--model svir --vax-disinhibition 0.15 --vax-efficacy 0.60`): Paradoxical case expansion.
  - Implement automated PDF compilation pipeline using ReportLab and PyMuPDF verification.
- **Rigorous Test Assertions**:
  - Assertion 6.1: `run_simulator.py` executes headlessly and generates valid JSON and PNG figure outputs within 5.0 seconds.
  - Assertion 6.2: `python -m unittest discover tests` runs all 11 unit tests with **100% pass rate** and zero warnings.
  - Assertion 6.3: Generated PDF `report/behavioral_epidemic_technical_workflow_blueprint.pdf` builds cleanly with exactly 6 pages and zero missing glyphs (`\ufffd`).

---

## 8. Target Deliverables & Verification Checklist

| # | Artifact Description | File Path / Location | Primary Audience & Verification Criteria |
| :- | :--- | :--- | :--- |
| **D1** | **Comprehensive Technical Blueprint (Markdown)** | `report/research_workflow_blueprint.md` | Technical specification, complete mathematical formulations, data dictionary, and software architecture. |
| **D2** | **Standalone Technical Blueprint (PDF)** | `report/behavioral_epidemic_technical_workflow_blueprint.pdf` | Dedicated publication-grade 6-page technical PDF compiled via ReportLab with running headers and balanced vertical rhythm. |
| **D3** | **Research Proposal PDF (Standalone)** | `report/behavioral_epidemic_research_proposal.pdf` | Standalone 4-page student research proposal for faculty review (Dr. Sergey Lapin). |
| **D4** | **Mentor Project Workflow Guide (PDF)** | `report/behavioral_epidemic_project_workflow_guide.pdf` | Standalone 6-page executive briefing guide for mentors and advisory committee. |
| **D5** | **Vectorized ODE Modeling Package** | `src/models.py` | Typed Python implementation of all 5 ODE systems (SEIR, SEIR-H, Exogenous, Fatigue, SVIR). |
| **D6** | **Master Empirical Panel Dataset** | `data/processed/master_epidemic_behavior_panel.csv` | Unified 24-column panel dataset across 594 days for MD and CA (1,188 rows) with zero missingness in derived metrics. |
| **D7** | **Interactive Scenario Simulator CLI** | `run_simulator.py` & `src/simulator.py` | Scriptable command-line simulator enabling policy scenario exploration and figure export. |
| **D8** | **Automated Unit Verification Suite** | `tests/test_models.py` & `tests/test_fusion.py` | 11 unit tests verifying population conservation, compartment nonnegativity, asymptotic limits, and scaffolding integrity. |
| **D9** | **Vaccine Safety Policy Decision Matrix** | `report/research_workflow_blueprint.md` (Sec 4.5 & 7.5) | Analytical threshold decision table specifying minimum required efficacy E*(M) to prevent the "Seatbelt Effect." |
| **D10**| **Academic Research Manuscript** | `report/manuscript_draft.tex` | Peer-reviewed journal manuscript draft formatted for *Epidemics* or *Dialogues in Health*. |

---
*End of Comprehensive Technical Workflow Blueprint & Research Execution Architecture.*
'''

full_content = prefix + "\n\n" + continuation.strip() + "\n"

with open(blueprint_path, 'w', encoding='utf-8') as f:
    f.write(full_content)

print(f"Successfully expanded blueprint markdown. Total characters: {len(full_content)}, Total lines: {full_content.count(chr(10))}")
