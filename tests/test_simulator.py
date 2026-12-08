"""Unit and End-to-End Integration Tests for Phase 6 Simulator CLI and Deliverables."""

import json
import os
import subprocess
import sys
import tempfile
import time
import unittest

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from src.simulator import SCENARIO_PRESETS, run_scenario


class TestPhase6SimulatorAndDeliverables(unittest.TestCase):
    """Verifies Blueprint Assertions 6.1 and 6.3 for headless CLI, presets, JSON/PNG outputs, and PDFs."""

    def test_phase6_cli_headless_json_and_png_under_5s(self):
        """Assertion 6.1: run_simulator.py executes headlessly generating valid JSON and PNG within 5.0s."""
        cli_script = os.path.join(PROJECT_ROOT, 'run_simulator.py')
        with tempfile.TemporaryDirectory() as td:
            out_png = os.path.join(td, 'scenario.png')
            out_json = os.path.join(td, 'scenario.json')
            t0 = time.perf_counter()
            proc = subprocess.run(
                [
                    sys.executable, cli_script,
                    '--preset', 'seatbelt-paradox',
                    '--state', 'MD',
                    '--out-fig', out_png,
                    '--out-json', out_json
                ],
                cwd=PROJECT_ROOT,
                capture_output=True,
                text=True,
                check=False
            )
            elapsed = time.perf_counter() - t0
            self.assertEqual(proc.returncode, 0, f"CLI failed: {proc.stderr}")
            self.assertLess(elapsed, 5.0, f"CLI execution exceeded 5.0s bound: {elapsed:.2f}s")
            self.assertTrue(os.path.exists(out_png) and os.path.getsize(out_png) > 0)
            self.assertTrue(os.path.exists(out_json) and os.path.getsize(out_json) > 0)

            with open(out_json, 'r', encoding='utf-8') as f:
                payload = json.load(f)
            self.assertIn('summary', payload)
            self.assertIn('t', payload)
            self.assertIn('trajectories', payload)
            self.assertEqual(payload['summary']['preset'], 'seatbelt-paradox')
            self.assertEqual(payload['summary']['model_type'], 'svir')
            self.assertGreater(payload['summary']['peak_admissions'], 200.0)
            self.assertGreater(payload['summary']['cumulative_attack_rate_pct'], 20.0)
            self.assertEqual(len(payload['t']), len(payload['trajectories']['Adm']))

    def test_all_presets_and_extended_models(self):
        """Verifies all four Blueprint Phase 6 presets plus extended simulator models and error checks."""
        with tempfile.TemporaryDirectory() as td:
            for preset_name, preset_kw in SCENARIO_PRESETS.items():
                out_json = os.path.join(td, f'{preset_name}.json')
                _, res = run_scenario(state='CA', output_json=out_json, preset=preset_name, **preset_kw)
                self.assertIn('summary', res)
                self.assertGreater(res['summary']['peak_admissions'], 0.0)
                self.assertTrue(os.path.exists(out_json))

            for extra_model in ['fatigue-sirs', 'awareness']:
                _, res_extra = run_scenario(state='MD', model_type=extra_model, days=60)
                self.assertEqual(res_extra['summary']['model_type'], extra_model)
                self.assertGreater(len(res_extra['Adm']), 10)

        with self.assertRaises(ValueError):
            run_scenario(state='TX')
        with self.assertRaises(ValueError):
            run_scenario(model_type='unknown')
        with self.assertRaises(ValueError):
            run_scenario(days=0)
        with self.assertRaises(ValueError):
            run_scenario(a_ref_scale='invalid')

    def test_phase6_compiled_pdfs_zero_missing_glyphs(self):
        """Assertion 6.3: Compiled report PDFs contain expected pages and zero missing glyphs (U+FFFD)."""
        try:
            import pymupdf
        except ImportError:
            self.skipTest("pymupdf not installed")

        expected_pdfs = {
            'behavioral_epidemic_technical_workflow_blueprint.pdf': 6,
            'combined_phase2_phase3_simple_guide.pdf': 8,
            'combined_phase4_phase5_simple_findings.pdf': 7
        }
        report_dir = os.path.join(PROJECT_ROOT, 'report')
        for fname, min_pages in expected_pdfs.items():
            fpath = os.path.join(report_dir, fname)
            if not os.path.exists(fpath):
                self.fail(f"Expected deliverable PDF missing: {fpath}")
            with pymupdf.open(fpath) as doc:
                self.assertEqual(len(doc), min_pages, f"Unexpected page count for {fname}: {len(doc)}")
                for idx, page in enumerate(doc):
                    ufffd_cnt = page.get_text().count("\ufffd")
                    self.assertEqual(ufffd_cnt, 0, f"Missing glyph U+FFFD found in {fname} page {idx + 1}")


if __name__ == '__main__':
    unittest.main()
