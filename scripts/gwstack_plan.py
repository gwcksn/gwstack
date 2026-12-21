#!/usr/bin/env python3
"""gwstack helper: plan files, chat size, profile and risky-diff checks.

Plan files live outside the repo: ~/.claude/gwstack/plans/<repo>/<id>.md
(override the root with GWSTACK_HOME). Run from inside the project.

  new <id> [--from FILE]   create the plan file from the approved plan-mode plan
                           (newest plan-mode file if --from is left out); keeps only
                           Goal, Working means, Scenarios and Changes
  path <id>                print the plan file path
  show <id>                print the plan file
  status <id> <word> [note]  set the Status line: planned|built|testing|done
  note <id> <text>         add a line under "Decisions and follow-ups"
  files <id>               record changed files (git status) under "Files changed"
  result <id>              replace "Test results" with stdin (latest round only)
  list                     ids and status for this repo
  check <id>               line count; warns over 60
  ctx                      before a new task: clear-first over 100k or after a plan here
  ctx --after-build        after a build: test-here up to 150k, else clear-first
  profile                  work or personal (work turns on the task system)
  risky                    does the current diff touch auth, SQL, data or money?
"""
import datetime
import glob
import json
import os
import re
import subprocess
import sys

MAX_LINES = 60
CTX_LIMIT = 100_000          # new task: history is no use, clearing is free
CTX_AFTER_BUILD = 150_000    # after a build: test in the same chat up to here
SECTIONS = ["Goal", "Working means", "Scenarios", "Changes",
            "Decisions and follow-ups", "Files changed", "Test results"]
KEEP_FROM_PLAN = ["Goal", "Working means", "Scenarios", "Changes"]


