import unittest
from unittest.mock import patch

import pandas as pd

from logcluster import (
    detect_log_format,
    discover_patterns,
    extract_log_data,
    extract_log_text,
    normalize_line,
    read_dataset,
)


class NormalizeLineTests(unittest.TestCase):
    def test_normalizes_timestamps_ips_and_numbers(self):
        first = normalize_line("2025-03-08 10:42:11 ERROR host=10.0.0.1 retry=4")
        second = normalize_line("2025-04-09 11:53:22 ERROR host=10.0.0.2 retry=9")
        self.assertEqual(first, second)
        self.assertIn("<TIMESTAMP>", first)
        self.assertIn("<IP>", first)
        self.assertIn("<NUM>", first)

    def test_normalizes_syslog_prefixes_and_dynamic_values(self):
        first = normalize_line(
            "Jun 14 15:16:01 host-a sshd[100]: authentication failure from 10.0.0.1 retry=4"
        )
        second = normalize_line(
            "Jul 15 16:17:02 host-b sshd[200]: authentication failure from 10.0.0.2 retry=9"
        )
        self.assertEqual(first, second)
        self.assertEqual(detect_log_format("Jun 14 15:16:01 host sshd[100]: ready"), "Linux/syslog")

    def test_normalizes_apache_access_records(self):
        first = (
            '127.0.0.1 - - [10/Oct/2000:13:55:36 -0700] '
            '"GET /api/orders/123?q=first HTTP/1.1" 200 321'
        )
        second = (
            '192.168.1.4 - - [11/Oct/2000:14:56:37 -0700] '
            '"GET /api/orders/456?q=second HTTP/1.1" 200 654'
        )
        self.assertEqual(normalize_line(first), normalize_line(second))
        self.assertEqual(detect_log_format(first), "Apache/Nginx")

    def test_normalizes_json_message_records(self):
        first = '{"service":"api","level":"ERROR","message":"request failed id=42"}'
        second = '{"service":"api","level":"ERROR","message":"request failed id=99"}'
        self.assertEqual(normalize_line(first), normalize_line(second))
        self.assertEqual(detect_log_format(first), "JSON")


class DiscoverPatternsTests(unittest.TestCase):
    def test_repeated_normalized_messages_form_one_pattern(self):
        text = "\n".join([
            "ERROR Timeout connecting to 10.0.0.1",
            "ERROR Timeout connecting to 10.0.0.2",
        ])
        line_count, patterns = discover_patterns(text)
        self.assertEqual(line_count, 2)
        self.assertEqual(len(patterns), 1)
        self.assertEqual(patterns[0].count, 2)
        self.assertIn("<IP>", patterns[0].template)

    def test_singleton_messages_remain_separate_rare_patterns(self):
        line_count, patterns = discover_patterns(
            "CRITICAL kernel memory failure\n"
            "WARN certificate expires tomorrow"
        )
        self.assertEqual(line_count, 2)
        self.assertEqual(len(patterns), 2)
        self.assertEqual([pattern.count for pattern in patterns], [1, 1])

    def test_empty_input_returns_no_patterns(self):
        self.assertEqual(discover_patterns("\n  \n"), (0, []))

    def test_rejects_invalid_similarity(self):
        with self.assertRaises(ValueError):
            discover_patterns("INFO ready", similarity=1.0)

    def test_rejects_inputs_with_too_many_unique_templates(self):
        with patch("logcluster.MAX_UNIQUE_TEMPLATES", 2):
            with self.assertRaisesRegex(ValueError, "at most 2 distinct"):
                discover_patterns("alpha\nbeta\ngamma")


class DatasetTests(unittest.TestCase):
    def test_reads_csv_and_extracts_nonempty_message_values(self):
        dataset = read_dataset(
            "events.csv",
            b"timestamp,message\n"
            b"2025-01-01,ERROR timeout to 10.0.0.1\n"
            b"2025-01-02,ERROR timeout to 10.0.0.2\n"
            b"2025-01-03,\n",
        )
        log_text = extract_log_text(dataset, "message")
        self.assertEqual(log_text, "ERROR timeout to 10.0.0.1\nERROR timeout to 10.0.0.2")
        line_count, patterns = discover_patterns(log_text)
        self.assertEqual(line_count, 2)
        self.assertEqual(patterns[0].count, 2)

    def test_extracts_reference_labels_aligned_to_nonempty_messages(self):
        dataset = pd.DataFrame({
            "message": ["ERROR timeout", "", "WARN retry"],
            "template": ["timeout", "empty", "retry"],
        })
        text, labels = extract_log_data(dataset, "message", "template")
        self.assertEqual(text, "ERROR timeout\nWARN retry")
        self.assertEqual(labels, ("timeout", "retry"))

    def test_reads_jsonl_records(self):
        dataset = read_dataset(
            "events.jsonl",
            b'{"message":"INFO ready"}\n{"message":"WARN retry"}\n',
        )
        self.assertEqual(extract_log_text(dataset, "message"), "INFO ready\nWARN retry")

    def test_reads_json_records(self):
        dataset = read_dataset(
            "events.json",
            b'[{"message":"INFO ready"},{"message":"WARN retry"}]',
        )
        self.assertEqual(extract_log_text(dataset, "message"), "INFO ready\nWARN retry")

    def test_rejects_unsupported_dataset_type_and_column(self):
        with self.assertRaises(ValueError):
            read_dataset("events.xlsx", b"")
        with self.assertRaises(ValueError):
            extract_log_text(pd.DataFrame({"message": ["INFO ready"]}), "missing")


if __name__ == "__main__":
    unittest.main()
