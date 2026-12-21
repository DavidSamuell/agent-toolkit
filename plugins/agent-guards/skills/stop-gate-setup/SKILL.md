---
name: stop-gate-setup
description: Sets up a repository for the agent-guards stop-gate hook by writing a fast scripts/check.sh that exits non-zero when the project is broken, plus deny rules that stop the agent editing the check or the acceptance tests. Use only when the user asks to set up stop-gate, a check script, or a "can't finish while tests fail" gate for this repo.
disable-model-invocation: true
---

# stop-gate setup

The agent-guards `stop-gate` hook runs `scripts/check.sh` (or the commands in `.agent-checks`, one per line) when the agent tries to end its turn after changing files. If the check fails, the agent is sent back to fix it, up to three times. Repositories with neither file are never checked. This skill writes those files for the current repository.

## Steps

1. Find how the project is really checked: read the CI config (`.github/workflows/`, `Makefile`, `package.json` scripts, `pyproject.toml`, `noxfile.py`, `tox.ini`) and note the commands CI runs for lint, type checks and tests.
2. Write `scripts/check.sh`:
   - `#!/usr/bin/env bash` and `set -euo pipefail`, then `cd "$(dirname "$0")/.."`.
   - Run the same checks CI runs, fastest first (format or lint, then types, then unit tests). Leave out slow end-to-end suites unless the user asks for them; the hook times out after 300 seconds (`STOP_GATE_TIMEOUT`).
   - It must work from a fresh clone on the user's machine, start any services it needs, and exit non-zero if anything fails.
   - Make it executable (`chmod +x scripts/check.sh`).
3. Run it once and show the user the result. If it fails on the current main branch, say so: the gate would block every turn until that is fixed.
4. Protect the gate from the agent. In `.claude/settings.json` (create it if needed, keep existing keys) add to `permissions.deny`:
   - `Edit(scripts/check.sh)` and `Edit(.agent-checks)`
   - `Edit(.claude/settings.json)` and `Edit(.claude/settings.local.json)`
   - if the user has acceptance tests they wrote or approved, `Edit(<their folder>/**)`, for example `Edit(tests/acceptance/**)`
   Explain that the user now edits these files themselves.
5. Tell the user what to commit, and that the gate only runs where the agent-guards plugin is installed. Threads started from a Projects coordinator ignore a repository's `.claude/settings.json`, which is why the hook ships as a user-level plugin.

## Notes

- To turn the gate off for one session, start the agent with `STOP_GATE_DISABLE=1` in its environment.
- Codex has no `.claude/settings.json`; for Codex, the deny rules in step 4 do not apply, so mention that the check script is only protected under Claude Code.
- Do not add the check to `.agent-checks` and `scripts/check.sh` both; the script wins when both exist.
