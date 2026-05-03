#!/usr/bin/env python3
"""
Ralph Dashboard - local control panel and status API.
"""

from __future__ import annotations

import argparse
import fnmatch
import json
import os
import shlex
import shutil
import subprocess
import sys
import threading
import time
import webbrowser
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse

SCRIPT_DIR = Path(__file__).parent.resolve()
PROJECT_ROOT = SCRIPT_DIR.parent.parent.resolve()
PRD_FILE = SCRIPT_DIR / "prd.json"
PROGRESS_FILE = SCRIPT_DIR / "progress.txt"
HTML_FILE = SCRIPT_DIR / "dashboard.html"
PIXEL_HTML_FILE = SCRIPT_DIR / "dashboard-p.html"
REVIEW_QUEUE_FILE = SCRIPT_DIR / "review-queue.json"
REVIEW_QUEUES_FILE = SCRIPT_DIR / "review-queues.json"
AGENT_JOBS_FILE = SCRIPT_DIR / "agent-jobs.json"
RUN_REGISTRY_FILE = SCRIPT_DIR / "run-registry.json"
CHAT_SESSIONS_FILE = SCRIPT_DIR / "chat-sessions.json"
CONTROL_FILE_NAME = "ralph-control.json"
EXPERIENCE_LIBRARY_ROOT = Path("/Users/xunova/数据资产/ai 业务运营/编程Agent中心")
CLAUDE_COMMAND = os.environ.get("RALPH_CLAUDE_COMMAND", "claude")
CODEX_COMMAND = os.environ.get("RALPH_CODEX_COMMAND", "/Applications/Codex.app/Contents/Resources/codex")
GHOSTTY_APP = "/Applications/Ghostty.app"
TERMINAL_APP = "/System/Applications/Utilities/Terminal.app"

RUNTIME_IGNORE_NAMES = {
    ".git",
    ".next",
    ".turbo",
    ".vite",
    ".cache",
    "node_modules",
    "dist",
    "build",
    "coverage",
    "out",
    "__pycache__",
    "backups",
    "run-registry.json",
    "tsconfig.tsbuildinfo",
    ".last-branch",
    "progress.txt",
    "story-state.json",
    "review-queue.json",
    "review-queues.json",
    "agent-jobs.json",
    "async-review-deliveries.json",
    "rate-limit-state.json",
}
RUNTIME_IGNORE_PATTERNS = [
    "builder-result*.json",
    "validator-result*.json",
    "*.pyc",
    ".DS_Store",
]

_state: dict = {
    "iteration": 0,
    "max_iterations": 50,
    "phase": "idle",
    "current_story": None,
    "started_at": None,
}
_state_lock = threading.Lock()


def set_state(
    iteration: int | None = None,
    phase: str | None = None,
    current_story: str | None = None,
) -> None:
    with _state_lock:
        if iteration is not None:
            _state["iteration"] = iteration
        if phase is not None:
            _state["phase"] = phase
        if current_story is not None:
            _state["current_story"] = current_story


def _read_json(path: Path, fallback):
    try:
        if path.exists():
            return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return fallback
    return fallback


def _read_json_strict(path: Path) -> dict:
    if not path.exists():
        raise ValueError(f"没有找到 prd.json：{path}。先点“新需求”生成 PRD 并转成 prd.json，或在输入框填入真实 prd.json 路径。")
    text = path.read_text(encoding="utf-8").strip()
    if not text:
        raise ValueError(f"prd.json 是空文件：{path}。请先生成有效 PRD，再导入执行副本。")
    try:
        payload = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ValueError(f"prd.json 不是合法 JSON：{path}（第 {exc.lineno} 行第 {exc.colno} 列）。") from exc
    if not isinstance(payload, dict):
        raise ValueError(f"prd.json 顶层必须是对象：{path}")
    if not isinstance(payload.get("userStories"), list):
        raise ValueError(f"prd.json 缺少 userStories 数组：{path}")
    return payload


def _command_exists(command: str) -> bool:
    if Path(command).exists():
        return True
    return shutil.which(command) is not None


def _choose_chat_command(preferred: str | None = None) -> tuple[str, str]:
    candidates = []
    if preferred:
        candidates.append(preferred)
    candidates.extend(["claude", "codex"])
    seen: set[str] = set()
    for candidate in candidates:
        if candidate in seen:
            continue
        seen.add(candidate)
        command = CLAUDE_COMMAND if candidate == "claude" else CODEX_COMMAND if candidate == "codex" else candidate
        if _command_exists(command):
            return candidate, command
    raise ValueError("Claude/Codex command not found")


