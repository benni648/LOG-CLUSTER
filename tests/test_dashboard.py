import unittest
from pathlib import Path

import pandas as pd

from dashboard import analyze


ROOT = Path(__file__).resolve().parents[1]


class AnalysisTests(unittest.TestCase):
    def test_minimum_pattern_size_controls_rarity_and_coverage(self):
        result = analyze(
            "ERROR repeated event\n"
            "ERROR repeated event\n"
            "ERROR repeated event\n"
            "WARN less frequent\n"
            "WARN less frequent",
            min_samples=3,
        )
        rare = [pattern for pattern in result.patterns if pattern.category == "Rare"]
        self.assertEqual([pattern.count for pattern in rare], [2])
        self.assertAlmostEqual(result.coverage, 60.0)
        self.assertEqual(result.format_counts["Generic text"], 5)
        self.assertEqual(sum(bucket.rare for bucket in result.buckets), 2)

    def test_rejects_reference_labels_with_mismatched_row_count(self):
        with self.assertRaisesRegex(ValueError, "must match"):
            analyze("INFO ready\nWARN retry", ground_truth_labels=("one",))

    def test_loghub_benchmark_calculates_reference_scores(self):
        raw_path = ROOT / "data" / "linux_2k.log"
        labels_path = ROOT / "data" / "linux_2k.log_structured.csv"
        raw_lines = [
            line.strip()
            for line in raw_path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        reference = pd.read_csv(labels_path)
        labels = tuple(reference["EventTemplate"].fillna("").astype(str).str.strip())

        self.assertEqual(len(raw_lines), len(labels))
        self.assertTrue(
            all(
                content in line
                for content, line in zip(reference["Content"].fillna(""), raw_lines)
            )
        )
        result = analyze(
            "\n".join(raw_lines),
            ground_truth_labels=labels,
        )
        self.assertEqual(result.line_count, 2_000)
        self.assertIsNotNone(result.reference_metrics)
        self.assertEqual(result.reference_metrics.labeled_lines, 2_000)
        self.assertGreaterEqual(result.reference_metrics.adjusted_rand, -1.0)
        self.assertLessEqual(result.reference_metrics.adjusted_rand, 1.0)


if __name__ == "__main__":
    unittest.main()
