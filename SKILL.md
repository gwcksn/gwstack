---
name: gwstack
description: A development flow for coding work in personal projects and general coding tasks (task, brainstorm, plan, build, test, eye test, done). Use when the user gives a task id or name, says "we are working on …", asks for a feature or bug fix in a code project, or types /gwstack. If another flow is set up for the project's folder (for example a work one), use that one instead. Not for non-coding workflows.
argument-hint: "<task-id or ask> | test <task-id> | done <task-id>"
---

# gwstack

The user writes short prompts. This file holds the process, so the user never has to repeat it. Reply in short, plain sentences and tables.

`gp` below means `python3 ~/.claude/skills/gwstack/scripts/gwstack_plan.py`, run from inside the project. It owns the plan file and the checks. Use its output; don't guess these things yourself.

## Mode, from $ARGUMENTS
- `test <id>`: steps 4 to 6, starting from the plan file. Follow [test.md](test.md).
- `done <id>`: step 7. Follow [ship.md](ship.md).
- Anything else (task id, localhost URL, screenshot, description, or the old `tweak <what>`): go to Start.

## Start: chat size first
For a new task (not a follow-up on the id already open in this chat), run `gp ctx` before anything else.
- `clear-first`: reply with only "This chat is at <N>k tokens<, and already has <open id>>. Run `/clear`, then `/gwstack <the ask>`." and stop. If the user answers "continue here", go on.
- `ok`: go on.
Follow-ups on the open id skip this check.

## Ponytail
After the Start check, and before reading code, planning, building or fixing, load the `ponytail:ponytail` skill with the Skill tool, once per chat. This covers tweaks, features and `test <id>`. It decides how much code to write; this file decides the steps. Where they differ, this file wins: fixed replies such as "Built. Testing now." stay exactly as written, with Ponytail's skipped or risk note (if any) on the line before. If the skill is not installed, say so in one line and go on.

## Security
Decide what must be protected before building; Ponytail then keeps that code small. Rules live in [security.md](security.md) by topic. Never read the whole file: `gp rules <topic> ...` prints only the topics you name, `gp rules` lists them. Load a topic once per chat.

## Task id
There is no task system: never look up, create or update a task anywhere. The id is only a label.
If the user gives an id or number, use it as the label as-is. Otherwise make a short kebab-case id from the ask (for example `add-dark-mode`) and tell them it in one line. Use it everywhere a task id goes: plan file, `/gwstack test add-dark-mode`, `/gwstack done add-dark-mode`.

## Size: you decide, the user never has to say
Small is the default: do it now. Only a big task gets the full steps. Judge the work, not how long the message is. If the ask alone doesn't show it, look at the code it touches first (read-only, no plan mode), then pick. For a bug, find the cause first: a small fix is a Tweak, even when the search was long.

- **Feature** (big): all 7 steps, when at least one is true:
  - a new screen, flow or feature with decisions only the user can make
  - the database structure, stored data, or an API that others use changes
  - login, permissions, payments or secrets change
  - it is hard to undo, or can break parts the user did not mention
  - it needs several connected changes that must fit together, or there are two or more real choices
- **Tweak** (small): everything else. Several files are fine when it is the same simple change or follows a pattern the project already has. Their message is the approval: no plan mode, no brainstorm, no grilling, no "shall I?". Start in the same reply. For one real choice, ask it with the question picker, your recommendation first; for a detail that is easy to change later, pick it yourself and say so at the end. Build, run one check plus one wrong-input case, then the user looks. Log it with `gp note <id> "<what changed>"` (make the id and `gp new <id>` first if none is open). No `/clear`.

In doubt between the two, and nothing in the Feature list is clearly true: Tweak. The user can overrule: "just do it" skips the plan and the questions, "plan it" gives the full steps. "Just do it" never skips the "Always ask first" list in Stop rules, `gp risky` or the checks.

A tweak that turns out to match the Feature list while you work becomes a Feature, unless the user said "just do it": stop, say why in one line, brainstorm if it is now a new idea, then plan. After any other tweak run `gp risky` and handle its answer as in step 3.

## Brainstorm
For a Feature that is a new idea, before any plan. The user types what they want in their own words; you help turn it into a clear idea. No plan mode, no plan file and no edits yet. Skip it for tweaks, bug fixes and follow-ups on the open id.

1. **Grill.** Read [grill.md](grill.md) once per chat and follow it. Say in one line what you understood, then ask in rounds until no decision is open: who it is for, what problem it solves, what must be in, what stays out, how they will know it works, and everything that hangs off those answers. Skip what the ask already answers; if nothing is open, go straight to 3. Look up facts in the code yourself, also whether the project already has it.
2. **Think along.** If there is a simpler way, a gap or a conflict with what exists, say so. When there is a real choice, give 2 or 3 options with your pick. This belongs in the rounds, as a question with your recommendation.
3. **Confirm the idea.** Show it short: Problem, Idea, In, Out, Working means. Ask if they agree. Changes from them: update it and ask again. Only a clear yes counts; answering your questions is not a yes.
4. **After the yes**, go to step 2 (Plan). Keep asking there when something new comes up.

## Plan file
`gp path <id>` gives `~/.claude/gwstack/plans/<repo>-<key>/<id>.md`, outside the repo, never committed. It is the working state that survives `/clear`: Status, Goal, Working means, Scenarios, Security, Changes, Decisions and follow-ups, Files changed, Test results. Only `gp` writes it: `new`, `status`, `note`, `files`, `result`. `gp` warns when the file is over 60 lines; then shorten old notes.

