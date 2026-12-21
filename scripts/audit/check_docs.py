#!/usr/bin/env python3
"""Static checks for the agent-facing text in this team repository.

These checks replace statements that used to rely on the reader remembering a
convention: skill frontmatter shape, rule registration, documentation indexes,
internal links and repository paths, duplicate copies, and accidental secrets.

Run locally:
    python -m pip install pyyaml
    python scripts/audit/check_docs.py --strict

Optional checks:
    --online   also compare docs/agents/triage-labels.json with the GitHub labels
    --doctor   also run `teamai doctor` (needs a machine with teamai installed)

Exit status is 0 when every check passes, 1 otherwise.  Failures name the file
and line so a contributor can fix the text or the configuration.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

try:
    import yaml
except ImportError:  # pragma: no cover - exercised only by the error path
    yaml = None


ROOT = Path(__file__).resolve().parents[2]
SKILL_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")
TOP_LEVEL_DIRS = {
    "docs",
    "env",
    "learnings",
    "mcp",
    "members",
    "rules",
    "scripts",
    "sessions",
    "skills",
    "stats",
}
FIRST_PARTY_MARKDOWN = [
    "AGENTS.md",
    "CONTEXT.md",
    "README.md",
]
# Skills owned by this repository. External skills are checked for frontmatter
# and links, but their prose is not audited or edited here.
TEAM_SKILLS = {"show-me", "answer-me-with-html"}
EXTERNAL_SKILLS = {"last30days", "serenity-skill", "socratic-tutor"}
# Context budget guardrails (always-on bytes injected into every session).
# Every skill must stay within SKILL_DESC_BUDGET_CHARS (no grandfathered exemptions).
SKILL_DESC_BUDGET_CHARS = 400
SKILL_DESC_GRANDFATHERED: dict[str, int] = {}
# 3450 left 134 bytes of headroom; socratic-tutor's upstream description is 341 bytes.
ALWAYS_ON_BYTES_BUDGET = 3800
# Paths that live outside this repository, or that are deliberately examples.
PATH_ALLOWLIST_PREFIXES = (
    "~",
    "src/",
    ".claude/",
    ".codex/",
    ".cursor/",
    ".teamai/",
    ".agents/",
    ".gemini/",
    ".dsh/",
)
PATH_ALLOWLIST_EXACT = {
    "CONTEXT-MAP.md",
    "docs/agents/triage-labels.json",
}
# The vendored skills are delivered from external sources; their skill names
# are not expected to exist under skills/ in this checkout.
PATH_ALLOWLIST_PATTERNS = (
    re.compile(r"^skills/wigolo(?:-[a-z-]+)?(?:-\*)?$"),
    re.compile(r"^docs/adr/NNNN-[A-Za-z0-9-]+\.md$"),
)
SECRET_PATTERNS = [
    ("private key", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),
    ("GitHub token", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}\b")),
    ("GitHub fine-grained token", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b")),
    ("Slack token", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}\b")),
    ("AWS access key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("Anthropic API key", re.compile(r"\bsk-ant-[A-Za-z0-9_-]{20,}\b")),
    ("OpenAI-style key", re.compile(r"\bsk-[A-Za-z0-9]{32,}\b")),
    ("assigned token", re.compile(
        r"(?:ANTHROPIC_AUTH_TOKEN|ANTHROPIC_API_KEY|OPENAI_API_KEY|GITHUB_TOKEN)"
        r"\s*[=:]\s*[^$<\s\"']{12,}"
    )),
]


@dataclass
class CheckResult:
    name: str
    ok: bool
    details: list[str] = field(default_factory=list)

    def fail(self, message: str) -> None:
        self.ok = False
        self.details.append(message)


def rel(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


def read(path: str | Path) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


def markdown_files(include_external_skills: bool = True) -> list[Path]:
    files = [ROOT / name for name in FIRST_PARTY_MARKDOWN]
    for base in ("docs", "rules", "learnings"):
        files.extend(sorted((ROOT / base).rglob("*.md")))
    for skill_dir in sorted((ROOT / "skills").glob("*")):
        if (skill_dir / "SKILL.md").is_file():
            if include_external_skills or skill_dir.name in TEAM_SKILLS:
                files.append(skill_dir / "SKILL.md")
    return sorted({p for p in files if p.is_file()})


def strip_fenced_code(text: str) -> str:
    return re.sub(r"```.*?```", "", text, flags=re.DOTALL)


def bullet_dirs_in_readme() -> dict[str, str]:
    text = read("README.md")
    result: dict[str, str] = {}
    for line in text.splitlines():
        match = re.match(r"- `([^`]+)/` — (.*)", line.strip())
        if match:
            result[match.group(1)] = match.group(2)
    return result


def check_skills() -> CheckResult:
    result = CheckResult("skills", True)
    if yaml is None:
        result.fail("PyYAML is missing: python -m pip install pyyaml")
        return result
    seen_names: dict[str, str] = {}
    for skill_md in sorted((ROOT / "skills").glob("*/SKILL.md")):
        name = skill_md.parent.name
        text = skill_md.read_text(encoding="utf-8")
        match = re.match(r"---\n(.*?)\n---\n", text, flags=re.DOTALL)
        if not match:
            result.fail(f"{rel(skill_md)}: missing YAML frontmatter")
            continue
        try:
            frontmatter = yaml.safe_load(match.group(1))
        except yaml.YAMLError as exc:
            result.fail(f"{rel(skill_md)}: frontmatter does not parse: {exc}")
            continue
        if not isinstance(frontmatter, dict):
            result.fail(f"{rel(skill_md)}: frontmatter must be a mapping")
            continue
        front_name = frontmatter.get("name")
        description = frontmatter.get("description")
        if not isinstance(front_name, str) or not front_name.strip():
            result.fail(f"{rel(skill_md)}: missing required field name")
        elif front_name != name:
            result.fail(
                f"{rel(skill_md)}: name {front_name!r} does not match directory {name!r}"
            )
        elif not SKILL_NAME_RE.fullmatch(front_name):
            result.fail(
                f"{rel(skill_md)}: name must be lowercase letters, digits and hyphens (max 64)"
            )
        else:
            if front_name in seen_names:
                result.fail(
                    f"{rel(skill_md)}: duplicate skill name also used by {seen_names[front_name]}"
                )
            seen_names[front_name] = rel(skill_md)
        if not isinstance(description, str) or not description.strip():
            result.fail(f"{rel(skill_md)}: missing required field description")
        elif len(description.strip()) > 1024:
            result.fail(
                f"{rel(skill_md)}: description is {len(description.strip())} characters; "
                "the skill listing limit is 1024"
            )
        hint = frontmatter.get("argument-hint")
        if hint is not None and not isinstance(hint, str):
            result.fail(f"{rel(skill_md)}: argument-hint must be a string")
    return result


def check_skill_dirs() -> CheckResult:
    result = CheckResult("skill-directories", True)
    for skill_dir in sorted((ROOT / "skills").glob("*")):
        if skill_dir.is_dir() and not (skill_dir / "SKILL.md").is_file():
            result.fail(f"{rel(skill_dir)}: skill directory has no SKILL.md")
    return result


def load_teamai_config() -> dict:
    if yaml is None:
        return {}
    return yaml.safe_load(read("teamai.yaml")) or {}


def check_rules() -> CheckResult:
    result = CheckResult("rules", True)
    rule_files = sorted((ROOT / "rules").glob("*.md"))
    enforced = (load_teamai_config().get("sharing", {}).get("rules", {}) or {}).get(
        "enforced", []
    )
    if not isinstance(enforced, list):
        result.fail("teamai.yaml: sharing.rules.enforced must be a list")
        return result
    for rule in rule_files:
        if rule.stem not in enforced:
            result.fail(
                f"{rel(rule)}: not listed in teamai.yaml sharing.rules.enforced, "
                "so no tool receives it"
            )
    for name in enforced:
        path = ROOT / "rules" / f"{name}.md"
        if not path.is_file():
            result.fail(
                f"teamai.yaml: enforced rule {name!r} has no file rules/{name}.md"
            )
    return result


def check_learnings_index() -> CheckResult:
    result = CheckResult("learnings-index", True)
    index = read("learnings/README.md")
    learnings = sorted(p.name for p in (ROOT / "learnings").glob("*.md") if p.name != "README.md")
    linked = re.findall(r"`([^`]+\.md)`", index)
    linked_learnings = [name for name in linked if (ROOT / "learnings" / name).is_file()]
    for name in learnings:
        count = index.count(f"`{name}`")
        if count != 1:
            result.fail(
                f"learnings/README.md: {name} is listed {count} times; expected exactly once"
            )
    for name in linked_learnings:
        if name not in learnings:
            result.fail(f"learnings/README.md: links to missing file {name}")
    return result


def check_markdown_links() -> CheckResult:
    result = CheckResult("markdown-links", True)
    link_re = re.compile(r"(?<!!)\[[^\]]+\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
    for path in markdown_files(include_external_skills=False):
        text = strip_fenced_code(path.read_text(encoding="utf-8"))
        for line_no, line in enumerate(text.splitlines(), 1):
            for target in link_re.findall(line):
                if target.startswith(("http://", "https://", "mailto:", "#")):
                    continue
                # Illustrative placeholders in upstream-maintained skill text.
                if target == "url" or target.startswith("file:///") or "<" in target or ">" in target:
                    continue
                clean = target.split("#", 1)[0]
                if not clean:
                    continue
                if clean.startswith("~") or "${" in clean:
                    continue
                resolved = (path.parent / clean).resolve()
                try:
                    resolved.relative_to(ROOT)
                except ValueError:
                    result.fail(
                        f"{rel(path)}:{line_no}: link points outside the repository: {target}"
                    )
                    continue
                if not resolved.exists():
                    result.fail(
                        f"{rel(path)}:{line_no}: link target does not exist: {target}"
                    )
    return result


def referenced_paths(text: str) -> Iterable[tuple[int, str]]:
    """Yield repository-relative paths written as inline code.

    Only tokens that name a tracked top-level directory are checked.  Bare
    filenames and paths for other tools (hooks/, src/, ~/.claude/, ...) are
    conventions outside this repository and are intentionally ignored.
    """
    for line_no, line in enumerate(strip_fenced_code(text).splitlines(), 1):
        for token in re.findall(r"`([^`\n]+)`", line):
            token = token.strip()
            if not token or any(char in token for char in (" ", "<", ">", "$", "{", "}")):
                continue
            if token.startswith(("http://", "https://", "~", "/")):
                continue
            if token.startswith(PATH_ALLOWLIST_PREFIXES):
                continue
            if token in PATH_ALLOWLIST_EXACT:
                continue
            if any(pattern.fullmatch(token) for pattern in PATH_ALLOWLIST_PATTERNS):
                continue
            first = token.split("/", 1)[0]
            if "/" not in token or first not in TOP_LEVEL_DIRS:
                continue
            if not re.match(r"^[A-Za-z0-9_.-]+(/[A-Za-z0-9_.*-]+)*$", token):
                continue
            yield line_no, token


def check_referenced_paths() -> CheckResult:
    result = CheckResult("referenced-paths", True)
    for path in markdown_files(include_external_skills=False):
        for line_no, token in referenced_paths(path.read_text(encoding="utf-8")):
            if "*" in token:
                if not list(ROOT.glob(token)):
                    result.fail(f"{rel(path)}:{line_no}: glob matches nothing: {token}")
                continue
            candidates = [ROOT / token, path.parent / token]
            if not any(candidate.exists() for candidate in candidates):
                result.fail(f"{rel(path)}:{line_no}: referenced path does not exist: {token}")
    return result


def check_readme_tree() -> CheckResult:
    result = CheckResult("readme-tree", True)
    listed = bullet_dirs_in_readme()
    present = {
        p.name
        for p in ROOT.iterdir()
        if p.is_dir() and p.name not in {".git"} and any(p.iterdir())
    }
    # docs/audit and docs/adr make docs non-empty; the README must describe
    # every top-level shared-resource directory that carries tracked content.
    for name in sorted(present & TOP_LEVEL_DIRS):
        if name not in listed:
            result.fail(f"README.md: top-level directory {name}/ is not described")
    for name, description in listed.items():
        path = ROOT / name
        if not path.is_dir():
            result.fail(f"README.md: describes missing directory {name}/")
            continue
        if "placeholder" in description.lower():
            non_placeholder = [
                child
                for child in path.iterdir()
                if child.name != ".gitkeep" and child.is_file()
            ]
            if non_placeholder:
                result.fail(
                    f"README.md: {name}/ is called a placeholder but contains "
                    f"{', '.join(child.name for child in non_placeholder)}"
                )
    return result


def check_duplicate_files() -> CheckResult:
    result = CheckResult("duplicate-files", True)
    hashes: dict[str, str] = {}
    for path in markdown_files():
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest in hashes:
            result.fail(f"{rel(path)} is byte-for-byte identical to {hashes[digest]}")
        else:
            hashes[digest] = rel(path)
    return result


def check_duplicate_paragraphs() -> CheckResult:
    result = CheckResult("duplicate-paragraphs", True)
    blocks: dict[str, str] = {}
    for path in markdown_files():
        text = strip_fenced_code(path.read_text(encoding="utf-8"))
        text = re.sub(r"^---\n.*?\n---\n", "", text, flags=re.DOTALL)
        for block in re.split(r"\n\s*\n", text):
            normalized = re.sub(r"\s+", " ", block).strip()
            # Short clauses repeat naturally across checklists.
            if len(normalized) < 120 or normalized.startswith("#"):
                continue
            if normalized in blocks:
                result.fail(
                    f"{rel(path)} repeats a {len(normalized)}-character paragraph "
                    f"already in {blocks[normalized]}"
                )
            else:
                blocks[normalized] = rel(path)
    return result


def check_triage_labels() -> CheckResult:
    result = CheckResult("triage-labels", True)
    source = ROOT / "docs/agents/triage-labels.json"
    if not source.is_file():
        result.fail("docs/agents/triage-labels.json is missing")
        return result
    try:
        data = json.loads(source.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        result.fail(f"docs/agents/triage-labels.json does not parse: {exc}")
        return result
    categories = data.get("categories", [])
    states = data.get("states", [])
    if len(categories) != 2:
        result.fail("triage-labels.json: expected exactly two category labels")
    if len(states) != 5:
        result.fail("triage-labels.json: expected exactly five state labels")
    doc = read("docs/agents/triage-labels.md")
    for entry in categories + states:
        role, label = entry.get("role"), entry.get("label")
        if not role or not label:
            result.fail("triage-labels.json: every entry needs role and label")
            continue
        if f"`{role}`" not in doc or f"`{label}`" not in doc:
            result.fail(
                f"docs/agents/triage-labels.md does not mention role {role!r} and label {label!r}"
            )
    return result


def check_secrets() -> CheckResult:
    result = CheckResult("secrets", True)
    for path in markdown_files():
        text = path.read_text(encoding="utf-8")
        for line_no, line in enumerate(text.splitlines(), 1):
            for label, pattern in SECRET_PATTERNS:
                if pattern.search(line):
                    result.fail(f"{rel(path)}:{line_no}: possible {label}")
    return result


def check_ablation_preregistration() -> CheckResult:
    result = CheckResult("ablation-preregistration", True)
    rules = ROOT / "docs/audit/ablation/rules.md"
    results = ROOT / "docs/audit/ablation/results.md"
    if not rules.is_file():
        result.fail("docs/audit/ablation/rules.md is missing")
        return result
    # Normalize CRLF so Windows checkouts match the LF hash recorded in CI.
    frozen_hash = hashlib.sha256(
        rules.read_bytes().replace(b"\r\n", b"\n")
    ).hexdigest()
    if results.is_file():
        text = results.read_text(encoding="utf-8")
        if frozen_hash not in text:
            result.fail(
                "docs/audit/ablation/results.md does not record the current rules.md "
                f"hash ({frozen_hash}); results must be judged against the pre-registered rules"
            )
    return result


def check_context_budget() -> CheckResult:
    result = CheckResult("context-budget", True)
    if yaml is None:
        result.fail("PyYAML is missing: python -m pip install pyyaml")
        return result

    rule_bytes = 0
    for rule_md in sorted((ROOT / "rules").rglob("*.md")):
        rule_bytes += len(rule_md.read_text(encoding="utf-8").encode("utf-8"))

    desc_bytes = 0
    for skill_md in sorted((ROOT / "skills").glob("*/SKILL.md")):
        name = skill_md.parent.name
        text = skill_md.read_text(encoding="utf-8")
        match = re.match(r"---\n(.*?)\n---\n", text, flags=re.DOTALL)
        if not match:
            continue
        try:
            frontmatter = yaml.safe_load(match.group(1))
        except yaml.YAMLError:
            continue
        if not isinstance(frontmatter, dict):
            continue
        description = frontmatter.get("description")
        if not isinstance(description, str):
            continue
        desc = description.strip()
        desc_bytes += len(desc.encode("utf-8"))
        ceiling = SKILL_DESC_GRANDFATHERED.get(name, SKILL_DESC_BUDGET_CHARS)
        if len(desc) > ceiling:
            kind = "grandfathered ceiling" if name in SKILL_DESC_GRANDFATHERED else "budget"
            result.fail(
                f"{rel(skill_md)}: description is {len(desc)} characters "
                f"(exceeds {kind} of {ceiling})"
            )

    total_bytes = rule_bytes + desc_bytes
    if total_bytes > ALWAYS_ON_BYTES_BUDGET:
        result.fail(
            f"always-on context is {total_bytes} bytes "
            f"(rules={rule_bytes}, skill descriptions={desc_bytes}); "
            f"exceeds budget of {ALWAYS_ON_BYTES_BUDGET} bytes"
        )
    return result


def run_online_label_check(result: CheckResult) -> None:
    try:
        completed = subprocess.run(
            ["gh", "label", "list", "--json", "name", "--limit", "200"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
    except FileNotFoundError:
        result.fail("--online: gh CLI is not installed")
        return
    if completed.returncode != 0:
        result.fail(f"--online: gh label list failed: {completed.stderr.strip()}")
        return
    labels = {entry["name"] for entry in json.loads(completed.stdout)}
    data = json.loads((ROOT / "docs/agents/triage-labels.json").read_text(encoding="utf-8"))
    for entry in data.get("categories", []) + data.get("states", []):
        if entry["label"] not in labels:
            result.fail(f"--online: GitHub label {entry['label']!r} does not exist")


def run_doctor_check(result: CheckResult) -> None:
    try:
        completed = subprocess.run(
            ["teamai", "doctor"], cwd=ROOT, capture_output=True, text=True, check=False
        )
    except FileNotFoundError:
        result.fail("--doctor: teamai CLI is not installed")
        return
    if completed.returncode != 0 or "All checks passed" not in completed.stdout:
        result.fail("--doctor: teamai doctor did not report that all checks passed")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--strict", action="store_true", help="fail on every check")
    parser.add_argument("--json", action="store_true", help="print a JSON report")
    parser.add_argument("--online", action="store_true", help="also check GitHub labels")
    parser.add_argument("--doctor", action="store_true", help="also run teamai doctor")
    args = parser.parse_args()

    checks = [
        check_skills(),
        check_skill_dirs(),
        check_rules(),
        check_learnings_index(),
        check_markdown_links(),
        check_referenced_paths(),
        check_readme_tree(),
        check_duplicate_files(),
        check_duplicate_paragraphs(),
        check_triage_labels(),
        check_secrets(),
        check_context_budget(),
        check_ablation_preregistration(),
    ]
    if args.online:
        online = CheckResult("github-labels", True)
        run_online_label_check(online)
        checks.append(online)
    if args.doctor:
        doctor = CheckResult("teamai-doctor", True)
        run_doctor_check(doctor)
        checks.append(doctor)

    failed = [check for check in checks if not check.ok]
    if args.json:
        print(
            json.dumps(
                {
                    "ok": not failed,
                    "checks": [
                        {"name": c.name, "ok": c.ok, "details": c.details}
                        for c in checks
                    ],
                },
                indent=2,
                ensure_ascii=False,
            )
        )
    else:
        for check in checks:
            mark = "PASS" if check.ok else "FAIL"
            print(f"[{mark}] {check.name}")
            for detail in check.details:
                print(f"  - {detail}")
        print(f"\n{len(checks) - len(failed)}/{len(checks)} checks passed")
    if failed and args.strict:
        return 1
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
