# External groups

An external group installs something that lives in another Git repository: the toolkit
clones that repository and installs from the clone, per harness. Local groups, by
contrast, keep their skill files in this repository under `groups/<group>/skills/`.

## Manifest

An external group's `group.json` has an `external` block instead of a `skills` list:

```json
{
  "name": "agent-skills",
  "description": "...",
  "external": {
    "repository": "https://github.com/DavidSamuell/agent-skills.git",
    "ref": "main",
    "checkout": "managed",
    "sync": "ff-only",
    "agents": {
      "claude": {"method": "claude-plugin", "marketplace": "DavidSamuell/agent-skills",
                 "marketplace_name": "davidsamuell-agent-skills",
                 "plugin": "agent-skills@davidsamuell-agent-skills"},
      "codex": {"method": "skills", "path": "skills"},
      "agy": {"method": "skills", "path": "skills"},
      "omp": {"method": "omp-plugin", "marketplace": "DavidSamuell/agent-skills",
              "marketplace_name": "davidsamuell-agent-skills",
              "plugin": "agent-skills@davidsamuell-agent-skills"}
    }
  }
}
```

- **checkout**: `managed` clones to `~/.local/share/agent-toolkit/sources/<group>`;
  `home:<path>` uses a fixed location such as `home:wiki` → `~/wiki`. An existing
  checkout is reused only if its `origin` matches `repository`.
- **sync**: `ff-only` fast-forwards the checkout on `update` and refuses a dirty tree;
  `clone-only` clones when missing and otherwise leaves the checkout to the tool
  (llm-wiki syncs `~/wiki` itself). `install` never pulls; updates stay deliberate.
- **methods**, one per harness. A harness missing from `agents` is unsupported, and
  installing it is refused:
  - `skills`: every `<path>/<skill>/SKILL.md` in the checkout goes through the same
    managed-copy, ownership, drift and rollback rules as local skills. This is the only
    method for `agy` (Antigravity CLI), and all `skills` harnesses in a group share one path.
  - `claude-plugin` (claude only) and `omp-plugin` (omp only): add the marketplace and
    install the plugin at user scope with the harness's own CLI (`claude plugin …` /
    `omp plugin …`); `update` refreshes the marketplace and updates the plugin (OMP's
    `upgrade` is a forced reinstall, so it picks up changes even without a version
    bump); `uninstall` removes both. Already-present items are skipped. OMP reads
    Claude's `.claude-plugin/marketplace.json`, so the same marketplace, names and
    plugin id work for both harnesses.
  - `codex-plugin` (codex only): the same marketplace model through `codex plugin …`.
    `install` adds the marketplace and runs `codex plugin add`; `update` runs
    `codex plugin marketplace upgrade` and `codex plugin add` again, which reinstalls
    from the refreshed marketplace; `uninstall` runs `codex plugin remove` and removes
    the marketplace. Codex has no scopes. It reads Claude's
    `.claude-plugin/marketplace.json`, and installs a plugin only if the plugin folder has
    a `.codex-plugin/plugin.json`. Codex runs plugin hooks only after you approve them in
    `/hooks`, and again after every update; the installer prints that reminder.
  - `script`: runs the repository's own setup command in the checkout on `install`
    and `update`. Scripts have no uninstaller, so `uninstall` refuses and prints the
    manual steps from `uninstall_note`; after doing them, `uninstall --skip-native`
    drops the toolkit binding.

Native steps (plugin commands and setup scripts) run before the binding is recorded,
so a failure leaves no binding behind, and every step is safe to rerun. They are not
part of the filesystem transaction, and they are the one place this toolkit changes
agent configuration and runs repository code: only list repositories you trust.
`status`/`doctor` also report missing checkouts and plugins that are not installed.

## When upstream moves its skills folder

If the `skills` method's `path` is missing from the checkout, or holds no skills,
`install` and `update` stop with an error and `status`/`doctor` report it. Installed
copies are kept, even with `--accept-removals`. Run `python3 manage.py update` first, in
case only the checkout is old. If the error stays, find the new folder upstream, correct
`path` in `groups/<group>/group.json`, and run `update` again.

## Changing a harness's method

The install plan follows the current manifest, so switching a harness between methods
(for example `omp` from `skills` to `omp-plugin`) needs no manual cleanup: run
`python3 manage.py update`. It removes the toolkit's old skill links for that harness,
keeps copies other harnesses still use, and runs the new install. Until then,
`status` reports the old links as stale.

## Moving a skill out of an external group

Moving a skill from an external group into a local one (as `frontend-ui-engineering`
moved from agent-skills to ui-skills) takes two commits, in this order: remove it from
the upstream repository, then add it to the local group here. On each machine:

```bash
git pull --ff-only
python3 manage.py update                    # refreshes checkouts, then stops and names the moved skill
python3 manage.py update --accept-removals  # drops the old copy
python3 manage.py install --group <local-group> --agent <harness> ...
```

Until `update` refreshes the external checkout, its stale copy clashes with the local
one, and `status`, `doctor` and `install` refuse with a message pointing at `update`.
`update` skips the stale copy, refreshes the checkout, and checks again strictly, so a
clash that survives the refresh still fails.

## Adding an external group

1. Create `groups/<group>/group.json` with an `external` block. The directory holds
   nothing else.
2. Add the group name to `toolkit.json`.
3. Set `ref` to the branch you want to track; it is not always `main` (dspy uses `master`).
4. For the `skills` method, point `path` at a folder of `<skill>/SKILL.md` directories
   with no symlinks; the installer rejects source symlinks. Skill names must be unique
   across all groups.
5. For `claude-plugin`, `omp-plugin` and `codex-plugin`, take `marketplace_name` from the upstream
   `.claude-plugin/marketplace.json` (`name`), and set `plugin` to `<plugin>@<marketplace_name>`.
   Use the same values for every harness.
6. Check it in an isolated home before committing:

   ```bash
   python3 manage.py list
   python3 manage.py --home "$(mktemp -d)" install --group <group> --agent codex --agent omp
   python3 manage.py install --group <group> --agent claude --agent omp --dry-run
   ```
