# gwstack

A Claude Code skill: a short, repeatable development flow for coding work.

```
task id -> brainstorm (new ideas only, you agree) -> plan (you approve) -> build -> test -> fix -> eye test (you look) -> done
```

## Install

```bash
git clone https://github.com/gwcksn/gwstack ~/.claude/skills/gwstack && sh ~/.claude/skills/gwstack/install.sh
```

Then use `/gwstack <ask>` in Claude Code, or just describe a coding task. Needs Python 3 for the helper script.

`install.sh` adds a small after-compact hook to your Claude Code settings (see below). It also installs the [Ponytail](https://github.com/DietrichGebert/ponytail) plugin (a third-party plugin), which gwstack loads to keep changes small. To skip it, leave off the `&& sh …/install.sh` part; gwstack works without it. To have it on only inside gwstack, put `{"defaultMode": "off"}` in `~/.config/ponytail/config.json`.

## Modes

| Command | What it does |
|---|---|
| `/gwstack <ask or id>` | Picks the size by itself: a tweak (small) is done right away, a feature (big) gets all steps. A new feature idea is brainstormed before planning |
| `/gwstack test <id>` | Steps 4 to 6 from the plan file (only needed to pick the work up in a new chat) |
| `/gwstack done <id>` | Step 7: mark done, commit, push, summary |

## Files

- `SKILL.md`: start check, size, brainstorm, plan file, steps 1 to 3, stop rules
- `grill.md`: how questions are asked, in the brainstorm and before the plan
- `subagents.md`: when a step goes to a subagent and what it is told; read only then
- `test.md`: scenarios, fix, eye test
- `ship.md`: done and ship
- `security.md`: short security rules by topic; only the matching topics are read
- `scripts/gwstack_plan.py`: plan files and checks (`new`, `status`, `note`, `files`, `result`, `list`, `ctx`, `ctx --step`, `risky`, `rules`, `secrets`, `hook`, `handoff`, `setup`)
- `scripts/test_security.py`: self-check for the security commands
- `scripts/test_plan.py`: self-check for the plan file, the commit check and the handoff note

## How it works

- **No forced `/clear`.** A new task in a chat over 100k tokens just goes on; one line says that `/clear` would save tokens.
- **Subagents only when they pay off.** Starting one costs about 20k to 40k tokens, so work stays in the main chat while it is small. Over 150k tokens, a long build, test or fix goes to a subagent with an empty context, which returns a short report. Tests run on Sonnet, the rest on your chat's model. Questions, the plan and your eye test always stay with you.
- **Testing starts by itself.** After a build you type nothing. Clear bugs are fixed without asking; you are asked only for real choices. The same bug failing twice, or scenarios still failing after two rounds, stops the work and comes back to you.
- **New ideas are talked through first.** You type what you want, the agent grills you in rounds (see below), then shows a short summary of the idea. Planning starts only after you agree. Tweaks, bug fixes and follow-ups skip this.
- **Grilling.** Before a plan, the agent asks every decision that is open, in rounds, with Claude Code's question picker: you choose an option or type your own, and the recommended one comes first. Later rounds build on your answers. It looks up facts in the code itself and only asks you for decisions. Say "wrap up" to stop; what is left becomes a listed assumption. Based on `grilling` from [mattpocock/skills](https://github.com/mattpocock/skills) (MIT).
- **Planning runs in Claude Code's plan mode.** The plan comes up as the native approve / reject prompt. Nothing is built until you approve.
- **Plan file.** After approval, `gwstack_plan.py new` copies only Goal, Working means, Scenarios, Security and Changes from the plan-mode plan into `~/.claude/gwstack/plans/<repo>-<key>/<id>.md`. That file carries status, changed files and the latest test results across `/clear`. It is kept outside the repo. The key comes from the project's path, so git worktrees share their plans and two projects with the same folder name don't. If you move a project, rename its plan folder to the one `gwstack_plan.py path x` prints. Plans from before this change stay in `plans/<repo>/` and still open.
- **After a compact.** A `SessionStart` hook runs only after a compact. It gives Claude a short note from the plan file: goal, status, latest notes and next step. It prints nothing if this chat has no open plan. `install.sh` adds it to Claude Code's `settings.json` and leaves everything else there as it is. To add only the hook, run `python3 ~/.claude/skills/gwstack/scripts/gwstack_plan.py setup`. If you use more than one Claude config dir, run it once in each, with `CLAUDE_CONFIG_DIR` set. It lives in the settings because a `SessionStart` hook kept in the skill's own file did not run after a compact when tried on Claude Code 2.1.356.
- **Small tasks are just done.** Small is the default: no plan, no brainstorm, your message is the approval. The full steps are for big work: new features with open decisions, database or API changes, login, permissions, payments or secrets, anything hard to undo, or several connected changes. Say "just do it" or "plan it" to overrule the choice.
- **Security.** The plan names who can reach the change, what input isn't trusted and what could be stolen or broken. The agent then reads only the matching rules, and testing runs at least one abuse case against a local or dev copy.
- **Risky changes.** After building, `risky` names the security topics the diff touches. Serious ones (login, database permissions or deletes, payments, secrets, uploads, running commands or built SQL) get one fresh review by a subagent before testing, without asking. Smaller ones are self-checked, with no extra agent.
- **Secrets.** Before a commit, `secrets` looks for keys, passwords and `.env` files in the changes and in unpushed commits, and stops the commit if it finds any. `new` also adds a git pre-commit hook to the project, so every commit there is checked, also the ones you make by hand. If the project has its own hooks, it leaves them alone and prints the line to add. To turn it off, delete `.git/hooks/pre-commit`. It is pattern matching: it lowers the risk, it doesn't replace a security audit.
- **No task system.** The task id is only a label. gwstack is for personal projects and general coding, and never touches a task tracker.
