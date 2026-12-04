"""CLI integration tests for the production-to-paired preflight pipeline.

Synthetic fixtures exercise file I/O and exit codes without model calls.
These tests do not establish prompt equivalence or model correctness.
"""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent


def run_script(name, *paths):
    return subprocess.run(
        [sys.executable, str(SCRIPTS / name), *(str(path) for path in paths)],
        capture_output=True,
        text=True,
        check=False,
    )


def production_case(completion="complete"):
    return {
        "benchmark_type": "production_Council_vs_single_model",
        "cases": [
            {
                "id": "synthetic-1",
                "source_sha256": "a" * 64,
                "baseline": "synthetic baseline",
                "council": {"answer": "synthetic council"},
                "completion": completion,
            }
        ],
    }


class ProductionPairCliTests(unittest.TestCase):
    def test_complete_case_converts_and_validates(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "production.json"
            manifest = Path(directory) / "manifest.json"
            source.write_text(json.dumps(production_case()), encoding="utf-8")

            conversion = run_script("production_pairs_manifest.py", source, manifest)
            self.assertEqual(0, conversion.returncode, conversion.stderr)
            self.assertTrue(manifest.is_file())
            records = json.loads(manifest.read_text(encoding="utf-8"))["records"]
            self.assertEqual(["baseline", "council"], [r["arm"] for r in records])

            validation = run_script("validate_paired_evaluation.py", manifest)
            self.assertEqual(0, validation.returncode, validation.stderr)
            self.assertIn("structural checks only", validation.stdout)

    def test_partial_case_fails_without_creating_manifest(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "production.json"
            manifest = Path(directory) / "manifest.json"
            source.write_text(json.dumps(production_case("partial")), encoding="utf-8")

            conversion = run_script("production_pairs_manifest.py", source, manifest)
            self.assertNotEqual(0, conversion.returncode)
            self.assertIn("council execution not complete", conversion.stderr)
            self.assertFalse(manifest.exists())

    def test_malformed_json_fails_without_creating_manifest(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "production.json"
            manifest = Path(directory) / "manifest.json"
            source.write_text("{broken", encoding="utf-8")

            conversion = run_script("production_pairs_manifest.py", source, manifest)
            self.assertNotEqual(0, conversion.returncode)
            self.assertFalse(manifest.exists())


if __name__ == "__main__":
    unittest.main()
