# gwstack: done and ship (step 7)

1. **Mark done.** Write "done" at the top of the plan file. No task system.
2. **Commit and push.** Offer in one line. After his yes:
   - Commit only this task's files. Never unrelated changes, `.env` files or secrets. Check `git status` first.
   - Match the repo's message style (`git log --oneline -5`).
   - Push the current branch. Never force push. Never push or merge into main, master or production branches unless he asks for exactly that.
3. **Summary line.** Offer one line he can paste, for example "Done: <what> (<id>)".
4. **Deploy** only when he asks. Confirm the environment (staging or production) first.
5. Suggest `/clear` before the next task.
