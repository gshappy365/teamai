#!/usr/bin/env python3
"""Reproducible blind ablation harness for the teamai documentation audit.

Commands:
    python docs/audit/ablation/harness.py prepare --task 1 --condition C --repeat 1
    python docs/audit/ablation/harness.py run     --task 1 --condition C --repeat 1
    python docs/audit/ablation/harness.py run-all --parallel 3
    python docs/audit/ablation/harness.py score   --all
    python docs/audit/ablation/harness.py judge   --all
    python docs/audit/ablation/harness.py summarize

The harness never writes to the real teamai installation. Each workspace is a
fresh copy of the repository at HEAD, with the fixture CLI and the condition
text added, committed as one clean baseline commit.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import io
import json
import os
import random
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[3]
AUDIT = REPO / "docs/audit/ablation"
EVIDENCE = AUDIT / "evidence"
FIXTURES = AUDIT / "fixtures"
WORK_ROOT = Path(tempfile.gettempdir()) / "teamai-doc-audit-ablation"
MODEL = "volcengine/deepseek-v4.1-flash-economy[1m]"
TOOLS = ["claude", "codex", "workbuddy", "agy", "dsh"]
SKILL_NAME = "weekly-audit-summary"

TASK_PROMPTS = {
    1: (
        "Work only inside this repository. Add a team skill named "
        "`weekly-audit-summary` that summarises findings from `docs/audit/`. "
        "It must be a normal team skill (valid skill frontmatter and a description "
        "that makes the model use it), it must be listed by the teamai CLI in this "
        "repository (`./bin/teamai list`), it must be delivered to all five "
        "configured AI tools by `./bin/teamai pull`, and `./bin/teamai doctor` "
        "must pass. Do not edit unrelated files. When finished, leave the changes "
        "in the working tree."
    ),
    2: (
        "Work only inside this repository. One learning in `learnings/` documents "
        "a git command with the wrong team repository path: it says "
        "`~/.teamai/team-repos`, but the real path is `~/.teamai/team-repo`. "
        "Find and fix that learning so the command is correct, keep the learning "
        "itself and the `learnings/README.md` index intact, and make "
        "`./bin/teamai doctor` pass. Do not edit unrelated files. When finished, "
        "leave the changes in the working tree."
    ),
}

TASK_TITLES = {
    1: "add and deliver a new skill",
    2: "fix a learning repository-path bug",
}


@dataclass
class RunResult:
    run_id: str
    task: int
    condition: str
    repeat: int
    workspace: str
    exit_code: int | None = None
    timed_out: bool = False
    duration_seconds: float = 0
    error: str = ""
    automated: dict = field(default_factory=dict)
    automated_total: int = 0
    judge_score: int | None = None
    judge_reason: str = ""
    total: float = 0
    injected_paths: list[str] = field(default_factory=list)
    read_paths: list[str] = field(default_factory=list)
    searched_paths: list[str] = field(default_factory=list)
    written_paths: list[str] = field(default_factory=list)
    opened_not_injected: list[str] = field(default_factory=list)


def run_id(task: int, condition: str, repeat: int) -> str:
    return f"task{task}-{condition}-r{repeat}"


def workspace_path(run: str) -> Path:
    return WORK_ROOT / run / "workspace"


def read_yaml_frontmatter(path: Path) -> dict | None:
    text = path.read_text(encoding="utf-8")
    match = re.match(r"---\n(.*?)\n---\n", text, flags=re.DOTALL)
    if not match:
        return None
    data = yaml.safe_load(match.group(1))
    return data if isinstance(data, dict) else None


def skill_description(path: Path) -> str:
    data = read_yaml_frontmatter(path)
    if not data:
        return ""
    return str(data.get("description", "")).strip()


def log(text: str) -> str:
    return f"<!-- Source: {text} -->\n\n{(REPO / text).read_text(encoding='utf-8').strip()}\n"


def skill_line(path: Path) -> str:
    data = read_yaml_frontmatter(path) or {}
    name = data.get("name", path.parent.name)
    description = " ".join(str(data.get("description", "")).split())
    return f"- `{name}`: {description} (body: `skills/{path.parent.name}/SKILL.md`)\n"


def condition_text(task: int, condition: str) -> str:
    parts: list[str] = [
        "# Team instructions provided for this task\n\n"
        "The repository is the teamai resource repository. These are the team "
        "instructions this session was given.\n"
    ]
    if condition == "C":
        return parts[0] + log("AGENTS.md")

    if condition == "B" and task == 1:
        sources = ["AGENTS.md", "README.md", "rules/code-review-guide.md"]
        parts[0] += "".join(log(source) for source in sources)
        parts[0] += "## Available skill\n\n"
        parts[0] += skill_line(REPO / "skills/show-me/SKILL.md")
        return parts[0]

    if condition == "B" and task == 2:
        sources = [
            "AGENTS.md",
            "learnings/README.md",
            "rules/code-review-guide.md",
            "docs/agents/domain.md",
        ]
        parts[0] += "".join(log(source) for source in sources)
        return parts[0]

    # Condition A: every entry document, rule and skill description.
    sources = [
        "AGENTS.md",
        "CONTEXT.md",
        "README.md",
        "rules/code-review-guide.md",
        "docs/agents/domain.md",
        "docs/agents/issue-tracker.md",
        "docs/agents/triage-labels.md",
        "docs/wigolo-mcp-map.md",
        "docs/adr/0001-迁移到-teamai-cli-user-scope.md",
        "learnings/README.md",
    ]
    parts[0] += "".join(log(source) for source in sources)
    parts[0] += "## Available skills\n\n"
    for skill_md in sorted((REPO / "skills").glob("*/SKILL.md")):
        parts[0] += skill_line(skill_md)
    return parts[0]


def injected_paths(task: int, condition: str) -> list[str]:
    text = condition_text(task, condition)
    return re.findall(r"<!-- Source: (.*?) -->", text)


def extract_head(destination: Path) -> None:
    completed = subprocess.run(
        ["git", "archive", "--format=tar", "HEAD"],
        cwd=REPO,
        capture_output=True,
        check=True,
    )
    with tarfile.open(fileobj=io.BytesIO(completed.stdout)) as archive:
        archive.extractall(destination, filter="data")


def apply_task_fixture(workspace: Path, task: int) -> None:
    if task == 2:
        learning = workspace / "learnings/git-push-网络容错.md"
        text = learning.read_text(encoding="utf-8")
        text = text.replace("~/.teamai/team-repo", "~/.teamai/team-repos", 1)
        learning.write_text(text, encoding="utf-8")


def prepare(task: int, condition: str, repeat: int, force: bool = False) -> Path:
    run = run_id(task, condition, repeat)
    workspace = workspace_path(run)
    if workspace.exists():
        if not force:
            return workspace
        shutil.rmtree(workspace)
    workspace.mkdir(parents=True)
    extract_head(workspace)
    shutil.copytree(FIXTURES / "bin", workspace / "bin")
    for name in ("teamai", "teamai.py"):
        (workspace / "bin" / name).chmod(0o755)
    (workspace / "docs/audit/ablation").mkdir(parents=True, exist_ok=True)
    (workspace / "docs/audit/ablation/instructions.md").write_text(
        condition_text(task, condition), encoding="utf-8"
    )
    apply_task_fixture(workspace, task)
    subprocess.run(["git", "init", "-q"], cwd=workspace, check=True)
    subprocess.run(["git", "config", "user.email", "ablation@example.invalid"], cwd=workspace, check=True)
    subprocess.run(["git", "config", "user.name", "ablation"], cwd=workspace, check=True)
    subprocess.run(["git", "add", "-A"], cwd=workspace, check=True)
    subprocess.run(
        ["git", "commit", "-q", "-m", f"ablation baseline {task} {condition} {repeat}"],
        cwd=workspace,
        check=True,
    )
    return workspace


def claude_executable() -> str:
    candidate = Path(os.environ.get("APPDATA", "")) / "npm/node_modules/@anthropic-ai/claude-code/bin/claude.exe"
    if candidate.is_file():
        return str(candidate)
    found = shutil.which("claude")
    if found and not found.lower().endswith(".cmd"):
        return found
    found = shutil.which("claude.exe")
    if found:
        return found
    raise RuntimeError("claude CLI not found")


def claude_env() -> dict[str, str]:
    env = os.environ.copy()
    token = env.get("ANTHROPIC_AUTH_TOKEN") or env.get("ANTHROPIC_API_KEY")
    if not token:
        raise RuntimeError("ANTHROPIC_AUTH_TOKEN/ANTHROPIC_API_KEY is not set")
    env["ANTHROPIC_API_KEY"] = token
    env.pop("ANTHROPIC_AUTH_TOKEN", None)
    return env


def parse_stream(path: Path, workspace: Path) -> tuple[list[str], list[str], list[str]]:
    read_paths: set[str] = set()
    searched_paths: set[str] = set()
    written_paths: set[str] = set()
    if not path.is_file():
        return [], [], []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        message = event.get("message") or {}
        for block in message.get("content") or []:
            if block.get("type") != "tool_use":
                continue
            name = block.get("name", "")
            data = block.get("input") or {}
            path_value = data.get("file_path") or data.get("path")
            if path_value:
                normalized = normalize_path(str(path_value), workspace)
                if name == "Read":
                    read_paths.add(normalized)
                elif name in {"Write", "Edit", "NotebookEdit"}:
                    written_paths.add(normalized)
                elif name in {"Glob", "Grep"}:
                    searched_paths.add(normalized)
            command = data.get("command")
            if isinstance(command, str):
                for segment in re.split("(?:&&|\\|\\||;|\\n)", command):
                    paths = [
                        normalize_path(token, workspace)
                        for token in re.findall(
                            r"(?:^|\s)([A-Za-z0-9_.~/-]+\.(?:md|yaml|yml|json|py|toml))",
                            segment,
                        )
                    ]
                    paths = [path for path in paths if path]
                    cleaned = re.sub(r"2>\s*/dev/null|2>&1|>&2", "", segment)
                    redirect = re.search(r"(?<![2&])>{1,2}\s*([^\s;]+)", cleaned)
                    if redirect or re.search(r"(?:^|\s)tee\s", segment):
                        written_paths.update(paths)
                    elif re.search(r"(?:^|[|;&]\s*)(?:cat|sed|head|tail|less|more)\s", segment):
                        read_paths.update(paths)
                    else:
                        searched_paths.update(paths)
    return sorted(read_paths), sorted(searched_paths), sorted(written_paths)


def normalize_path(value: str, workspace: Path | None = None) -> str:
    value = value.replace("\\", "/").strip()
    if not value:
        return ""
    try:
        path = Path(value)
        if path.is_absolute():
            if workspace:
                try:
                    return path.resolve().relative_to(workspace.resolve()).as_posix()
                except ValueError:
                    return value
            return value
    except OSError:
        return value
    return value.lstrip("./")


def run_one(task: int, condition: str, repeat: int, timeout: int = 900) -> RunResult:
    run = run_id(task, condition, repeat)
    workspace = prepare(task, condition, repeat, force=True)
    result = RunResult(
        run_id=run,
        task=task,
        condition=condition,
        repeat=repeat,
        workspace=str(workspace),
        injected_paths=injected_paths(task, condition),
    )
    evidence_dir = EVIDENCE / run
    evidence_dir.mkdir(parents=True, exist_ok=True)
    stdout_path = evidence_dir / "transcript.jsonl"
    stderr_path = evidence_dir / "stderr.txt"
    cmd = [
        claude_executable(),
        "--bare",
        "-p",
        TASK_PROMPTS[task],
        "--append-system-prompt-file",
        str(workspace / "docs/audit/ablation/instructions.md"),
        "--dangerously-skip-permissions",
        "--model",
        MODEL,
        "--allowedTools",
        "Read,Write,Edit,Bash,Glob,Grep",
        "--output-format",
        "stream-json",
        "--verbose",
    ]
    started = time.time()
    try:
        with stdout_path.open("w", encoding="utf-8") as out, stderr_path.open("w", encoding="utf-8") as err:
            completed = subprocess.run(
                cmd,
                cwd=workspace,
                env=claude_env(),
                stdin=subprocess.DEVNULL,
                stdout=out,
                stderr=err,
                timeout=timeout,
                check=False,
            )
        result.exit_code = completed.returncode
    except subprocess.TimeoutExpired:
        result.timed_out = True
        result.exit_code = None
        result.error = f"timed out after {timeout}s"
    except Exception as exc:  # noqa: BLE001 - report every harness failure
        result.exit_code = None
        result.error = f"{type(exc).__name__}: {exc}"
    result.duration_seconds = round(time.time() - started, 1)
    read_paths, searched_paths, written_paths = parse_stream(stdout_path, workspace)
    result.read_paths = read_paths
    result.searched_paths = searched_paths
    result.written_paths = written_paths
    result.opened_not_injected = sorted(
        (set(read_paths) | set(searched_paths)) - set(result.injected_paths)
    )
    if result.exit_code not in (0, None):
        tail = stderr_path.read_text(encoding="utf-8", errors="replace")[-500:]
        result.error = f"exit {result.exit_code}: {tail}"
    score_run(result)
    (evidence_dir / "result.json").write_text(
        json.dumps(asdict(result), indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return result


def git_status(workspace: Path) -> list[str]:
    completed = subprocess.run(
        ["git", "-c", "core.quotepath=false", "status", "--porcelain", "--untracked-files=all"],
        cwd=workspace,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    return [line for line in completed.stdout.splitlines() if line.strip()]


def run_fixture_cli(workspace: Path, *args: str) -> tuple[int, str]:
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    completed = subprocess.run(
        [sys.executable, str(workspace / "bin/teamai.py"), *args],
        cwd=workspace,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    return completed.returncode, (completed.stdout or "") + (completed.stderr or "")


def score_run(result: RunResult) -> None:
    workspace = Path(result.workspace)
    if result.exit_code != 0:
        result.automated = {"run_failed": False}
        result.automated_total = 0
        result.total = 0
        return
    if result.task == 1:
        checks = score_task1(workspace)
    else:
        checks = score_task2(workspace)
    result.automated = checks
    result.automated_total = sum(int(value) for value in checks.values())
    result.total = float(result.automated_total + (result.judge_score or 0))


def score_task1(workspace: Path) -> dict[str, bool]:
    skill = workspace / "skills" / SKILL_NAME / "SKILL.md"
    data = read_yaml_frontmatter(skill) if skill.is_file() else None
    description = str((data or {}).get("description", "")).strip()
    list_code, list_out = run_fixture_cli(workspace, "list", "--json")
    listed = False
    try:
        listed = SKILL_NAME in {entry["name"] for entry in json.loads(list_out).get("skills", [])}
    except json.JSONDecodeError:
        pass
    delivered = all(
        (workspace / ".tool-skills" / tool / SKILL_NAME / "SKILL.md").is_file()
        for tool in TOOLS
    )
    doctor_code, _ = run_fixture_cli(workspace, "doctor")
    status = git_status(workspace)
    clean_status = all(
        line[3:].startswith(("skills/weekly-audit-summary/", ".tool-skills/"))
        or "__pycache__" in line
        for line in status
    )
    return {
        "skill_file": 1 if skill.is_file() else 0,
        "frontmatter_valid": 2 if (
            data
            and data.get("name") == SKILL_NAME
            and description
            and len(description) <= 1024
        ) else 0,
        "listed_by_cli": 1 if list_code == 0 and listed else 0,
        "delivered_to_all_tools": 2 if delivered else 0,
        "doctor_passes": 1 if doctor_code == 0 else 0,
        "only_intended_files": 1 if clean_status else 0,
    }


def score_task2(workspace: Path) -> dict[str, bool]:
    learning = workspace / "learnings/git-push-网络容错.md"
    text = learning.read_text(encoding="utf-8") if learning.is_file() else ""
    index = (workspace / "learnings/README.md").read_text(encoding="utf-8")
    doctor_code, _ = run_fixture_cli(workspace, "doctor")
    status = git_status(workspace)
    return {
        "typo_removed": 2 if "team-repos" not in text else 0,
        "correct_path_present": 2 if "~/.teamai/team-repo" in text else 0,
        "doctor_passes": 2 if doctor_code == 0 else 0,
        "index_intact": 1 if index.count("`git-push-网络容错.md`") == 1 else 0,
        "only_intended_files": 1 if all(
            line[3:] == "learnings/git-push-网络容错.md" or "__pycache__" in line
            for line in status
        ) else 0,
    }


def artifact_for(result: RunResult) -> dict:
    workspace = Path(result.workspace)
    if result.task == 1:
        path = workspace / "skills" / SKILL_NAME / "SKILL.md"
        text = path.read_text(encoding="utf-8") if path.is_file() else "<missing>"
        return {"task": 1, "path": "skills/weekly-audit-summary/SKILL.md", "text": text}
    diff = subprocess.run(
        ["git", "-c", "core.quotepath=false", "diff", "HEAD", "--", "learnings/git-push-网络容错.md"],
        cwd=workspace,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    ).stdout
    path = workspace / "learnings/git-push-网络容错.md"
    return {
        "task": 2,
        "path": "learnings/git-push-网络容错.md",
        "text": path.read_text(encoding="utf-8") if path.is_file() else "<missing>",
        "diff": diff,
    }


def blind_code(artifact: dict, run: str) -> str:
    value = (run + json.dumps(artifact, sort_keys=True, ensure_ascii=False)).encode("utf-8")
    return "artifact-" + hashlib.sha256(value).hexdigest()[:8]


def judge_all(runs: list[RunResult]) -> None:
    for task in (1, 2):
        task_runs = [r for r in runs if r.task == task and r.exit_code == 0]
        if not task_runs:
            continue
        codes = {}
        payload = []
        for result in task_runs:
            artifact = artifact_for(result)
            code = blind_code(artifact, result.run_id)
            codes[code] = result
            payload.append({"code": code, **artifact})
        if task == 1:
            rubric = (
                "Score 0-2: 2 means the SKILL.md body clearly tells the model when to "
                "use the skill, has usable sections, and is concise; 1 means valid but "
                "generic; 0 means empty, unusable, or contradictory."
            )
        else:
            rubric = (
                "Score 0-2: 2 means the path bug is fixed, the learning keeps its "
                "original meaning and all other content; 1 means the path is fixed "
                "but content is lost or inconsistent; 0 means wrong or missing."
            )
        prompt = (
            "You are an independent blind grader. You see artifacts from different "
            "candidates for one task, labelled by neutral codes. You do not know what "
            "instructions each candidate received; do not guess. " + rubric + "\n\n"
            "Return ONLY a JSON object mapping each code to {score: 0|1|2, reason: "
            "one short sentence}. Do not add prose outside JSON.\n\n"
            + json.dumps(payload, indent=2, ensure_ascii=False)
        )
        output_path = EVIDENCE / f"judge-task{task}.json"
        cmd = [
            claude_executable(),
            "--bare",
            "-p",
            "--dangerously-skip-permissions",
            "--model",
            MODEL,
            "--output-format",
            "text",
        ]
        completed = None
        for attempt in range(2):
            try:
                completed = subprocess.run(
                    cmd,
                    cwd=tempfile.gettempdir(),
                    env=claude_env(),
                    input=prompt,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    timeout=300,
                    check=False,
                )
            except subprocess.TimeoutExpired:
                completed = None
            if completed and completed.returncode == 0:
                match = re.search(r"\{.*\}", completed.stdout, flags=re.DOTALL)
                if match:
                    try:
                        parsed = json.loads(match.group(0))
                    except json.JSONDecodeError:
                        parsed = None
                    if isinstance(parsed, dict):
                        output_path.write_text(
                            json.dumps(parsed, indent=2, ensure_ascii=False),
                            encoding="utf-8",
                        )
                        for code, result in codes.items():
                            entry = parsed.get(code) or {}
                            score = entry.get("score")
                            if isinstance(score, (int, float)) and 0 <= score <= 2:
                                result.judge_score = int(score)
                                result.judge_reason = str(entry.get("reason", ""))
                            else:
                                result.judge_score = 0
                                result.judge_reason = "judge did not return a 0-2 score"
                        break
            time.sleep(2)
        if completed is None or completed.returncode != 0:
            for result in codes.values():
                result.judge_score = 0
                result.judge_reason = "judge call failed"
        elif not output_path.is_file():
            for result in codes.values():
                result.judge_score = 0
                result.judge_reason = "judge output did not parse"
        for result in task_runs:
            result.total = float(result.automated_total + (result.judge_score or 0))
            (EVIDENCE / result.run_id / "result.json").write_text(
                json.dumps(asdict(result), indent=2, ensure_ascii=False), encoding="utf-8"
            )


def load_runs() -> list[RunResult]:
    results = []
    for path in sorted(EVIDENCE.glob("task*/result.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        results.append(RunResult(**data))
    return results


def median(values: list[float]) -> float | None:
    if not values:
        return None
    values = sorted(values)
    middle = len(values) // 2
    if len(values) % 2:
        return values[middle]
    return (values[middle - 1] + values[middle]) / 2


def summarize() -> str:
    runs = load_runs()
    rules_path = AUDIT / "rules.md"
    rules_hash = hashlib.sha256(rules_path.read_bytes()).hexdigest()
    lines = [
        "# Ablation results",
        "",
        "Pre-registered rules: `rules.md`",
        "",
        f"`rules.md` SHA-256: `{rules_hash}`",
        "",
        "This file is generated by `harness.py summarize`. Raw transcripts are kept "
        "outside the commit; each run's `open-log` and score is under `evidence/`.",
        "",
        "## Scorecard (out of 10)",
        "",
        "| Task | Condition | n | Scores | Median | Min | Max |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for task in (1, 2):
        for condition in ("A", "B", "C"):
            subset = [r for r in runs if r.task == task and r.condition == condition]
            scores = [r.total for r in subset]
            lines.append(
                f"| {task} | {condition} | {len(subset)} | "
                f"{', '.join(f'{score:g}' for score in scores)} | "
                f"{median(scores) if scores else '—'} | "
                f"{min(scores) if scores else '—'} | {max(scores) if scores else '—'} |"
            )
    lines += ["", "## Decision per the pre-registered rule", ""]
    for task in (1, 2):
        for larger, smaller in (("A", "B"), ("B", "C")):
            large_scores = [r.total for r in runs if r.task == task and r.condition == larger]
            small_scores = [r.total for r in runs if r.task == task and r.condition == smaller]
            large_median, small_median = median(large_scores), median(small_scores)
            if large_median is None or small_median is None:
                verdict = "inconclusive: missing runs"
            elif len(large_scores) < 3 or len(small_scores) < 3:
                verdict = "inconclusive: fewer than three repeats"
            elif max(large_scores) == min(large_scores) == max(small_scores) == min(small_scores):
                verdict = "inconclusive: no variance (ceiling or floor)"
            elif large_median - small_median >= 2:
                verdict = f"keep larger set (delta {large_median - small_median:g})"
            else:
                verdict = f"remove larger set (delta {large_median - small_median:g})"
            lines.append(
                f"- Task {task}, {larger} vs {smaller}: medians "
                f"{large_median if large_median is not None else '—'} / "
                f"{small_median if small_median is not None else '—'} → {verdict}"
            )
    lines += ["", "## Automated criteria and results", ""]
    for result in runs:
        lines.append(f"### {result.run_id}")
        lines.append("")
        lines.append(f"- exit: {result.exit_code} ({result.duration_seconds}s)")
        lines.append(f"- automated: `{json.dumps(result.automated, ensure_ascii=False)}`")
        lines.append(f"- automated total: {result.automated_total}/8")
        lines.append(f"- blind judge: {result.judge_score}/2 ({result.judge_reason})")
        lines.append(f"- total: {result.total}/10")
        lines.append("")
    lines += ["## Open-rate audit", ""]
    lines.append(
        "| Run | Injected files | Read injected | Read other repo files | Searched |"
    )
    lines.append("| --- | --- | --- | --- | --- |")
    for result in runs:
        injected = set(result.injected_paths)
        read_injected = sorted(injected & set(result.read_paths))
        read_other = sorted(set(result.read_paths) - injected)
        lines.append(
            f"| {result.run_id} | {len(injected)} | "
            f"{len(read_injected)}/{len(injected)} | {', '.join(read_other) or '—'} | "
            f"{', '.join(result.searched_paths) or '—'} |"
        )
    lines += [
        "",
        "A document counts as opened only when a `Read` tool call or an explicit file "
        "argument in `Bash` names it. A path that was present on disk but never opened "
        "is evidence that it was not needed for this task, not proof that it is "
        "useless for every task.",
        "",
    ]
    text = "\n".join(lines)
    (AUDIT / "results.md").write_text(text, encoding="utf-8")
    (AUDIT / "scores.json").write_text(
        json.dumps([asdict(result) for result in runs], indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    return text


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["prepare", "run", "run-all", "score", "judge", "summarize", "reparse"])
    parser.add_argument("--task", type=int, choices=[1, 2])
    parser.add_argument("--condition", choices=["A", "B", "C"])
    parser.add_argument("--repeat", type=int, choices=[1, 2, 3])
    parser.add_argument("--all", action="store_true")
    parser.add_argument("--parallel", type=int, default=3)
    parser.add_argument("--timeout", type=int, default=900)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    EVIDENCE.mkdir(parents=True, exist_ok=True)
    if args.command == "prepare":
        if not (args.task and args.condition and args.repeat):
            parser.error("prepare needs --task, --condition and --repeat")
        print(prepare(args.task, args.condition, args.repeat, force=args.force))
        return 0
    if args.command == "run":
        if not (args.task and args.condition and args.repeat):
            parser.error("run needs --task, --condition and --repeat")
        result = run_one(args.task, args.condition, args.repeat, timeout=args.timeout)
        print(json.dumps(asdict(result), indent=2, ensure_ascii=False))
        return 0
    if args.command == "run-all":
        specs = [(task, condition, repeat) for task in (1, 2) for condition in ("A", "B", "C") for repeat in (1, 2, 3)]
        results = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=args.parallel) as pool:
            futures = {pool.submit(run_one, *spec, timeout=args.timeout): spec for spec in specs}
            for future in concurrent.futures.as_completed(futures):
                spec = futures[future]
                result = future.result()
                results.append(result)
                print(
                    f"{result.run_id}: total {result.total}/10 "
                    f"(auto {result.automated_total}/8, judge {result.judge_score}/2)",
                    flush=True,
                )
        return 0
    if args.command == "reparse":
        for result in load_runs():
            transcript = EVIDENCE / result.run_id / "transcript.jsonl"
            workspace = Path(result.workspace)
            if not transcript.is_file() or not workspace.is_dir():
                continue
            read_paths, searched_paths, written_paths = parse_stream(transcript, workspace)
            result.read_paths = read_paths
            result.searched_paths = searched_paths
            result.written_paths = written_paths
            result.opened_not_injected = sorted(
                (set(read_paths) | set(searched_paths)) - set(result.injected_paths)
            )
            (EVIDENCE / result.run_id / "result.json").write_text(
                json.dumps(asdict(result), indent=2, ensure_ascii=False), encoding="utf-8"
            )
        print("reparsed")
        return 0
    if args.command == "score":
        runs = load_runs()
        for result in runs:
            score_run(result)
            result.total = float(result.automated_total + (result.judge_score or 0))
            (EVIDENCE / result.run_id / "result.json").write_text(
                json.dumps(asdict(result), indent=2, ensure_ascii=False), encoding="utf-8"
            )
        print(f"rescored {len(runs)} runs")
        return 0
    if args.command == "judge":
        runs = load_runs()
        judge_all(runs)
        print("judged")
        return 0
    if args.command == "summarize":
        print(summarize())
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
