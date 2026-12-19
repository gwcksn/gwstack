# gwstack repo

This folder is the live gwstack skill (`~/.claude/skills/gwstack`) and also the git repo
for it. Remote: `https://github.com/gwcksn/gwstack` (public), branch `main`.

## Rule: keep the repo in sync

When the user asks for any enhancement, change or fix to gwstack:

1. Edit the files here (`SKILL.md`, `test.md`, `ship.md`, `README.md`).
2. Commit with a short message in the style of `git log --oneline`.
3. Push to `origin main`.
4. Tell them the commit and what changed in one or two lines.

The commit and push is part of the request. Do not ask again. Never force push.

## Files

| File | Purpose |
|---|---|
| `SKILL.md` | Entry point: modes, size, plan file, steps 1 to 3, stop rules |
| `test.md` | Steps 4 to 6: scenarios, fix, eye test |
| `ship.md` | Step 7: done, commit, push |
| `README.md` | Public description of the flow |

## Keep out of the repo

- No secrets, passwords, tokens or API keys. The repo is public.
- No plan files. They live in `~/.claude/gwstack/plans/` and are never committed.
- No task-management integration (removed on purpose; ask before adding it back).
