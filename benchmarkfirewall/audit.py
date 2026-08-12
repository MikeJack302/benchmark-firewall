"""Exact, near-duplicate, and fragment contamination analysis."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from math import sqrt
from statistics import NormalDist
from typing import Any, Iterable

from .data import Policy, Record, dataset_fingerprint
from .text import containment, jaccard, normalize, shingles, tokens


RANK = {"clean": 0, "fragment": 1, "near": 2, "exact": 3}


@dataclass(frozen=True)
class Prepared:
    record: Record
    normalized: str
    tokens: tuple[str, ...]
    shingles: frozenset[tuple[str, ...]]


def audit_benchmark(corpus: Iterable[Record], evaluation: Iterable[Record], policy: Policy) -> dict[str, Any]:
    policy.validate()
    corpus_items = list(corpus)
    eval_items = list(evaluation)
    if not corpus_items or not eval_items:
        raise ValueError("corpus and evaluation datasets must not be empty")
    prepared_corpus = [_prepare(item, policy) for item in corpus_items]
    prepared_eval = [_prepare(item, policy) for item in eval_items]
    by_id = {item.record.record_id: item for item in prepared_corpus}
    exact_index: dict[str, set[str]] = defaultdict(set)
    shingle_index: dict[tuple[str, ...], set[str]] = defaultdict(set)
    for item in prepared_corpus:
        exact_index[item.normalized].add(item.record.record_id)
        for shingle in item.shingles:
            shingle_index[shingle].add(item.record.record_id)

    rows = []
    for item in prepared_eval:
        candidate_ids = set(exact_index.get(item.normalized, set()))
        for shingle in item.shingles:
            candidate_ids.update(shingle_index.get(shingle, set()))
        matches = []
        for candidate_id in candidate_ids:
            candidate = by_id[candidate_id]
            match = _compare(item, candidate, policy)
            if match is not None:
                matches.append(match)
        matches.sort(key=lambda value: (-RANK[value["type"]], -value["score"], value["corpus_id"]))
        best_type = matches[0]["type"] if matches else "clean"
        rows.append({
            "eval_id": item.record.record_id,
            "group": item.record.group,
            "passed": item.record.passed,
            "known_contaminated": item.record.known_contaminated,
            "classification": best_type,
            "contaminated": bool(matches),
            "matches": matches[:5],
        })

    contaminated = [row for row in rows if row["contaminated"]]
    clean = [row for row in rows if not row["contaminated"]]
    contamination_rate = len(contaminated) / len(rows)
    raw_accuracy = _accuracy(rows)
    clean_accuracy = _accuracy(clean)
    contaminated_accuracy = _accuracy(contaminated)
    optimism_gap = None if raw_accuracy is None or clean_accuracy is None else raw_accuracy - clean_accuracy
    ci = wilson_interval(len(contaminated), len(rows), policy.confidence)
    groups = _group_metrics(rows)
    calibration = _calibration(rows)
    failed_rules = []
    if contamination_rate > policy.max_contamination_rate:
        failed_rules.append("contamination_rate")
    if optimism_gap is not None and optimism_gap > policy.max_optimism_gap:
        failed_rules.append("optimism_gap")
    counts = {name: sum(row["classification"] == name for row in rows) for name in RANK}
    return {
        "verdict": "FAIL" if failed_rules else "PASS",
        "summary": {
            "corpus_records": len(corpus_items),
            "evaluation_records": len(eval_items),
            "contaminated_records": len(contaminated),
            "contamination_rate": contamination_rate,
            "contamination_ci": list(ci),
            "raw_accuracy": raw_accuracy,
            "clean_accuracy": clean_accuracy,
            "contaminated_accuracy": contaminated_accuracy,
            "optimism_gap": optimism_gap,
            "counts": counts,
            "failed_rules": failed_rules,
        },
        "policy": {
            "shingle_size": policy.shingle_size,
            "min_tokens": policy.min_tokens,
            "near_jaccard": policy.near_jaccard,
            "fragment_containment": policy.fragment_containment,
            "max_contamination_rate": policy.max_contamination_rate,
            "max_optimism_gap": policy.max_optimism_gap,
            "confidence": policy.confidence,
        },
        "manifest": {
            "corpus_fingerprint": dataset_fingerprint(corpus_items),
            "evaluation_fingerprint": dataset_fingerprint(eval_items),
        },
        "groups": groups,
        "calibration": calibration,
        "records": rows,
    }


def wilson_interval(successes: int, total: int, confidence: float) -> tuple[float, float]:
    if total <= 0:
        raise ValueError("total must be positive")
    if not 0 <= successes <= total:
        raise ValueError("successes must be between zero and total")
    z = NormalDist().inv_cdf(0.5 + confidence / 2)
    proportion = successes / total
    denominator = 1 + z * z / total
    center = (proportion + z * z / (2 * total)) / denominator
    margin = z * sqrt((proportion * (1 - proportion) + z * z / (4 * total)) / total) / denominator
    return max(0.0, center - margin), min(1.0, center + margin)


def _prepare(record: Record, policy: Policy) -> Prepared:
    item_tokens = tokens(record.text)
    if not item_tokens:
        raise ValueError(f"record {record.record_id!r} has no alphanumeric tokens after normalization")
    return Prepared(record, normalize(record.text), item_tokens, shingles(item_tokens, policy.shingle_size))


def _compare(evaluation: Prepared, corpus: Prepared, policy: Policy) -> dict[str, Any] | None:
    if evaluation.normalized == corpus.normalized:
        kind = "exact"
        similarity = 1.0
        overlap = 1.0
    else:
        similarity = jaccard(evaluation.shingles, corpus.shingles)
        overlap = containment(evaluation.shingles, corpus.shingles)
        enough_text = min(len(evaluation.tokens), len(corpus.tokens)) >= policy.min_tokens
        if enough_text and similarity >= policy.near_jaccard:
            kind = "near"
        elif enough_text and overlap >= policy.fragment_containment:
            kind = "fragment"
        else:
            return None
    return {
        "type": kind,
        "score": max(similarity, overlap) if kind == "fragment" else similarity,
        "jaccard": similarity,
        "containment": overlap,
        "corpus_id": corpus.record.record_id,
        "corpus_source": corpus.record.source,
        "corpus_group": corpus.record.group,
    }


def _accuracy(rows: list[dict[str, Any]]) -> float | None:
    values = [row["passed"] for row in rows if row["passed"] is not None]
    return sum(values) / len(values) if values else None


def _group_metrics(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        grouped[row["group"]].append(row)
    result = []
    for group, items in sorted(grouped.items()):
        contaminated = [item for item in items if item["contaminated"]]
        clean = [item for item in items if not item["contaminated"]]
        raw = _accuracy(items)
        adjusted = _accuracy(clean)
        result.append({
            "group": group,
            "records": len(items),
            "contaminated": len(contaminated),
            "contamination_rate": len(contaminated) / len(items),
            "raw_accuracy": raw,
            "clean_accuracy": adjusted,
            "optimism_gap": None if raw is None or adjusted is None else raw - adjusted,
        })
    return result


def _calibration(rows: list[dict[str, Any]]) -> dict[str, Any] | None:
    labeled = [row for row in rows if row["known_contaminated"] is not None]
    if not labeled:
        return None
    tp = sum(row["contaminated"] and row["known_contaminated"] for row in labeled)
    fp = sum(row["contaminated"] and not row["known_contaminated"] for row in labeled)
    fn = sum(not row["contaminated"] and row["known_contaminated"] for row in labeled)
    tn = len(labeled) - tp - fp - fn
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    return {
        "labeled_records": len(labeled), "tp": tp, "fp": fp, "fn": fn, "tn": tn,
        "precision": precision, "recall": recall,
        "f1": 2 * precision * recall / (precision + recall) if precision + recall else 0.0,
    }
