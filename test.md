# gwstack: test, fix, eye test (steps 4 to 6)

Start by reading the plan file `~/.claude/gwstack/plans/<repo-folder-name>/<task-id>.md`. If it is missing, rebuild a short one from the task and `git diff`, write it, and say so in one line.

## 4. Scenarios first, then run them
Write the scenarios into the plan file before testing:

| # | Scenario | Type | How to check |
|---|---|---|---|

Type is normal, wrong input or edge. A feature needs at least one wrong-input and one edge case. A tweak needs one wrong-input case. "It is a small change" is never a reason to skip them.

Run them cheapest first:
- **Command or API**: curl or a CLI call. Check the status, the body and, when relevant, the database row.
- **Web page**: use the project's own browser-testing skill first, if it has one (for example chrome-browser-test, ui-testing, booking-smoke-test, test-booking, api-testing-tool). It knows the URL and test accounts. Otherwise use Claude in Chrome: load its tools in one ToolSearch call, open a new tab, and read page text, console and network before taking any screenshot. Take screenshots only for how things look. No Playwright unless the project uses it.
- **Phone**: only when he asks or the plan says so. Check his S8 is connected first; if not, ask him to plug it in. Build and install with the project's own script, then he tests by hand or you read the logs.
- **Automated tests**: run the existing ones for the area you touched. Add a test only where the project already has tests for that area.

## 5. Fix
Fix the cause, not the symptom. Rerun only the scenarios that failed, plus anything the fix could break. The stop rule in SKILL.md applies: the same bug failing twice means stop and report.

## 6. Eye test report
Leave the page open, then send:

| # | Scenario | Result | Proof |
|---|---|---|---|

Then add "Not tested:" with a short list (or "nothing"), and "Open at: <url>". Ask him to look. His feedback goes back to step 5. After each round, send only the rows that changed. Save the results in the plan file.

## Risky changes
For login, permissions, money, or database migrations and data changes, ask before the eye test: "Want one fresh review of the diff?" Only after his yes, start one general-purpose subagent with the plan file path and `git diff`, asking for real bugs only. Skip this for ordinary screens.