def _write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _chat_session_key(mode: str | None, run_id: str | None, target_dir: Path) -> str:
    scope = mode or "workspace"
    if run_id and scope == "workspace":
        return f"workspace:{run_id}"
    if scope == "experience":
        return "experience"
    if scope == "source":
        return "source"
    return f"path:{target_dir}"


def _workspace_control_path(run: dict) -> Path:
    return Path(str(run.get("workspaceRoot"))).expanduser().resolve() / "scripts" / "ralph" / CONTROL_FILE_NAME


def _read_control(run: dict) -> dict:
    payload = _read_json(_workspace_control_path(run), {})
    return payload if isinstance(payload, dict) else {}


def _write_control(run: dict, pause_requested: bool) -> None:
    _write_json(
        _workspace_control_path(run),
        {"pauseRequested": pause_requested, "updatedAt": _now_iso()},
    )


def _now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _safe_slug(value: str) -> str:
    raw = value.strip().lower() or "run"
    chars = []
    previous_dash = False
    for ch in raw:
        if ch.isalnum() or ch in {"-", "_"}:
            chars.append(ch)
            previous_dash = False
        elif not previous_dash:
            chars.append("-")
            previous_dash = True
    slug = "".join(chars).strip("-_")
    return slug[:48] or "run"


def _pid_is_alive(pid: int | None) -> bool:
    if not pid:
        return False
    try:
        os.kill(int(pid), 0)
    except OSError:
        return False
    return True


def _load_registry() -> dict:
    payload = _read_json(RUN_REGISTRY_FILE, {})
    if not isinstance(payload, dict):
        payload = {}
    runs = payload.get("runs")
    if not isinstance(runs, list):
        runs = []
    return {
        "version": payload.get("version", 1),
        "sourceRoot": payload.get("sourceRoot", str(PROJECT_ROOT)),
        "experienceLibraryRoot": payload.get("experienceLibraryRoot", str(EXPERIENCE_LIBRARY_ROOT)),
        "runs": runs,
    }


def _save_registry(payload: dict) -> None:
    _write_json(RUN_REGISTRY_FILE, payload)


def _find_run(payload: dict, run_id: str) -> dict | None:
    for run in payload.get("runs", []):
        if str(run.get("runId")) == run_id:
            return run
    return None


def _latest_run(payload: dict) -> dict | None:
    runs = [run for run in payload.get("runs", []) if isinstance(run, dict)]
    if not runs:
        return None
    return max(
        runs,
        key=lambda run: str(run.get("updatedAt") or run.get("createdAt") or ""),
    )


def _enrich_run(run: dict) -> dict:
    worker_pid = run.get("workerPid")
    alive = _pid_is_alive(worker_pid)
    control = _read_control(run)
    pause_requested = bool(control.get("pauseRequested"))
    enriched = dict(run)
    enriched["workerAlive"] = alive
    enriched["pauseRequested"] = pause_requested
    if alive and pause_requested:
        enriched["status"] = "paused"
    elif worker_pid and not alive and enriched.get("status") == "running":
        enriched["status"] = "stopped"
    return enriched


def list_runs() -> dict:
    registry = _load_registry()
    registry["runs"] = [_enrich_run(run) for run in registry.get("runs", [])]
    return registry


def _copy_ignore(_: str, names: list[str]) -> set[str]:
    ignored: set[str] = set()
    for name in names:
        if name in RUNTIME_IGNORE_NAMES:
            ignored.add(name)
            continue
        if any(fnmatch.fnmatch(name, pattern) for pattern in RUNTIME_IGNORE_PATTERNS):
            ignored.add(name)
    return ignored


def _default_workspace_root(source_root: Path, run_id: str) -> Path:
    return Path.home() / "AI-code-runs" / source_root.name / run_id / "workspace"


def _write_experience_pointer(workspace_root: Path) -> None:
    ralph_dir = workspace_root / "scripts" / "ralph"
    if not ralph_dir.exists():
        return
    pointer = ralph_dir / "HARNESS_LIBRARY.md"
    pointer.write_text(
        "# Harness 经验库指针\n\n"
        "本执行目录只负责施工，AI coding 可复用错误经验要回写到：\n\n"
        f"`{EXPERIENCE_LIBRARY_ROOT}`\n\n"
        "重点看：\n\n"
        "- `harness-rules/PRD_RULES.md`：PRD/story/验收标准规则。\n"
        "- `harness-rules/BLOCKED_RULES.md`：blocked/retry/deferred 分类规则。\n"
        "- `harness-rules/VALIDATOR_RULES.md`：validator 审核证据规则。\n"
        "- `harness-rules/AGENT_FAILURES.md`：AI coding 常见失败模式。\n"
        "- `bootstrap/ensure_agent_center.py`：别人没有结构时自动创建。\n",
        encoding="utf-8",
    )


