"""sota-scout orchestrator CLI.

Discover -> rank -> distill SOTA GitHub repos for a build task.

    python scout.py --query "rate limiting middleware for FastAPI" --lang python --top 10

Writes a markdown brief (stdout or --out) and optional --json. Reads a GitHub
token from GITHUB_AUTH_TOKEN / GITHUB_TOKEN / .env (see ghauth.py); runs with
reduced scope but does not fail if absent.
"""
from __future__ import annotations

import argparse
import json
import sys
from typing import Any

import httpx

import enrich
import github_search as ghs
import ranking
import technique
from github_search import GitHub


def _gather(gh: GitHub, item: dict[str, Any], deep: bool) -> dict[str, Any]:
    """Per-repo signal data + enrichment, respecting the auth-based call budget."""
    owner = item["owner"]["login"]
    name = item["name"]
    signals_data: dict[str, Any] = {}
    if gh.authenticated:
        signals_data["commit_activity"] = gh.commit_activity(owner, name)
        signals_data["releases"] = gh.releases(owner, name)
        signals_data["contributors"] = gh.contributor_count(owner, name)
    enrichment = {
        "hn": enrich.hn_mentions(item["full_name"], name),
        "security": enrich.openssf_scorecard(owner, name),
        "awesome": enrich.in_awesome(owner, name) if deep else None,
    }
    return {"signals_data": signals_data, "enrichment": enrichment}


