# gwstack: done and ship (step 7)

`gp` means `python3 ~/.claude/skills/gwstack/scripts/gwstack_plan.py`, run from inside the project.

1. **Mark done.** `gp status <id> done`.
2. **Task system** (only when `gp profile` says `work` and a task-management skill is available): ask in one line "Set task <id> done, 100%?" Only after their yes, set it to Completed with progress 100, using that skill. In `personal`, skip this step entirely.
3. **Commit and push.** Offer in one line. After their yes:
   - Commit only this task's files (`gp show <id>` lists them under Files changed). Never unrelated changes, `.env` files or secrets. Check `git status` first.
   - Run `gp secrets` right before the commit. `FOUND`: do not commit or push. Tell the user the file, line and kind, never the value. Fix it (move it to `.env`, add the file to `.gitignore`) and run it again. Only the user can call a match harmless. If it says "unpushed commit", removing the line is not enough: ask before rewriting history. The commit check (a git hook) looks at the staged files again; never pass `--no-verify` unless the user called that match harmless. A key that was already pushed must be replaced.
   - If a dependency or lock file changed, run the project's own audit if it has one (for example `npm audit --omit=dev`), last lines only. Report high and critical ones; never force a fix.
   - Match the repo's message style (`git log --oneline -5`).
   - Push the current branch. Never force push. Never push or merge into main, master or production branches unless the user asks for exactly that.
   - Add the commit to the plan file: `gp status <id> done "committed <hash>"`.
4. **Summary line.** Offer one line the user can paste, for example "Done: <what> (<id>)". In `work`, make it a stand-up line.
5. **Deploy** only when the user asks. Confirm the environment (staging or production) first.
6. Suggest `/clear` before the next task.