def _sync_agent_surfaces(source_root: Path, workspace_root: Path) -> None:
    """Ensure project-local agent instructions survive workspace creation."""
    for relative in ("AGENTS.md", ".codex"):
        source_path = source_root / relative
        target_path = workspace_root / relative
        if not source_path.exists() or target_path.exists():
            continue
        if source_path.is_dir():
            shutil.copytree(source_path, target_path, ignore=_copy_ignore)
        else:
            target_path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source_path, target_path)


def create_run(name: str | None = None, source_root: str | None = None, workspace_root: str | None = None) -> dict:
    source = Path(source_root).expanduser().resolve() if source_root else PROJECT_ROOT
    if not source.exists() or not source.is_dir():
        raise ValueError(f"sourceRoot does not exist: {source}")

    slug = _safe_slug(name or source.name)
    stamp = datetime.now().strftime("%Y%m%d%H%M%S")
    run_id = f"{stamp}-{slug}"
    workspace = Path(workspace_root).expanduser().resolve() if workspace_root else _default_workspace_root(source, run_id)
    if workspace.exists():
        raise ValueError(f"workspaceRoot already exists: {workspace}")

    workspace.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(source, workspace, ignore=_copy_ignore)
    _sync_agent_surfaces(source, workspace)
    _write_experience_pointer(workspace)

    run = {
        "runId": run_id,
        "name": name or slug,
        "sourceRoot": str(source),
        "workspaceRoot": str(workspace),
        "status": "created",
        "workerPid": None,
        "createdAt": _now_iso(),
        "updatedAt": _now_iso(),
        "experienceLibraryRoot": str(EXPERIENCE_LIBRARY_ROOT),
    }
    registry = _load_registry()
    registry["runs"].insert(0, run)
    _save_registry(registry)
    return run


def _target_dir_for_chat(run_id: str | None = None, mode: str | None = None) -> tuple[Path, dict | None, str | None]:
    registry = _load_registry()
    run = _find_run(registry, run_id) if run_id else None
    if mode == "experience":
        return EXPERIENCE_LIBRARY_ROOT.expanduser().resolve(), run, None
    if mode == "source":
        return Path(str(registry.get("sourceRoot") or PROJECT_ROOT)).expanduser().resolve(), run, None
    if run:
        return Path(str(run.get("workspaceRoot"))).expanduser().resolve(), run, None
    if mode == "workspace" and not run_id:
        latest_run = _latest_run(registry)
        if latest_run:
            return (
                Path(str(latest_run.get("workspaceRoot"))).expanduser().resolve(),
                latest_run,
                "latest_run",
            )
    return Path(str(registry.get("sourceRoot") or PROJECT_ROOT)).expanduser().resolve(), run, "source_fallback"


def _choose_terminal_app() -> tuple[str, str]:
    if Path(GHOSTTY_APP).exists():
        return "Ghostty", GHOSTTY_APP
    if Path(TERMINAL_APP).exists():
        return "Terminal", TERMINAL_APP
    raise ValueError("Ghostty and Terminal.app were not found")


def build_open_chat_plan(run_id: str | None = None, mode: str | None = None, preferred: str | None = None) -> dict:
    target_dir, run, fallback_reason = _target_dir_for_chat(run_id=run_id, mode=mode)
    resolved_mode = "experience" if mode == "experience" else "workspace" if run and mode != "source" else "source"
    agent, command = _choose_chat_command(preferred)
    terminal, terminal_app = _choose_terminal_app()
    session_key = _chat_session_key(resolved_mode, run.get("runId") if run else None, target_dir)
    session_title = f"Ralph {session_key}"
    title_command = "printf %s " + shlex.quote(f"\033]0;{session_title}\007")
    shell_command = f"{title_command}; cd {shlex.quote(str(target_dir))} && {shlex.quote(command)}"
    return {
        "agent": agent,
        "command": command,
        "terminal": terminal,
        "terminalApp": terminal_app,
        "targetDir": str(target_dir),
        "runId": run.get("runId") if run else None,
        "requestedRunId": run_id,
        "mode": resolved_mode,
        "requestedMode": mode,
        "fallbackReason": fallback_reason,
        "sessionKey": session_key,
        "sessionTitle": session_title,
        "shellCommand": shell_command,
    }


def _chat_session_record(plan: dict) -> dict | None:
    sessions = _read_json(CHAT_SESSIONS_FILE, {})
    if not isinstance(sessions, dict):
        return None
    record = sessions.get(plan["sessionKey"])
    return record if isinstance(record, dict) else None


