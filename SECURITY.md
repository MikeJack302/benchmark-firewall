# Security

Benchmark Firewall runs offline and does not invoke a model, execute dataset content, fetch URLs, or upload records.

Training corpora and private evaluations may contain licensed, proprietary, personal, or embargoed text. The HTML report intentionally includes only stable IDs, source labels, groups, fingerprints, match classes, and scores—not record text. JSON also omits text. Review identifiers and source labels before sharing artifacts.

Local input files remain the operator's responsibility. Use access controls appropriate to the underlying datasets and do not commit real private corpora to this repository.

A clean result is not proof that a model never saw an evaluation item. This tool only detects observable lexical overlap in the corpus supplied by the operator.

Report vulnerabilities through GitHub's private security advisory flow.
