import unittest

from benchmarkfirewall.text import containment, jaccard, normalize, shingles, tokens


class TextTests(unittest.TestCase):
    def test_normalize_handles_width_case_and_punctuation(self):
        self.assertEqual(normalize("Ｈello, WORLD!"), "hello world")

    def test_short_text_becomes_one_shingle(self):
        self.assertEqual(shingles(("a", "b"), 5), frozenset({("a", "b")}))

    def test_overlap_metrics(self):
        left = shingles(tokens("one two three four five six"), 3)
        right = shingles(tokens("zero one two three four five six seven"), 3)
        self.assertLess(jaccard(left, right), 1)
        self.assertEqual(containment(left, right), 1)


if __name__ == "__main__":
    unittest.main()
