# Design system — Stripe | Financial Infrastructure to Grow Your Revenue

`https://stripe.com/in` · 2416 elements scanned · 5 stylesheets captured

## Colors
- **background**: primary `#ffffff`, secondary `#7f7dfc`
- **text**: primary `#000000`, secondary `#533afd`
- **border**: default `#e5edf5`
- **brand**: `#533afd`

| token | hex | note |
|---|---|---|
| palette-1 | `#000000` | ~1275x · h0 s0.0 l0.0 |
| palette-2 | `#533afd` | ~466x · h248 s0.98 l0.61 |
| palette-3 | `#50617a` | ~162x · h216 s0.208 l0.396 |
| palette-4 | `#061b31` | ~157x · h211 s0.782 l0.108 |
| palette-5 | `#ffffff` | ~114x · h0 s0.0 l1.0 |
| palette-6 | `#e5edf5` | ~108x · h210 s0.444 l0.929 |
| palette-7 | `#64748d` | ~86x · h217 s0.17 l0.473 |
| palette-8 | `#b9b9f9` | ~80x · h240 s0.842 l0.851 |
| palette-9 | `#0000ee` | ~46x · h240 s1.0 l0.467 |
| palette-10 | `#d6d9fc` | ~40x · h235 s0.864 l0.914 |
| palette-11 | `#7f7dfc` | ~34x · h241 s0.955 l0.739 |
| palette-12 | `#e2e4ff` | ~19x · h236 s1.0 l0.943 |
| palette-13 | `#3c4f69` | ~18x · h215 s0.273 l0.324 |
| palette-14 | `#273951` | ~16x · h214 s0.35 l0.235 |
| palette-15 | `#7389ff` | ~15x · h231 s1.0 l0.725 |
| palette-16 | `#1a2c44` | ~14x · h214 s0.447 l0.184 |
| palette-17 | `#ff6118` | ~14x · h19 s1.0 l0.547 |
| palette-18 | `#7d8ba4` | ~7x · h218 s0.176 l0.567 |
| palette-19 | `#839bc8` | ~4x · h219 s0.385 l0.649 |
| palette-20 | `#4834db` | ~4x · h247 s0.699 l0.531 |
| palette-21 | `#101010` | ~3x · h0 s0.0 l0.063 |
| palette-22 | `#a3b5d6` | ~3x · h219 s0.383 l0.739 |
| palette-23 | `#182659` | ~3x · h227 s0.575 l0.222 |
| palette-24 | `#81b81a` | ~2x · h81 s0.752 l0.412 |

## Typography
| family | used | foundry | license | reuse |
|---|---|---|---|---|
| sohne-var | 2337 | self-hosted | Self-hosted webfont - confirm its license before reuse. | Obtain/verify the license, then self-host the @font-face files. |

| style | family | size | weight | line-height |
|---|---|---|---|---|
| display | sohne-var | 32px | 300 | 1.1 |
| heading-1 | sohne-var | 26px | 300 | 1.12 |
| heading-2 | sohne-var | 22px | 300 | 1.1 |
| heading-3 | sohne-var | 16px | 400 | 1.2 |
| body | sohne-var | 14px | 400 | 1.0 |
| caption | sohne-var | 10px | 400 | 1.15 |

## Scales & system
- **Spacing**: 2px · 4px · 6px · 8px · 10px · 12px · 15.5px · 16px · 24px · 32px · 34px · 64px
- **Radii**: radius-xs=1px · radius-sm=3px · radius-md=4px · radius-lg=5px · radius-xl=6px · radius-2xl=8px · radius-full=9999px
- **Font sizes**: base=16px · sm=14px · xs=10px · 2xs=9px · 3xs=8px · lg=22px · xl=26px · 2xl=32px · 3xl=48px
- **Weights**: 300 · 400
- **Breakpoints**: 360px · 400px · 600px · 639px · 940px · 1300px
- **Durations**: instant=150ms · fast=240ms · normal=250ms · slow=300ms · slower=400ms · slowest=800ms
- **Shadows**: 5 elevation levels
- **z-index layers**: base=-1, raised=0, dropdown=1, sticky=2, overlay=3
- **Animations (@keyframes)**: agentic-commerce-graphic-border-spin, bento-dialog-reveal-fade-in-up, bento-overlay-gradient-opacity-animation, book-of-the-week-fade-in, detect-scroll, nav-hover-arrow-in, nav-hover-arrow-out, navigation-menu-delay-reset, opacityAnimation