def _candidate_pool(gh: GitHub, query: str, lang: str | None, min_stars: int, per_page: int):
    """Merge a stars-sorted search (established leaders) with a best-match search
    (rising work), deduped. Relax the star floor only if the pool is thin."""
    pool: dict[str, dict[str, Any]] = {}

    def harvest(q: str, sort: str | None) -> None:
        try:
            for item in gh.search_repositories(q, sort=sort, per_page=per_page):
                pool.setdefault(item["full_name"], item)
        except httpx.HTTPStatusError:
            pass  # one search variant failing shouldn't sink the run

    # No recency gate here: a foundational library pushed a year ago is still SOTA.
    # Freshness is handled by the recency scoring signal, not a hard filter.
    base = ghs.build_query(query, lang=lang, min_stars=min_stars, pushed_within_days=None)
    harvest(base, "stars")   # popular & relevant
    harvest(base, None)      # best textual match
    if len(pool) < 5:
        for floor in (max(min_stars // 5, 5), 0):
            relaxed = ghs.build_query(query, lang=lang, min_stars=floor, pushed_within_days=None)
            harvest(relaxed, "stars")
            harvest(relaxed, None)
            if len(pool) >= 5:
                break
    return list(pool.values()), base


def run(args: argparse.Namespace) -> list[dict[str, Any]]:
    gh = GitHub()
    authed = gh.authenticated
    if not authed:
        print(
            "  [sota-scout] No GITHUB_AUTH_TOKEN found - running unauthenticated "
            "(smaller pool, fewer signals).",
            file=sys.stderr,
        )

    per_page = 50 if authed else 25
    items, used_query = _candidate_pool(gh, args.query, args.lang, args.min_stars, per_page)
    if not items:
        print(f"  [sota-scout] No repositories found for: {used_query}", file=sys.stderr)
        return []

    # Rank the pool by stars first so the enriched superset favours stronger repos.
    items.sort(key=lambda it: it.get("stargazers_count", 0), reverse=True)
    superset = items[: (24 if authed else 12)]
    scored: list[dict[str, Any]] = []
    for item in superset:
        gathered = _gather(gh, item, args.deep)
        result = ranking.score_repo(item, gathered["signals_data"], gathered["enrichment"])
        lic = item.get("license") or {}
        scored.append(
            {
                "full_name": item["full_name"],
                "owner": item["owner"]["login"],
                "name": item["name"],
                "html_url": item["html_url"],
                "description": item.get("description") or "",
                "language": item.get("language"),
                "stars": item.get("stargazers_count", 0),
                "topics": item.get("topics", []),
                "license": lic.get("spdx_id") if isinstance(lic, dict) else None,
                "pushed_at": item.get("pushed_at"),
                **result,
                "_enrichment": gathered["enrichment"],
            }
        )

    scored.sort(key=lambda r: r["score"], reverse=True)
    top = scored[: args.top]

    if not args.no_technique:
        tech_count = args.top if authed else min(args.top, 3)
        for repo in top[:tech_count]:
            repo["technique"] = technique.gather_technique(gh, repo["owner"], repo["name"])

    for i, repo in enumerate(top, 1):
        repo["rank"] = i
    gh.close()
    return top


# --- output -----------------------------------------------------------------
def _why(repo: dict[str, Any], n: int = 3) -> str:
    sigs = sorted(repo.get("signals", []), key=lambda s: s["weight"] * s["score"], reverse=True)
    return "; ".join(f"{s['name']} {s['score']:.0f} ({s['detail']})" for s in sigs[:n])


def to_markdown(query: str, repos: list[dict[str, Any]]) -> str:
    lines = [
        f"# SOTA scout — `{query}`",
        "",
        f"{len(repos)} ranked repositories. Score is a 0-100 weighted blend of adoption, "
        "recency, commit velocity, contributors, momentum, buzz, issue health, release "
        "cadence, and security (see references/scoring.md). `coverage` = % of signals with data.",
        "",
        "> For each repo below, read the README/architecture excerpt and write a **technique "
        "card**: what's novel, how it differs from the obvious approach, and exactly how to "
        "adopt it in *our* current task (note whether it's adoptable in isolation or needs a "
        "bigger rewrite).",
        "",
    ]
    for repo in repos:
        lines.append(
            f"## {repo['rank']}. [{repo['full_name']}]({repo['html_url']}) — "
            f"score {repo['score']} · {repo['tier']} · ⭐{repo['stars']}"
        )
        if repo.get("description"):
            lines.append(f"_{repo['description']}_")
        meta = [repo.get("language") or "?", repo.get("license") or "no-license"]
        if repo.get("topics"):
            meta.append("topics: " + ", ".join(repo["topics"][:6]))
        lines.append(f"`{' · '.join(meta)}` · coverage {repo.get('coverage', 0):.0f}%")
        lines.append(f"**Why:** {_why(repo)}")
        tech = repo.get("technique")
        if tech:
            if tech.get("headings"):
                lines.append(f"**README outline:** {' · '.join(tech['headings'][:8])}")
            if tech.get("readme_excerpt"):
                lines.append("\n```text\n" + tech["readme_excerpt"][:1200] + "\n```")
            if tech.get("has_architecture_doc") and tech.get("architecture_excerpt"):
                lines.append("**Architecture doc excerpt:**\n```text\n"
                             + tech["architecture_excerpt"][:900] + "\n```")
        lines.append("")
    return "\n".join(lines)


def _print_summary(repos: list[dict[str, Any]]) -> None:
    if not repos:
        return
    print(f"\n{'#':<3}{'score':<7}{'tier':<17}{'stars':<8}repo")
    for repo in repos:
        print(
            f"{repo['rank']:<3}{repo['score']:<7}{repo['tier']:<17}"
            f"{repo['stars']:<8}{repo['full_name']}"
        )


def _force_utf8_stdio() -> None:
    # README/site text is arbitrary Unicode; Windows consoles default to cp1252.
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass


def main(argv: list[str] | None = None) -> int:
    _force_utf8_stdio()
    ap = argparse.ArgumentParser(description="Find & rank SOTA GitHub repos for a build task.")
    ap.add_argument("--query", required=True, help="what we're building / problem to solve")
    ap.add_argument("--lang", default=None, help="restrict to a GitHub language")
    ap.add_argument("--top", type=int, default=10, help="how many ranked repos to return")
    ap.add_argument("--min-stars", type=int, default=30, help="initial star floor (auto-relaxes)")
    ap.add_argument("--deep", action="store_true", help="enable extra (slower) enrichers")
    ap.add_argument("--no-technique", action="store_true", help="skip README/architecture fetch")
    ap.add_argument("--json", dest="json_out", default=None, help="write full results JSON here")
    ap.add_argument("--out", default=None, help="write markdown brief here (default: stdout)")
    args = ap.parse_args(argv)

    try:
        repos = run(args)
    except httpx.HTTPStatusError as exc:
        code = exc.response.status_code
        if code in (403, 429):
            print(
                "  [sota-scout] GitHub rate limit hit. Add GITHUB_AUTH_TOKEN to .env for "
                "higher limits, or wait a minute and retry.",
                file=sys.stderr,
            )
        elif code == 422:
            print("  [sota-scout] GitHub rejected the search query (422).", file=sys.stderr)
        else:
            print(f"  [sota-scout] GitHub error {code}.", file=sys.stderr)
        return 1
    except httpx.HTTPError as exc:
        print(f"  [sota-scout] Network error: {exc}", file=sys.stderr)
        return 1

    if not repos:
        return 1

    # Strip internal keys from JSON output.
    clean = [{k: v for k, v in r.items() if not k.startswith("_")} for r in repos]
    if args.json_out:
        with open(args.json_out, "w", encoding="utf-8") as fh:
            json.dump({"query": args.query, "repos": clean}, fh, indent=2)
        print(f"  wrote {args.json_out}")

    brief = to_markdown(args.query, repos)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(brief)
        print(f"  wrote {args.out}")
    else:
        print("\n" + brief)

    _print_summary(repos)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
