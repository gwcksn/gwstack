# gwstack: test, fix, eye test (steps 4 to 6)

`gp` means `python3 ~/.claude/skills/gwstack/scripts/gwstack_plan.py`, run from inside the project.

This runs right after the build in the same chat (step 3), through a subagent when the chat is big (see Test in [subagents.md](subagents.md)), or in a fresh chat from `/gwstack test <id>`. Either way, start with `gp show <id>` and `gp status <id> testing`. If there is no plan file, rebuild a short one: `gp new <id>` (it reads the newest plan-mode file, if any), then fill the gaps from the task and `git diff` with `gp note`. Say so in one line.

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

## 5. Fix
Fix the cause, not the symptom. Clear bugs are fixed without asking; ask only when the fix is a real choice. A long fix in a chat where `gp ctx --step` says `subagent` goes to a subagent (see Fix in [subagents.md](subagents.md)). Rerun only the scenarios that failed, plus anything the fix could break. The stop rule in SKILL.md applies: the same bug failing twice means stop and report.

## 6. Eye test report
Leave the page open, then send:

| # | Scenario | Result | Proof |
|---|---|---|---|

Then add "Not tested:" with a short list (or "nothing"), and "Open at: <url>". Ask them to look. Their feedback goes back to step 5. After each round, send only the rows that changed.

Save the latest round with `gp result <id>` (the table on stdin). It replaces the earlier round, so the file stays short.
