#!/usr/bin/env python3
"""gwstack helper: plan files, chat size, profile and risky-diff checks.

Plan files live outside the repo: ~/.claude/gwstack/plans/<repo>-<key>/<id>.md
(override the root with GWSTACK_HOME). The key comes from the main checkout's path, so
its git worktrees share the plans and another project with the same folder name doesn't.
Older plans in plans/<repo>/ still open from there. Run from inside the project.

  new <id> [--from FILE]   create the plan file from the approved plan-mode plan
                           (newest plan-mode file if --from is left out); keeps only
                           Goal, Working means, Scenarios, Security and Changes.
                           Also sets up the commit check (see hook)
  path <id>                print the plan file path
  show <id>                print the plan file
  status <id> <word> [note]  set the Status line: planned|built|testing|done
  note <id> <text>         add a line under "Decisions and follow-ups"
  files <id>               record changed files (against the last commit) under "Files changed"
  result <id>              replace "Test results" with stdin (latest round only)
  list                     ids and status for this repo
  check <id>               line count; warns over 60
  ctx                      before a new task: clear-first over 100k or after a plan here
  ctx --after-build        after a build: test-here up to 150k, else clear-first
  profile                  work or personal (work turns on the task system)
  risky                    security topics the current diff touches, and whether to
                           offer a review (serious) or self-check (minor)
  rules [topic ...]        print those topics from security.md (no topic: list them)
  secrets                  keys, passwords or .env files in uncommitted changes and
                           unpushed commits; exit 1 if any. Never prints the value
  secrets --staged         the same, only for what is about to be committed
  hook                     add a git pre-commit hook that runs `secrets --staged`; never
                           touches a hook that is already there
  handoff                  what the after-compact hook runs: print a short note on the plan
                           open in this chat, or nothing
  setup                    add the after-compact hook to Claude Code's settings.json
"""
import base64
import datetime
import glob
import hashlib
import json
import os
import re
import shlex
import subprocess
import sys

MAX_LINES = 60
CTX_LIMIT = 100_000          # new task: history is no use, clearing is free
CTX_AFTER_BUILD = 150_000    # after a build: test in the same chat up to here
SECTIONS = ["Goal", "Working means", "Scenarios", "Security", "Changes",
            "Decisions and follow-ups", "Files changed", "Test results"]
KEEP_FROM_PLAN = ["Goal", "Working means", "Scenarios", "Security", "Changes"]


def sh(*cmd):
    r = subprocess.run(cmd, capture_output=True, text=True, errors="replace")
    return r.stdout.strip() if r.returncode == 0 else ""


def repo_root():
    return sh("git", "rev-parse", "--show-toplevel") or os.getcwd()


def config_dir():
    return os.path.expanduser(os.environ.get("CLAUDE_CONFIG_DIR") or "~/.claude")


def home():
    return os.path.expanduser(os.environ.get("GWSTACK_HOME") or "~/.claude/gwstack")


def plan_dirs():
    """(this project's plan folder, the older folder that only used the repo's name)"""
    common = sh("git", "rev-parse", "--git-common-dir")   # the same for every worktree
    root = os.path.realpath(common or os.getcwd())
    if os.path.basename(root) == ".git":
        root = os.path.dirname(root)
    key = hashlib.sha256(root.encode()).hexdigest()[:8]
    plans = os.path.join(home(), "plans")
    return (os.path.join(plans, f"{os.path.basename(root)}-{key}"),
            os.path.join(plans, os.path.basename(repo_root())))


def plan_path(pid):
    if not re.fullmatch(r"[A-Za-z0-9._-]+", pid):
        sys.exit(f"bad id {pid!r}: use letters, digits, dot, dash or underscore")
    new, old = (os.path.join(d, pid + ".md") for d in plan_dirs())
    return old if os.path.exists(old) and not os.path.exists(new) else new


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
    remember(p, parts[1])
    warn_size(p)


def chat_file(sid):
    """Where the plan open in this chat is noted, for `handoff`."""
    return os.path.join(home(), "chats", sid) if re.fullmatch(r"[A-Za-z0-9-]+", sid or "") else None