def sh(*cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else ""


def repo_root():
    return sh("git", "rev-parse", "--show-toplevel") or os.getcwd()


def config_dir():
    return os.path.expanduser(os.environ.get("CLAUDE_CONFIG_DIR") or "~/.claude")


def plan_dir():
    home = os.path.expanduser(os.environ.get("GWSTACK_HOME") or "~/.claude/gwstack")
    return os.path.join(home, "plans", os.path.basename(repo_root()))


def plan_path(pid):
    if not re.fullmatch(r"[A-Za-z0-9._-]+", pid):
        sys.exit(f"bad id {pid!r}: use letters, digits, dot, dash or underscore")
    return os.path.join(plan_dir(), pid + ".md")


def today():
    return datetime.date.today().isoformat()


# ---------- plan file model: title, Status line, then "## Section" blocks ----------

def parse(text):
    lines = text.splitlines()
    title = lines[0] if lines and lines[0].startswith("# ") else ""
    status, order, body, cur = "", [], {}, None
    for line in lines[1 if title else 0:]:
        m = re.match(r"^##\s+(.+?)\s*$", line)
        if m:
            cur = m.group(1)
            order.append(cur)
            body[cur] = []
        elif cur is None:
            if re.match(r"^(Status:|done\b)", line, re.I) and not status:
                status = line
        else:
            body[cur].append(line)
    return title, status, order, body


def render(title, status, order, body):
    out = [title, status, ""]
    for name in order:
        lines = body.get(name, [])
        while lines and not lines[-1].strip():
            lines = lines[:-1]
        while lines and not lines[0].strip():
            lines = lines[1:]
        out += [f"## {name}"] + lines + [""]
    return "\n".join(out).rstrip() + "\n"


def load(pid):
    p = plan_path(pid)
    if not os.path.exists(p):
        sys.exit(f"no plan file: {p}")
    return p, parse(open(p).read())


def save(p, parts):
    open(p, "w").write(render(*parts))
    warn_size(p)


def warn_size(p):
    n = len(open(p).read().splitlines())
    if n > MAX_LINES:
        print(f"WARNING: {p} has {n} lines (limit {MAX_LINES}). Shorten old notes.")


def ensure(order, body, name):
    if name not in body:
        body[name] = []
        # keep the standard order where possible
        idx = SECTIONS.index(name) if name in SECTIONS else len(order)
        pos = len(order)
        for i, existing in enumerate(order):
            if existing in SECTIONS and SECTIONS.index(existing) > idx:
                pos = i
                break
        order.insert(pos, name)


# ---------- extracting sections from a plan-mode plan ----------

def extract(text):
    """Return {section: [lines]} for the sections worth keeping."""
    out = {}
    lines = text.splitlines()
    heads = []  # (index, name): markdown headings, or bold lines naming a known section
    for i, line in enumerate(lines):
        m = re.match(r"^#{2,4}\s+(.+?)\s*$", line)
        b = re.match(r"^\s*[-*]?\s*\*\*(.+?)\*\*:?\s*$", line)
        if m:
            heads.append((i, m.group(1).strip().rstrip(":")))
        elif b and match_section(b.group(1)):
            heads.append((i, b.group(1).strip().rstrip(":")))
    for k, (i, name) in enumerate(heads):
        key = match_section(name) or ("Context" if name.lower().startswith("context") else None)
        if not key or key in out:
            continue
        end = heads[k + 1][0] if k + 1 < len(heads) else len(lines)
        out[key] = lines[i + 1:end]
    if "Changes" in out:
        out["Changes"] = shorten_changes(out["Changes"])
    # inline "**Goal:** text" or "- **Goal**: text"
    for line in lines:
        m = re.match(r"^\s*[-*]?\s*\*\*(Goal|Working means)\*?\*?:?\*?\*?\s*:?\s*(.+)$", line)
        if m and m.group(2).strip() and match_section(m.group(1)) not in out:
            out[match_section(m.group(1))] = [m.group(2).strip().lstrip(":* ").strip()]
    if not out.get("Goal") and out.get("Context"):
        ctx = " ".join(l.strip() for l in out["Context"] if l.strip() and not l.startswith("**Goal"))
        if ctx:
            out["Goal"] = [re.split(r"(?<=\.)\s", ctx)[0] + " (from Context: check it)"]
    out.pop("Context", None)
    return out


def shorten_changes(lines, width=110):
    """One short line per change: bullets and table rows, cut to `width` characters."""
    out = []
    for line in lines:
        s = line.strip()
        if s.startswith(("- ", "* ")):
            s = s[2:]
        elif s.startswith("|") and not re.match(r"^\|[\s|:-]+\|$", s):
            cells = [c.strip() for c in s.strip("|").split("|")]
            if cells and cells[0].lower() in ("file", "files", "what", ""):
                continue
            s = ": ".join(c for c in cells[:2] if c)
        else:
            continue
        if len(s) > width:
            s = s[:width].rsplit(" ", 1)[0] + " …"
        out.append("- " + s)
    return out


def match_section(name):
    n = name.lower()
    if n.startswith("goal"):
        return "Goal"
    if n.startswith("working means") or n.startswith("done means") or n.startswith("how you will know"):
        return "Working means"
    if n.startswith("scenario") or n.startswith("test scenario"):
        return "Scenarios"
    if n.startswith("changes") or n.startswith("files to change") or n.startswith("files"):
        return "Changes"
    return None


def newest_plan_mode_file():
    files = glob.glob(os.path.join(config_dir(), "plans", "*.md"))
    return max(files, key=os.path.getmtime) if files else None


# ---------- commands ----------

def cmd_new(pid, src=None):
    p = plan_path(pid)
    if os.path.exists(p):
        sys.exit(f"exists: {p} (use note/status, or delete it first)")
    src = src or newest_plan_mode_file()
    found = extract(open(src).read()) if src else {}
    title_m = re.search(r"^#\s+(.+)$", open(src).read(), re.M) if src else None
    title = f"# {title_m.group(1).strip()}" if title_m else f"# {pid}"
    if not title.lower().startswith(f"# {pid.lower()}"):
        title = f"# {pid}: {title[2:]}"
    body = {s: found.get(s, []) for s in SECTIONS}
    os.makedirs(os.path.dirname(p), exist_ok=True)
    save(p, (title, f"Status: planned ({today()})", list(SECTIONS), body))
    missing = [s for s in KEEP_FROM_PLAN if not found.get(s)]
    print(p)
    print(f"from: {src or 'nothing (no plan-mode file found)'}")
    if missing:
        print("MISSING, fill in by hand: " + ", ".join(missing))


def cmd_status(pid, word, note=""):
    if word not in ("planned", "built", "testing", "done"):
        sys.exit("status must be planned, built, testing or done")
    p, (title, _, order, body) = load(pid)
    save(p, (title, f"Status: {word} ({today()})" + (f" {note}" if note else ""), order, body))
    print(f"{pid}: {word}")


def cmd_note(pid, text):
    p, (title, status, order, body) = load(pid)
    name = "Decisions and follow-ups"
    ensure(order, body, name)
    body[name] = [l for l in body[name] if l.strip()] + [f"- {today()}: {text}"]
    save(p, (title, status, order, body))


def cmd_files(pid):
    p, (title, status, order, body) = load(pid)
    os.chdir(repo_root())
    names = []
    for line in sh("git", "status", "--porcelain").splitlines():
        names.append(line[3:].split(" -> ")[-1])
    name = "Files changed"
    ensure(order, body, name)
    old = {l[2:].strip("` ") for l in body[name] if l.startswith("- ")}
    body[name] = [f"- `{n}`" for n in sorted(old | set(names))]
    save(p, (title, status, order, body))
    print(f"{len(body[name])} files recorded")


def cmd_result(pid):
    p, (title, status, order, body) = load(pid)
    text = sys.stdin.read().strip()
    if not text:
        sys.exit("give the results on stdin")
    name = "Test results"
    ensure(order, body, name)
    body[name] = [f"Round of {today()}:"] + text.splitlines()
    save(p, (title, status, order, body))


def cmd_list():
    d = plan_dir()
    for f in sorted(glob.glob(os.path.join(d, "*.md")), key=os.path.getmtime):
        _, status, _, _ = parse(open(f).read())
        status = status or "Status: unknown"
        print(f"{os.path.basename(f)[:-3]:32} {status[:80] + (' …' if len(status) > 80 else '')}")


def cmd_check(pid):
    p = plan_path(pid)
    n = len(open(p).read().splitlines())
    print(f"{n} lines" + (f" (over {MAX_LINES})" if n > MAX_LINES else " (ok)"))


def cmd_ctx(after_build=False):
    sid = os.environ.get("CLAUDE_CODE_SESSION_ID", "")
    files = glob.glob(os.path.join(config_dir(), "projects", "*", sid + ".jsonl")) if sid else []
    if not files:  # fall back to the newest chat for this folder or repo
        for d in (os.getcwd(), repo_root()):
            proj = os.path.join(config_dir(), "projects", re.sub(r"[^A-Za-z0-9]", "-", d))
            files = glob.glob(os.path.join(proj, "*.jsonl"))
            if files:
                break
    if not files:
        print("ctx: unknown (no transcript found)")
        return
    f = max(files, key=os.path.getmtime)
    tokens, tasks = 0, 0
    for line in open(f, errors="ignore"):
        try:
            d = json.loads(line)
        except ValueError:
            continue
        m = d.get("message") or {}
        if d.get("type") == "assistant":
            u = m.get("usage") or {}
            t = u.get("input_tokens", 0) + u.get("cache_read_input_tokens", 0) + u.get("cache_creation_input_tokens", 0)
            if t:
                tokens = t
            for b in m.get("content") or []:
                if b.get("type") == "tool_use" and b.get("name") == "ExitPlanMode":
                    tasks += 1
        if d.get("isCompactSummary"):
            tasks += 1
    if after_build:
        verdict = "clear-first" if tokens > CTX_AFTER_BUILD else "test-here"
        print(f"ctx: {tokens // 1000}k tokens (limit {CTX_AFTER_BUILD // 1000}k after a build) -> {verdict}")
    else:
        verdict = "clear-first" if tokens > CTX_LIMIT or tasks >= 1 else "ok"
        print(f"ctx: {tokens // 1000}k tokens, {tasks} plan(s) already approved or compacted here -> {verdict}")
    print(f"session: {os.path.basename(f)[:-6]}")


def cmd_profile():
    lst = os.path.expanduser("~/.config/gwstack/work-dirs")
    here = [os.path.realpath(config_dir()), os.path.realpath(repo_root())]
    if os.path.exists(lst):
        for line in open(lst):
            pre = os.path.expanduser(line.strip())
            if pre and not pre.startswith("#") and any(h.startswith(os.path.realpath(pre)) for h in here):
                print("work")
                return
    print("personal")


RISKY_PATH = re.compile(r"((?<![a-z])(auth\w*|login|logout|signin|signup|passwords?|permissions?|roles?|"
                        r"admin|polic(y|ies)|migrations?|schema|payments?|billing|checkout|invoices?|"
                        r"pricing|prices?|wallet|refunds?|commissions?|secrets?|credentials?)(?![a-z])"
                        r"|\.sql$|(^|/)supabase/|(^|/)prisma/|(^|/)\.env)", re.I)
RISKY_TEXT = re.compile(r"(CREATE TABLE|ALTER TABLE|DROP TABLE|DROP COLUMN|DROP POLICY|DELETE FROM|"
                        r"TRUNCATE|GRANT |REVOKE |ROW LEVEL SECURITY|CREATE POLICY|service_role|"
                        r"bcrypt|signInWith\w*|signOut|password|stripe)", re.I)


def cmd_risky():
    os.chdir(repo_root())
    names = set(sh("git", "diff", "--name-only", "HEAD").splitlines())
    names |= set(sh("git", "ls-files", "--others", "--exclude-standard").splitlines())
    reasons = sorted({n for n in names if RISKY_PATH.search(n)})
    diff = sh("git", "diff", "HEAD")
    for n in names:
        if n not in sh("git", "ls-files").splitlines() and os.path.isfile(n) and os.path.getsize(n) < 200_000:
            diff += open(n, errors="ignore").read()
    hits = sorted({m.group(1).strip().lower() for m in RISKY_TEXT.finditer(diff)})
    if reasons or hits:
        print("risky: yes")
        if reasons:
            print("files: " + ", ".join(reasons[:10]))
        if hits:
            print("code: " + ", ".join(hits[:10]))
    else:
        print("risky: no")


def main(a):
    if not a or a[0] in ("-h", "--help"):
        print(__doc__)
        return
    c, rest = a[0], a[1:]
    try:
        if c == "new":
            src = rest[rest.index("--from") + 1] if "--from" in rest else None
            cmd_new(rest[0], src)
        elif c == "path":
            print(plan_path(rest[0]))
        elif c == "show":
            print(open(load(rest[0])[0]).read())
        elif c == "status":
            cmd_status(rest[0], rest[1], " ".join(rest[2:]))
        elif c == "note":
            cmd_note(rest[0], " ".join(rest[1:]))
        elif c == "files":
            cmd_files(rest[0])
        elif c == "result":
            cmd_result(rest[0])
        elif c == "list":
            cmd_list()
        elif c == "check":
            cmd_check(rest[0])
        elif c == "ctx":
            cmd_ctx("--after-build" in rest)
        elif c == "profile":
            cmd_profile()
        elif c == "risky":
            cmd_risky()
        else:
            sys.exit(f"unknown command {c!r}\n{__doc__}")
    except IndexError:
        sys.exit(f"missing argument\n{__doc__}")


if __name__ == "__main__":
    main(sys.argv[1:])
