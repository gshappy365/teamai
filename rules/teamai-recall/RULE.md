# Team Knowledge Recall (teamai)

> **Self-exemption / 自豁免：** If you ARE the `teamai-recall` subagent, do NOT invoke `teamai-recall` again — perform the knowledge search directly.

Use the `teamai-recall` subagent (per the recall block) or run:

```bash
teamai recall "<中文关键词> <english keywords>"
```

Use bilingual keywords; keep identifiers, product names, error codes, versions, and paths untranslated.

- `Nothing was searched:`: project teamai config cannot be read — report verbatim; do not claim the team has no knowledge or move files / run `teamai init` without consent.
- `Recall skips the older index`: that scope was not searched — relay the warning instead of assuming no knowledge exists there.
