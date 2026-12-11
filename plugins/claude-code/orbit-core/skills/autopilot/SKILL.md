---
name: autopilot
description: Prepare an Orbit Autopilot mission - check the branch and test command, then give the exact local command that plans, runs, tests, reviews and commits the work after one approval.
argument-hint: <goal for the mission>
disable-model-invocation: true
---
# /autopilot — prepare a supervised Orbit Autopilot mission

Goal: $ARGUMENTS

Orbit Autopilot runs outside this chat: a local supervisor asks a read-only
planner model to split the goal into tasks, shows the plan, and after ONE typed
approval runs each task with a headless worker in an isolated clone. Orbit runs
the test command itself, a reviewer model accepts or reworks each task, and
accepted work is committed to the current feature branch. With `--draft-pr` it
pushes that branch and opens a draft pull request at the end. It never merges,
releases or deploys.

You only prepare the command; do **not** run it yourself. It needs the user's
own interactive terminal for the approval, and this plugin does not start
background processes. Use read-only host tools for the checks.

1. **Goal.** If no goal was given, ask for one. It must be 24-750 characters
   and becomes the mission objective as written.
2. **Branch.** The project must be the Git repository root, with a clean
   working tree, checked out on a branch starting with `feat/`, `fix/`, `dev/`,
   `autopilot/` or `test/`. If not, give the exact `git switch -c feat/<slug>`
   command and stop.
3. **Test command.** Find how the project runs its tests (CI config, package
   scripts, `pyproject.toml`, `Makefile`). Propose one command and confirm it
   with the user: Orbit runs it after every task, outside any sandbox.
4. **Workers.** Default worker is `claude` (edit-only headless Claude Code)
   reviewed by `codex`. Use `--reviewer claude` if Codex is not installed and
   signed in, and say that same-vendor review is weaker. `--provider antigravity`
   is not verified live yet; mention that if the user asks for it.
5. **Supervisor location.** The supervisor is development code in an Orbit
   Core source checkout (`scripts/orbit_autopilot_local.py`); it is not
   installed by this plugin. Ask for the checkout path if you do not know it.
6. **Command.** Give one command to paste into their own terminal, with the
   absolute project path, the lowercase folder name as `--project` and a new
   short slug as `--mission-id`:

   ```
   python <orbit-core-checkout>/scripts/orbit_autopilot_local.py autopilot \
     --project-root <absolute project path> --project <name> --mission-id <slug> \
     --goal "<goal>" --test-command "<test command>" --provider claude [--draft-pr]
   ```

   Explain what the approval screen shows (tasks, writable paths, test command,
   reviewer, whether it pushes) and that typing `RUN AUTOPILOT <slug>` is the
   only approval. Use `py -3` or `python3` instead of `python` where that is the
   working interpreter.
7. **Afterwards.** For progress or a HOLD, the same script's `status` and
   `timeline` actions, or `orbit_autopilot_charter` with `action=status`, show
   the recorded state. A paused mission resumes with the `mission` action;
   `publish` opens the draft PR for a completed mission.

Never claim a mission ran, passed or was reviewed unless its recorded status shows it.
