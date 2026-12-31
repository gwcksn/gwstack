"""Self-check for the plan file, the commit check, the handoff and setup. Run: python3 scripts/test_plan.py"""
import json
import os
import subprocess
import sys
import tempfile

GP = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gwstack_plan.py")
PLAN = """# Add dark mode
Long reasoning that stays behind.
## Goal
A dark theme.
## Changes
- app.py: read the setting
## Stays
- the login page
## Working means
The page is dark.
## Scenarios
| normal | dark |
## Security
None: display only
"""
KEY = 'k = "sk_' + 'live_4eC39HqLyjWDarjtT1zdp7dc"'   # in parts, so this file does not trip the check


def run(cwd, *args, stdin="", chat="", ok=True):
    env = {**os.environ, "GWSTACK_HOME": HOME, "CLAUDE_CONFIG_DIR": HOME, "CLAUDE_CODE_SESSION_ID": chat}
    r = subprocess.run([sys.executable, GP, *args], cwd=cwd, env=env, input=stdin, capture_output=True, text=True)
    assert not ok or r.returncode == 0, (args, r.stdout, r.stderr)
    return r.stdout + r.stderr


def git(cwd, *args, ok=True):
    r = subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", *args],
                       cwd=cwd, capture_output=True, text=True)
    assert not ok or r.returncode == 0, (args, r.stderr)
    return r.returncode, r.stdout + r.stderr


def write(d, name, text="x"):
    p = os.path.join(d, name)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w") as f:
        f.write(text + "\n")
    return p


def repo(*parts):
    d = os.path.join(TMP, *parts)
    os.makedirs(d)
    git(d, "init", "-q")
    for n in ("alpha.py", "beta.py", "gone.py"):
        write(d, n)
    git(d, "add", "."), git(d, "commit", "-qm", "1")
    return d


def section(text, name):
    return text.split(f"## {name}\n")[1].split("\n## ")[0].strip()


def handoff(chat):
    return run(TMP, "handoff", stdin=json.dumps({"session_id": chat, "source": "compact"}), chat="other")


