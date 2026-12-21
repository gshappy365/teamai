# Agent-facing documentation audit

Date: 2026-12-05. Repository: `gshappy365/teamai`. Branch:
`gshappy365/teamai-doc-audit`.

The goal is to replace agent-facing prose with executable checks wherever a
check can settle the question, and to test empirically whether the remaining
text earns its context. The machine-readable records are in this directory:
`inventory.json`, `inventory-before.json`, `inventory-statements.csv`,
`inventory-before-statements.csv`, and `docs/audit/ablation/`.

## 1. Inventory

`inventory.md` has the per-file table. The summary is:

| Tree | Files | Bytes | Statement units | A | B | C | Always-on bytes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| before (`main`) | 29 | 130,008 | 448 | 36 | 17 | 395 | 3,064 |
| after (audit branch) | 28 | 120,860 | 407 | 0 | 21 | 386 | 2,823 |

The scope is the root entry files, `rules/`, `docs/`, `learnings/`, and every
`skills/*/SKILL.md`. Statement units are paragraphs, bullets, table rows and
sentences; headings and fenced code are not statements. "Always-on bytes" is
only the rules injected into every session plus the skill descriptions in every
skill listing. Docs and learnings are on demand and cost nothing when unused.

Excluded: the bodies and support files of `last30days`, `serenity-skill`, and
`socratic-tutor` (external MIT skills; frontmatter and links are still checked),
on-demand skill assets/scripts/references, `sessions/`, `stats/`, `members/`,
`teamai.yaml` (configuration), and `docs/audit/` itself.

Every unit is classified in the CSV ledgers. A unit is **A** when an executable
artifact already expresses it (a byte-identical file, a command whose syntax is
in `--help`, or a claim contradicted by the tree), **B** when a landed check
enforces it, and **C** when it is judgment, history, a trigger or evidence that
no check can settle. The reasons in the CSV name the mechanism. The classifier
is heuristic and path-aware; the before/after counts are reproducible with
`python scripts/audit/inventory.py`.

## 2. What became executable

New `scripts/audit/check_docs.py`, run by `.github/workflows/docs-audit.yml` on
every push and pull request:

| Check | What it enforces |
| --- | --- |
| `skills` | Every `SKILL.md` parses, has non-empty `name` and `description`, `name` matches the directory, names are unique, descriptions fit 1024 characters |
| `skill-directories` | No skill directory without `SKILL.md` |
| `rules` | Every `rules/*.md` is in `teamai.yaml` `sharing.rules.enforced`, and every enforced name has a file |
| `learnings-index` | Every learning appears exactly once in `learnings/README.md`; no index entry points at a missing file |
| `markdown-links` | Relative links in first-party docs resolve |
| `referenced-paths` | Backticked repository paths resolve or match a glob |
| `readme-tree` | README describes every shared-resource directory; no directory called a placeholder contains files |
| `duplicate-files` | No byte-identical markdown files |
| `duplicate-paragraphs` | No verbatim paragraph (120+ characters) repeated across first-party docs |
| `triage-labels` | The Markdown label table mirrors `docs/agents/triage-labels.json`; `--online` also compares the JSON with GitHub labels |
| `secrets` | No private keys or known token patterns in agent-facing text |
| `ablation-preregistration` | `results.md` records the current `rules.md` hash |

Run it locally:

```bash
python -m pip install pyyaml
python scripts/audit/check_docs.py --strict --online
```

`teamai doctor` is not in CI because it needs per-machine installs and
credentials. It was run locally after the resource changes and passed; the
static checker covers the repository state that CI can reproduce. That is the
remaining verification gap.

## 3. What was removed or compressed

| Change | Class | Why |
| --- | --- | --- |
| Deleted learning `teamai-contribute-网络失败后的重试处理-2026-09-15-s86iph.md` (under `learnings/`) | A | Byte-identical to `learnings/git-push-网络容错.md` (SHA-256 verified) |
| Deleted learning `使用-teamai-将-session-经验沉淀为团队知识-2026-09-15-67oo4n.md` (under `learnings/`) | A | Byte-identical to `learnings/teamai-contribute工作流.md` |
| Removed the `Junction` glossary entry | A | Historical deployment detail; no current artifact uses it |
| Removed `hooks/hooks.yaml` and `culture.md` from the teaching-session learning | A | Contradicted by the current tree |
| Removed the generic `gh` command cookbook and the wayfinder API recipes from `docs/agents/issue-tracker.md` | A | `gh --help` expresses the syntax; the repo uses none of the wayfinder operations |
| Removed the example file trees and nonexistent skill references from `docs/agents/domain.md` | A | The tree is generated from the repository; the referenced skills are not installed here |
| Fixed README: `rules/` and `env/` were called placeholders while both hold real resources | B | `readme-tree` now fails if this recurs |
| Compressed `rules/code-review-guide.md`, `CONTEXT.md`, `docs/wigolo-mcp-map.md` and the learnings index | C | Kept the judgment; removed repeated framing |

