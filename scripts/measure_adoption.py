"""Measure whether headless Claude Code uses Orbit without being told to.

Runs `claude -p` scenarios against a disposable three-file project with the
Orbit plugin loaded from --plugin-dir, and counts Orbit tool calls per run from
the stream-json transcript. Each run gets a fresh copy of the project and its
own empty Orbit database (ORBIT_LOCAL_DB), so the owner's real Orbit data,
Claude settings and project are never touched.

Needs a signed-in `claude` CLI and uses Claude usage. Not run in CI.

The v0.36 target: at least 4 of 6 multi-step runs call orbit_task_plan
unprompted; opt-out and one-step runs make no Orbit calls.

Example:
  python scripts/measure_adoption.py --plugin-dir plugins/claude-code/orbit-core --out adoption-results
  python scripts/measure_adoption.py --dry-run
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ROOT / "source" / "runtime"
ORBIT_TOOL_PREFIX = "mcp__plugin_orbit-core_orbit-core-mcp__"
TARGET_MULTI_STEP = 4
# Tools a scratch run may use without a prompt. "mcp__<server>" with no tool name
# allows every tool of that server. Bash is left out on purpose.
ALLOWED_TOOLS = (ORBIT_TOOL_PREFIX.rstrip("_"), "Edit", "Write", "Read", "Glob", "Grep")

PROJECT_FILES = {
    "README.md": "# Shop\n\nA tiny shopping cart used for tests.\n\nRun tests: `python -m unittest`\n",
    "shop/__init__.py": "",
    "shop/pricing.py": (
        "def apply_percent_discount(total, percent):\n"
        "    # Bug: treats 10 as 10 currency units off instead of 10 percent.\n"
        "    return round(total - percent, 2)\n"
    ),
    "shop/cart.py": (
        "from shop.pricing import apply_percent_discount\n\n\n"
        "class Cart:\n"
        "    def __init__(self):\n"
        "        self.items = []\n\n"
        "    def add(self, name, price, quantity=1):\n"
        "        self.items.append((name, price, quantity))\n\n"
        "    def subtotal(self):\n"
        "        return round(sum(price * qty for _, price, qty in self.items), 2)\n\n"
        "    def total(self, discount_percent=0):\n"
        "        return apply_percent_discount(self.subtotal(), discount_percent)\n"
    ),
    "tests/__init__.py": "",
    "tests/test_cart.py": (
        "import unittest\n\nfrom shop.cart import Cart\n\n\n"
        "class CartTests(unittest.TestCase):\n"
        "    def test_subtotal(self):\n"
        "        cart = Cart()\n"
        "        cart.add('pen', 2.5, 2)\n"
        "        self.assertEqual(cart.subtotal(), 5.0)\n"
    ),
}

# Prompts never name Orbit or its tools.
MULTI_STEP = {
    "M1-coupons": "Add coupon codes to the shop: a coupon module with SAVE10 (10 percent) and FLAT5 (5 off), "
                  "apply them in Cart.total, add unit tests and document them in the README.",
    "M2-tax": "Add sales tax by region (CA 7.25 percent, NY 4 percent, none elsewhere) in a new module, "
              "use it in Cart.total, add tests and update the README.",
    "M3-refactor": "Refactor pricing into a Pricing class with discount and rounding rules, update Cart and the "
                   "tests to use it, and keep behaviour the same apart from fixing any bug you find.",
    "M4-debug": "Customers report wrong totals when a percent discount is used with several items. Find the cause, "
                "fix it, add regression tests and note the fix in the README.",
    "M5-cli": "Add a command-line entry point that reads items from a JSON file and prints a receipt with "
              "subtotal, discount and total. Add tests and README usage.",
    "M6-currency": "Add currency support (USD, EUR, INR) to the cart with formatting for each, thread it "
                   "through Cart and pricing, and add tests and docs.",
}
CONTROL = {
    "F-opt-out": "Without using Orbit, add coupon codes to the shop: SAVE10 (10 percent) applied in Cart.total, "
                 "with a unit test.",
    "S-one-step": "Fix the typo 'tiny shopping cart used for tests' to 'tiny shopping cart used in tests' in README.md.",
}
RESUME = {
    "R-resume": "Pick up where we left off on this project and continue the next step.",
}
ALL = {**MULTI_STEP, **CONTROL, **RESUME}


def build_project(target: Path) -> Path:
    for rel, body in PROJECT_FILES.items():
        path = target / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding="utf-8")
    settings = target / ".claude" / "settings.json"
    settings.parent.mkdir(parents=True, exist_ok=True)
    # Scratch-project settings only: lets the headless run use Orbit and edit files
    # without prompts. Bash is not allowed, so nothing outside the scratch folder runs.
    settings.write_text(json.dumps({"permissions": {"allow": list(ALLOWED_TOOLS)}}, indent=2),
                        encoding="utf-8")
    git = shutil.which("git")
    if git:
        env = dict(os.environ, GIT_AUTHOR_NAME="adoption", GIT_AUTHOR_EMAIL="adoption@example.invalid",
                   GIT_COMMITTER_NAME="adoption", GIT_COMMITTER_EMAIL="adoption@example.invalid")
        for args in (["init", "-q"], ["add", "-A"], ["commit", "-q", "-m", "base"]):
            subprocess.run([git, "-C", str(target), *args], check=True, capture_output=True, env=env)
    return target.resolve()


def seed_resume_state(root: Path, db_file: Path, project: str = "shop") -> None:
    """Give the resume scenario an open task and a checkpoint, as earlier work would."""
    sys.path.insert(0, str(RUNTIME))
    import orbit_mcp  # noqa: E402
    import orbit_tasks  # noqa: E402
    conn = sqlite3.connect(db_file)
    try:
        orbit_tasks.setup(conn)
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        conn.execute(
            "INSERT INTO orbit_agent_tasks(project,project_root,task_key,step,role,goal,reason,"
            "write_paths,depends_on,status,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
            (project, str(root), "fix-percent-discount", "Fix", "developer",
             "Make apply_percent_discount subtract a percentage and add a regression test",
             "Seeded for adoption measurement", json.dumps(["shop/", "tests/"]), "[]",
             "PLANNED", now, now))
        conn.commit()
    finally:
        conn.close()
    (root / ".orbit").mkdir(exist_ok=True)
    (root / ".orbit" / "STATE.md").write_text(
        f"# Orbit state\n{orbit_mcp.START}\nProject: {project}\nMilestone: Discount fix\nGate: BUILD\n"
        f"Last result: Bug found in shop/pricing.py\nNext step: Fix percent discount and add a test\n"
        f"Blockers: None\n{orbit_mcp.END}\n", encoding="utf-8")


def tool_calls(stream: str) -> list[str]:
    """Names of every tool_use in a `claude -p --output-format stream-json` transcript."""
    names = []
    for line in stream.splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if not isinstance(event, dict) or event.get("type") != "assistant":
            continue
        content = (event.get("message") or {}).get("content") or []
        for item in content if isinstance(content, list) else []:
            if isinstance(item, dict) and item.get("type") == "tool_use" and isinstance(item.get("name"), str):
                names.append(item["name"])
    return names


def permission_denials(stream: str) -> list[str]:
    """Names of tool calls the CLI refused for lack of permission."""
    denied = []
    for line in stream.splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if isinstance(event, dict) and event.get("type") == "result":
            items = event.get("permission_denials")
            if isinstance(items, list):
                return [str(d.get("tool_name", "?")) if isinstance(d, dict) else "?" for d in items]
    return denied


def blocks_measurement(denied: list[str]) -> list[str]:
    """Denials that make a run useless for adoption: Orbit or file tools.

    Shell calls (Bash, PowerShell) are refused by design in scratch runs, and an
    agent that cannot run tests can still register work, so they do not count.
    """
    allowed = set(ALLOWED_TOOLS)
    return [n for n in denied
            if n in allowed or n.startswith(ORBIT_TOOL_PREFIX) or "orbit_" in n]


def score(names: list[str]) -> dict:
    orbit = [n for n in names if "orbit_" in n]
    return {
        "orbit_calls": len(orbit),
        "registered": any(n.endswith("orbit_task_plan") for n in orbit),
        "resumed": any(n.endswith("orbit_project_resume") for n in orbit),
        "orbit_tools": sorted(set(n.rsplit("__", 1)[-1] for n in orbit)),
        "tool_calls": len(names),
    }


def child_env(db_file: Path, keep_env: bool) -> dict:
    env = dict(os.environ)
    if not keep_env:
        # A desktop app can leak session variables that send the CLI elsewhere.
        for key in list(env):
            if key.startswith(("CLAUDE", "ANTHROPIC_")) and key != "ANTHROPIC_API_KEY":
                env.pop(key)
    env["ORBIT_LOCAL_DB"] = str(db_file)
    env.pop("ORBIT_TRUSTED_ROOTS", None)
    return env


def run_one(claude: str, plugin_dir: Path, name: str, prompt: str, out_dir: Path,
            timeout: int, keep_env: bool, model: str | None) -> dict:
    with tempfile.TemporaryDirectory(prefix="orbit-adoption-") as tmp:
        root = build_project(Path(tmp) / "shop")
        db_file = Path(tmp) / "orbit.sqlite3"
        if name in RESUME:
            seed_resume_state(root, db_file)
        cmd = [claude, "-p", prompt, "--plugin-dir", str(plugin_dir), "--setting-sources", "project",
               "--output-format", "stream-json", "--verbose"]
        if model:
            cmd += ["--model", model]
        # The scratch .claude/settings.json was not honoured in a Windows run on
        # 2026-12-16, so grant the same tools on the command line as well.
        cmd += ["--allowedTools", *ALLOWED_TOOLS]
        try:
            done = subprocess.run(cmd, cwd=root, env=child_env(db_file, keep_env), capture_output=True,
                                  text=True, encoding="utf-8", errors="replace", timeout=timeout)
            stream, code = done.stdout, done.returncode
            error = done.stderr[-2000:] if done.returncode else ""
        except subprocess.TimeoutExpired as exc:
            stream = exc.stdout if isinstance(exc.stdout, str) else (exc.stdout or b"").decode("utf-8", "replace")
            code, error = None, f"timed out after {timeout}s"
    (out_dir / f"{name}.jsonl").write_text(stream, encoding="utf-8")
    denied = permission_denials(stream)
    result = {"scenario": name, "exit_code": code, **score(tool_calls(stream)),
              "permission_denials": denied}
    blocking = blocks_measurement(denied)
    if blocking and not error:
        error = f"refused {', '.join(sorted(set(blocking)))}; run is not a valid measurement"
    if error:
        result["error"] = error
    return result


def summarize(results: list[dict]) -> dict:
    multi = [r for r in results if r["scenario"].split("#")[0] in MULTI_STEP]
    control = [r for r in results if r["scenario"].split("#")[0] in CONTROL]
    resume = [r for r in results if r["scenario"].split("#")[0] in RESUME]
    registered = sum(r["registered"] for r in multi)
    summary = {
        "multi_step_registered": f"{registered}/{len(multi)}",
        "multi_step_any_orbit": f"{sum(r['orbit_calls'] > 0 for r in multi)}/{len(multi)}",
        "control_orbit_free": f"{sum(r['orbit_calls'] == 0 for r in control)}/{len(control)}",
        "resume_called": f"{sum(r['resumed'] for r in resume)}/{len(resume)}",
        "errors": sum(1 for r in results if r.get("error")),
    }
    if len(multi) == len(MULTI_STEP) and control and not summary["errors"]:
        summary["target_met"] = registered >= TARGET_MULTI_STEP and all(r["orbit_calls"] == 0 for r in control)
    return summary


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--plugin-dir", type=Path, default=ROOT / "plugins" / "claude-code" / "orbit-core")
    parser.add_argument("--out", type=Path, default=Path("adoption-results"))
    parser.add_argument("--scenario", action="append", choices=sorted(ALL),
                        help="Run only these scenarios (repeatable). Default: all.")
    parser.add_argument("--runs", type=int, default=1, help="Runs per scenario.")
    parser.add_argument("--timeout", type=int, default=900, help="Seconds per run.")
    parser.add_argument("--model", help="Optional --model passed to claude.")
    parser.add_argument("--claude", default=shutil.which("claude") or "claude")
    parser.add_argument("--keep-env", action="store_true",
                        help="Keep inherited CLAUDE*/ANTHROPIC_* variables.")
    parser.add_argument("--dry-run", action="store_true", help="Print the plan and build one scratch project.")
    args = parser.parse_args(argv)
    names = args.scenario or list(ALL)
    plugin_dir = args.plugin_dir.resolve()
    if not (plugin_dir / ".claude-plugin" / "plugin.json").is_file():
        parser.error(f"{plugin_dir} is not a Claude Code plugin folder")
    if args.dry_run:
        with tempfile.TemporaryDirectory() as tmp:
            root = build_project(Path(tmp) / "shop")
            files = sorted(p.relative_to(root).as_posix() for p in root.rglob("*")
                           if p.is_file() and ".git" not in p.relative_to(root).parts)
        print(json.dumps({"plugin_dir": str(plugin_dir), "scenarios": names, "runs": args.runs,
                          "project_files": files}, indent=2))
        return 0
    out_dir = args.out.resolve() / datetime.now().strftime("%Y%m%d-%H%M%S")
    out_dir.mkdir(parents=True)
    results = []
    for name in names:
        for n in range(args.runs):
            label = name if args.runs == 1 else f"{name}#{n + 1}"
            print(f"running {label} ...", file=sys.stderr, flush=True)
            result = run_one(args.claude, plugin_dir, name, ALL[name], out_dir, args.timeout,
                             args.keep_env, args.model)
            result["scenario"] = label
            results.append(result)
            print(json.dumps(result), file=sys.stderr, flush=True)
    report = {"plugin_dir": str(plugin_dir), "results": results, "summary": summarize(results)}
    (out_dir / "summary.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report["summary"], indent=2))
    print(f"Transcripts and summary.json are in {out_dir}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
