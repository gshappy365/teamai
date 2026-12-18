---
name: guide-margin-infographics
description: Apply the Kami parchment margin-band infographic layout (248px TOC + 760px left-aligned prose + right-margin S/M/L height-matched cards) to a static HTML reading guide. Use when filling wide-screen reading-page right whitespace with section-paired infographics, adopting the founders-playbook reading layout on another guide, authoring a new MarginDeck visual manifest, or auditing margin-band geometry and inline degradation.
---

# Guide Margin Infographics

Turn the empty right margin of a fixed-measure reading page (`--nav-w: 248px`, `--read: 760px` left-aligned) into section-paired, height-matched Kami parchment infographics at `>= 1320px`, degrading inline below `1320px` with zero horizontal overflow.

Read [`references/layout-contract.md`](references/layout-contract.md) when wiring CSS tokens, breakpoint math, or the closed 7-archetype `VisualSpec` schema. In repos that already ship `scripts/margin-bands.mjs`, treat `MARGIN_LAYOUT_SPEC` in that file as the single source of truth instead of copying numbers.

## Workflow

### 1. Ground the guide's DOM and invariants
Inspect the guide's source HTML, publish script, tests, and heading distribution before choosing bands.
- Count every `<h2>`–`<h4>` heading, locate zero-body wrapper headings and short lead-ins (`< 200` chars), and check for inline-concatenated heading lines (`</p><h2 id="...">`).
- Identify whether upstream source HTML is checksum-pinned (e.g., `source-sha256.txt`) and whether the publish script co-publishes other guides.
- **Done when:** you have the exact heading count, character distribution per heading, checksum/test constraints, and confirmation of whether dark mode is stripped (`lightOnly: true`) or preserved.

### 2. Preserve upstream source; transform at publish time
Keep archived upstream HTML untouched. Attach an opt-in declarative deck (`marginDeck`) in the publish script so guides without a deck stay byte-identical.
- Tokenize `<div class="prose">` with a balanced tag-depth scanner (never split by newlines) and assert byte-exact lossless round-trip across all top-level blocks.
- Keep non-heading lead-in blocks (such as a pre-first-heading PDF callout) inside `.prose-preamble` (`max-width: var(--read)`) so every `.prose-band` opens on a real `h2`/`h3`/`h4`.
- **Done when:** unwrapping `.prose-preamble` + `.prose-band` + `.band-prose` and stripping `.band-aside` equals the source `.prose` innerHTML byte-for-byte.

### 3. Partition headings by monotonic `startId` and derive S/M/L tiers
Define bands with a single boundary field (`startId` only—never `endId`) so slices `[start[i], start[i + 1])` cannot have gaps or duplicates.
- Fold every zero-body wrapper heading and short intro (`< 240` chars) into the sibling/child content it introduces; split giant multi-`h4` clusters (`> 1,800` chars) into focused `500–1,400`-char bands.
- Derive `S`, `M`, or `L` strictly from estimated `760px` prose height rather than hand-coding `tier` on each band entry.
- **Done when:** every source heading appears exactly once in document order, zero bands are empty stubs, and every band falls inside its derived tier height budget.

### 4. Author cards through closed `VisualSpec` archetypes
Author all infographic content as pure structured data (no raw HTML strings, no CSS, no `<h1..h6>` tags) using the 7 Kami parchment archetypes in [`references/layout-contract.md`](references/layout-contract.md):

| Prose density & pattern | Archetype (`visual.kind`) | Typical tier |
|---|---|---|
| Short stage map, headline KPIs, motto | `metric-strip` | `S` |
| Old vs. new, trap vs. fix, two-column contrast | `compare-split` | `M` |
| Ordered workflow, 3–4 sequential steps | `step-flow` | `S` / `M` |
| 3–4 risks, pillars, or interface matrix | `matrix-cards` | `M` / `L` |
| Exit criteria, pass/fail gate checklist | `checklist-gate` | `S` / `M` |
| Closed-loop flywheel with inline SVG ring | `loop-diagram` | `M` / `L` |
| Clustered multi-company case list + programs | `case-atlas` | `L` |

Emit only card-safe markup (`<aside>`, `<figure>`, `<figcaption>`, `<div>`, `<span>`, `<svg>`) with escaped text so search-section scrapers (`<h2..h4>`) and scroll-spy (`[data-spy-link]`) stay 1:1 with source headings.
- **Done when:** static audit confirms `0` `<h1..h6>` tags inside `.band-aside`, `0` colliding heading IDs, and `100%` heading parity with source HTML.

### 5. Enforce layout grid, Kami light lock, and inline degradation
Apply the per-band CSS Grid and container-query rules from [`references/layout-contract.md`](references/layout-contract.md):
- `>= 1320px`: `.prose-band` uses `grid-template-columns: var(--read) minmax(0, 1fr)` (locks prose to `760px`, prevents scrollbar overflow at `1320px`). Align card tops via `data-band-lead="h2|h3|h4"` padding-top without altering existing `.prose` typography rules.
- Put `position: sticky` on `.mg-card` inside stretched `.band-aside` (bounded within each band's grid track, zero cross-band overlap) and put `container-type: inline-size` on inner `.mg-card-inner` (never on `.band-aside`, avoiding sticky/containment conflicts).
- `< 1320px`: `.prose-band` renders `display: block` so the same `.band-aside` stacks inline below `.band-prose`—never duplicate headings with `display: none` (hidden elements report `top === 0` and corrupt scroll-spy).
- When `lightOnly: true`, strip dark CSS (`html[data-theme="dark"]`), `#theme` button, and OS `prefers-color-scheme: dark` bootstrap script at publish time.
- **Done when:** published HTML passes all unit tests and asset-cache checks without modifying source archives or sibling guides.

### 6. Verify real rendered geometry and screenshots in Chromium
Run headless/CDP browser verification across `1600x900`, `1440x900`, `1320x900`, `1280x800`, and `390x844` with `colorScheme: "dark"` emulation:
- Assert `overflow === false` (`scrollWidth <= clientWidth`), exact `760px` prose width on rail viewports (`<= 760px` inline), all TOC spy targets visible, TOC click + `Cmd/Ctrl+K` search functional, light Kami background locked (`rgb(245, 244, 237)`), `overlaps.length === 0`, `heightViolations.length === 0`, and monotonic `median(S) < median(M) < median(L)`.
- Capture and visually inspect screenshots covering at least one `S`, `M`, and `L` band on wide desktop plus inline degradation at `1280x800` and `390x844`.
- **Done when:** every automated viewport assertion passes and visual inspection confirms clean alignment, wrapping, and contrast.