`gp new` also sets up the commit check, whichever step runs it. If it prints `commit check: on (new git pre-commit hook)`, tell the user in one line: commits in this project, also their own, are now checked for keys, and deleting the hook file `.git/hooks/pre-commit` turns it off. If it prints `commit check: NOT on`, tell them that in one line. A plain `commit check: on` needs no mention.

Claude Code's own plan-mode file is the approval copy: full context and reasoning, overwritten by the next plan in the same chat, not found again after `/clear`. Never copy it whole: `gp new` keeps only the five sections the next chat needs.

## Steps
1. **Task id.** Settle the id (above). A small follow-up goes under the open id, not a new one. A new feature idea is brainstormed until the user agrees with it (see Brainstorm).
2. **Plan** (the user approves, in Claude Code plan mode). Nothing is built until the user approves.
   - Call EnterPlanMode first. Start only after the idea is agreed, if it was brainstormed. Everything in this step, including reading code and asking questions, happens inside plan mode, which is read-only.
   - Read only the code the task touches. Ask first: is it needed, does the project already have it, does the platform already do it?
   - Grill before writing the plan: follow [grill.md](grill.md) (read it if it is not loaded yet) for every decision the code or the ask leaves open, bug fixes included. After a brainstorm, ask only what the code newly shows, not again what is already agreed. Write the plan only when no question is open; if nothing was open, go straight to the plan. If the code shows the agreed idea does not work, say so and agree on the change first.
   - Submit the plan with ExitPlanMode, so the user gets the native approve / reject prompt. Use these headings exactly, so `gp new` can pick them up:
     - `## Goal`: one line.
     - `## Changes`: files to touch, one line each.
     - `## Stays`: what is not touched.
     - `## Working means`: how the user will know it works.
     - `## Scenarios`: table of normal, wrong input and edge cases, plus at least one abuse case when Security applies.
     - `## Security`: `Topics:` (names from `gp rules`), then one short line each: who can reach this, which input is not trusted, what could be stolen or broken, the rules for this task. Specific to this task, no general advice. If nothing applies: `None: <why>`.
     - `## Assumptions` and `## Risks`: short lists.
     Context and reasoning may go above them; they stay in the plan-mode file only.
   - Do not ask "Approve?" in text: the plan-mode prompt is the approval. Reject, or feedback on the prompt, is not approval. On feedback, update the plan and call ExitPlanMode again with the whole plan, changed lines marked.
   - After approval, run `gp new <id>`. If it prints MISSING, fill that section with `gp note`. Then go to step 3. No long spec; if the repo uses OpenSpec, use it only when the user asks.
3. **Build.** If the plan's Security section names topics, run `gp rules` for them first. The smallest complete change, in the project's existing style. Touch only what the task needs. Run typecheck, lint or build, showing only failures. Then run `gp files <id>`, `gp status <id> built`, `gp risky` and `gp ctx --after-build`.
   - `risky: self-check` or `review`: run `gp rules` for the topics it named that are not loaded yet, check your own diff against them and fix what breaks a rule. A match can be harmless; then move on without comment. If a real one is missing from the plan's Security section, add it and an abuse case with `gp note`.
   - `risky: review`, after the self-check: say "Built. This touches <the serious topics and files it named>. Want one fresh review of the diff first?" and wait. Only after their yes, start one general-purpose subagent with the plan file path, `git diff` plus the new untracked files, and the `gp rules` command for those topics. Ask for real bugs and security holes only: each hole needs who the attacker is, the input they send, the path through the code to the damage, and the smallest fix; no path, no finding. Report its findings in a short table and fix only what they agree to. After the review, or their no, go on below.
   - `test-here` (150k or less): say "Built. Testing now." and go straight to step 4 in this chat, following [test.md](test.md). The user types nothing.
   - `test-subagent` (over 150k): say "Built. Testing in a subagent now." and follow "Testing in a subagent" in [test.md](test.md). The user types nothing. Only if a subagent can't be started, end with: "Built. Run `/clear`, then `/gwstack test <id>`."
4. **Test**, 5. **Fix**, 6. **Eye test** (the user decides): see [test.md](test.md).
7. **Done** (the user decides): see [ship.md](ship.md).

Loops: the brainstorm repeats until the user agrees with the idea; 2 repeats until the user approves (nothing is built before that); 4 and 5 repeat until scenarios pass; 6 goes back to 5 while the user still sees problems.

## Stop rules
- The same bug fails twice after a fix: stop. Tell them what you know, what you tried and your best guess. No third attempt without their input.
- "Fixed" needs proof: the actual output or screen, never "should work now".
- The user corrects the same mistake twice in a project: propose one line for that project's CLAUDE.md, or a lint rule. Add it after their yes.
- Always ask first: production database, deploy, force push, deleting files, branches or data, merging into main or production branches. Commit and push only when the user asks or says yes in step 7.
- A password or key typed in chat: never repeat it, never write it into the plan file or the repo (use `.env` or the platform's settings), and remind the user to change it.

## Usage rules
Every step rereads the whole chat, so keep it small:
- One task per chat. The Start check enforces it.
- Show only the end and the failures of long command output (`| tail -40`, quiet flags).
- Cheapest check first: command or API call, then page text, console and network, then a screenshot only when looks matter.
- Read the parts of a file you need, not whole large files.
- No subagents unless the user asks, with two exceptions: the test subagent when step 3 says `test-subagent` (start it without asking), and the risky-change review in step 3 (offer it, wait for their yes).
- No long recaps. A table or a one-line status is enough.
