from pathlib import Path
import tempfile
import unittest

from benchmarkfirewall.audit import audit_benchmark
from benchmarkfirewall.data import Policy, Record
from benchmarkfirewall.report import write_html


class ReportTests(unittest.TestCase):
    def test_title_is_escaped(self):
        corpus = [Record("c", "one two three four five six seven eight", "g", "train")]
        evaluation = [Record("e", "one two three four five six seven eight", "g", "eval", True, True)]
        result = audit_benchmark(corpus, evaluation, Policy(shingle_size=3, min_tokens=5))
        with tempfile.TemporaryDirectory() as folder:
            path = write_html(result, Path(folder) / "report.html", title="<script>alert(1)</script>")
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("<script>alert", text)
            self.assertIn("&lt;script&gt;", text)


if __name__ == "__main__":
    unittest.main()
