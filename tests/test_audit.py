import unittest

from benchmarkfirewall.audit import audit_benchmark, wilson_interval
from benchmarkfirewall.data import Policy, Record


def corpus(identifier, text):
    return Record(identifier, text, "core", "train")


def evaluation(identifier, text, passed=True, known=None):
    return Record(identifier, text, "core", "eval", passed, known)


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.policy = Policy(shingle_size=3, min_tokens=5, near_jaccard=0.5,
                             fragment_containment=0.8, max_contamination_rate=0.2)

    def test_exact_after_normalization(self):
        result = audit_benchmark([corpus("c", "The Quick brown fox jumps over the patient dog")],
                                 [evaluation("e", "the quick brown fox jumps over the patient dog!")], self.policy)
        self.assertEqual(result["records"][0]["classification"], "exact")

    def test_near_match(self):
        result = audit_benchmark([corpus("c", "rotate the credential update every dependent service verify traffic revoke the old credential")],
                                 [evaluation("e", "rotate the credential update each dependent service verify traffic revoke the old credential")], self.policy)
        self.assertEqual(result["records"][0]["classification"], "near")

    def test_fragment_match(self):
        long = "historical archive context includes unrelated dates owners regions systems metrics before the emergency procedure open control panel select namespace enter ticket confirm scoped purge followed by review evidence graphs approvals timelines signatures and retention notes"
        fragment = "the emergency procedure open control panel select namespace enter ticket confirm scoped purge"
        result = audit_benchmark([corpus("c", long)], [evaluation("e", fragment)], self.policy)
        self.assertEqual(result["records"][0]["classification"], "fragment")

    def test_short_non_exact_stays_clean(self):
        result = audit_benchmark([corpus("c", "alpha beta gamma")], [evaluation("e", "alpha beta delta")], self.policy)
        self.assertEqual(result["records"][0]["classification"], "clean")

    def test_adjusted_accuracy_exposes_optimism(self):
        train = [corpus("c", "one two three four five six seven eight")]
        tests = [evaluation("leak", "one two three four five six seven eight", True),
                 evaluation("clean", "a different unseen question with enough distinct words", False)]
        result = audit_benchmark(train, tests, self.policy)
        self.assertEqual(result["summary"]["raw_accuracy"], 0.5)
        self.assertEqual(result["summary"]["clean_accuracy"], 0)
        self.assertEqual(result["summary"]["optimism_gap"], 0.5)

    def test_calibration_counts(self):
        train = [corpus("c", "one two three four five six seven eight")]
        tests = [evaluation("hit", "one two three four five six seven eight", known=True),
                 evaluation("clean", "unrelated sample text contains many distinct useful words", known=False)]
        calibration = audit_benchmark(train, tests, self.policy)["calibration"]
        self.assertEqual((calibration["tp"], calibration["fp"], calibration["fn"], calibration["tn"]), (1, 0, 0, 1))

    def test_wilson_interval_contains_rate(self):
        low, high = wilson_interval(3, 10, 0.95)
        self.assertLess(low, 0.3)
        self.assertGreater(high, 0.3)

    def test_punctuation_only_record_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "no alphanumeric tokens"):
            audit_benchmark([corpus("c", "!!!")], [evaluation("e", "!!!")], self.policy)


if __name__ == "__main__":
    unittest.main()