def remember(p, status):
    f = chat_file(os.environ.get("CLAUDE_CODE_SESSION_ID"))
    if not f:
        return
    if status.startswith("Status: done"):
        if os.path.exists(f):
            os.remove(f)
        return
    os.makedirs(os.path.dirname(f), exist_ok=True)
    with open(f, "w") as out:
        out.write(p)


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
    if n.startswith("security"):
        return "Security"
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
    if sh("git", "rev-parse", "--git-dir"):
        cmd_hook()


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
    names = current_change()[0] if sh("git", "rev-parse", "--git-dir") else set()
    name = "Files changed"
    ensure(order, body, name)
    old = {l[2:].strip("` ") for l in body[name] if l.startswith("- ")}
    old = {n for n in old if os.path.lexists(n)}   # drops names that never existed or are gone
    body[name] = [f"- `{n}`" for n in sorted(old | names)]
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
    new, old = (glob.glob(os.path.join(glob.escape(d), "*.md")) for d in plan_dirs())
    mine = {os.path.basename(f) for f in new}
    for f in sorted(new + [f for f in old if os.path.basename(f) not in mine], key=os.path.getmtime):
        _, status, _, _ = parse(open(f).read())
        status = status or "Status: unknown"
        print(f"{os.path.basename(f)[:-3]:32} {status[:80] + (' …' if len(status) > 80 else '')}"
              + (" (older folder, shared by repo name)" if f in old else ""))


def cmd_check(pid):
    p = plan_path(pid)
    n = len(open(p).read().splitlines())
    print(f"{n} lines" + (f" (over {MAX_LINES})" if n > MAX_LINES else " (ok)"))


NEXT = {"planned": "step 3, build", "built": "step 4, test (test.md)",
        "testing": "steps 4 to 6, test, fix and eye test (test.md)"}


def cmd_handoff():
    """Runs as a hook, so it stays quiet unless this chat has an open plan."""
    try:
        with open(chat_file(json.load(sys.stdin).get("session_id"))) as f:
            p = f.read()
        with open(p) as f:
            title, status, _, body = parse(f.read())
    except (OSError, ValueError, TypeError, AttributeError):
        return
    m = re.match(r"Status: (\w+)", status)
    if not m or m.group(1) not in NEXT:
        return
    pid = os.path.basename(p)[:-3]

    def short(name, n):
        return [l.strip()[:300] for l in body.get(name, []) if l.strip()][-n:]

    out = ["This chat was compacted. The gwstack plan open in it:", title, status]
    out += ["Goal: " + " ".join(short("Goal", 3)), "Working means: " + " ".join(short("Working means", 3))]
    notes = short("Decisions and follow-ups", 3)
    out += ["Latest notes:"] + notes if notes else []
    out += [f"Next: {NEXT[m.group(1)]}. `gp show {pid}` has the scenarios, security, files and results ({p})."]
    print("\n".join(out))


def cmd_setup():
    f = os.path.join(config_dir(), "settings.json")
    command = f"python3 {shlex.quote(os.path.abspath(__file__))} handoff"
    entry = {"matcher": "compact", "hooks": [{"type": "command", "command": command}]}
    try:
        with open(f) as s:
            settings = json.load(s)
        if "gwstack_plan.py handoff" in json.dumps(settings).replace("'", ""):
            print("after-compact hook: already on")
            return
        settings.setdefault("hooks", {}).setdefault("SessionStart", []).append(entry)
    except FileNotFoundError:
        settings = {"hooks": {"SessionStart": [entry]}}
    except (ValueError, AttributeError):   # not plain JSON: never rewrite it
        sys.exit(f"could not read {f}, so nothing was changed. Add this under hooks, SessionStart: {json.dumps(entry)}")
    text = json.dumps(settings, indent=2, ensure_ascii=False) + "\n"
    os.makedirs(os.path.dirname(f), exist_ok=True)
    with open(f, "w") as s:
        s.write(text)
    print(f"after-compact hook: added to {f}")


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


# ---------- security: what the diff touches, the rules for it, leaked secrets ----------

