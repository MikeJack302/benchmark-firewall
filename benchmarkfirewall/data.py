"""Strict JSONL dataset and policy models."""

from __future__ import annotations

from dataclasses import dataclass, asdict
import hashlib
import json
from pathlib import Path
from typing import Any, Iterable


@dataclass(frozen=True)
class Record:
    record_id: str
    text: str
    group: str
    source: str
    passed: bool | None = None
    known_contaminated: bool | None = None

    @classmethod
    def from_dict(cls, value: dict[str, Any], *, location: str, evaluation: bool) -> "Record":
        allowed = {"id", "text", "group", "source"}
        if evaluation:
            allowed |= {"passed", "known_contaminated"}
        unknown = sorted(set(value) - allowed)
        if unknown:
            raise ValueError(f"{location}: unknown fields: {', '.join(unknown)}")
        record_id = _text(value.get("id"), f"{location}.id")
        text = _text(value.get("text"), f"{location}.text")
        group = _text(value.get("group", "default"), f"{location}.group")
        source = _text(value.get("source", "unknown"), f"{location}.source")
        passed = value.get("passed")
        known = value.get("known_contaminated")
        if evaluation and type(passed) is not bool:
            raise ValueError(f"{location}.passed must be a boolean")
        if known is not None and type(known) is not bool:
            raise ValueError(f"{location}.known_contaminated must be a boolean")
        return cls(record_id, text, group, source, passed if evaluation else None, known if evaluation else None)


@dataclass(frozen=True)
class Policy:
    shingle_size: int = 5
    min_tokens: int = 8
    near_jaccard: float = 0.72
    fragment_containment: float = 0.80
    max_contamination_rate: float = 0.10
    max_optimism_gap: float = 0.05
    confidence: float = 0.95

    @classmethod
    def from_dict(cls, value: dict[str, Any]) -> "Policy":
        unknown = sorted(set(value) - set(cls.__dataclass_fields__))
        if unknown:
            raise ValueError("policy: unknown fields: " + ", ".join(unknown))
        try:
            policy = cls(**value)
        except TypeError as exc:
            raise ValueError(f"policy: {exc}") from exc
        policy.validate()
        return policy

    def validate(self) -> None:
        for name in ("shingle_size", "min_tokens"):
            value = getattr(self, name)
            if type(value) is not int or value < 1:
                raise ValueError(f"policy.{name} must be a positive integer")
        for name in ("near_jaccard", "fragment_containment", "max_contamination_rate", "max_optimism_gap"):
            value = getattr(self, name)
            if type(value) not in (int, float) or not 0 <= value <= 1:
                raise ValueError(f"policy.{name} must be in [0, 1]")
        if type(self.confidence) not in (int, float) or not 0.5 <= self.confidence < 1:
            raise ValueError("policy.confidence must be in [0.5, 1)")


def load_records(path: str | Path, *, evaluation: bool) -> list[Record]:
    records = []
    for line, raw in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        if not raw.strip():
            continue
        try:
            value = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise ValueError(f"{path}:{line}: invalid JSON: {exc.msg}") from exc
        if not isinstance(value, dict):
            raise ValueError(f"{path}:{line}: expected a JSON object")
        records.append(Record.from_dict(value, location=f"{path}:{line}", evaluation=evaluation))
    if not records:
        raise ValueError(f"{path}: no records")
    seen = set()
    duplicates = set()
    for record in records:
        if record.record_id in seen:
            duplicates.add(record.record_id)
        seen.add(record.record_id)
    if duplicates:
        raise ValueError(f"{path}: duplicate IDs: {', '.join(sorted(duplicates))}")
    return records


def load_policy(path: str | Path) -> Policy:
    try:
        value = json.loads(Path(path).read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"{path}: invalid JSON at line {exc.lineno}: {exc.msg}") from exc
    if not isinstance(value, dict):
        raise ValueError(f"{path}: policy must be an object")
    return Policy.from_dict(value)


def dataset_fingerprint(records: Iterable[Record]) -> str:
    digest = hashlib.sha256()
    for record in sorted(records, key=lambda item: item.record_id):
        stable = json.dumps(asdict(record), ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        digest.update(stable.encode("utf-8"))
        digest.update(b"\n")
    return "sha256:" + digest.hexdigest()


def _text(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a non-empty string")
    return value.strip()
