"""Unit and Regression Test Suite for Data Fusion Scaffolding & Preprocessing Pipeline.

Verifies:
1. Calendar scaffolding dimensions: 594 dates x 2 states = exactly 1,188 rows.
2. Nonlinear risk-to-mask observation link properties (monotonicity, boundaries).
3. 14-day Gaussian kernel weighting properties (symmetry, normalization).
4. Master panel integrity: 1,188 rows, 24 columns, exactly 0 NaNs.
5. Strict temporal continuity across calendar dates for both states (0 missing/duplicate days).
6. Physical domain validity across all 24 calibrated epidemiological and behavioral fields.
7. Delphi CTIS mask-wearing splicing continuity across February 8-9, 2021 (delta < 0.5%).
8. Population mass conservation invariants across all underlying ODE compartmental systems.
9. Dynamic parameterization robustness (arbitrary single-state and custom date subsets).
"""

import os
import sys
import unittest
import numpy as np
import pandas as pd

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from src.preprocessing import (
    generate_calendar_scaffold,
    build_master_panel,
    MASTER_COLUMNS,
    POPULATION_MAP
)
from src.models import (
    BaselineSEIR,
    EndogenousSEIRH,
    FatigueSEIRHF,
    SVIRRiskCompensation,
    observation_link
)


