# Review instructions

Failure in this Team repo means leaking credentials, inflating always-on context (Rules + Skill descriptions) without a reason, or breaking `teamai doctor` delivery across installed tools. Those are always Important.

- Every claim about behavior or regression needs a file and line as evidence.
- If a problem reflects a pattern across multiple Skills or Rules, call out all occurrences.
- When `teamai.yaml`, `rules/`, or `scripts/audit/check_docs.py` changes, check cross-tool delivery impact and whether any check was weakened.
- Skip lockfiles, generated artifacts (`docs/audit/inventory*.csv`, `docs/audit/inventory*.json`), and anything `scripts/check.sh` already enforces.
- Style and naming are a Nit. Report five of those at most.