with tempfile.TemporaryDirectory() as TMP:
    HOME = os.path.join(TMP, "home")
    a = repo("one", "app")
    plan = write(TMP, "plan.md", PLAN)

    # new and extract
    out = run(a, "new", "dark", "--from", plan, chat="c1")
    assert "MISSING" not in out and "commit check: on" in out, out
    text = run(a, "show", "dark")
    assert text.startswith("# dark: Add dark mode\nStatus: planned") and section(text, "Goal") == "A dark theme."
    assert section(text, "Changes") == "- app.py: read the setting" and section(text, "Security").startswith("None")
    assert "reasoning" not in text and "login page" not in text, text
    assert "exists" in run(a, "new", "dark", "--from", plan, ok=False)
    assert "bad id" in run(a, "path", "../x", ok=False)
    out = run(a, "new", "thin", "--from", write(TMP, "thin.md", "# T\n## Goal\ng"))
    assert "MISSING, fill in by hand: Working means, Scenarios, Security, Changes" in out, out

    # files: the first name keeps its first letter, and odd names stay whole
    write(a, "alpha.py", "y"), write(a, "new dir/é b.py")
    git(a, "mv", "beta.py", "gamma.py"), os.remove(os.path.join(a, "gone.py"))
    p = run(a, "path", "dark").strip()
    with open(p) as f:
        old = f.read()
    with open(p, "w") as f:   # what the old bug left behind
        f.write(old.replace("## Files changed\n", "## Files changed\n- `lpha.py`\n"))
    run(os.path.join(a, "new dir"), "files", "dark")
    assert section(run(a, "show", "dark"), "Files changed").split("\n") == [
        "- `alpha.py`", "- `gamma.py`", "- `gone.py`", "- `new dir/é b.py`"]
    git(a, "add", "."), git(a, "commit", "-qm", "2")
    write(a, "later.py"), run(a, "files", "dark")
    files = section(run(a, "show", "dark"), "Files changed")
    assert "`alpha.py`" in files and "`later.py`" in files, "committed files stay on the list"

    # status, note, result
    run(a, "status", "dark", "built", "by", "hand"), run(a, "note", "dark", "kept the logo")
    run(a, "result", "dark", stdin="| 1 | first |"), run(a, "result", "dark", stdin="| 1 | second |")
    text = run(a, "show", "dark")
    assert "Status: built" in text and "by hand" in text and "kept the logo" in text
    assert "second" in text and "first" not in text and section(text, "Goal") == "A dark theme."
    assert "must be" in run(a, "status", "dark", "nope", ok=False)
    assert "no plan file" in run(a, "show", "nope", ok=False)

    # one folder per project: worktrees and subfolders share it, a namesake doesn't
    git(a, "worktree", "add", "-q", os.path.join(TMP, "side"))
    b = repo("two", "app")
    assert run(os.path.join(TMP, "side"), "path", "dark") == run(os.path.join(a, "new dir"), "path", "dark") == p + "\n"
    assert run(b, "list") == "" and "no plan file" in run(b, "show", "dark", ok=False)
    write(HOME, "plans/app/early.md", "# early\nStatus: built (2026-01-01)\n\n## Goal\ng")
    run(a, "note", "early", "still opens")
    assert "/plans/app/early.md" in run(a, "path", "early") and "still opens" in run(a, "show", "early")
    assert "older folder" in run(a, "list") and "exists" in run(a, "new", "early", "--from", plan, ok=False)

    # handoff: only the chat that has the plan open, and not once it is done
    run(a, "status", "dark", "testing", chat="c1")
    note = handoff("c1")
    assert "Goal: A dark theme." in note and "Status: testing" in note and "Next: steps 4 to 6" in note, note
    assert "kept the logo" in note and "second" not in note and len(note) < 2500
    assert handoff("c2") == handoff("../../x") == run(TMP, "handoff", stdin="junk") == run(TMP, "handoff", stdin="[]") == ""
    run(a, "status", "dark", "done")   # closed from another chat
    assert handoff("c1") == ""
    run(a, "status", "dark", "done", chat="c1")
    assert not os.path.exists(os.path.join(HOME, "chats", "c1"))

    # ctx: a hint over 100k before a new task, a subagent over 150k for a long step
    for tokens, args, want in ((100_000, [], "ok"), (100_001, [], "clear-hint"),
                               (150_000, ["--step"], "here"), (150_001, ["--step"], "subagent")):
        write(HOME, "projects/p/big.jsonl", json.dumps(
            {"type": "assistant", "message": {"usage": {"cache_read_input_tokens": tokens}, "content": []}}))
        assert f"-> {want}\n" in run(a, "ctx", *args, chat="big")

    # setup: adds the hook once, keeps the other settings, never rewrites a file it can't read
    settings = write(HOME, "settings.json", '{"model": "é", "hooks": {"SessionStart": [{"hooks": []}], "Stop": []}}')
    assert "added" in run(a, "setup") and "already on" in run(a, "setup")
    with open(settings) as f:
        s = json.load(f)
    assert s["model"] == "é" and s["hooks"]["Stop"] == [] and len(s["hooks"]["SessionStart"]) == 2
    assert s["hooks"]["SessionStart"][1]["matcher"] == "compact"
    write(HOME, "settings.json", "{ // mine")
    assert "nothing was changed" in run(a, "setup", ok=False) and open(settings).read() == "{ // mine\n"
    os.remove(settings)
    assert "added" in run(a, "setup") and os.path.exists(settings)

    # commit check: stops a staged key, from a worktree and with -a too; ignores what isn't staged
    side = os.path.join(TMP, "side")
    for d in (a, side):
        write(d, "k.js", KEY)
        write(d, "alpha.py", "z"), git(d, "add", "alpha.py")
        code, out = git(d, "commit", "-qm", "clean")
        assert code == 0, out
        git(d, "add", "k.js")
        code, out = git(d, "commit", "-qm", "key", ok=False)
        assert code and "k.js:1: Stripe key" in out and KEY not in out, out
        git(d, "rm", "-q", "--cached", "k.js"), os.remove(os.path.join(d, "k.js"))
        write(d, "alpha.py", KEY)
        assert git(d, "commit", "-qam", "key", ok=False)[0] == 1
        git(d, "checkout", "-q", "HEAD", "--", "alpha.py")
    write(b, ".env", "A=1"), git(b, "add", "."), run(b, "hook")
    assert git(b, "commit", "-qm", "env", ok=False)[0] == 1
    git(b, "reset", "-q"), os.remove(os.path.join(b, ".env"))

    # and it never replaces a hook that is already there
    c = repo("three", "app")
    own = write(c, ".git/hooks/pre-commit", "#!/bin/sh")
    assert "NOT on" in run(c, "hook") and open(own).read() == "#!/bin/sh\n"
    os.remove(own), git(c, "config", "core.hooksPath", ".husky")
    assert "NOT on" in run(c, "hook") and not os.path.exists(os.path.join(c, ".husky"))
    plain = os.path.join(TMP, "plain")
    os.makedirs(plain)
    assert "commit check" not in run(plain, "new", "x", "--from", plan), "a folder without git still works"
    assert "0 files" in run(plain, "files", "x")
print("ok: plan file, project folders, handoff, setup and commit check")
