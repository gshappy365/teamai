# Code Review Guide

Before every change to code, configuration, or this repository's resources (including AI-generated changes), and when reviewing someone else's change:

- **Scope:** name the modules, tools, and files the change touches. For shared configuration (MCP, hooks, env, `teamai.yaml`), say how installed tools are affected.
- **Vocabulary:** use the canonical terms in `CONTEXT.md`; add a new term to the glossary before using it.
- **Safety:** no credentials in files or configuration; do not overwrite unrelated user configuration.
- **Verification:** run `python scripts/audit/check_docs.py --strict`. After changing `skills/`, `rules/`, `mcp/` or `env/`, also run `teamai doctor`. If a check cannot run, state the gap.
- **Documentation:** keep README, docs, and learnings in step with behavior changes; record hard-to-reverse decisions in `docs/adr/`.
- **Minimal diff:** submit only the requested change; keep formatting and refactors separate.
- **Removal:** remove resources with `teamai remove` so no orphan references remain.
