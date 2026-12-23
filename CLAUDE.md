# gwstack repo

This folder is the live gwstack skill (`~/.claude/skills/gwstack`) and also the git repo
for it. Remote: `https://github.com/gwcksn/gwstack` (public), branch `main`.

## Rule: keep the repo in sync

When the user asks for any enhancement, change or fix to gwstack:

1. Edit the files here (`SKILL.md`, `test.md`, `ship.md`, `security.md`, `README.md`, `scripts/`).
2. Check the script still runs: `python3 -m py_compile scripts/gwstack_plan.py`.
3. Commit with a short message in the style of `git log --oneline`.
4. Run `python3 scripts/test_security.py` if the checks or `security.md` changed, and `python3 scripts/test_plan.py` if anything else in the script did, then push to `origin main`.
5. Tell them the commit and what changed in one or two lines.

The commit and push is part of the request. Do not ask again. Never force push.

## Files

| File | Purpose |
|---|---|
| `SKILL.md` | Entry point: start check, profile, size, plan file, steps 1 to 3, stop rules. |
| `test.md` | Steps 4 to 6: scenarios, fix, eye test |
| `ship.md` | Step 7: done, task (work profile only), commit, push |
| `security.md` | Security rules by topic, printed by `gp rules`; topic names must match the script. At most 80 lines |
| `scripts/gwstack_plan.py` | Plan file writes and checks: ctx, profile, risky, rules, secrets, hook, handoff, setup |
| `scripts/test_security.py` | Self-check for risky, rules and secrets |
| `scripts/test_plan.py` | Self-check for the plan file, the commit check and the handoff note |
| `install.sh` | Runs `setup` (the after-compact hook), then installs Ponytail |
| `README.md` | Public description of the flow |

## Keep out of the repo

- No secrets, passwords, tokens or API keys. The repo is public.
- No plan files. They live in `~/.claude/gwstack/plans/` and are never committed.
- No personal names, paths or project names. The work-profile list lives in
  `~/.config/gwstack/work-dirs` on the machine, not here.
- The task system is used only in the work profile. Don't make it run in personal projects.
