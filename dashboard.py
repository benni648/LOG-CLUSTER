"""Aggregations that turn raw log text into dashboard-ready views."""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Sequence

from sklearn.metrics import adjusted_rand_score, normalized_mutual_info_score

from logcluster import (
    PatternGroup,
    detect_log_format,
    discover_patterns,
    iter_log_lines,
    normalize_line,
)

BUCKETS = 8
CATEGORY_ORDER = ("Common", "Uncommon", "Rare")
CATEGORY_COLORS = {
    "Common": "#7c5cf7",
    "Uncommon": "#a78bfa",
    "Rare": "#fb923c",
}

_SEVERITY = re.compile(
    r"\b(FATAL|CRITICAL|CRIT|SEVERE|ERROR|ERR|WARN(?:ING)?|INFO|DEBUG|TRACE|NOTICE)\b",
    re.IGNORECASE,
)
_SEVERITY_ALIASES = {"WARNING": "WARN", "CRIT": "CRITICAL", "ERR": "ERROR"}
_ERROR_LEVELS = {"FATAL", "CRITICAL", "SEVERE", "ERROR"}
_TIMESTAMP = re.compile(r"(\d{4})-(\d{2})-(\d{2})[T ](\d{2}):(\d{2}):(\d{2})")
_SYSLOG_TIMESTAMP = re.compile(
    r"^(?:<\d+>)?(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)"
    r"\s+(\d{1,2})\s+(\d{2}:\d{2}:\d{2})"
)
_APACHE_TIMESTAMP = re.compile(r"\[(\d{2}/[A-Za-z]{3}/\d{4}:\d{2}:\d{2}:\d{2}\s[+-]\d{4})\]")


@dataclass(frozen=True)
class PatternView:
    """A discovered pattern enriched with dashboard statistics."""

    pattern_id: int
    template: str
    example: str
    count: int
    share: float
    category: str


@dataclass(frozen=True)
class TrendBucket:
    """Volume of normal, anomalous, and rare events in a slice of the stream."""

    label: str
    total: int
    normal: int
    anomalies: int
    rare: int


@dataclass(frozen=True)
class ReferenceMetrics:
    """External clustering scores when reference template labels are supplied."""

    adjusted_rand: float
    normalized_mutual_info: float
    labeled_lines: int


@dataclass
class LogAnalysis:
    """Everything the dashboard needs for one analysis run."""

    line_count: int
    patterns: list[PatternView]
    buckets: list[TrendBucket]
    severity: Counter
    format_counts: Counter
    category_counts: Counter
    rare_count: int
    coverage: float
    similarity: float
    min_samples: int
    rate_per_min: float | None
    cluster_series: list[int]
    coverage_series: list[float]
    reference_metrics: ReferenceMetrics | None

    @property
    def repeated_patterns(self) -> list[PatternView]:
        return [pattern for pattern in self.patterns if pattern.category != "Rare"]

    @property
    def rare_patterns(self) -> list[PatternView]:
        return [pattern for pattern in self.patterns if pattern.category == "Rare"]

    @property
    def top_patterns(self) -> list[PatternView]:
        return self.repeated_patterns[:5]

    @property
    def average_cluster_size(self) -> float:
        sizes = [pattern.count for pattern in self.repeated_patterns]
        return sum(sizes) / len(sizes) if sizes else 0.0

    @property
    def rare_pattern_rate(self) -> float:
        return self.rare_count / len(self.patterns) * 100 if self.patterns else 0.0

    @property
    def config_summary(self) -> list[tuple[str, str]]:
        return [
            ("Similarity threshold", f"{self.similarity:.2f}"),
            ("Minimum events per pattern", str(self.min_samples)),
            ("Lines analyzed", f"{self.line_count:,}"),
            ("Patterns discovered", f"{len(self.patterns):,}"),
            ("Average cluster size", f"{self.average_cluster_size:.1f}"),
            ("Rare patterns (below minimum size)", f"{self.rare_count:,}"),
        ]


def _category(count: int, max_count: int, min_samples: int) -> str:
    if count < min_samples:
        return "Rare"
    if max_count <= 2 or count >= max_count * 0.5:
        return "Common"
    return "Uncommon"


