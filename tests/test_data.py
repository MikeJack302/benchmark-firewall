import json
from pathlib import Path
import tempfile
import unittest

from benchmarkfirewall.data import Policy, Record, dataset_fingerprint, load_records


def record(identifier="a", text="A sufficiently long example record for stable testing purposes"):
    return Record(identifier, text, "core", "unit", True, False)


class DataTests(unittest.TestCase):
    def test_evaluation_requires_passed(self):
        with self.assertRaisesRegex(ValueError, "passed"):
            Record.from_dict({"id": "a", "text": "hello", "group": "g", "source": "s"}, location="x", evaluation=True)

    def test_corpus_rejects_evaluation_fields(self):
        with self.assertRaisesRegex(ValueError, "unknown"):
            Record.from_dict({"id": "a", "text": "hello", "group": "g", "source": "s", "passed": True},
                             location="x", evaluation=False)

    def test_duplicate_ids_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "data.jsonl"
            row = {"id": "a", "text": "hello", "group": "g", "source": "s"}
            path.write_text(json.dumps(row) + "\n" + json.dumps(row), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "duplicate"):
                load_records(path, evaluation=False)

    def test_fingerprint_is_order_independent(self):
        one, two = record("a"), record("b")
        self.assertEqual(dataset_fingerprint([one, two]), dataset_fingerprint([two, one]))

    def test_policy_rejects_bad_threshold(self):
        with self.assertRaisesRegex(ValueError, "near_jaccard"):
            Policy.from_dict({"near_jaccard": 2})


if __name__ == "__main__":
    unittest.main()
