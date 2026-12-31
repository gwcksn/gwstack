# gwstack repo

This folder is the live gwstack skill (`~/.claude/skills/gwstack`) and also the git repo
for it. Remote: `https://github.com/gwcksn/gwstack` (public), branch `main`.

## Rule: keep the repo in sync

When the user asks for any enhancement, change or fix to gwstack:

1. Edit the files here (`SKILL.md`, `grill.md`, `subagents.md`, `test.md`, `ship.md`, `security.md`, `README.md`, `scripts/`).
2. Check the script still runs: `python3 -m py_compile scripts/gwstack_plan.py`.
3. Commit with a short message in the style of `git log --oneline`.
4. Run `python3 scripts/test_security.py` if the checks or `security.md` changed, and `python3 scripts/test_plan.py` if anything else in the script did, then push to `origin main`.
5. Tell them the commit and what changed in one or two lines.

The commit and push is part of the request. Do not ask again. Never force push.

## Files

| File | Purpose |
|---|---|
| `SKILL.md` | Entry point: start check, size, brainstorm, plan file, steps 1 to 3, stop rules. |
| `grill.md` | How to ask the user questions, used by the brainstorm and step 2 |
| `subagents.md` | When build, review, test or fix goes to a subagent, and its brief |
| `test.md` | Steps 4 to 6: scenarios, fix, eye test |
| `ship.md` | Step 7: done, commit, push |
| `security.md` | Security rules by topic, printed by `gp rules`; topic names must match the script. At most 80 lines |
| `scripts/gwstack_plan.py` | Plan file writes and checks: ctx, risky, rules, secrets, hook, handoff, setup |
| `scripts/test_security.py` | Self-check for risky, rules and secrets |
| `scripts/test_plan.py` | Self-check for the plan file, the commit check and the handoff note |
| `install.sh` | Runs `setup` (the after-compact hook), then installs Ponytail |
| `README.md` | Public description of the flow |

## Keep out of the repo

- No secrets, passwords, tokens or API keys. The repo is public.
- No plan files. They live in `~/.claude/gwstack/plans/` and are never committed.
- No personal names, paths or project names.
- gwstack is for personal projects and general coding. No task system, and nothing specific to company work.
