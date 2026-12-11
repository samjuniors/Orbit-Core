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
import orbit_autopilot_planner
import orbit_autopilot_review
import orbit_autopilot_runner
import orbit_mcp


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Unreleased Orbit Autopilot bounded local mission supervisor")
    parser.add_argument("action", choices=(
        "preview", "run", "mission", "autopilot", "publish", "stop", "status", "timeline",
        "review-handoff"))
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
    parser.add_argument("--provider", choices=tuple(orbit_autopilot_runner.PROVIDERS), default="codex",
                        help="Worker CLI for mission tasks: codex (default), claude (edit-only headless "
                             "Claude Code) or antigravity (edit-only headless agy; not verified live)")
    parser.add_argument("--test-command",
                        help="Mission: Orbit runs this test command itself after each task "
                             "and lets a reviewer model accept or rework it (no per-task human review)")
    parser.add_argument("--reviewer", choices=orbit_autopilot_review.REVIEWERS,
                        help="Reviewer CLI for --test-command; defaults to the other provider")
    parser.add_argument("--test-timeout", type=int, default=900,
                        help="Seconds allowed for --test-command, maximum 1800")
    parser.add_argument("--goal",
                        help="Autopilot: the goal a read-only planner model splits into tasks "
                             "(24..750 characters); becomes the charter objective")
    parser.add_argument("--planner", choices=orbit_autopilot_planner.PLANNERS,
                        help="Autopilot planner CLI; defaults to --provider (claude for antigravity)")
    parser.add_argument("--draft-pr", action="store_true",
                        help="Autopilot: after a completed mission, push the branch and open a DRAFT PR")
    parser.add_argument("--base",
                        help="Base branch for the draft PR; defaults to origin's default branch")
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
    if args.action == "autopilot" and not (args.goal and auto_review):
        parser.error("autopilot requires --goal and --test-command")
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
        elif args.action == "publish":
            base = args.base or orbit_autopilot_planner.default_base(root)
            if not _confirm("PUBLISH " + mission, {
                    "mission_id": mission, "pushes_branch": True, "opens": "draft pull request",
                    "base": base, "merge_release_deploy_authorized": False}):
                return 2
            result = orbit_autopilot_planner.publish_draft_pr(conn, root, project, mission, base)
        elif args.action == "autopilot":
            result = _autopilot(conn, root, project, mission, args, auto_review)
            if result is None:
                return 2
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
                "execution_adapter": {"claude": "local Claude Code CLI (edit-only)",
                                      "antigravity": "local Antigravity CLI (edit-only, not verified live)",
                                      }.get(args.provider, "local Codex CLI") + " in isolated temporary clones",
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
            "COMPLETED", "WAITING_REVIEW", "PAUSED", "STATUS_REPORTED",
            "DRAFT_PR_OPENED"} else 2
    finally:
        conn.close()


def _confirm(phrase, shown):
    """Show what is being approved and require the exact phrase at a real terminal."""
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        print("BLOCKED: this action requires an interactive local terminal", file=sys.stderr)
        return False
    print(json.dumps(shown, indent=2), flush=True)
    try:
        response = input("Type " + repr(phrase) + " to approve: ")
    except (EOFError, KeyboardInterrupt):
        response = None
    if response != phrase:
        print("BLOCKED: approval not supplied", file=sys.stderr)
        return False
    return True


def _autopilot(conn, root, project, mission, args, auto_review):
    """Goal -> planned tasks -> ONE approval -> charter -> mission -> optional draft PR."""
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        print("BLOCKED: autopilot requires an interactive local terminal", file=sys.stderr)
        return None
    goal = args.goal.strip()
    try:
        orbit_autopilot._bounded(goal, "goal", 24, 750)
        branch = orbit_autopilot._branch(orbit_autopilot_runner._source_branch(root))
    except ValueError as exc:
        return {"status": "HOLD_AUTOPILOT_PRECONDITION", "reason": str(exc)}
    if orbit_autopilot.charter(conn, root, project, {
            "mission_id": mission, "action": "status"})["status"] != "NO_MISSION":
        return {"status": "HOLD_MISSION_ID_ALREADY_USED",
                "next": "Use the mission action to resume it, or pick a new --mission-id"}
    base = (args.base or orbit_autopilot_planner.default_base(root)) if args.draft_pr else None
    if args.draft_pr and not base:
        return {"status": "HOLD_PUBLISH_BASE_REQUIRED", "next": "Pass --base"}
    planner = args.planner or (args.provider if args.provider in orbit_autopilot_planner.PLANNERS
                               else "claude")
    print("Planning with " + planner + " (read-only)...", flush=True)
    tasks, allowed, error = orbit_autopilot_planner.draft_plan(root, goal, mission, planner)
    if error:
        return {"status": "HOLD_PLAN_UNAVAILABLE", "reason": error}
    problems = orbit_autopilot_planner.preview_plan(conn, root, project, mission, goal, tasks)
    if problems:
        return {"status": "HOLD_PLAN_INVALID", "problems": problems, "tasks": tasks}
    shown = {
        "mission_id": mission, "goal": goal, "branch": branch,
        "planned_by": planner + " (model proposal; review the tasks and paths)",
        "tasks": [{k: t[k] for k in ("task_key", "role", "goal", "write_paths", "depends_on")}
                  for t in tasks],
        "allowed_paths": allowed,
        "worker": args.provider + " CLI in isolated temporary clones",
        "auto_review": dict(auto_review.public(),
                            same_vendor_review=auto_review.reviewer == args.provider),
        "commits_to": branch,
        "at_end": ("push " + branch + " and open a DRAFT pull request into " + base
                   if args.draft_pr else "nothing is pushed"),
        "merge_release_deploy_authorized": False,
    }
    if not _confirm("RUN AUTOPILOT " + mission, shown):
        return None
    try:
        activated = orbit_autopilot_planner.apply_plan(
            conn, root, project, mission, goal, branch, tasks, allowed,
            "local-operator autopilot " + mission)
    except ValueError as exc:
        activated = {"status": "INVALID", "reason": str(exc)}
    if activated["status"] != "CHARTER_RECORDED":
        return {"status": "HOLD_CHARTER_NOT_ACTIVATED", "result": activated}
    result = orbit_autopilot_mission.run_mission(
        conn, root, project, mission, activated["revision"],
        operator_confirmed=True, max_seconds=args.max_seconds,
        review_wait_seconds=args.review_wait_seconds,
        provider=args.provider, auto_review=auto_review)
    if args.draft_pr and result["status"] == "COMPLETED":
        result = dict(result, publish=orbit_autopilot_planner.publish_draft_pr(
            conn, root, project, mission, base))
    return result


if __name__ == "__main__":
    raise SystemExit(main())
