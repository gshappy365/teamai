# Layout Contract & VisualSpec Reference

Consult this reference when implementing or adapting the Kami parchment margin-band layout on a static HTML reading guide.

## 1. Kami Parchment Light Palette

Lock light reading guides to the free parchment surface (`color-scheme: light`):

| Token | Value | Role |
|---|---|---|
| `--bg` | `#f5f4ed` (`rgb(245, 244, 237)`) | Page canvas and inner card tiles |
| `--paper` | `#faf9f5` | Infographic card surface (`.mg-card`) |
| `--wash` | `#ebe9e0` | Muted badges, neutral contrast column |
| `--ink` | `#111111` | Primary text and card titles |
| `--muted` | `#6d6b67` | Captions, secondary labels |
| `--line` | `#e8e6dc` | Hairline dividers |
| `--line-strong` | `#d4d1c4` | Card borders and dashed caption rules |
| `--brand` | `#1a7f37` | Accent top rule (`2px`), kickers, brand pills, SVG arrows |

## 2. Responsive Geometry Budget (`MARGIN_LAYOUT_SPEC`)

| Viewport | Layout mode | `.main` padding (L / R) | Grid gap | Prose width | Right rail width |
|---|---|---|---|---|---|
| `1600px+` | 2-col rail | `40px / 40px` | `40px` | `760px` | `420px` (capped by `--rail-max`) |
| `1440px` | 2-col rail | `40px / 40px` | `32px` | `760px` | `~320px` |
| `1320px` | 2-col rail | `32px / 24px` | `24px` | `760px` | `~232px` (overflow-proof with 15px scrollbar via `minmax(0, 1fr)`) |
| `1280px` | 1-col inline | `40px / 40px` | — | `760px` | Inline below `.band-prose` |
| `390px` | 1-col mobile | `16px / 16px` | — | `358px` | Inline below `.band-prose` |

## 3. Core CSS Pattern

Keep existing `.prose`, `.prose h2/h3/h4`, and `.prose :is(h2, h3, h4)` rules untouched; inject only additive rules:

```css
.prose-preamble { max-width: var(--read); }
.prose-preamble > :last-child { margin-bottom: 0; }
.prose-band { display: block; }
.band-prose { min-width: 0; }
.band-prose > :last-child { margin-bottom: 0; }
.band-aside { min-width: 0; margin: 1.2em 0 1.8em; }
.prose .band-aside :is(p, ul, ol) { margin: 0; padding: 0; list-style: none; }

.mg-card {
  margin: 0;
  background: var(--paper);
  border: 1px solid var(--line-strong);
  border-top: 2px solid var(--brand);
  border-radius: 12px;
}
.mg-card-inner {
  container-type: inline-size;
  container-name: mg-card;
  padding: 14px 16px;
  display: flex;
  flex-direction: column;
  gap: 10px;
}
@container mg-card (min-width: 290px) {
  .mg-grid-2 { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}

@media (min-width: 1320px) {
  .main { padding: 28px 24px 120px 32px; }
  .doc { max-width: calc(var(--read) + var(--rail-gap) + var(--rail-max)); }
  .crumb, .head, .foot, .prose-preamble { max-width: var(--read); }
  .prose-band {
    display: grid;
    grid-template-columns: var(--read) minmax(0, 1fr);
    column-gap: var(--rail-gap);
    align-items: stretch;
  }
  .band-prose { grid-column: 1; }
  .band-aside { grid-column: 2; margin: 0; }
  .prose-band[data-band-lead="h2"] > .band-aside { padding-top: 52px; }
  .prose-band[data-band-lead="h3"] > .band-aside { padding-top: 34px; }
  .prose-band[data-band-lead="h4"] > .band-aside { padding-top: 24px; }
  .mg-card { position: sticky; top: calc(var(--top-h) + 20px); }
}
```

## 4. Derived Tier Policy (760px CJK Serif Measure)

Estimate prose height at `16px / 1.85` (`~46` CJK chars/line, `29.6px`/line + heading/list/table heights) and derive tier automatically:

| Tier | Estimated prose height | Target card height | Max overhang ratio |
|---|---|---|---|
| `S` | `< 460px` | `140–300px` | `1.15x` |
| `M` | `460–940px` | `260–500px` | `1.15x` |
| `L` | `>= 940px` | `440–780px` (bounded sticky) | `1.0x` |

## 5. Closed `VisualSpec` Data Shapes

Each `BandSpec` declares `{ id, startId, kicker, title, caption?, visual }` — no `endId`, no `tier`, no raw HTML:

- `metric-strip`: `{ kind, items: [{ value, label, tone?: "brand" | "neutral" }], formula? }`
- `compare-split`: `{ kind, left: { heading, emphasis: "muted" | "brand", points[] }, right: { ... }, verdict? }`
- `step-flow`: `{ kind, nodes: [{ step, title, detail, tool?: "Claude" | "Code" | "Cowork" }], outcome? }`
- `matrix-cards`: `{ kind, cards: [{ tag, title, detail, metric?, accent? }], summary? }`
- `checklist-gate`: `{ kind, gateName, metricHighlight?, criteria: [{ label, signal }], antiSignal? }`
- `loop-diagram`: `{ kind, centerLabel, stages: [{ label, detail }], exitRule? }`
- `case-atlas`: `{ kind, clusters: [{ sector, items: [{ name, proof }] }], programsTitle?, programs? }`

## 6. Reference Implementation (`skills123.cc`)

When working inside `skills123.cc`, reuse the existing engine directly instead of re-implementing it:
- Engine & geometry evaluator: `scripts/margin-bands.mjs`
- Example 35-band deck: `scripts/founders-playbook-visuals.mjs`
- Publisher opt-in hook: `scripts/publish-anthropic-playbooks.mjs`
- Static & E2E verification: `tests/margin-bands.test.mjs`, `tests/founders-playbook.test.mjs`, `scripts/verify-site.mjs --scenario founders-playbook`, `tests/e2e/founders-playbook-margin.test.cjs`
