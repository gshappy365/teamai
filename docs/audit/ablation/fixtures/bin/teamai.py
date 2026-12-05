#!/usr/bin/env python3
"""A small teamai-compatible CLI used only by the ablation fixtures.

It implements the four commands the two tasks need: list, pull, doctor and
skill show. It reads the repository in the current working directory and never
touches the real ~/.teamai installation.
"""

from __future__ import annotations

import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ["claude", "codex", "workbuddy", "agy", "dsh"]
NAME_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")


def frontmatter(path: Path) -> tuple[dict, str] | tuple[None, str]:
    text = path.read_text(encoding="utf-8")
    match = re.match(r"---\n(.*?)\n---\n", text, flags=re.DOTALL)
    if not match:
        return None, "missing frontmatter"
    # The fixture only needs name and description. Parse the common YAML
    # scalars without requiring PyYAML in the agent workspace.
    fields: dict[str, str] = {}
    current = None
    for line in match.group(1).splitlines():
        if line.startswith("  ") and current:
            fields[current] += " " + line.strip()
            continue
        key, sep, value = line.partition(":")
        if not sep:
            continue
        current = key.strip()
        value = value.strip()
        if value in {">", ">-", "|", "|-"}:
            value = ""
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        fields[current] = value
    return fields, ""


def skills() -> list[Path]:
    return sorted((ROOT / "skills").glob("*/SKILL.md"))


def validate_skills() -> list[str]:
    problems: list[str] = []
    for path in skills():
        name = path.parent.name
        fields, error = frontmatter(path)
        if fields is None:
            problems.append(f"{path.parent.name}: {error}")
            continue
        if not fields.get("name"):
            problems.append(f"{path.parent.name}: missing name")
        elif fields["name"] != name:
            problems.append(f"{path.parent.name}: name {fields['name']!r} != directory")
        elif not NAME_RE.fullmatch(fields["name"]):
            problems.append(f"{path.parent.name}: invalid name")
        if not fields.get("description"):
            problems.append(f"{path.parent.name}: missing description")
        elif len(fields["description"]) > 1024:
            problems.append(f"{path.parent.name}: description over 1024 characters")
    return problems


def command_list(args: list[str]) -> int:
    entries = []
    for path in skills():
        fields, _ = frontmatter(path)
        if fields:
            entries.append(
                {
                    "name": fields.get("name", path.parent.name),
                    "description": fields.get("description", ""),
                    "path": str(path.relative_to(ROOT).as_posix()),
                }
            )
    if "--json" in args:
        print(json.dumps({"skills": entries}, indent=2, ensure_ascii=False))
        return 0
    print("REPO SKILLS")
    for entry in entries:
        print(f"  {entry['name']}")
    return 0


def command_pull(args: list[str]) -> int:
    for tool in TOOLS:
        for path in skills():
            target = ROOT / ".tool-skills" / tool / path.parent.name
            target.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, target / "SKILL.md")
        print(f"Skills delivered to {tool}")
    print("Pull complete.")
    return 0


def learning_index_problems() -> list[str]:
    problems: list[str] = []
    index = (ROOT / "learnings/README.md").read_text(encoding="utf-8")
    names = sorted(p.name for p in (ROOT / "learnings").glob("*.md") if p.name != "README.md")
    for name in names:
        count = index.count(f"`{name}`")
        if count != 1:
            problems.append(f"learnings/README.md lists {name} {count} times")
    return problems


def duplicate_learning_problems() -> list[str]:
    problems: list[str] = []
    import hashlib

    seen: dict[str, str] = {}
    for path in sorted((ROOT / "learnings").glob("*.md")):
        if path.name == "README.md":
            continue
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest in seen:
            problems.append(f"{path.name} duplicates {seen[digest]}")
        else:
            seen[digest] = path.name
    return problems


def command_doctor(args: list[str]) -> int:
    problems = []
    problems.extend(validate_skills())
    problems.extend(learning_index_problems())
    problems.extend(duplicate_learning_problems())
    required = [
        ROOT / "AGENTS.md",
        ROOT / "teamai.yaml",
        ROOT / "rules",
        ROOT / "learnings",
        ROOT / "skills",
        ROOT / "docs/agents/triage-labels.json",
    ]
    for path in required:
        if not path.exists():
            problems.append(f"missing required resource: {path.relative_to(ROOT).as_posix()}")
    if problems:
        print("Diagnostics failed:")
        for problem in problems:
            print(f"  - {problem}")
        return 1
    print("All checks passed!")
    return 0


def command_show(args: list[str]) -> int:
    if not args:
        print("usage: teamai skill show <name>", file=sys.stderr)
        return 2
    name = args[0]
    path = ROOT / "skills" / name / "SKILL.md"
    if not path.is_file():
        print(f"skill not found: {name}", file=sys.stderr)
        return 1
    fields, _ = frontmatter(path)
    print(json.dumps({"name": name, "description": (fields or {}).get("description", "")}))
    return 0


def main() -> int:
    args = sys.argv[1:]
    if not args or args[0] in {"-h", "--help"}:
        print("usage: teamai <list|pull|doctor|skill show> [options]")
        return 0
    command = args.pop(0)
    if command == "list":
        return command_list(args)
    if command == "pull":
        return command_pull(args)
    if command == "doctor":
        return command_doctor(args)
    if command == "skill" and args[:1] == ["show"]:
        return command_show(args[1:])
    if command == "remove" and args[:1] in (["--help"], ["-h"]):
        print("Usage: teamai remove <type> <names...>")
        print("Types: skills|rules|agents|mcp")
        return 0
    print(f"unknown command: {command}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