def _update_chat_session(plan: dict, updates: dict) -> None:
    sessions = _read_json(CHAT_SESSIONS_FILE, {})
    if not isinstance(sessions, dict):
        sessions = {}
    existing = sessions.get(plan["sessionKey"])
    record = existing if isinstance(existing, dict) else {}
    now = _now_iso()
    record.setdefault("createdAt", now)
    record.update(
        {
            "sessionKey": plan["sessionKey"],
            "sessionTitle": plan["sessionTitle"],
            "terminal": plan["terminal"],
            "targetDir": plan["targetDir"],
            "runId": plan.get("runId"),
            "mode": plan.get("mode"),
            "updatedAt": now,
        }
    )
    record.update(updates)
    sessions[plan["sessionKey"]] = record
    _write_json(CHAT_SESSIONS_FILE, sessions)


def _terminal_match_script(plan: dict, record: dict | None = None) -> str:
    title = str((record or {}).get("sessionTitle") or plan["sessionTitle"])
    run_id = str(plan.get("runId") or "")
    target_dir = str(plan.get("targetDir") or "")
    if plan["terminal"] == "Ghostty":
        return (
            'tell application "System Events"\n'
            '  tell process "Ghostty"\n'
            '    repeat with w in windows\n'
            '      set windowName to name of w as text\n'
            f'      if windowName is {json.dumps(title)} or windowName contains {json.dumps(run_id)} or windowName contains {json.dumps(target_dir)} then\n'
            '        perform action "AXRaise" of w\n'
            '        return "found"\n'
            '      end if\n'
            '    end repeat\n'
            '  end tell\n'
            'end tell\n'
            'return "missing"\n'
        )
    return (
        'tell application "Terminal"\n'
        '  repeat with w in windows\n'
        '    repeat with t in tabs of w\n'
        '      set tabTitle to custom title of t as text\n'
        f'      if tabTitle is {json.dumps(title)} or tabTitle contains {json.dumps(run_id)} or tabTitle contains {json.dumps(target_dir)} then\n'
        '        set selected tab of w to t\n'
        '        set index of w to 1\n'
        '        activate\n'
        '        return "found"\n'
        '      end if\n'
        '    end repeat\n'
        '  end repeat\n'
        'end tell\n'
        'return "missing"\n'
    )


