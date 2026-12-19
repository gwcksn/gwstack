# gwstack

A Claude Code skill: a short, repeatable development flow for coding work.

```
task id -> plan (you approve) -> build -> test -> fix -> eye test (you look) -> done
```

## Install

```bash
git clone https://github.com/gwcksn/gwstack ~/.claude/skills/gwstack
```

Then use `/gwstack <ask>` in Claude Code, or just describe a coding task.

## Modes

| Command | What it does |
|---|---|
| `/gwstack <ask or id>` | Pick the size, start at step 1 |
| `/gwstack tweak <what>` | Small change: short plan (plan mode), your approval, build, one check, you look |
| `/gwstack test <id>` | Steps 4 to 6 from the plan file |
| `/gwstack done <id>` | Step 7: commit, push, summary |

## Files

- `SKILL.md`: modes, size, plan file, steps 1 to 3, stop rules
- `test.md`: scenarios, fix, eye test
- `ship.md`: done and ship

## Plan step

Planning runs in Claude Code's plan mode. The plan (goal, changes, what stays, what "working" means, scenarios, assumptions, risks) comes up as the native approve / reject prompt. Nothing is edited or built until you approve. Corrections show the whole plan again.

Plan files are kept outside the repo, in `~/.claude/gwstack/plans/<repo>/<id>.md`.
