#!/usr/bin/env python3
"""
Ralph - Claude Code 编码 + Codex 审核的自主 AI Agent 循环执行器
"""

import argparse
import concurrent.futures
import json
import os
import re
import subprocess
import sys
import threading
import time
import urllib.request
import urllib.error
import uuid
import hashlib
from datetime import datetime
from pathlib import Path
from typing import NoReturn, Optional

import dashboard


def _ensure_list(val):
    """Ensure a value is a list; wrap a string in a single-element list."""
    if isinstance(val, list):
        return val
    if isinstance(val, str):
        return [val] if val else []
    return []


def _int_env(name: str, default: int) -> int:
    """Read an integer environment variable with a safe fallback."""
    raw_value = os.environ.get(name)
    if raw_value is None:
        return default
    try:
        return int(raw_value)
    except ValueError:
        return default


# 配置
MAX_ITERATIONS = 50
MAX_STORY_ATTEMPTS = 5
TIMEOUT_SECONDS = _int_env("RALPH_TIMEOUT_SECONDS", 10 * 60)
DEFAULT_RATE_LIMIT_WAIT_SECONDS = _int_env("RALPH_RATE_LIMIT_WAIT_SECONDS", 5 * 60)
DEFAULT_TRANSIENT_VALIDATOR_WAIT_SECONDS = _int_env("RALPH_TRANSIENT_VALIDATOR_WAIT_SECONDS", 30)
WATCH_IDLE_SECONDS = _int_env("RALPH_WATCH_IDLE_SECONDS", 5)
MAX_RATE_LIMIT_WAITS = _int_env("RALPH_MAX_RATE_LIMIT_WAITS", 24)
ASYNC_REVIEW_WORKERS = max(1, _int_env("RALPH_ASYNC_REVIEW_WORKERS", 2))
CODEX_REVIEW_MODEL = os.environ.get("RALPH_CODEX_REVIEW_MODEL", "gpt-5.5")
CODEX_REVIEW_REASONING = os.environ.get("RALPH_CODEX_REVIEW_REASONING", "xhigh")
REVIEW_AGGREGATOR_AGENT = os.environ.get("RALPH_REVIEW_AGGREGATOR_AGENT", "codex").lower()
CODEX_EXEC_FLAGS = [
    "--sandbox",
    "danger-full-access",
    "--dangerously-bypass-approvals-and-sandbox",
]

# 目录配置
SCRIPT_DIR = Path(__file__).parent.resolve()
PROJECT_ROOT = SCRIPT_DIR.parent.parent
SHARED_INSTRUCTION_FILE = SCRIPT_DIR / "AGENTS.md"
BUILDER_PROMPT_FILE = SCRIPT_DIR / "builder.md"
VALIDATOR_PROMPT_FILE = SCRIPT_DIR / "validator.md"
REVIEW_AGGREGATOR_PROMPT_FILE = SCRIPT_DIR / "review-aggregator.md"
BUILDER_SCHEMA_FILE = SCRIPT_DIR / "builder-output.schema.json"
VALIDATOR_SCHEMA_FILE = SCRIPT_DIR / "validator-output.schema.json"
REVIEW_AGGREGATOR_SCHEMA_FILE = SCRIPT_DIR / "review-aggregator-output.schema.json"
BUILDER_RESULT_FILE = SCRIPT_DIR / "builder-result.json"
VALIDATOR_RESULT_FILE = SCRIPT_DIR / "validator-result.json"
REVIEW_RESULTS_FILE = SCRIPT_DIR / "review-results.json"
REVIEW_AGGREGATION_FILE = SCRIPT_DIR / "review-aggregation.json"
PRD_FILE = SCRIPT_DIR / "prd.json"
PROGRESS_FILE = SCRIPT_DIR / "progress.txt"
STORY_STATE_FILE = SCRIPT_DIR / "story-state.json"
REVIEW_QUEUE_FILE = SCRIPT_DIR / "review-queue.json"
REVIEW_QUEUES_FILE = SCRIPT_DIR / "review-queues.json"
AGENT_JOBS_FILE = SCRIPT_DIR / "agent-jobs.json"
RATE_LIMIT_STATE_FILE = SCRIPT_DIR / "rate-limit-state.json"
ASYNC_REVIEW_DELIVERIES_FILE = SCRIPT_DIR / "async-review-deliveries.json"
RALPH_CONTROL_FILE = SCRIPT_DIR / "ralph-control.json"
ARCHIVE_DIR = SCRIPT_DIR / "archive"
LAST_BRANCH_FILE = SCRIPT_DIR / ".last-branch"
WORKSPACE_ALIAS_ROOT = Path("/tmp/ralph-workspaces")
HARNESS_INTERNAL_PATHS = {
    str(BUILDER_RESULT_FILE.relative_to(PROJECT_ROOT)),
    str(VALIDATOR_RESULT_FILE.relative_to(PROJECT_ROOT)),
    str(STORY_STATE_FILE.relative_to(PROJECT_ROOT)),
    str(REVIEW_QUEUE_FILE.relative_to(PROJECT_ROOT)),
    str(REVIEW_QUEUES_FILE.relative_to(PROJECT_ROOT)),
    str(REVIEW_RESULTS_FILE.relative_to(PROJECT_ROOT)),
    str(REVIEW_AGGREGATION_FILE.relative_to(PROJECT_ROOT)),
    str(AGENT_JOBS_FILE.relative_to(PROJECT_ROOT)),
    str(RATE_LIMIT_STATE_FILE.relative_to(PROJECT_ROOT)),
    str(ASYNC_REVIEW_DELIVERIES_FILE.relative_to(PROJECT_ROOT)),
}
GIT_INIT_EXCLUDE_PATTERNS = (
    ".DS_Store",
    ".omx/",
    ".omc/",
    "__pycache__/",
    "*.pyc",
    "node_modules/",
    "dist/",
    "coverage/",
    "scripts/ralph/.omc/",
    "scripts/ralph/__pycache__/",
    "scripts/ralph/*.pyc",
    "scripts/ralph/builder-result.json",
    "scripts/ralph/validator-result.json",
    "scripts/ralph/story-state.json",
    "scripts/ralph/review-queue.json",
    "scripts/ralph/review-queues.json",
    "scripts/ralph/review-results.json",
    "scripts/ralph/review-aggregation.json",
    "scripts/ralph/review-aggregation.*.json",
    "scripts/ralph/agent-jobs.json",
    "scripts/ralph/*-result.*.json",
    "scripts/ralph/async-review-deliveries.json",
    "scripts/ralph/.last-branch",
)
RUNTIME_ONLY_PATH_PREFIXES = (
    ".omx/",
    ".omc/",
    "scripts/ralph/.omc/",
    "scripts/ralph/__pycache__/",
    "node_modules/",
    "dist/",
    "coverage/",
)
RUN_GUARDS = {
    "dirty_worktree": False,
    "dirty_paths": [],
    "dirty_reason": "",
    "codex_available": True,
    "codex_reason": "",
    "git_remote_ok": False,
    "git_remote_reason": "",
    "gh_auth_ok": False,
    "gh_auth_reason": "",
    "base_branch_ok": False,
    "base_branch_reason": "",
}
RATE_LIMIT_PATTERNS = (
    "rate limit",
    "usage limit",
    "quota",
    "too many requests",
    "429",
    "retry-after",
    "try again later",
    "try again in",
    "token limit",
    "tokens exhausted",
    "limit exceeded",
)
TRANSIENT_VALIDATOR_PATTERNS = (
    "timed out",
    "timeout",
    "failed to connect",
    "reconnecting",
    "tls handshake",
    "websocket",
    "connection reset",
    "connection refused",
    "network",
    "no fresh",
    "output is not valid json",
)
RECOVERABLE_AGENT_ERROR_PATTERNS = (
    "timed out",
    "timeout",
    "failed to connect",
    "connection reset",
    "connection refused",
    "network",
    "tls handshake",
    "websocket",
    "broken pipe",
    "temporarily unavailable",
    "internal server error",
    "bad gateway",
    "service unavailable",
    "gateway timeout",
    "502",
    "503",
    "504",
    "process terminated",
    "exited with code",
    "did not produce a result file",
    "result file is empty",
    "result file is stale",
    "output is not valid json",
    "no usable result",
    "claude 未返回任何输出",
    "无法解析 claude 输出为 json",
)
LOW_SIGNAL_BLOCK_MARKERS = (
    "流程中断，未检测到代码产出",
    "builder 被阻塞，但未返回明确摘要",
    "validator 被阻塞，但未返回明确摘要",
    "被阻塞，但未返回明确摘要",
    "intermediate progress update, not final verdict",
    "interim status only",
    "starting validation",
    "source review has already found",
    "running the required automated checks next",
    "placeholder",
)
HARD_BLOCKING_CATEGORIES = {
    "environment_unavailable",
    "missing_credentials",
    "dependency_unavailable",
    "requirements_conflict",
    "manual_decision_required",
    "missing_builder_output",
    "repository_state_invalid",
    "external_service_required",
}
PROGRESS_ENTRY_RE = re.compile(r"^## \[(.+?)\] - \[(.+?)\] \((.+?)\)$")
PROGRESS_PASSED_STATUSES = {
    "passed",
    "async-codex-passed",
    "codex-rechecked",
    "passed-low-confidence",
    "passed-low-confidence-fallback",
}
PROGRESS_RETRY_STATUSES = {
    "async-codex-retry",
    "codex-recheck-retry",
}
PROGRESS_DEFERRED_STATUSES = {
    "validator-deferred",
    "async-codex-deferred",
    "codex-recheck-deferred",
}


class RateLimitError(RuntimeError):
    """Raised when an agent hits a recoverable rate/token limit."""

    def __init__(self, message: str, wait_seconds: int):
        super().__init__(message)
        self.wait_seconds = wait_seconds


class RecoverableAgentError(RuntimeError):
    """Raised when an agent execution can safely be retried later."""


def load_json_file(path: Path, default):
    if not path.exists():
        return default

    try:
        return json.loads(path.read_text())
    except json.JSONDecodeError:
        return default


def write_json_file(path: Path, payload) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")


def is_low_signal_block_note(note: object) -> bool:
    text = str(note or "").strip()
    if not text:
        return False
    normalized_text = text.lower()
    return any(marker.lower() in normalized_text for marker in LOW_SIGNAL_BLOCK_MARKERS)


def validator_block_note(result: dict) -> str:
    return str(result.get("blocking_reason") or result.get("summary") or "").strip()


def has_explicit_hard_blocking_reason(result: dict) -> bool:
    reason = str(result.get("blocking_reason") or "").strip()
    if not reason or is_low_signal_block_note(reason) or is_transient_validator_error(reason):
        return False
    if result.get("hard_blocker") is not True:
        return False

    category = str(result.get("blocking_category") or "").strip().lower()
    return category in HARD_BLOCKING_CATEGORIES


def should_defer_validator_block(result: dict) -> bool:
    if result.get("status") != "blocked":
        return False
    if has_actionable_review_items(result):
        return False
    return not has_explicit_hard_blocking_reason(result)


def should_retry_validator_block(result: dict) -> bool:
    if result.get("status") != "blocked":
        return False
    if result.get("hard_blocker") is True:
        return False
    return has_actionable_review_items(result)


def is_deferred_validator_block(result: dict) -> bool:
    return should_defer_validator_block(result)


def parse_timestamp_value(value: object) -> float:
    text = str(value or "").strip()
    if not text:
        return 0.0
    try:
        return datetime.strptime(text, "%Y-%m-%d %H:%M:%S").timestamp()
    except ValueError:
        return 0.0


def load_progress_entries() -> list[dict]:
    if not PROGRESS_FILE.exists():
        return []

    entries: list[dict] = []
    current: Optional[dict] = None
    for raw_line in PROGRESS_FILE.read_text().splitlines():
        line = raw_line.rstrip("\n")
        match = PROGRESS_ENTRY_RE.match(line)
        if match:
            if current is not None:
                entries.append(current)
            current = {
                "timestamp": match.group(1),
                "story_id": match.group(2),
                "status": match.group(3),
                "summary": "",
            }
            continue
        if current is not None and not current["summary"] and line.startswith("- "):
            current["summary"] = line[2:].strip()

    if current is not None:
        entries.append(current)
    return entries


def latest_progress_entry_for_story(
    progress_entries: list[dict],
    story_id: str,
    *,
    prefer_meaningful: bool = False,
) -> Optional[dict]:
    entries = [entry for entry in progress_entries if entry.get("story_id") == story_id]
    if not entries:
        return None
    if not prefer_meaningful:
        return entries[-1]

    for entry in reversed(entries):
        if (
            entry.get("status") not in {"blocked", "interrupted"}
            or not is_low_signal_block_note(entry.get("summary"))
        ):
            return entry
    return entries[-1]


def latest_job_for_story(story_id: str) -> Optional[dict]:
    jobs = load_agent_jobs().get("jobs", {})
    story_jobs = [
        job
        for job in jobs.values()
        if isinstance(job, dict) and str(job.get("story_id") or "") == story_id
    ]
    if not story_jobs:
        return None
    return max(
        story_jobs,
        key=lambda job: max(
            parse_timestamp_value(job.get("finished_at")),
            parse_timestamp_value(job.get("updated_at")),
            parse_timestamp_value(job.get("started_at")),
        ),
    )


def safe_token(value: object, fallback: str = "unknown") -> str:
    text = str(value or fallback)
    text = re.sub(r"[^A-Za-z0-9_.-]+", "-", text).strip("-")
    return text or fallback


def make_req_id(story_id: object, role_name: str, attempt: object) -> str:
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    return (
        f"{safe_token(story_id, 'story')}-"
        f"{safe_token(role_name, 'role')}-"
        f"a{safe_token(attempt, '0')}-"
        f"{timestamp}-{uuid.uuid4().hex[:8]}"
    )


def result_file_for_req_id(result_file: Path, req_id: str) -> Path:
    return result_file.with_name(f"{result_file.stem}.{safe_token(req_id)}{result_file.suffix}")


def get_codex_workspace_root() -> Path:
    slug_seed = str(PROJECT_ROOT).encode("utf-8")
    slug_hash = hashlib.sha1(slug_seed).hexdigest()[:10]
    alias_path = WORKSPACE_ALIAS_ROOT / f"workspace-{slug_hash}"
    WORKSPACE_ALIAS_ROOT.mkdir(parents=True, exist_ok=True)
    try:
        if alias_path.is_symlink() or alias_path.exists():
            current_target = alias_path.resolve()
            if current_target == PROJECT_ROOT:
                return alias_path
            alias_path.unlink()
        alias_path.symlink_to(PROJECT_ROOT, target_is_directory=True)
    except FileExistsError:
        pass
    return alias_path


def result_status_to_lifecycle(result: dict) -> str:
    status = str(result.get("status") or "").strip()
    if status in {"done", "pass"}:
        return "pass"
    if status in {"retry"}:
        return "retry"
    if status in {"interrupted"}:
        return "interrupted"
    if status in {"validator_timeout", "validator_deferred"}:
        return "deferred"
    if status in {"blocked", "failed"}:
        return "failed"
    return "failed"


def extract_streamed_structured_result(text: str) -> Optional[dict]:
    for raw_line in reversed(text.splitlines()):
        line = raw_line.strip()
        if not (line.startswith("{") and line.endswith("}")):
            continue
        try:
            candidate = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(candidate, dict):
            continue
        status = str(candidate.get("status") or "")
        if is_deferred_validator_block(candidate):
            continue
        if status in {
            "pass",
            "done",
            "retry",
            "blocked",
            "interrupted",
            "validator_timeout",
            "validator_deferred",
        } and "summary" in candidate:
            return candidate
    return None


def load_agent_jobs() -> dict:
    return load_json_file(AGENT_JOBS_FILE, {"jobs": {}})


def save_agent_jobs(jobs_payload: dict) -> None:
    jobs = jobs_payload.get("jobs", {}) if isinstance(jobs_payload, dict) else {}
    if not isinstance(jobs, dict):
        jobs = {}
    sorted_items = sorted(
        jobs.items(),
        key=lambda item: str(item[1].get("updated_at") or item[1].get("started_at") or ""),
        reverse=True,
    )
    jobs_payload = {
        "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "jobs": dict(sorted_items[:120]),
    }
    write_json_file(AGENT_JOBS_FILE, jobs_payload)


