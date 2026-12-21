#!/usr/bin/env python3
"""Merge agent-guards' user-level security baseline into Claude Code and Codex settings.

    python3 apply_baseline.py --agent claude --agent codex --dry-run   # show the diff only
    python3 apply_baseline.py --agent claude --agent codex             # show the diff, ask, write

It only adds: list entries are appended when missing, and a key you already set is
kept and reported, never overwritten. Each file is backed up next to itself before
it is written. Claude Code settings are user-level on purpose: threads started from
a Projects coordinator do not read a repository's .claude/settings.json.

Claude Code (~/.claude/settings.json, or $CLAUDE_CONFIG_DIR/settings.json):
  - permissions.deny: Read rules for credential files and .env files, and Edit rules
    so the agent can't change its own settings or the agent-guards state
  - sandbox: enabled, strict (no unsandboxed retry, no auto-allow), refuse to start
    without it, and a deny list of credential environment variables (--no-sandbox skips)
  - autoMode.hard_deny: no running code from a repository cloned this session
  - env: HOOK_SAFETY_LEVEL=high and HOOK_ASK_HIGH=true for guard-pack's first week
    (--no-guard-pack-env skips)

Codex (~/.codex/config.toml, or $CODEX_HOME/config.toml):
  - sandbox_mode = "workspace-write" and [sandbox_workspace_write] network_access = false
"""

import argparse
import copy
import difflib
import json
import os
import re
import shutil
import sys
import time
from pathlib import Path
from typing import List, Tuple

CREDENTIAL_ENV_VARS = [
    "GITHUB_TOKEN", "GH_TOKEN", "ANTHROPIC_API_KEY", "OPENAI_API_KEY", "GEMINI_API_KEY", "GOOGLE_API_KEY",
    "AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY", "AWS_SESSION_TOKEN", "HF_TOKEN", "HUGGING_FACE_HUB_TOKEN",
    "NPM_TOKEN", "PYPI_TOKEN", "WANDB_API_KEY", "OPENROUTER_API_KEY",
]


def claude_baseline(sandbox: bool, guard_pack_env: bool) -> dict:
    deny = [
        "Read(~/.claude/.credentials.json)",
        "Read(~/.codex/auth.json)",
        "Read(~/.ssh/**)",
        "Read(~/.aws/credentials)",
        "Read(~/.config/gh/hosts.yml)",
        "Read(~/.git-credentials)",
        "Read(~/.netrc)",
        "Read(~/.npmrc)",
        "Read(~/.pypirc)",
        "Read(**/.env)",
        "Read(**/.env.local)",
        "Read(**/.env.*.local)",
        "Edit(~/.claude/settings.json)",
        "Edit(~/.claude/settings.local.json)",
        "Edit(~/.codex/config.toml)",
        "Edit(~/.codex/hooks.json)",
        "Edit(~/.config/agent-guards/**)",
        "Edit(~/.local/state/agent-guards/**)",
    ]
    value: dict = {
        "permissions": {"deny": deny},
        "autoMode": {"hard_deny": [
            "$defaults",
            "Running install scripts, build files, tests or other code from a repository cloned in this "
            "session before the user has said they reviewed it",
        ]},
    }
    if sandbox:
        value["sandbox"] = {
            "enabled": True,
            "autoAllowBashIfSandboxed": False,
            "allowUnsandboxedCommands": False,
            "failIfUnavailable": True,
            "credentials": {"envVars": [{"name": name, "mode": "deny"} for name in CREDENTIAL_ENV_VARS]},
        }
    if guard_pack_env:
        value["env"] = {"HOOK_SAFETY_LEVEL": "high", "HOOK_ASK_HIGH": "true"}
    return value


def merge(current: dict, baseline: dict, path: str = "") -> Tuple[dict, List[str]]:
    """Add baseline into current. Lists gain missing items; existing scalars win."""
    result = copy.deepcopy(current)
    kept: List[str] = []
    for key, want in baseline.items():
        where = "%s.%s" % (path, key) if path else key
        if key not in result:
            result[key] = copy.deepcopy(want)
        elif isinstance(want, dict) and isinstance(result[key], dict):
            result[key], more = merge(result[key], want, where)
            kept += more
        elif isinstance(want, list) and isinstance(result[key], list):
            for item in want:
                if item not in result[key]:
                    if item == "$defaults":
                        result[key].insert(0, item)
                    elif isinstance(item, dict) and "name" in item and any(
                            isinstance(x, dict) and x.get("name") == item["name"] for x in result[key]):
                        continue
                    else:
                        result[key].append(item)
        elif result[key] != want:
            kept.append("%s: kept your value %s (baseline: %s)" % (where, json.dumps(result[key]), json.dumps(want)))
    return result, kept


