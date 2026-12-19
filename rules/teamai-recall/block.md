## Team Knowledge Recall (teamai)

> **Self-exemption / 自豁免：** If you ARE the `teamai-recall` subagent, do NOT invoke `teamai-recall` again — search directly.

Before code changes, debugging, or design decisions, invoke `teamai-recall` **first and alone** with a concise task summary, unless:
1. User already gave the exact files/context/solution.
2. Answer is directly in the current workspace files.
3. Trivial/local edit (typo, param tweak, formatting).
4. Outside team knowledge coverage.

After recall returns, use Read on returned paths instead of launching duplicate research agents on `.teamai/`, `learnings/`, or `docs/team-codebase/`.
