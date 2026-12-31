# gwstack: subagents

Read this only when a step goes to a subagent. The user has agreed to these uses: start them without asking, with one line saying so.

A subagent starts empty and pays about 20k to 40k tokens before it does any work. The user's plan is limited, so use one only where it wins that back.

| Step | Goes to a subagent when | Model |
|---|---|---|
| Build | `gp ctx --step` says `subagent` and the step is long | same as this chat (don't set one) |
| Review | `gp risky` says `review` and a serious match is real, at any chat size | same as this chat |
| Test | `gp ctx --step` says `subagent` and the step is long | Sonnet |
| Fix | `gp ctx --step` says `subagent` and the fix is long | same as this chat |

- **Long** means about 10 tool calls or more. Shorter than that, do it here, whatever the chat size.
- Never for a Tweak, and never for the brainstorm, questions, plan, eye test or done: a subagent can't talk to the user.
- One at a time, and one per job. For a second round, continue the same one (`SendMessage`); start a new one only if it can't be continued.
- If it can't be started, do the step here and go on.

## Every brief
- **Claude Code**: the `Agent` tool, `general-purpose`.
- Give it the project folder, the plan file (`gp path <id>`), and what it can't find by itself: decisions from this chat that are not in the plan file, how to start the app, where the test account is kept. Never a password or key. Don't paste code or files it can read.
- It must not load the `gwstack` skill or start a flow of its own, even if a CLAUDE.md says so. No subagents, no commits, no deploy, no `gp` command that writes. Never production.
- When it meets a choice only the user can make, it stops and returns the question with its recommendation. Ask the user here (see [grill.md](grill.md)), then continue the same subagent with the answer.
- A short report only, in the form below: no code, no long output.

Wait for the report. Don't edit the code meanwhile, don't poll, and never guess the result.

## Build
Say "Building in a subagent now." Add to the brief:
- Load the `ponytail` skill, then build everything under Changes in the plan file: the smallest complete change, in the project's style, nothing under Stays touched.
- Run `gp rules <topics>` for the plan's Security topics before building. After it, run typecheck, lint or build, then `gp risky`, and check the diff against the rules of the topics it names. (Give it the full `gp` command.)
- Return: each Changes line with done or not done, the check results, anything that differs from the plan and why, and which `gp risky` matches are real.

Back here, check it with `git status` and `git diff --stat`, not by reading the whole diff. Then go on with step 3 after the build.

## Review
Say "Built. A fresh review first, because this touches <the serious topics>." Add to the brief:
- The change is `git diff` plus the new untracked files. Read only. Run `gp rules <topics>` for the topics `gp risky` named.
- Real bugs and security holes only, no style. Each hole needs who the attacker is, the input they send, the path through the code to the damage, and the smallest fix. No path, no finding.
- Return a table `| # | File:line | Problem | Smallest fix |`, or "Nothing found".

Check each finding against the code, then fix the clear ones without asking (see Fix). Ask only when a fix is a real choice. List what was fixed in the eye test report. No second review, unless the fix itself was large and touches the same topic.

## Test
Say "Built. Testing in a subagent now." Add missing scenarios to the plan file first. Add to the brief:
- Read section 4 of `~/.claude/skills/gwstack/test.md` and run the plan file's scenarios. Only test: no edits to project files. Local or dev copy and test data only. In the browser, its own new tab, left open.
- Return only the table `| # | Scenario | Result | Proof |`, with the actual output or what was on screen as proof, then "Not tested:" with the reason, and "Open at: <url>". For a failure, also the steps to repeat it. If a login or test data is missing, say so there instead of guessing.

Back here: a row without real proof counts as not tested. Save the table with `gp result <id>`. Fix failures, then have the same test subagent run only the failed scenarios and what the fix could break.

## Fix
- A short fix is done here, whoever found the problem.
- A long one goes to the build subagent, which already knows the code: send it the failures and the steps to repeat them. If this chat built it, or that subagent can't be continued, start a new one with the Build brief plus the failures.
- The stop rule stays: the same bug failing twice means stop and tell the user. Also stop after two rounds of fixing with scenarios still failing: say what is left and ask how to go on.
