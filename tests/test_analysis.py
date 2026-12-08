"""Unit and Verification Test Suite for Phase 4 Nonlinear Dynamics & Bifurcation Engine.

Covers:
1. Wave peak and trough detection (`detect_epidemic_waves`, `detect_epidemic_troughs`) and edge cases.
2. Dynamical regime classification across all 5 qualitative outcomes.
3. Closed SEIR-H-F transient rebound criteria verification (`check_transient_rebound_condition`).
4. SIRS-H-F steady-state accuracy (cross-checked against ODE `rhs == 0`), exact 5D Jacobian
   cross-checked against central finite differences, and Routh-Hurwitz Delta_4 = 0 Hopf crossing.
5. 2D and 3D fatigue bifurcation parameter sweeps on both `FatigueSEIRHF` and `FatigueSIRSHF`.
6. 8-parameter polymorphic `FatigueSEIRHF` calibration support in `src/calibration.py`.
"""

import os
import sys
import unittest
import numpy as np

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from src.models import FatigueSEIRHF, FatigueSIRSHF, SVIRRiskCompensation
from src.analysis import (
    detect_epidemic_waves,
    detect_epidemic_troughs,
    classify_epidemic_regime,
    check_transient_rebound_condition,
    analytical_hopf_threshold,
    compute_sirs_hf_equilibria,
    compute_sirs_hf_jacobian,
    routh_hurwitz_5d,
    find_exact_hopf_thresholds,
    run_fatigue_2d_sweep,
    run_fatigue_3d_sweep,
    analytical_vaccine_safety_threshold,
    check_vaccine_safety_crossover,
    find_numerical_safety_threshold,
    run_svir_risk_compensation_sweep,
    run_svir_rollout_velocity_sweep
)
from src.calibration import joint_loss, calibrate_model, observation_link