SECURITY_MD = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "security.md")
EMPTY_TREE = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"
SKIP_RISKY = re.compile(r"((^|/)docs/|\.(md|txt|rst|svg|css|scss|lock|map|png|jpe?g|webp)$|\.min\.\w+$|package-lock\.json$|pnpm-lock\.yaml$)", re.I)
TEST_FILE = re.compile(r"((^|/)(tests?|__tests__|e2e|fixtures)/|[._](test|spec)\.\w+$|(^|/)test_\w+\.py$)", re.I)

# (topic in security.md, serious?, pattern). Serious: offer a review. Minor: self-check.
PATH_RULES = [(t, s, re.compile(p, re.I)) for t, s, p in [
    ("login", True, r"(?<![a-z])(auth\w*|login|logout|signin|signup|passwords?|permissions?|roles?|admin|"
                    r"middleware|(?<!privacy[-_])polic(y|ies))(?![a-z])"),
    ("database", False, r"((?<![a-z])(migrations?|schema)(?![a-z])|\.sql$|(^|/)(supabase|prisma)/)"),
    ("payments", True, r"(?<![a-z])(payments?|billing|checkout|invoices?|pricing|prices?|wallet|refunds?|"
                       r"commissions?)(?![a-z])"),
    ("secrets", True, r"((?<![a-z])(secrets?|credentials?)(?![a-z])|(^|/)\.env(?!\.(example|sample|template)$))"),
    ("uploads", True, r"(?<![a-z])uploads?(?![a-z])"),
    ("input", False, r"((^|/)api/|(^|/)route\.[jt]sx?$|(?<![a-z])webhooks?(?![a-z]))"),
    ("mobile", False, r"(AndroidManifest\.xml|Info\.plist|\.entitlements)$"),
    ("packages", False, r"(^|/)(package\.json|package-lock\.json|pnpm-lock\.yaml|yarn\.lock|bun\.lockb?|"
                        r"requirements[\w.-]*\.txt|pyproject\.toml|uv\.lock|poetry\.lock|pubspec\.(yaml|lock)|"
                        r"Cargo\.(toml|lock)|composer\.(json|lock)|go\.(mod|sum)|Gemfile(\.lock)?)$"),
]]
SQL = r"(select\b.+\bfrom|insert\s+into|update\b.+\bset|delete\s+from)\b"
TEXT_RULES = [(t, s, re.compile(p, re.I)) for t, s, p in [
    ("login", True, r"(bcrypt|argon2|signInWith\w*|signOut|password|jsonwebtoken|\bjwt\.|set_?cookie|"
                    r"cookies\(\)\.set|session_?token|require_?(auth|admin|login|user)|is_?admin)"),
    ("database", True, r"(CREATE POLICY|DROP POLICY|ALTER POLICY|ROW LEVEL SECURITY|SECURITY DEFINER|"
                       r"\bGRANT\s+\w+.*\bTO\b|\bREVOKE\s+\w+.*\bFROM\b|DROP TABLE|DROP COLUMN|DELETE FROM|"
                       r"\bTRUNCATE\s+(TABLE\b|\w+;))"),
    ("database", False, r"(CREATE TABLE|ALTER TABLE|CREATE( OR REPLACE)? VIEW)"),
    ("payments", True, r"\b(stripe|midtrans|xendit|paypal)"),
    ("secrets", True, r"(service_role|\bsb_secret_|\bsk_(live|test)_|BEGIN [A-Z ]*PRIVATE KEY|"
                      r"\b(NEXT_PUBLIC|VITE|EXPO_PUBLIC|REACT_APP|PUBLIC)_\w*(SECRET|PRIVATE|SERVICE|PASSWORD))"),
    ("uploads", True, r"(\bmulter\b|formidable|busboy|UploadFile|extractall\(|createSignedUploadUrl|"
                      r"type=[\"']file[\"'])"),
    ("commands", True, r"(shell\s*[=:]\s*true|os\.system\(|os\.popen\(|child_process|(?<![.\w])exec(Sync)?\(|"
                       r"(?<![.\w])eval\(|new Function\(|pickle\.loads?\(|yaml\.load\(|"
                       r"Command::new\(\"(ba|z)?sh\"|runInShell:\s*true)"),
    ("commands", True, r"(queryRawUnsafe|executeRawUnsafe|\w\(\s*`\s*" + SQL + r".*\$\{|"
                       r"\bf(\"{1,3}|'{1,3})\s*" + SQL + r".*\{|[\"']\s*" + SQL + r"[^\"']*[\"']?[^\"']*[\"']\s*(\+|%\s|\.format\())"),
    ("output", False, r"(dangerouslySetInnerHTML|\.innerHTML\s*\+?=|\bv-html\b|insertAdjacentHTML|document\.write\(|"
                      r"mark_safe|\|\s*safe\s*\}\}|setJavaScriptEnabled)"),
    ("urls", False, r"\b(fetch|axios(\.\w+)?|got|requests\.\w+|httpx\.\w+|urlopen|redirect)\(\s*"
                    r"(await\s+)?(req|request|params|query|body|input|searchParams|user\w*)\s*[.\[(]"),
    ("settings", False, r"(verify\s*=\s*False|rejectUnauthorized\W+false|NODE_TLS_REJECT|badCertificateCallback|"
                        r"Allow-Origin\W+\*|allow_origins\W+\*|\bcors\(\s*\)|usesCleartextTraffic\W+true|"
                        r"^\s*DEBUG\s*=\s*True)"),
    ("ai", False, r"(@anthropic-ai|\bimport (anthropic|openai)|from [\"']?(anthropic|openai|ollama|ai)\b[\"']?|"
                  r"api\.(anthropic|openai)\.com|generateText\(|streamText\()"),
]]
WATCH_REMOVED = ("login", "database")   # deleting an access check is as risky as adding one


