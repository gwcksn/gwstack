# gwstack: test, fix, eye test (steps 4 to 6)

`gp` means `python3 ~/.claude/skills/gwstack/scripts/gwstack_plan.py`, run from inside the project.

This runs right after the build in the same chat (step 3 said `test-here`), through a subagent (`test-subagent`, see below), or in a fresh chat from `/gwstack test <id>`. Either way, start with `gp show <id>` and `gp status <id> testing`. If there is no plan file, rebuild a short one: `gp new <id>` (it reads the newest plan-mode file, if any), then fill the gaps from the task and `git diff` with `gp note`. Say so in one line.

Before testing or fixing, load the `ponytail:ponytail` skill if this chat has not loaded it yet (see SKILL.md).

## 4. Scenarios first, then run them
The plan file already has the scenarios from the approved plan. Add any that are missing with `gp note` before testing:

| # | Scenario | Type | How to check |
|---|---|---|---|

Type is normal, wrong input, edge or abuse. A feature needs at least one wrong-input and one edge case. A tweak needs one wrong-input case. When the plan's Security section names topics, or `gp risky` found a real one, add at least one abuse case: someone trying to misuse this (`gp rules <topic>` ends with examples). "It is a small change" is never a reason to skip them.

Run them cheapest first:
- **Command or API**: curl or a CLI call. Check the status, the body and, when relevant, the database row.
- **Web page**: use the project's own browser-testing skill first, if it has one (for example a browser-test or smoke-test skill). It knows the URL and test accounts. Otherwise use Claude in Chrome: load its tools in one ToolSearch call, open a new tab, and read page text, console and network before taking any screenshot. Take screenshots only for how things look. No Playwright unless the project uses it.
- **Phone or tablet**: only when the user asks or the plan says so. Check the device is connected first; if not, ask them to plug it in. Build and install with the project's own script, then the user tests by hand or you read the logs.
- **Automated tests**: run the existing ones for the area you touched. Add a test only where the project already has tests for that area.

Abuse cases are really run, not reasoned about, and only against a local or dev copy with test data. Never production. If there is no such copy, list the case under "Not tested". It passes when the attempt is refused and nothing changed or leaked: check the data, not only the status code.

## Testing in a subagent
Only when step 3 said `test-subagent`. It keeps the many test steps out of this big chat. It does step 4 and nothing else; fixing, the eye test and every `gp` write stay here.

1. Add missing scenarios to the plan file first. Then start one general-purpose subagent and tell it:
   - The project folder, the plan file (`gp path <id>`), and to read section 4 of `~/.claude/skills/gwstack/test.md`. It must not load the `gwstack` skill or start a flow of its own, even if a CLAUDE.md says so.
   - What it can't find by itself: how to start the app or its address, and where the test account is kept. Never a password or key in the prompt.
   - Only test. No edits to project files, no commits, no deploy, no subagents. Local or dev copy and test data only, never production. In Chrome, its own new tab, left open.
   - Return only the table `| # | Scenario | Result | Proof |`, with the actual output or what was on screen as proof, then "Not tested:" with the reason, and "Open at: <url>". For a failure, also the steps to repeat it. If a login or test data is missing, say so there instead of guessing.
2. Wait for its report. Don't edit the code while it tests, and never guess its result. A row without real proof counts as not tested.
3. Save the table with `gp result <id>`, fix failures here (step 5), then have only the failed scenarios, and what the fix could break, tested again: by the same subagent if it can still be messaged, otherwise a new one with the same instructions.
4. If scenarios still fail after two rounds of fixing, stop and say what is left, then suggest `/clear` and `/gwstack test <id>`: this chat is too big for a long round of fixes. The stop rule for the same bug still applies.
5. When they pass, send the eye test report (step 6) from here.

## 5. Fix
Fix the cause, not the symptom. Rerun only the scenarios that failed, plus anything the fix could break. The stop rule in SKILL.md applies: the same bug failing twice means stop and report.

## 6. Eye test report
Leave the page open, then send:

| # | Scenario | Result | Proof |
|---|---|---|---|

Then add "Not tested:" with a short list (or "nothing"), and "Open at: <url>". Ask them to look. Their feedback goes back to step 5. After each round, send only the rows that changed.

Save the latest round with `gp result <id>` (the table on stdin). It replaces the earlier round, so the file stays short.