class TestNonlinearDynamicsAnalysis(unittest.TestCase):
    """Comprehensive tests for Phase 4 bifurcation, Jacobian, wave, and sweep engines."""

    def setUp(self):
        self.N_md = 6177224.0
        self.A_ref = 1e-4 * self.N_md

    def test_wave_and_trough_detection_and_edge_cases(self):
        """Verifies wave/trough detection on multi-wave signals, empty arrays, zeros, and NaNs."""
        t = np.linspace(0, 300, 301)
        sig = 100.0 * np.exp(-0.5 * ((t - 60) / 15) ** 2) + 80.0 * np.exp(-0.5 * ((t - 200) / 20) ** 2)
        peaks, _ = detect_epidemic_waves(sig, min_distance=30, prominence_ratio=0.15)
        self.assertEqual(len(peaks), 2)
        self.assertAlmostEqual(peaks[0], 60, delta=2)
        self.assertAlmostEqual(peaks[1], 200, delta=2)

        troughs = detect_epidemic_troughs(sig, peaks=peaks)
        self.assertEqual(len(troughs), 1)
        self.assertTrue(60 < troughs[0] < 200)

        # Edge cases: empty, zero, NaN
        p_empty, _ = detect_epidemic_waves([])
        self.assertEqual(len(p_empty), 0)
        p_zero, _ = detect_epidemic_waves(np.zeros(100))
        self.assertEqual(len(p_zero), 0)
        p_nan, _ = detect_epidemic_waves(np.array([np.nan, np.nan, np.nan]))
        self.assertEqual(len(p_nan), 0)
        self.assertEqual(len(detect_epidemic_troughs(np.zeros(50))), 0)

    def test_regime_classification_cases(self):
        """Verifies regime classifier distinguishes decay, single wave, damped multi-wave, endemic, and limit cycles."""
        t = np.linspace(0, 2000, 2001)
        N = 100000.0

        # 1. Monotonic decay
        I_decay = 100.0 * np.exp(-0.05 * t)
        res_decay = classify_epidemic_regime(t, I_decay, 0.0035 * I_decay, N)
        self.assertEqual(res_decay['regime'], 'monotonic_decay')

        # 2. Single wave extinction
        I_single = 5000.0 * np.exp(-0.5 * ((t - 80) / 20) ** 2)
        res_single = classify_epidemic_regime(t, I_single, 0.0035 * I_single, N)
        self.assertEqual(res_single['regime'], 'single_wave_extinction')

        # 3. Damped multi-wave
        I_multi = (
            6000.0 * np.exp(-0.5 * ((t - 80) / 20) ** 2)
            + 3000.0 * np.exp(-0.5 * ((t - 300) / 25) ** 2)
        )
        res_multi = classify_epidemic_regime(t, I_multi, 0.0035 * I_multi, N)
        self.assertEqual(res_multi['regime'], 'damped_multi_wave')

        # 4. Sustained limit cycle
        I_lc = 0.04 * N + 0.03 * N * np.sin(2.0 * np.pi * t / 250.0)
        res_lc = classify_epidemic_regime(t, I_lc, 0.0035 * I_lc, N)
        self.assertEqual(res_lc['regime'], 'limit_cycle')

        # 5. Endemic equilibrium (open vs closed allow_endemic flag)
        I_end = 0.02 * N + 0.05 * N * np.exp(-t / 80.0) * np.exp(-0.5 * ((t - 40) / 15) ** 2)
        I_end[100:] = 0.02 * N
        res_end = classify_epidemic_regime(t, I_end, 0.0035 * I_end, N, allow_endemic=True)
        self.assertEqual(res_end['regime'], 'endemic_equilibrium')
        res_closed_plateau = classify_epidemic_regime(t, I_end, 0.0035 * I_end, N, allow_endemic=False)
        self.assertNotEqual(res_closed_plateau['regime'], 'endemic_equilibrium')

    def test_transient_rebound_condition_logic(self):
        """Verifies closed SEIR-H-F transient rebound algebraic inequalities."""
        N = 1e6
        R0 = 4.0  # herd threshold N / R0 = 0.25 N

        # Case 1: S > N/R0 and fatigue eroded vigilance -> rebound occurs
        c1 = check_transient_rebound_condition(
            S_trough=0.60 * N, M_trough=0.5, F_trough=2.0, N=N, R0=R0, k=20.0, lam=1.5
        )
        self.assertTrue(c1['rebound_predicted'])
        self.assertGreater(c1['R_eff_trough'], 1.0)

        # Case 2: S < N/R0 -> no rebound regardless of behavior
        c2 = check_transient_rebound_condition(
            S_trough=0.20 * N, M_trough=0.0, F_trough=5.0, N=N, R0=R0, k=20.0, lam=1.5
        )
        self.assertFalse(c2['rebound_predicted'])
        self.assertFalse(c2['S_above_threshold'])

        # Case 3: S > N/R0 but vigilance suppression exceeds threshold -> no rebound
        c3 = check_transient_rebound_condition(
            S_trough=0.60 * N, M_trough=1.0, F_trough=0.0, N=N, R0=R0, k=20.0, lam=1.5
        )
        self.assertFalse(c3['rebound_predicted'])
        self.assertLess(c3['R_eff_trough'], 1.0)

    def test_sirs_hf_equilibrium_jacobian_and_hopf_verification(self):
        """Cross-checks analytical equilibrium, 5D Jacobian vs. finite differences, and Hopf Delta_4==0."""
        params = dict(
            N=self.N_md, beta0=0.45, gamma=0.10, rho=0.035, delta=0.10,
            omega=0.003, k=20.0, eta=0.10, mu=0.045, theta=0.02, lam=2.0, A_ref=self.A_ref
        )
        # Disease-free when R0 <= 1
        self.assertEqual(compute_sirs_hf_equilibria(N=self.N_md, beta0=0.08, gamma=0.10), [])

        eqs = compute_sirs_hf_equilibria(**params)
        self.assertEqual(len(eqs), 1)
        eq = eqs[0]

        # 1. Cross-check equilibrium against FatigueSIRSHF.rhs == 0
        model = FatigueSIRSHF(**params)
        y_star = np.array([eq['S_star'], eq['I_star'], eq['H_star'], eq['R_star'], eq['M_star'], eq['F_star']])
        dy_star = np.array(model.rhs(0.0, y_star))
        np.testing.assert_allclose(dy_star, 0.0, atol=1e-8, err_msg="Solved equilibrium does not satisfy rhs == 0")

        # 2. Cross-check analytical 5x5 Jacobian against central finite differences of reduced 5D rhs
        J_ana = compute_sirs_hf_jacobian(eq, **params)
        x_star = np.array([eq['S_star'], eq['I_star'], eq['H_star'], eq['M_star'], eq['F_star']])

        def rhs_5d(x):
            S, I, H, M, F = x
            R = params['N'] - S - I - H
            dy = model.rhs(0.0, [S, I, H, R, M, F])
            return np.array([dy[0], dy[1], dy[2], dy[4], dy[5]])

        J_fd = np.zeros((5, 5))
        for j in range(5):
            eps = max(1e-6, abs(x_star[j]) * 1e-6)
            dx = np.zeros(5)
            dx[j] = eps
            J_fd[:, j] = (rhs_5d(x_star + dx) - rhs_5d(x_star - dx)) / (2.0 * eps)

        np.testing.assert_allclose(
            J_ana, J_fd, rtol=1e-5, atol=1e-6,
            err_msg="Analytical 5D Jacobian mismatches finite differences"
        )

        # 2b. Direct Routh-Hurwitz 5D stability & shape validation checks
        rh_sup = routh_hurwitz_5d(J_ana)
        self.assertFalse(rh_sup['is_stable'])
        self.assertTrue(rh_sup['has_complex_instability'])
        self.assertGreater(rh_sup['max_real_part'], 0.0)
        self.assertLess(rh_sup['delta_4'], 0.0)

        sub_params = dict(params, mu=0.020)
        eq_sub = compute_sirs_hf_equilibria(**sub_params)[0]
        rh_sub = routh_hurwitz_5d(compute_sirs_hf_jacobian(eq_sub, **sub_params))
        self.assertTrue(rh_sub['is_stable'])
        self.assertFalse(rh_sub['has_complex_instability'])
        self.assertLess(rh_sub['max_real_part'], 0.0)
        self.assertGreater(rh_sub['delta_4'], 0.0)

        with self.assertRaises(ValueError):
            routh_hurwitz_5d(np.eye(4))

        # 3. Verify exact Routh-Hurwitz Hopf thresholds (Delta_4 == 0, Delta_1..3 > 0, Re(lambda) == 0)
        hopf_params = {kk: vv for kk, vv in params.items() if kk != 'mu'}
        thresholds = find_exact_hopf_thresholds(**hopf_params, mu_range=(0.01, 0.08), n_scan=120)
        self.assertGreaterEqual(len(thresholds), 2)
        th1 = thresholds[0]
        self.assertEqual(th1['crossing_direction'], 'destabilizing')
        self.assertGreater(th1['delta_1'], 0.0)
        self.assertGreater(th1['delta_2'], 0.0)
        self.assertGreater(th1['delta_3'], 0.0)
        self.assertLess(abs(th1['delta_4']), 1e-12)
        self.assertGreater(th1['a5'], 0.0)
        self.assertLess(abs(th1['max_real_part']), 1e-8)
        self.assertGreater(th1['omega_0'], 0.0)

        # Blueprint analytical estimate check + input validation
        mu_bp = analytical_hopf_threshold(
            R0=4.5, gamma=0.10, eta=0.10, theta=0.02, lam=2.0, k=20.0, M_star=th1['M_star']
        )
        self.assertGreater(mu_bp, 0.0)
        with self.assertRaises(ValueError):
            analytical_hopf_threshold(R0=4.5, lam=0.0)

    def test_2d_and_3d_sweeps(self):
        """Verifies 2D and 3D fatigue parameter sweep engines on closed and open systems."""
        sweep_2d = run_fatigue_2d_sweep(
            param_x_name='k',
            param_x_vals=[10.0, 25.0],
            param_y_name='mu',
            param_y_vals=[0.01, 0.04],
            model_cls=FatigueSEIRHF,
            fixed_params={'N': self.N_md, 'A_ref': self.A_ref, 'eta': 0.02, 'theta': 0.01, 'lam': 1.5},
            t_max=400.0
        )
        self.assertEqual(sweep_2d['num_waves'].shape, (2, 2))
        self.assertEqual(sweep_2d['peak_adm'].shape, (2, 2))
        self.assertTrue(np.all(sweep_2d['peak_adm'] > 0.0))

        df_3d = run_fatigue_3d_sweep(
            param_x_name='mu', param_x_vals=[0.02, 0.045],
            param_y_name='lam', param_y_vals=[1.5, 2.0],
            param_z_name='theta', param_z_vals=[0.02],
            model_cls=FatigueSIRSHF,
            fixed_params={'N': self.N_md, 'A_ref': self.A_ref, 'omega': 0.003, 'k': 20.0, 'eta': 0.10},
            t_max=400.0
        )
        self.assertEqual(len(df_3d), 4)
        self.assertIn('regime', df_3d.columns)

        # Edge cases: empty grids, generators, fractional/invalid t_max, sweeping N, unsupported model_cls
        sw_empty = run_fatigue_2d_sweep('k', [], 'mu', [0.01], model_cls=FatigueSEIRHF, t_max=100.0)
        self.assertEqual(sw_empty['num_waves'].shape, (1, 0))
        df_empty = run_fatigue_3d_sweep(
            'k', [], 'mu', [0.01], 'lam', [1.5], model_cls=FatigueSEIRHF, t_max=100.0
        )
        self.assertEqual(len(df_empty), 0)
        self.assertIn('regime', df_empty.columns)

        sw_frac = run_fatigue_2d_sweep(
            'k', [20.0], 'mu', [0.02], model_cls=FatigueSEIRHF, t_max=0.5, I0=200.0
        )
        self.assertGreater(sw_frac['peak_adm'][0, 0], 0.7)

        sw_gen = run_fatigue_2d_sweep(
            'k', (v for v in [15.0, 25.0]), 'mu', (v for v in [0.02]),
            model_cls=FatigueSEIRHF, t_max=50.0
        )
        np.testing.assert_allclose(sw_gen['param_x_vals'], [15.0, 25.0])
        df_gen = run_fatigue_3d_sweep(
            'k', (v for v in [15.0, 25.0]),
            'mu', (v for v in [0.02, 0.03]),
            'lam', (v for v in [1.5]),
            model_cls=FatigueSEIRHF, t_max=50.0
        )
        self.assertEqual(len(df_gen), 4)

        sw_pop = run_fatigue_2d_sweep(
            'N', [1e5, 1e6], 'mu', [0.02], model_cls=FatigueSEIRHF, t_max=100.0
        )
        self.assertAlmostEqual(sw_pop['peak_adm'][0, 1] / sw_pop['peak_adm'][0, 0], 10.0, delta=1.5)

        with self.assertRaises(ValueError):
            run_fatigue_2d_sweep('k', [20.0], 'mu', [0.01], model_cls=object, t_max=100.0)
        with self.assertRaises(ValueError):
            run_fatigue_3d_sweep('k', [20.0], 'mu', [0.01], 'lam', [1.5], model_cls=FatigueSEIRHF, t_max=0.0)
        with self.assertRaises(ValueError):
            run_fatigue_2d_sweep('k', [20.0], 'mu', [0.01], model_cls=FatigueSEIRHF, t_max=np.nan)
        with self.assertRaises(ValueError):
            run_fatigue_2d_sweep(
                'k', [20.0], 'mu', [0.01], model_cls=FatigueSEIRHF,
                fixed_params={'N': 100.0}, t_max=10.0, I0=200.0
            )

    def test_fatigue_8param_calibration_interface(self):
        """Verifies joint_loss and calibrate_model support 8-parameter FatigueSEIRHF."""
        t_short = np.linspace(0, 40, 41)
        theta_true = [0.40, 15.0, 0.033, 0.035, 25.0, 0.025, 0.01, 1.5]
        H0 = (0.035 * 0.10 * 25.0) / 0.10
        y0 = [self.N_md - 25.0 - H0, 0.0, 25.0, H0, 0.0, 0.0, 0.0]
        m = FatigueSEIRHF(N=self.N_md, beta0=0.40, k=15.0, eta=0.033, rho=0.035, mu=0.025, theta=0.01, lam=1.5)
        _, y, obs_adm = m.simulate((0, 40), y0, t_short)
        obs_mask = observation_link(y[5])
        stderr_mask = np.full_like(obs_mask, 0.005)

        loss_exact = joint_loss(theta_true, FatigueSEIRHF, self.N_md, t_short, obs_adm, obs_mask, stderr_mask)
        self.assertLess(loss_exact, 1e-6)

        tight_bounds = [
            (0.35, 0.45), (12.0, 18.0), (0.025, 0.045), (0.03, 0.04),
            (20.0, 30.0), (0.02, 0.03), (0.008, 0.012), (1.2, 1.8)
        ]
        res = calibrate_model(
            N=self.N_md, t_eval=t_short, obs_adm=obs_adm, obs_mask=obs_mask,
            stderr_mask=stderr_mask, model_cls=FatigueSEIRHF, bounds=tight_bounds,
            popsize=4, maxiter=4, seed=42, polish=False
        )
        self.assertIn('mu', res['params'])
        self.assertIn('lam', res['params'])
        self.assertTrue(np.isfinite(res['loss']))

    def test_vaccine_safety_threshold_helper(self):
        """Verifies analytical_vaccine_safety_threshold edge cases and formula."""
        self.assertEqual(analytical_vaccine_safety_threshold(10.0, 15.0, 0.5), 0.0)
        self.assertEqual(analytical_vaccine_safety_threshold(15.0, 5.0, 0.0), 0.0)
        self.assertAlmostEqual(analytical_vaccine_safety_threshold(15.0, 5.0, 0.5), 10.0 * 0.5 / 8.5, places=7)

    def test_sirs_hf_equilibria_high_mu_and_multi_root_folds(self):
        """Verifies equilibria solver finds positive roots at high mu (no float64 underflow loss) and fold regimes."""
        # High mu regime where naive 1.0 + exp(...) underflows and drops the equilibrium
        kw_fold1 = dict(N=self.N_md, beta0=0.45, gamma=0.10, rho=0.035, delta=0.10,
                        omega=0.003, k=45.0, eta=0.10, theta=0.02, lam=2.8, A_ref=5e-5 * self.N_md)
        for mu_v in [0.0, 0.03, 0.11, 0.20, 0.30]:
            eqs = compute_sirs_hf_equilibria(**kw_fold1, mu=mu_v)
            self.assertGreaterEqual(len(eqs), 1, f"Missing equilibrium at mu={mu_v}")
            model = FatigueSIRSHF(**kw_fold1, mu=mu_v)
            for eq in eqs:
                y_eq = [
                    eq['S_star'], eq['I_star'], eq['H_star'],
                    eq['R_star'], eq['M_star'], eq['F_star']
                ]
                dy = np.array(model.rhs(0.0, y_eq))
                np.testing.assert_allclose(dy, 0.0, atol=1e-6, err_msg=f"Equilibrium residual nonzero at mu={mu_v}")

        # 3-root fold regime check
        eqs_3 = compute_sirs_hf_equilibria(**kw_fold1, mu=0.03)
        self.assertEqual(len(eqs_3), 3, f"Expected 3 fold equilibria at mu=0.03, got {len(eqs_3)}")

        self.assertEqual(compute_sirs_hf_equilibria(N=self.N_md, beta0=0.45, eta=0.0), [])
        self.assertEqual(compute_sirs_hf_equilibria(N=0.0, beta0=0.45), [])
        with self.assertRaises(ValueError):
            compute_sirs_hf_equilibria(N=self.N_md, beta0=0.45, mu=-0.01)

    def test_find_exact_hopf_thresholds_multi_root_fold_and_defaults(self):
        """Verifies M*-manifold Hopf solver across fold bifurcations and default A_ref parity."""
        # Case 1: Upper-branch restabilizing Hopf in fold regime (k=45, lam=2.8, A_ref=5e-5*N)
        kw_fold1 = dict(N=self.N_md, beta0=0.45, gamma=0.10, rho=0.035, delta=0.10,
                        omega=0.003, k=45.0, eta=0.10, theta=0.02, lam=2.8, A_ref=5e-5 * self.N_md)
        ths1 = find_exact_hopf_thresholds(**kw_fold1, mu_range=(0.0, 0.30), n_scan=150)
        self.assertEqual(len(ths1), 1)
        self.assertEqual(ths1[0]['crossing_direction'], 'restabilizing')
        self.assertAlmostEqual(ths1[0]['mu_c'], 0.030595, delta=1e-4)
        self.assertLess(abs(ths1[0]['delta_4']), 1e-12)

        # Case 2: Both lower-branch destabilizing and upper-branch restabilizing Hopf across fold (k=60, lam=3.0)
        kw_fold2 = dict(N=self.N_md, beta0=0.45, gamma=0.10, rho=0.035, delta=0.10,
                        omega=0.003, k=60.0, eta=0.10, theta=0.02, lam=3.0, A_ref=self.A_ref)
        ths2 = find_exact_hopf_thresholds(**kw_fold2, mu_range=(0.0, 0.30), n_scan=150)
        self.assertEqual(len(ths2), 2, f"Expected 2 Hopf thresholds across fold, got {ths2}")
        self.assertEqual(ths2[0]['crossing_direction'], 'destabilizing')
        self.assertAlmostEqual(ths2[0]['mu_c'], 0.051448, delta=1e-4)
        self.assertEqual(ths2[1]['crossing_direction'], 'restabilizing')
        self.assertAlmostEqual(ths2[1]['mu_c'], 0.052839, delta=1e-4)

        # Case 3: Edge cases (k=0, R0<=1, eta<=0, N<=0) return empty; default A_ref matches FatigueSIRSHF
        self.assertEqual(find_exact_hopf_thresholds(N=self.N_md, beta0=0.45, k=0.0), [])
        self.assertEqual(find_exact_hopf_thresholds(N=self.N_md, beta0=0.08, gamma=0.10), [])
        self.assertEqual(find_exact_hopf_thresholds(N=self.N_md, beta0=0.45, eta=0.0), [])
        self.assertEqual(find_exact_hopf_thresholds(N=0.0, beta0=0.45), [])
        ths_def = find_exact_hopf_thresholds(
            N=self.N_md, beta0=0.45, k=20.0, eta=0.10, theta=0.02, lam=2.0, mu_range=(0.01, 0.08)
        )
        self.assertEqual(len(ths_def), 2)

    def test_open_sirs_2d_sweep_detects_limit_cycles_and_slow_period(self):
        """Verifies open SIRS sweeps, slow-period cycles, adaptive t_eval=None, and coarse grids."""
        sw_open = run_fatigue_2d_sweep(
            param_x_name='mu', param_x_vals=[0.020, 0.045],
            param_y_name='lam', param_y_vals=[2.0],
            model_cls=FatigueSIRSHF,
            fixed_params={'N': self.N_md, 'omega': 0.003, 'k': 20.0, 'eta': 0.10, 'theta': 0.02}
        )
        # mu=0.020 -> endemic_equilibrium (3); mu=0.045 -> limit_cycle (4)
        self.assertEqual(int(sw_open['regime_code'][0, 0]), 3)
        self.assertEqual(int(sw_open['regime_code'][0, 1]), 4)

        # Slow-period limit cycle (period = 1400d on T=4000d) should classify as limit_cycle
        t = np.linspace(0.0, 4000.0, 4001)
        N = 100000.0
        I_slow = 0.04 * N + 0.03 * N * np.sin(2.0 * np.pi * t / 1400.0)
        res = classify_epidemic_regime(t, I_slow, 0.0035 * I_slow, N, allow_endemic=True)
        self.assertEqual(res['regime'], 'limit_cycle')

        # Non-extinct open-system transient on short horizon must not be labeled single_wave_extinction
        I_growing = 0.02 * N + 0.06 * N * np.exp(-0.5 * ((t[:1001] - 950.0) / 100.0) ** 2)
        res_open = classify_epidemic_regime(t[:1001], I_growing, 0.0035 * I_growing, N, allow_endemic=True)
        self.assertNotEqual(res_open['regime'], 'single_wave_extinction')

        # Adaptive nonuniform t_eval=None and coarse dt=30d time grids should classify accurately
        m_lc = FatigueSIRSHF(
            N=self.N_md, beta0=0.45, omega=0.003, k=20.0, eta=0.10,
            mu=0.045, theta=0.02, lam=2.0, A_ref=self.A_ref
        )
        y0_lc = [self.N_md - 5000.0, 5000.0, 0.0, 0.0, 0.0, 0.0]
        t_ada, y_ada, adm_ada = m_lc.simulate((0.0, 4500.0), y0_lc, None)
        res_ada = classify_epidemic_regime(t_ada, y_ada[1], adm_ada, self.N_md, allow_endemic=True)
        self.assertEqual(res_ada['regime'], 'limit_cycle')
        self.assertGreaterEqual(res_ada['num_peaks'], 5)

        t_c30 = np.linspace(0.0, 4500.0, 151)
        _, y_c30, adm_c30 = m_lc.simulate((0.0, 4500.0), y0_lc, t_c30)
        res_c30 = classify_epidemic_regime(t_c30, y_c30[1], adm_c30, self.N_md, allow_endemic=True)
        self.assertEqual(res_c30['regime'], 'limit_cycle')
        self.assertGreaterEqual(res_c30['num_peaks'], 5)

        with self.assertRaises(ValueError):
            classify_epidemic_regime(t[:20], I_growing[:20], I_growing[:20], 0.0)

    def test_visualization_plot_2d_and_hopf_edge_cases(self):
        """Verifies plot_2d_regime_heatmap and plot_hopf_bifurcation_diagram handle normal, 1D-slice, and flat grids."""
        import tempfile
        from src.visualization import plot_2d_regime_heatmap, plot_hopf_bifurcation_diagram

        sw_grid = run_fatigue_2d_sweep('k', [15.0, 25.0], 'mu', [0.01, 0.03], model_cls=FatigueSEIRHF, t_max=200.0)
        sw_1d = run_fatigue_2d_sweep('mu', [0.02, 0.045], 'k', [20.0], model_cls=FatigueSEIRHF, t_max=200.0)
        sw_flat = {
            'param_x_vals': np.array([1.0, 2.0]),
            'param_y_vals': np.array([3.0, 4.0]),
            'num_waves': np.ones((2, 2), dtype=int),
            'peak_adm': np.full((2, 2), 50.0)
        }
        sw_empty = run_fatigue_2d_sweep('k', [], 'mu', [0.01], model_cls=FatigueSEIRHF, t_max=50.0)
        with tempfile.TemporaryDirectory() as td:
            for idx, sw in enumerate([sw_grid, sw_1d, sw_flat]):
                out_p = os.path.join(td, f'hm_{idx}.png')
                plot_2d_regime_heatmap(sw, 'X', 'Y', out_path=out_p)
                self.assertTrue(os.path.exists(out_p) and os.path.getsize(out_p) > 0)

            with self.assertRaises(ValueError):
                plot_2d_regime_heatmap(sw_empty, 'X', 'Y', out_path=os.path.join(td, 'empty.png'))

            mu_v = np.linspace(0.015, 0.068, 12)
            max_re = np.array([
                -0.004, -0.003, -0.001, 0.001, 0.003, 0.004,
                0.003, 0.001, -0.001, -0.002, -0.003, -0.004
            ])
            hopf_p = os.path.join(td, 'hopf.png')
            fig_h = plot_hopf_bifurcation_diagram(
                mu_vals=mu_v,
                I_star_frac=np.linspace(0.005, 0.022, 12),
                max_eig_re=max_re,
                lc_min_frac=np.full(12, 0.003),
                lc_max_frac=np.array([0.05, np.nan, 0.09, 0.20, 0.09, 0.09, 0.09, 0.09, 0.09, 0.09, 0.09, 0.09]),
                delta_4_vals=-max_re * 1e-9,
                hopf_thresholds=[{'mu_c': 0.0371}, {'mu_c': 0.0607}],
                out_path=hopf_p
            )
            self.assertGreater(fig_h.axes[0].get_ylim()[1], 20.0)
            self.assertTrue(os.path.exists(hopf_p) and os.path.getsize(hopf_p) > 0)

    def test_calibration_fatigue_validation_and_sirs_support(self):
        """Verifies negative lam rejection in FatigueSEIRHF and FatigueSIRSHF support in joint_loss/calibrate_model."""
        t_short = np.linspace(0, 30, 31)
        dummy_adm = np.ones(31) * 50.0
        dummy_mask = np.ones(31) * 0.70
        dummy_se = np.ones(31) * 0.005

        # Negative lam must return 1e12 penalty
        loss_neglam = joint_loss(
            [0.4, 15.0, 0.03, 0.035, 20.0, 0.02, 0.01, -2.0],
            FatigueSEIRHF, self.N_md, t_short, dummy_adm, dummy_mask, dummy_se
        )
        self.assertEqual(loss_neglam, 1e12)

        # FatigueSIRSHF exact ground truth evaluation and calibration
        theta_sirs = [0.45, 20.0, 0.10, 0.035, 2000.0, 0.04, 0.02, 2.0]
        H0 = (0.035 * 0.10 * 2000.0) / 0.10
        m_sirs = FatigueSIRSHF(N=self.N_md, beta0=0.45, k=20.0, eta=0.10, rho=0.035, mu=0.04, theta=0.02, lam=2.0)
        _, y_s, obs_adm_s = m_sirs.simulate((0, 30), [self.N_md - 2000.0 - H0, 2000.0, H0, 0.0, 0.0, 0.0], t_short)
        obs_mask_s = observation_link(y_s[4])
        loss_sirs_exact = joint_loss(theta_sirs, FatigueSIRSHF, self.N_md, t_short, obs_adm_s, obs_mask_s, dummy_se)
        self.assertLess(loss_sirs_exact, 1e-6)

        bounds_sirs = [
            (0.40, 0.50), (18.0, 22.0), (0.08, 0.12), (0.03, 0.04),
            (1800.0, 2200.0), (0.03, 0.05), (0.015, 0.025), (1.8, 2.2)
        ]
        res_sirs = calibrate_model(
            N=self.N_md, t_eval=t_short, obs_adm=obs_adm_s, obs_mask=obs_mask_s, stderr_mask=dummy_se,
            model_cls=FatigueSIRSHF, bounds=bounds_sirs, popsize=3, maxiter=3, seed=42, polish=False
        )
        self.assertTrue(np.isfinite(res_sirs['loss']))
        self.assertIn('mu', res_sirs['params'])

    def test_svir_sweep_crossover_and_edge_cases(self):
        """Verifies Track C SVIR sweep engines, crossover helper, array E*(M), and validation guards."""
        M_arr = np.array([0.0, 0.20, 0.50, 1.00])
        eps_vec = analytical_vaccine_safety_threshold(15.0, 5.0, M_arr)
        np.testing.assert_allclose(eps_vec, [0.0, 2.0 / 4.0, 5.0 / 8.5, 10.0 / 16.0], rtol=1e-7)

        diag_perv = check_vaccine_safety_crossover(beta0=0.45, kS=20.0, kV=2.0, epsilon=0.45, M=0.50)
        self.assertTrue(diag_perv['risk_compensated'])
        self.assertGreater(diag_perv['hazard_ratio'], 1.0)
        self.assertTrue(np.isfinite(diag_perv['M_cross']))

        diag_safe = check_vaccine_safety_crossover(beta0=0.45, kS=20.0, kV=2.0, epsilon=0.85, M=0.50)
        self.assertFalse(diag_safe['risk_compensated'])
        self.assertLess(diag_safe['hazard_ratio'], 1.0)

        # Generator inputs and empty grid handling
        sw_gen = run_svir_risk_compensation_sweep(
            eps_vals=(v for v in [0.45, 0.85]),
            ratio_vals=(v for v in [0.0, 1.0]),
            N=self.N_md, t_max=100.0
        )
        self.assertEqual(sw_gen['delta_cum_inf_pct'].shape, (2, 2))
        sw_empty = run_svir_risk_compensation_sweep([], [0.0, 0.5], N=self.N_md, t_max=50.0)
        self.assertEqual(sw_empty['delta_cum_inf_pct'].shape, (2, 0))

        df_empty = run_svir_rollout_velocity_sweep([], epsilon=0.70, N=self.N_md, t_max=50.0)
        self.assertEqual(len(df_empty), 0)
        self.assertIn('peak_adm', df_empty.columns)

        with self.assertRaises(ValueError):
            run_svir_risk_compensation_sweep([1.2], [0.5], N=self.N_md, t_max=50.0)
        with self.assertRaises(ValueError):
            run_svir_risk_compensation_sweep([0.5], [0.5], N=100.0, I0=200.0, t_max=50.0)
        with self.assertRaises(ValueError):
            run_svir_rollout_velocity_sweep([-0.01], epsilon=0.70, N=self.N_md, t_max=50.0)
        with self.assertRaises(ValueError):
            find_numerical_safety_threshold(beta0=0.45, kS=-1.0, kV=0.0, M=0.5)

    def test_svir_calibration_and_contour_visualization(self):
        """Verifies SVIRRiskCompensation support in calibration.py and contour visualization edge cases."""
        import tempfile
        from src.visualization import plot_svir_risk_compensation_contours

        t_short = np.linspace(0, 40, 41)
        vax_fn = lambda t: 0.005 if t >= 10.0 else 0.0
        theta_svir = [0.42, 18.0, 4.5, 0.72, 0.05, 0.035, 300.0]
        m_true = SVIRRiskCompensation(
            N=self.N_md, beta0=0.42, gamma=0.10, kS=18.0, kV=4.5,
            epsilon=0.72, eta=0.05, rho=0.035, vax_rate_func=vax_fn, A_ref=self.A_ref
        )
        y0_ov = [self.N_md - 1e5 - 300.0 - 5e5, 1e5, 300.0, 5e5, 0.25]
        _, y_obs, obs_adm = m_true.simulate((0, 40), y0_ov, t_short)
        obs_mask = observation_link(y_obs[4])
        stderr = np.full_like(obs_mask, 0.005)

        loss_exact = joint_loss(
            theta_svir, SVIRRiskCompensation, self.N_md, t_short, obs_adm, obs_mask, stderr,
            A_ref=self.A_ref, vax_rate_func=vax_fn, y0_override=y0_ov
        )
        self.assertLess(loss_exact, 1e-6)

        # Invalid epsilon > 1 or negative kV must return 1e12 penalty
        loss_bad = joint_loss(
            [0.42, 18.0, 4.5, 1.25, 0.05, 0.035, 300.0],
            SVIRRiskCompensation, self.N_md, t_short, obs_adm, obs_mask, stderr
        )
        self.assertEqual(loss_bad, 1e12)

        tight_bounds = [
            (0.38, 0.46), (15.0, 21.0), (2.0, 7.0), (0.65, 0.80),
            (0.03, 0.07), (0.03, 0.04), (250.0, 350.0)
        ]
        res_svir = calibrate_model(
            N=self.N_md, t_eval=t_short, obs_adm=obs_adm, obs_mask=obs_mask, stderr_mask=stderr,
            model_cls=SVIRRiskCompensation, A_ref=self.A_ref, bounds=tight_bounds,
            popsize=3, maxiter=3, seed=42, polish=False,
            vax_rate_func=vax_fn, y0_override=y0_ov
        )
        self.assertTrue(np.isfinite(res_svir['loss']))
        self.assertIn('epsilon', res_svir['params'])
        self.assertIn('kV', res_svir['params'])

        # Visualization test on mixed signed grid, all-negative grid, 1D slice, and empty grid
        sw_signed = run_svir_risk_compensation_sweep(
            eps_vals=[0.40, 0.65, 0.90], ratio_vals=[0.0, 0.5, 1.0],
            N=self.N_md, kS=20.0, t_max=200.0, A_ref=self.A_ref
        )
        sw_all_neg = run_svir_risk_compensation_sweep(
            eps_vals=[0.85, 0.92], ratio_vals=[0.75, 1.0],
            N=self.N_md, kS=20.0, t_max=200.0, A_ref=self.A_ref
        )
        sw_1d = run_svir_risk_compensation_sweep(
            eps_vals=[0.45, 0.85], ratio_vals=[0.0],
            N=self.N_md, kS=20.0, t_max=100.0, A_ref=self.A_ref
        )
        sw_empty = run_svir_risk_compensation_sweep([], [0.0, 0.5], N=self.N_md, t_max=50.0)
        with tempfile.TemporaryDirectory() as td:
            for idx, sw in enumerate([sw_signed, sw_all_neg, sw_1d]):
                out_p = os.path.join(td, f'svir_contour_{idx}.png')
                plot_svir_risk_compensation_contours(
                    sw, kS=20.0, M_overlay=sw['baseline_peak_M'], out_path=out_p
                )
                self.assertTrue(os.path.exists(out_p) and os.path.getsize(out_p) > 0)

            with self.assertRaises(ValueError):
                plot_svir_risk_compensation_contours(sw_empty, out_path=os.path.join(td, 'empty.png'))


if __name__ == '__main__':
    unittest.main()