def diff_lines(text):
    """Yield (file, line number, '+' or '-', line) from a `git diff -U0` or `git log -p -U0`."""
    name, n, in_hunk = None, 0, False
    for line in text.split("\n"):
        h = re.match(r"^@@ -\S+ \+(\d+)", line)
        if line.startswith("diff --git "):
            in_hunk = False
        elif h:
            n, in_hunk = int(h.group(1)), True
        elif not in_hunk:
            m = re.match(r"^(---|\+\+\+) (?:[ab]/)(.*?)\t?$", line)
            if m:   # a deleted file keeps its old name: "+++ /dev/null" does not match
                name = m.group(2)
        elif line.startswith("+"):
            yield name, n, "+", line[1:]
            n += 1
        elif line.startswith("-"):
            yield name, n, "-", line[1:]


GIT_PATCH = ["-U0", "--no-ext-diff", "--no-color", "--src-prefix=a/", "--dst-prefix=b/"]


def git(*args):
    """git output, or stop: a failed check must never look like a clean one."""
    r = subprocess.run(["git", "-c", "core.quotepath=off", *args], capture_output=True, text=True, errors="replace")
    if r.returncode:
        sys.exit("git failed, nothing was checked: " + r.stderr.strip())
    return r.stdout


def current_change():
    """(changed file names, diff lines, untracked files too big to scan) against the last commit."""
    os.chdir(repo_root())
    base = "HEAD" if sh("git", "rev-parse", "--verify", "-q", "HEAD") else EMPTY_TREE
    names = set(git("diff", "--name-only", "-z", base).split("\0"))
    lines = list(diff_lines(git("diff", *GIT_PATCH, base)))
    skipped = []
    for n in git("ls-files", "--others", "--exclude-standard", "-z").split("\0"):
        if not n:
            continue
        names.add(n)
        if not os.path.isfile(n):
            continue
        if os.path.getsize(n) > 1_000_000:
            skipped.append(n)
            continue
        with open(n, errors="replace") as f:
            text = f.read()
        if "\0" not in text:
            lines += [(n, i, "+", l) for i, l in enumerate(text.splitlines(), 1)]
    return names - {""}, lines, skipped