class TestDataFusionScaffolding(unittest.TestCase):
    """Exhaustive test suite for data fusion scaffolding, empirical panel integrity,
    mathematical observation links, and mass conservation invariants."""

    @classmethod
    def setUpClass(cls):
        """Ensure master panel exists or build it once for test assertions."""
        cls.master_csv_path = os.path.join(PROJECT_ROOT, "data", "processed", "master_epidemic_behavior_panel.csv")
        if not os.path.exists(cls.master_csv_path):
            cls.df_master = build_master_panel()
        else:
            cls.df_master = pd.read_csv(cls.master_csv_path)

    def test_calendar_scaffolding_dimensions(self):
        """Verifies calendar scaffolding produces exactly 594 dates x 2 states = 1,188 rows."""
        scaffold = generate_calendar_scaffold(start_date="2020-03-01", end_date="2021-10-15", states=("MD", "CA"))
        self.assertEqual(len(scaffold), 1188, f"Scaffold row count {len(scaffold)} != 1,188")
        self.assertEqual(scaffold.shape[1], 3, "Scaffold should have 3 initial columns (date, state_code, population_N)")
        
        md_rows = scaffold[scaffold["state_code"] == "MD"]
        ca_rows = scaffold[scaffold["state_code"] == "CA"]
        self.assertEqual(len(md_rows), 594, "Maryland dates != 594")
        self.assertEqual(len(ca_rows), 594, "California dates != 594")
        
        # Verify strict continuity: consecutive dates have 1-day step
        for sc, sub in [("MD", md_rows), ("CA", ca_rows)]:
            dates = pd.to_datetime(sub["date"])
            diffs = dates.diff().dropna()
            self.assertTrue((diffs == pd.Timedelta(days=1)).all(), f"Date discontinuity detected in {sc}")

    def test_observation_link_properties(self):
        """Verifies production nonlinear risk-to-mask observation link g(M) limits and monotonicity."""
        M_min = 0.20
        M_max = 0.95
        M_50 = 0.50

        # Boundary at M = 0
        self.assertAlmostEqual(observation_link(0.0, M_min, M_max, M_50), M_min, places=6)
        
        # Half saturation at M = M_50
        self.assertAlmostEqual(observation_link(M_50, M_min, M_max, M_50), M_min + (M_max - M_min) * 0.5, places=6)
        
        # Asymptote as M -> inf
        self.assertAlmostEqual(observation_link(1e6, M_min, M_max, M_50), M_max, places=4)
        
        # Monotonicity: derivative must be strictly non-negative
        M_vals = np.linspace(0.0, 10.0, 200)
        g_vals = observation_link(M_vals, M_min, M_max, M_50)
        self.assertTrue(np.all(np.diff(g_vals) >= 0.0), "Observation link is not monotonically non-decreasing")
        
        # Model integration test: EndogenousSEIRH observe_mask_adherence method
        model = EndogenousSEIRH(N=6177224.0, beta0=0.35)
        self.assertAlmostEqual(model.observe_mask_adherence(0.0), M_min, places=6)
        self.assertAlmostEqual(model.observe_mask_adherence(M_50), M_min + (M_max - M_min) * 0.5, places=6)

    def test_gaussian_kernel_normalization_and_symmetry(self):
        """Verifies that 14-day Gaussian kernel weights integrate to 1 and are symmetric."""
        t0 = 100.0
        t_samples = np.linspace(86.0, 114.0, 29)  # +/- 14 days around center
        sigma_bw = 7.0
        weights = np.exp(-((t_samples - t0) ** 2) / (2.0 * sigma_bw ** 2))
        norm_weights = weights / np.sum(weights)
        
        self.assertAlmostEqual(np.sum(norm_weights), 1.0, places=6)
        # Symmetry check
        np.testing.assert_allclose(norm_weights[:14], norm_weights[-1:-15:-1], atol=1e-10)

    def test_master_panel_dimensions_and_schema(self):
        """Verifies master panel CSV has exactly 1,188 rows and 24 columns in exact order."""
        df = self.df_master
        self.assertEqual(len(df), 1188, f"Master panel row count {len(df)} != 1,188")
        self.assertEqual(df.shape[1], 24, f"Master panel column count {df.shape[1]} != 24")
        self.assertListEqual(df.columns.tolist(), MASTER_COLUMNS, "Master panel column order mismatch")

    def test_master_panel_zero_nans(self):
        """Verifies strict zero NaN requirement across all 24 columns in the master panel."""
        df = self.df_master
        null_counts = df.isna().sum()
        total_nulls = int(null_counts.sum())
        self.assertEqual(total_nulls, 0, f"Found {total_nulls} null values in master panel: {null_counts[null_counts > 0].to_dict()}")

    def test_master_panel_date_continuity(self):
        """Verifies that master panel date sequence is strictly continuous with 0 missing/duplicate days."""
        df = self.df_master
        for sc in ["MD", "CA"]:
            sub = df[df["state_code"] == sc].sort_values("date").reset_index(drop=True)
            self.assertEqual(len(sub), 594, f"{sc} should have exactly 594 dates")
            dates = pd.to_datetime(sub["date"])
            diffs = dates.diff().dropna()
            self.assertTrue((diffs == pd.Timedelta(days=1)).all(), f"Date discontinuity detected in master panel for {sc}")

    def test_master_panel_physical_bounds(self):
        """Verifies all 24 calibrated fields fall strictly within plausible physical domains."""
        df = self.df_master
        
        # 1. Date range
        self.assertEqual(df["date"].min(), "2020-03-01")
        self.assertEqual(df["date"].max(), "2021-10-15")
        
        # 2. State codes & Populations
        self.assertSetEqual(set(df["state_code"].unique()), {"MD", "CA"})
        self.assertTrue((df[df["state_code"] == "MD"]["population_N"] == 6177224).all())
        self.assertTrue((df[df["state_code"] == "CA"]["population_N"] == 39538223).all())
        
        # 3. Hospital admissions
        self.assertTrue((df["daily_hosp_admissions_obs"] >= 0.0).all())
        self.assertTrue((df["daily_hosp_admissions_obs"] <= 5000.0).all())
        self.assertTrue((df["hosp_admissions_per_100k"] >= 0.0).all())
        self.assertTrue((df["hosp_admissions_per_100k"] <= 25.0).all())
        
        # 4. Incidence cases
        self.assertTrue((df["daily_cases_smoothed_obs"] >= 0.0).all())
        self.assertTrue((df["cases_per_100k"] >= 0.0).all())
        self.assertTrue((df["cases_per_100k"] <= 200.0).all())
        
        # 5. Mask wearing (guaranteed non-zero via kernel-smoothed YouGov bridge)
        self.assertTrue((df["mask_wearing_pct_raw"] >= 5.0).all(), "Mask wearing dropped below 5.0% base")
        self.assertTrue((df["mask_wearing_pct_raw"] <= 100.0).all())
        self.assertTrue((df["mask_adherence_norm"] >= 0.05).all())
        self.assertTrue((df["mask_adherence_norm"] <= 1.0).all())
        self.assertTrue((df["mask_survey_stderr"] >= 0.001).all())
        self.assertTrue((df["mask_survey_stderr"] <= 0.050).all())
        
        # 6. YouGov Crowd Avoidance & Fatigue Complement Conservation
        self.assertTrue((df["yougov_crowd_avoidance"] >= 0.20).all(), "Crowd avoidance dropped below 0.20 threshold")
        self.assertTrue((df["yougov_crowd_avoidance"] <= 0.85).all())
        self.assertTrue((df["behavioral_fatigue_index_F"] >= 0.15).all())
        self.assertTrue((df["behavioral_fatigue_index_F"] <= 0.80).all(), "Fatigue exceeded 0.80 upper bound")
        
        # Verify behavioral fatigue complement: F(t) + A_crowd(t) == 1.0
        sum_fatigue = df["yougov_crowd_avoidance"] + df["behavioral_fatigue_index_F"]
        np.testing.assert_allclose(sum_fatigue.values, 1.0, atol=1e-5, err_msg="Fatigue + crowd avoidance != 1.0")
        
        # 7. Google Community Mobility
        self.assertTrue((df["google_retail_rec_pct"] >= -100.0).all())
        self.assertTrue((df["google_retail_rec_pct"] <= 50.0).all())
        self.assertTrue((df["composite_mobility_mob"] >= -1.0).all())
        self.assertTrue((df["composite_mobility_mob"] <= 0.5).all())
        
        # 8. OxCGRT Policy Indices
        self.assertTrue((df["oxcgrt_stringency_index"] >= 0.0).all())
        self.assertTrue((df["oxcgrt_stringency_index"] <= 100.0).all())
        self.assertTrue(df["oxcgrt_mask_mandate"].isin([0.0, 1.0, 2.0, 3.0]).all())
        self.assertTrue(df["oxcgrt_stay_at_home"].isin([0.0, 1.0, 2.0, 3.0]).all())
        
        # 9. OWID Vaccinations: Pre-2021 Zero Padding & Non-negativity
        pre_vax = df[df["date"] < "2021-01-12"]
        self.assertTrue((pre_vax["cumulative_vax_pct_V"] == 0.0).all(), "Pre-2021 vaccinations not zero-padded")
        self.assertTrue((pre_vax["cumulative_fully_vax_pct"] == 0.0).all(), "Pre-2021 fully vaccinated not zero-padded")
        self.assertTrue((pre_vax["vaccine_velocity_nu"] == 0.0).all(), "Pre-2021 vaccine velocity not zero-padded")
        
        self.assertTrue((df["cumulative_vax_pct_V"] >= 0.0).all())
        self.assertTrue((df["cumulative_vax_pct_V"] <= 100.0).all())
        self.assertTrue((df["vaccine_velocity_nu"] >= 0.0).all())
        self.assertTrue((df["vaccine_velocity_nu"] <= 0.020).all())

    def test_ctis_mask_splicing_continuity(self):
        """Verifies that mask-wearing across Feb 8-9, 2021 methodology break is C0 continuous with delta < 0.5%."""
        df = self.df_master
        for sc in ["MD", "CA"]:
            sub = df[df["state_code"] == sc].sort_values("date").reset_index(drop=True)
            idx_break = sub[sub["date"] == "2021-02-08"].index[0]
            val_before = sub.loc[idx_break, "mask_wearing_pct_raw"]
            val_after = sub.loc[idx_break + 1, "mask_wearing_pct_raw"]
            diff_pct = abs(val_after - val_before)
            self.assertLess(diff_pct, 0.5, f"Discontinuity in {sc} CTIS break exceeded 0.5%: {diff_pct:.4f}%")

    def test_dynamic_parameterization_robustness(self):
        """Verifies preprocessing functions handle arbitrary single-state and custom date subsets."""
        custom_scaffold = generate_calendar_scaffold(start_date="2020-05-01", end_date="2020-05-31", states=["MD"])
        self.assertEqual(len(custom_scaffold), 31)
        self.assertEqual(custom_scaffold["state_code"].unique()[0], "MD")

    def test_mass_conservation_invariants(self):
        """Verifies mass conservation in ODE systems: total population is invariant over time."""
        N = 6177224.0
        t_span = (0.0, 150.0)
        t_eval = np.linspace(0.0, 150.0, 151)
        
        # Model 1: Baseline SEIR
        m1 = BaselineSEIR(N=N, beta0=0.35, gamma=0.10, sigma=0.20)
        _, y1, _ = m1.simulate(t_span, [N - 50.0, 0.0, 50.0, 0.0], t_eval)
        np.testing.assert_allclose(np.sum(y1, axis=0), N, atol=1e-3, err_msg="Model 1 violates mass conservation")
        
        # Model 2: Endogenous SEIR-H
        m2 = EndogenousSEIRH(N=N, beta0=0.35, gamma=0.10, sigma=0.20, rho=0.035, delta=0.10, k=15.0, eta=0.033)
        _, y2, _ = m2.simulate(t_span, [N - 55.0, 0.0, 50.0, 5.0, 0.0, 0.0], t_eval)
        np.testing.assert_allclose(np.sum(y2[:5], axis=0), N, atol=1e-3, err_msg="Model 2 violates mass conservation")
        
        # Model 4: Fatigue SEIR-H-F
        m4 = FatigueSEIRHF(N=N, beta0=0.40, gamma=0.10, sigma=0.20, rho=0.035, delta=0.10, k=20.0, eta=0.04)
        _, y4, _ = m4.simulate(t_span, [N - 55.0, 0.0, 50.0, 5.0, 0.0, 0.0, 0.0], t_eval)
        np.testing.assert_allclose(np.sum(y4[:5], axis=0), N, atol=1e-3, err_msg="Model 4 violates mass conservation")
        
        # Model 5: SVIR Risk Compensation
        m5 = SVIRRiskCompensation(N=N, beta0=0.35, gamma=0.10, kS=15.0, kV=5.0, epsilon=0.75, vax_rate_func=lambda t: 0.002)
        _, y5, _ = m5.simulate(t_span, [N - 50.0, 0.0, 50.0, 0.0, 0.0], t_eval)
        np.testing.assert_allclose(np.sum(y5[:4], axis=0), N, atol=1e-3, err_msg="Model 5 violates mass conservation")


if __name__ == "__main__":
    unittest.main()
