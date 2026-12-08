"""Unit and Regression Test Suite for Empirical Data Ingestion Pipeline.

Verifies:
1. Blueprint Assertion 1.1: Cached raw files exist in data/raw/ with size > 100 KB.
2. Blueprint Assertion 1.2: Delphi signals contain required signals for MD and CA.
3. Blueprint Assertion 1.3: YouGov dataset contains exactly 33,940 rows and 424 columns.
4. Blueprint Assertion 1.4: Google mobility contains Maryland and California rows with county == 'Total' (718 rows each).
5. Blueprint Assertion 1.5: OWID vaccinations dataset contains records for Maryland and California.
6. Offline synthetic fallback generators execute successfully and match expected schemas.
"""

import os
import sys
import unittest
import pandas as pd

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from src.data_ingestion import (
    DATA_RAW_DIR,
    fetch_delphi_signals,
    fetch_yougov_survey,
    fetch_oxcgrt_policy,
    fetch_google_mobility,
    fetch_owid_vaccinations,
    _generate_synthetic_delphi,
    _generate_synthetic_yougov,
    _generate_synthetic_oxcgrt,
    _generate_synthetic_google_mobility,
    _generate_synthetic_owid
)


class TestDataIngestion(unittest.TestCase):
    """Verifies empirical raw data cache integrity, schema constraints, and synthetic generators."""

    def test_raw_cache_file_existence_and_size(self):
        """Assertion 1.1: Verifies raw cached files exist in data/raw/ with size > 100 KB."""
        required_files = [
            "delphi_signals.csv",
            "yougov_united_states.csv",
            "oxcgrt_subnational_us.csv",
            "google_mobility_md_ca.csv",
            "owid_us_state_vaccinations.csv"
        ]
        for filename in required_files:
            filepath = os.path.join(DATA_RAW_DIR, filename)
            self.assertTrue(os.path.exists(filepath), f"Raw cache file missing: {filepath}")
            size_kb = os.path.getsize(filepath) / 1024.0
            self.assertGreater(size_kb, 100.0, f"File {filename} size {size_kb:.1f} KB is <= 100 KB")

    def test_delphi_signals_schema_and_geos(self):
        """Assertion 1.2: Verifies Delphi dataset contains required signals for MD and CA."""
        df = fetch_delphi_signals()
        self.assertIn("signal", df.columns)
        self.assertIn("geo_value", df.columns)
        self.assertIn("value", df.columns)
        
        signals = set(df["signal"].unique())
        required_signals = {
            "smoothed_wwearing_mask",
            "smoothed_wwearing_mask_7d",
            "confirmed_admissions_covid_1d",
            "confirmed_7dav_incidence_num"
        }
        self.assertTrue(required_signals.issubset(signals), f"Missing Delphi signals: {required_signals - signals}")
        
        geos = set(df["geo_value"].str.lower().unique())
        self.assertIn("md", geos)
        self.assertIn("ca", geos)

    def test_yougov_dataset_dimensions_and_states(self):
        """Assertion 1.3: Verifies YouGov dataset contains exactly 33,940 rows and 424 columns."""
        df = fetch_yougov_survey()
        self.assertEqual(len(df), 33940, f"YouGov row count {len(df)} != 33,940")
        self.assertEqual(df.shape[1], 424, f"YouGov column count {df.shape[1]} != 424")
        
        # Verify target state representation
        md_count = (df["state"] == "Maryland").sum()
        ca_count = (df["state"] == "California").sum()
        self.assertEqual(md_count, 523, f"Maryland respondent count {md_count} != 523")
        self.assertEqual(ca_count, 3380, f"California respondent count {ca_count} != 3,380")

    def test_google_mobility_state_totals(self):
        """Assertion 1.4: Verifies Google mobility contains exactly 718 rows for MD and 718 rows for CA (county == 'Total')."""
        df = fetch_google_mobility()
        md_total = df[(df["state"] == "Maryland") & (df["county"] == "Total")]
        ca_total = df[(df["state"] == "California") & (df["county"] == "Total")]
        self.assertEqual(len(md_total), 718, f"Maryland Google Mobility total rows {len(md_total)} != 718")
        self.assertEqual(len(ca_total), 718, f"California Google Mobility total rows {len(ca_total)} != 718")

    def test_owid_vaccinations_geographies(self):
        """Assertion 1.5: Verifies OWID vaccinations dataset covers Maryland and California."""
        df = fetch_owid_vaccinations()
        self.assertIn("location", df.columns)
        self.assertIn("people_vaccinated_per_hundred", df.columns)
        
        locations = set(df["location"].unique())
        self.assertIn("Maryland", locations)
        self.assertIn("California", locations)

    def test_synthetic_fallback_generation(self):
        """Verifies that synthetic data generation pipelines execute and produce valid schemas."""
        import tempfile
        with tempfile.TemporaryDirectory() as tmp_dir:
            df_delphi = _generate_synthetic_delphi(tmp_dir)
            self.assertGreater(len(df_delphi), 1000)
            self.assertIn("confirmed_admissions_covid_1d", df_delphi["signal"].values)
            
            df_yougov = _generate_synthetic_yougov(tmp_dir)
            self.assertIn("i12_health_6", df_yougov.columns)
            self.assertEqual((df_yougov["state"] == "Maryland").sum(), 523)
            self.assertEqual((df_yougov["state"] == "California").sum(), 3380)
            
            df_oxcgrt = _generate_synthetic_oxcgrt(tmp_dir)
            self.assertIn("StringencyIndex_Average", df_oxcgrt.columns)
            
            df_google = _generate_synthetic_google_mobility(tmp_dir)
            self.assertIn("retail and recreation", df_google.columns)
            
            df_owid = _generate_synthetic_owid(tmp_dir)
            self.assertIn("people_vaccinated_per_hundred", df_owid.columns)


if __name__ == "__main__":
    unittest.main()
