---
name: gwstack
description: A development flow for coding work in the user's projects (task, plan, build, test, eye test, done). Use when the user gives a task id or name, says "we are working on …", asks for a feature or bug fix in a code project, or types /gwstack. Not for non-coding workflows.
argument-hint: "<task-id or ask> | test <task-id> | tweak <what> | done <task-id>"
---

# gwstack

The user writes short prompts. This file holds the process, so the user never has to repeat it. Reply in short, plain sentences and tables.

## Mode, from $ARGUMENTS
- `test <id>`: steps 4 to 6, starting from the plan file. Follow [test.md](test.md).
- `tweak <what>`: Tweak size, below.
- `done <id>`: step 7. Follow [ship.md](ship.md).
- Anything else (task id, localhost URL, screenshot, description): pick the size, start at step 1.

## Task id
There is no task system. Never look up, create or update a task anywhere (no task-management-agent). If the user gives an id or number, use it as the label as-is. Otherwise make a short kebab-case id from the ask (for example `add-dark-mode`) and tell them it in one line. Use it everywhere a task id goes: plan file name, `/gwstack test add-dark-mode`, `/gwstack done add-dark-mode`.

## Size
- **Tweak**: text, spacing, one obvious bug, about one file. Use the id already open in this chat (make one if none). Enter plan mode (EnterPlanMode), put a plan of two or three lines in it, and wait for their approval. Then build, one check plus one wrong-input case, then the user looks. No plan file, no `/clear`.
- **Feature**: new behaviour, database or API change, several files. All 7 steps.
If unsure, say in one line which size you picked and carry on.

## Plan file
`~/.claude/gwstack/plans/<repo-folder-name>/<task-id>.md`. It is outside the repo, so it is never committed. It holds: goal, what "working" means, assumptions, decisions, test scenarios, files changed, test results. Keep it under about 60 lines. Update it at each step: it is what survives `/clear`.

## Steps
1. **Task id.** Settle the id (see above). A small follow-up goes under the open id, not a new one. Nothing else to do here.
2. **Plan** (the user approves, in Claude Code plan mode). Nothing is built until the user approves.
   - Call EnterPlanMode first. Everything in this step, including reading code and asking questions, happens inside plan mode, which is read-only.
   - Read only the code the task touches. Ask first: is it needed, does the project already have it, does the platform already do it?
   - If something is unclear, send all questions in one round, numbered, each with your recommended answer, so the user can reply "1 yes, 2 b". Wait for the answers before writing the plan.
   - Submit the plan with ExitPlanMode, so the user gets the native approve / reject prompt. Do not write it as a plain reply and do not write the plan file yet. Use this shape:
     - **Goal**: one line.
     - **Changes**: files to touch, one line each.
     - **Stays**: what is not touched.
     - **Working means**: how the user will know it works.
     - **Scenarios**: table of normal, wrong input and edge cases.
     - **Assumptions** and **Risks**: short lists.
   - Do not ask "Approve?" in text: the plan-mode prompt is the approval. Approve means go ahead. Reject, or feedback on the prompt, is not approval.
   - If the user asks for changes, update the plan and call ExitPlanMode again with the whole plan, changed lines marked. Repeat until approved.
   - After approval (plan mode is off), write the plan file, then go to step 3. No long spec; if the repo uses OpenSpec, use it only when the user asks.
3. **Build.** The smallest complete change, in the project's existing style. Touch only what the task needs. Run typecheck, lint or build, showing only failures. Add the changed files to the plan file. Feature size ends with exactly: "Built. Run `/clear`, then `/gwstack test <id>`."
4. **Test**, 5. **Fix**, 6. **Eye test** (the user decides): see [test.md](test.md).
7. **Done** (the user decides): see [ship.md](ship.md).

Loops: 2 repeats until the user approves (nothing is built before that); 4 and 5 repeat until scenarios pass; 6 goes back to 5 while the user still sees problems.

## Stop rules
- The same bug fails twice after a fix: stop. Tell them what you know, what you tried and your best guess. No third attempt without their input.
- "Fixed" needs proof: the actual output or screen, never "should work now".
- The user corrects the same mistake twice in a project: propose one line for that project's CLAUDE.md, or a lint rule. Add it after their yes.
- Always ask first: production database, deploy, force push, deleting files, branches or data, merging into main or production branches. Commit and push only when the user asks or says yes in step 7.

## Usage rules
Every step rereads the whole chat, so keep it small:
- One task per chat. Suggest `/clear` between tasks.
- Show only the end and the failures of long command output (`| tail -40`, quiet flags).
- Cheapest check first: command or API call, then page text, console and network, then a screenshot only when looks matter.
- Read the parts of a file you need, not whole large files.
- No subagents unless the user asks. The only one you may offer is the risky-change review in test.md.
- No long recaps. A table or a one-line status is enough.
