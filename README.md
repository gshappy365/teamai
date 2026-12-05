# teamai

Shared TeamAI resources for the team: agent skills, team knowledge, operating notes, and configuration. This repository is not an application source tree or runtime.

## Repository contents

- `docs/` — agent-facing domain, issue-tracker, and triage guidance, plus audits and ADRs.
- `env/` — team environment-variable declarations; no secrets.
- `learnings/` — accumulated troubleshooting notes, how-to guides, and operational lessons.
- `mcp/` — MCP server configuration.
- `members/` — team member metadata.
- `rules/` — rules injected into every session of the tools that receive them.
- `scripts/` — repository checks (`scripts/audit/check_docs.py`).
- `sessions/` — dated team and member session notes.
- `skills/` — skill instructions and their supporting files.
- `stats/` — member skill-usage and activity statistics.

At the root, `AGENTS.md` provides agent guidance and `teamai.yaml` identifies the team and shared-resource configuration. `docs/agents/triage-labels.json` is the machine-readable label mapping; the Markdown table mirrors it.

## Verification

```bash
python -m pip install pyyaml
python scripts/audit/check_docs.py --strict
```

The same command runs in `.github/workflows/docs-audit.yml`. On a machine where teamai is installed, add `--doctor` to also confirm that resources are still delivered.

## Local AI tools (user scope)

`teamai-cli` merges `toolPaths` per tool with its built-in defaults; the per-machine exclusion mechanism is `disabledAgents` in `~/.teamai/config.yaml`. The rationale is in the comment in `teamai.yaml`.

- **Recommended active agents:** `claude`, `codex`, `pi`, `dsh`, `agy`
- **Excluded agents:** `zcode`, `hermes`, `opencode`, `cursor`

Initialize only the active agents:

```bash
teamai init https://github.com/gshappy365/teamai.git --scope user --agent claude,codex,pi,dsh,agy
teamai pull
teamai doctor
```

On an existing machine where excluded agents were already detected, stop delivery and record them in `disabledAgents`:

```bash
for a in zcode hermes opencode cursor; do
  teamai uninstall --agent "$a"
done
teamai doctor
```
