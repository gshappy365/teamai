#!/usr/bin/env python3
"""Build the audit inventory and a statement-level A/B/C ledger.

A = already expressed by an executable artifact (code, CLI help, schema, test,
    or an exact duplicate) and can be deleted.
B = enforceable by a landed check; the check is named in the note.
C = judgment that no check in this repository can settle; keep it short.

Statement units are headings-free paragraphs, bullet items, table rows and
sentences. Fenced code blocks are examples, not statements, and are excluded.
"""

from __future__ import annotations

import csv
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs/audit"

LOADERS = {
    "AGENTS.md": "Repo-scoped agent instructions; read automatically by tools that use AGENTS.md when the working directory is this repo.",
    "CONTEXT.md": "Glossary; read when docs/agents/domain.md is followed. Never injected automatically.",
    "README.md": "Human and on-demand agent reading; not injected.",
    "rules": "teamai pull injects every rules/*.md into each session of claude, codex, dsh, workbuddy and agy (rules are always-on).",
    "docs": "teamai pull mirrors docs to ~/.teamai/docs; agents read them on demand through pointers or search. Not injected.",
    "learnings": "Indexed by teamai recall; only retrieved snippets enter context. Never injected wholesale.",
    "skills": "SKILL.md frontmatter name+description enters the skill listing; the body and supporting files are read only when the skill is invoked.",
}

SKILL_DIRS = {
    "show-me": ("team", "included"),
    "answer-me-with-html": ("team", "included"),
    "last30days": ("external (MIT, homepage mvanhorn/last30days-skill)", "frontmatter and links only"),
    "serenity-skill": ("external (MIT, author muxu)", "frontmatter and links only"),
    "socratic-tutor": ("external (MIT, Jane Street agent_skills)", "frontmatter and links only"),
}


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def frontmatter(path: Path) -> dict:
    text = read(path)
    match = re.match(r"---\n(.*?)\n---\n", text, flags=re.DOTALL)
    if not match:
        return {}
    try:
        import yaml

        data = yaml.safe_load(match.group(1))
        return data if isinstance(data, dict) else {}
    except Exception:  # noqa: BLE001 - inventory is best effort
        return {}


def files() -> list[dict]:
    entries: list[dict] = []
    for name in ("AGENTS.md", "CONTEXT.md", "README.md"):
        path = ROOT / name
        entries.append(
            {
                "path": name,
                "kind": "entry",
                "bytes": path.stat().st_size,
                "loader": LOADERS[name],
                "provenance": "team",
                "audit": "full",
            }
        )
    for path in sorted((ROOT / "rules").glob("*.md")):
        entries.append(
            {
                "path": path.relative_to(ROOT).as_posix(),
                "kind": "rule",
                "bytes": path.stat().st_size,
                "loader": LOADERS["rules"],
                "provenance": "team",
                "audit": "full",
            }
        )
    for path in sorted((ROOT / "docs").rglob("*.md")):
        if "docs/audit" in path.as_posix():
            continue
        entries.append(
            {
                "path": path.relative_to(ROOT).as_posix(),
                "kind": "doc",
                "bytes": path.stat().st_size,
                "loader": LOADERS["docs"],
                "provenance": "team",
                "audit": "full",
            }
        )
    for path in sorted((ROOT / "learnings").glob("*.md")):
        entries.append(
            {
                "path": path.relative_to(ROOT).as_posix(),
                "kind": "learning-index" if path.name == "README.md" else "learning",
                "bytes": path.stat().st_size,
                "loader": LOADERS["learnings"],
                "provenance": "team",
                "audit": "full",
            }
        )
    for skill_dir in sorted((ROOT / "skills").glob("*")):
        skill_md = skill_dir / "SKILL.md"
        if not skill_md.is_file():
            continue
        provenance, audit = SKILL_DIRS.get(skill_dir.name, ("unknown", "frontmatter only"))
        support_bytes = sum(
            child.stat().st_size
            for child in skill_dir.rglob("*")
            if child.is_file() and child != skill_md
        )
        data = frontmatter(skill_md)
        description = " ".join(str(data.get("description", "")).split())
        entries.append(
            {
                "path": skill_md.relative_to(ROOT).as_posix(),
                "kind": "skill",
                "bytes": skill_md.stat().st_size,
                "support_bytes": support_bytes,
                "description_bytes": len(description.encode("utf-8")),
                "loader": LOADERS["skills"],
                "provenance": provenance,
                "audit": audit,
            }
        )
    return entries


def strip_frontmatter(text: str) -> str:
    return re.sub(r"^---\n.*?\n---\n", "", text, flags=re.DOTALL)


def strip_fences(text: str) -> str:
    return re.sub(r"```.*?```", "", text, flags=re.DOTALL)


def units(path: Path) -> list[tuple[int, str]]:
    text = strip_fences(strip_frontmatter(read(path)))
    result: list[tuple[int, str]] = []
    for line_no, line in enumerate(text.splitlines(), 1):
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or stripped.startswith("<!--"):
            continue
        if stripped.startswith("|") and not set(stripped) <= set("|-: "):
            result.append((line_no, stripped))
            continue
        if re.match(r"^(?:- |\* |\d+\. )", stripped):
            result.append((line_no, stripped))
            continue
        for sentence in re.split(r"(?<=[。！？.!?])\s+", stripped):
            sentence = sentence.strip()
            if sentence:
                result.append((line_no, sentence))
    return result


