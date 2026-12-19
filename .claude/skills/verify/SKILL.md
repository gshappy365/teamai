---
name: verify
description: Verify changes in this Team repo from a fresh clone or cloud session using scripts/check.sh, a deliberate failure test, and teamai doctor.
---

# Verify

Run these checks after editing this Team repo. Everything must work from a fresh clone with no screen, no secrets, and test data only.

## 1. Install the only static-check dependency

```bash
python -m pip install pyyaml
```

## 2. Run the unified repository check

```bash
bash scripts/check.sh
```

In CI or when `gh` is authenticated against `gshappy365/teamai`, include GitHub label verification:

```bash
bash scripts/check.sh --online
```

Confirm every check prints `[PASS]` (including `context-budget` with no grandfathered exemptions) and exit status is `0`.

## 3. Confirm a failure is actually caught

Run the Stop hook against a temporary failing script (never break committed files), and remove the temp directory afterward:

```bash
TMP=$(mktemp -d) && mkdir -p "$TMP/scripts" "$TMP/.claude/hooks"
cp .claude/hooks/on-stop.sh "$TMP/.claude/hooks/on-stop.sh"
printf '#!/usr/bin/env bash\necho "intentional failure" >&2\nexit 1\n' > "$TMP/scripts/check.sh"
rm -f /tmp/check.tries /tmp/check.log
CLAUDE_CODE_REMOTE=true CLAUDE_PROJECT_DIR="$TMP" bash "$TMP/.claude/hooks/on-stop.sh"
echo "exit=$?"   # expect exit=2 and "Checks failed" on stdout
rm -rf "$TMP" /tmp/check.tries /tmp/check.log
```

## 4. Verify cross-tool delivery (when local teamai is installed)

After changing `skills/`, `rules/`, `mcp/`, `env/`, or `teamai.yaml`:

```bash
teamai pull --force
teamai doctor
```

Report exact command output and exit codes. If a check cannot run in this environment (for example, `teamai` is absent in a cloud session or `gh` is unauthenticated), state that gap explicitly instead of skipping silently.
