"""Synthetic end-to-end checks for production adapter -> paired validator.

These tests verify structural compatibility only, not model accuracy, source
content hashing, provider execution, or independent prompt equivalence.
"""
import importlib.util
import unittest
from pathlib import Path


def load(name):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


adapter = load("production_pairs_manifest")
validator = load("validate_paired_evaluation")


class ProductionPairPipelineTests(unittest.TestCase):
    def test_synthetic_production_result_passes_both_stages(self):
        result = {
            "benchmark_type": "production_Council_vs_single_model",
            "cases": [
                {
                    "id": "synthetic-case-1",
                    "source_sha256": "a" * 64,
                    "baseline": "synthetic baseline output",
                    "council": {"synthetic": "council output"},
                    "completion": "complete",
                },
                {
                    "id": "synthetic-case-2",
                    "source_sha256": "b" * 64,
                    "baseline": "another synthetic baseline",
                    "council": {"synthetic": "another council output"},
                    "completion": "complete",
                },
            ],
        }
        manifest = adapter.convert(result)
        self.assertEqual(4, len(manifest["records"]))
        self.assertEqual([], validator.validate(manifest))

    def test_tampered_pair_digest_is_rejected_by_validator(self):
        result = {
            "benchmark_type": "production_Council_vs_single_model",
            "cases": [{
                "id": "synthetic-case",
                "source_sha256": "a" * 64,
                "baseline": "synthetic baseline",
                "council": {"synthetic": "council"},
                "completion": "complete",
            }],
        }
        manifest = adapter.convert(result)
        manifest["records"][1]["case_sha256"] = "b" * 64
        self.assertTrue(any("mismatched" in error for error in validator.validate(manifest)))

    def test_partial_execution_never_reaches_validator(self):
        result = {
            "benchmark_type": "production_Council_vs_single_model",
            "cases": [{
                "id": "synthetic-case",
                "source_sha256": "a" * 64,
                "baseline": "synthetic baseline",
                "council": {"synthetic": "partial output"},
                "completion": "partial",
            }],
        }
        with self.assertRaisesRegex(ValueError, "council execution not complete"):
            adapter.convert(result)


if __name__ == "__main__":
    unittest.main()
