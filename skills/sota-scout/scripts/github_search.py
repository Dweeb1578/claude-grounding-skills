"""Thin GitHub REST client + query builder for sota-scout.

Search API is the rate-limit bottleneck (~10 req/min unauthenticated, ~30 with a
token), so we use one search call to build a candidate pool and spend the
generous REST budget (60/hr unauth, 5,000/hr authed) on per-repo signals.
"""
from __future__ import annotations

import base64
import re
import time
from datetime import timedelta
from typing import Any

import httpx

from ghauth import get_github_token
from util import now_utc

API = "https://api.github.com"


class GitHub:
    def __init__(self, token: str | None = None, timeout: float = 25.0) -> None:
        self.token = token if token is not None else get_github_token()
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "sota-scout",
        }
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        self._c = httpx.Client(base_url=API, headers=headers, timeout=timeout, follow_redirects=True)

    @property
    def authenticated(self) -> bool:
        return bool(self.token)

    def close(self) -> None:
        self._c.close()

    def __enter__(self) -> "GitHub":
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    def _get(self, path: str, params: dict | None = None, retries_202: int = 3) -> httpx.Response:
        resp = self._c.get(path, params=params)
        attempt = 0
        # 202 = GitHub is computing statistics; brief retry per the docs.
        while resp.status_code == 202 and attempt < retries_202:
            time.sleep(2.0)
            resp = self._c.get(path, params=params)
            attempt += 1
        return resp

    # --- search -------------------------------------------------------------
    def search_repositories(
        self, query: str, sort: str | None = None, order: str = "desc", per_page: int = 30
    ) -> list[dict[str, Any]]:
        params: dict[str, Any] = {"q": query, "order": order, "per_page": per_page}
        if sort:
            params["sort"] = sort
        resp = self._get("/search/repositories", params=params)
        resp.raise_for_status()
        return resp.json().get("items", [])

    # --- per-repo signals ---------------------------------------------------
    def get_repo(self, owner: str, repo: str) -> dict[str, Any]:
        resp = self._get(f"/repos/{owner}/{repo}")
        resp.raise_for_status()
        return resp.json()

    def commit_activity(self, owner: str, repo: str) -> list[dict[str, Any]]:
        """Weekly commit counts for the last year (list of {week,total,days})."""
        resp = self._get(f"/repos/{owner}/{repo}/stats/commit_activity")
        if resp.status_code != 200:
            return []
        try:
            data = resp.json()
            return data if isinstance(data, list) else []
        except ValueError:
            return []

    def releases(self, owner: str, repo: str, per_page: int = 10) -> list[dict[str, Any]]:
        resp = self._get(f"/repos/{owner}/{repo}/releases", params={"per_page": per_page})
        if resp.status_code != 200:
            return []
        try:
            return resp.json()
        except ValueError:
            return []

    def contributor_count(self, owner: str, repo: str) -> int | None:
        """Approximate contributor count via the Link header's last page."""
        resp = self._get(
            f"/repos/{owner}/{repo}/contributors", params={"per_page": 1, "anon": "true"}
        )
        if resp.status_code != 200:
            return None
        link = resp.headers.get("link", "")
        match = re.search(r'[?&]page=(\d+)>;\s*rel="last"', link)
        if match:
            return int(match.group(1))
        try:
            return len(resp.json())
        except ValueError:
            return None

    def readme_text(self, owner: str, repo: str) -> str:
        resp = self._get(f"/repos/{owner}/{repo}/readme")
        if resp.status_code != 200:
            return ""
        try:
            data = resp.json()
        except ValueError:
            return ""
        if data.get("encoding") == "base64":
            return base64.b64decode(data.get("content", "")).decode("utf-8", "replace")
        return data.get("content", "")

    def file_text(self, owner: str, repo: str, path: str) -> str:
        resp = self._get(f"/repos/{owner}/{repo}/contents/{path}")
        if resp.status_code != 200:
            return ""
        try:
            data = resp.json()
        except ValueError:
            return ""
        if isinstance(data, dict) and data.get("encoding") == "base64":
            return base64.b64decode(data.get("content", "")).decode("utf-8", "replace")
        return ""

    def rate_limit(self) -> dict[str, Any]:
        resp = self._c.get("/rate_limit")
        return resp.json() if resp.status_code == 200 else {}


_STOPWORDS = {
    "a", "an", "the", "for", "to", "of", "in", "on", "and", "or", "with", "using",
    "based", "is", "how", "do", "does", "my", "your", "via", "that", "this", "by",
    "at", "from", "as", "into", "best", "library", "lib", "tool",
}


def normalize_terms(text: str) -> str:
    """Drop filler words that hurt GitHub repo-search recall (it ANDs terms and
    does not stem). 'rate limiting for FastAPI' -> 'rate limiting FastAPI'."""
    tokens = re.findall(r"[A-Za-z0-9+#.\-]+", text)
    kept = [t for t in tokens if t.lower() not in _STOPWORDS]
    return " ".join(kept) if kept else text.strip()


def build_query(
    text: str,
    lang: str | None = None,
    min_stars: int = 50,
    pushed_within_days: int | None = 540,
    extra: str | None = None,
) -> str:
    """Compose a GitHub repo-search query from a free-text task description."""
    parts = [normalize_terms(text)]
    if lang:
        parts.append(f"language:{lang}")
    if min_stars:
        parts.append(f"stars:>={min_stars}")
    if pushed_within_days:
        since = (now_utc() - timedelta(days=pushed_within_days)).strftime("%Y-%m-%d")
        parts.append(f"pushed:>={since}")
    parts.append("-is:archived")
    if extra:
        parts.append(extra)
    return " ".join(p for p in parts if p)