def cmd_risky():
    names, lines, _ = current_change()
    found = {}   # topic -> [serious, {files}]

    def hit(topic, serious, name):
        t = found.setdefault(topic, [False, set()])
        t[0] = t[0] or serious
        t[1].add(name)

    for n in names:
        if TEST_FILE.search(n):
            continue
        for topic, serious, rx in PATH_RULES:
            if rx.search(n) and (topic == "packages" or not SKIP_RISKY.search(n)):
                hit(topic, serious, n)
    for n, _, sign, line in lines:
        if not n or SKIP_RISKY.search(n) or TEST_FILE.search(n):
            continue
        for topic, serious, rx in TEXT_RULES:
            if (sign == "+" or topic in WATCH_REMOVED) and rx.search(line[:2000]):
                hit(topic, serious, n)
    if not found:
        print("risky: no")
        return
    print("risky: " + ("review" if any(s for s, _ in found.values()) else "self-check"))
    for topic, (serious, files) in sorted(found.items(), key=lambda x: (not x[1][0], x[0])):
        fs = sorted(files)
        print(f"- {topic}{' (serious)' if serious else ''}: " + ", ".join(fs[:4])
              + (f" and {len(fs) - 4} more" if len(fs) > 4 else ""))
    print("rules: gp rules " + " ".join(sorted(found)))


def cmd_rules(topics):
    with open(SECURITY_MD) as f:
        _, _, order, body = parse(f.read())
    if not topics:
        print("topics: " + " ".join(order))
        return
    unknown = [t for t in topics if t not in body]
    if unknown:
        sys.exit(f"unknown topic: {' '.join(unknown)}. Topics: {' '.join(order)}")
    for t in dict.fromkeys(topics):
        print(f"## {t}\n" + "\n".join(body[t]).strip())


