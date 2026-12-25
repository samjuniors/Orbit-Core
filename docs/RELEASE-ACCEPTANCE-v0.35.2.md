# Orbit Core v0.35.2 — Release Acceptance (`CANDIDATE` / `NOT PUBLISHED`)

**Prepared:** 2026-12-25
**Base:** `main` `63a99f7c8d367d76eaa73dc8745e6ee3388f815a`, delivered as a patch for owner review
**`VERSION`:** `0.35.2` · **`NEXT_VERSION`:** `0.36.0`
**Release status:** **NOT PUBLISHED.** No merge, tag, release workflow or directory submission. Release authorization: **NOT GRANTED** (owner decision).

## Scope

Wording only: the Claude Code prompt hook, the MCP server instructions, the `orbit_project_resume` description, the workflow skill, its lifecycle guide and the plugin README now offer Orbit as optional. Hook matching and MCP tool behavior are unchanged. v0.35.1 was never tagged, so v0.35.2 also carries its changes and its open host-acceptance rows ([RELEASE-ACCEPTANCE-v0.35.1.md](RELEASE-ACCEPTANCE-v0.35.1.md)).

## Automated evidence (Linux, Python 3.13.18, Node 22.24.0, Claude Code 2.1.358)

| Check | Result |
| --- | --- |
| `python -m unittest discover -s tests` | PASS — 1,149 tests, 93 skipped |
| `node --test` on the hook and launcher tests | PASS — 23/23 |
| `prepare_release_candidate.py`, `check_release_readiness.py`, `check_version.py --strict-bundle` | PASS |
| `build_plugin_suite.py`, `build_release.py --verify`, `smoke_release_zip.py` | PASS |
| `check_repo.py . --strict` | 0 errors, 0 warnings (tag check skipped: shallow clone) |
| Disposable upgrades from `v0.34.0`, `v0.34.1`, `v0.35.0` (`codex` + `antigravity`) | PASS 3/3 |
| `claude plugin validate`, also with `--strict --profile directory` | PASS, nothing to report |

## Open

| Item | Status |
| --- | --- |
| GitHub CI (Linux Python 3.10 to 3.13, Windows) | NOT RUN |
| Directory safety scan and policy review | NOT RUN — the CLI does not cover them |
| Live effect of the new wording in a signed-in host | NOT RUN |
