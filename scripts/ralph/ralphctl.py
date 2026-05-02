#!/usr/bin/env python3
"""Small control CLI for Ralph dashboard runs."""

from __future__ import annotations

import argparse
import json
import sys

import dashboard


def print_json(payload: dict) -> None:
    print(json.dumps(payload, ensure_ascii=False, indent=2))


def main() -> None:
    parser = argparse.ArgumentParser(description="Ralph control CLI")
    subparsers = parser.add_subparsers(dest="command", required=True)

    dashboard_parser = subparsers.add_parser("dashboard", help="start persistent dashboard server")
    dashboard_parser.add_argument("--port", type=int, default=7331)
    dashboard_parser.add_argument("--no-open", action="store_true")

    runs_parser = subparsers.add_parser("runs", help="list managed execution runs")
    runs_parser.set_defaults(command="runs")

    new_run_parser = subparsers.add_parser("new-run", help="copy source project into a new workspace")
    new_run_parser.add_argument("--name", default=None, help="run name / feature slug")
    new_run_parser.add_argument("--source", default=None, help="source project root")
    new_run_parser.add_argument("--workspace", default=None, help="explicit workspace root")

    start_parser = subparsers.add_parser("start", help="start Ralph inside a workspace run")
    start_parser.add_argument("run_id")
    start_parser.add_argument("--skip-preflight", action="store_true", help="pass through to ralph.py")
    start_parser.add_argument("--sync-validator", action="store_true", help="pass through to ralph.py")

    import_parser = subparsers.add_parser("import-prd", help="merge a prd.json into a workspace run")
    import_parser.add_argument("run_id")
    import_parser.add_argument("--prd", dest="prd_path", default=None, help="prd.json path; defaults to source scripts/ralph/prd.json")

    pause_parser = subparsers.add_parser("pause", help="pause Ralph at the next story boundary")
    pause_parser.add_argument("run_id")

    resume_parser = subparsers.add_parser("resume", help="resume a paused Ralph run")
    resume_parser.add_argument("run_id")

    retry_parser = subparsers.add_parser("retry-blocked", help="turn blocked story back into retry")
    retry_parser.add_argument("run_id")
    retry_parser.add_argument("--story", dest="story_id", default=None, help="story id; defaults to all blocked stories")

    chat_parser = subparsers.add_parser("open-chat", help="open Ghostty with Claude/Codex in source or workspace")
    chat_parser.add_argument("--run", dest="run_id", default=None, help="run id to open workspace")
    chat_parser.add_argument("--mode", choices=["source", "workspace", "experience"], default=None)
    chat_parser.add_argument("--preferred", choices=["claude", "codex"], default=None)
    chat_parser.add_argument("--dry-run", action="store_true", help="print launch plan without opening Ghostty")

    args = parser.parse_args()

    try:
        if args.command == "dashboard":
            dashboard.serve_forever(port=args.port, open_browser=not args.no_open)
            return
        if args.command == "runs":
            print_json(dashboard.list_runs())
            return
        if args.command == "new-run":
            run = dashboard.create_run(name=args.name, source_root=args.source, workspace_root=args.workspace)
            print_json({"run": run})
            return
        if args.command == "start":
            extra_args: list[str] = []
            if args.skip_preflight:
                extra_args.append("--skip-preflight")
            if args.sync_validator:
                extra_args.append("--sync-validator")
            run = dashboard.start_run(args.run_id, extra_args=extra_args)
            print_json({"run": run})
            return
        if args.command == "import-prd":
            result = dashboard.import_prd(args.run_id, prd_path=args.prd_path)
            print_json(result)
            return
        if args.command == "pause":
            run = dashboard.pause_run(args.run_id)
            print_json({"run": run})
            return
        if args.command == "resume":
            run = dashboard.resume_run(args.run_id)
            print_json({"run": run})
            return
        if args.command == "retry-blocked":
            result = dashboard.retry_blocked(args.run_id, story_id=args.story_id)
            print_json(result)
            return
        if args.command == "open-chat":
            chat = dashboard.open_chat(
                run_id=args.run_id,
                mode=args.mode,
                preferred=args.preferred,
                dry_run=args.dry_run,
            )
            print_json({"chat": chat})
            return
    except Exception as exc:
        print(f"ralphctl: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
