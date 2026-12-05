# 0002: Enforce agent-facing docs with `check_docs`

Status: accepted. Date: 2026-12-05.

## Context

The documentation audit found duplicated learnings, stale tree claims and
commands that only repeated CLI help. Nothing in the repository tested those
claims, so they could drift again after this cleanup. `teamai doctor` validates
the installed resources but needs per-machine credentials, so it cannot be the
only gate in CI.

## Decision

`scripts/audit/check_docs.py` is the repository's static documentation gate.
`.github/workflows/docs-audit.yml` runs it with `--strict --online` on every
push to `main` and every pull request. It enforces skill frontmatter and
directory/name consistency, rule registration, the learnings index, relative
links, repository paths, README coverage, duplicate files and paragraphs, the
triage-label mirror, secret patterns, and the ablation pre-registration hash.

`teamai doctor` stays a local check. Contributors run it after changing
`skills/`, `rules/`, `mcp/` or `env/` because CI cannot reproduce the installed
tools. The audit report records this as the remaining verification gap.

## Consequences

- A prose change that breaks a link, path, index row or frontmatter fails CI.
- An intentional exception belongs in the allowlist constants in the script,
  with a comment explaining why, rather than in a skipped check.
- Deleting a resource uses `teamai remove`; deleting a learning also removes
  its index row in the same change.
- The audit's ablation did not show that more injected text improves task
  scores; it reached the automated ceiling in every condition. The check
  therefore enforces structure and accuracy, not a minimum amount of prose.

Evidence and limits: `docs/audit/README.md`.
