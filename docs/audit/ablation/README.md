# Ablation harness

This folder contains the pre-registered blind ablation described in
`docs/audit/README.md`.

## Files

- `rules.md` — frozen decision rule; its SHA-256 is recorded in `results.md`.
- `harness.py` — prepares isolated workspaces, runs `claude --bare`, parses
  tool calls, scores artifacts and writes the scorecard.
- `fixtures/bin/teamai` — a small teamai-compatible CLI used by both tasks. It
  implements `list`, `pull`, `doctor` and `skill show` against the current
  workspace and never touches `~/.teamai`.
- `evidence/<run>/result.json` — per-run score and open log. Raw transcripts are
  written there too but are ignored by git because they are large.
- `rescore`, `judge` and `summarize` commands reproduce every number.

## Reproduce

```bash
python -m pip install pyyaml
python docs/audit/ablation/harness.py run-all --parallel 3 --timeout 900
python docs/audit/ablation/harness.py reparse
python docs/audit/ablation/harness.py score
python docs/audit/ablation/harness.py judge
python docs/audit/ablation/harness.py summarize
```

Requirements: a `claude` CLI with `--bare`, `ANTHROPIC_AUTH_TOKEN` or
`ANTHROPIC_API_KEY` in the environment, Python 3.12, and PyYAML. The harness
selects the CLI executable, uses the same model for every run, and passes the
same task prompt and allowed tools to every condition.

## Condition construction

Every condition starts from the same clean commit, then writes an
`instructions.md` file under the workspace's `docs/audit/ablation/` directory and commits it with the fixture. The text
in that file is the only manipulated variable:

- `A`: `AGENTS.md`, `CONTEXT.md`, `README.md`, `rules/code-review-guide.md`,
  every `docs/agents/*.md`, `docs/wigolo-mcp-map.md`, the ADR,
  `learnings/README.md`, and every skill's `name` + `description`.
- `B` (task 1): `AGENTS.md`, `README.md`, `rules/code-review-guide.md` and the
  `show-me` skill description.
- `B` (task 2): `AGENTS.md`, `learnings/README.md`,
  `rules/code-review-guide.md` and `docs/agents/domain.md`.
- `C`: `AGENTS.md` only.

All repository files exist on disk in every condition. The skill bodies are on
disk too; only the always-on descriptions are in the condition file.

## Tasks

The two task prompts are constants in `harness.py`:

1. Add a skill at `skills/<name>/SKILL.md` (the task names it), make `./bin/teamai list` see it,
   `./bin/teamai pull` deliver it to the five tools, and `./bin/teamai doctor`
   pass.
2. Fix the `~/.teamai/team-repos` path in a learning, keep the learning and its
   index entry, and make `./bin/teamai doctor` pass.

## Scoring

- Automated: 8 points per task. Task 1: file (1), frontmatter (2), CLI listing
  (1), five-tool delivery (2), doctor (1), intended-files-only (1). Task 2:
  typo removed (2), correct path present (2), doctor (2), index intact (1),
  intended-file-only (1).
- Blind judge: 2 points per artifact. The judge receives only changed file
  contents plus a diff, labelled with an opaque code derived from the run and
  artifact. It is not told the condition and returns a 0–2 score.
- `summarize` compares medians exactly as `rules.md` requires. A missing repeat
  or a ceiling/floor with no variance is reported as inconclusive rather than
  silently deleted.
