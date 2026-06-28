# Token schema (design-extractor)

Output follows the **W3C Design Tokens Community Group (DTCG)** shape: every token
is `{"$type": ..., "$value": ..., "$description"?: ...}`, grouped into nested
objects. `tokens.json` wraps the token tree under `tokens` plus a `meta` block.

## Groups emitted
| Group | `$type` | `$value` shape | Naming |
|---|---|---|---|
| `color.palette-N` | `color` | hex string (`#rrggbb`) | frequency-ranked primitives |
| `color.background/text/border` | `color` | hex string | semantic: `primary`/`secondary`/`default` |
| `color.brand` | `color` | hex string | most-saturated frequent accent |
| `fontFamily.heading/body` | `fontFamily` | `[string, …]` | primary heading vs body family |
| `fontSize.{xs…base…3xl}` | `dimension` | `{value, unit}` | t-shirt scale around the most-used size |
| `fontWeight.weight-N` | `fontWeight` | number | distinct weights |
| `typography.{display…caption}` | `typography` | `{fontFamily, fontSize, fontWeight, lineHeight, letterSpacing}` | top styles, big→small |
| `spacing.space-N` | `dimension` | `{value, unit}` | frequency-ranked, sorted asc |
| `radius.{xs…2xl,full}` | `dimension` | `{value, unit}` | |
| `shadow.elevation-N` | `shadow` | layer obj/array + `$extensions…css` | raw CSS kept in `$extensions` for fidelity |
| `zIndex.{base…max}` | `number` | number | layered roles |
| `breakpoint.breakpoint-N` | `dimension` | `{value, unit}` | from `@media` widths |
| `duration.{instant…slowest}` | `duration` | `{value, unit: "ms"}` | |
| `easing.easing-N` | `cubicBezier` | `[x1,y1,x2,y2]` | named easings mapped to beziers |

## Conventions & deviations (deliberate, for usability)
- **Color `$value` is a hex string**, not the DTCG 2025 `{colorSpace, components}`
  object. Hex is what Tokens Studio, style-dictionary, Tailwind, and CSS all
  accept directly, so it round-trips with zero friction. Convert if a strict
  DTCG 2025 validator is required.
- **Shadows** keep the original CSS in `$extensions["design-extractor"].css`
  alongside the structured layers, because CSS `box-shadow` syntax (multi-layer,
  variable order) doesn't always round-trip losslessly through the structured form.
- Tokens here are a **flat primitive + light semantic layer**. We don't invent a
  full primitive→semantic→component alias hierarchy; semantic tokens carry the hex
  directly. Promote them to aliases (`"{color.palette-1}"`) if you formalise it.

## `meta`
- `source_variables`: the site's own `:root` CSS custom properties — frequently the
  cleanest statement of their real tokens; review these first.
- `keyframes`: animation names found (definitions aren't fully serialised).
- `url`, `title`, `elements_scanned`, `stylesheets_captured`: provenance.
