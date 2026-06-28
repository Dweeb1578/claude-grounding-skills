# Grounding Skills for Claude Code

**Stop shipping AI slop.** Two [Claude Code](https://claude.com/claude-code) skills that make Claude *go measure reality before it builds* — instead of generating from training-data priors that trend toward the average of everything it has ever seen.

![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)
![Claude Code](https://img.shields.io/badge/Claude%20Code-skills-d97757)

| Skill | What it does |
|---|---|
| 🛰️ **`sota-scout`** | Before you build, finds & ranks the *actual* state-of-the-art GitHub repos for the problem — a 9-signal score (not just stars) from **live API data** — and distills each one's technique to adopt. |
| 🎨 **`design-extractor`** | Renders any live site in a real browser and extracts its **real** design system — colors, type, spacing, shadows, motion, fonts — into portable [W3C design tokens](https://www.designtokens.org/) + CSS variables + a Tailwind config. |

---

## Why this isn't "just another prompt skill"

Most skills are a `SKILL.md` full of instructions — text that nudges the model to *generate more carefully from what it already knows*. That's the very thing that produces slop.

These are **~5% prompt, ~95% program**:

```
sota-scout       : 52 lines of SKILL.md  →  714 lines of Python
design-extractor : 50 lines of SKILL.md  → 1126 lines of Python + browser JS
```

The executable half does what an LLM fundamentally **cannot do from its weights**:

- `sota-scout` makes **live GitHub API calls** — it knows slowapi has *2,019 stars today* and was *pushed 3 days ago*; the model only has a stale guess.
- `design-extractor` runs **real Chromium**, calls `getComputedStyle` on thousands of elements, and clusters colors with **CIEDE2000 color science** — that's how it pulls Stripe's exact `#533afd` and all **688** of its `--hds-*` design variables. The model would eyeball a screenshot.

Claude still does the thinking (writing the technique cards, proposing the design). The difference is *what it's thinking about*: **freshly measured ground truth, not memory.** Retrieval-augmented building.

---

## See it work

**`sota-scout --query "fastapi rate limiter"`** → ranks real repos by a transparent multi-signal score:

```
#  score  tier              stars   repo
1  56.1   production-ready   2019    laurentS/slowapi
4  36.1   solid             790     long2ice/fastapi-limiter
...
**Why #1:** adoption 89 (2019 stars); recency 97 (pushed 3d ago); contributors 100 (28)
```

**`design-extractor --url https://stripe.com`** → real, portable tokens:

```css
:root {
  --color-brand: #533afd;
  --color-background-primary: #ffffff;
  --font-size-3xl: 48px;
  --breakpoint-lg: 940px;       /* their actual breakpoint, not a guess */
}
```
…plus `tokens.json` (W3C), `tailwind.tokens.js`, a font **licensing** table, and grounded diagnostics (WCAG contrast, spacing-grid consistency, palette bloat). Full samples in [`examples/`](examples/).

---

## Install

```bash
git clone https://github.com/Dweeb1578/claude-grounding-skills.git
cd claude-grounding-skills
python install.py
```

`install.py` links each skill into `~/.claude/skills/` (Windows directory junction / POSIX symlink, with a copy fallback), installs the Python deps, and installs the Playwright Chromium browser used by `design-extractor`. Because they're *linked*, editing files here updates the installed skills instantly. Start a new Claude Code session to pick them up.

Flags: `--copy` (copy instead of link) · `--no-deps` · `--force`.

## Use them

They **auto-trigger** — their `description` is written to fire at the moments Claude would otherwise default to priors. Just say *"build a token-bucket rate limiter"* or *"make this look like linear.app"*. Or run them directly:

```bash
python "$HOME/.claude/skills/sota-scout/scripts/scout.py" --query "vector database" --lang python --top 8
python "$HOME/.claude/skills/design-extractor/scripts/analyze.py" --url https://linear.app --mode both --out ./audit
```

## GitHub token (optional)

`sota-scout` works unauthenticated, but a token raises GitHub's rate limits a lot. Drop one in `.env` (it's gitignored):

```bash
cp .env.example .env   # then paste a token into GITHUB_AUTH_TOKEN
```

---

## How it works

Both follow a **"prompt + executable"** shape: the `SKILL.md` decides *when* and *how* to use the tool; bundled Python does the deterministic heavy lifting and emits structured artifacts (JSON + markdown) that Claude reasons over.

**`sota-scout`** — merged stars-sorted + best-match GitHub search → per-repo signals (commit velocity, contributors, releases, OpenSSF, HN mentions) → weighted 0–100 score with missing-signal renormalization → README/architecture excerpts for technique synthesis. ([scoring details](skills/sota-scout/references/scoring.md))

**`design-extractor`** — Playwright renders the page → injected JS harvests computed styles + stylesheets + fonts → cross-origin CSS recovered via network interception → perceptual color clustering + frequency-ranked scales → W3C tokens + CSS/Tailwind emit + report. ([token schema](skills/design-extractor/references/token-schema.md))

## Honest limitations

- GitHub repo-search doesn't stem and ANDs terms, so **concise canonical keywords** ("fastapi rate limit") beat sentences. The skill strips stopwords and tells Claude this.
- `sota-scout`'s `momentum`/`contributors` signals are cheap proxies (no historical scraping) — they order a shortlist, they don't replace reading the code.
- `design-extractor` reads a site as rendered at one viewport; SPA-heavy sites may need the bundled settle/scroll (already on).
- Replicating **fonts** is licensing-sensitive — the tool *identifies and flags* foundries (Google = free; Adobe/Monotype = licensed) and never bundles paid fonts.

## License

MIT — see [LICENSE](LICENSE). Built as global Claude Code skills; use them in any project.

---

*If this keeps you from shipping slop, leave a ⭐.*
