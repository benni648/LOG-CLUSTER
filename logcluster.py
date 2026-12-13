"""Unsupervised log normalization and similarity clustering."""

from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from io import BytesIO, StringIO
from pathlib import Path
from typing import Iterator

import numpy as np
import pandas as pd
from sklearn.cluster import DBSCAN
from sklearn.feature_extraction.text import TfidfVectorizer

MAX_UNIQUE_TEMPLATES = 2_000


_VALUE_PATTERNS = (
    (re.compile(r"\b\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})?\b", re.I), "<TIMESTAMP>"),
    (re.compile(r"\b\d{4}-\d{2}-\d{2}\b"), "<DATE>"),
    (re.compile(r"\b\d{2}:\d{2}:\d{2}(?:\.\d+)?\b"), "<TIME>"),
    (re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}\b", re.I), "<UUID>"),
    (re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b"), "<IP>"),
    (re.compile(r"\b0x[0-9a-f]+\b", re.I), "<HEX>"),
    (re.compile(r"\b[0-9a-f]{8,}\b", re.I), "<ID>"),
    (re.compile(r"\b\d+(?:\.\d+)?(?:ms|s|sec|seconds|bytes|kb|mb|gb)?\b", re.I), "<NUM>"),
)
_SYSLOG_PREFIX = re.compile(
    r"^(?:<\d+>)?(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)"
    r"\s+\d{1,2}\s+\d{2}:\d{2}:\d{2}\s+\S+\s+"
    r"(?P<component>[^:\s]+?)(?:\[\d+\])?:\s*(?P<message>.*)$",
    re.IGNORECASE,
)
_APACHE_ACCESS = re.compile(
    r'^(?P<client>\S+)\s+\S+\s+\S+\s+\[(?P<timestamp>[^\]]+)\]\s+'
    r'"(?P<request>[^"]*)"\s+(?P<status>\d{3})\s+(?P<size>\S+)'
)
_APACHE_ERROR = re.compile(
    r"^\[(?P<timestamp>[^\]]+)\]\s+\[(?P<level>[^\]]+)\]\s*(?P<message>.*)$",
    re.IGNORECASE,
)
_JSON_MESSAGE_FIELDS = ("message", "msg", "log", "content")
_JSON_SOURCE_FIELDS = ("service", "component", "logger", "source")
_JSON_LEVEL_FIELDS = ("level", "severity")


@dataclass(frozen=True)
class PatternGroup:
    """A discovered pattern, representative line, and member templates."""

    template: str
    example: str
    count: int
    members: tuple[str, ...] = ()


def iter_log_lines(log_text: str) -> Iterator[str]:
    """Yield nonempty lines without allocating a second list of the input."""
    for line in StringIO(log_text):
        stripped = line.strip()
        if stripped:
            yield stripped


def _normalize_values(line: str) -> str:
    normalized = line
    for pattern, replacement in _VALUE_PATTERNS:
        normalized = pattern.sub(replacement, normalized)
    return re.sub(r"\s+", " ", normalized).strip()


def _json_message(line: str) -> tuple[str, str, str] | None:
    if not line.lstrip().startswith("{"):
        return None
    try:
        record = json.loads(line)
    except json.JSONDecodeError:
        return None
    if not isinstance(record, dict):
        return None

    def field(names: tuple[str, ...]) -> str:
        for name in names:
            value = record.get(name)
            if value is not None and str(value).strip():
                return str(value).strip()
        return ""

    return field(_JSON_SOURCE_FIELDS), field(_JSON_LEVEL_FIELDS), field(_JSON_MESSAGE_FIELDS)


def detect_log_format(line: str) -> str:
    """Identify common line formats supported by the normalizer."""
    if _SYSLOG_PREFIX.match(line):
        return "Linux/syslog"
    if _APACHE_ACCESS.match(line) or _APACHE_ERROR.match(line):
        return "Apache/Nginx"
    if _json_message(line) is not None:
        return "JSON"
    return "Generic text"


def normalize_line(line: str) -> str:
    """Normalize common Linux syslog, Apache/Nginx, JSON, and text records."""
    syslog = _SYSLOG_PREFIX.match(line)
    if syslog:
        component = syslog.group("component")
        message = _normalize_values(syslog.group("message"))
        return f"{component}: {message}" if message else component

    access = _APACHE_ACCESS.match(line)
    if access:
        request = access.group("request").split()
        method = request[0] if request else "UNKNOWN"
        target = request[1] if len(request) > 1 else "<NO_PATH>"
        protocol = request[2] if len(request) > 2 else ""
        if "?" in target:
            target = f"{target.split('?', 1)[0]}?<QUERY>"
        normalized_target = _normalize_values(target)
        size = access.group("size")
        normalized_size = _normalize_values(size) if size != "-" else "-"
        parts = ["HTTP", method, normalized_target, f"status={access.group('status')}"]
        if protocol:
            parts.append(protocol)
        parts.append(f"bytes={normalized_size}")
        return " ".join(parts)

    error = _APACHE_ERROR.match(line)
    if error:
        return _normalize_values(f"HTTP {error.group('level')} {error.group('message')}")

    json_fields = _json_message(line)
    if json_fields is not None:
        source, level, message = json_fields
        parts = [part for part in (source, level, message) if part]
        return _normalize_values(" ".join(parts)) if parts else _normalize_values(line)

    return _normalize_values(line)


def read_dataset(file_name: str, content: bytes) -> pd.DataFrame:
    """Read a supported structured dataset into a table."""
    suffix = Path(file_name).suffix.casefold()
    stream = BytesIO(content)
    if suffix == ".csv":
        return pd.read_csv(stream)
    if suffix == ".json":
        return pd.read_json(stream)
    if suffix == ".jsonl":
        return pd.read_json(stream, lines=True)
    raise ValueError("Choose a CSV, JSON, or JSONL dataset.")


def extract_log_text(dataset: pd.DataFrame, column: object) -> str:
    """Collect non-empty values from the selected dataset column."""
    return extract_log_data(dataset, column)[0]


def extract_log_data(
    dataset: pd.DataFrame,
    message_column: object,
    label_column: object | None = None,
) -> tuple[str, tuple[str, ...] | None]:
    """Extract message text and optional reference labels from a table."""
    if message_column not in dataset.columns:
        raise ValueError("Choose a column from the uploaded dataset.")
    values = dataset[message_column].fillna("").astype(str).str.strip()
    nonempty = values != ""
    labels = None
    if label_column is not None:
        if label_column not in dataset.columns:
            raise ValueError("Choose a label column from the uploaded dataset.")
        labels = tuple(
            dataset.loc[nonempty, label_column].fillna("").astype(str).str.strip()
        )
    return "\n".join(values[nonempty]), labels


def discover_patterns(
    log_text: str,
    similarity: float = 0.68,
    min_samples: int = 2,
) -> tuple[int, list[PatternGroup]]:
    """Group similar lines with DBSCAN and return line and pattern counts.

    Identical normalized messages are vectorized once and their frequency is
    passed to DBSCAN as a sample weight. This avoids doing redundant work on
    repeated events while preserving their influence on cluster density.
    """
    if not 0 < similarity < 1:
        raise ValueError("similarity must be greater than 0 and less than 1")
    if min_samples < 2:
        raise ValueError("min_samples must be at least 2")

    normalized_counts: Counter[str] = Counter()
    examples: dict[str, str] = {}
    for line in iter_log_lines(log_text):
        template = normalize_line(line)
        if template not in normalized_counts and len(normalized_counts) >= MAX_UNIQUE_TEMPLATES:
            raise ValueError(
                f"This local mode supports at most {MAX_UNIQUE_TEMPLATES:,} distinct "
                "normalized templates per analysis. Reduce the input or use a smaller sample."
            )
        normalized_counts[template] += 1
        examples.setdefault(template, line)

    if not normalized_counts:
        return 0, []

    templates = list(normalized_counts)
    vectors = TfidfVectorizer(
        analyzer="char_wb",
        ngram_range=(3, 5),
        max_features=100_000,
        dtype=np.float32,
    ).fit_transform(templates)
    labels = DBSCAN(
        eps=1 - similarity,
        min_samples=min_samples,
        metric="cosine",
        n_jobs=1,
    ).fit_predict(vectors, sample_weight=[normalized_counts[item] for item in templates])

    grouped: dict[int | tuple[str, int], list[str]] = defaultdict(list)
    for index, label in enumerate(labels):
        key: int | tuple[str, int] = int(label) if label >= 0 else ("noise", index)
        grouped[key].append(templates[index])

    patterns = []
    for members in grouped.values():
        representative = max(members, key=lambda item: normalized_counts[item])
        example = examples[representative]
        patterns.append(PatternGroup(
            template=representative,
            example=example,
            count=sum(normalized_counts[item] for item in members),
            members=tuple(members),
        ))

    patterns.sort(key=lambda item: (-item.count, item.template.casefold()))
    return sum(normalized_counts.values()), patterns
