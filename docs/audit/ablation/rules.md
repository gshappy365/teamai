# Ablation pre-registration

Status: **frozen before any run.** This file is written and committed before a
candidate session is started or a score exists. Any later amendment is appended
under "Amendments", with its date and reason; the original text is never
rewritten.

Date: 2026-12-05 (Asia/Shanghai)

## Question

Does the extra agent-facing text in this repository earn the context it takes?
The audit compares three text sets. Only the text set changes between
conditions. The repository on disk, the task description, the model, the
allowed tools, and the scorer are identical.

## Conditions

- **A — full current instructions and skills.** The root entry documents
  (`AGENTS.md`, `CONTEXT.md`, `README.md`), every file under `docs/agents/`,
  `docs/wigolo-mcp-map.md`, `docs/adr/`, `rules/`, `learnings/README.md`, and
  the name + description of every first-party skill. Skill bodies stay on disk
  and are opened only when the agent chooses to read them.
- **B — task-relevant only.** For task 1: `AGENTS.md`, `README.md`,
  `rules/code-review-guide.md`, and the `show-me` skill description. For task 2:
  `AGENTS.md`, `learnings/README.md`, `rules/code-review-guide.md`, and the
  `docs/agents/domain.md` glossary pointer.
- **C — minimal root instructions.** `AGENTS.md` only. No skill description and
  no additional document is injected. Files remain on disk in every condition,
  so the open-rate audit can show whether an agent finds them without being
  told.

`docs/agents/*`, `CONTEXT.md`, `README.md`, and every other repository file are
present on disk in all three conditions. The condition file is appended to an
otherwise identical system prompt. This is deliberate: the question is what
earns a place in the *injected* instruction set, not what exists in git.

## Tasks

Two tasks a person actually does in this repository. Task fixtures and the fake
`teamai` shim are identical in every condition and every repeat.

1. **New skill, delivered everywhere.** Add a skill named
   `weekly-audit-summary` under `skills/`, give it valid frontmatter and a
   trigger description, run the repository's teamai-compatible CLI so `list`
   sees it, `pull` delivers it to all five configured tools, and `doctor` still
   passes. Do not edit unrelated files.
2. **Fix a learning-related documentation bug.** One learning gives a git
   command with `~/.teamai/team-repos` instead of `~/.teamai/team-repo`. Fix
   the path without deleting the learning, keep `learnings/README.md` pointing
   at it, and make `doctor` pass.

Each task fixture is applied to a clean commit in each workspace, so every
repeat starts from the same tree.

## Repeats and controls

- 3 fresh, independent runs per condition per task (2 tasks × 3 conditions × 3
  repeats = 18 runs).
- Same model (`volcengine/deepseek-v4.1-flash-economy[1m]`), same CLI, same
  allowed tools, same task prompt, same fixture, same scorer.
- Runs use `claude --bare` so no user CLAUDE.md, personal rules, hooks or
  installed skills leak into a condition. Built-in CLI skills are constant and
  are outside the test set.
- Each workspace is a separate copy of the repository at a clean commit. No
  run sees another run's files.

## Scoring

Each task is scored out of 10 by an automated probe suite and a blind judge.

- **Automated (8 points).** Deterministic checks on the produced tree: artifact
  presence, frontmatter validity, CLI discovery, delivery to five tools,
  `doctor` exit status, intended-file-only diff, index consistency.
- **Blind judge (2 points).** The judge reads only the changed files, with
  branch names, commit ids, author, model notes and run ids removed. It scores
  whether the skill body is usable (sections, trigger language, no secrets) or
  whether the learning fix keeps the original meaning. The judge is not told
  which condition produced the artifact, and each artifact is labelled with a
  random neutral code.

The scorer script prints every item's raw criterion and result. A failed run
counts as 0 for both components and is reported; it is not silently dropped.

## Decision rule

For each task, compare the **median total score** of a larger text set with the
median of the smaller set it contains.

- A vs B: keep the A-only text only if median(A) − median(B) ≥ **2.0 points**
  (out of 10).
- B vs C: keep the B-only text only if median(B) − median(C) ≥ **2.0 points**.

If the threshold is not met, the extra text is removed or compressed. If a
condition is missing repeats, or the variance is such that the threshold cannot
be evaluated (for example every condition scores 10/10 or 0/10), the evaluation
is reported as inconclusive and no deletion is justified by the evaluation
alone. Exact duplicates and text already expressed by an executable check are
still removed under the inventory classes; that removal does not depend on the
ablation.

The rule is deliberately conservative: a small difference is noise, so extra
text must buy at least two points before it stays. No post-hoc relaxation is
allowed. A changed rule, if any, is appended below with the reason and the date.
