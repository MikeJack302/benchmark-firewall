"""Unicode-aware deterministic text normalization and overlap features."""

from __future__ import annotations

import re
import unicodedata
from typing import Iterable


TOKEN = re.compile(r"[^\W_]+", re.UNICODE)


def normalize(value: str) -> str:
    normalized = unicodedata.normalize("NFKC", value).casefold()
    return " ".join(TOKEN.findall(normalized))


def tokens(value: str) -> tuple[str, ...]:
    return tuple(normalize(value).split())


def shingles(items: Iterable[str], size: int) -> frozenset[tuple[str, ...]]:
    sequence = tuple(items)
    if not sequence:
        return frozenset()
    if len(sequence) < size:
        return frozenset({sequence})
    return frozenset(tuple(sequence[index:index + size]) for index in range(len(sequence) - size + 1))


def jaccard(left: frozenset[tuple[str, ...]], right: frozenset[tuple[str, ...]]) -> float:
    union = left | right
    return len(left & right) / len(union) if union else 1.0


def containment(left: frozenset[tuple[str, ...]], right: frozenset[tuple[str, ...]]) -> float:
    denominator = min(len(left), len(right))
    return len(left & right) / denominator if denominator else 0.0
