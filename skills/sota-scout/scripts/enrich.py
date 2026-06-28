"""Optional, fail-soft cross-reference signals (non-GitHub APIs).

Every function returns ``None`` on any error/timeout so enrichment never breaks
a run. HN (Algolia) and OpenSSF Scorecard are reliable public APIs; the awesome
-list lookup is best-effort and only used when explicitly enabled.
"""
from __future__ import annotations

from datetime import timedelta
from typing import Any

import httpx

from util import now_utc

_HEADERS = {"User-Agent": "sota-scout"}


def _client(timeout: float = 10.0) -> httpx.Client:
    return httpx.Client(timeout=timeout, headers=_HEADERS, follow_redirects=True)


def hn_mentions(full_name: str, name: str, within_days: int = 730) -> dict[str, Any] | None:
    """Count Hacker News story posts referencing the repo in the last ~2y."""
    try:
        since = int((now_utc() - timedelta(days=within_days)).timestamp())
        with _client() as client:
            resp = client.get(
                "https://hn.algolia.com/api/v1/search",
                params={
                    "query": full_name,
                    "tags": "story",
                    "numericFilters": f"created_at_i>{since}",
                    "hitsPerPage": 20,
                },
            )
            if resp.status_code != 200:
                return None
            hits = resp.json().get("hits", [])
    except (httpx.HTTPError, ValueError):
        return None

    relevant = [
        h
        for h in hits
        if full_name.lower() in (h.get("url", "") or "").lower()
        or name.lower() in (h.get("title", "") or "").lower()
    ]
    top = [
        {
            "title": h.get("title"),
            "points": h.get("points"),
            "url": f"https://news.ycombinator.com/item?id={h.get('objectID')}",
        }
        for h in sorted(relevant, key=lambda h: h.get("points", 0), reverse=True)[:3]
    ]
    return {"count": len(relevant), "top": top}


def openssf_scorecard(owner: str, repo: str) -> dict[str, Any] | None:
    """OpenSSF Scorecard overall security score (0-10), if pre-computed."""
    try:
        with _client() as client:
            resp = client.get(
                f"https://api.securityscorecards.dev/projects/github.com/{owner}/{repo}"
            )
            if resp.status_code != 200:
                return None
            data = resp.json()
    except (httpx.HTTPError, ValueError):
        return None
    return {"score": data.get("score"), "date": data.get("date")}


def in_awesome(owner: str, repo: str) -> dict[str, Any] | None:
    """Best-effort: how many awesome-lists reference the repo (ecosyste.ms)."""
    try:
        with _client(timeout=8.0) as client:
            resp = client.get(
                "https://awesome.ecosyste.ms/api/v1/projects/lookup",
                params={"url": f"https://github.com/{owner}/{repo}"},
            )
            if resp.status_code != 200:
                return None
            data = resp.json()
    except (httpx.HTTPError, ValueError):
        return None
    lists = data.get("lists") or data.get("awesome_lists") or []
    return {"count": len(lists) if isinstance(lists, list) else 0}
