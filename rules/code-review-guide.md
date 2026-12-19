# Code Review Guide

- **Scope:** list touched files; for shared config (MCP server, hooks, env, `teamai.yaml`), note tool impact — edits propagate on `pull`.
- **Vocabulary:** use `CONTEXT.md` terms; define new ones there first to avoid drift.
- **Minimal diff:** ship only the requested change; split formatting/refactors.
- **Removal:** use `teamai remove` (or `teamai source remove` for Sources) to prevent stale copies.
- **Records:** sync README/docs/Learnings with behavior; record hard-to-reverse decisions in `docs/adr/`.

Run `scripts/check.sh` (and `teamai doctor` after `skills/`, `rules/`, `mcp/`, or `env/` changes); report any skipped check.
