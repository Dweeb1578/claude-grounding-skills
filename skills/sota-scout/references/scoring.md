# sota-scout scoring

The score (0-100) is a **weighted average of per-signal sub-scores**, computed
only over signals that have data. Missing signals are dropped and the remaining
weights are renormalised, so an unauthenticated run (which skips per-repo GitHub
stats) still ranks fairly — it just covers fewer signals. The `coverage` field
reports the share of total weight that had data.

| Signal | Weight | Sub-score (0-100) | Source | Notes |
|---|---|---|---|---|
| adoption | 20 | `log10(stars+1) / log10(5000) * 100` | `stargazers_count` | proven, widely-used; log-scaled so it doesn't dwarf everything. Always present |
| recency | 15 | `exp(-days_since_push / 90) * 100` | repo `pushed_at` | exponential decay; ~37 at 90d |
| velocity | 15 | `min(100, (commits/wk over last 12wk) / 5 * 100)` | `/stats/commit_activity` | authenticated runs only (1 API call) |
| contributors | 12 | `min(100, count / 20 * 100)` | `/contributors` Link header | **proxy**; reads count, not 3-month trend |
| momentum | 10 | `min(100, (stars/age_days) / 5 * 100)` | `stargazers_count`, `created_at` | **proxy**: lifetime stars/day (rising-ness). True 30-day momentum needs star history |
| buzz | 10 | `min(50, hn_posts*10) + min(50, awesome_lists*25)` | HN Algolia, ecosyste.ms | awesome only with `--deep` |
| issue_health | 8 | `max(0, 100 - openIssuesPer1kStars / 2)` | `open_issues_count`, stars | **rough**: `open_issues_count` includes PRs |
| release_cadence | 5 | `min(100, releases_last_365d / 6 * 100)` | `/releases` | |
| security | 5 | `OpenSSF_score * 10` | api.securityscorecards.dev | dropped if the repo isn't pre-scanned |

`adoption` (absolute stars) and `momentum` (stars *velocity*) are intentionally
separate: the first rewards proven libraries, the second rewards fast-rising ones.

## Benchmarks (full-marks thresholds)
- ~5000 stars · push ≤ ~14 days · ~5 commits/week · ~20 contributors · ~5 stars/day · ~6 releases/year · OpenSSF ≥ 7/10.

These are deliberately attainable-but-strong defaults calibrated for active OSS;
tune the constants at the top of `ranking.py` (`BENCH_*`, `WEIGHTS`) if a domain
needs different expectations.

## Tiers
- **production-ready** — score ≥ 70, or proven (adoption ≥ 60, ~165+ stars) and score ≥ 55
- **rapidly-rising** — momentum ≥ 70 and recency ≥ 50 (fresh + climbing)
- **solid** — proven adoption, or a mid score
- **unproven** — score < 40 and not widely adopted (verify before adopting)

## Honesty about proxies
`momentum`, `contributors`, and `issue_health` are approximations chosen so the
tool stays fast and cheap (few API calls, no historical scraping). They're good
enough to *rank a candidate pool*, not to make absolute quality claims. Always
let Claude read the technique excerpts and apply judgement — the score orders the
shortlist; it doesn't replace reading the code.
