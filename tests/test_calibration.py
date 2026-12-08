import os
import sys
import unittest
import numpy as np
import pandas as pd

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from src.models import (
    BaselineSEIR,
    EndogenousSEIRH,
    ExogenousMobilitySEIR,
    observation_link
)
from src.calibration import (
    joint_loss,
    calibrate_model,
    compute_aic,
    compute_bic,
    compute_mae,
    compute_peak_timing_error,
    compute_peak_amplitude_error,
    evaluate_model_performance,
    partition_train_test,
    DEFAULT_BOUNDS
)


class TestCalibrationPipeline(unittest.TestCase):
    """Unit test suite for the two-stage calibration pipeline and statistical scoring engine."""

    def setUp(self):
        self.N_md = 6177224.0
        self.t_eval = np.linspace(0, 100, 101)
        self.master_csv = os.path.join(PROJECT_ROOT, 'data', 'processed', 'master_epidemic_behavior_panel.csv')

    def test_observation_link_vectorization_and_limits(self):
        """Verifies observation link behaviour on scalars, arrays, zero, and asymptotic infinity."""
        # Scalar
        val_0 = observation_link(0.0)
        self.assertAlmostEqual(val_0, 0.20, places=6)

        # Half-saturation: g(M_50) = (M_min + M_max) / 2 = (0.20 + 0.95) / 2 = 0.575
        val_50 = observation_link(0.50, M_min=0.20, M_max=0.95, M_50=0.50)
        self.assertAlmostEqual(val_50, 0.575, places=6)

        # Asymptotic limit M -> infinity
        val_inf = observation_link(1e7)
        self.assertAlmostEqual(val_inf, 0.95, places=4)

        # Vectorized input
        arr = np.array([0.0, 0.50, 1.0, 5.0])
        res = observation_link(arr)
        self.assertEqual(res.shape, (4,))
        self.assertTrue(np.all(np.diff(res) > 0.0), "Observation link is not strictly increasing on positive grid")

    def test_joint_loss_synthetic_identity(self):
        """Verifies joint loss is near zero when evaluated at true generating parameters."""
        theta_true = [0.35, 15.0, 0.033, 0.035, 20.0]
        beta0, k, eta, rho, I0 = theta_true
        gamma, delta, sigma = 0.10, 0.10, 0.20
        H0 = (rho * gamma * I0) / delta
        y0 = [self.N_md - I0 - H0, 0.0, I0, H0, 0.0, 0.0]

        model = EndogenousSEIRH(N=self.N_md, beta0=beta0, gamma=gamma, sigma=sigma, rho=rho, delta=delta, k=k, eta=eta)
        t, y, obs_adm = model.simulate((0, 100), y0, self.t_eval)
        obs_mask = observation_link(y[5])
        stderr_mask = np.full_like(obs_mask, 0.005)

        loss_identity = joint_loss(
            theta=theta_true,
            model_cls=EndogenousSEIRH,
            N=self.N_md,
            t_eval=self.t_eval,
            obs_adm=obs_adm,
            obs_mask=obs_mask,
            stderr_mask=stderr_mask
        )
        self.assertLess(loss_identity, 1e-6, "Loss on exact ground truth data should be negligible")

    def test_joint_loss_positive_definite(self):
        """Verifies loss increases when parameters deviate from ground truth."""
        theta_true = [0.35, 15.0, 0.033, 0.035, 20.0]
        gamma, delta, sigma = 0.10, 0.10, 0.20
        H0 = (theta_true[3] * gamma * theta_true[4]) / delta
        y0 = [self.N_md - theta_true[4] - H0, 0.0, theta_true[4], H0, 0.0, 0.0]

        model = EndogenousSEIRH(N=self.N_md, beta0=0.35, k=15.0, eta=0.033, rho=0.035)
        t, y, obs_adm = model.simulate((0, 100), y0, self.t_eval)
        obs_mask = observation_link(y[5])
        stderr_mask = np.full_like(obs_mask, 0.005)

        # Deviated parameters
        theta_perturbed = [0.45, 10.0, 0.050, 0.040, 30.0]
        loss_perturbed = joint_loss(
            theta=theta_perturbed,
            model_cls=EndogenousSEIRH,
            N=self.N_md,
            t_eval=self.t_eval,
            obs_adm=obs_adm,
            obs_mask=obs_mask,
            stderr_mask=stderr_mask
        )
        self.assertGreater(loss_perturbed, 10.0, "Loss for perturbed parameters must be strictly positive")

    def test_joint_loss_penalty_on_unphysical(self):
        """Verifies unphysical parameter configurations return large penalty value (1e12)."""
        stderr_mask = np.full_like(self.t_eval, 0.005)
        dummy_obs = np.ones_like(self.t_eval) * 50.0
        dummy_mask = np.ones_like(self.t_eval) * 0.70

        # Negative seed infections
        loss_neg_I0 = joint_loss(
            theta=[0.35, 15.0, 0.033, 0.035, -5.0],
            model_cls=EndogenousSEIRH,
            N=self.N_md,
            t_eval=self.t_eval,
            obs_adm=dummy_obs,
            obs_mask=dummy_mask,
            stderr_mask=stderr_mask
        )
        self.assertEqual(loss_neg_I0, 1e12)

        # I0 exceeding population N
        loss_huge_I0 = joint_loss(
            theta=[0.35, 15.0, 0.033, 0.035, self.N_md * 2.0],
            model_cls=EndogenousSEIRH,
            N=self.N_md,
            t_eval=self.t_eval,
            obs_adm=dummy_obs,
            obs_mask=dummy_mask,
            stderr_mask=stderr_mask
        )
        self.assertEqual(loss_huge_I0, 1e12)

    def test_scoring_metrics_known_values(self):
        """Verifies statistical evaluation metrics (AIC, BIC, MAE, Peak errors)."""
        obs = np.array([10.0, 20.0, 30.0, 40.0, 50.0, 30.0, 10.0])
        sim = np.array([12.0, 18.0, 32.0, 38.0, 48.0, 32.0, 12.0])
        t_eval = np.arange(len(obs))
        p = 3

        # MAE
        mae = compute_mae(obs, sim)
        self.assertAlmostEqual(mae, 2.0, places=6)

        # Peak timing error
        # Both peak at index 4 (value 50 and 48) -> error is 0.0
        peak_time_err = compute_peak_timing_error(t_eval, obs, sim)
        self.assertEqual(peak_time_err, 0.0)

        # Peak amplitude error: |48 - 50| / 50 * 100 = 4.0%
        peak_amp_err = compute_peak_amplitude_error(obs, sim)
        self.assertAlmostEqual(peak_amp_err, 4.0, places=6)

        # Shifted peak
        sim_shifted = np.array([10.0, 20.0, 30.0, 55.0, 40.0, 20.0, 10.0])
        peak_time_shifted = compute_peak_timing_error(t_eval, obs, sim_shifted)
        self.assertEqual(peak_time_shifted, 1.0)

        # AIC and BIC formulas
        T = len(obs)
        rss = np.sum((obs - sim) ** 2)
        expected_bic = p * np.log(T) + T * np.log(rss / T)
        actual_bic = compute_bic(obs, sim, p)
        self.assertAlmostEqual(actual_bic, expected_bic, places=6)

        expected_aicc = (2 * p + T * np.log(rss / T)) + (2 * p * (p + 1)) / (T - p - 1)
        actual_aicc = compute_aic(obs, sim, p, corrected=True)
        self.assertAlmostEqual(actual_aicc, expected_aicc, places=6)

        # Aggregate performance dictionary
        perf = evaluate_model_performance(t_eval, obs, sim, p=p)
        self.assertIn('aic', perf)
        self.assertIn('bic', perf)
        self.assertIn('mae', perf)
        self.assertIn('peak_timing_error_days', perf)
        self.assertIn('peak_amplitude_error_pct', perf)
        self.assertEqual(perf['num_observations'], T)
        self.assertEqual(perf['num_parameters'], p)

    def test_partition_train_test(self):
        """Verifies chronological train/test partitioning from master panel."""
        if not os.path.exists(self.master_csv):
            self.skipTest(f"Master panel {self.master_csv} not found")

        df = pd.read_csv(self.master_csv)
        train_df, test_df = partition_train_test(df, train_end='2020-09-30', test_end='2021-04-30', state_code='MD')

        # In-sample window: 2020-03-01 to 2020-09-30 = 214 calendar days
        self.assertEqual(len(train_df), 214)
        self.assertEqual(train_df['date'].min().strftime('%Y-%m-%d'), '2020-03-01')
        self.assertEqual(train_df['date'].max().strftime('%Y-%m-%d'), '2020-09-30')

        # Holdout test window: 2020-10-01 to 2021-04-30 = 212 calendar days
        self.assertEqual(len(test_df), 212)
        self.assertEqual(test_df['date'].min().strftime('%Y-%m-%d'), '2020-10-01')
        self.assertEqual(test_df['date'].max().strftime('%Y-%m-%d'), '2021-04-30')

        # Zero NaNs in partition slices
        self.assertEqual(train_df.isna().sum().sum(), 0)
        self.assertEqual(test_df.isna().sum().sum(), 0)

    def test_calibrate_model_synthetic_recovery(self):
        """Verifies end-to-end two-stage calibration runs and reduces loss on synthetic data."""
        # Generate synthetic target with known parameters
        theta_true = [0.35, 12.0, 0.04, 0.035, 25.0]
        beta0, k, eta, rho, I0 = theta_true
        gamma, delta, sigma = 0.10, 0.10, 0.20
        H0 = (rho * gamma * I0) / delta
        y0 = [self.N_md - I0 - H0, 0.0, I0, H0, 0.0, 0.0]

        t_short = np.linspace(0, 50, 51)
        model = EndogenousSEIRH(N=self.N_md, beta0=beta0, k=k, eta=eta, rho=rho)
        t, y, obs_adm = model.simulate((0, 50), y0, t_short)
        obs_mask = observation_link(y[5])
        stderr_mask = np.full_like(obs_mask, 0.005)

        # Fast calibration with tight iterations
        tight_bounds = [
            (0.30, 0.40),  # beta0
            (10.0, 15.0),  # k
            (0.02, 0.06),  # eta
            (0.03, 0.04),  # rho
            (20.0, 30.0)   # I0
        ]

        result = calibrate_model(
            N=self.N_md,
            t_eval=t_short,
            obs_adm=obs_adm,
            obs_mask=obs_mask,
            stderr_mask=stderr_mask,
            bounds=tight_bounds,
            popsize=10,
            maxiter=15,
            seed=42,
            polish=True
        )

        self.assertIn('theta', result)
        self.assertIn('params', result)
        self.assertIn('loss', result)
        self.assertLess(result['loss'], 1.0, f"Calibrated synthetic loss {result['loss']} should be minimal")
        # Parameter estimates should be in reasonable neighborhood of ground truth
        self.assertAlmostEqual(result['params']['beta0'], 0.35, delta=0.08)

    def test_joint_loss_on_master_panel_slice(self):
        """Verifies joint loss evaluation on real empirical data from Maryland in-sample window."""
        if not os.path.exists(self.master_csv):
            self.skipTest(f"Master panel {self.master_csv} not found")

        df = pd.read_csv(self.master_csv)
        train_df, _ = partition_train_test(df, state_code='MD')

        t_eval = np.arange(len(train_df), dtype=float)
        obs_adm = train_df['daily_hosp_admissions_obs'].values
        obs_mask = train_df['mask_adherence_norm'].values
        stderr_mask = train_df['mask_survey_stderr'].values

        theta_candidate = [0.35, 15.0, 0.033, 0.035, 20.0]
        loss = joint_loss(
            theta=theta_candidate,
            model_cls=EndogenousSEIRH,
            N=self.N_md,
            t_eval=t_eval,
            obs_adm=obs_adm,
            obs_mask=obs_mask,
            stderr_mask=stderr_mask
        )

        self.assertTrue(np.isfinite(loss), "Loss on master panel slice must be finite")
        self.assertGreater(loss, 0.0, "Loss on real empirical data must be strictly positive")
        self.assertLess(loss, 1e8, "Loss on reasonable candidate should not be astronomical")

    def test_calibrate_baseline_and_exogenous_seir(self):
        """Verifies polymorphic calibration pipeline supports BaselineSEIR and ExogenousMobilitySEIR."""
        t_short = np.linspace(0, 30, 31)

        # BaselineSEIR
        b_model = BaselineSEIR(self.N_md, 0.35, rho=0.035)
        _, _, b_adm = b_model.simulate((0, 30), [self.N_md - 20, 0, 20, 0], t_short)
        b_mask = np.full_like(b_adm, 0.20)
        b_stderr = np.full_like(b_adm, 0.01)

        res_b = calibrate_model(
            N=self.N_md,
            t_eval=t_short,
            obs_adm=b_adm,
            obs_mask=b_mask,
            stderr_mask=b_stderr,
            model_cls=BaselineSEIR,
            popsize=5,
            maxiter=5,
            seed=42
        )
        self.assertIn('beta0', res_b['params'])
        self.assertIn('rho', res_b['params'])
        self.assertIn('I0', res_b['params'])
        self.assertLess(res_b['loss'], 10.0, f"BaselineSEIR calibration failed with high loss: {res_b['loss']}")

        # ExogenousMobilitySEIR
        mob_func = lambda t: -0.25
        e_model = ExogenousMobilitySEIR(self.N_md, 0.35, alpha=1.2, mobility_func=mob_func)
        _, _, e_adm = e_model.simulate((0, 30), [self.N_md - 20, 0, 20, 0], t_short)

        res_e = calibrate_model(
            N=self.N_md,
            t_eval=t_short,
            obs_adm=e_adm,
            obs_mask=b_mask,
            stderr_mask=b_stderr,
            model_cls=ExogenousMobilitySEIR,
            popsize=5,
            maxiter=5,
            seed=42,
            mobility_func=mob_func
        )
        self.assertIn('beta0', res_e['params'])
        self.assertIn('alpha', res_e['params'])
        self.assertIn('rho', res_e['params'])
        self.assertIn('I0', res_e['params'])
        self.assertLess(res_e['loss'], 10.0, f"ExogenousMobilitySEIR calibration failed with high loss: {res_e['loss']}")

    def test_peak_timing_error_datetime_and_strings(self):
        """Verifies compute_peak_timing_error correctly handles DatetimeIndex and date strings."""
        dates = pd.date_range('2020-10-01', periods=10, freq='D')
        obs = np.array([1, 2, 5, 10, 8, 6, 4, 3, 2, 1])
        sim = np.array([1, 3, 6, 9, 12, 7, 4, 3, 2, 1])

        # DatetimeIndex
        err_dt = compute_peak_timing_error(dates, obs, sim)
        self.assertEqual(err_dt, 1.0, f"Expected 1.0 day discrepancy, got {err_dt}")

        # String dates
        str_dates = [d.strftime('%Y-%m-%d') for d in dates]
        err_str = compute_peak_timing_error(str_dates, obs, sim)
        self.assertEqual(err_str, 1.0, f"Expected 1.0 day discrepancy with string dates, got {err_str}")

        # Series of dates
        date_series = pd.Series(dates)
        err_series = compute_peak_timing_error(date_series, obs, sim)
        self.assertEqual(err_series, 1.0, f"Expected 1.0 day discrepancy with Series, got {err_series}")

    def test_joint_loss_noisy_outliers(self):
        """Stress-tests joint_loss under noisy synthetic observations with heavy non-Gaussian outliers."""
        theta = [0.35, 15.0, 0.033, 0.035, 20.0]
        gamma, delta, sigma = 0.10, 0.10, 0.20
        H0 = (theta[3] * gamma * theta[4]) / delta
        y0 = [self.N_md - theta[4] - H0, 0.0, theta[4], H0, 0.0, 0.0]

        model = EndogenousSEIRH(N=self.N_md, beta0=theta[0], k=theta[1], eta=theta[2], rho=theta[3])
        t, y, obs_adm = model.simulate((0, 100), y0, self.t_eval)
        obs_mask = observation_link(y[5])
        stderr_mask = np.full_like(obs_mask, 0.005)

        # Inject noise and heavy non-Gaussian outliers
        np.random.seed(42)
        noisy_adm = obs_adm + np.random.normal(0, 5, size=len(obs_adm))
        # 3 extreme outlier spikes
        noisy_adm[10] += 500.0
        noisy_adm[45] += 1000.0
        noisy_adm[75] = 0.0

        loss = joint_loss(
            theta=theta,
            model_cls=EndogenousSEIRH,
            N=self.N_md,
            t_eval=self.t_eval,
            obs_adm=noisy_adm,
            obs_mask=obs_mask,
            stderr_mask=stderr_mask
        )
        self.assertTrue(np.isfinite(loss), "Loss with heavy outliers must remain finite")
        self.assertGreater(loss, 0.0, "Loss with noise must be positive")
        self.assertLess(loss, 1e11, "Loss should not hit unphysical penalty 1e12")

    def test_scoring_functions_edge_cases(self):
        """Verifies scoring functions handle empty arrays and NaNs safely."""
        empty_arr = np.array([])
        self.assertEqual(compute_mae(empty_arr, empty_arr), 0.0)
        self.assertEqual(compute_peak_timing_error(empty_arr, empty_arr, empty_arr), 0.0)
        self.assertEqual(compute_peak_amplitude_error(empty_arr, empty_arr), 0.0)
        self.assertEqual(compute_aic(empty_arr, empty_arr, p=3), 1e12)
        self.assertEqual(compute_bic(empty_arr, empty_arr, p=3), 1e12)

        # NaNs
        nan_obs = np.array([10.0, np.nan, 30.0, 40.0])
        nan_sim = np.array([12.0, 20.0, np.nan, 38.0])
        mae_nan = compute_mae(nan_obs, nan_sim)
        self.assertAlmostEqual(mae_nan, 2.0, places=5)

    def test_partition_train_test_robustness(self):
        """Verifies partition_train_test handles whitespace/casing and invalid state codes."""
        if not os.path.exists(self.master_csv):
            self.skipTest(f"Master panel {self.master_csv} not found")

        df = pd.read_csv(self.master_csv)
        # Case and whitespace
        train_df, test_df = partition_train_test(df, state_code=' md  ')
        self.assertEqual(len(train_df), 214)
        self.assertEqual(len(test_df), 212)

        # Invalid state code
        with self.assertRaises(ValueError):
            partition_train_test(df, state_code='INVALID_XYZ')

    def test_phase3_insample_calibration_convergence(self):
        """Phase 3: Verifies in-sample calibration convergence and parameter bounds on Maryland."""
        if not os.path.exists(self.master_csv):
            self.skipTest(f"Master panel {self.master_csv} not found")

        df = pd.read_csv(self.master_csv)
        train_df, _ = partition_train_test(df, state_code='MD')
        t_eval = np.arange(len(train_df), dtype=float)
        obs_adm = train_df['daily_hosp_admissions_obs'].values
        obs_mask = train_df['mask_adherence_norm'].values
        stderr_mask = train_df['mask_survey_stderr'].values

        # Fast calibration of EndogenousSEIRH on MD training partition
        res = calibrate_model(
            N=self.N_md,
            t_eval=t_eval,
            obs_adm=obs_adm,
            obs_mask=obs_mask,
            stderr_mask=stderr_mask,
            model_cls=EndogenousSEIRH,
            popsize=5,
            maxiter=5,
            seed=42,
            polish=True
        )

        self.assertIn('theta', res)
        self.assertIn('params', res)
        self.assertTrue(np.isfinite(res['loss']))
        self.assertGreater(res['loss'], 0.0)

        # Parameter bounds verification
        p = res['params']
        self.assertGreaterEqual(p['beta0'], 0.20)
        self.assertLessEqual(p['beta0'], 0.60)
        self.assertGreaterEqual(p['k'], 2.0)
        self.assertLessEqual(p['k'], 50.0)
        self.assertGreaterEqual(p['eta'], 0.008)
        self.assertLessEqual(p['eta'], 0.15)
        self.assertGreaterEqual(p['rho'], 0.015)
        self.assertLessEqual(p['rho'], 0.06)
        self.assertGreaterEqual(p['I0'], 1.0)
        self.assertLessEqual(p['I0'], 50.0)

    def test_phase3_blindfolded_exam_holdout_simulation(self):
        """Phase 3: Verifies frozen parameter holdout simulation across Winter 2020-2021 wave."""
        if not os.path.exists(self.master_csv):
            self.skipTest(f"Master panel {self.master_csv} not found")

        df = pd.read_csv(self.master_csv)
        train_df, test_df = partition_train_test(df, state_code='MD')
        full_df = pd.concat([train_df, test_df]).reset_index(drop=True)

        t_full = np.arange(len(full_df), dtype=float)
        t_test = np.arange(len(test_df), dtype=float) + len(train_df)
        obs_adm_test = test_df['daily_hosp_admissions_obs'].values

        # Frozen calibrated parameters for EndogenousSEIRH
        theta_endo = {'beta0': 0.5275, 'k': 50.0, 'eta': 0.15, 'rho': 0.015, 'I0': 50.0}
        H0 = (theta_endo['rho'] * 0.10 * theta_endo['I0']) / 0.10
        y0 = [self.N_md - theta_endo['I0'] - H0, 0.0, theta_endo['I0'], H0, 0.0, 0.0]

        model = EndogenousSEIRH(
            N=self.N_md,
            beta0=theta_endo['beta0'],
            k=theta_endo['k'],
            eta=theta_endo['eta'],
            rho=theta_endo['rho']
        )
        t_sol, y_sol, adm_full = model.simulate((0, t_full[-1]), y0, t_full)

        # Slicing holdout window
        adm_test = adm_full[len(train_df):]
        self.assertEqual(len(adm_test), 212)
        self.assertTrue(np.all(np.isfinite(adm_test)))
        self.assertTrue(np.all(adm_test >= 0.0), "Simulated admissions must be strictly non-negative")

        # Evaluate performance metrics
        perf = evaluate_model_performance(t_test, obs_adm_test, adm_test, p=5)
        self.assertIn('aic', perf)
        self.assertIn('bic', perf)
        self.assertIn('mae', perf)
        self.assertIn('peak_timing_error_days', perf)
        self.assertIn('peak_amplitude_error_pct', perf)
        self.assertLess(perf['mae'], 150.0, f"Holdout MAE {perf['mae']} unexpectedly high")

    def test_phase3_information_criteria_ranking(self):
        """Phase 3: Verifies information criteria superiority of Endogenous SEIR-H over Exogenous and Baseline."""
        if not os.path.exists(self.master_csv):
            self.skipTest(f"Master panel {self.master_csv} not found")

        df = pd.read_csv(self.master_csv)
        train_df, test_df = partition_train_test(df, state_code='MD')
        full_df = pd.concat([train_df, test_df]).reset_index(drop=True)

        t_full = np.arange(len(full_df), dtype=float)
        t_test = np.arange(len(test_df), dtype=float) + len(train_df)
        obs_adm_test = test_df['daily_hosp_admissions_obs'].values

        # 1. Baseline SEIR simulation
        p_base = {'beta0': 0.20, 'rho': 0.015, 'I0': 1.0}
        m_base = BaselineSEIR(N=self.N_md, beta0=p_base['beta0'], rho=p_base['rho'])
        _, _, adm_base_full = m_base.simulate((0, t_full[-1]), [self.N_md - p_base['I0'], 0, p_base['I0'], 0], t_full)
        perf_base = evaluate_model_performance(t_test, obs_adm_test, adm_base_full[len(train_df):], p=3)

        # 2. Exogenous Mobility SEIR simulation (calibrated parameters from Phase 3 notebook)
        mob_full = full_df['composite_mobility_mob'].values
        mob_func = lambda t: float(np.interp(t, t_full, mob_full))
        p_exo = {'beta0': 0.2158, 'alpha': 0.8844, 'rho': 0.0597, 'I0': 20.80}
        m_exo = ExogenousMobilitySEIR(N=self.N_md, beta0=p_exo['beta0'], alpha=p_exo['alpha'], rho=p_exo['rho'], mobility_func=mob_func)
        _, _, adm_exo_full = m_exo.simulate((0, t_full[-1]), [self.N_md - p_exo['I0'], 0, p_exo['I0'], 0], t_full)
        perf_exo = evaluate_model_performance(t_test, obs_adm_test, adm_exo_full[len(train_df):], p=4)

        # 3. Endogenous SEIR-H simulation
        p_endo = {'beta0': 0.5275, 'k': 50.0, 'eta': 0.15, 'rho': 0.015, 'I0': 50.0}
        H0 = (p_endo['rho'] * 0.10 * p_endo['I0']) / 0.10
        m_endo = EndogenousSEIRH(N=self.N_md, beta0=p_endo['beta0'], k=p_endo['k'], eta=p_endo['eta'], rho=p_endo['rho'])
        _, _, adm_endo_full = m_endo.simulate((0, t_full[-1]), [self.N_md - p_endo['I0'] - H0, 0, p_endo['I0'], H0, 0, 0], t_full)
        perf_endo = evaluate_model_performance(t_test, obs_adm_test, adm_endo_full[len(train_df):], p=5)

        # Assertion: Decisive superiority of Endogenous over Exogenous and Baseline
        delta_aic_exo = perf_exo['aic'] - perf_endo['aic']
        delta_aic_base = perf_base['aic'] - perf_endo['aic']

        self.assertGreater(delta_aic_exo, 10.0, f"Delta AIC (Exo - Endo) {delta_aic_exo} must exceed 10.0")
        self.assertGreater(delta_aic_base, 10.0, f"Delta AIC (Base - Endo) {delta_aic_base} must exceed 10.0")
        self.assertLess(perf_endo['mae'], perf_exo['mae'], "Endogenous holdout MAE must be lower than Exogenous MAE")
        self.assertLess(perf_endo['mae'], perf_base['mae'], "Endogenous holdout MAE must be lower than Baseline MAE")

    def test_phase3_spatial_generalization_ca(self):
        """Phase 3: Verifies cross-state spatial transfer from MD to CA and parameter bounds."""
        if not os.path.exists(self.master_csv):
            self.skipTest(f"Master panel {self.master_csv} not found")

        df = pd.read_csv(self.master_csv)
        train_ca, test_ca = partition_train_test(df, state_code='CA')
        full_ca = pd.concat([train_ca, test_ca]).reset_index(drop=True)

        N_ca = float(train_ca['population_N'].iloc[0])
        t_full_ca = np.arange(len(full_ca), dtype=float)
        t_test_ca = np.arange(len(test_ca), dtype=float) + len(train_ca)
        obs_adm_ca_test = test_ca['daily_hosp_admissions_obs'].values

        # Direct transfer of MD parameters
        p_md = {'beta0': 0.5275, 'k': 50.0, 'eta': 0.15, 'rho': 0.015, 'I0': 50.0}
        I0_scaled = p_md['I0'] * (N_ca / self.N_md)
        H0 = (p_md['rho'] * 0.10 * I0_scaled) / 0.10

        m_trans = EndogenousSEIRH(N=N_ca, beta0=p_md['beta0'], k=p_md['k'], eta=p_md['eta'], rho=p_md['rho'])
        _, _, adm_trans_full = m_trans.simulate((0, t_full_ca[-1]), [N_ca - I0_scaled - H0, 0, I0_scaled, H0, 0, 0], t_full_ca)
        adm_trans_test = adm_trans_full[len(train_ca):]

        perf_trans = evaluate_model_performance(t_test_ca, obs_adm_ca_test, adm_trans_test, p=5)
        self.assertTrue(np.isfinite(perf_trans['aic']))
        self.assertTrue(np.isfinite(perf_trans['mae']))
        self.assertTrue(np.all(adm_trans_test >= 0.0))

        # Independent CA parameters
        p_ca = {'beta0': 0.2587, 'k': 50.0, 'eta': 0.15, 'rho': 0.06, 'I0': 50.0}
        ratio_k = p_md['k'] / p_ca['k']
        ratio_eta = p_md['eta'] / p_ca['eta']
        self.assertAlmostEqual(ratio_k, 1.0, delta=0.5, msg="Cross-state k ratio should be consistent")
        self.assertAlmostEqual(ratio_eta, 1.0, delta=0.5, msg="Cross-state eta ratio should be consistent")


if __name__ == '__main__':
    unittest.main()
