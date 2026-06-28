"""Multi-signal SOTA scoring.

Each signal yields a 0-100 sub-score plus a weight. The final score is a
weighted average over only the signals that have data, so missing/unavailable
signals (e.g. an unauthenticated run that skips per-repo GitHub stats) reduce
coverage rather than unfairly penalising a repo. See references/scoring.md.
"""
from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from datetime import datetime
from typing import Any

from util import days_since, now_utc, parse_dt

# Weights (relative; renormalised over available signals).
WEIGHTS = {
    "adoption": 20.0,
    "recency": 15.0,
    "velocity": 15.0,
    "contributors": 12.0,
    "momentum": 10.0,
    "buzz": 10.0,
    "issue_health": 8.0,
    "release_cadence": 5.0,
    "security": 5.0,
}

# Benchmarks at which a signal earns ~full marks.
BENCH_STARS = 5000.0          # absolute stars (log-scaled) -> proven adoption
BENCH_DAILY_STARS = 5.0       # stars/day (lifetime, proxy for momentum)
BENCH_COMMITS_WEEK = 5.0      # commits/week over the recent window
BENCH_CONTRIBUTORS = 20.0     # distinct contributors
BENCH_RELEASES_YEAR = 6.0     # releases in the last 365 days
RECENCY_HALFLIFE_DAYS = 90.0  # exp decay constant


@dataclass
class Signal:
    name: str
    weight: float
    score: float  # 0-100
    detail: str


def _clamp(value: float, lo: float = 0.0, hi: float = 100.0) -> float:
    return max(lo, min(hi, value))


def _adoption(stars: int) -> Signal:
    """Log-scaled absolute stars: proven, widely-used (vs. momentum = rising)."""
    score = math.log10(stars + 1) / math.log10(BENCH_STARS) * 100.0 if stars > 0 else 0.0
    return Signal("adoption", WEIGHTS["adoption"], _clamp(score), f"{stars} stars")


def _recency(pushed_at: str | None, now: datetime) -> Signal | None:
    days = days_since(pushed_at, now)
    if days is None:
        return None
    score = math.exp(-days / RECENCY_HALFLIFE_DAYS) * 100.0
    return Signal("recency", WEIGHTS["recency"], _clamp(score), f"last push {days:.0f}d ago")


def _momentum(stars: int, created_at: str | None, now: datetime) -> Signal | None:
    age_days = days_since(created_at, now)
    if age_days is None or age_days < 1:
        age_days = 1.0
    per_day = stars / age_days
    score = _clamp(per_day / BENCH_DAILY_STARS * 100.0)
    return Signal("momentum", WEIGHTS["momentum"], score, f"{per_day:.1f} stars/day lifetime")


def _velocity(commit_activity: list[dict[str, Any]] | None) -> Signal | None:
    if not commit_activity:
        return None
    recent = commit_activity[-12:]  # last ~12 weeks
    weeks = len(recent) or 1
    commits = sum(int(w.get("total", 0)) for w in recent)
    per_week = commits / weeks
    score = _clamp(per_week / BENCH_COMMITS_WEEK * 100.0)
    return Signal("velocity", WEIGHTS["velocity"], score, f"{per_week:.1f} commits/wk (12wk)")


def _contributors(count: int | None) -> Signal | None:
    if count is None:
        return None
    score = _clamp(count / BENCH_CONTRIBUTORS * 100.0)
    return Signal("contributors", WEIGHTS["contributors"], score, f"{count} contributors")


def _release_cadence(releases: list[dict[str, Any]] | None, now: datetime) -> Signal | None:
    if releases is None:
        return None
    recent = 0
    for rel in releases:
        published = days_since(rel.get("published_at") or rel.get("created_at"), now)
        if published is not None and published <= 365:
            recent += 1
    score = _clamp(recent / BENCH_RELEASES_YEAR * 100.0)
    return Signal("release_cadence", WEIGHTS["release_cadence"], score, f"{recent} releases/yr")


def _issue_health(open_issues: int | None, stars: int) -> Signal | None:
    if open_issues is None:
        return None
    # Open issues (incl. PRs) per 1000 stars; fewer is healthier. Rough proxy.
    per_kstar = open_issues / max(stars / 1000.0, 1.0)
    score = _clamp(100.0 - per_kstar / 2.0)
    return Signal("issue_health", WEIGHTS["issue_health"], score, f"{open_issues} open issues")


def _security(enrichment: dict[str, Any]) -> Signal | None:
    sec = enrichment.get("security")
    if not sec or sec.get("score") is None:
        return None
    score = _clamp(float(sec["score"]) * 10.0)
    return Signal("security", WEIGHTS["security"], score, f"OpenSSF {sec['score']}/10")


def _buzz(enrichment: dict[str, Any]) -> Signal | None:
    hn = enrichment.get("hn")
    awesome = enrichment.get("awesome")
    if hn is None and awesome is None:
        return None
    points = 0.0
    detail_bits = []
    if hn is not None:
        n = int(hn.get("count", 0))
        points += min(50.0, n * 10.0)
        detail_bits.append(f"{n} HN posts")
    if awesome is not None:
        n = int(awesome.get("count", 0))
        points += min(50.0, n * 25.0)
        detail_bits.append(f"{n} awesome-lists")
    return Signal("buzz", WEIGHTS["buzz"], _clamp(points), ", ".join(detail_bits) or "no buzz")


def _tier(score: float, by_name: dict[str, Signal]) -> str:
    momentum = by_name.get("momentum")
    recency = by_name.get("recency")
    adoption = by_name.get("adoption")
    fresh = recency.score >= 50 if recency else False
    rising = momentum.score >= 70 if momentum else False
    proven = adoption.score >= 60 if adoption else False  # ~165+ stars
    if score >= 70 or (proven and score >= 55):
        return "production-ready"
    if rising and fresh:
        return "rapidly-rising"
    if proven:
        return "solid"  # a widely-adopted repo is never "unproven"
    if score < 40:
        return "unproven"
    return "solid"


def score_repo(
    repo: dict[str, Any],
    signals_data: dict[str, Any],
    enrichment: dict[str, Any],
    now: datetime | None = None,
) -> dict[str, Any]:
    """Return {score, tier, signals:[...]} for a repo + gathered signal data."""
    now = now or now_utc()
    stars = int(repo.get("stargazers_count", 0))

    signals: list[Signal] = []
    for sig in (
        _adoption(stars),
        _recency(repo.get("pushed_at"), now),
        _momentum(stars, repo.get("created_at"), now),
        _velocity(signals_data.get("commit_activity")),
        _contributors(signals_data.get("contributors")),
        _release_cadence(signals_data.get("releases"), now),
        _issue_health(repo.get("open_issues_count"), stars),
        _security(enrichment),
        _buzz(enrichment),
    ):
        if sig is not None:
            signals.append(sig)

    total_weight = sum(s.weight for s in signals) or 1.0
    score = sum(s.weight * s.score for s in signals) / total_weight
    by_name = {s.name: s for s in signals}
    return {
        "score": round(score, 1),
        "tier": _tier(score, by_name),
        "coverage": round(total_weight / sum(WEIGHTS.values()) * 100, 0),
        "signals": [asdict(s) for s in signals],
    }