def _activate_existing_chat_session(plan: dict) -> dict:
    if plan.get("mode") != "workspace":
        return {"reused": False, "reason": "not_workspace"}
    record = _chat_session_record(plan)
    if not record:
        return {"reused": False, "reason": "session_not_found"}
    result = subprocess.run(
        ["osascript", "-e", _terminal_match_script(plan, record)],
        check=False,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        return {"reused": False, "reason": "osascript_failed", "details": result.stderr.strip()[-500:]}
    if "found" in result.stdout:
        _update_chat_session(
            plan,
            {
                "lastActivationAt": _now_iso(),
                "lastActivationStatus": "reused",
                "lastActivationReason": "matched_window_or_tab",
            },
        )
        return {"reused": True, "reason": "matched_window_or_tab"}
    return {"reused": False, "reason": "window_not_found"}


def _remember_chat_session(plan: dict, activation: dict | None = None) -> None:
    activation = activation or {}
    _update_chat_session(
        plan,
        {
            "lastOpenedAt": _now_iso(),
            "lastActivationAt": _now_iso(),
            "lastActivationStatus": "opened" if not activation.get("reused") else "reused",
            "lastActivationReason": activation.get("reason") or "opened_new_terminal",
        },
    )


def open_chat(run_id: str | None = None, mode: str | None = None, preferred: str | None = None, dry_run: bool = False) -> dict:
    plan = build_open_chat_plan(run_id=run_id, mode=mode, preferred=preferred)
    if dry_run:
        plan["opened"] = False
        plan["reused"] = False
        plan["dryRun"] = True
        return plan
    activation = _activate_existing_chat_session(plan)
    plan["activationReason"] = activation.get("reason")
    if plan.get("mode") == "workspace" and activation.get("reused"):
        plan["opened"] = True
        plan["reused"] = True
        plan["dryRun"] = False
        return plan
    if plan["terminal"] == "Ghostty":
        subprocess.Popen(
            ["open", "-na", plan["terminalApp"], "--args", "-e", "zsh", "-lc", plan["shellCommand"]],
            start_new_session=True,
        )
    else:
        applescript = (
            'tell application "Terminal"\n'
            '  activate\n'
            f'  do script {json.dumps(plan["shellCommand"])}\n'
            f'  set custom title of selected tab of front window to {json.dumps(plan["sessionTitle"])}\n'
            'end tell\n'
        )
        subprocess.Popen(["osascript", "-e", applescript], start_new_session=True)
    _remember_chat_session(plan, activation)
    plan["opened"] = True
    plan["reused"] = False
    plan["dryRun"] = False
    return plan


def _normalize_story(story: dict, priority: int) -> dict:
    normalized = dict(story)
    normalized.setdefault("id", f"US-{priority:03d}")
    normalized.setdefault("title", str(normalized.get("id")))
    normalized.setdefault("description", "")
    normalized.setdefault("acceptanceCriteria", [])
    normalized.setdefault("priority", priority)
    normalized.setdefault("passes", False)
    normalized.setdefault("notes", "")
    normalized.setdefault("retryCount", 0)
    normalized.setdefault("blocked", False)
    normalized.setdefault("storyRevision", 1)
    return normalized


def _story_definition(story: dict) -> dict:
    ignored = {
        "passes",
        "notes",
        "retryCount",
        "blocked",
        "pendingCodexReview",
        "requiresCodexReview",
        "validatorDeferred",
        "validationConfidence",
        "interrupted",
        "storyRevision",
    }
    return {key: value for key, value in story.items() if key not in ignored}


def merge_prd_stories(existing: dict, incoming: dict) -> tuple[dict, dict]:
    merged = dict(existing) if isinstance(existing, dict) else {}
    incoming = incoming if isinstance(incoming, dict) else {}
    merged.setdefault("userStories", [])
    if incoming.get("project") and not merged.get("project"):
        merged["project"] = incoming.get("project")
    if incoming.get("branchName") and not merged.get("branchName"):
        merged["branchName"] = incoming.get("branchName")
    if incoming.get("description"):
        merged["description"] = incoming.get("description")
    if incoming.get("github") and not merged.get("github"):
        merged["github"] = incoming.get("github")

    existing_stories = [story for story in merged.get("userStories", []) if isinstance(story, dict)]
    incoming_stories = [story for story in incoming.get("userStories", []) if isinstance(story, dict)]
    by_id = {str(story.get("id")): story for story in existing_stories if story.get("id")}
    summary = {"added": [], "updated": [], "conflicts": [], "unchanged": []}
    next_priority = max([int(story.get("priority") or 0) for story in existing_stories] or [0]) + 1

    for raw_story in incoming_stories:
        story_id = str(raw_story.get("id") or "").strip()
        if not story_id:
            story_id = f"US-{next_priority:03d}"
            raw_story = {**raw_story, "id": story_id}
        old = by_id.get(story_id)
        if old is None:
            new_story = _normalize_story(raw_story, next_priority)
            existing_stories.append(new_story)
            by_id[story_id] = new_story
            summary["added"].append(story_id)
            next_priority += 1
            continue

        incoming_priority = int(raw_story.get("priority") or old.get("priority") or next_priority)
        normalized_incoming = _normalize_story(raw_story, incoming_priority)
        if _story_definition(old) == _story_definition(normalized_incoming):
            summary["unchanged"].append(story_id)
            continue
        if old.get("passes"):
            summary["conflicts"].append({"storyId": story_id, "reason": "completed story differs; not overwritten"})
            continue
        if old.get("pendingCodexReview"):
            summary["conflicts"].append({"storyId": story_id, "reason": "story is under validation; not overwritten"})
            continue

        preserved = {
            key: old.get(key)
            for key in [
                "passes",
                "notes",
                "retryCount",
                "blocked",
                "pendingCodexReview",
                "requiresCodexReview",
                "validatorDeferred",
                "validationConfidence",
                "interrupted",
            ]
            if key in old
        }
        revision = int(old.get("storyRevision") or 1) + 1
        old.clear()
        old.update(normalized_incoming)
        old.update(preserved)
        old["storyRevision"] = revision
        summary["updated"].append(story_id)

    merged["userStories"] = sorted(existing_stories, key=lambda story: story.get("priority", 9999))
    return merged, summary


def _workspace_prd_path(run: dict) -> Path:
    return Path(str(run.get("workspaceRoot"))).expanduser().resolve() / "scripts" / "ralph" / "prd.json"


def import_prd(run_id: str, prd_path: str | None = None, prd_payload: dict | None = None) -> dict:
    registry = _load_registry()
    run = _find_run(registry, run_id)
    if not run:
        raise ValueError(f"unknown run: {run_id}")
    target_prd_path = _workspace_prd_path(run)
    if prd_payload is None:
        source_path = Path(prd_path).expanduser().resolve() if prd_path else PROJECT_ROOT / "scripts" / "ralph" / "prd.json"
        prd_payload = _read_json_strict(source_path)
    elif not isinstance(prd_payload.get("userStories"), list):
        raise ValueError("导入 payload 缺少 userStories 数组。")
    existing = _read_json(target_prd_path, {})
    merged, summary = merge_prd_stories(existing if isinstance(existing, dict) else {}, prd_payload)
    _write_json(target_prd_path, merged)
    run["lastPrdImportAt"] = _now_iso()
    run["updatedAt"] = _now_iso()
    _save_registry(registry)
    return {"run": _enrich_run(run), "summary": summary, "prdPath": str(target_prd_path)}


def retry_blocked(run_id: str, story_id: str | None = None) -> dict:
    registry = _load_registry()
    run = _find_run(registry, run_id)
    if not run:
        raise ValueError(f"unknown run: {run_id}")
    prd_path = _workspace_prd_path(run)
    prd = _read_json(prd_path, {})
    if not isinstance(prd, dict):
        raise ValueError(f"invalid prd json: {prd_path}")
    changed: list[str] = []
    for story in prd.get("userStories", []):
        if not isinstance(story, dict):
            continue
        if story_id and str(story.get("id")) != story_id:
            continue
        if story.get("passes") or not story.get("blocked"):
            continue
        story["blocked"] = False
        story["passes"] = False
        story["retryCount"] = int(story.get("retryCount") or 0) + 1
        story["notes"] = f"dashboard retry requested: {story.get('notes', '')}".strip()
        story.pop("pendingCodexReview", None)
        story.pop("pendingCodexReviewStartedAt", None)
        story.pop("pendingCodexReviewQueuedAt", None)
        story.pop("validatorDeferred", None)
        story.pop("validatorDeferredReason", None)
        story.pop("validatorRetryAfter", None)
        story.pop("validatorRetryAfterReadable", None)
        changed.append(str(story.get("id")))
    if not changed:
        raise ValueError("no blocked story matched")
    _write_json(prd_path, prd)
    run["lastRetryAt"] = _now_iso()
    run["updatedAt"] = _now_iso()
    _save_registry(registry)
    return {"run": _enrich_run(run), "retried": changed, "prdPath": str(prd_path)}


def start_run(run_id: str, extra_args: list[str] | None = None) -> dict:
    registry = _load_registry()
    run = _find_run(registry, run_id)
    if not run:
        raise ValueError(f"unknown run: {run_id}")
    _write_control(run, False)
    if _pid_is_alive(run.get("workerPid")):
        run["status"] = "running"
        run["updatedAt"] = _now_iso()
        _save_registry(registry)
        return _enrich_run(run)

    workspace = Path(str(run.get("workspaceRoot") or "")).expanduser().resolve()
    ralph_script = workspace / "scripts" / "ralph" / "ralph.py"
    if not ralph_script.exists():
        raise ValueError(f"ralph.py not found in workspace: {ralph_script}")

    args = list(extra_args or [])
    if "--watch" not in args:
        args.append("--watch")

    log_path = workspace / "scripts" / "ralph" / "ralph-worker.log"
    log_handle = log_path.open("a", encoding="utf-8")
    cmd = [sys.executable, str(ralph_script)] + args
    try:
        process = subprocess.Popen(
            cmd,
            cwd=str(workspace),
            stdout=log_handle,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
    finally:
        log_handle.close()
    run["workerPid"] = process.pid
    run["status"] = "running"
    run["startedAt"] = _now_iso()
    run["updatedAt"] = _now_iso()
    run["workerLog"] = str(log_path)
    _save_registry(registry)
    return _enrich_run(run)


def pause_run(run_id: str) -> dict:
    registry = _load_registry()
    run = _find_run(registry, run_id)
    if not run:
        raise ValueError(f"unknown run: {run_id}")
    _write_control(run, True)
    run["status"] = "paused"
    run["updatedAt"] = _now_iso()
    _save_registry(registry)
    return _enrich_run(run)


def resume_run(run_id: str) -> dict:
    registry = _load_registry()
    run = _find_run(registry, run_id)
    if not run:
        raise ValueError(f"unknown run: {run_id}")
    _write_control(run, False)
    if _pid_is_alive(run.get("workerPid")):
        run["status"] = "running"
    elif run.get("status") == "paused":
        run["status"] = "stopped"
    run["updatedAt"] = _now_iso()
    _save_registry(registry)
    return _enrich_run(run)


def _build_state_for_script_dir(script_dir: Path, runtime: dict | None = None) -> dict:
    prd_file = script_dir / "prd.json"
    progress_file = script_dir / "progress.txt"
    review_queue_file = script_dir / "review-queue.json"
    review_queues_file = script_dir / "review-queues.json"
    agent_jobs_file = script_dir / "agent-jobs.json"

    if runtime is None:
        with _state_lock:
            runtime = dict(_state)
    elapsed = int(time.time() - runtime["started_at"]) if runtime.get("started_at") else 0

    project = ""
    branch_name = ""
    stories = []
    prd = _read_json(prd_file, {})
    if isinstance(prd, dict):
        project = prd.get("project", "")
        branch_name = prd.get("branchName", "")
        stories = prd.get("userStories", []) if isinstance(prd.get("userStories"), list) else []

    logs = ""
    try:
        if progress_file.exists():
            logs = progress_file.read_text(encoding="utf-8")
    except Exception:
        pass

    review_queue = _read_json(review_queue_file, {"active_story_id": None, "items": []})
    if not isinstance(review_queue, dict):
        review_queue = {"active_story_id": None, "items": []}

    review_queues = {}
    review_queues_payload = _read_json(review_queues_file, {})
    if isinstance(review_queues_payload, dict):
        review_queues = review_queues_payload.get("queues", {}) if isinstance(review_queues_payload.get("queues"), dict) else {}
    if not review_queues and review_queue.get("active_story_id") and review_queue.get("items"):
        review_queues = {str(review_queue["active_story_id"]): review_queue}

    agent_jobs = {}
    agent_jobs_payload = _read_json(agent_jobs_file, {})
    if isinstance(agent_jobs_payload, dict):
        agent_jobs = agent_jobs_payload.get("jobs", {}) if isinstance(agent_jobs_payload.get("jobs"), dict) else {}

    control = _read_json(script_dir / CONTROL_FILE_NAME, {})
    pause_requested = bool(control.get("pauseRequested")) if isinstance(control, dict) else False
    phase = "paused" if pause_requested else runtime.get("phase", "idle")

    return {
        "runtime": {
            "iteration": runtime.get("iteration", 0),
            "max_iterations": runtime.get("max_iterations", 50),
            "phase": phase,
            "current_story": runtime.get("current_story"),
            "elapsed": elapsed,
            "pauseRequested": pause_requested,
        },
        "project": project,
        "branchName": branch_name,
        "stories": stories,
        "logs": logs,
        "reviewQueue": review_queue,
        "reviewQueues": review_queues,
        "agentJobs": agent_jobs,
    }


def _build_api_response() -> dict:
    body = _build_state_for_script_dir(SCRIPT_DIR)
    body["runs"] = list_runs().get("runs", [])
    body["experienceLibraryRoot"] = str(EXPERIENCE_LIBRARY_ROOT)
    return body


def _state_for_run(run_id: str) -> dict:
    registry = _load_registry()
    run = _find_run(registry, run_id)
    if not run:
        raise ValueError(f"unknown run: {run_id}")
    enriched = _enrich_run(run)
    script_dir = Path(str(run.get("workspaceRoot"))) / "scripts" / "ralph"
    runtime = {
        "iteration": 0,
        "max_iterations": 50,
        "phase": enriched.get("status", "created"),
        "current_story": None,
        "started_at": None,
    }
    state = _build_state_for_script_dir(script_dir, runtime=runtime)
    state["run"] = enriched
    state["runs"] = list_runs().get("runs", [])
    state["experienceLibraryRoot"] = str(EXPERIENCE_LIBRARY_ROOT)
    return state


class _Handler(BaseHTTPRequestHandler):
    def _send_json(self, payload: dict, status: int = 200) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_bytes(self, body: bytes, content_type: str = "text/html; charset=utf-8") -> None:
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_body(self) -> dict:
        length = int(self.headers.get("Content-Length") or 0)
        if not length:
            return {}
        raw = self.rfile.read(length).decode("utf-8")
        if not raw.strip():
            return {}
        parsed = json.loads(raw)
        if not isinstance(parsed, dict):
            raise ValueError("request body must be a JSON object")
        return parsed

    def do_OPTIONS(self) -> None:
        self._send_json({"ok": True})

    def do_GET(self) -> None:
        path = unquote(urlparse(self.path).path)
        try:
            if path == "/api/state":
                self._send_json(_build_api_response())
            elif path == "/api/runs":
                self._send_json(list_runs())
            elif path.startswith("/api/runs/") and path.endswith("/state"):
                parts = path.strip("/").split("/")
                if len(parts) == 4:
                    self._send_json(_state_for_run(parts[2]))
                else:
                    self._send_json({"error": "invalid run state path"}, 404)
            elif path in ("/", "/index.html"):
                self._send_bytes(HTML_FILE.read_bytes())
            elif path in ("/p", "/p.html"):
                self._send_bytes(PIXEL_HTML_FILE.read_bytes())
            else:
                self._send_json({"error": "not found"}, 404)
        except Exception as exc:
            self._send_json({"error": str(exc)}, 500)

    def do_POST(self) -> None:
        path = unquote(urlparse(self.path).path)
        try:
            payload = self._read_body()
            if path == "/api/runs":
                run = create_run(
                    name=payload.get("name"),
                    source_root=payload.get("sourceRoot"),
                    workspace_root=payload.get("workspaceRoot"),
                )
                self._send_json({"run": run, "runs": list_runs().get("runs", [])}, 201)
                return
            if path == "/api/open-chat":
                plan = open_chat(
                    run_id=payload.get("runId"),
                    mode=payload.get("mode"),
                    preferred=payload.get("preferred"),
                    dry_run=bool(payload.get("dryRun")),
                )
                self._send_json({"chat": plan})
                return
            if path.startswith("/api/runs/") and path.endswith("/start"):
                parts = path.strip("/").split("/")
                if len(parts) != 4:
                    self._send_json({"error": "invalid start path"}, 404)
                    return
                extra_args = payload.get("args") if isinstance(payload.get("args"), list) else None
                run = start_run(parts[2], extra_args=[str(arg) for arg in extra_args] if extra_args else None)
                self._send_json({"run": run, "runs": list_runs().get("runs", [])})
                return
            if path.startswith("/api/runs/") and path.endswith("/pause"):
                parts = path.strip("/").split("/")
                if len(parts) != 4:
                    self._send_json({"error": "invalid pause path"}, 404)
                    return
                run = pause_run(parts[2])
                self._send_json({"run": run, "runs": list_runs().get("runs", [])})
                return
            if path.startswith("/api/runs/") and path.endswith("/resume"):
                parts = path.strip("/").split("/")
                if len(parts) != 4:
                    self._send_json({"error": "invalid resume path"}, 404)
                    return
                run = resume_run(parts[2])
                self._send_json({"run": run, "runs": list_runs().get("runs", [])})
                return
            if path.startswith("/api/runs/") and path.endswith("/import-prd"):
                parts = path.strip("/").split("/")
                if len(parts) != 4:
                    self._send_json({"error": "invalid import path"}, 404)
                    return
                result = import_prd(
                    parts[2],
                    prd_path=payload.get("prdPath"),
                    prd_payload=payload.get("prd") if isinstance(payload.get("prd"), dict) else None,
                )
                self._send_json({**result, "runs": list_runs().get("runs", [])})
                return
            if path.startswith("/api/runs/") and path.endswith("/retry-blocked"):
                parts = path.strip("/").split("/")
                if len(parts) != 4:
                    self._send_json({"error": "invalid retry path"}, 404)
                    return
                result = retry_blocked(parts[2], story_id=payload.get("storyId"))
                self._send_json({**result, "runs": list_runs().get("runs", [])})
                return
            self._send_json({"error": "not found"}, 404)
        except Exception as exc:
            self._send_json({"error": str(exc)}, 500)

    def log_message(self, format: str, *args) -> None:
        _ = (format, args)
        pass


def _make_server(port: int) -> ThreadingHTTPServer:
    return ThreadingHTTPServer(("127.0.0.1", port), _Handler)


def start(port: int = 7331, max_iterations: int = 50, open_browser: bool = True) -> None:
    with _state_lock:
        _state["started_at"] = time.time()
        _state["max_iterations"] = max_iterations

    try:
        server = _make_server(port)
    except OSError:
        print(f"Dashboard already running or port unavailable: http://127.0.0.1:{port}")
        return

    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    url = f"http://127.0.0.1:{port}"
    print(f"Dashboard: {url}")

    if open_browser:
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()


def serve_forever(port: int = 7331, open_browser: bool = True) -> None:
    with _state_lock:
        _state["started_at"] = time.time()
    url = f"http://127.0.0.1:{port}"
    try:
        server = _make_server(port)
    except OSError:
        print(f"Dashboard already running or port unavailable: {url}")
        return
    print(f"Dashboard: {url}")
    if open_browser:
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    server.serve_forever()


def main() -> None:
    parser = argparse.ArgumentParser(description="Ralph dashboard server")
    parser.add_argument("--port", type=int, default=7331)
    parser.add_argument("--no-open", action="store_true")
    args = parser.parse_args()
    serve_forever(port=args.port, open_browser=not args.no_open)


if __name__ == "__main__":
    main()