def _toml_get(text: str, table: str, key: str):
    """Value of key in [table] ("" = top level) from a simple TOML file, or None."""
    current = ""
    for line in text.splitlines():
        stripped = line.split("#", 1)[0].strip()
        header = re.match(r"^\[([^\[\]]+)\]$", stripped)
        if header:
            current = header.group(1).strip()
            continue
        match = re.match(r"^([A-Za-z0-9_.-]+)\s*=\s*(.+)$", stripped)
        if match and current == table and match.group(1) == key:
            return match.group(2).strip()
    return None


def codex_merge(text: str) -> Tuple[str, List[str]]:
    kept: List[str] = []
    out = text
    mode = _toml_get(text, "", "sandbox_mode")
    if mode is None:
        # top-level keys must come before the first table
        first_table = re.search(r"(?m)^\s*\[", out)
        line = 'sandbox_mode = "workspace-write"\n'
        out = out[:first_table.start()] + line + "\n" + out[first_table.start():] if first_table else (
            out + ("" if out.endswith("\n") or not out else "\n") + line)
    elif mode.strip("\"'") != "workspace-write":
        kept.append("sandbox_mode: kept your value %s (baseline: \"workspace-write\")" % mode)
    network = _toml_get(out, "sandbox_workspace_write", "network_access")
    if network is None:
        if re.search(r"(?m)^\s*\[sandbox_workspace_write\]\s*$", out):
            out = re.sub(r"(?m)^(\s*\[sandbox_workspace_write\]\s*)$", r"\1\nnetwork_access = false", out, count=1)
        else:
            out += ("" if out.endswith("\n") or not out else "\n") + "\n[sandbox_workspace_write]\nnetwork_access = false\n"
    elif network != "false":
        kept.append("sandbox_workspace_write.network_access: kept your value %s (baseline: false)" % network)
    return out, kept


def _claude_settings_path() -> Path:
    base = os.environ.get("CLAUDE_CONFIG_DIR")
    return (Path(base) if base else Path.home() / ".claude") / "settings.json"


def _codex_config_path() -> Path:
    base = os.environ.get("CODEX_HOME")
    return (Path(base) if base else Path.home() / ".codex") / "config.toml"


def _plan(agent: str, args) -> Tuple[Path, str, str, List[str]]:
    if agent == "claude":
        path = _claude_settings_path()
        before = path.read_text(encoding="utf-8") if path.exists() else ""
        try:
            current = json.loads(before) if before.strip() else {}
        except ValueError as exc:
            raise SystemExit("%s is not valid JSON (%s); fix it first." % (path, exc))
        merged, kept = merge(current, claude_baseline(not args.no_sandbox, not args.no_guard_pack_env))
        after = json.dumps(merged, indent=2) + "\n"
        if current == merged:
            after = before
        return path, before, after, kept
    path = _codex_config_path()
    before = path.read_text(encoding="utf-8") if path.exists() else ""
    after, kept = codex_merge(before)
    return path, before, after, kept


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--agent", action="append", choices=("claude", "codex"), required=True)
    parser.add_argument("--dry-run", action="store_true", help="show the diff and write nothing")
    parser.add_argument("--yes", action="store_true", help="write without asking")
    parser.add_argument("--no-sandbox", action="store_true", help="leave Claude Code's sandbox settings alone")
    parser.add_argument("--no-guard-pack-env", action="store_true", help="don't set guard-pack's ask-mode env vars")
    args = parser.parse_args(argv)

    plans = [_plan(agent, args) for agent in dict.fromkeys(args.agent)]
    changed = [p for p in plans if p[1] != p[2]]
    for path, before, after, kept in plans:
        if before == after:
            print("%s: already has the baseline" % path)
        else:
            sys.stdout.writelines(difflib.unified_diff(
                before.splitlines(True), after.splitlines(True), str(path) + " (now)", str(path) + " (baseline)"))
        for note in kept:
            print("  note: " + note)
    if not changed or args.dry_run:
        return 0
    if not args.yes:
        if not sys.stdin.isatty():
            print("No terminal to confirm on; rerun with --yes to write.")
            return 1
        if input("Write these changes? [y/N] ").strip().lower() not in ("y", "yes"):
            print("Nothing written.")
            return 1
    stamp = time.strftime("%Y%m%d-%H%M%S")
    for path, before, after, _kept in changed:
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists():
            backup = path.with_name(path.name + ".bak-" + stamp)
            shutil.copy2(str(path), str(backup))
            print("backed up %s to %s" % (path, backup))
        path.write_text(after, encoding="utf-8")
        print("wrote %s" % path)
    print("Restart Claude Code and Codex to pick up the changes.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