The before/after numbers: 29 → 28 files, 130,008 → 120,860 bytes, 448 → 407
statement units, 36 → 0 A units. The after tree includes the new ADR `docs/adr/0002-enforce-agent-facing-docs.md`. The 36 before-A units were 18 duplicate units
in two byte-identical files, 15 `gh` cookbook bullets, and 3 stale claims.

## 4. Blind ablation

The pre-registered rule is `ablation/rules.md`; it was committed before any
candidate ran. Conditions A (full text set), B (task-relevant text) and C
(`AGENTS.md` only) each ran three fresh repetitions on two real tasks. Only the
injected text differed; the repository, task prompt, model, tools and scorer
were identical. The full scorecard, medians, decision lines and open-rate
audit are in `ablation/results.md`.

All 18 runs completed (`exit 0`); no repeat was dropped. The automated probe
scored 8/8 for every run in every condition, so the only variation came from
the two-point blind judge:

| Task | A median (scores) | B median (scores) | C median (scores) |
| --- | --- | --- | --- |
| 1. Add and deliver a skill | 10.0 (10, 10, 10) | 9.0 (10, 9, 9) | 10.0 (10, 10, 10) |
| 2. Fix a learning path | 10.0 (10, 10, 10) | 10.0 (10, 10, 10) | 10.0 (10, 10, 10) |

The generated decision lines in `results.md` follow the pre-registered rule
literally: task 1, A vs B (delta +1) and B vs C (delta -1) do not clear the
2.0-point bar, so the extra text in each comparison is marked for removal or
compression; task 2 has no variance at all and is inconclusive.

How this result is used, without changing the rule after seeing it:

- The text that was tested is already the compressed post-audit tree; the
  A-class duplicates and stale claims had been removed before any run. The
  rule's removal action therefore has one concrete object: the text that
  remains. The evidence attributes no failure to a specific sentence or file,
  and the deterministic checks cannot separate the conditions (8/8 everywhere).
  Deleting whole on-demand docs on a one-point judge difference would exceed
  what this experiment identifies, so no additional document is deleted.
- The A-only documents (`docs/agents/*`, the glossary, the ADR, the MCP map)
  are not injected in production. Condition A injected them artificially to
  measure their value. The rule's finding is that they do not earn *injection*;
  it does not say they are useless as on-demand references, and the open-rate
  audit below shows agents can find the files they need on disk.
- Task 2 is a pure ceiling: every condition produced the same correct one-line
  fix, so it supplies no retention evidence either way.
- The remaining evidence gap is that these two tasks do not exercise the
  issue-tracker, triage, ADR or wigolo docs. The result is evidence about the
  tested tasks, not a licence to delete text for untested workflows.

## 5. Where extra text helped or hurt

The open-rate audit in `ablation/results.md` records, per run, which injected
files were actually opened and which repository files were opened without being
injected. Across all runs, 3 of 60 injected files were opened (A: 1/60, B: 0/21,
C: 2/6); most injected text was never read. The agents did open the files they
needed from disk:

- On task 2, all nine runs, including every C run, opened the target learning
  and `learnings/README.md` without needing them in the condition text. The
  injected index and glossary did not change the outcome.
- On task 1, C runs opened `CONTEXT.md`, `docs/agents/domain.md`,
  `docs/agents/triage-labels.md` and existing `SKILL.md` files when they chose
  to; the skill descriptions injected in A and B did not change the outcome.
  Two B runs lost one judge point for generated skill bodies that mis-defined
  the audit classes; that is a generation/judging difference, not a measured
  benefit of more repository text, and it is below the pre-registered threshold
  in both directions.
- No run in any condition opened `docs/agents/issue-tracker.md`,
  `docs/wigolo-mcp-map.md`, the ADR, or the root `README.md` as an injected
  file. `docs/agents/issue-tracker.md` and `docs/agents/triage-labels.md` were
  opened on disk once, by C-r2 on task 1. This is evidence that they were not
  needed for these two tasks, not proof that they are useless for the workflows
  they describe.

A file that is present on disk but never opened is evidence that it was not
needed for that task, not proof that it is useless forever. Specific
observations are reported there next to the raw counts.

## 6. Confidence and gaps

- The evaluation used one model and one machine. Three repetitions per cell
  reduce noise but cannot remove model-specific behavior.
- The two tasks exercise skill creation/delivery and a learning repair. They do
  not exercise the issue-tracker, triage, ADR or wigolo mapping docs. A document
  that never appears in these two tasks has no positive evidence here; it also
  has no negative evidence beyond those tasks.
- `teamai doctor` was run locally, not in CI. The CI check is static and
  reproducible; the doctor gap is stated rather than hidden.
- External skill bodies were not edited; their frontmatter and links are checked.

## 7. Reproduce

```bash
python -m pip install pyyaml
python scripts/audit/inventory.py
python scripts/audit/inventory.py --root <main-checkout> --label inventory-before
python scripts/audit/check_docs.py --strict --online
python docs/audit/ablation/harness.py run-all --parallel 3 --timeout 900
python docs/audit/ablation/harness.py reparse
python docs/audit/ablation/harness.py score
python docs/audit/ablation/harness.py judge
python docs/audit/ablation/harness.py summarize
```
