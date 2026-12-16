import importlib.util
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).parents[1] / "scripts" / "token_usage.py"
SPEC = importlib.util.spec_from_file_location("token_usage", SCRIPT)
token_usage = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(token_usage)


class TranscriptTotalsTests(unittest.TestCase):
    def test_sums_message_usage_and_top_level_usage(self):
        contents = (
            '{"message":{"usage":{"input_tokens":10,"output_tokens":4,'
            '"cache_read_input_tokens":3,"cache_creation_input_tokens":2}}}\n'
            '{"usage":{"input_tokens":5,"output_tokens":1}}\n'
        )
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "transcript.jsonl"
            path.write_text(contents, encoding="utf-8")
            self.assertEqual(
                token_usage.transcript_totals(path),
                {
                    "input_tokens": 15,
                    "output_tokens": 5,
                    "cache_read_input_tokens": 3,
                    "cache_creation_input_tokens": 2,
                },
            )

    def test_ignores_only_a_truncated_final_line(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "transcript.jsonl"
            path.write_bytes(b'{"message":{"usage":{"input_tokens":8}}}\n{"message":')
            self.assertEqual(
                token_usage.transcript_totals(path)["input_tokens"],
                8,
            )

    def test_rejects_malformed_nonfinal_line(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "transcript.jsonl"
            path.write_text("not json\n{}\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "line 1"):
                token_usage.transcript_totals(path)


if __name__ == "__main__":
    unittest.main()