## Source CSS variables (688)
_The site's own declared tokens — often the cleanest ground truth._

```css
--navigation-border-radius: var(--hds-space-core-radius-md);
--hds-font-heading-xxs-letterSpacing: 0em;
--hds-font-heading-xxs-lineHeight: 1.2;
--hds-font-heading-xxs-size: 0.875rem;
--hds-font-heading-xxs-weight: 400;
--hds-font-heading-xs-letterSpacing: 0em;
--hds-font-heading-xs-lineHeight: 1.2;
--hds-font-heading-xs-size: 1rem;
--hds-font-heading-xs-weight: 400;
--hds-font-heading-sm-letterSpacing: 0em;
--hds-font-heading-sm-lineHeight: 1.25;
--hds-font-heading-sm-size: 1.125rem;
--hds-font-heading-sm-weight: 300;
--hds-font-heading-md-letterSpacing: -0.01em;
--hds-font-heading-md-lineHeight: 1.2;
--hds-font-heading-md-size: 1.25rem;
--hds-font-heading-md-weight: 300;
--hds-font-heading-lg-letterSpacing: -0.01em;
--hds-font-heading-lg-lineHeight: 1.2;
--hds-font-heading-lg-size: 1.375rem;
--hds-font-heading-lg-weight: 300;
--hds-font-heading-xl-letterSpacing: -0.01em;
--hds-font-heading-xl-lineHeight: 1.07;
--hds-font-heading-xl-size: 1.75rem;
--hds-font-heading-xl-weight: 300;
--hds-font-heading-xxl-letterSpacing: -0.02em;
--hds-font-heading-xxl-lineHeight: 1.03;
--hds-font-heading-xxl-size: 2.125rem;
--hds-font-heading-xxl-weight: 300;
--hds-font-heading-hero-sm-letterSpacing: -0.01em;
--hds-font-heading-hero-sm-lineHeight: 1.12;
--hds-font-heading-hero-sm-size: 1.625rem;
--hds-font-heading-hero-sm-weight: 300;
--hds-font-heading-hero-md-letterSpacing: -0.01em;
--hds-font-heading-hero-md-lineHeight: 1.12;
--hds-font-heading-hero-md-size: 1.625rem;
--hds-font-heading-hero-md-weight: 300;
--hds-font-heading-hero-lg-letterSpacing: -0.01em;
--hds-font-heading-hero-lg-lineHeight: 1.1;
--hds-font-heading-hero-lg-size: 1.75rem;
```

## Replicate this design
- Tokens: `tokens.json` (W3C) · CSS vars: `variables.css` · Tailwind: `tailwind.tokens.js`
- Fonts to source (respect licensing):
  - **sohne-var** — self-hosted. Obtain/verify the license, then self-host the @font-face files.
- Drop `variables.css` into the target project and map components to the `--color-*`, `--space-*`, `--font-*` variables, or merge the Tailwind file.

## Improve this design
**Grounded diagnostics:**
- Palette has 24 distinct colors (sprawling — candidate for consolidation).
- Primary text #000000 on background #ffffff: contrast 21.0:1 (PASS AA).
- Spacing scale (12 steps) grid: inconsistent.
- Type scale exposes 9 sizes — check for a consistent modular ratio.
- Motion uses 6 distinct durations — standardise if they cluster.

> Use these facts as a starting point and propose concrete, dynamic improvements: tighten the type scale to a modular ratio, fix any contrast failures, normalise spacing to one grid, add purposeful motion/easing, and elevate hierarchy — each justified by the data above, not generic advice.
