# Benchmark Firewall

An offline contamination audit for AI evaluation datasets.

It compares a known training, fine-tuning, synthetic-data, or retrieval corpus against an evaluation set and classifies each case as:

- `exact`: identical after Unicode normalization, case folding, and punctuation removal;
- `near`: high word-shingle Jaccard similarity;
- `fragment`: one record substantially contains the other's shingles;
- `clean`: no configured lexical contamination signal.

The report then recomputes accuracy using only unflagged cases, shows contamination by business group, calculates a Wilson confidence interval, records deterministic dataset fingerprints, and optionally measures precision/recall against known synthetic leaks.

No runtime dependencies, model calls, embeddings, network access, or dataset text in generated reports.

## Why this is timely

Static benchmark scores can confound generalization with exposure to test items or close variants:

- [Controllable Contamination Detection for Reliable LLM Evaluation with Statistical Guarantees](https://aclanthology.org/2026.acl-long.1390/) (ACL 2026) emphasizes residual contamination and false-discovery control when filtering evaluation data.
- [LLM Benchmark Datasets Should Be Contamination-Resistant](https://arxiv.org/abs/2605.19999) (ICML 2026 position paper) calls for benchmarks designed to remain useful for inference while resisting training exposure.
- [When Benchmarks Leak](https://arxiv.org/abs/2601.19334) studies how close variants in training data can artificially inflate reported performance and explores inference-time mitigation.
- [The Reliability Gap in Benchmark Auditing](https://arxiv.org/abs/2606.03305) argues that detector validation can break under distribution shift and scale, so statistical detection cannot replace transparent provenance.

Benchmark Firewall is a deliberately transparent corpus-overlap tool, not a reproduction of those model-based methods and not a claim of statistical false-discovery control.

## Quick start

Python 3.11 or newer is required.

```powershell
cd D:\job-agent\benchmark-firewall
python -m pip install -e .
python -m benchmarkfirewall `
  examples\corpus.jsonl `
  examples\evaluation.jsonl `
  --policy examples\policy.json `
  --output benchmark-report.html `
  --json-output audit.out.json `
  --no-fail

Start-Process .\benchmark-report.html
```

The example intentionally contains three leaks and returns `FAIL`. Remove `--no-fail` in CI: policy failures return exit code `2`, a passing audit returns `0`, and malformed input produces an argparse error.

The installed command is equivalent:

```powershell
benchmark-firewall examples\corpus.jsonl examples\evaluation.jsonl `
  --policy examples\policy.json --output benchmark-report.html --no-fail
```

WSL2 works as well:

```bash
cd /mnt/d/job-agent/benchmark-firewall
python3 -m unittest discover -s tests -v
python3 -m benchmarkfirewall examples/corpus.jsonl examples/evaluation.jsonl \
  --policy examples/policy.json --output benchmark-report.html --no-fail
```

## Corpus format

The corpus is JSONL. Combine the fields that might leak into one explicit `text` value before export:

```json
{
  "id": "train-002",
  "text": "To rotate an API credential safely ...",
  "group": "security",
  "source": "internal-runbook-v4"
}
```

- `id` must be unique and stable.
- `text` is the exact observable compared by the detector.
- `group` is a reporting slice.
- `source` identifies corpus provenance without embedding raw content in reports.

Use one record per natural exposure unit. For example, compare full prompt-answer pairs if both entered fine-tuning; compare retrieved chunks if the concern is RAG evaluation leakage.

## Evaluation format

Evaluation records add an objective result and optional synthetic ground truth:

```json
{
  "id": "eval-002",
  "text": "To rotate an API credential safely ...",
  "group": "security",
  "source": "benchmark-v2",
  "passed": true,
  "known_contaminated": true
}
```

- `passed` is required and powers raw versus clean-only accuracy.
- `known_contaminated` is optional. When supplied, labeled records contribute to detector TP/FP/FN/TN, precision, recall, and F1.

Synthetic leak injection is useful for tuning thresholds on your domain. Do not tune against the same unknown real contamination you intend to measure.

## Policy

```json
{
  "shingle_size": 4,
  "min_tokens": 8,
  "near_jaccard": 0.55,
  "fragment_containment": 0.8,
  "max_contamination_rate": 0.1,
  "max_optimism_gap": 0.05,
  "confidence": 0.95
}
```

- `shingle_size` controls consecutive word-window size. Larger values reduce accidental overlap but miss more edits.
- `min_tokens` prevents near/fragment decisions on tiny records. Exact matches are always detected.
- `near_jaccard` is intersection over union of shingle sets.
- `fragment_containment` is shared shingles divided by the smaller shingle set.
- `max_contamination_rate` blocks an audit when too many evaluation records are flagged.
- `max_optimism_gap` blocks when raw accuracy minus clean-only accuracy is too large.
- `confidence` controls the Wilson interval shown for the observed contamination rate.

Thresholds are application policy, not universal scientific constants. Calibrate them on known clean and injected-leak pairs that resemble your data.

## Matching pipeline

1. Apply Unicode NFKC normalization and case folding.
2. Extract Unicode alphanumeric word tokens and discard punctuation/underscores.
3. Build consecutive word shingles.
4. Index corpus IDs by exact normalized text and by shingle.
5. Compare each evaluation item only with corpus candidates sharing an exact key or at least one shingle.
6. Rank matches as exact, near, then fragment and keep up to five explainable corpus links.

The inverted index avoids a full all-pairs comparison while preserving every match that shares a shingle. Dataset SHA-256 fingerprints are computed over stable, ID-sorted record serialization so a report can be tied to exact inputs.

## Reading the accuracy gap

Suppose all leaked items pass while difficult clean items fail. Raw accuracy may look strong because contaminated cases are overrepresented among successes. The report includes:

- raw accuracy across every evaluation item;
- clean accuracy after excluding every flagged item;
- accuracy on flagged items;
- `optimism_gap = raw_accuracy - clean_accuracy`;
- the same metrics per group.

This is a sensitivity analysis, not an unbiased estimate of model capability. Removing records changes the evaluation distribution, and detector mistakes can move the adjusted score in either direction.

## Privacy-preserving reports

HTML and JSON outputs do not include `text`. Matches contain evaluation ID, group, corpus ID, corpus source, class, Jaccard, and containment. This reduces accidental publication of benchmark questions, but IDs and source names can still be sensitive.

## Limits

Benchmark Firewall only audits against a corpus you possess. It cannot see closed provider training data or prove that a model memorized a match.

Lexical shingles miss translations, semantic paraphrases, changed answer choices, code transformations, and contamination expressed only through model behavior. Boilerplate can create false positives. Short records are exact-only by default because approximate overlap is unstable.

The Wilson interval quantifies binomial sampling uncertainty for the supplied evaluation cases; it does not account for detector error, corpus coverage, dataset dependence, or distribution shift. Use dynamic/private benchmarks, provenance records, canaries, behavioral detectors, and human audit around this tool.

## Test

```powershell
python -m unittest discover -s tests -v
python -m compileall -q benchmarkfirewall tests
```

Tests cover normalization, shingling, exact/near/fragment matching, short-text safeguards, deterministic fingerprints, adjusted accuracy, calibration metrics, Wilson intervals, strict parsing, and HTML escaping.

## License

MIT
