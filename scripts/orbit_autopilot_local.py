"""Opt-in Orbit Autopilot local runner command — DEVELOPMENT, not installed.

This tool is not an MCP server command or background service. It executes
one reviewed task per invocation, ONLY on an isolated Git clone. The user
must be physically present at the local terminal to confirm each invocation.
Such confirmation is not cryptographic authentication of the founder.
"""
from __future__ import annotations

import argparse
import json
import os
import shlex
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "source" / "runtime"))

import orbit_autopilot
import orbit_autopilot_mission
import orbit_autopilot_review
import orbit_autopilot_runner
import orbit_mcp


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Unreleased Orbit Autopilot bounded local mission supervisor")
    parser.add_argument("action", choices=(
        "preview", "run", "mission", "stop", "status", "timeline", "review-handoff"))
    parser.add_argument("--project-root", required=True,
                        help="Exact existing clean feature-branch Git project root")
    parser.add_argument("--project", required=True)
    parser.add_argument("--mission-id", required=True)
    parser.add_argument("--revision", type=int, default=1)
    parser.add_argument("--max-seconds", type=int, default=3600,
                        help="Foreground mission time budget, maximum 3600 seconds")
    parser.add_argument("--review-wait-seconds", type=int, default=3600,
                        help="Wait for independent task review, maximum 3600 seconds")
    parser.add_argument("--apply", action="store_true",
                        help="For review-handoff: explicitly record a verified, reviewed source handoff")
    parser.add_argument("--provider", choices=("codex", "claude"), default="codex",
                        help="Worker CLI for mission tasks: codex (default) or claude (edit-only headless Claude Code)")
    parser.add_argument("--test-command",
                        help="Mission: Orbit runs this test command itself after each task "
                             "and lets a reviewer model accept or rework it (no per-task human review)")
    parser.add_argument("--reviewer", choices=orbit_autopilot_review.REVIEWERS,
                        help="Reviewer CLI for --test-command; defaults to the other provider")
    parser.add_argument("--test-timeout", type=int, default=900,
                        help="Seconds allowed for --test-command, maximum 1800")
    parser.add_argument("--local-db",
                        help="Optional project-scoped SQLite path; defaults to Orbit's configured DB")
    args = parser.parse_args(argv)

    # A caller cannot override the host binary, sandbox, approval policy,
    # write scope, model, runner capacity, or machine permissions.
    root = orbit_mcp.project_root({"project_root": args.project_root})
    project = orbit_mcp.project_key({"project": args.project})
    mission = orbit_autopilot._mission_id({"mission_id": args.mission_id})
    if args.local_db:
        target = Path(args.local_db).expanduser().resolve()
        if target.is_dir():
            parser.error("--local-db must point to a SQLite file, not directory")
        os.environ["ORBIT_LOCAL_DB"] = str(target)
    auto_review = None
    if args.test_command:
        # shlex POSIX rules on Windows would eat backslashes in paths.
        argv_test = shlex.split(args.test_command, posix=os.name != "nt")
        reviewer = args.reviewer or ("codex" if args.provider == "claude" else "claude")
        try:
            auto_review = orbit_autopilot_review.AutoReviewConfig(
                tuple(argv_test), reviewer, test_timeout=args.test_timeout)
        except ValueError as exc:
            parser.error(str(exc))
    conn = orbit_mcp.db_connect()
    orbit_autopilot_runner.setup(conn)
    orbit_autopilot_mission.setup(conn)
    try:
        if args.action == "status":
            result = {
                "status": "STATUS_REPORTED",
                "mission": orbit_autopilot.charter(conn, root, project, {
                    "mission_id": mission, "action": "status"}),
                "supervisor": orbit_autopilot_mission.status(
                    conn, root, project, mission),
                "runner": orbit_autopilot_runner._public(
                    orbit_autopilot_runner._job(conn, root, project, mission)),
            }
        elif args.action == "timeline":
            result = orbit_autopilot_mission.timeline(conn, root, project, mission)
        elif args.action == "preview":
            result = orbit_autopilot_runner.preview(
                conn, root, project, mission, args.revision)
        elif args.action == "stop":
            result = orbit_autopilot_runner.stop(conn, root, project, mission)
        elif args.action == "review-handoff":
            plan = orbit_autopilot_runner.advance_reviewed(
                conn, root, project, mission, args.revision)
            if args.apply:
                if plan["status"] != "REVIEW_HANDOFF_READY":
                    print(json.dumps(plan, indent=2), flush=True)
                    return 2
                if not sys.stdin.isatty() or not sys.stdout.isatty():
                    print("BLOCKED: review handoff requires an interactive local terminal",
                          file=sys.stderr)
                    return 2
                print(json.dumps(plan, indent=2), flush=True)
                phrase = "ADVANCE " + mission + " " + plan["run_id"]
                try:
                    response = input("Type " + repr(phrase) + " to confirm reviewed source: ")
                except (EOFError, KeyboardInterrupt):
                    return 2
                if response != phrase:
                    print("BLOCKED: review handoff not confirmed", file=sys.stderr)
                    return 2
                result = orbit_autopilot_runner.advance_reviewed(
                    conn, root, project, mission, args.revision, confirm_write=True)
            else:
                result = plan
        elif args.action == "mission":
            charter = orbit_autopilot.charter(conn, root, project, {
                "mission_id": mission, "action": "status"})
            if charter["status"] != "ACTIVE" or charter.get("revision") != args.revision:
                print(json.dumps({"status": "HOLD_MISSION_NOT_ACTIVE_OR_STALE",
                                  "mission": charter}, indent=2), flush=True)
                return 2
            body = charter["charter"]
            prior_run = orbit_autopilot_mission.status(conn, root, project, mission)
            resuming = prior_run["status"] in {"WAITING_REVIEW", "PAUSED", "RUNNING"}
            challenge = "RUN MISSION " + mission + " " + str(args.revision)
            if not sys.stdin.isatty() or not sys.stdout.isatty():
                print("BLOCKED: mission execution requires an interactive local terminal",
                      file=sys.stderr)
                return 2
            print(json.dumps({
                "mission_id": mission, "mission_revision": args.revision,
                "objective": body["objective"], "task_keys": body["task_keys"],
                "allowed_paths": body["allowed_paths"], "branch": body["branch"],
                "expires_at": body["expires_at"],
                "max_attempts_per_task": body["max_attempts_per_task"],
                "execution_adapter": ("local Claude Code CLI (edit-only)" if args.provider == "claude"
                                      else "local Codex CLI") + " in isolated temporary clones",
                "existing_run_state": prior_run["status"],
                "auto_review": (dict(auto_review.public(),
                                     same_vendor_review=auto_review.reviewer == args.provider,
                                     commits_to=body["branch"], pushes=False)
                                if auto_review else None),
                "approval_scope": ("One local approval authorizes this bounded charter. Orbit runs the test command, "
                                   "the reviewer model accepts or reworks each task, and accepted work is committed "
                                   "to the charter branch (never pushed or merged)." if auto_review else
                                   "One local approval authorizes this bounded charter; every task still stops for independent review and exact source handoff."),
                "merge_release_deploy_authorized": False,
            }, indent=2), flush=True)
            if resuming:
                print("Resuming the existing mission approval; the supervisor revalidates the original charter and revision before continuing.",
                      flush=True)
            else:
                try:
                    response = input("Type " + repr(challenge) + " to approve the mission: ")
                except (EOFError, KeyboardInterrupt):
                    print("BLOCKED: mission approval cancelled", file=sys.stderr)
                    return 2
                if response != challenge:
                    print("BLOCKED: mission approval not supplied", file=sys.stderr)
                    return 2
            result = orbit_autopilot_mission.run_mission(
                conn, root, project, mission, args.revision,
                operator_confirmed=True, max_seconds=args.max_seconds,
                review_wait_seconds=args.review_wait_seconds,
                provider=args.provider, auto_review=auto_review)
        else:
            plan = orbit_autopilot_runner.preview(
                conn, root, project, mission, args.revision)
            if plan["status"] != "READY_FOR_LOCAL_OPERATOR_REVIEW":
                print(json.dumps(plan, indent=2), flush=True)
                return 2
            if not sys.stdin.isatty() or not sys.stdout.isatty():
                print("BLOCKED: --run requires an interactive local terminal; "
                      "no stdin pipe, redirected output or headless bypass is permitted", file=sys.stderr)
                return 2
            print(json.dumps(plan, indent=2), flush=True)
            challenge = "RUN " + mission + " " + plan["task_key"]
            print("One locally sandboxed Codex task only. This will consume host "
                  "quota, may edit an isolated temporary clone and will stop "
                  "for independent review. No merge, publish or deploy.")
            try:
                response = input("Type " + repr(challenge) + " to approve: ")
            except (EOFError, KeyboardInterrupt):
                print("BLOCKED: local operator input unavailable or cancelled",
                      file=sys.stderr)
                return 2
            if response != challenge:
                print("BLOCKED: approval not supplied", file=sys.stderr)
                return 2
            result = orbit_autopilot_runner.run_once(
                conn, root, project, mission, args.revision,
                operator_confirmed=True, provider=args.provider)
        print(json.dumps(result, indent=2), flush=True)
        return 0 if result["status"] in {
            "READY_FOR_LOCAL_OPERATOR_REVIEW", "REVIEW_REQUIRED",
            "STOP_REQUESTED", "STOPPED", "NO_RUN",
            "REVIEW_HANDOFF_READY", "REVIEW_HANDOFF_RECORDED",
            "COMPLETED", "WAITING_REVIEW", "PAUSED", "STATUS_REPORTED"} else 2
    finally:
        conn.close()


if __name__ == "__main__":
    raise SystemExit(main())
