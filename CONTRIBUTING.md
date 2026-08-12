# Contributing

Keep matching deterministic, explainable, dependency-free, and offline.

1. Add a focused corpus/evaluation pair that demonstrates the behavior.
2. Add or update `unittest` coverage.
3. Run `python -m unittest discover -s tests -v`.
4. Generate and inspect both HTML and JSON reports.
5. Explain any threshold or normalization change in the pull request.

Do not describe lexical overlap as proof of model memorization. New detectors must document their observable, false-positive risks, and access assumptions.