GENERIC_CLI = re.compile(
    r"^(?:gh |git |teamai |systemctl |npm |npx |python |pip |curl |wsl |tar |node )"
)
B_PATTERNS = [
    (re.compile(r"SKILL\.md.*frontmatter.*(?:name|description)"), "skill frontmatter checker"),
    (re.compile(r"sharing\.rules\.enforced"), "rules registration checker"),
    (re.compile(r"triage-labels"), "triage label checker"),
    (re.compile(r"placeholder|Repository contents"), "README tree checker"),
    (re.compile(r"no credentials|no secrets|不能放 secrets|不要.*凭证|不.*记录.*API Key", re.I), "secret scanner"),
    (re.compile(r"check_docs|scripts/audit/"), "documentation check script"),
]
A_PATTERNS = [
    (re.compile(r"^gh (issue|pr|api) "), "gh CLI help expresses the syntax"),
    (re.compile(r"\*\*(?:Create|Read|List|Comment|Apply|Close|Map|Child ticket|Blocking|Frontier|Claim|Resolve)[^*]*\*\*.*`gh "), "gh CLI help expresses the syntax"),
    (re.compile(r"^git -C |^git push|^git status|^git log"), "git CLI help expresses the syntax"),
    (re.compile(r"Junction|hooks/hooks\.yaml|culture\.md"), "contradicted by the current repository tree"),
]


def classify(path: str, unit: str, duplicates: dict[str, str]) -> tuple[str, str]:
    normalized = re.sub(r"\s+", " ", unit).strip()
    if len(normalized) >= 40 and normalized in duplicates and duplicates[normalized] != path:
        return "A", f"duplicate of text in {duplicates[normalized]}"
    for pattern, reason in A_PATTERNS:
        if pattern.search(normalized):
            return "A", reason
    if path in {"AGENTS.md", "CONTEXT.md"} or path.startswith("docs/adr/"):
        return "C", "navigation or historical context; the check is not triggered by this sentence"
    if path.startswith("learnings/") and path != "learnings/README.md":
        return "C", "retrieval-only learning; no always-on check enforces this claim"
    if path == "learnings/README.md" and normalized.startswith("| `") and ".md" in normalized:
        return "B", "learnings index checker"
    for pattern, reason in B_PATTERNS:
        if pattern.search(normalized):
            return "B", reason
    if GENERIC_CLI.search(normalized):
        return "A", "CLI help expresses the syntax; no repo-specific fact added"
    return "C", "judgment, history, trigger or trade-off; no check can settle it"


def duplicate_map() -> dict[str, str]:
    seen: dict[str, str] = {}
    for entry in files():
        path = ROOT / entry["path"]
        if entry["kind"] == "skill" and entry["audit"] != "full":
            continue
        for _, unit in units(path):
            key = re.sub(r"\s+", " ", unit).strip()
            if len(key) >= 40 and key not in seen:
                seen[key] = entry["path"]
    return seen


def main() -> None:
    global ROOT, OUT
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=str(ROOT), help="repository root to inventory")
    parser.add_argument("--out", default=str(OUT), help="output directory")
    parser.add_argument("--label", default="inventory", help="output file stem")
    args = parser.parse_args()
    ROOT = Path(args.root).resolve()
    OUT = Path(args.out).resolve()
    OUT.mkdir(parents=True, exist_ok=True)
    entries = files()
    duplicates = duplicate_map()
    statements: list[dict] = []
    for entry in entries:
        if entry["audit"] != "full":
            continue
        path = ROOT / entry["path"]
        for line_no, unit in units(path):
            klass, reason = classify(entry["path"], unit, duplicates)
            statements.append(
                {
                    "file": entry["path"],
                    "kind": entry["kind"],
                    "line": line_no,
                    "class": klass,
                    "reason": reason,
                    "statement": unit,
                }
            )
    by_file: dict[str, dict[str, int]] = {}
    for row in statements:
        counts = by_file.setdefault(row["file"], {"A": 0, "B": 0, "C": 0})
        counts[row["class"]] += 1
    for entry in entries:
        counts = by_file.get(entry["path"], {"A": 0, "B": 0, "C": 0})
        entry.update({"classes": counts, "statements": sum(counts.values())})
    summary = {
        "generated_from_commit": "HEAD (see docs/audit/README.md)",
        "scope": {
            "files": len(entries),
            "bytes": sum(entry["bytes"] for entry in entries),
            "statement_units": len(statements),
            "A": sum(1 for row in statements if row["class"] == "A"),
            "B": sum(1 for row in statements if row["class"] == "B"),
            "C": sum(1 for row in statements if row["class"] == "C"),
            "always_on_bytes": sum(
                entry["bytes"]
                for entry in entries
                if entry["kind"] == "rule"
            )
            + sum(
                entry.get("description_bytes", 0)
                for entry in entries
                if entry["kind"] == "skill"
            ),
            "excluded": [
                "skills/last30days body (external MIT skill; frontmatter and links only)",
                "skills/serenity-skill body (external MIT skill; frontmatter and links only)",
                "skills/*/assets, scripts and references (on-demand skill support files)",
                "sessions/, stats/, members/ and teamai.yaml (metadata/configuration, not agent prose)",
                "docs/audit/ itself (the audit artifacts, not audited input)",
            ],
        },
        "files": entries,
    }
    (OUT / f"{args.label}.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    with (OUT / f"{args.label}-statements.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle, fieldnames=["file", "kind", "line", "class", "reason", "statement"]
        )
        writer.writeheader()
        writer.writerows(statements)
    print(json.dumps(summary["scope"], indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