def update_agent_job(req_id: str, **fields) -> dict:
    payload = load_agent_jobs()
    jobs = payload.setdefault("jobs", {})
    job = jobs.get(req_id, {})
    job.update(fields)
    job["req_id"] = req_id
    job["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    jobs[req_id] = job
    save_agent_jobs(payload)
    update_story_state_current_job(job)
    return job


def update_story_state_current_job(job: dict) -> None:
    state = load_json_file(STORY_STATE_FILE, {})
    if state.get("storyId") != job.get("story_id"):
        return
    state["current_job"] = job
    write_json_file(STORY_STATE_FILE, state)


def reconcile_stale_agent_jobs(existing_processes: Optional[list[str]] = None) -> list[str]:
    if existing_processes is None:
        existing_processes = detect_existing_agent_processes()
    if existing_processes:
        print("[Recovery] 检测到仍在运行的 Ralph/Claude/Codex 进程，跳过 stale agent job 恢复。")
        return []

    jobs = load_agent_jobs().get("jobs", {})
    recovered: list[str] = []
    for req_id, job in jobs.items():
        if not isinstance(job, dict):
            continue
        lifecycle = str(job.get("lifecycle") or "")
        if lifecycle not in {"queued", "running"}:
            continue

        result_file_value = str(job.get("result_file") or "").strip()
        result_path = Path(result_file_value) if result_file_value else None
        started_at_ts = parse_timestamp_value(job.get("started_at"))
        finished_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        if result_path and result_path.exists():
            try:
                result = read_fresh_result_file(
                    result_path,
                    started_at_ts or result_path.stat().st_mtime,
                    str(job.get("role") or req_id),
                )
                lifecycle = result_status_to_lifecycle(result)
                update_agent_job(
                    req_id,
                    lifecycle=lifecycle,
                    finished_at=finished_at,
                    result_status=result.get("status"),
                    summary=result.get("summary"),
                )
                recovered.append(f"{req_id}: {lifecycle}-from-result")
                continue
            except (RuntimeError, json.JSONDecodeError):
                pass

        update_agent_job(
            req_id,
            lifecycle="interrupted",
            finished_at=finished_at,
            error="Recovered stale queued/running job on startup; owning process is no longer active.",
        )
        recovered.append(f"{req_id}: interrupted-from-startup-recovery")

    return recovered


def interrupt_running_agent_jobs(note: str) -> list[str]:
    jobs = load_agent_jobs().get("jobs", {})
    interrupted: list[str] = []
    finished_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    for req_id, job in jobs.items():
        if not isinstance(job, dict):
            continue
        if str(job.get("lifecycle") or "") not in {"queued", "running"}:
            continue
        update_agent_job(
            req_id,
            lifecycle="interrupted",
            finished_at=finished_at,
            error=note,
        )
        interrupted.append(req_id)
    return interrupted


def read_fresh_result_file(path: Path, started_at: float, role_name: str) -> dict:
    if not path.exists():
        raise RuntimeError(f"{role_name} did not produce a result file")
    stat = path.stat()
    if stat.st_mtime < started_at - 1:
        raise RuntimeError(f"{role_name} result file is stale: {path.name}")
    text = path.read_text().strip()
    if not text:
        raise RuntimeError(f"{role_name} result file is empty: {path.name}")
    return json.loads(text)


def detect_existing_agent_processes() -> list[str]:
    result = subprocess.run(
        ["ps", "-axo", "pid,ppid,command"],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        return []

    current_pid = str(os.getpid())
    matches = []
    patterns = ("scripts/ralph/ralph.py", "codex exec", "claude -p")
    for line in result.stdout.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        parts = stripped.split(None, 2)
        pid = parts[0] if parts else ""
        command = parts[2] if len(parts) >= 3 else stripped
        if pid == current_pid or "ps -axo" in command:
            continue
        if any(pattern in command for pattern in patterns):
            matches.append(stripped)
    return matches


def is_rate_limit_error(text: str) -> bool:
    lower_text = text.lower()
    return any(pattern in lower_text for pattern in RATE_LIMIT_PATTERNS)


def is_transient_validator_error(text: str) -> bool:
    lower_text = text.lower()
    return (
        not is_rate_limit_error(lower_text)
        and any(pattern in lower_text for pattern in TRANSIENT_VALIDATOR_PATTERNS)
    )


def is_recoverable_agent_error(text: str) -> bool:
    lower_text = text.lower()
    return is_rate_limit_error(lower_text) or any(
        pattern in lower_text for pattern in RECOVERABLE_AGENT_ERROR_PATTERNS
    )


def mark_agent_job_interrupted(req_id: str, message: str) -> None:
    update_agent_job(
        req_id,
        lifecycle="interrupted",
        finished_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        error=message,
    )


def raise_recoverable_agent_error(req_id: str, message: str) -> NoReturn:
    mark_agent_job_interrupted(req_id, message)
    raise RecoverableAgentError(message)


def transient_validator_wait_seconds(text: str) -> int:
    if is_transient_validator_error(text):
        return max(5, DEFAULT_TRANSIENT_VALIDATOR_WAIT_SECONDS)
    return 300


def _unit_to_seconds(value: int, unit: str) -> int:
    unit = unit.lower()
    if unit.startswith(("h", "hour")):
        return value * 60 * 60
    if unit.startswith(("m", "min")):
        return value * 60
    return value


def extract_rate_limit_wait_seconds(text: str) -> int:
    """Best-effort parse of CLI rate-limit retry hints."""
    lower_text = text.lower()

    retry_after = re.search(r"retry-after\s*[:=]\s*(\d+)", lower_text)
    if retry_after:
        return max(60, min(int(retry_after.group(1)), 6 * 60 * 60))

    retry_hint = re.search(
        r"(?:try again|retry|available|reset)[^\n]{0,100}?\bin\s+(\d+)\s*"
        r"(seconds?|secs?|s|minutes?|mins?|m|hours?|hrs?|h)\b",
        lower_text,
    )
    if retry_hint:
        seconds = _unit_to_seconds(int(retry_hint.group(1)), retry_hint.group(2))
        return max(60, min(seconds, 6 * 60 * 60))

    return max(60, DEFAULT_RATE_LIMIT_WAIT_SECONDS)


def load_rate_limit_state() -> dict:
    return load_json_file(RATE_LIMIT_STATE_FILE, {})


def save_rate_limit_state(agent: str, role_name: str, reason: str, wait_seconds: int) -> dict:
    previous = load_rate_limit_state()
    wait_count = int(previous.get("wait_count") or 0) + 1
    now = time.time()
    payload = {
        "active": True,
        "agent": agent,
        "role": role_name,
        "reason": reason[-2000:],
        "created_at": datetime.fromtimestamp(now).strftime("%Y-%m-%d %H:%M:%S"),
        "wait_until": now + wait_seconds,
        "wait_until_readable": datetime.fromtimestamp(now + wait_seconds).strftime("%Y-%m-%d %H:%M:%S"),
        "wait_seconds": wait_seconds,
        "wait_count": wait_count,
        "max_waits": MAX_RATE_LIMIT_WAITS,
    }
    write_json_file(RATE_LIMIT_STATE_FILE, payload)
    return payload


def clear_rate_limit_state() -> None:
    if RATE_LIMIT_STATE_FILE.exists():
        RATE_LIMIT_STATE_FILE.unlink()


def deactivate_rate_limit_state() -> None:
    state = load_rate_limit_state()
    if not state:
        return
    state["active"] = False
    state["last_wait_finished_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    write_json_file(RATE_LIMIT_STATE_FILE, state)


def sleep_until_rate_limit_refresh(state: dict) -> None:
    wait_until = float(state.get("wait_until") or 0)
    wait_count = int(state.get("wait_count") or 0)

    while True:
        remaining = int(wait_until - time.time())
        if remaining <= 0:
            break
        print(
            f"[RateLimit] 等待 token/额度刷新: 剩余 {remaining}s "
            f"(第 {wait_count}/{MAX_RATE_LIMIT_WAITS} 次，预计 {state.get('wait_until_readable', '未知时间')})"
        )
        time.sleep(min(60, remaining))


def resume_rate_limit_wait_if_needed(agent: Optional[str] = None) -> None:
    state = load_rate_limit_state()
    if not state.get("active"):
        return
    if agent is not None and state.get("agent") != agent:
        return

    wait_until = float(state.get("wait_until") or 0)
    if wait_until > time.time():
        print("[RateLimit] 检测到上次运行留下的等待状态，先继续等待额度刷新。")
        sleep_until_rate_limit_refresh(state)

    deactivate_rate_limit_state()


def load_prd() -> dict:
    return load_json_file(PRD_FILE, {"userStories": []})


def save_prd(prd: dict) -> None:
    write_json_file(PRD_FILE, prd)


def load_control() -> dict:
    control = load_json_file(RALPH_CONTROL_FILE, {})
    return control if isinstance(control, dict) else {}


def wait_if_paused() -> None:
    announced = False
    while load_control().get("pauseRequested"):
        dashboard.set_state(phase="paused")
        if not announced:
            print("[Control] 已暂停；点击继续后会在当前 story 边界恢复。")
            announced = True
        time.sleep(2)


def load_branch_name() -> str:
    """从 prd.json 读取当前目标 branch。"""
    return load_prd().get("branchName", "") or ""


def initialize_progress_file() -> None:
    """初始化 progress.txt，保留一个可追加的头部。"""
    if PROGRESS_FILE.exists():
        return

    started_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    PROGRESS_FILE.write_text(
        "# Ralph 进度日志\n"
        "## Codebase Patterns\n"
        "\n"
        f"开始时间: {started_at}\n"
        "---\n"
    )


def initialize_story_state_file() -> None:
    if STORY_STATE_FILE.exists():
        return

    write_json_file(
        STORY_STATE_FILE,
        {
            "storyId": None,
            "attempt": 0,
            "maxAttempts": MAX_STORY_ATTEMPTS,
            "phase": "idle",
            "story": None,
            "builder_result": None,
            "last_validation": None,
        },
    )


def initialize_review_queue_file() -> None:
    if not REVIEW_QUEUE_FILE.exists():
        write_json_file(REVIEW_QUEUE_FILE, empty_review_queue())

    if not REVIEW_QUEUES_FILE.exists():
        legacy_queue = load_json_file(REVIEW_QUEUE_FILE, empty_review_queue())
        queues: dict[str, dict] = {}
        legacy_story_id = legacy_queue.get("active_story_id")
        if legacy_story_id and legacy_queue.get("items"):
            queues[str(legacy_story_id)] = normalize_review_queue_for_story(
                str(legacy_story_id),
                legacy_queue,
            )
        save_review_queues(queues)


def initialize_agent_jobs_file() -> None:
    if AGENT_JOBS_FILE.exists():
        return
    write_json_file(AGENT_JOBS_FILE, {"updated_at": None, "jobs": {}})


def initialize_async_review_deliveries_file() -> None:
    if ASYNC_REVIEW_DELIVERIES_FILE.exists():
        return
    write_json_file(ASYNC_REVIEW_DELIVERIES_FILE, {"deliveries": []})


def load_async_review_deliveries() -> list[dict]:
    payload = load_json_file(ASYNC_REVIEW_DELIVERIES_FILE, {"deliveries": []})
    deliveries = payload.get("deliveries", []) if isinstance(payload, dict) else []
    return [delivery for delivery in deliveries if isinstance(delivery, dict)]


def save_async_review_deliveries(deliveries: list[dict]) -> None:
    write_json_file(
        ASYNC_REVIEW_DELIVERIES_FILE,
        {
            "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "deliveries": deliveries,
        },
    )


def delivery_key(delivery: dict) -> tuple[str, int]:
    story = delivery.get("story") or {}
    return (str(story.get("id") or delivery.get("story_id") or ""), int(delivery.get("attempt") or 0))


def has_pending_delivery_for_story(
    story_id: str,
    deliveries: Optional[list[dict]] = None,
) -> bool:
    if deliveries is None:
        deliveries = load_async_review_deliveries()
    for delivery in deliveries:
        if not isinstance(delivery, dict):
            continue
        delivery_story = delivery.get("story") or {}
        if str(delivery_story.get("id") or delivery.get("story_id") or "") != story_id:
            continue
        return True
    return False


def latest_builder_result_for_story(story_id: str) -> Optional[dict]:
    pattern = f"builder-result.{safe_token(story_id)}-builder-*.json"
    candidates = sorted(
        SCRIPT_DIR.glob(pattern),
        key=lambda path: path.stat().st_mtime,
        reverse=True,
    )
    for path in candidates:
        result = load_json_file(path, {})
        if isinstance(result, dict) and result.get("status") in {"done", "pass", "retry"}:
            result["_recovered_result_file"] = str(path)
            return result
    return None


def build_recovered_pending_delivery(story: dict) -> Optional[dict]:
    story_id = str(story.get("id") or "")
    if not story_id:
        return None

    builder_result = latest_builder_result_for_story(story_id)
    if not builder_result:
        return None

    attempt = max(1, int(story.get("retryCount") or 0) + 1)
    ready_at = float(story.get("validatorRetryAfter") or 0)
    if ready_at <= 0:
        ready_at = time.time()

    builder_summary = str(builder_result.get("summary") or "").strip()
    return {
        "story": story,
        "story_id": story_id,
        "attempt": attempt,
        "builder_req_id": (builder_result.get("_ralph_job") or {}).get("req_id"),
        "baseline_changed_paths": [],
        "builder_result": normalize_builder_result(builder_result),
        "last_validation": None,
        "commit_result": "recovered pending Codex review from PRD state",
        "commit_hash": get_current_commit_hash(),
        "job_lifecycle": "queued",
        "queued_at": story.get("pendingCodexReviewQueuedAt")
        or story.get("pendingCodexReviewStartedAt")
        or datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "ready_at": ready_at,
        "recovered_from": "prd_pending_codex_review",
        "recovery_note": (
            "Recovered missing async review delivery from pendingCodexReview story"
            if not builder_summary
            else f"Recovered missing async review delivery from pendingCodexReview story; builder summary: {builder_summary}"
        ),
    }


def restore_missing_deliveries_from_pending_prd(prd: dict) -> list[str]:
    deliveries = load_async_review_deliveries()
    restored: list[str] = []
    for story in prd.get("userStories", []):
        if story.get("passes") or not story.get("pendingCodexReview"):
            continue
        story_id = str(story.get("id") or "")
        if not story_id or has_pending_delivery_for_story(story_id, deliveries):
            continue
        delivery = build_recovered_pending_delivery(story)
        if not delivery:
            continue
        deliveries.append(delivery)
        restored.append(story_id)

    if restored:
        save_async_review_deliveries(deliveries)
    return restored


def shorten_transient_validator_waits(prd: dict, deliveries: list[dict]) -> bool:
    """Clamp stale timeout/network validator waits to the short transient retry window."""
    now = time.time()
    max_wait = max(5, DEFAULT_TRANSIENT_VALIDATOR_WAIT_SECONDS)
    next_ready_at = now + max_wait
    changed = False
    story_by_id = {
        str(story.get("id") or ""): story
        for story in prd.get("userStories", [])
        if isinstance(story, dict)
    }

    for delivery in deliveries:
        if not isinstance(delivery, dict):
            continue
        story = delivery.get("story") or {}
        story_id = str(story.get("id") or delivery.get("story_id") or "")
        prd_story = story_by_id.get(story_id, {})
        reason = str(
            delivery.get("defer_reason")
            or prd_story.get("validatorDeferredReason")
            or prd_story.get("notes")
            or ""
        )
        if not is_transient_validator_error(reason):
            continue
        ready_at = float(delivery.get("ready_at") or 0)
        if ready_at - now > max_wait:
            delivery["ready_at"] = next_ready_at
            delivery["defer_kind"] = "transient"
            delivery["defer_reason"] = reason[-1000:]
            changed = True
        if prd_story.get("validatorDeferred") and float(prd_story.get("validatorRetryAfter") or 0) - now > max_wait:
            prd_story["validatorRetryAfter"] = next_ready_at
            prd_story["validatorRetryAfterReadable"] = datetime.fromtimestamp(
                next_ready_at
            ).strftime("%Y-%m-%d %H:%M:%S")
            changed = True

    if changed:
        save_prd(prd)
        save_async_review_deliveries(deliveries)
    return changed


def persist_pending_delivery(delivery: dict) -> None:
    deliveries = load_async_review_deliveries()
    key = delivery_key(delivery)
    deliveries = [existing for existing in deliveries if delivery_key(existing) != key]
    deliveries.append(delivery)
    save_async_review_deliveries(deliveries)


def remove_pending_delivery(delivery: dict) -> None:
    key = delivery_key(delivery)
    deliveries = [existing for existing in load_async_review_deliveries() if delivery_key(existing) != key]
    save_async_review_deliveries(deliveries)


def archive_previous_run_if_needed() -> None:
    """当 prd 的 branch 变化时，归档上一次运行记录。"""
    current_branch = load_branch_name()
    last_branch = LAST_BRANCH_FILE.read_text().strip() if LAST_BRANCH_FILE.exists() else ""

    if not current_branch:
        return

    if last_branch and last_branch != current_branch and PROGRESS_FILE.exists():
        archive_date = datetime.now().strftime("%Y-%m-%d")
        folder_name = last_branch.removeprefix("ralph/") or "previous-run"
        archive_folder = ARCHIVE_DIR / f"{archive_date}-{folder_name}"
        archive_folder.mkdir(parents=True, exist_ok=True)

        if PRD_FILE.exists():
            (archive_folder / PRD_FILE.name).write_text(PRD_FILE.read_text())
        (archive_folder / PROGRESS_FILE.name).write_text(PROGRESS_FILE.read_text())
        PROGRESS_FILE.unlink()
        initialize_progress_file()

    LAST_BRANCH_FILE.write_text(current_branch)


def select_next_story(prd: dict) -> Optional[dict]:
    # interrupted story 不是 blocked；下一轮会重新读取状态并续跑。
    pending = [
        story
        for story in prd.get("userStories", [])
        if not story.get("passes")
        and not story.get("pendingCodexReview")
        and not has_pending_delivery_for_story(str(story.get("id") or ""))
        and not story.get("blocked")
    ]
    if not pending:
        return None

    return sorted(pending, key=lambda story: story.get("priority", 9999))[0]


def has_pending_codex_review(prd: dict) -> bool:
    if any(
        has_pending_delivery_for_story(str(story.get("id") or ""))
        for story in prd.get("userStories", [])
        if not story.get("passes")
    ):
        return True
    return any(
        bool(story.get("pendingCodexReview"))
        for story in prd.get("userStories", [])
    )


def has_blocked_stories(prd: dict) -> bool:
    return any(
        not story.get("passes") and bool(story.get("blocked"))
        for story in prd.get("userStories", [])
    )


def reset_interrupted_pending_codex_reviews(prd: dict) -> None:
    deliveries = load_async_review_deliveries()
    changed = False
    for story in prd.get("userStories", []):
        if not story.get("pendingCodexReview"):
            continue
        story_id = str(story.get("id") or "")
        if story_id and has_pending_delivery_for_story(story_id, deliveries):
            continue
        latest_job = latest_job_for_story(story_id) if story_id else None
        latest_role = str((latest_job or {}).get("role") or "")
        latest_lifecycle = str((latest_job or {}).get("lifecycle") or "")
        if latest_role.startswith("async-validator-") and latest_lifecycle in {
            "queued",
            "running",
            "deferred",
        }:
            continue
        story.pop("pendingCodexReview", None)
        story.pop("pendingCodexReviewStartedAt", None)
        story.pop("pendingCodexReviewQueuedAt", None)
        story["notes"] = (
            "Previous asynchronous Codex review was interrupted before Ralph could "
            "apply the result; builder should re-check the current code and requeue review."
        )
        changed = True
    if changed:
        save_prd(prd)


def restore_pending_codex_reviews_from_deliveries(prd: dict) -> list[str]:
    deliveries = load_async_review_deliveries()
    restored: list[str] = []
    changed = False
    for delivery in deliveries:
        if not isinstance(delivery, dict):
            continue
        delivery_story = delivery.get("story") or {}
        story_id = str(delivery_story.get("id") or delivery.get("story_id") or "")
        if not story_id:
            continue
        story = next(
            (item for item in prd.get("userStories", []) if str(item.get("id") or "") == story_id),
            None,
        )
        if story is None or story.get("passes"):
            continue
        if story.get("pendingCodexReview"):
            continue

        story["pendingCodexReview"] = True
        queued_at = delivery.get("queued_at")
        if queued_at:
            story["pendingCodexReviewQueuedAt"] = queued_at
        if str(delivery.get("job_lifecycle") or "") in {"running", "deferred"}:
            story["pendingCodexReviewStartedAt"] = story.get("pendingCodexReviewStartedAt") or datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        if not story.get("notes") or "interrupted before Ralph could apply the result" in str(story.get("notes") or ""):
            builder_summary = str((delivery.get("builder_result") or {}).get("summary") or "").strip()
            story["notes"] = (
                "Recovered pending Codex async review from persisted delivery."
                if not builder_summary
                else f"Recovered pending Codex async review from persisted delivery; 构建摘要：{builder_summary}"
            )
        restored.append(story_id)
        changed = True

    if changed:
        save_prd(prd)
    return restored


def select_pending_codex_recheck(prd: dict) -> Optional[dict]:
    """Return the highest-priority low-confidence story ready for Codex recheck."""
    now = time.time()
    pending = []
    for story in prd.get("userStories", []):
        if not story.get("passes"):
            continue
        if story.get("requiresCodexReview") is not True:
            continue
        retry_after = float(story.get("codexReviewRetryAfter") or 0)
        if retry_after > now:
            continue
        pending.append(story)

    if not pending:
        return None

    return sorted(pending, key=lambda story: story.get("priority", 9999))[0]


def next_codex_recheck_wait_seconds(prd: dict) -> Optional[int]:
    waits = []
    now = time.time()
    for story in prd.get("userStories", []):
        if story.get("passes") and story.get("requiresCodexReview") is True:
            retry_after = float(story.get("codexReviewRetryAfter") or 0)
            waits.append(max(0, int(retry_after - now)))

    if not waits:
        return None

    return min(waits)


def get_story_index(prd: dict, story_id: str) -> int:
    for index, story in enumerate(prd.get("userStories", [])):
        if story.get("id") == story_id:
            return index

    raise ValueError(f"Story {story_id} not found in prd.json")


def run_command(args: list[str], check: bool = True) -> subprocess.CompletedProcess:
    result = subprocess.run(args, capture_output=True, text=True)
    if check and result.returncode != 0:
        message = result.stderr.strip() or result.stdout.strip()
        raise RuntimeError(f"{' '.join(args)} failed: {message}")
    return result


def get_current_commit_hash() -> str:
    result = run_command(["git", "rev-parse", "HEAD"], check=False)
    if result.returncode != 0:
        return ""
    return result.stdout.strip()


def get_changed_paths() -> set[str]:
    result = run_command(["git", "status", "--short"], check=False)
    paths: set[str] = set()

    for raw_line in result.stdout.splitlines():
        if len(raw_line) < 4:
            continue

        path_part = raw_line[3:]
        if " -> " in path_part:
            path_part = path_part.split(" -> ", 1)[1]
        paths.add(path_part)

    return paths


def get_git_status_entries() -> list[tuple[str, str]]:
    result = run_command(["git", "status", "--short", "--untracked-files=all"], check=False)
    entries: list[tuple[str, str]] = []
    for line in result.stdout.splitlines():
        if len(line) < 4:
            continue
        status = line[:2]
        path = line[3:].strip()
        if " -> " in path:
            path = path.split(" -> ", 1)[1].strip()
        entries.append((status, path))
    return entries


def is_runtime_only_path(path: str) -> bool:
    normalized = path.strip()
    if normalized in HARNESS_INTERNAL_PATHS:
        return True
    if re.match(r"^scripts/ralph/(builder|validator)-result\.[A-Za-z0-9_.-]+\.json$", normalized):
        return True
    if normalized == ".DS_Store":
        return True
    if normalized.endswith(".pyc"):
        return True
    return any(normalized.startswith(prefix) for prefix in RUNTIME_ONLY_PATH_PREFIXES)


def get_non_runtime_dirty_paths() -> list[str]:
    dirty_paths = []
    for _, path in get_git_status_entries():
        if not is_runtime_only_path(path):
            dirty_paths.append(path)
    return sorted(set(dirty_paths))


def seed_git_info_exclude() -> None:
    exclude_file = PROJECT_ROOT / ".git" / "info" / "exclude"
    if not exclude_file.parent.exists():
        return

    existing = set()
    if exclude_file.exists():
        existing = {line.strip() for line in exclude_file.read_text().splitlines() if line.strip()}

    additions = [pattern for pattern in GIT_INIT_EXCLUDE_PATTERNS if pattern not in existing]
    if not additions:
        return

    with exclude_file.open("a") as handle:
        if existing:
            handle.write("\n")
        handle.write("# Ralph bootstrap excludes\n")
        for pattern in additions:
            handle.write(f"{pattern}\n")


def initialize_git_repo_if_needed() -> None:
    if (PROJECT_ROOT / ".git").exists():
        return

    print("[WARN] 项目目录不是 git 仓库，正在初始化...")
    run_command(["git", "init"], check=True)
    seed_git_info_exclude()
    run_command(["git", "add", "-A", "--", "."], check=True)
    staged = run_command(["git", "diff", "--cached", "--name-only"], check=False).stdout.strip()
    if staged:
        run_command(["git", "commit", "-m", "initial commit (auto by ralph)"], check=True)
        print("[WARN] git 仓库已初始化并完成首次提交（已排除常见运行态垃圾文件）。")
    else:
        print("[WARN] git 仓库已初始化，但没有可安全提交的文件。")


def preflight_check_codex() -> bool:
    """预检: 验证 codex CLI 可用。"""
    print("[预检] 测试 codex CLI 可用性...")
    try:
        result = subprocess.run(
            ["codex", "--version"],
            capture_output=True,
            text=True,
            timeout=30,
            cwd=str(PROJECT_ROOT),
        )
        if result.returncode != 0:
            print(f"[预检] 失败! codex CLI 返回退出码 {result.returncode}")
            if result.stderr:
                print(f"  stderr: {result.stderr[:500]}")
            return False
        print(f"[预检] 通过! codex CLI 可用: {result.stdout.strip() or 'version ok'}")
        return True
    except subprocess.TimeoutExpired:
        print("[预检] 失败! codex --version 超时。")
        return False
    except FileNotFoundError:
        print("[预检] 失败! 未找到 codex 命令。")
        return False


def check_git_remote(remote: str) -> tuple[bool, str]:
    result = run_command(["git", "remote", "get-url", remote], check=False)
    if result.returncode != 0:
        return False, f"remote '{remote}' not configured"
    return True, f"{remote} -> {result.stdout.strip()}"


def check_gh_auth() -> tuple[bool, str]:
    gh_check = run_command(["gh", "--version"], check=False)
    if gh_check.returncode != 0:
        return False, "gh CLI not available"

    auth_check = run_command(["gh", "auth", "status"], check=False)
    if auth_check.returncode != 0:
        stderr = (auth_check.stderr or auth_check.stdout or "").strip()
        return False, stderr[:300] or "gh auth invalid"
    return True, "gh auth ok"


def check_base_branch(base_branch: str, remote: str) -> tuple[bool, str]:
    local_check = run_command(["git", "show-ref", "--verify", f"refs/heads/{base_branch}"], check=False)
    if local_check.returncode == 0:
        return True, f"local branch '{base_branch}' exists"

    remote_check = run_command(["git", "show-ref", "--verify", f"refs/remotes/{remote}/{base_branch}"], check=False)
    if remote_check.returncode == 0:
        return True, f"remote branch '{remote}/{base_branch}' exists locally"

    return False, f"base branch '{base_branch}' not found locally"


def configure_run_guards(prd: dict) -> None:
    dirty_paths = get_non_runtime_dirty_paths()
    RUN_GUARDS["dirty_worktree"] = bool(dirty_paths)
    RUN_GUARDS["dirty_paths"] = dirty_paths
    RUN_GUARDS["dirty_reason"] = (
        f"dirty worktree before Ralph run ({len(dirty_paths)} paths)"
        if dirty_paths
        else ""
    )

    github_config = prd.get("github", {}) or {}
    remote = github_config.get("remote", "origin")
    base_branch = github_config.get("baseBranch", "main")

    remote_ok, remote_reason = check_git_remote(remote)
    gh_ok, gh_reason = check_gh_auth()
    base_ok, base_reason = check_base_branch(base_branch, remote) if remote_ok else (False, f"remote '{remote}' not configured")

    RUN_GUARDS["git_remote_ok"] = remote_ok
    RUN_GUARDS["git_remote_reason"] = remote_reason
    RUN_GUARDS["gh_auth_ok"] = gh_ok
    RUN_GUARDS["gh_auth_reason"] = gh_reason
    RUN_GUARDS["base_branch_ok"] = base_ok
    RUN_GUARDS["base_branch_reason"] = base_reason

    if dirty_paths:
        preview = ", ".join(dirty_paths[:8])
        suffix = "..." if len(dirty_paths) > 8 else ""
        print(
            "[预检] 警告: 工作区在 Ralph 启动前已存在未提交改动；"
            "自动 story commit/push/PR 将被禁用，避免把基线脏改动混入 story 提交。"
        )
        print(f"  dirty paths: {preview}{suffix}")

    if not remote_ok:
        print(f"[预检] 警告: {remote_reason}. 即使 story 通过，也不会自动 push。")
    if not gh_ok:
        print(f"[预检] 警告: {gh_reason}. 即使 push 成功，也不会自动创建 PR。")
    if remote_ok and not base_ok:
        print(f"[预检] 警告: {base_reason}. PR 创建将被跳过。")


def compose_prompt(role_prompt_file: Path, context: dict) -> str:
    shared_instructions = SHARED_INSTRUCTION_FILE.read_text()
    role_instructions = role_prompt_file.read_text()
    runtime_context = json.dumps(context, ensure_ascii=False, indent=2)

    return (
        f"{shared_instructions}\n\n"
        f"{role_instructions}\n\n"
        "## Runtime Context\n"
        f"```json\n{runtime_context}\n```\n"
    )


def _stream_pipe(pipe, prefix: str, collector: list[str]) -> None:
    """在独立线程中逐行读取管道并实时打印到 stderr。"""
    try:
        for line in iter(pipe.readline, ""):
            sys.stderr.write(f"  {prefix} {line}")
            sys.stderr.flush()
            collector.append(line)
    except (ValueError, OSError):
        pass


def _parse_claude_output(
    stdout: str,
    returncode: int,
    role_name: str,
    result_file: Path,
    started_at: float,
    legacy_result_file: Optional[Path] = None,
) -> dict:
    """从 claude CLI 的 JSON 输出中提取结构化结果。"""
    import re

    out_text = stdout.strip()

    # 新增：先检查 result_file 是否已被 stop hook 写入 cancel 消息
    # stop hook 会直接写入文件，不经过 stdout
    cancel_markers = ["Cancelled", "stop hook", "Ralph cancelled", "Persistent mode deactivated", "Cancel 完成", "无活跃模式"]

    marker_files = [result_file]
    if legacy_result_file is not None:
        marker_files.append(legacy_result_file)
    marker_content = ""
    for marker_file in marker_files:
        if marker_file.exists() and marker_file.stat().st_mtime >= started_at - 1:
            marker_content += "\n" + marker_file.read_text()
    if marker_content:
        existing_content = marker_content
        if any(marker in existing_content for marker in cancel_markers):
            # result_file 已被 stop hook 写入 cancel 消息，需要检测实际代码改动
            try:
                story_state = load_json_file(STORY_STATE_FILE, {})
                baseline_paths = set(story_state.get("baseline_changed_paths", []))
                current_paths = get_changed_paths()

                # 扩展检测：检查 src/ 下是否有新建但未 tracked 的文件
                # git status --short 对 untracked 目录只显示 "?? dir/"，不显示里面具体文件
                # 需要扫描文件系统检测新建的代码文件
                src_dir = PROJECT_ROOT / "src"
                new_src_files = []
                if src_dir.exists():
                    for f in src_dir.rglob("*"):
                        if f.is_file() and f.suffix in (".ts", ".tsx", ".js", ".jsx", ".json"):
                            rel_path = str(f.relative_to(PROJECT_ROOT))
                            if rel_path not in baseline_paths and rel_path not in HARNESS_INTERNAL_PATHS:
                                new_src_files.append(rel_path)

                new_paths = {
                    path for path in current_paths - baseline_paths
                    if not is_runtime_only_path(path)
                }
                # 合并 git status 检测 + 文件系统扫描
                all_new_paths = new_paths | set(new_src_files)

                if all_new_paths:
                    result = {
                        "status": "done",
                        "summary": (
                            "流程在 stop hook 前已产出代码；"
                            f"检测到新增文件: {sorted(all_new_paths)[:3]}..."
                        ),
                        "files_changed": sorted(all_new_paths),
                        "future_learning": []
                    }
                    result_file.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
                    return result
                else:
                    result = {
                        "status": "interrupted",
                        "summary": "流程被 stop hook 中断，且未检测到代码产出",
                        "blocking_reason": "流程中断，未检测到代码产出",
                        "files_changed": [],
                        "future_learning": []
                    }
                    result_file.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
                    return result
            except Exception as e:
                print(f"[WARN] result_file cancel 检测失败: {e}, 继续解析 stdout")

    if not out_text:
        raise RuntimeError(f"{role_name}: claude 未返回任何输出")

    # 检测 stdout 中是否包含 cancel 消息（同 session 内 stop hook 混入输出）
    if any(marker in out_text for marker in cancel_markers):
        # 同 session 执行时，stop hook 的取消指令混入输出
        # 检查是否有实际代码改动
        try:
            story_state = load_json_file(STORY_STATE_FILE, {})
            baseline_paths = set(story_state.get("baseline_changed_paths", []))
            current_paths = get_changed_paths()
            new_paths = {
                path for path in current_paths - baseline_paths
                if not is_runtime_only_path(path)
            }

            if new_paths:
                result = {
                    "status": "done",
                    "summary": "同一会话内触发 stop hook，但已检测到代码产出",
                    "files_changed": sorted(new_paths),
                    "future_learning": []
                }
                result_file.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
                return result
            else:
                result = {
                    "status": "interrupted",
                    "summary": "检测到取消/中断信号，且未检测到代码产出",
                    "blocking_reason": "流程中断，未检测到代码产出",
                    "files_changed": [],
                    "future_learning": []
                }
                result_file.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
                return result
        except Exception as e:
            # 检测失败，fallback 到原有逻辑
            print(f"[WARN] cancel 消息检测失败: {e}, 继续解析 JSON")

    response_data = None
    try:
        response_data = json.loads(out_text)
    except json.JSONDecodeError:
        pass

    if response_data is None:
        starts = [out_text.find(c) for c in "[{" if out_text.find(c) != -1]
        if starts:
            try:
                response_data = json.loads(out_text[min(starts):])
            except json.JSONDecodeError:
                pass

    if response_data is None:
        for line in reversed(out_text.split("\n")):
            line = line.strip()
            if line and (line.startswith("{") or line.startswith("[")):
                try:
                    response_data = json.loads(line)
                    break
                except json.JSONDecodeError:
                    continue

    if response_data is None:
        raise RuntimeError(
            f"{role_name}: 无法解析 claude 输出为 JSON。"
            f" 输出前 500 字符: {out_text[:500]}"
        )

    if isinstance(response_data, list):
        last_result = None
        last_error = None
        for item in reversed(response_data):
            if isinstance(item, dict):
                if item.get("type") == "error":
                    last_error = (
                        item.get("error", {}).get("message")
                        or item.get("message")
                    )
                elif item.get("type") == "result":
                    last_result = item
                    break
        response_data = (
            last_result
            if last_result
            else (response_data[-1] if response_data else {})
        )
        if last_error and returncode != 0:
            raise RuntimeError(f"{role_name} failed: {last_error}")

    parsed_result = None
    if "structured_output" in response_data:
        parsed_result = response_data["structured_output"]
    elif "result" in response_data and isinstance(response_data["result"], str):
        match = re.search(
            r"```json\s*(.*?)\s*```", response_data["result"], re.DOTALL
        )
        if match:
            try:
                parsed_result = json.loads(match.group(1))
            except json.JSONDecodeError:
                pass
        if parsed_result is None:
            start = response_data["result"].find("{")
            end = response_data["result"].rfind("}")
            if start != -1 and end != -1 and end > start:
                try:
                    parsed_result = json.loads(
                        response_data["result"][start : end + 1]
                    )
                except json.JSONDecodeError:
                    pass
        if parsed_result is None:
            parsed_result = response_data
    else:
        parsed_result = response_data

    for key in ("type", "subtype", "is_error", "session_id", "uuid",
                "duration_ms", "duration_api_ms", "num_turns",
                "total_cost_usd", "usage", "modelUsage",
                "permission_denials", "stop_reason"):
        parsed_result.pop(key, None)

    result_file.write_text(
        json.dumps(parsed_result, ensure_ascii=False, indent=2) + "\n"
    )
    if returncode != 0:
        raise RuntimeError(
            f"{role_name} exited with code {returncode}. "
            f"Output: {json.dumps(parsed_result, ensure_ascii=False)[:500]}"
        )
    return parsed_result


def run_agent_role(
    role_name: str,
    role_prompt_file: Path,
    schema_file: Path,
    result_file: Path,
    context: dict,
    agent: str = "codex",
    timeout: int = TIMEOUT_SECONDS,
    codex_model: Optional[str] = None,
    codex_reasoning: Optional[str] = None,
    allow_rate_limit_wait: bool = True,
) -> dict:
    if allow_rate_limit_wait:
        resume_rate_limit_wait_if_needed(agent)
    context = dict(context)
    req_id = context.get("req_id") or make_req_id(
        context.get("storyId"),
        role_name,
        context.get("attempt"),
    )
    story_id = str(context.get("storyId") or "")
    attempt = context.get("attempt")
    phase = context.get("phase")
    job_result_file = result_file_for_req_id(result_file, req_id)
    context["req_id"] = req_id
    context["job"] = {
        "req_id": req_id,
        "story_id": story_id,
        "attempt": attempt,
        "phase": phase,
        "role": role_name,
        "agent": agent,
        "lifecycle": "queued",
        "result_file": str(job_result_file),
    }
    prompt = compose_prompt(role_prompt_file, context)
    if result_file.exists():
        result_file.unlink()
    if job_result_file.exists():
        job_result_file.unlink()

    if agent == "claude":
        anti_block_prompt = (
            "【关键】你在非交互式自动化 Agent 中运行。"
            "绝对禁止在前台运行任何长时间阻塞型命令"
            "（如 npm run dev / next dev / npx serve / python -m http.server 等）。"
            "如必须启动服务，只能用后台方式：command & 且紧跟 sleep 等待就绪。"
            "违反此规则会导致整个自动化流程永久卡死！"
        )
        cmd = [
            "claude",
            "-p",
            "--dangerously-skip-permissions",
            "--output-format", "json",
            "--append-system-prompt", anti_block_prompt,
            "--json-schema", schema_file.read_text(),
        ]
        cwd = str(PROJECT_ROOT)
    else:
        codex_workspace_root = get_codex_workspace_root()
        cmd = [
            "codex",
            "exec",
            *(
                ["--model", codex_model]
                if codex_model
                else []
            ),
            *(
                ["-c", f'model_reasoning_effort="{codex_reasoning}"']
                if codex_reasoning
                else []
            ),
            *CODEX_EXEC_FLAGS,
            "--skip-git-repo-check",
            "--cd",
            str(codex_workspace_root),
            "--output-schema",
            str(schema_file),
            "--output-last-message",
            str(job_result_file),
            "-",
        ]
        cwd = None

    print(f"\n{'~' * 60}")
    print(
        f"  [{role_name}] 启动 {agent} | req_id={req_id} | "
        f"提示词 {len(prompt)} 字符 | 超时 {timeout}s"
    )
    if agent == "codex":
        print(f"  [{role_name}] Codex workspace alias: {get_codex_workspace_root()} -> {PROJECT_ROOT}")
    print(f"{'~' * 60}")

    start_time = time.time()
    update_agent_job(
        req_id,
        story_id=story_id,
        attempt=attempt,
        phase=phase,
        role=role_name,
        agent=agent,
        lifecycle="running",
        started_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        result_file=str(job_result_file),
    )
    heartbeat_stop = threading.Event()

    def heartbeat():
        while not heartbeat_stop.wait(30):
            elapsed = int(time.time() - start_time)
            print(f"  [{role_name}] ⏳ 仍在运行... ({elapsed}s)")

    heartbeat_thread = threading.Thread(target=heartbeat, daemon=True)
    heartbeat_thread.start()

    try:
        process = subprocess.Popen(
            cmd,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            cwd=cwd,
        )

        try:
            process.stdin.write(prompt)
            process.stdin.close()
        except BrokenPipeError:
            pass

        stderr_lines: list[str] = []
        stderr_thread = threading.Thread(
            target=_stream_pipe,
            args=(process.stderr, f"[{role_name}]", stderr_lines),
            daemon=True,
        )
        stderr_thread.start()

        stdout_chunks: list[str] = []
        def _read_stdout():
            try:
                data = process.stdout.read()
                if data:
                    stdout_chunks.append(data)
            except (ValueError, OSError):
                pass

        stdout_thread = threading.Thread(target=_read_stdout, daemon=True)
        stdout_thread.start()

        live_result = None
        live_result_detected = False
        streamed_result = None
        streamed_result_seen_at = 0.0
        streamed_result_line_count = 0
        streamed_result_quiet_seconds = 45
        deadline = start_time + timeout
        while True:
            if process.poll() is not None:
                break

            try:
                live_result = read_fresh_result_file(job_result_file, start_time, role_name)
                live_result_detected = True
                print(
                    f"  [{role_name}] 检测到结果文件已完成，提前结束子进程等待 | "
                    f"status={live_result.get('status')} | req_id={req_id}"
                )
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=5)
                break
            except (RuntimeError, json.JSONDecodeError):
                pass

            if agent == "codex":
                current_line_count = len(stderr_lines)
                candidate = extract_streamed_structured_result("".join(stderr_lines))
                if candidate is not None:
                    if (
                        streamed_result is None
                        or candidate != streamed_result
                        or current_line_count != streamed_result_line_count
                    ):
                        streamed_result = candidate
                        streamed_result_seen_at = time.time()
                        streamed_result_line_count = current_line_count
                    elif time.time() - streamed_result_seen_at >= streamed_result_quiet_seconds:
                        live_result = dict(streamed_result)
                        live_result["_ralph_stream_fallback"] = {
                            "reason": (
                                "Codex emitted a schema-valid result but the process did not exit; "
                                "accepted after a quiet period with no new stderr activity."
                            ),
                            "quiet_seconds": streamed_result_quiet_seconds,
                        }
                        live_result_detected = True
                        write_json_file(job_result_file, live_result)
                        print(
                            f"  [{role_name}] 检测到 Codex 流式结果且进程静默，提前收口 | "
                            f"status={live_result.get('status')} | req_id={req_id}"
                        )
                        process.terminate()
                        try:
                            process.wait(timeout=5)
                        except subprocess.TimeoutExpired:
                            process.kill()
                            process.wait(timeout=5)
                        break

            if time.time() >= deadline:
                process.kill()
                process.wait()
                elapsed = int(time.time() - start_time)
                update_agent_job(
                    req_id,
                    lifecycle="deferred",
                    finished_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    error=f"{role_name} timed out after {elapsed}s",
                )
                stdout_thread.join(timeout=5)
                stderr_thread.join(timeout=3)
                output = "".join(stdout_chunks)
                stderr_text = "".join(stderr_lines)
                print(f"\n{'!' * 60}")
                print(f"  [{role_name}] 超时! ({elapsed}s > {timeout}s)")
                if stderr_text:
                    print(f"  最后的 stderr (尾部 1500 字符):")
                    for line in stderr_text[-1500:].splitlines():
                        print(f"    {line}")
                if output:
                    print(f"  stdout 预览 (前 500 字符):")
                    print(f"    {output[:500]}")
                print(f"{'!' * 60}")
                combined_error = "\n".join([stderr_text, output])
                if agent == "codex" and is_rate_limit_error(combined_error):
                    wait_seconds = extract_rate_limit_wait_seconds(combined_error)
                    state = save_rate_limit_state(
                        agent=agent,
                        role_name=role_name,
                        reason=combined_error,
                        wait_seconds=wait_seconds,
                    )
                    update_agent_job(
                        req_id,
                        lifecycle="deferred",
                        finished_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        error=f"rate limit deferred for {wait_seconds}s",
                    )
                    if not allow_rate_limit_wait:
                        raise RateLimitError(
                            f"{role_name} hit rate/token limit; deferred for {wait_seconds}s",
                            wait_seconds=wait_seconds,
                        )
                    if int(state.get("wait_count") or 0) > MAX_RATE_LIMIT_WAITS:
                        clear_rate_limit_state()
                        raise RuntimeError(
                            f"{role_name} hit rate/token limit more than "
                            f"{MAX_RATE_LIMIT_WAITS} times; aborting to avoid endless wait."
                        )
                    sleep_until_rate_limit_refresh(state)
                    deactivate_rate_limit_state()
                    print(f"[RateLimit] 额度等待完成，重新执行 {role_name}。")
                    return run_agent_role(
                        role_name,
                        role_prompt_file,
                        schema_file,
                        result_file,
                        context,
                        agent=agent,
                        timeout=timeout,
                        codex_model=codex_model,
                        codex_reasoning=codex_reasoning,
                        allow_rate_limit_wait=allow_rate_limit_wait,
                    )
                raise_recoverable_agent_error(req_id, f"{role_name} timed out after {elapsed}s")

            time.sleep(1)

        stdout_thread.join(timeout=10)
        stderr_thread.join(timeout=5)
        output = "".join(stdout_chunks)
        stderr_text = "".join(stderr_lines)
        elapsed = int(time.time() - start_time)
        returncode = process.returncode

        print(f"\n  [{role_name}] 完成 | {elapsed}s | exit={returncode}")

        if live_result_detected and live_result is not None:
            result = live_result
            result["_ralph_job"] = context["job"] | {
                "lifecycle": result_status_to_lifecycle(result),
                "finished_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            }
            write_json_file(result_file, result)
            update_agent_job(
                req_id,
                lifecycle=result_status_to_lifecycle(result),
                finished_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                result_status=result.get("status"),
                summary=result.get("summary"),
            )
            clear_rate_limit_state()
            return result

        if returncode != 0:
            print(f"\n{'!' * 60}")
            print(f"  [{role_name}] 失败! 退出码={returncode}")
            if stderr_text:
                tail = stderr_text[-2000:]
                print(f"  stderr (尾部 2000 字符):")
                for line in tail.splitlines():
                    print(f"    {line}")
            if output:
                print(f"  stdout (前 1000 字符):")
                print(f"    {output[:1000]}")
            print(f"{'!' * 60}")

            combined_error = "\n".join([stderr_text, output])
            if is_rate_limit_error(combined_error):
                heartbeat_stop.set()
                heartbeat_thread.join(timeout=2)
                wait_seconds = extract_rate_limit_wait_seconds(combined_error)
                state = save_rate_limit_state(
                    agent=agent,
                    role_name=role_name,
                    reason=combined_error,
                    wait_seconds=wait_seconds,
                )
                update_agent_job(
                    req_id,
                    lifecycle="deferred",
                    finished_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    error=f"rate limit deferred for {wait_seconds}s",
                )
                if not allow_rate_limit_wait:
                    raise RateLimitError(
                        f"{role_name} hit rate/token limit; deferred for {wait_seconds}s",
                        wait_seconds=wait_seconds,
                    )
                if int(state.get("wait_count") or 0) > MAX_RATE_LIMIT_WAITS:
                    clear_rate_limit_state()
                    raise RuntimeError(
                        f"{role_name} hit rate/token limit more than "
                        f"{MAX_RATE_LIMIT_WAITS} times; aborting to avoid endless wait."
                    )

                sleep_until_rate_limit_refresh(state)
                deactivate_rate_limit_state()
                print(f"[RateLimit] 额度等待完成，重新执行 {role_name}。")
                return run_agent_role(
                    role_name,
                    role_prompt_file,
                    schema_file,
                    result_file,
                    context,
                    agent=agent,
                    timeout=timeout,
                    codex_model=codex_model,
                    codex_reasoning=codex_reasoning,
                    allow_rate_limit_wait=allow_rate_limit_wait,
                )

        if agent == "claude":
            result = _parse_claude_output(
                output,
                returncode,
                role_name,
                job_result_file,
                start_time,
                legacy_result_file=result_file,
            )
            read_fresh_result_file(job_result_file, start_time, role_name)
            result["_ralph_job"] = context["job"] | {
                "lifecycle": result_status_to_lifecycle(result),
                "finished_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            }
            write_json_file(result_file, result)
            update_agent_job(
                req_id,
                lifecycle=result_status_to_lifecycle(result),
                finished_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                result_status=result.get("status"),
                summary=result.get("summary"),
            )
            clear_rate_limit_state()
            return result
        else:
            if returncode != 0:
                message = f"{role_name} exited with code {returncode}"
                if is_recoverable_agent_error("\n".join([message, stderr_text, output])):
                    raise_recoverable_agent_error(req_id, message)
                update_agent_job(
                    req_id,
                    lifecycle="failed",
                    finished_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    error=message,
                )
                raise RuntimeError(message)
            result = read_fresh_result_file(job_result_file, start_time, role_name)
            result["_ralph_job"] = context["job"] | {
                "lifecycle": result_status_to_lifecycle(result),
                "finished_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            }
            write_json_file(result_file, result)
            update_agent_job(
                req_id,
                lifecycle=result_status_to_lifecycle(result),
                finished_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                result_status=result.get("status"),
                summary=result.get("summary"),
            )
            clear_rate_limit_state()
            return result

    except json.JSONDecodeError as exc:
        raise_recoverable_agent_error(req_id, f"{role_name} output is not valid JSON: {exc}")
    except RateLimitError:
        raise
    except RecoverableAgentError:
        raise
    except Exception as exc:
        current_job = load_agent_jobs().get("jobs", {}).get(req_id, {})
        if current_job.get("lifecycle") not in {"deferred", "interrupted"}:
            message = str(exc)
            if is_recoverable_agent_error(message):
                mark_agent_job_interrupted(req_id, message)
            else:
                update_agent_job(
                    req_id,
                    lifecycle="failed",
                    finished_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    error=message,
                )
        if is_recoverable_agent_error(str(exc)):
            raise RecoverableAgentError(str(exc)) from exc
        raise
    finally:
        heartbeat_stop.set()
        heartbeat_thread.join(timeout=2)


def update_story_state(payload: dict) -> None:
    write_json_file(STORY_STATE_FILE, payload)


def empty_review_queue(story_id: Optional[str] = None) -> dict:
    return {
        "active_story_id": story_id,
        "updated_at": None,
        "builder_summary": None,
        "validator_summary": None,
        "items": [],
    }


def normalize_review_queue_for_story(story_id: str, queue: dict) -> dict:
    normalized = empty_review_queue(story_id)
    normalized["updated_at"] = queue.get("updated_at")
    normalized["builder_summary"] = queue.get("builder_summary")
    normalized["validator_summary"] = queue.get("validator_summary")
    normalized["items"] = [
        item
        for item in _ensure_list(queue.get("items", []))
        if isinstance(item, dict)
    ]
    return normalized


def load_review_queues() -> dict[str, dict]:
    payload = load_json_file(REVIEW_QUEUES_FILE, {"queues": {}})
    queues = payload.get("queues", {}) if isinstance(payload, dict) else {}
    if not isinstance(queues, dict):
        queues = {}

    normalized: dict[str, dict] = {}
    for story_id, queue in queues.items():
        if not story_id or not isinstance(queue, dict):
            continue
        normalized[str(story_id)] = normalize_review_queue_for_story(str(story_id), queue)

    legacy_queue = load_json_file(REVIEW_QUEUE_FILE, empty_review_queue())
    legacy_story_id = legacy_queue.get("active_story_id")
    if legacy_story_id and legacy_queue.get("items") and str(legacy_story_id) not in normalized:
        normalized[str(legacy_story_id)] = normalize_review_queue_for_story(
            str(legacy_story_id),
            legacy_queue,
        )

    return normalized


def save_review_queues(queues: dict[str, dict]) -> None:
    write_json_file(
        REVIEW_QUEUES_FILE,
        {
            "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "queues": queues,
        },
    )


def load_review_queue_for_story(story_id: str) -> dict:
    return load_review_queues().get(story_id, empty_review_queue(story_id))


def sync_review_queue_window_for_story(story_id: str) -> dict:
    queue = load_review_queue_for_story(story_id)
    if not queue.get("items"):
        queue = empty_review_queue(story_id)
    write_json_file(REVIEW_QUEUE_FILE, queue)
    return queue


def load_review_queue() -> dict:
    return load_json_file(
        REVIEW_QUEUE_FILE,
        empty_review_queue(),
    )


def normalize_review_item_for_queue(story_id: str, item: dict, index: int) -> dict:
    normalized = dict(item)
    normalized.setdefault("id", f"{story_id}-review-{index}")
    normalized["story_id"] = story_id
    normalized["status"] = "open"
    return normalized


def review_item_signature(item: dict) -> str:
    parts = [
        str(item.get("file") or ""),
        str(item.get("line") or ""),
        str(item.get("problem") or "").strip().lower(),
        str(item.get("acceptance_check") or "").strip().lower(),
    ]
    return hashlib.sha1("\n".join(parts).encode("utf-8")).hexdigest()


def severity_rank(item: dict) -> int:
    return {"critical": 4, "high": 3, "medium": 2, "low": 1}.get(
        str(item.get("severity") or "low"),
        1,
    )


def load_review_results() -> dict:
    payload = load_json_file(REVIEW_RESULTS_FILE, {"results": []})
    if not isinstance(payload, dict):
        return {"results": []}
    results = payload.get("results", [])
    return {"results": [result for result in results if isinstance(result, dict)]}


def save_review_results(payload: dict) -> None:
    write_json_file(
        REVIEW_RESULTS_FILE,
        {
            "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "results": payload.get("results", []),
        },
    )


def persist_review_result(story: dict, validator_result: dict, builder_result: dict) -> dict:
    story_id = str(story.get("id") or "")
    raw_job = validator_result.get("_ralph_job")
    job = raw_job if isinstance(raw_job, dict) else {}
    result_id = str(job.get("req_id") or make_req_id(story_id, "review-result", job.get("attempt") or "0"))
    entry = {
        "id": result_id,
        "story_id": story_id,
        "attempt": job.get("attempt"),
        "validator_agent": validator_result.get("validator_agent") or job.get("agent") or "unknown",
        "validation_confidence": validator_result.get("validation_confidence"),
        "status": validator_result.get("status"),
        "summary": validator_result.get("summary"),
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "builder_summary": builder_result.get("summary"),
        "review_items": _ensure_list(validator_result.get("review_items", [])),
    }
    payload = load_review_results()
    results = [result for result in payload["results"] if result.get("id") != result_id]
    results.append(entry)
    payload["results"] = results[-200:]
    save_review_results(payload)
    return entry


def review_results_for_scope(story_id: str, attempt: object) -> list[dict]:
    scoped_results = []
    for result in load_review_results().get("results", []):
        if result.get("story_id") != story_id:
            continue
        if result.get("attempt") != attempt:
            continue
        scoped_results.append(result)
    return scoped_results


def build_deterministic_review_aggregation(story: dict, review_results: list[dict]) -> dict:
    story_id = str(story.get("id") or "")
    open_by_signature: dict[str, dict] = {}
    duplicate_items = []
    source_result_ids = [str(result.get("id") or "") for result in review_results]

    for result in review_results:
        result_id = str(result.get("id") or "")
        for index, item in enumerate(_ensure_list(result.get("review_items", [])), start=1):
            if not isinstance(item, dict):
                continue
            normalized = normalize_review_item_for_queue(story_id, item, index)
            normalized["source_result_ids"] = [result_id]
            normalized["aggregation_reason"] = "kept by deterministic aggregation"
            signature = review_item_signature(normalized)
            existing = open_by_signature.get(signature)
            if existing is None:
                open_by_signature[signature] = normalized
                continue
            existing_sources = _ensure_list(existing.get("source_result_ids", []))
            existing["source_result_ids"] = list(dict.fromkeys(existing_sources + [result_id]))
            if severity_rank(normalized) > severity_rank(existing):
                duplicate_items.append(existing)
                open_by_signature[signature] = normalized
            else:
                duplicate_items.append(normalized)

    open_items = list(open_by_signature.values())
    return {
        "story_id": story_id,
        "status": "open" if open_items else "clear",
        "summary": f"Review aggregation kept {len(open_items)} open item(s).",
        "source_result_ids": source_result_ids,
        "open_items": open_items,
        "stale_items": [],
        "duplicate_items": duplicate_items,
        "conflicts": [],
        "hard_blocker": False,
        "blocking_reason": None,
        "mode": "deterministic",
        "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }


def aggregation_preserves_fallback_items(aggregation: dict, fallback: dict) -> bool:
    fallback_items = _ensure_list(fallback.get("open_items", []))
    if not fallback_items:
        return True
    aggregated_by_signature = {
        review_item_signature(item): item
        for item in _ensure_list(aggregation.get("open_items", []))
        if isinstance(item, dict)
    }
    for fallback_item in fallback_items:
        if not isinstance(fallback_item, dict):
            continue
        aggregated_item = aggregated_by_signature.get(review_item_signature(fallback_item))
        if aggregated_item is None:
            return False
        if severity_rank(aggregated_item) < severity_rank(fallback_item):
            return False
    return True


def run_review_aggregator(story: dict, validator_result: dict, builder_result: dict) -> dict:
    current_review_result = persist_review_result(story, validator_result, builder_result)
    scoped_review_results = review_results_for_scope(
        current_review_result["story_id"],
        current_review_result.get("attempt"),
    )
    fallback = build_deterministic_review_aggregation(story, scoped_review_results)
    if (
        REVIEW_AGGREGATOR_AGENT in {"", "off", "none", "false", "0"}
        or not REVIEW_AGGREGATOR_PROMPT_FILE.exists()
        or not REVIEW_AGGREGATOR_SCHEMA_FILE.exists()
    ):
        write_json_file(REVIEW_AGGREGATION_FILE, fallback)
        return fallback

    context = {
        "storyId": story.get("id"),
        "attempt": current_review_result.get("attempt") or "aggregation",
        "phase": "review_aggregation",
        "story": story,
        "builder_result": builder_result,
        "current_validator_result": validator_result,
        "review_results": scoped_review_results,
        "fallback_aggregation": fallback,
    }
    try:
        aggregation = run_agent_role(
            "review-aggregator",
            REVIEW_AGGREGATOR_PROMPT_FILE,
            REVIEW_AGGREGATOR_SCHEMA_FILE,
            REVIEW_AGGREGATION_FILE,
            context,
            agent=REVIEW_AGGREGATOR_AGENT,
            timeout=min(TIMEOUT_SECONDS, 300),
            codex_model=CODEX_REVIEW_MODEL if REVIEW_AGGREGATOR_AGENT == "codex" else None,
            codex_reasoning=CODEX_REVIEW_REASONING if REVIEW_AGGREGATOR_AGENT == "codex" else None,
            allow_rate_limit_wait=False,
        )
    except Exception as exc:
        fallback["summary"] = f"Review aggregator fallback used: {exc}"
        write_json_file(REVIEW_AGGREGATION_FILE, fallback)
        return fallback

    if not aggregation_preserves_fallback_items(aggregation, fallback):
        aggregation = fallback
        aggregation["summary"] = "Review aggregator did not preserve fallback findings; conservative fallback kept validator items."
    aggregation["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    write_json_file(REVIEW_AGGREGATION_FILE, aggregation)
    return aggregation


def write_review_queue_for_story(story: dict, validator_result: dict, builder_result: dict) -> None:
    aggregation = run_review_aggregator(story, validator_result, builder_result)
    normalized_items = []
    for index, item in enumerate(_ensure_list(aggregation.get("open_items", [])), start=1):
        if isinstance(item, dict):
            normalized_items.append(normalize_review_item_for_queue(story["id"], item, index))

    queue = {
        "active_story_id": story["id"],
        "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "builder_summary": builder_result.get("summary"),
        "validator_summary": aggregation.get("summary") or validator_result.get("summary"),
        "aggregation_status": aggregation.get("status"),
        "aggregation_source_result_ids": aggregation.get("source_result_ids", []),
        "items": normalized_items,
    }
    queues = load_review_queues()
    queues[story["id"]] = queue
    save_review_queues(queues)
    write_json_file(REVIEW_QUEUE_FILE, queue)


def clear_review_queue_for_story(story: dict) -> None:
    queues = load_review_queues()
    if story["id"] in queues:
        queues.pop(story["id"], None)
        save_review_queues(queues)

    queue = load_review_queue()
    if queue.get("active_story_id") == story["id"]:
        write_json_file(REVIEW_QUEUE_FILE, empty_review_queue())


def last_validation_from_review_queue(story: dict) -> Optional[dict]:
    queue = load_review_queue_for_story(story.get("id", ""))

    items = queue.get("items") or []
    if not items:
        return None

    return {
        "status": "retry",
        "summary": queue.get("validator_summary") or "Pending Codex review items",
        "checks": [],
        "review_items": items,
        "fix_hints": [
            item.get("fix_direction", "")
            for item in items
            if item.get("fix_direction")
        ],
        "blocking_reason": None,
    }


def build_story_context(
    story: dict,
    attempt: int,
    baseline_changed_paths: set[str],
    builder_result: Optional[dict] = None,
    last_validation: Optional[dict] = None,
    phase: str = "building",
    builder_agent: str = "claude",
    validator_agent: str = "codex",
) -> dict:
    review_queue = sync_review_queue_window_for_story(story["id"])
    return {
        "storyId": story["id"],
        "attempt": attempt,
        "maxAttempts": MAX_STORY_ATTEMPTS,
        "phase": phase,
        "agents": {
            "builder": builder_agent,
            "validator": validator_agent,
        },
        "story": story,
        "baseline_changed_paths": sorted(baseline_changed_paths),
        "builder_result": builder_result,
        "last_validation": last_validation,
        "paths": {
            "project_root": str(PROJECT_ROOT),
            "codex_workspace_root": str(get_codex_workspace_root()),
            "prd": str(PRD_FILE),
            "progress": str(PROGRESS_FILE),
            "story_state": str(STORY_STATE_FILE),
            "review_queue": str(REVIEW_QUEUE_FILE),
        },
        "review_queue": review_queue,
    }


def ensure_result_summary(result: dict, role_name: str) -> dict:
    summary = str(result.get("summary") or "").strip()
    details = str(result.get("details") or "").strip()
    blocking_reason = str(result.get("blocking_reason") or "").strip()
    files_changed = _ensure_list(result.get("files_changed", []))
    review_items = _ensure_list(result.get("review_items", []))
    checks = _ensure_list(result.get("checks", []))
    status = str(result.get("status") or result.get("verdict") or "").strip()

    if summary and summary != "No summary provided":
        return result
    if details:
        result["summary"] = details
        return result
    if blocking_reason:
        result["summary"] = blocking_reason
        return result

    if status == "pass":
        if checks:
            pass_checks = sum(
                1
                for check in checks
                if isinstance(check, dict) and check.get("status") == "pass"
            )
            result["summary"] = f"{role_name} 已通过验证（{pass_checks}/{len(checks)} 项检查通过）"
        else:
            result["summary"] = f"{role_name} 已通过验证"
        return result

    if status == "done":
        if files_changed:
            result["summary"] = f"{role_name} 已完成并检测到 {len(files_changed)} 个改动文件"
        else:
            result["summary"] = f"{role_name} 已完成，但未返回摘要"
        return result

    if status == "retry":
        result["summary"] = f"{role_name} 需要重试，但未返回明确摘要"
        return result

    if status == "blocked":
        if review_items:
            result["summary"] = f"{role_name} 被阻塞，并产出 {len(review_items)} 条待修复项"
        else:
            result["summary"] = f"{role_name} 被阻塞，但未返回明确摘要"
        return result

    if status == "interrupted":
        result["summary"] = f"{role_name} 被中断，未检测到可继续交付的结果"
        return result

    if status in {"validator_timeout", "validator_deferred"}:
        result["summary"] = f"{role_name} 暂未完成审核，等待重试"
        return result

    result["summary"] = f"{role_name} 未返回可读摘要"
    return result


def normalize_validator_result(validator_result: dict) -> dict:
    if "status" not in validator_result:
        validator_result["status"] = validator_result.get("verdict", "blocked")
    if "blocking_reason" not in validator_result:
        validator_result["blocking_reason"] = None
    if "review_items" not in validator_result:
        validator_result["review_items"] = []
    if "checks" not in validator_result:
        validator_result["checks"] = []
    if "fix_hints" not in validator_result:
        validator_result["fix_hints"] = []
    if "hard_blocker" not in validator_result:
        validator_result["hard_blocker"] = False
    if "blocking_category" not in validator_result:
        validator_result["blocking_category"] = None

    for check in validator_result.get("checks", []):
        if "name" not in check:
            check["name"] = check.get("criterion", "Unnamed check")
        if "status" not in check:
            passed = check.get("passed")
            if passed is True:
                check["status"] = "pass"
            elif passed is False:
                check["status"] = "fail"
            else:
                check["status"] = "skipped"
        if "details" not in check:
            check["details"] = check.get("evidence", "No details provided")

    validator_result = ensure_result_summary(validator_result, "validator")

    if should_retry_validator_block(validator_result):
        validator_result["status"] = "retry"
        validator_result["blocking_reason"] = None
        validator_result["summary"] = (
            "validator returned blocked with actionable review_items; converted to retry"
        )

    if should_defer_validator_block(validator_result):
        original_note = validator_block_note(validator_result)
        validator_result["status"] = "validator_deferred"
        validator_result["blocking_reason"] = None
        validator_result["hard_blocker"] = False
        validator_result["blocking_category"] = None
        validator_result["_ralph_deferred_block_note"] = original_note[:1000]
        if original_note:
            validator_result["summary"] = (
                "validator returned blocked without review_items or an explicit hard blocker; "
                f"deferred for retry. Last note: {original_note[:500]}"
            )
        else:
            validator_result["summary"] = (
                "validator returned blocked without review_items or an explicit hard blocker; "
                "deferred for retry"
            )

    return validator_result


def has_actionable_review_items(validator_result: dict) -> bool:
    return bool(_ensure_list(validator_result.get("review_items", [])))


def append_progress_entry(
    story: dict,
    status: str,
    summary: str,
    files_changed: list[str],
    learnings: list[str],
    validator_result: Optional[dict] = None,
) -> None:
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    lines = [
        f"## [{timestamp}] - [{story['id']}] ({status})",
        f"- {summary}",
        "- 更改的文件",
    ]

    if isinstance(files_changed, str):
        files_changed = [files_changed]
    for path in files_changed:
        if isinstance(path, str) and len(path) > 1:
            lines.append(f"  - {path}")

    if validator_result is not None:
        lines.append("- 验证结果")
        lines.append(f"  - {validator_result['summary']}")
        for check in validator_result.get("checks", []):
            lines.append(
                f"  - {check['name']}: {check['status']} - {check['details']}"
            )
        review_items = validator_result.get("review_items") or []
        if review_items:
            review_label = validator_result.get("review_label") or "Codex Review Items"
            lines.append(f"- {review_label}")
            for item in review_items:
                location = item.get("file") or "unknown file"
                if item.get("line") is not None:
                    location = f"{location}:{item['line']}"
                lines.append(
                    f"  - [{item.get('severity', 'medium')}] {location} - "
                    f"{item.get('problem', 'No problem text')} | "
                    f"方向: {item.get('fix_direction', 'No fix direction')}"
                )

    lines.append("- **未来迭代的学习：**")
    if learnings:
        if isinstance(learnings, str):
            learnings = [learnings]
        for learning in learnings:
            if isinstance(learning, str) and len(learning) > 1:
                lines.append(f"  - {learning}")
    else:
        lines.append("  - 无")
    lines.append("---")

    with PROGRESS_FILE.open("a") as handle:
        handle.write("\n".join(lines) + "\n")


def mark_story_passed(prd: dict, story_id: str, note: str) -> None:
    story_index = get_story_index(prd, story_id)
    prd["userStories"][story_index]["passes"] = True
    prd["userStories"][story_index]["notes"] = note
    prd["userStories"][story_index]["blocked"] = False
    prd["userStories"][story_index].pop("pendingCodexReview", None)
    prd["userStories"][story_index].pop("pendingCodexReviewStartedAt", None)
    prd["userStories"][story_index].pop("pendingCodexReviewQueuedAt", None)
    prd["userStories"][story_index].pop("requiresCodexReview", None)
    prd["userStories"][story_index].pop("validationConfidence", None)
    prd["userStories"][story_index].pop("validatedBy", None)
    prd["userStories"][story_index].pop("codexReviewDeferredReason", None)
    prd["userStories"][story_index].pop("codexReviewRetryAfter", None)
    prd["userStories"][story_index].pop("codexReviewRetryAfterReadable", None)
    prd["userStories"][story_index].pop("lowConfidenceValidatedAt", None)
    prd["userStories"][story_index].pop("interrupted", None)
    prd["userStories"][story_index].pop("interruptedAt", None)
    prd["userStories"][story_index].pop("validatorDeferred", None)
    prd["userStories"][story_index].pop("validatorDeferredReason", None)
    prd["userStories"][story_index].pop("validatorRetryAfter", None)
    prd["userStories"][story_index].pop("validatorRetryAfterReadable", None)
    prd["userStories"][story_index]["codexReviewedAt"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    save_prd(prd)


def mark_story_pending_codex_review(prd: dict, story_id: str, note: str) -> None:
    story_index = get_story_index(prd, story_id)
    prd["userStories"][story_index]["passes"] = False
    prd["userStories"][story_index]["notes"] = note
    prd["userStories"][story_index]["blocked"] = False
    prd["userStories"][story_index]["pendingCodexReview"] = True
    prd["userStories"][story_index].pop("interrupted", None)
    prd["userStories"][story_index].pop("interruptedAt", None)
    prd["userStories"][story_index].pop("validatorDeferred", None)
    prd["userStories"][story_index].pop("validatorDeferredReason", None)
    prd["userStories"][story_index].pop("validatorRetryAfter", None)
    prd["userStories"][story_index].pop("validatorRetryAfterReadable", None)
    prd["userStories"][story_index]["pendingCodexReviewQueuedAt"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    save_prd(prd)


def mark_story_codex_review_started(prd: dict, story_id: str) -> None:
    story_index = get_story_index(prd, story_id)
    prd["userStories"][story_index]["blocked"] = False
    prd["userStories"][story_index]["pendingCodexReview"] = True
    prd["userStories"][story_index]["pendingCodexReviewStartedAt"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    save_prd(prd)


def mark_story_retry_requested(prd: dict, story_id: str, note: str) -> None:
    story_index = get_story_index(prd, story_id)
    story = prd["userStories"][story_index]
    story["passes"] = False
    story["notes"] = note
    story["blocked"] = False
    story.pop("interrupted", None)
    story.pop("validatorDeferred", None)
    story.pop("validatorDeferredReason", None)
    story.pop("validatorRetryAfter", None)
    story.pop("validatorRetryAfterReadable", None)
    story["retryCount"] = int(story.get("retryCount") or 0) + 1
    story.pop("pendingCodexReview", None)
    story.pop("pendingCodexReviewStartedAt", None)
    story.pop("pendingCodexReviewQueuedAt", None)
    save_prd(prd)


def mark_story_validator_deferred(
    prd: dict,
    story_id: str,
    note: str,
    retry_after_seconds: int = 300,
) -> None:
    story_index = get_story_index(prd, story_id)
    story = prd["userStories"][story_index]
    retry_after = time.time() + max(5, retry_after_seconds)
    story["passes"] = False
    story["notes"] = note
    story["blocked"] = False
    story["pendingCodexReview"] = True
    story["validatorDeferred"] = True
    story["validatorDeferredReason"] = note[-1000:]
    story["validatorRetryAfter"] = retry_after
    story["validatorRetryAfterReadable"] = datetime.fromtimestamp(retry_after).strftime("%Y-%m-%d %H:%M:%S")
    story.pop("interrupted", None)
    save_prd(prd)


def mark_story_interrupted(prd: dict, story_id: str, note: str) -> None:
    story_index = get_story_index(prd, story_id)
    story = prd["userStories"][story_index]
    story["passes"] = False
    story["notes"] = note
    story["blocked"] = False
    story["interrupted"] = True
    story["interruptedAt"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    story.pop("pendingCodexReview", None)
    story.pop("pendingCodexReviewStartedAt", None)
    story.pop("pendingCodexReviewQueuedAt", None)
    save_prd(prd)


def mark_story_low_confidence_passed(
    prd: dict,
    story_id: str,
    note: str,
    deferred_reason: str,
    retry_after_seconds: int,
) -> None:
    story_index = get_story_index(prd, story_id)
    retry_after = time.time() + max(60, retry_after_seconds)
    prd["userStories"][story_index]["passes"] = True
    prd["userStories"][story_index]["notes"] = note
    prd["userStories"][story_index]["blocked"] = False
    prd["userStories"][story_index].pop("interrupted", None)
    prd["userStories"][story_index].pop("validatorDeferred", None)
    prd["userStories"][story_index].pop("validatorDeferredReason", None)
    prd["userStories"][story_index].pop("validatorRetryAfter", None)
    prd["userStories"][story_index].pop("validatorRetryAfterReadable", None)
    prd["userStories"][story_index].pop("pendingCodexReview", None)
    prd["userStories"][story_index].pop("pendingCodexReviewStartedAt", None)
    prd["userStories"][story_index].pop("pendingCodexReviewQueuedAt", None)
    prd["userStories"][story_index]["requiresCodexReview"] = True
    prd["userStories"][story_index]["validationConfidence"] = "low"
    prd["userStories"][story_index]["validatedBy"] = "claude-fallback"
    prd["userStories"][story_index]["codexReviewDeferredReason"] = deferred_reason[-1000:]
    prd["userStories"][story_index]["codexReviewRetryAfter"] = retry_after
    prd["userStories"][story_index]["codexReviewRetryAfterReadable"] = datetime.fromtimestamp(
        retry_after
    ).strftime("%Y-%m-%d %H:%M:%S")
    prd["userStories"][story_index]["lowConfidenceValidatedAt"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    save_prd(prd)


def defer_story_codex_recheck(
    prd: dict,
    story_id: str,
    reason: str,
    retry_after_seconds: int,
) -> None:
    story_index = get_story_index(prd, story_id)
    retry_after = time.time() + max(60, retry_after_seconds)
    prd["userStories"][story_index]["requiresCodexReview"] = True
    prd["userStories"][story_index]["validationConfidence"] = "low"
    prd["userStories"][story_index]["codexReviewDeferredReason"] = reason[-1000:]
    prd["userStories"][story_index]["codexReviewRetryAfter"] = retry_after
    prd["userStories"][story_index]["codexReviewRetryAfterReadable"] = datetime.fromtimestamp(
        retry_after
    ).strftime("%Y-%m-%d %H:%M:%S")
    save_prd(prd)


def reopen_story_after_codex_recheck(prd: dict, story_id: str, note: str) -> None:
    story_index = get_story_index(prd, story_id)
    prd["userStories"][story_index]["passes"] = False
    prd["userStories"][story_index]["notes"] = note
    prd["userStories"][story_index]["blocked"] = False
    prd["userStories"][story_index].pop("pendingCodexReview", None)
    prd["userStories"][story_index].pop("pendingCodexReviewStartedAt", None)
    prd["userStories"][story_index].pop("pendingCodexReviewQueuedAt", None)
    prd["userStories"][story_index].pop("requiresCodexReview", None)
    prd["userStories"][story_index].pop("validationConfidence", None)
    prd["userStories"][story_index].pop("validatedBy", None)
    prd["userStories"][story_index].pop("codexReviewDeferredReason", None)
    prd["userStories"][story_index].pop("codexReviewRetryAfter", None)
    prd["userStories"][story_index].pop("codexReviewRetryAfterReadable", None)
    save_prd(prd)


def mark_story_blocked(prd: dict, story_id: str, note: str) -> None:
    story_index = get_story_index(prd, story_id)
    prd["userStories"][story_index]["passes"] = False
    prd["userStories"][story_index]["notes"] = note
    prd["userStories"][story_index]["blocked"] = True
    prd["userStories"][story_index].pop("pendingCodexReview", None)
    prd["userStories"][story_index].pop("pendingCodexReviewStartedAt", None)
    prd["userStories"][story_index].pop("pendingCodexReviewQueuedAt", None)
    prd["userStories"][story_index].pop("interrupted", None)
    prd["userStories"][story_index].pop("validatorDeferred", None)
    prd["userStories"][story_index].pop("validatorDeferredReason", None)
    prd["userStories"][story_index].pop("validatorRetryAfter", None)
    prd["userStories"][story_index].pop("validatorRetryAfterReadable", None)
    save_prd(prd)


def recover_story_retry_requested(prd: dict, story_id: str, note: str) -> None:
    story_index = get_story_index(prd, story_id)
    story = prd["userStories"][story_index]
    story["passes"] = False
    story["notes"] = note
    story["blocked"] = False
    story.pop("pendingCodexReview", None)
    story.pop("pendingCodexReviewStartedAt", None)
    story.pop("pendingCodexReviewQueuedAt", None)
    story.pop("interrupted", None)
    story.pop("interruptedAt", None)
    story.pop("validatorDeferred", None)
    story.pop("validatorDeferredReason", None)
    story.pop("validatorRetryAfter", None)
    story.pop("validatorRetryAfterReadable", None)
    save_prd(prd)


def recover_story_from_stale_state(
    prd: dict,
    story_id: str,
    progress_entries: list[dict],
) -> Optional[str]:
    story = prd["userStories"][get_story_index(prd, story_id)]
    queue = load_review_queue_for_story(story_id)
    pending_delivery_exists = has_pending_delivery_for_story(story_id)
    latest_job = latest_job_for_story(story_id)
    latest_progress = latest_progress_entry_for_story(
        progress_entries,
        story_id,
        prefer_meaningful=True,
    )
    note = str(story.get("notes") or "")

    should_recover = (
        bool(story.get("blocked"))
        or bool(story.get("interrupted"))
        or (
            not story.get("passes")
            and not note
            and latest_job is not None
            and latest_job.get("lifecycle") in {"deferred", "interrupted"}
        )
    )
    if (story.get("pendingCodexReview") and pending_delivery_exists) or story.get("passes"):
        return None

    if not should_recover:
        return None

    if queue.get("items"):
        recover_story_retry_requested(
            prd,
            story_id,
            queue.get("validator_summary")
            or f"Recovered pending review items for {story_id}.",
        )
        return "retry-from-review-queue"

    if latest_job is not None:
        lifecycle = str(latest_job.get("lifecycle") or "")
        role = str(latest_job.get("role") or "")
        job_note = str(
            latest_job.get("summary")
            or latest_job.get("error")
            or ""
        ).strip()

        if lifecycle == "pass" and str(latest_job.get("result_status") or "") == "pass":
            mark_story_passed(prd, story_id, job_note or f"Recovered pass result for {story_id}.")
            return "passed-from-job"
        if lifecycle == "retry":
            if "timed out" in job_note.lower() or "validator failed" in job_note.lower():
                mark_story_interrupted(prd, story_id, job_note or "Previous validator timed out; safe to rerun.")
                return "interrupted-from-job-timeout"
            recover_story_retry_requested(prd, story_id, job_note or f"Recovered retry request for {story_id}.")
            return "retry-from-job"
        if lifecycle == "deferred":
            if "validator" in role:
                mark_story_interrupted(
                    prd,
                    story_id,
                    job_note or "Previous validator timed out or was deferred; safe to rerun.",
                )
                return "interrupted-from-validator-deferred-job"
            mark_story_interrupted(
                prd,
                story_id,
                job_note or "Previous builder timed out; safe to rerun.",
            )
            return "interrupted-from-builder-deferred-job"
        if lifecycle == "interrupted":
            mark_story_interrupted(
                prd,
                story_id,
                job_note or "Previous run was interrupted; safe to rerun.",
            )
            return "interrupted-from-job"
        if lifecycle == "pass":
            mark_story_interrupted(
                prd,
                story_id,
                (
                    "Previous builder completed, but the story state was later overwritten "
                    "by a low-signal interruption; safe to rerun validation."
                ),
            )
            return "interrupted-after-builder-pass"

    if latest_progress is not None:
        progress_status = str(latest_progress.get("status") or "")
        progress_note = str(latest_progress.get("summary") or "").strip()

        if progress_status in PROGRESS_PASSED_STATUSES:
            mark_story_passed(prd, story_id, progress_note or f"Recovered pass result for {story_id}.")
            return "passed-from-progress"
        if progress_status in PROGRESS_DEFERRED_STATUSES:
            mark_story_interrupted(
                prd,
                story_id,
                progress_note or "Previous validator deferred; safe to rerun.",
            )
            return "interrupted-from-progress-deferred"
        if progress_status in PROGRESS_RETRY_STATUSES:
            if "timed out" in progress_note.lower() or "validator failed" in progress_note.lower():
                mark_story_interrupted(
                    prd,
                    story_id,
                    progress_note or "Previous validator timed out; safe to rerun.",
                )
                return "interrupted-from-progress-timeout"
            recover_story_retry_requested(
                prd,
                story_id,
                progress_note or f"Recovered retry request for {story_id}.",
            )
            return "retry-from-progress"
        if progress_status == "pending-codex-review":
            if story.get("pendingCodexReview") or pending_delivery_exists:
                return None
            mark_story_interrupted(
                prd,
                story_id,
                "Previous build completed, but the follow-up review state was overwritten; safe to rerun this story.",
            )
            return "interrupted-from-stale-pending-review"
        if progress_status in {"blocked", "interrupted"} and is_low_signal_block_note(progress_note):
            mark_story_interrupted(prd, story_id, progress_note)
            return "interrupted-from-low-signal-progress"

    if story.get("blocked") and is_low_signal_block_note(note):
        mark_story_interrupted(prd, story_id, note)
        return "interrupted-from-low-signal-story-note"

    return None


def recover_stale_story_states(prd: dict, existing_processes: Optional[list[str]] = None) -> list[str]:
    if existing_processes is None:
        existing_processes = detect_existing_agent_processes()
    if existing_processes:
        print("[Recovery] 检测到仍在运行的 Ralph/Claude/Codex 进程，跳过 stale story 恢复。")
        return []

    progress_entries = load_progress_entries()
    recovered: list[str] = []
    for story in prd.get("userStories", []):
        story_id = str(story.get("id") or "")
        if not story_id:
            continue
        recovery = recover_story_from_stale_state(prd, story_id, progress_entries)
        if recovery:
            recovered.append(f"{story_id}: {recovery}")

    if recovered:
        sync_story_state_with_prd(load_prd())
    return recovered


def sync_story_state_with_prd(prd: dict) -> None:
    state = load_json_file(STORY_STATE_FILE, {})
    story_id = str(state.get("storyId") or "")
    if not story_id:
        return
    story = next(
        (item for item in prd.get("userStories", []) if str(item.get("id") or "") == story_id),
        None,
    )
    if story is None:
        return
    state["story"] = story
    write_json_file(STORY_STATE_FILE, state)


def commit_story_changes(story: dict, files_changed: list[str], baseline_changed_paths: set[str]) -> str:
    if RUN_GUARDS["dirty_worktree"]:
        return (
            "skip commit: worktree was already dirty before Ralph run; "
            "story-level commit disabled to avoid mixing baseline changes"
        )

    current_changed_paths = get_changed_paths()
    candidate_paths = sorted(
        (current_changed_paths - baseline_changed_paths)
        | ({path for path in files_changed if path in current_changed_paths} - baseline_changed_paths)
    )
    candidate_paths = [
        path for path in candidate_paths if not is_runtime_only_path(path)
    ]

    if not candidate_paths:
        return "未创建 commit（没有可安全提交的新文件变更）"

    run_command(["git", "add", "--", *candidate_paths])
    commit_message = f"feat: {story['id']} - {story['title']}"
    run_command(["git", "commit", "-m", commit_message])
    return commit_message


def push_to_remote(branch_name: str, remote: str = "origin") -> str:
    """Push current branch to remote, create branch if not exists."""
    if RUN_GUARDS["dirty_worktree"]:
        return "skip push: worktree was dirty before Ralph run"
    if not RUN_GUARDS["git_remote_ok"]:
        return f"skip push: {RUN_GUARDS['git_remote_reason'] or f'remote {remote!r} not configured'}"

    result = run_command(["git", "remote", "get-url", remote], check=False)
    if result.returncode != 0:
        return f"skip push: remote '{remote}' not configured"

    push_result = run_command(["git", "push", "-u", remote, branch_name], check=False)
    if push_result.returncode != 0:
        return f"push failed: {push_result.stderr.strip()[:200] or 'unknown error'}"
    return f"pushed {branch_name} to {remote}"


def create_pr(branch_name: str, story: dict, pr_config: dict) -> str:
    """Create GitHub PR using gh CLI."""
    base_branch = pr_config.get("baseBranch", "main")
    title_template = pr_config.get("prTitleTemplate", "feat: {storyId}")
    title = title_template.format(
        storyId=story["id"],
        storyTitle=story.get("title", "")
    )
    body_template = pr_config.get("prBodyTemplate", "")
    acceptance_criteria = story.get("acceptanceCriteria", [])
    body = body_template.format(
        summary=story.get("description", ""),
        acceptanceCriteria="\n".join(f"- {c}" for c in acceptance_criteria) if acceptance_criteria else ""
    )

    if not RUN_GUARDS["git_remote_ok"]:
        return f"skip PR: {RUN_GUARDS['git_remote_reason'] or 'remote not configured'}"
    if not RUN_GUARDS["gh_auth_ok"]:
        return f"skip PR: {RUN_GUARDS['gh_auth_reason'] or 'gh auth invalid'}"
    if not RUN_GUARDS["base_branch_ok"]:
        return f"skip PR: {RUN_GUARDS['base_branch_reason'] or 'base branch unavailable'}"

    gh_check = run_command(["gh", "--version"], check=False)
    if gh_check.returncode != 0:
        return "skip PR: gh CLI not available"

    result = run_command([
        "gh", "pr", "create",
        "--base", base_branch,
        "--head", branch_name,
        "--title", title,
        "--body", body
    ], check=False)

    if result.returncode != 0:
        return f"PR creation failed: {result.stderr.strip()[:200] or 'unknown error'}"

    pr_url = result.stdout.strip()
    return f"PR created: {pr_url}"


def ensure_branch(branch_name: str) -> None:
    """Ensure we are on the correct branch for Ralph automation."""
    result = run_command(["git", "branch", "--show-current"], check=False)
    current_branch = result.stdout.strip()

    if current_branch == branch_name:
        return

    branch_check = run_command(["git", "branch", "--list", branch_name], check=False)
    if branch_name in branch_check.stdout:
        run_command(["git", "checkout", branch_name], check=True)
    else:
        run_command(["git", "checkout", "-b", branch_name], check=True)


def normalize_builder_result(builder_result: dict) -> dict:
    if "status" not in builder_result:
        builder_result["status"] = builder_result.get("verdict", "blocked")
    if "blocking_reason" not in builder_result:
        builder_result["blocking_reason"] = None
    if "files_changed" not in builder_result:
        builder_result["files_changed"] = []
    if "future_learning" not in builder_result:
        builder_result["future_learning"] = []
    builder_result = ensure_result_summary(builder_result, "builder")

    note = builder_result.get("blocking_reason") or builder_result.get("summary") or ""
    if (
        builder_result.get("status") == "blocked"
        and not builder_result.get("files_changed")
        and is_low_signal_block_note(note)
    ):
        builder_result["status"] = "interrupted"
        builder_result["blocking_reason"] = note
        builder_result["summary"] = note

    return builder_result


def process_story_build_only(
    prd: dict,
    story: dict,
    builder_agent: str = "claude",
    validator_agent: str = "codex",
    timeout: int = TIMEOUT_SECONDS,
) -> Optional[dict]:
    """Run only the builder side and enqueue the story for async Codex review."""
    baseline_changed_paths = get_changed_paths()
    last_validation = last_validation_from_review_queue(story)

    for attempt in range(1, MAX_STORY_ATTEMPTS + 1):
        print(
            f"\n{'-' * 64}\n  Story {story['id']} async-build attempt {attempt}/{MAX_STORY_ATTEMPTS}\n{'-' * 64}"
        )

        builder_context = build_story_context(
            story,
            attempt,
            baseline_changed_paths,
            last_validation=last_validation,
            phase="building",
            builder_agent=builder_agent,
            validator_agent=validator_agent,
        )
        builder_context["async_pipeline"] = {
            "enabled": True,
            "contract": (
                "Builder returns after implementation. Codex review runs asynchronously; "
                "review_items will be written to review-queue.json and picked up by a later builder turn."
            ),
        }
        update_story_state(builder_context)

        try:
            builder_result = run_agent_role(
                "builder",
                BUILDER_PROMPT_FILE,
                BUILDER_SCHEMA_FILE,
                BUILDER_RESULT_FILE,
                builder_context,
                agent=builder_agent,
                timeout=timeout,
            )
        except RecoverableAgentError as e:
            builder_result = {
                "status": "interrupted",
                "summary": f"Builder execution interrupted: {str(e)}",
                "blocking_reason": str(e),
                "files_changed": [],
                "future_learning": ["Claude/Codex CLI or API was interrupted; rerun Ralph to continue the same story from persisted state."],
            }
        except RuntimeError as e:
            builder_result = {
                "status": "retry",
                "summary": f"Builder execution failed: {str(e)}",
                "blocking_reason": str(e),
                "files_changed": [],
                "future_learning": ["Command failed or timed out. Check logs or keep changes smaller."],
            }

        builder_result = normalize_builder_result(builder_result)

        if builder_result["status"] == "interrupted":
            note = builder_result["blocking_reason"] or builder_result["summary"]
            mark_story_interrupted(prd, story["id"], note)
            append_progress_entry(
                story,
                "interrupted",
                note,
                builder_result.get("files_changed", []),
                _ensure_list(builder_result.get("future_learning", [])),
            )
            return None

        if builder_result["status"] == "blocked":
            note = builder_result["blocking_reason"] or builder_result["summary"]
            mark_story_blocked(prd, story["id"], note)
            append_progress_entry(
                story,
                "blocked",
                note,
                builder_result.get("files_changed", []),
                _ensure_list(builder_result.get("future_learning", [])),
            )
            return None

        if builder_result["status"] == "retry":
            print(
                f"[DEBUG] Builder 返回 retry，原因: "
                f"{builder_result.get('summary', '未知')}。继续下一次 builder attempt"
            )
            last_validation = None
            continue

        commit_result = commit_story_changes(
            story,
            builder_result.get("files_changed", []),
            baseline_changed_paths,
        )
        commit_hash = get_current_commit_hash()
        note = (
            f"第 {attempt} 次构建已完成，等待 Codex 异步审核；"
            f"构建摘要：{builder_result['summary']}"
        )
        mark_story_pending_codex_review(prd, story["id"], note)
        append_progress_entry(
            story,
            "pending-codex-review",
            f"构建已完成，等待 Codex 异步审核 | {builder_result['summary']} | {commit_result}",
            builder_result.get("files_changed", []),
            _ensure_list(builder_result.get("future_learning", [])),
        )
        return {
            "story": story,
            "attempt": attempt,
            "builder_req_id": (builder_result.get("_ralph_job") or {}).get("req_id"),
            "baseline_changed_paths": sorted(baseline_changed_paths),
            "builder_result": builder_result,
            "last_validation": last_validation,
            "commit_result": commit_result,
            "commit_hash": commit_hash,
            "job_lifecycle": "queued",
            "queued_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "ready_at": time.time(),
        }

    max_attempt_note = f"max builder attempts reached after {MAX_STORY_ATTEMPTS} tries"
    mark_story_blocked(prd, story["id"], max_attempt_note)
    append_progress_entry(
        story,
        "blocked",
        max_attempt_note,
        [],
        _ensure_list(last_validation.get("fix_hints", [])) if last_validation else [],
        last_validation,
    )
    return None


def run_async_codex_validation(
    delivery: dict,
    timeout: int = TIMEOUT_SECONDS,
    codex_review_model: str = CODEX_REVIEW_MODEL,
    codex_review_reasoning: str = CODEX_REVIEW_REASONING,
) -> dict:
    story = delivery["story"]
    baseline_changed_paths = set(delivery.get("baseline_changed_paths", []))
    context = build_story_context(
        story,
        int(delivery.get("attempt") or 1),
        baseline_changed_paths,
        builder_result=delivery.get("builder_result"),
        last_validation=delivery.get("last_validation"),
        phase="async_validating",
        builder_agent="claude",
        validator_agent="codex",
    )
    review_req_id = delivery.get("review_req_id") or make_req_id(
        story.get("id"),
        f"async-validator-{story.get('id')}",
        delivery.get("attempt"),
    )
    context["req_id"] = review_req_id
    context["async_pipeline"] = {
        "enabled": True,
        "commit_hash": delivery.get("commit_hash", ""),
        "commit_result": delivery.get("commit_result", ""),
        "snapshot_warning": (
            "This review is asynchronous. story-state.json may already point to a later builder story. "
            "Use this Runtime Context snapshot as the source of truth for story, builder_result, and acceptance criteria."
        ),
        "must_not_modify_code": True,
    }
    context["validation_policy"] = {
        "confidence": "high",
        "instructions": [
            "Do not modify code.",
            "Prefer reviewing the provided commit_hash/diff for this story so later builder changes do not contaminate the review.",
            "Do not rely on mutable story-state.json if it differs from this Runtime Context.",
            "Return retry with review_items if Claude should fix anything in a later builder turn.",
            "Return blocked only with review_items or hard_blocker=true plus blocking_category and blocking_reason.",
        ],
    }

    try:
        validator_result = run_agent_role(
            f"async-validator-{story['id']}",
            VALIDATOR_PROMPT_FILE,
            VALIDATOR_SCHEMA_FILE,
            VALIDATOR_RESULT_FILE,
            context,
            agent="codex",
            timeout=timeout,
            codex_model=codex_review_model,
            codex_reasoning=codex_review_reasoning,
            allow_rate_limit_wait=False,
        )
    except RateLimitError as e:
        return {
            "status": "rate_limited",
            "reason": str(e),
            "wait_seconds": e.wait_seconds,
        }
    except RuntimeError as e:
        wait_seconds = transient_validator_wait_seconds(str(e))
        return {
            "status": "validator_deferred",
            "reason": f"Async Codex validator failed: {str(e)}",
            "wait_seconds": wait_seconds,
            "defer_kind": "transient" if wait_seconds != 300 else "unknown",
        }

    validator_result = normalize_validator_result(validator_result)
    validator_result["validator_agent"] = "codex"
    validator_result["validation_confidence"] = "high"
    return {
        "status": "completed",
        "validator_result": validator_result,
    }


def start_async_review(
    executor: concurrent.futures.Executor,
    delivery: dict,
    timeout: int,
    codex_review_model: str,
    codex_review_reasoning: str,
) -> dict:
    prd = load_prd()
    mark_story_codex_review_started(prd, delivery["story"]["id"])
    delivery["review_req_id"] = delivery.get("review_req_id") or make_req_id(
        delivery["story"].get("id"),
        f"async-validator-{delivery['story'].get('id')}",
        delivery.get("attempt"),
    )
    delivery["job_lifecycle"] = "running"
    persist_pending_delivery(delivery)
    print(
        f"[AsyncReview] 启动 Codex 异步审核: {delivery['story']['id']} "
        f"req_id={delivery['review_req_id']}"
    )
    future = executor.submit(
        run_async_codex_validation,
        delivery,
        timeout,
        codex_review_model,
        codex_review_reasoning,
    )
    return {
        "future": future,
        "delivery": delivery,
    }


def apply_async_validation_result(prd: dict, delivery: dict, outcome: dict) -> bool:
    story = prd["userStories"][get_story_index(prd, delivery["story"]["id"])]
    builder_result = delivery.get("builder_result") or {}

    if outcome.get("status") == "rate_limited":
        reason = outcome.get("reason") or "Codex async review rate-limited"
        wait_seconds = outcome.get("wait_seconds", DEFAULT_RATE_LIMIT_WAIT_SECONDS)
        delivery["ready_at"] = time.time() + max(60, wait_seconds)
        persist_pending_delivery(delivery)

        # 新增：rate limit 时用 Claude fallback 审核，标记低置信度
        print(f"[AsyncReview] Codex rate limited, falling back to Claude validator for low-confidence review")
        try:
            claude_validator_result = run_agent_role(
                "validator",
                VALIDATOR_PROMPT_FILE,
                VALIDATOR_SCHEMA_FILE,
                VALIDATOR_RESULT_FILE,
                {
                    "storyId": story["id"],
                    "attempt": delivery.get("attempt", 1),
                    "story": story,
                    "builder_result": builder_result,
                    "phase": "validating",
                    "agents": {"builder": "claude", "validator": "claude-fallback"},
                    "paths": delivery.get("paths", {}),
                },
                agent="claude",
                timeout=300,  # Claude fallback 用较短超时
            )
            claude_validator_result["validator_agent"] = "claude-fallback"
            claude_validator_result["validation_confidence"] = "low"

            # 用 Claude 结果审核，标记低置信度，等 Codex 恢复后重新审核
            if claude_validator_result.get("status") == "pass":
                github_config = prd.get("github", {})
                branch_name = prd.get("branchName", "")
                push_result = ""
                pr_result = ""
                if branch_name and github_config:
                    push_result = push_to_remote(branch_name, github_config.get("remote", "origin"))
                    if "pushed" in push_result:
                        pr_result = create_pr(branch_name, story, github_config)

                note = f"low-confidence Claude fallback validated (Codex rate-limited): {claude_validator_result.get('summary', '')}"
                mark_story_low_confidence_passed(
                    prd,
                    story["id"],
                    note,
                    reason,
                    wait_seconds,
                )
                append_progress_entry(
                    story,
                    "passed-low-confidence-fallback",
                    f"{builder_result.get('summary', '')} | {push_result} | {pr_result} | Claude fallback (Codex deferred {wait_seconds}s)",
                    builder_result.get("files_changed", []),
                    [f"Codex will re-review later when rate limit clears."],
                    claude_validator_result,
                )
                remove_pending_delivery(delivery)
                return True
            else:
                claude_validator_result = normalize_validator_result(claude_validator_result)
                if has_actionable_review_items(claude_validator_result):
                    write_review_queue_for_story(story, claude_validator_result, builder_result)
                    mark_story_retry_requested(prd, story["id"], claude_validator_result["summary"])
                    remove_pending_delivery(delivery)
                else:
                    mark_story_validator_deferred(prd, story["id"], reason, wait_seconds)
                append_progress_entry(
                    story,
                    "async-codex-deferred",
                    f"Claude fallback also found issues: {claude_validator_result.get('summary', reason)}",
                    [],
                    [f"Codex review deferred; will retry in {wait_seconds}s."],
                    claude_validator_result,
                )
                return True
        except Exception as e:
            # Claude fallback 失败，只 defer
            mark_story_validator_deferred(prd, story["id"], reason, wait_seconds)
            append_progress_entry(
                story,
                "async-codex-deferred",
                reason,
                [],
                [f"Codex review deferred; will retry in {wait_seconds}s. Claude fallback also failed: {str(e)}"],
                {
                    "status": "retry",
                    "summary": reason,
                    "checks": [{"name": "Codex async review availability", "status": "skipped", "details": reason}],
                    "review_items": [],
                    "fix_hints": ["Ralph will retry the async Codex review later."],
                    "blocking_reason": None,
                },
            )
            return True

    if outcome.get("status") == "validator_deferred":
        reason = outcome.get("reason") or "Codex async review deferred"
        wait_seconds = int(outcome.get("wait_seconds") or 300)
        delivery["ready_at"] = time.time() + max(5, wait_seconds)
        delivery["defer_kind"] = outcome.get("defer_kind") or (
            "transient" if is_transient_validator_error(reason) else "unknown"
        )
        delivery["defer_reason"] = reason[-1000:]
        persist_pending_delivery(delivery)
        mark_story_validator_deferred(prd, story["id"], reason, wait_seconds)
        append_progress_entry(
            story,
            "validator-deferred",
            reason,
            builder_result.get("files_changed", []),
            [
                (
                    f"Codex validator had no usable result; will retry in {wait_seconds}s."
                    if delivery.get("defer_kind") == "transient"
                    else f"Codex validator will retry in {wait_seconds}s."
                )
            ],
            {
                "status": "validator_deferred",
                "summary": reason,
                "checks": [{"name": "Codex async review", "status": "skipped", "details": reason}],
                "review_items": [],
                "fix_hints": [],
                "blocking_reason": None,
            },
        )
        return True

    validator_result = normalize_validator_result(outcome["validator_result"])

    if validator_result["status"] == "pass":
        remove_pending_delivery(delivery)
        clear_review_queue_for_story(story)
        github_config = prd.get("github", {})
        branch_name = prd.get("branchName", "")
        push_result = ""
        pr_result = ""
        if branch_name and github_config:
            push_result = push_to_remote(branch_name, github_config.get("remote", "origin"))
            if "pushed" in push_result:
                pr_result = create_pr(branch_name, story, github_config)

        mark_story_passed(
            prd,
            story["id"],
            f"async Codex validated: {validator_result['summary']}",
        )
        append_progress_entry(
            story,
            "async-codex-passed",
            (
                f"{validator_result['summary']} | "
                f"{delivery.get('commit_result', '')} | {push_result} | {pr_result}"
            ),
            builder_result.get("files_changed", []),
            _ensure_list(builder_result.get("future_learning", [])),
            validator_result,
        )
        return True

    note = validator_result["blocking_reason"] or validator_result["summary"]

    if validator_result["status"] == "blocked":
        remove_pending_delivery(delivery)
        write_review_queue_for_story(story, validator_result, builder_result)
        mark_story_blocked(prd, story["id"], note)
        append_progress_entry(
            story,
            "async-codex-blocked",
            note,
            builder_result.get("files_changed", []),
            _ensure_list(builder_result.get("future_learning", []))
            + _ensure_list(validator_result.get("fix_hints", [])),
            validator_result,
        )
        return False

    if not has_actionable_review_items(validator_result):
        wait_seconds = int(
            validator_result.get("_ralph_defer_wait_seconds")
            or transient_validator_wait_seconds(note)
        )
        delivery["ready_at"] = time.time() + max(5, wait_seconds)
        delivery["defer_kind"] = (
            "transient" if is_transient_validator_error(note) else "unknown"
        )
        delivery["defer_reason"] = note[-1000:]
        persist_pending_delivery(delivery)
        mark_story_validator_deferred(prd, story["id"], note, wait_seconds)
        append_progress_entry(
            story,
            "validator-deferred",
            note,
            builder_result.get("files_changed", []),
            _ensure_list(builder_result.get("future_learning", []))
            + [f"Codex validator will retry in {wait_seconds}s."],
            validator_result,
        )
        return True

    remove_pending_delivery(delivery)
    write_review_queue_for_story(story, validator_result, builder_result)
    mark_story_retry_requested(prd, story["id"], note)
    append_progress_entry(
        story,
        "async-codex-retry",
        note,
        builder_result.get("files_changed", []),
        _ensure_list(builder_result.get("future_learning", []))
        + _ensure_list(validator_result.get("fix_hints", [])),
        validator_result,
    )
    return True


def process_story(
    prd: dict,
    story: dict,
    builder_agent: str = "claude",
    validator_agent: str = "codex",
    timeout: int = TIMEOUT_SECONDS,
    codex_review_model: str = CODEX_REVIEW_MODEL,
    codex_review_reasoning: str = CODEX_REVIEW_REASONING,
) -> bool:
    baseline_changed_paths = get_changed_paths()
    last_validation: Optional[dict] = None

    for attempt in range(1, MAX_STORY_ATTEMPTS + 1):
        print(
            f"\n{'-' * 64}\n  Story {story['id']} attempt {attempt}/{MAX_STORY_ATTEMPTS}\n{'-' * 64}"
        )

        builder_context = build_story_context(
            story,
            attempt,
            baseline_changed_paths,
            last_validation=last_validation,
            phase="building",
            builder_agent=builder_agent,
            validator_agent=validator_agent,
        )
        update_story_state(builder_context)

        try:
            builder_result = run_agent_role(
                "builder",
                BUILDER_PROMPT_FILE,
                BUILDER_SCHEMA_FILE,
                BUILDER_RESULT_FILE,
                builder_context,
                agent=builder_agent,
                timeout=timeout,
            )
        except RecoverableAgentError as e:
            builder_result = {
                "status": "interrupted",
                "summary": f"Builder execution interrupted: {str(e)}",
                "blocking_reason": str(e),
                "files_changed": [],
                "future_learning": ["Claude/Codex CLI or API was interrupted; rerun Ralph to continue the same story from persisted state."],
            }
        except RuntimeError as e:
            builder_result = {
                "status": "retry",
                "summary": f"Builder execution failed: {str(e)}",
                "blocking_reason": str(e),
                "files_changed": [],
                "future_learning": ["Command failed or timed out. Check logs or keep changes smaller."]
            }

        builder_result = normalize_builder_result(builder_result)

        if builder_result["status"] == "interrupted":
            note = builder_result["blocking_reason"] or builder_result["summary"]
            mark_story_interrupted(prd, story["id"], note)
            append_progress_entry(
                story,
                "interrupted",
                note,
                builder_result.get("files_changed", []),
                _ensure_list(builder_result.get("future_learning", [])),
            )
            return False

        if builder_result["status"] == "blocked":
            note = builder_result["blocking_reason"] or builder_result["summary"]
            mark_story_blocked(prd, story["id"], note)
            append_progress_entry(
                story,
                "blocked",
                note,
                builder_result.get("files_changed", []),
                _ensure_list(builder_result.get("future_learning", [])),
            )
            return False

        if builder_result["status"] == "retry":
            print(f"[DEBUG] Builder 返回 retry，原因: {builder_result.get('summary', '未知')}。跳过 validator，直接进入下一次 attempt")
            last_validation = None
            continue

        validator_context = build_story_context(
            story,
            attempt,
            baseline_changed_paths,
            builder_result=builder_result,
            last_validation=last_validation,
            phase="validating",
            builder_agent=builder_agent,
            validator_agent=validator_agent,
        )
        update_story_state(validator_context)

        validator_used_agent = validator_agent
        validator_confidence = "high"
        codex_deferred_reason = None
        codex_retry_after_seconds = DEFAULT_RATE_LIMIT_WAIT_SECONDS

        try:
            validator_result = run_agent_role(
                "validator",
                VALIDATOR_PROMPT_FILE,
                VALIDATOR_SCHEMA_FILE,
                VALIDATOR_RESULT_FILE,
                validator_context,
                agent=validator_agent,
                timeout=timeout,
                codex_model=codex_review_model if validator_agent == "codex" else None,
                codex_reasoning=codex_review_reasoning if validator_agent == "codex" else None,
                allow_rate_limit_wait=validator_agent != "codex",
            )
        except RateLimitError as e:
            if validator_agent != "codex":
                raise

            validator_used_agent = "claude-fallback"
            validator_confidence = "low"
            codex_deferred_reason = str(e)
            codex_retry_after_seconds = e.wait_seconds
            print(
                f"[WARN] Codex validator 额度/限流不可用，切换 Claude fallback 低置信审核。"
                f" Codex 复审延后 {e.wait_seconds}s。"
            )

            fallback_context = build_story_context(
                story,
                attempt,
                baseline_changed_paths,
                builder_result=builder_result,
                last_validation=last_validation,
                phase="fallback_validating",
                builder_agent=builder_agent,
                validator_agent="claude-fallback",
            )
            fallback_context["validation_policy"] = {
                "confidence": "low",
                "reason": "Codex validator hit rate/token limit",
                "required_followup": "Codex must re-review this story before push/PR is allowed.",
                "codex_retry_after_seconds": e.wait_seconds,
                "blocked_policy": (
                    "Return blocked only with review_items or hard_blocker=true plus "
                    "blocking_category and blocking_reason."
                ),
            }
            update_story_state(fallback_context)

            try:
                validator_result = run_agent_role(
                    "validator-fallback",
                    VALIDATOR_PROMPT_FILE,
                    VALIDATOR_SCHEMA_FILE,
                    VALIDATOR_RESULT_FILE,
                    fallback_context,
                    agent="claude",
                    timeout=timeout,
                )
            except RuntimeError as fallback_error:
                validator_result = {
                    "status": "retry",
                    "summary": f"Claude fallback validator failed after Codex rate limit: {fallback_error}",
                    "blocking_reason": str(fallback_error),
                    "checks": [],
                    "review_items": [],
                    "fix_hints": [
                        "Codex was rate-limited and Claude fallback validation also failed; retry later or inspect validator logs."
                    ],
                }
        except RuntimeError as e:
            wait_seconds = transient_validator_wait_seconds(str(e))
            validator_result = {
                "status": "validator_deferred",
                "summary": f"Validator execution failed: {str(e)}",
                "blocking_reason": None,
                "checks": [],
                "review_items": [],
                "fix_hints": ["Validator produced no usable result; Ralph will retry Codex shortly."],
                "_ralph_defer_wait_seconds": wait_seconds,
            }

        validator_result = normalize_validator_result(validator_result)
        validator_result["validator_agent"] = validator_used_agent
        validator_result["validation_confidence"] = validator_confidence
        if validator_confidence == "low":
            validator_result["review_label"] = "Claude Fallback Review Items (low confidence)"
            validator_result["summary"] = (
                "[LOW_CONFIDENCE_CLAUDE_FALLBACK_PENDING_CODEX] "
                + validator_result["summary"]
            )
            validator_result["checks"].append(
                {
                    "name": "Codex review deferred",
                    "status": "skipped",
                    "details": codex_deferred_reason
                    or "Codex validator unavailable; Claude fallback review used temporarily.",
                }
            )

        validated_state = build_story_context(
            story,
            attempt,
            baseline_changed_paths,
            builder_result=builder_result,
            last_validation=validator_result,
            phase="validated",
            builder_agent=builder_agent,
            validator_agent=validator_agent,
        )
        update_story_state(validated_state)

        if validator_result["status"] == "pass":
            clear_review_queue_for_story(story)
            commit_result = commit_story_changes(
                story,
                builder_result.get("files_changed", []),
                baseline_changed_paths,
            )

            # Push + PR
            github_config = prd.get("github", {})
            branch_name = prd.get("branchName", "")
            push_result = ""
            pr_result = ""
            if validator_confidence == "low":
                push_result = "deferred push: Claude fallback review is low confidence; waiting for Codex recheck"
                pr_result = "deferred PR: Codex recheck required"
            elif branch_name and github_config:
                push_result = push_to_remote(branch_name, github_config.get("remote", "origin"))
                if "pushed" in push_result:
                    pr_result = create_pr(branch_name, story, github_config)

            if validator_confidence == "low":
                note = (
                    f"low-confidence Claude fallback validated on attempt {attempt}; "
                    f"Codex recheck required: {validator_result['summary']}"
                )
                mark_story_low_confidence_passed(
                    prd,
                    story["id"],
                    note,
                    codex_deferred_reason or "Codex validator unavailable",
                    codex_retry_after_seconds,
                )
            else:
                note = f"validated on attempt {attempt}: {validator_result['summary']}"
                mark_story_passed(prd, story["id"], note)
            append_progress_entry(
                story,
                "passed-low-confidence" if validator_confidence == "low" else "passed",
                f"{builder_result['summary']} | {commit_result} | {push_result} | {pr_result}",
                builder_result.get("files_changed", []),
                _ensure_list(builder_result.get("future_learning", [])),
                validator_result,
            )
            return True

        if validator_result["status"] == "blocked":
            write_review_queue_for_story(story, validator_result, builder_result)
            note = validator_result["blocking_reason"] or validator_result["summary"]
            mark_story_blocked(prd, story["id"], note)
            append_progress_entry(
                story,
                "blocked",
                note,
                builder_result.get("files_changed", []),
                _ensure_list(builder_result.get("future_learning", []))
                + _ensure_list(validator_result.get("fix_hints", [])),
                validator_result,
            )
            return False

        if not has_actionable_review_items(validator_result):
            note = validator_result["blocking_reason"] or validator_result["summary"]
            wait_seconds = int(
                validator_result.get("_ralph_defer_wait_seconds")
                or transient_validator_wait_seconds(note)
            )
            mark_story_validator_deferred(prd, story["id"], note, wait_seconds)
            append_progress_entry(
                story,
                "validator-deferred",
                note,
                builder_result.get("files_changed", []),
                _ensure_list(builder_result.get("future_learning", []))
                + [f"Codex validator will retry in {wait_seconds}s."],
                validator_result,
            )
            return True

        write_review_queue_for_story(story, validator_result, builder_result)
        last_validation = validator_result

    max_attempt_note = f"max attempts reached after {MAX_STORY_ATTEMPTS} tries"
    mark_story_blocked(prd, story["id"], max_attempt_note)
    append_progress_entry(
        story,
        "blocked",
        max_attempt_note,
        [],
        _ensure_list(last_validation.get("fix_hints", [])) if last_validation else [],
        last_validation,
    )
    return False


def process_codex_recheck(
    prd: dict,
    story: dict,
    timeout: int = TIMEOUT_SECONDS,
    codex_review_model: str = CODEX_REVIEW_MODEL,
    codex_review_reasoning: str = CODEX_REVIEW_REASONING,
) -> bool:
    print(
        f"\n{'-' * 64}\n  Codex recheck for {story['id']} "
        f"(previous validation confidence: {story.get('validationConfidence')})\n{'-' * 64}"
    )

    baseline_changed_paths = get_changed_paths()
    builder_result = {
        "status": "done",
        "summary": (
            "Codex recheck for story previously passed by Claude fallback "
            "because Codex was rate-limited."
        ),
        "files_changed": [],
        "future_learning": [],
    }
    context = build_story_context(
        story,
        0,
        baseline_changed_paths,
        builder_result=builder_result,
        last_validation={
            "status": "pass",
            "summary": story.get("notes", ""),
            "checks": [],
            "review_items": [],
            "fix_hints": [],
            "blocking_reason": None,
        },
        phase="codex_recheck",
        builder_agent="already-built",
        validator_agent="codex",
    )
    context["validation_policy"] = {
        "confidence": "high",
        "reason": "Mandatory Codex recheck for a low-confidence Claude fallback pass.",
        "instructions": [
            "Do not modify code.",
            "Review the implementation against the story acceptance criteria.",
            "If issues are found, return retry with review_items so builder can fix them.",
            "Return blocked only with review_items or hard_blocker=true plus blocking_category and blocking_reason.",
        ],
    }
    update_story_state(context)

    try:
        validator_result = run_agent_role(
            "codex-recheck",
            VALIDATOR_PROMPT_FILE,
            VALIDATOR_SCHEMA_FILE,
            VALIDATOR_RESULT_FILE,
            context,
            agent="codex",
            timeout=timeout,
            codex_model=codex_review_model,
            codex_reasoning=codex_review_reasoning,
            allow_rate_limit_wait=False,
        )
    except RateLimitError as e:
        reason = f"Codex recheck still rate-limited; deferred for {e.wait_seconds}s"
        defer_story_codex_recheck(prd, story["id"], reason, e.wait_seconds)
        append_progress_entry(
            story,
            "codex-recheck-deferred",
            reason,
            [],
            [reason],
            {
                "status": "retry",
                "summary": reason,
                "checks": [
                    {
                        "name": "Codex recheck availability",
                        "status": "skipped",
                        "details": reason,
                    }
                ],
                "review_items": [],
                "fix_hints": ["Ralph will retry Codex recheck after retry_after."],
                "blocking_reason": None,
            },
        )
        return True
    except RuntimeError as e:
        wait_seconds = transient_validator_wait_seconds(str(e))
        validator_result = {
            "status": "retry",
            "summary": f"Codex recheck failed: {e}",
            "blocking_reason": str(e),
            "checks": [],
            "review_items": [],
            "fix_hints": ["Inspect Codex validator logs and retry recheck."],
            "_ralph_defer_wait_seconds": wait_seconds,
        }

    validator_result = normalize_validator_result(validator_result)
    validator_result["validator_agent"] = "codex"
    validator_result["validation_confidence"] = "high"

    if validator_result["status"] == "pass":
        clear_review_queue_for_story(story)
        github_config = prd.get("github", {})
        branch_name = prd.get("branchName", "")
        push_result = ""
        pr_result = ""
        if branch_name and github_config:
            push_result = push_to_remote(branch_name, github_config.get("remote", "origin"))
            if "pushed" in push_result:
                pr_result = create_pr(branch_name, story, github_config)

        mark_story_passed(
            prd,
            story["id"],
            f"Codex rechecked low-confidence Claude fallback pass: {validator_result['summary']}",
        )
        append_progress_entry(
            story,
            "codex-rechecked",
            f"{validator_result['summary']} | {push_result} | {pr_result}",
            [],
            [],
            validator_result,
        )
        return True

    if validator_result["status"] == "blocked":
        write_review_queue_for_story(story, validator_result, builder_result)
        note = validator_result["blocking_reason"] or validator_result["summary"]
        mark_story_blocked(prd, story["id"], note)
        append_progress_entry(
            story,
            "codex-recheck-blocked",
            note,
            [],
            _ensure_list(validator_result.get("fix_hints", [])),
            validator_result,
        )
        return False

    if not has_actionable_review_items(validator_result):
        note = validator_result["blocking_reason"] or validator_result["summary"]
        wait_seconds = int(
            validator_result.get("_ralph_defer_wait_seconds")
            or transient_validator_wait_seconds(note)
        )
        defer_story_codex_recheck(prd, story["id"], note, wait_seconds)
        append_progress_entry(
            story,
            "codex-recheck-deferred",
            note,
            [],
            _ensure_list(validator_result.get("fix_hints", []))
            + [f"Codex recheck will retry in {wait_seconds}s."],
            validator_result,
        )
        return True

    write_review_queue_for_story(story, validator_result, builder_result)
    note = f"Codex recheck requested changes after Claude fallback: {validator_result['summary']}"
    reopen_story_after_codex_recheck(prd, story["id"], note)
    append_progress_entry(
        story,
        "codex-recheck-retry",
        note,
        [],
        _ensure_list(validator_result.get("fix_hints", [])),
        validator_result,
    )
    return True


def preflight_check_claude() -> bool:
    """预检: 验证 claude CLI 可以正常调用 API。"""
    print("[预检] 测试 claude CLI 连通性...")
    try:
        result = subprocess.run(
            ["claude", "-p", "--dangerously-skip-permissions",
             "--output-format", "json", "--no-session-persistence",
             "--strict-mcp-config", "--mcp-config", '{"mcpServers":{}}'],
            input="回答: 1+1=? 只回答数字",
            capture_output=True, text=True, timeout=120,
            cwd=str(PROJECT_ROOT),
        )
        if result.returncode != 0:
            print(f"[预检] 失败! 退出码={result.returncode}")
            if result.stderr:
                print(f"  stderr: {result.stderr[:500]}")
            if result.stdout:
                print(f"  stdout: {result.stdout[:500]}")
            return False

        out = result.stdout.strip()
        if not out:
            print("[预检] 失败! claude 返回空输出（可能是认证问题）")
            try:
                req = urllib.request.Request(
                    "http://127.0.0.1:5000/status",
                    method="GET",
                )
                with urllib.request.urlopen(req, timeout=5) as resp:
                    status = json.loads(resp.read().decode())
                    if status.get("last_error"):
                        print(f"  代理状态: {status['last_error']}")
                    if not status.get("active_targets"):
                        print("  代理没有活跃的 target，请检查 cc-switch 配置")
            except Exception:
                pass
            return False

        try:
            data = json.loads(out)
            if isinstance(data, list):
                data = data[-1] if data else {}
            if data.get("is_error"):
                print(f"[预检] API 返回错误: {data.get('result', '未知')}")
                return False
        except json.JSONDecodeError:
            pass

        print("[预检] 通过! claude CLI 工作正常。")
        return True
    except subprocess.TimeoutExpired:
        print("[预检] 失败! claude 超时（120s），请检查网络和代理状态。")
        return False
    except FileNotFoundError:
        print("[预检] 失败! 未找到 claude 命令，请先安装 Claude Code CLI。")
        return False


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="Ralph - Autonomous AI Agent Loop")
    parser.add_argument("--builder-agent", choices=["claude", "codex"], default="claude",
                        help="Agent used to implement code (default: claude)")
    parser.add_argument("--validator-agent", choices=["codex", "claude"], default="codex",
                        help="Agent used to review/validate code (default: codex)")
    parser.add_argument("--codex-review-model", default=CODEX_REVIEW_MODEL,
                        help=f"Model used when Codex is the validator (default: {CODEX_REVIEW_MODEL})")
    parser.add_argument("--codex-review-reasoning", choices=["low", "medium", "high", "xhigh"],
                        default=CODEX_REVIEW_REASONING,
                        help=f"Reasoning effort used when Codex is the validator (default: {CODEX_REVIEW_REASONING})")
    parser.add_argument("--agent", choices=["claude", "codex"], default=None,
                        help="Backward-compatible shortcut: use the same agent for builder and validator")
    parser.add_argument("--timeout", type=int, default=TIMEOUT_SECONDS,
                        help=f"Per-invocation timeout in seconds (default: {TIMEOUT_SECONDS})")
    parser.add_argument("--skip-preflight", action="store_true",
                        help="Skip the preflight connectivity check")
    parser.add_argument("--sync-validator", action="store_true",
                        help="Run validator synchronously after each builder turn (legacy behavior)")
    parser.add_argument("--watch", action="store_true",
                        help="Keep Ralph alive when no runnable story exists; reread prd.json for new stories")
    args = parser.parse_args()

    initialize_git_repo_if_needed()

    builder_agent = args.agent or args.builder_agent
    validator_agent = args.agent or args.validator_agent

    existing_processes = detect_existing_agent_processes()
    if existing_processes:
        print("[WARN] 检测到可能残留的 Ralph/Claude/Codex 进程；本次运行会使用独立 result 文件避免旧结果污染。")
        for process_line in existing_processes[:8]:
            print(f"  {process_line}")

    if "claude" in {builder_agent, validator_agent} and not args.skip_preflight:
        if not preflight_check_claude():
            print("\n[FATAL] 预检失败，无法继续。修复后重新运行，或加 --skip-preflight 跳过。")
            sys.exit(1)
    if "codex" in {builder_agent, validator_agent} and not args.skip_preflight:
        if not preflight_check_codex():
            print("\n[FATAL] Codex 预检失败，无法继续。修复后重新运行，或加 --skip-preflight 跳过。")
            sys.exit(1)

    archive_previous_run_if_needed()
    initialize_progress_file()
    initialize_story_state_file()
    initialize_review_queue_file()
    initialize_agent_jobs_file()
    initialize_async_review_deliveries_file()
    recovered_jobs = reconcile_stale_agent_jobs(existing_processes)
    if recovered_jobs:
        print("[Recovery] 已收口以下 stale agent jobs:")
        for line in recovered_jobs:
            print(f"  - {line}")
    prd = load_prd()
    restored_pending_reviews = restore_pending_codex_reviews_from_deliveries(prd)
    if restored_pending_reviews:
        print("[Recovery] 已从持久化 async review 队列恢复以下待审核 story:")
        for story_id in restored_pending_reviews:
            print(f"  - {story_id}")
        prd = load_prd()
    recovered_stories = recover_stale_story_states(prd, existing_processes)
    if recovered_stories:
        print("[Recovery] 已恢复以下 stale story 状态:")
        for line in recovered_stories:
            print(f"  - {line}")
        prd = load_prd()
    restored_missing_deliveries = restore_missing_deliveries_from_pending_prd(prd)
    if restored_missing_deliveries:
        print("[Recovery] 已从 PRD 待审核状态重建以下 Codex review delivery:")
        for story_id in restored_missing_deliveries:
            print(f"  - {story_id}")
        prd = load_prd()
    sync_story_state_with_prd(prd)
    configure_run_guards(prd)

    # Ensure we are on the correct branch
    branch_name = prd.get("branchName") or load_branch_name()
    if branch_name:
        ensure_branch(branch_name)

    # 预装依赖（防止 builder 在前台阻塞）
    if (PROJECT_ROOT / "package.json").exists():
        print("[预装] 发现 package.json，安装 npm 依赖...")
        npm_proc = subprocess.run(
            ["npm", "install"],
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True,
            timeout=300,
        )
        if npm_proc.returncode == 0:
            print("[预装] npm 依赖安装完成")
            # 修复 macOS rollup native binary 签名问题
            rollup_native = PROJECT_ROOT / "node_modules/@rollup/rollup-darwin-arm64/rollup.darwin-arm64.node"
            if rollup_native.exists():
                print("[预装] 检测到 rollup native binary，尝试重签...")
                sign_proc = subprocess.run(
                    ["codesign", "--force", "--sign", "-", str(rollup_native)],
                    capture_output=True,
                    text=True,
                )
                if sign_proc.returncode == 0:
                    print("[预装] rollup 签名修复完成")
                else:
                    print(f"[预装] rollup 签名失败: {sign_proc.stderr[:100]}")
        else:
            print(f"[预装] npm install 失败: {npm_proc.stderr[:200]}")

    print(
        f"启动 Ralph - 最大迭代: {MAX_ITERATIONS} - "
        f"Builder: {builder_agent} - Validator: {validator_agent} - 超时: {args.timeout}s"
    )
    if validator_agent == "codex":
        print(
            f"Codex validator 配置: model={args.codex_review_model}, "
            f"reasoning={args.codex_review_reasoning}"
        )

    async_validator = (
        validator_agent == "codex"
        and builder_agent == "claude"
        and not args.sync_validator
    )
    if async_validator:
        print("异步审核流水线: enabled (Claude builder continues while Codex reviews previous story)")
        reset_interrupted_pending_codex_reviews(load_prd())
    else:
        print("异步审核流水线: disabled (validator runs synchronously)")

    # 启动 Dashboard
    dashboard.start(max_iterations=MAX_ITERATIONS)

    review_executor = (
        concurrent.futures.ThreadPoolExecutor(max_workers=ASYNC_REVIEW_WORKERS)
        if async_validator
        else None
    )
    active_reviews: list[dict] = []
    pending_review_deliveries: list[dict] = load_async_review_deliveries()
    iteration = 0

    def poll_active_async_review() -> None:
        if not active_reviews:
            return
        for active_review in list(active_reviews):
            future = active_review["future"]
            if not future.done():
                continue

            active_reviews.remove(active_review)
            delivery = active_review["delivery"]
            story_id = delivery["story"]["id"]
            print(f"[AsyncReview] Codex 审核完成: {story_id}")
            try:
                outcome = future.result()
            except Exception as exc:
                outcome = {
                    "status": "completed",
                    "validator_result": {
                        "status": "retry",
                        "summary": f"Async Codex review future failed: {exc}",
                        "blocking_reason": str(exc),
                        "checks": [],
                        "review_items": [],
                        "fix_hints": ["Inspect Ralph async review logs and retry this story."],
                    },
                }

            prd_for_result = load_prd()
            if outcome.get("status") == "rate_limited":
                apply_async_validation_result(prd_for_result, delivery, outcome)
                pending_review_deliveries[:] = load_async_review_deliveries()
                continue

            if outcome.get("status") == "validator_deferred":
                apply_async_validation_result(prd_for_result, delivery, outcome)
                pending_review_deliveries[:] = load_async_review_deliveries()
                continue

            if not apply_async_validation_result(prd_for_result, delivery, outcome):
                sys.exit(1)

    def start_next_async_review_if_ready() -> None:
        if not async_validator or review_executor is None:
            return
        while pending_review_deliveries and len(active_reviews) < ASYNC_REVIEW_WORKERS:
            now = time.time()
            ready_index = None
            for index, delivery in enumerate(pending_review_deliveries):
                if float(delivery.get("ready_at") or 0) <= now:
                    ready_index = index
                    break
            if ready_index is None:
                return

            delivery = pending_review_deliveries.pop(ready_index)
            current_prd = load_prd()
            current_story = next(
                (item for item in current_prd.get("userStories", []) if item.get("id") == delivery.get("story", {}).get("id")),
                None,
            )
            if current_story and current_story.get("passes") and not current_story.get("pendingCodexReview"):
                remove_pending_delivery(delivery)
                continue
            active_reviews.append(start_async_review(
                review_executor,
                delivery,
                args.timeout,
                args.codex_review_model,
                args.codex_review_reasoning,
            ))

    def pop_next_ready_delivery() -> Optional[dict]:
        wait_if_paused()
        if not pending_review_deliveries:
            return None
        now = time.time()
        ready_candidates: list[tuple[int, dict]] = []
        for index, delivery in enumerate(pending_review_deliveries):
            if float(delivery.get("ready_at") or 0) <= now:
                ready_candidates.append((index, delivery))
        if not ready_candidates:
            return None
        ready_candidates.sort(
            key=lambda item: (
                int(((item[1].get("story") or {}).get("priority") or 9999)),
                str(item[1].get("queued_at") or ""),
                item[0],
            )
        )
        ready_index = ready_candidates[0][0]
        return pending_review_deliveries.pop(ready_index)

    def next_sync_review_wait_seconds(prd_snapshot: dict) -> Optional[int]:
        deliveries = pending_review_deliveries[:]
        if not deliveries:
            restore_missing_deliveries_from_pending_prd(prd_snapshot)
            deliveries = load_async_review_deliveries()
            pending_review_deliveries[:] = deliveries
        if not deliveries:
            return None
        if shorten_transient_validator_waits(prd_snapshot, deliveries):
            deliveries = load_async_review_deliveries()
            pending_review_deliveries[:] = deliveries

        now = time.time()
        ready_times = [
            float(delivery.get("ready_at") or 0)
            for delivery in deliveries
            if isinstance(delivery, dict)
        ]
        if not ready_times:
            return 0
        return max(0, int(min(ready_times) - now))

    def process_next_sync_review_delivery() -> bool:
        if async_validator:
            return False
        delivery = pop_next_ready_delivery()
        if delivery is None:
            return False

        story = delivery.get("story") or {}
        story_id = str(story.get("id") or "")
        current_prd = load_prd()
        current_story = next(
            (item for item in current_prd.get("userStories", []) if str(item.get("id") or "") == story_id),
            None,
        )
        if current_story and current_story.get("passes") and not current_story.get("pendingCodexReview"):
            remove_pending_delivery(delivery)
            pending_review_deliveries[:] = load_async_review_deliveries()
            return True

        print(f"[SyncReview] 优先处理待审核 story: {story_id}")
        dashboard.set_state(
            iteration=iteration,
            phase="validating",
            current_story=story_id,
        )
        outcome = run_async_codex_validation(
            delivery,
            timeout=args.timeout,
            codex_review_model=args.codex_review_model,
            codex_review_reasoning=args.codex_review_reasoning,
        )
        prd_for_result = load_prd()
        if not apply_async_validation_result(prd_for_result, delivery, outcome):
            sys.exit(1)
        pending_review_deliveries[:] = load_async_review_deliveries()
        return True

    while args.watch or iteration < MAX_ITERATIONS:
        wait_if_paused()
        iteration += 1
        try:
            prd = load_prd()
            if async_validator:
                poll_active_async_review()
                start_next_async_review_if_ready()
                prd = load_prd()
            else:
                restored_missing_deliveries = restore_missing_deliveries_from_pending_prd(prd)
                if restored_missing_deliveries:
                    print("[Recovery] 已从 PRD 待审核状态重建以下 Codex review delivery:")
                    for story_id in restored_missing_deliveries:
                        print(f"  - {story_id}")
                    pending_review_deliveries[:] = load_async_review_deliveries()
                if process_next_sync_review_delivery():
                    continue
                if pending_review_deliveries or has_pending_codex_review(prd):
                    wait_seconds = next_sync_review_wait_seconds(prd)
                    wait_chunk = 2
                    if wait_seconds is not None and wait_seconds > 0:
                        wait_chunk = max(1, min(wait_seconds, 60))
                        print(
                            "\n[SyncReview] 存在待审核 backlog，但当前还没到重试时间；"
                            f"距离下一次同步审核约 {wait_seconds}s，本轮等待 {wait_chunk}s，不开启新 story。"
                        )
                    else:
                        print("\n[SyncReview] 存在待审核 backlog；等待下一次同步审核机会，不开启新 story。")
                    dashboard.set_state(phase="validating")
                    time.sleep(wait_chunk)
                    pending_review_deliveries[:] = load_async_review_deliveries()
                    continue

            recheck_story = None
            if validator_agent == "codex" and (not async_validator or not active_reviews):
                recheck_story = (
                    select_pending_codex_recheck(prd)
                )
            if recheck_story is not None:
                print(f"\n{'=' * 64}\n  外层迭代 {iteration}/{MAX_ITERATIONS} - Codex 低置信复审\n{'=' * 64}")
                dashboard.set_state(
                    iteration=iteration,
                    phase="codex_recheck",
                    current_story=recheck_story["id"],
                )
                if not process_codex_recheck(
                    prd,
                    recheck_story,
                    timeout=args.timeout,
                    codex_review_model=args.codex_review_model,
                    codex_review_reasoning=args.codex_review_reasoning,
                ):
                    sys.exit(1)
                continue

            story = select_next_story(prd)
            if story is None:
                if async_validator and (
                    active_reviews
                    or pending_review_deliveries
                    or has_pending_codex_review(prd)
                ):
                    poll_active_async_review()
                    start_next_async_review_if_ready()
                    print("\n[AsyncReview] 没有可构建 story；等待 Codex 异步审核结果...")
                    dashboard.set_state(phase="validating")
                    time.sleep(2)
                    continue

                wait_seconds = (
                    next_codex_recheck_wait_seconds(prd)
                    if validator_agent == "codex"
                    else None
                )
                if wait_seconds is not None:
                    wait_chunk = max(1, min(wait_seconds, 60))
                    print(
                        "\n[Codex Recheck] 仍有低置信 Claude fallback 通过项等待 Codex 复审；"
                        f"距离下次复审约 {wait_seconds}s，本轮等待 {wait_chunk}s。"
                    )
                    dashboard.set_state(phase="codex_recheck_wait")
                    time.sleep(wait_chunk)
                    continue
                if has_blocked_stories(prd):
                    print("\n⚠️ 没有可继续构建的 story，但仍有 blocked story 未解决。Ralph 本轮结束，请修复后重跑。")
                    dashboard.set_state(phase="idle")
                    if args.watch:
                        time.sleep(WATCH_IDLE_SECONDS)
                        continue
                    sys.exit(1)
                print("\n✅ 所有任务已完成!")
                dashboard.set_state(phase="done")
                if args.watch:
                    print(f"[Watch] 等待新 story 写入 prd.json，{WATCH_IDLE_SECONDS}s 后重读。")
                    dashboard.set_state(phase="idle")
                    time.sleep(WATCH_IDLE_SECONDS)
                    continue
                sys.exit(0)

            wait_if_paused()
            print(f"\n{'=' * 64}\n  外层迭代 {iteration}/{MAX_ITERATIONS}\n{'=' * 64}")
            dashboard.set_state(iteration=iteration, phase="developing", current_story=story["id"] if story else None)
            if async_validator:
                delivery = process_story_build_only(
                    prd,
                    story,
                    builder_agent=builder_agent,
                    validator_agent=validator_agent,
                    timeout=args.timeout,
                )
                if delivery is None:
                    print(f"[Ralph] {story['id']} 本轮未产出可审核交付，继续处理后续 story。")
                    continue
                pending_review_deliveries.append(delivery)
                persist_pending_delivery(delivery)
                start_next_async_review_if_ready()
                continue

            if not process_story(
                prd,
                story,
                builder_agent=builder_agent,
                validator_agent=validator_agent,
                timeout=args.timeout,
                codex_review_model=args.codex_review_model,
                codex_review_reasoning=args.codex_review_reasoning,
            ):
                print(f"[Ralph] {story['id']} 本轮未完成，继续处理后续 story。")
                continue
        except KeyboardInterrupt:
            print("\n\n⚠️  用户中断")
            interrupted_jobs = interrupt_running_agent_jobs(
                "Ralph interrupted by user; safe to rerun."
            )
            if interrupted_jobs:
                print("[Recovery] 已将本轮运行中的 agent jobs 标记为 interrupted:")
                for req_id in interrupted_jobs:
                    print(f"  - {req_id}")
            recover_stale_story_states(load_prd(), existing_processes=[])
            sync_story_state_with_prd(load_prd())
            if review_executor is not None:
                review_executor.shutdown(wait=False, cancel_futures=True)
            sys.exit(130)

    if review_executor is not None:
        review_executor.shutdown(wait=False, cancel_futures=True)

    print(f"\n已达到最大迭代次数 ({MAX_ITERATIONS})")
    if args.watch:
        print(f"[Watch] 达到本轮迭代上限，继续保持 idle，{WATCH_IDLE_SECONDS}s 后重读 prd.json。")
        dashboard.set_state(phase="idle")
        time.sleep(WATCH_IDLE_SECONDS)
        main()
        return
    sys.exit(1)


if __name__ == "__main__":
    main()