def _parse_timestamp(line: str) -> datetime | None:
    match = _TIMESTAMP.search(line)
    if match:
        return datetime(*(int(match.group(i)) for i in range(1, 7)))

    syslog = _SYSLOG_TIMESTAMP.match(line)
    if syslog:
        try:
            return datetime.strptime(
                f"{syslog.group(1)} {syslog.group(2)} 2000 {syslog.group(3)}",
                "%b %d %Y %H:%M:%S",
            )
        except ValueError:
            return None

    apache = _APACHE_TIMESTAMP.search(line)
    if apache:
        try:
            return datetime.strptime(
                apache.group(1), "%d/%b/%Y:%H:%M:%S %z"
            ).astimezone(timezone.utc).replace(tzinfo=None)
        except ValueError:
            return None
    return None


def _bucketize(
    log_text: str,
    line_count: int,
    pattern_counts: dict[str, int],
    pattern_ids: dict[str, int],
    min_samples: int,
) -> tuple[list[TrendBucket], float | None, list[int], list[float]]:
    """Split the stream into slices and count recurring, anomalous, and rare lines."""
    stamps: list[datetime | None] = []
    for line in iter_log_lines(log_text):
        stamps.append(_parse_timestamp(line))

    known = [stamp for stamp in stamps if stamp is not None]
    span = (max(known) - min(known)).total_seconds() if len(known) >= 2 else 0.0
    use_time = len(known) >= max(2, int(line_count * 0.6)) and span > 0
    rate_per_min: float | None = None

    if use_time:
        start = min(known)
        labels = [
            (start + timedelta(seconds=span * (index + 0.5) / BUCKETS)).strftime("%H:%M")
            for index in range(BUCKETS)
        ]
        positions: list[int] = []
        for line_index, stamp in enumerate(stamps):
            if stamp is None:
                positions.append(min(BUCKETS - 1, line_index * BUCKETS // line_count))
            else:
                offset = (stamp - start).total_seconds()
                positions.append(min(BUCKETS - 1, int(offset / span * BUCKETS)))
        if span >= 1:
            rate_per_min = line_count / (span / 60.0)
    else:
        labels = [f"B{index + 1}" for index in range(BUCKETS)]
        positions = [
            min(BUCKETS - 1, index * BUCKETS // line_count)
            for index in range(line_count)
        ]

    totals = [0] * BUCKETS
    anomalies = [0] * BUCKETS
    rare = [0] * BUCKETS
    bucket_templates = [set() for _ in range(BUCKETS)]

    for index, line in enumerate(iter_log_lines(log_text)):
        template = normalize_line(line)
        pattern_count = pattern_counts[template]
        bucket = positions[index]
        totals[bucket] += 1
        level = _SEVERITY.search(line)
        normalised_level = _SEVERITY_ALIASES.get(level.group(1).upper(), level.group(1).upper()) if level else ""
        if pattern_count < min_samples:
            rare[bucket] += 1
        elif normalised_level in _ERROR_LEVELS:
            anomalies[bucket] += 1
        if pattern_count >= min_samples:
            bucket_templates[bucket].add(pattern_ids[template])

    buckets = [
        TrendBucket(
            label=labels[index],
            total=totals[index],
            normal=totals[index] - anomalies[index] - rare[index],
            anomalies=anomalies[index],
            rare=rare[index],
        )
        for index in range(BUCKETS)
    ]

    cluster_series: list[int] = []
    running: set[int] = set()
    for seen in bucket_templates:
        running |= seen
        cluster_series.append(len(running))

    coverage_series = [
        (totals[index] - rare[index]) / totals[index] * 100 if totals[index] else 0.0
        for index in range(BUCKETS)
    ]

    return buckets, rate_per_min, cluster_series, coverage_series


def _reference_metrics(
    log_text: str,
    groups: Sequence[PatternGroup],
    labels: Sequence[str] | None,
    line_count: int,
) -> ReferenceMetrics | None:
    if labels is None:
        return None
    if len(labels) != line_count:
        raise ValueError(
            "The reference-label count must match the number of non-empty log messages."
        )

    cluster_by_template = {
        member: cluster_id
        for cluster_id, group in enumerate(groups)
        for member in group.members
    }
    truth: list[str] = []
    predicted: list[int] = []
    for line, label in zip(iter_log_lines(log_text), labels):
        normalized_label = str(label).strip()
        if normalized_label:
            truth.append(normalized_label)
            predicted.append(cluster_by_template[normalize_line(line)])
    if len(truth) < 2:
        return None

    return ReferenceMetrics(
        adjusted_rand=adjusted_rand_score(truth, predicted),
        normalized_mutual_info=normalized_mutual_info_score(truth, predicted),
        labeled_lines=len(truth),
    )


def analyze(
    log_text: str,
    similarity: float = 0.68,
    min_samples: int = 2,
    ground_truth_labels: Sequence[str] | None = None,
) -> LogAnalysis:
    """Run pattern discovery and derive the dashboard aggregates."""
    line_count, groups = discover_patterns(log_text, similarity=similarity, min_samples=min_samples)
    severity: Counter = Counter()
    format_counts: Counter = Counter()
    for line in iter_log_lines(log_text):
        format_counts[detect_log_format(line)] += 1
        match = _SEVERITY.search(line)
        if match:
            level = match.group(1).upper()
            severity[_SEVERITY_ALIASES.get(level, level)] += 1
        else:
            severity["OTHER"] += 1
    max_count = max((group.count for group in groups), default=0)
    pattern_counts = {
        member: group.count
        for group in groups
        for member in group.members
    }
    pattern_ids = {
        member: pattern_id
        for pattern_id, group in enumerate(groups)
        for member in group.members
    }

    ordered = sorted(groups, key=lambda group: (-group.count, group.template.casefold()))
    patterns = [
        PatternView(
            pattern_id=index,
            template=group.template,
            example=group.example,
            count=group.count,
            share=group.count / line_count * 100 if line_count else 0.0,
            category=_category(group.count, max_count, min_samples),
        )
        for index, group in enumerate(ordered, 1)
    ]

    if line_count:
        buckets, rate_per_min, cluster_series, coverage_series = _bucketize(
            log_text, line_count, pattern_counts, pattern_ids, min_samples
        )
    else:
        buckets = [TrendBucket(f"B{index + 1}", 0, 0, 0, 0) for index in range(BUCKETS)]
        rate_per_min = None
        cluster_series = [0] * BUCKETS
        coverage_series = [0.0] * BUCKETS

    repetitive = sum(group.count for group in groups if group.count >= min_samples)
    coverage = repetitive / line_count * 100 if line_count else 0.0

    return LogAnalysis(
        line_count=line_count,
        patterns=patterns,
        buckets=buckets,
        severity=severity,
        format_counts=format_counts,
        category_counts=Counter(pattern.category for pattern in patterns),
        rare_count=sum(1 for pattern in patterns if pattern.category == "Rare"),
        coverage=coverage,
        similarity=similarity,
        min_samples=min_samples,
        rate_per_min=rate_per_min,
        cluster_series=cluster_series,
        coverage_series=coverage_series,
        reference_metrics=_reference_metrics(
            log_text, groups, ground_truth_labels, line_count
        ),
    )


def trend_pct(series: Sequence[float]) -> float | None:
    """Compare the first and second half of a series as a percentage change."""
    values = [float(value) for value in series]
    if len(values) < 2:
        return None
    midpoint = max(1, len(values) // 2)
    first = sum(values[:midpoint]) / midpoint
    last = sum(values[midpoint:]) / (len(values) - midpoint)
    if first <= 0:
        return None if last <= 0 else 100.0
    return (last - first) / first * 100


def fmt_compact(value: float) -> str:
    """Format large counts the way a dashboard headline does (2.8M, 12.5K)."""
    number = float(value)
    for divisor, suffix in ((1_000_000_000, "B"), (1_000_000, "M"), (1_000, "K")):
        if abs(number) >= divisor:
            text = f"{number / divisor:.1f}"
            return text.rstrip("0").rstrip(".") + suffix
    return f"{number:,.0f}"