SECRET_KINDS = [(k, re.compile(p)) for k, p in [
    ("private key", r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    ("AWS key", r"\b(AKIA|ASIA)[0-9A-Z]{16}\b"),
    ("Anthropic or OpenAI key", r"\bsk-[A-Za-z0-9_-]{20,}"),
    ("Stripe key", r"\b[sr]k_(live|test)_[A-Za-z0-9]{16,}"),
    ("GitHub token", r"\b(gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,})"),
    ("GitLab token", r"\bglpat-[A-Za-z0-9_-]{20,}"),
    ("Slack token", r"\bxox[abprs]-[A-Za-z0-9-]{10,}"),
    ("Supabase secret key", r"\bsb_secret_[A-Za-z0-9_-]{16,}"),
    ("Google API key (can be public by design)", r"\bAIza[0-9A-Za-z_-]{35}"),
    ("npm token", r"\bnpm_[A-Za-z0-9]{36}"),
    ("Telegram bot token", r"\b\d{8,10}:AA[A-Za-z0-9_-]{33}"),
]]
JWT = re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.(eyJ[A-Za-z0-9_-]{10,})\.[A-Za-z0-9_-]{10,}")
URL_PASSWORD = re.compile(r"\b[a-z][a-z0-9+]*://[^\s:/@\"'`]+:([^\s@/\"'`]{6,})@", re.I)
NAMED_SECRET = re.compile(r"(?:passwords?|passwd|secret|token|api_?key|private_?key|access_?key)[\"']?\s*[:=]\s*"
                          r"[\"'`]([^\"'`\s]{12,})[\"'`]", re.I)
PLACEHOLDER = re.compile(r"(your|example|changeme|change-me|placeholder|dummy|xxxx|\*\*\*|\.\.\.|[<>{}$()]|"
                         r"^(process|os|import|env)\.|^[a-z]+([-_. /][a-z]+)*$|^https?:|^/)", re.I)
SECRET_FILE = re.compile(r"((^|/)\.env(\.(?!example$|sample$|template$|dist$)[\w.-]+)?$|\.(pem|p12|pfx|jks|keystore)$|"
                         r"(^|/)id_(rsa|ed25519|ecdsa)$|service[-_]?account[\w-]*\.json$)", re.I)


def secret_kind(name, line):
    for kind, rx in SECRET_KINDS:
        if rx.search(line):
            return kind
    for m in JWT.finditer(line):
        part = m.group(1)
        try:
            role = json.loads(base64.urlsafe_b64decode(part + "=" * (-len(part) % 4))).get("role")
        except (ValueError, AttributeError):
            role = None
        if role != "anon":   # Supabase's anon key is meant to be public
            return "signed token (JWT)"
    m = URL_PASSWORD.search(line)
    if m and not PLACEHOLDER.search(m.group(1)) and not re.search(r"@(localhost|127\.0\.0\.1)", line):
        return "password in a URL"
    if not TEST_FILE.search(name) and not re.search(r"\.(md|lock)$|-lock\.", name):
        for m in NAMED_SECRET.finditer(line):
            if not PLACEHOLDER.search(m.group(1)):
                return "hardcoded password or key"
    return None


def cmd_hook():
    line = f"python3 {shlex.quote(os.path.abspath(__file__))} secrets --staged"
    shared = sh("git", "config", "core.hooksPath")   # a shared or tracked folder: not ours to write in
    f = os.path.join(git("rev-parse", "--git-path", "hooks").strip(), "pre-commit")
    if os.path.exists(f):
        with open(f, errors="replace") as h:
            if "gwstack_plan.py" in h.read():
                print("commit check: on")
                return
    if shared or os.path.lexists(f):
        print(f"commit check: NOT on, this repo has its own hooks. Add this line to its pre-commit hook: {line} || exit 1")
        return
    os.makedirs(os.path.dirname(f), exist_ok=True)
    with open(f, "w") as h:
        h.write("#!/bin/sh\n# gwstack: stops a commit that holds a key, a password or a .env file\n"
                f"if [ -f {shlex.quote(os.path.abspath(__file__))} ]; then\n  {line}\n"
                'else\n  echo "gwstack is gone: this commit was not checked for keys" >&2\nfi\n')
    os.chmod(f, 0o755)
    print("commit check: on (new git pre-commit hook)")


def staged_change():
    """The same as current_change, for what `git commit` is about to save."""
    names = set(git("diff", "--cached", "--name-only", "--diff-filter=d", "-z").split("\0"))
    return names - {""}, list(diff_lines(git("diff", "--cached", *GIT_PATCH))), []


def cmd_secrets(staged=False):
    names, lines, skipped = staged_change() if staged else current_change()
    where = [(n, l, s, t, "") for n, l, s, t in lines]
    files = [(n, "") for n in names if staged or os.path.exists(n)]
    if not staged and sh("git", "rev-parse", "--verify", "-q", "HEAD"):
        # a key in an unpushed commit leaks on push, even if a later commit removed it
        unpushed = ["HEAD", "--not", "--remotes"]
        where += [(n, l, s, t, " (unpushed commit)")
                  for n, l, s, t in diff_lines(git("log", "-p", "--format=", *GIT_PATCH, *unpushed))]
        files += [(n, " (unpushed commit)") for n in
                  set(git("log", "--format=", "--name-only", "--diff-filter=d", "-z", *unpushed).split("\0")) if n.strip()]
    hits = {f"- {n.strip()}: secret file{tag}" for n, tag in files if SECRET_FILE.search(n.strip())}
    for n, num, sign, text, tag in where:
        kind = secret_kind(n, text[:5000]) if n and sign == "+" else None
        if kind:
            hits.add(f"- {n}:{num}: {kind}{tag}")
    for n in skipped:
        print(f"not scanned (over 1 MB): {n}")
    if not hits:
        print("secrets: none found")
        return
    print("secrets: FOUND")
    print("\n".join(sorted(hits)[:20]) + (f"\n… and {len(hits) - 20} more" if len(hits) > 20 else ""))
    sys.exit(1)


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
        elif c == "rules":
            cmd_rules(rest)
        elif c == "secrets":
            cmd_secrets("--staged" in rest)
        elif c == "hook":
            cmd_hook()
        elif c == "handoff":
            cmd_handoff()
        elif c == "setup":
            cmd_setup()
        else:
            sys.exit(f"unknown command {c!r}\n{__doc__}")
    except IndexError:
        sys.exit(f"missing argument\n{__doc__}")


if __name__ == "__main__":
    main(sys.argv[1:])
