# Triage Labels

Machine-readable source: `docs/agents/triage-labels.json`. This table mirrors it; `scripts/audit/check_docs.py` fails if the two drift.

Every triaged issue has exactly one category label and one state label.

| Role | Label | Meaning |
| --- | --- | --- |
| `bug` | `bug` | Something is broken or not working. |
| `enhancement` | `enhancement` | A new feature or improvement. |
| `needs-triage` | `needs-triage` | A maintainer needs to evaluate this issue. |
| `needs-info` | `needs-info` | Waiting on the reporter to provide more information. |
| `ready-for-agent` | `ready-for-agent` | Fully specified and ready for an agent. |
| `ready-for-human` | `ready-for-human` | Requires human implementation. |
| `wontfix` | `wontfix` | Will not be actioned. |

When a skill mentions a role, use the label string in the table. If the tracker vocabulary changes, update the JSON first, then the table.
