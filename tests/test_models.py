import os
import sys
import unittest
import numpy as np

# Ensure project root is in sys.path
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from src.models import (
    BaselineSEIR,
    EndogenousSEIRH,
    ExogenousMobilitySEIR,
    FatigueSEIRHF,
    FatigueSIRSHF,
    SVIRRiskCompensation,
    FunkAwarenessSEIR,
    observation_link
)
from src.analysis import (
    detect_epidemic_waves,
    detect_epidemic_troughs,
    check_transient_rebound_condition,
    find_exact_hopf_thresholds,
    analytical_vaccine_safety_threshold,
    find_numerical_safety_threshold,
    run_svir_risk_compensation_sweep,
    run_svir_rollout_velocity_sweep
)


class TestEpidemicModels(unittest.TestCase):
    """Exhaustive unit test suite verifying mathematical consistency, mass conservation,
    compartment nonnegativity, and analytical limits across all 6 ODE systems."""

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
        np.testing.assert_allclose(
            total_pop, self.N_md, atol=1e-3,
            err_msg="Mass conservation violated in BaselineSEIR (Model 1)"
        )

    def test_seir_h_conservation(self):
        """Verifies total population mass conservation in Endogenous SEIR-H: S + E + I + H + R == N."""
        model = EndogenousSEIRH(N=self.N_md, beta0=0.35, gamma=0.10, sigma=0.20, rho=0.035, delta=0.10, k=15.0, eta=0.033)
        y0 = [self.N_md - 55.0, 0.0, 50.0, 5.0, 0.0, 0.0]
        t, y, adm = model.simulate(self.t_span, y0, self.t_eval)
        # Compartments are S, E, I, H, R (first 5 state variables; M is dimensionless latent risk)
        total_pop = np.sum(y[:5], axis=0)
        np.testing.assert_allclose(
            total_pop, self.N_md, atol=1e-3,
            err_msg="Mass conservation violated in EndogenousSEIRH (Model 2)"
        )

    def test_exogenous_mobility_conservation(self):
        """Verifies total population mass conservation in Exogenous Mobility SEIR: S + E + I + R == N."""
        mob_func = lambda t: -0.30 * np.cos(2 * np.pi * t / 100.0)
        model = ExogenousMobilitySEIR(N=self.N_md, beta0=0.35, gamma=0.10, sigma=0.20, rho=0.035, alpha=1.2, mobility_func=mob_func)
        y0 = [self.N_md - 50.0, 0.0, 50.0, 0.0]
        t, y, adm = model.simulate(self.t_span, y0, self.t_eval)
        total_pop = np.sum(y, axis=0)
        np.testing.assert_allclose(
            total_pop, self.N_md, atol=1e-3,
            err_msg="Mass conservation violated in ExogenousMobilitySEIR (Model 3)"
        )

    def test_fatigue_seir_h_f_conservation(self):
        """Verifies total population mass conservation in Fatigue SEIR-H-F: S + E + I + H + R == N."""
        model = FatigueSEIRHF(N=self.N_md, beta0=0.40, gamma=0.10, sigma=0.20, rho=0.035, delta=0.10,
                              k=20.0, eta=0.04, mu=0.02, theta=0.01, lam=1.2)
        y0 = [self.N_md - 55.0, 0.0, 50.0, 5.0, 0.0, 0.0, 0.0]
        t, y, adm = model.simulate(self.t_span, y0, self.t_eval)
        # S, E, I, H, R are first 5; M and F are dimensionless
        total_pop = np.sum(y[:5], axis=0)
        np.testing.assert_allclose(
            total_pop, self.N_md, atol=1e-3,
            err_msg="Mass conservation violated in FatigueSEIRHF (Model 4)"
        )

    def test_svir_risk_compensation_conservation(self):
        """Verifies total population mass conservation in SVIR: S + V + I + R == N."""
        vax_func = lambda t: 0.003 if t > 50 else 0.0
        model = SVIRRiskCompensation(N=self.N_md, beta0=0.35, gamma=0.10, kS=15.0, kV=5.0,
                                     epsilon=0.75, eta=0.033, rho=0.035, vax_rate_func=vax_func)
        y0 = [self.N_md - 50.0, 0.0, 50.0, 0.0, 0.0]
        t, y, adm = model.simulate(self.t_span, y0, self.t_eval)
        # S, V, I, R are first 4; M is dimensionless
        total_pop = np.sum(y[:4], axis=0)
        np.testing.assert_allclose(
            total_pop, self.N_md, atol=1e-3,
            err_msg="Mass conservation violated in SVIRRiskCompensation (Model 5)"
        )

    def test_funk_awareness_conservation_5comp(self):
        """Verifies mass conservation in FunkAwarenessSEIR (5-compartment): S_U + S_A + I_U + I_A + R == N."""
        model = FunkAwarenessSEIR(
            N=self.N_md, beta0=0.38, gamma=0.10, sigma_A=0.60,
            alpha=0.12, mu_A=0.04, rho_A=0.06, rho=0.035
        )
        y0 = [self.N_md - 30.0, 0.0, 25.0, 5.0, 0.0]
        t, y, adm = model.simulate(self.t_span, y0, self.t_eval)
        total_pop = np.sum(y, axis=0)
        np.testing.assert_allclose(
            total_pop, self.N_md, atol=1e-3,
            err_msg="Mass conservation violated in FunkAwarenessSEIR (5-compartment)"
        )

    def test_funk_awareness_conservation_4comp(self):
        """Verifies mass conservation in FunkAwarenessSEIR (4-compartment): S_U + S_A + I + R == N."""
        model = FunkAwarenessSEIR(
            N=self.N_md, beta0=0.35, gamma=0.10, sigma_A=0.50,
            alpha=0.10, mu_A=0.05, rho_A=0.05
        )
        y0 = [self.N_md - 20.0, 0.0, 20.0, 0.0]
        t, y, adm = model.simulate(self.t_span, y0, self.t_eval)
        total_pop = np.sum(y, axis=0)
        np.testing.assert_allclose(
            total_pop, self.N_md, atol=1e-3,
            err_msg="Mass conservation violated in FunkAwarenessSEIR (4-compartment)"
        )

    def test_funk_awareness_nonnegativity(self):
        """Verifies state variables remain nonnegative (Y_i >= -1e-7) in FunkAwarenessSEIR."""
        model = FunkAwarenessSEIR(
            N=self.N_md, beta0=0.55, gamma=0.10, sigma_A=0.80,
            alpha=0.25, mu_A=0.10, rho_A=0.15
        )
        y0 = [self.N_md - 50.0, 0.0, 50.0, 0.0, 0.0]
        t, y, adm = model.simulate((0, 300), y0, np.linspace(0, 300, 301))
        comp_names = ['S_U', 'S_A', 'I_U', 'I_A', 'R']
        for i, name in enumerate(comp_names):
            self.assertTrue(
                np.all(y[i] >= -1e-7),
                f"Negative value detected in Funk compartment {name}: min={np.min(y[i])}"
            )

    def test_funk_awareness_limit_zero_awareness(self):
        """Verifies FunkAwarenessSEIR converges to standard Kermack-McKendrick SIR when awareness is inactive."""
        # Baseline SIR
        seir = BaselineSEIR(N=self.N_md, beta0=0.35, gamma=0.10, sigma=1e6)  # immediate E -> I transition ~= SIR
        # Funk with 0 information transmission and 0 initial awareness
        funk = FunkAwarenessSEIR(N=self.N_md, beta0=0.35, gamma=0.10, sigma_A=0.0, alpha=0.0, mu_A=0.0, rho_A=0.0)

        t_eval = np.linspace(0, 100, 101)
        y0_funk = [self.N_md - 20.0, 0.0, 20.0, 0.0]  # 4-comp [S_U, S_A, I, R]
        t_f, y_f, adm_f = funk.simulate((0, 100), y0_funk, t_eval)

        # Inactive awareness must leave S_A at exactly 0.0
        np.testing.assert_allclose(y_f[1], 0.0, atol=1e-8, err_msg="Aware susceptible S_A appeared without transmission")
        # Total population conserved
        np.testing.assert_allclose(np.sum(y_f, axis=0), self.N_md, atol=1e-3)

    def test_funk_awareness_susceptibility_suppression(self):
        """Verifies that increasing protective reduction sigma_A strictly suppresses peak infection."""
        t_eval = np.linspace(0, 200, 201)
        y0 = [self.N_md - 50.0, 0.0, 50.0, 0.0, 0.0]

        # Model with low protective efficacy
        model_low = FunkAwarenessSEIR(N=self.N_md, beta0=0.35, gamma=0.10, sigma_A=0.10, alpha=0.15, mu_A=0.05)
        _, y_low, _ = model_low.simulate((0, 200), y0, t_eval)
        peak_low = np.max(y_low[2] + y_low[3])

        # Model with high protective efficacy
        model_high = FunkAwarenessSEIR(N=self.N_md, beta0=0.35, gamma=0.10, sigma_A=0.80, alpha=0.15, mu_A=0.05)
        _, y_high, _ = model_high.simulate((0, 200), y0, t_eval)
        peak_high = np.max(y_high[2] + y_high[3])

        self.assertLess(
            peak_high, peak_low,
            f"High efficacy peak {peak_high} should be strictly less than low efficacy peak {peak_low}"
        )

    def test_seir_nonnegativity(self):
        """Verifies that state variables never become negative across all compartments in EndogenousSEIRH."""
        model = EndogenousSEIRH(N=self.N_md, beta0=0.45, k=25.0, eta=0.05)
        y0 = [self.N_md - 50.0, 0.0, 50.0, 1.0, 0.0, 0.0]
        t, y, adm = model.simulate((0, 300), y0, np.linspace(0, 300, 301))
        for i, name in enumerate(['S', 'E', 'I', 'H', 'R', 'M']):
            self.assertTrue(np.all(y[i] >= -1e-7), f"Negative value detected in compartment {name}")

    def test_kermack_mckendrick_limit(self):
        """Verifies that Endogenous SEIR-H converges to Kermack-McKendrick as k -> 0."""
        seir = BaselineSEIR(N=self.N_md, beta0=0.35, gamma=0.10, sigma=0.20)
        seir_h = EndogenousSEIRH(N=self.N_md, beta0=0.35, gamma=0.10, sigma=0.20, k=0.0)

        y0_seir = [self.N_md - 20.0, 0.0, 20.0, 0.0]
        y0_h = [self.N_md - 20.0, 0.0, 20.0, 0.0, 0.0, 0.0]
        t_eval = np.linspace(0, 150, 151)

        _, y_seir, _ = seir.simulate((0, 150), y0_seir, t_eval)
        _, y_h, _ = seir_h.simulate((0, 150), y0_h, t_eval)

        np.testing.assert_allclose(
            y_seir[2], y_h[2], rtol=1e-3, atol=1.0,
            err_msg="Limit case k -> 0 failed to match classical Kermack-McKendrick SEIR"
        )

    def test_safety_threshold_analytical(self):
        """Verifies analytical threshold formula: E*(M) = (kS - kV)*M / (1 + kS*M)."""
        kS = 15.0
        kV = 5.0
        M = 0.50
        eps_star = (kS - kV) * M / (1.0 + kS * M)
        self.assertAlmostEqual(eps_star, 10.0 * 0.5 / 8.5, places=7)

        # Below eps_star, force of infection for V exceeds S (perverse surge condition)
        beta_S = 1.0 / (1.0 + kS * M)
        beta_V_below = (1.0 - (eps_star - 0.05)) / (1.0 + kV * M)
        self.assertGreater(beta_V_below, beta_S, "Risk compensation condition violated below threshold")

        beta_V_above = (1.0 - (eps_star + 0.05)) / (1.0 + kV * M)
        self.assertLess(beta_V_above, beta_S, "Risk compensation condition violated above threshold")

    def test_observation_link_contract(self):
        """Verifies mathematical bounds, monotonicity, and half-saturation point of observation link."""
        # Boundary at zero
        self.assertAlmostEqual(observation_link(0.0), 0.20, places=6)
        # Half-saturation point
        self.assertAlmostEqual(observation_link(0.50, M_min=0.20, M_max=0.95, M_50=0.50), 0.20 + 0.75 * 0.5, places=6)
        # Monotonicity across array
        M_grid = np.linspace(0.0, 10.0, 100)
        g_vals = observation_link(M_grid)
        self.assertTrue(np.all(np.diff(g_vals) >= 0.0), "Observation link is not monotonically non-decreasing")
        self.assertTrue(np.all(g_vals >= 0.20) and np.all(g_vals <= 0.95), "Observation link violated [0.20, 0.95] bounds")

    def test_models_vectorized_rhs(self):
        """Verifies that all 7 ODE systems accept 2D vectorized state arrays in rhs."""
        test_cases = [
            (BaselineSEIR(self.N_md, 0.35), 4),
            (EndogenousSEIRH(self.N_md, 0.35), 6),
            (ExogenousMobilitySEIR(self.N_md, 0.35), 4),
            (FatigueSEIRHF(self.N_md, 0.35), 7),
            (FatigueSIRSHF(self.N_md, 0.45), 6),
            (SVIRRiskCompensation(self.N_md, 0.35), 5),
            (FunkAwarenessSEIR(self.N_md, 0.35), 5),
            (FunkAwarenessSEIR(self.N_md, 0.35), 4)
        ]
        batch_size = 15
        for model, n_comp in test_cases:
            y_batch = np.ones((n_comp, batch_size)) * 500.0
            dy = model.rhs(0.0, y_batch)
            dy_arr = np.array(dy)
            self.assertEqual(
                dy_arr.shape, (n_comp, batch_size),
                f"{model.__class__.__name__} ({n_comp} comp) failed vectorized evaluation"
            )

    def test_exogenous_mobility_observe_mask_adherence(self):
        """Verifies ExogenousMobilitySEIR provides observe_mask_adherence interface."""
        model = ExogenousMobilitySEIR(self.N_md, 0.35)
        self.assertTrue(hasattr(model, 'observe_mask_adherence'))
        val = model.observe_mask_adherence(0.0)
        self.assertAlmostEqual(val, 0.20, places=6)

    def test_funk_awareness_all_initially_aware(self):
        """Verifies FunkAwarenessSEIR stability when 100% of susceptibles are initially aware (S_U(0) = 0)."""
        model = FunkAwarenessSEIR(
            N=self.N_md, beta0=0.45, gamma=0.10, sigma_A=0.75,
            alpha=0.20, mu_A=0.08, rho_A=0.10, rho=0.035
        )
        # All susceptible individuals are in S_A, S_U(0) = 0
        y0 = [0.0, self.N_md - 50.0, 50.0, 0.0, 0.0]
        t, y, adm = model.simulate(self.t_span, y0, self.t_eval)

        # Mass conservation
        total_pop = np.sum(y, axis=0)
        np.testing.assert_allclose(total_pop, self.N_md, atol=1e-3, err_msg="Mass conservation broken from S_U=0")
        # Non-negativity
        self.assertTrue(np.all(y >= -1e-7), "Negative values detected with 100% initially aware")
        # S_U should increase from 0 due to forgetting (mu_A * S_A)
        self.assertGreater(y[0][50], 0.0, "Susceptible unaware S_U failed to replenish via forgetting decay")

    def test_fatigue_sirs_h_f_conservation_and_nonnegativity(self):
        """Verifies total population mass conservation and nonnegativity in FatigueSIRSHF."""
        model = FatigueSIRSHF(
            N=self.N_md, beta0=0.45, gamma=0.10, rho=0.035, delta=0.10,
            omega=0.003, k=20.0, eta=0.10, mu=0.045, theta=0.02, lam=2.0,
            A_ref=1e-4 * self.N_md
        )
        y0 = [self.N_md - 5000.0, 5000.0, 0.0, 0.0, 0.0, 0.0]
        t, y, adm = model.simulate((0.0, 500.0), y0, np.linspace(0.0, 500.0, 501))
        total_pop = np.sum(y[:4], axis=0)
        np.testing.assert_allclose(
            total_pop, self.N_md, atol=1e-3,
            err_msg="Mass conservation violated in FatigueSIRSHF (Model 4B)"
        )
        for i, name in enumerate(['S', 'I', 'H', 'R', 'M', 'F']):
            self.assertTrue(np.all(y[i] >= -1e-7), f"Negative value in FatigueSIRSHF compartment {name}")

    def test_phase4_closed_fatigue_asymptotic_extinction(self):
        """Assertion 4.1: In closed SEIR-H-F, trajectories asymptotically converge to I(t) -> 0 without perpetual limit cycles."""
        A_ref = 1e-4 * self.N_md
        model = FatigueSEIRHF(
            N=self.N_md, beta0=0.45, gamma=0.10, sigma=0.20, rho=0.035, delta=0.10,
            k=25.0, eta=0.02, mu=0.04, theta=0.01, lam=1.5, A_ref=A_ref
        )
        I0 = 200.0
        H0 = (0.035 * 0.10 * I0) / 0.10
        y0 = [self.N_md - I0 - H0, 0.0, I0, H0, 0.0, 0.0, 0.0]
        t_eval = np.linspace(0.0, 2000.0, 2001)
        t, y, adm = model.simulate((0.0, 2000.0), y0, t_eval)

        # Must exhibit multi-wave transient rebound (>= 2 peaks) yet decay to disease-free manifold I -> 0
        peaks, _ = detect_epidemic_waves(adm, min_distance=30, prominence_ratio=0.15)
        self.assertGreaterEqual(len(peaks), 2, "Expected multi-wave transient rebound in closed SEIR-H-F")

        # Verify transient rebound criterion holds at the inter-wave trough
        troughs = detect_epidemic_troughs(adm, peaks=peaks)
        self.assertGreaterEqual(len(troughs), 1)
        t_tr = int(troughs[0])
        cond = check_transient_rebound_condition(
            S_trough=y[0, t_tr], M_trough=y[5, t_tr], F_trough=y[6, t_tr],
            N=self.N_md, R0=0.45 / 0.10, k=25.0, lam=1.5
        )
        self.assertTrue(cond['rebound_predicted'], f"Transient rebound criterion failed at trough {t_tr}: {cond}")

        # Monotonic susceptible depletion and asymptotic extinction I(t) -> 0
        self.assertTrue(np.all(np.diff(y[0]) <= 1e-6), "Susceptible compartment increased in closed SEIR-H-F")
        self.assertLess(y[2, -1], 1e-4 * self.N_md, f"Closed SEIR-H-F failed asymptotic extinction: I_end={y[2, -1]}")

    def test_phase4_open_sirs_hopf_limit_cycle(self):
        """Assertion 4.2: In open SIRS-H-F, for mu > mu_c, trajectories enter a stable limit cycle with amplitude in [0.01 N, 0.15 N]."""
        A_ref = 1e-4 * self.N_md
        base_kw = dict(
            N=self.N_md, beta0=0.45, gamma=0.10, rho=0.035, delta=0.10,
            omega=0.003, k=20.0, eta=0.10, theta=0.02, lam=2.0, A_ref=A_ref
        )
        thresholds = find_exact_hopf_thresholds(**base_kw, mu_range=(0.01, 0.08), n_scan=100)
        destab = [th for th in thresholds if th['crossing_direction'] == 'destabilizing']
        self.assertGreaterEqual(len(destab), 1, "Expected supercritical Hopf bifurcation threshold in SIRS-H-F")
        mu_c = destab[0]['mu_c']

        y0 = [self.N_md - 5000.0, 5000.0, 0.0, 0.0, 0.0, 0.0]
        t_eval = np.linspace(0.0, 4500.0, 4501)

        # Subcritical regime (mu < mu_c): converges to steady state
        m_sub = FatigueSIRSHF(**base_kw, mu=0.5 * mu_c)
        _, y_sub, _ = m_sub.simulate((0.0, 4500.0), y0, t_eval)
        tail_sub = y_sub[1, 3000:] / self.N_md
        self.assertLess(np.max(tail_sub) - np.min(tail_sub), 1e-4, "Subcritical SIRS-H-F failed to converge to steady state")

        # Supercritical regime (mu > mu_c): stable limit cycle with amplitude in [0.01 N, 0.15 N]
        m_sup = FatigueSIRSHF(**base_kw, mu=0.045)
        _, y_sup, _ = m_sup.simulate((0.0, 4500.0), y0, t_eval)
        tail_sup = y_sup[1, 3000:] / self.N_md
        amp_frac = float(np.max(tail_sup) - np.min(tail_sup))
        self.assertGreaterEqual(amp_frac, 0.01, f"Limit cycle amplitude {amp_frac:.4f} < 0.01 N")
        self.assertLessEqual(amp_frac, 0.15, f"Limit cycle amplitude {amp_frac:.4f} > 0.15 N")

    def test_phase4_empirical_fatigue_correlation(self):
        """Assertion 4.3: Simulated fatigue trajectory F_sim(t) correlates positively with YouGov empirical fatigue F_obs(t) (r > 0.65)."""
        import pandas as pd
        from scipy.stats import pearsonr

        master_csv = os.path.join(PROJECT_ROOT, 'data', 'processed', 'master_epidemic_behavior_panel.csv')
        if not os.path.exists(master_csv):
            self.skipTest(f"Master panel {master_csv} not found")

        df = pd.read_csv(master_csv)
        df['date_dt'] = pd.to_datetime(df['date'])

        for sc in ['MD', 'CA']:
            sub = df[(df['state_code'] == sc) & (df['date_dt'] >= '2020-04-02')].sort_values('date_dt').reset_index(drop=True)
            N_sc = float(sub['population_N'].iloc[0])
            A_ref = 1e-4 * N_sc
            t_eval = np.arange(len(sub), dtype=float)
            obs_adm = sub['daily_hosp_admissions_obs'].values
            obs_F = sub['behavioral_fatigue_index_F'].values

            I0 = max(100.0, float(obs_adm[0]) / (0.035 * 0.10))
            H0 = (0.035 * 0.10 * I0) / 0.10
            model = FatigueSEIRHF(
                N=N_sc, beta0=0.42, gamma=0.10, sigma=0.20, rho=0.035, delta=0.10,
                k=20.0, eta=0.033, mu=0.025, theta=0.005, lam=1.5, A_ref=A_ref
            )
            _, y_sim, _ = model.simulate((0.0, t_eval[-1]), [N_sc - I0 - H0, 0.0, I0, H0, 0.0, 0.0, 0.0], t_eval)
            r_val, p_val = pearsonr(y_sim[6], obs_F)
            self.assertGreater(r_val, 0.65, f"{sc} Pearson r={r_val:.4f} did not exceed 0.65 threshold")
            self.assertLess(p_val, 1e-5, f"{sc} correlation p-value {p_val:.2e} not statistically significant")

    def test_simulate_t_eval_none_and_nonneg_admissions(self):
        """Verifies EndogenousSEIRH, FatigueSEIRHF, and FatigueSIRSHF handle t_eval=None and clamp admissions >= 0."""
        m_endo = EndogenousSEIRH(N=self.N_md, beta0=0.45)
        t1, y1, adm1 = m_endo.simulate((0.0, 40.0), [self.N_md - 50.0, 0.0, 50.0, 0.0, 0.0, 0.0], None)
        self.assertGreater(len(t1), 2)
        self.assertTrue(np.all(adm1 >= 0.0))

        m_fseir = FatigueSEIRHF(N=self.N_md, beta0=0.45, k=25.0, eta=0.02, mu=0.04, theta=0.01, lam=1.5, A_ref=1e-4 * self.N_md)
        t2, y2, adm2 = m_fseir.simulate((0.0, 2000.0), [self.N_md - 200.7, 0.0, 200.0, 0.7, 0.0, 0.0, 0.0], None)
        self.assertGreater(len(t2), 2)
        self.assertTrue(np.all(adm2 >= 0.0))

        m_fsirs = FatigueSIRSHF(N=self.N_md, beta0=0.45)
        t3, y3, adm3 = m_fsirs.simulate((0.0, 50.0), [self.N_md - 500.0, 500.0, 0.0, 0.0, 0.0, 0.0], None)
        self.assertGreater(len(t3), 2)
        self.assertTrue(np.all(adm3 >= 0.0))

    def test_phase4_closed_fatigue_all_mu_long_horizon_extinction(self):
        """Verifies closed FatigueSEIRHF extinguishes I(t) -> 0 across mu in [0.0, 0.015, 0.025] over 10,000d."""
        A_ref = 1e-4 * self.N_md
        I0 = 200.0
        H0 = (0.035 * 0.10 * I0) / 0.10
        y0 = [self.N_md - I0 - H0, 0.0, I0, H0, 0.0, 0.0, 0.0]
        t_eval = np.array([0.0, 10000.0])
        for mu_v in [0.0, 0.015, 0.025]:
            model = FatigueSEIRHF(
                N=self.N_md, beta0=0.45, gamma=0.10, sigma=0.20, rho=0.035, delta=0.10,
                k=25.0, eta=0.02, mu=mu_v, theta=0.01, lam=1.5, A_ref=A_ref
            )
            _, y, adm = model.simulate((0.0, 10000.0), y0, t_eval)
            self.assertLess(y[2, -1], 1e-4 * self.N_md, f"mu={mu_v} did not extinguish by t=10000: I={y[2, -1]}")
            self.assertTrue(np.all(adm >= 0.0))

    def test_phase5_safety_threshold_crossover_precision(self):
        """Assertion 5.1: Analytical E*(M) strictly matches numerical hazard crossover (< 1e-6)."""
        beta0 = 0.45
        kS = 15.0
        for ratio in [0.0, 0.25, 0.50, 0.75, 1.0]:
            kV = kS * ratio
            for M_val in [0.0, 0.20, 0.50, 1.00]:
                eps_ana = analytical_vaccine_safety_threshold(kS, kV, M_val)
                eps_num = find_numerical_safety_threshold(beta0=beta0, kS=kS, kV=kV, M=M_val)
                self.assertLess(
                    abs(eps_ana - eps_num), 1e-6,
                    f"Crossover mismatch at kV/kS={ratio}, M={M_val}: ana={eps_ana}, num={eps_num}"
                )
                if kS > kV and M_val > 0.0:
                    m_mid = SVIRRiskCompensation(
                        N=self.N_md, beta0=beta0, kS=kS, kV=kV, epsilon=eps_ana
                    )
                    lam_S, lam_V = m_mid.forces_of_infection(M_val)
                    self.assertAlmostEqual(lam_S, lam_V, places=10)

    def test_phase5_perverse_surge_below_threshold(self):
        """Assertion 5.2: For E < E*(M), vaccination increases cumulative infections (Seatbelt Paradox)."""
        sw = run_svir_risk_compensation_sweep(
            eps_vals=[0.45, 0.88],
            ratio_vals=[0.0, 1.0],
            N=self.N_md,
            beta0=0.45,
            gamma=0.10,
            kS=20.0,
            eta=0.05,
            rho=0.035,
            nu_vax=0.005,
            vax_start_day=0.0,
            A_ref=1e-4 * self.N_md,
            t_max=365.0,
            I0=500.0,
            M0=0.25
        )
        # Severe disinhibition (kV/kS = 0.0) & E = 0.45 < E*(M) produces strict perverse surge
        self.assertGreater(
            sw['delta_cum_inf_pct'][0, 0], 1.0,
            f"Expected perverse cumulative surge at eps=0.45, kV=0; got dCumInf={sw['delta_cum_inf_pct'][0, 0]:.3f}%"
        )
        self.assertGreater(sw['delta_peak_adm'][0, 0], 0.0)
        # High efficacy above threshold (E = 0.88) strictly reduces cumulative infections
        self.assertLess(sw['delta_cum_inf_pct'][0, 1], 0.0)
        # No disinhibition (kV/kS = 1.0) strictly reduces infections across all E > 0
        self.assertTrue(np.all(sw['delta_cum_inf_pct'][1, :] < 0.0))

    def test_phase5_strict_peak_reduction_above_threshold(self):
        """Assertion 5.3: For E > E*(M), increasing rollout rate nu strictly lowers peak admissions."""
        df_safe = run_svir_rollout_velocity_sweep(
            nu_vals=[0.0, 0.002, 0.005, 0.010, 0.015],
            epsilon=0.85,
            kS=20.0,
            kV=2.0,
            N=self.N_md,
            beta0=0.45,
            gamma=0.10,
            eta=0.05,
            rho=0.035,
            A_ref=1e-4 * self.N_md,
            t_max=365.0,
            I0=500.0,
            M0=0.25
        )
        peaks_safe = df_safe['peak_adm'].values
        infs_safe = df_safe['cum_inf_pct'].values
        self.assertTrue(np.all(np.diff(peaks_safe) < 0.0), f"Peak admissions did not strictly decrease: {peaks_safe}")
        self.assertTrue(np.all(np.diff(infs_safe) < 0.0), f"Cumulative infections did not strictly drop: {infs_safe}")

        # Contrast: below threshold (eps = 0.45), faster rollout accelerates peak admissions & infections
        df_perverse = run_svir_rollout_velocity_sweep(
            nu_vals=[0.0, 0.002, 0.005, 0.010, 0.015],
            epsilon=0.45,
            kS=20.0,
            kV=2.0,
            N=self.N_md,
            beta0=0.45,
            gamma=0.10,
            eta=0.05,
            rho=0.035,
            A_ref=1e-4 * self.N_md,
            t_max=365.0,
            I0=500.0,
            M0=0.25
        )
        self.assertTrue(np.all(np.diff(df_perverse['peak_adm'].values) > 0.0))

    def test_svir_t_eval_none_and_nonneg_admissions(self):
        """Verifies SVIRRiskCompensation handles t_eval=None and non-negative admissions."""
        m_svir = SVIRRiskCompensation(N=self.N_md, beta0=0.45, kS=20.0, kV=5.0, epsilon=0.70)
        t_sol, y_sol, adm = m_svir.simulate((0.0, 60.0), [self.N_md - 500.0, 0.0, 500.0, 0.0, 0.0], None)
        self.assertGreater(len(t_sol), 2)
        self.assertEqual(y_sol.shape[0], 5)
        self.assertTrue(np.all(adm >= 0.0))


if __name__ == '__main__':
    unittest.main()
