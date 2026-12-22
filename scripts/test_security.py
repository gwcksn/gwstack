"""Self-check for `risky`, `rules` and `secrets`. Run: python3 scripts/test_security.py"""
import os
import subprocess
import sys
import tempfile

GP = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gwstack_plan.py")
sys.path.insert(0, os.path.dirname(GP))
import gwstack_plan as g  # noqa: E402

RISKY = [  # (file, line, expected first word, topic)
    ("app/api/upload/route.ts", "x", "review", "uploads"),
    ("middleware.ts", "x", "review", "login"),
    ("src/webhook.ts", "x", "self-check", "input"),
    ("package.json", "{}", "self-check", "packages"),
    ("a.tsx", "<p dangerouslySetInnerHTML={{__html: x}} />", "self-check", "output"),
    ("a.py", "subprocess.run(cmd, shell=True)", "review", "commands"),
    ("a.js", "exec(`ls ${dir}`)", "review", "commands"),
    ("a.js", "fetch(req.query.url)", "self-check", "urls"),
    ("a.js", "eval(x)", "review", "commands"),
    ("a.py", "requests.get(u, verify=False)", "self-check", "settings"),
    ("a.conf", "Access-Control-Allow-Origin: *", "self-check", "settings"),
    ("a.js", "process.env.NEXT_PUBLIC_API_SECRET", "review", "secrets"),
    ("a.js", 'k = "sk_live_abc"', "review", "secrets"),
    ("a.js", "db.query(`select * from t where id=${id}`)", "review", "commands"),
    ("a.py", 'q = f"SELECT * FROM t WHERE id={x}"', "review", "commands"),
    ("a.py", 'q = "SELECT * FROM t WHERE id=" + x', "review", "commands"),
    ("a.js", "jwt.verify(token)", "review", "login"),
    ("a.sql", "create table t (id int);", "self-check", "database"),
    ("a.sql", "create policy p on t using (true);", "review", "database"),
]
SAFE = [
    ("a.tsx", "<p>{name}</p>"), ("a.py", 'subprocess.run(["ls", d])'), ("a.js", "const m = re.exec(line)"),
    ("a.js", 'fetch("/health")'), ("a.js", "db.query('select * from t where id=$1', [id])"),
    ("a.js", "sql`select * from t where id=${id}`"), ("a.py", 'cur.execute("SELECT * FROM t WHERE id=%s", (x,))'),
    ("a.js", 'const label = "Select a story from the list";'), ("app/privacy-policy/page.tsx", "x"),
    ("notes.md", "never use eval(x) or a password"), ("app/admin/admin.css", "x"), ("docs/roadmap.html", "password"), ("a.py", "requests.get(u, verify=True)"),
]
# built from parts, so this file does not trip the check it tests
SECRET = [
    ("a.js", 'k = "sk_' + 'live_4eC39HqLyjWDarjtT1zdp7dc"'), ("a.md", "sk-" + "ant-api03-abcdefghij0123456789"),
    ("a.js", "AKIA" + "IOSFODNN7ABCDEFG"), ("a.txt", "-----BEGIN RSA " + "PRIVATE KEY-----"),
    ("a.py", 'DB_PASS' + 'WORD = "h7Gk29!pQzR4"'), ("a.yml", "postgres://admin:" + "h7Gk29pQzR4@db.host.io/x"),
    (".env", "A=1"), (".env.local", "A=1"),
]
CLEAN = [
    (".env.example", "API_KEY=your-key-here"), ("a.js", "const apiKey = process.env.API_KEY"),
    ("a.js", 'token: "your-token-goes-here"'), ("a.js", 'password: "Enter your password"'),
    ("a.js", 'const passwordField = "password-field-input"'), ("a.py", 'token = os.environ["TOKEN_FOR_X"]'),
]


def run(cwd, *args):
    r = subprocess.run([sys.executable, GP, *args], cwd=cwd, capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def git(cwd, *args):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false",
                    "-c", "core.hooksPath=/dev/null", *args], cwd=cwd, check=True, capture_output=True)


def write(d, name, text):
    p = os.path.join(d, name)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w") as f:
        f.write(text + "\n")


def in_repo(name, line, cmd):
    with tempfile.TemporaryDirectory() as d:
        git(d, "init", "-q")
        write(d, name, line)
        return run(d, cmd)


for name, line, level, topic in RISKY:
    out = in_repo(name, line, "risky")[1]
    assert out.startswith(f"risky: {level}\n") and f"- {topic}" in out, (name, line, out)
for name, line in SAFE:
    assert in_repo(name, line, "risky")[1] == "risky: no\n", (name, line, in_repo(name, line, "risky"))
for name, line in SECRET:
    code, out = in_repo(name, line, "secrets")
    assert code == 1 and "FOUND" in out and line not in out, (name, line, out)
for name, line in CLEAN:
    assert in_repo(name, line, "secrets") == (0, "secrets: none found\n"), (name, line, in_repo(name, line, "secrets"))

with tempfile.TemporaryDirectory() as d:   # tracked files, removed checks, unpushed commits
    git(d, "init", "-q")
    write(d, "a.js", "requireAdmin(user)\nrun()")
    git(d, "add", "."), git(d, "commit", "-qm", "1")
    assert run(d, "risky")[1] == "risky: no\n"
    write(d, "a.js", "run()")
    assert "login (serious): a.js" in run(d, "risky")[1], "a removed access check must be seen"
    write(d, "k.js", SECRET[0][1])
    git(d, "add", "."), git(d, "commit", "-qm", "2")
    os.remove(os.path.join(d, "k.js"))
    git(d, "add", "."), git(d, "commit", "-qm", "3")
    code, out = run(d, "secrets")
    assert code == 1 and "k.js:1: Stripe key (unpushed commit)" in out, out
with tempfile.TemporaryDirectory() as d:
    code, out = run(d, "secrets")
    assert code == 1 and "nothing was checked" in out, "outside git must not look clean"

_, listed = run(".", "rules")
topics = {t for t, _, _ in g.PATH_RULES + g.TEXT_RULES}
assert topics == set(listed.split()[1:]), (topics, listed)
assert run(".", "rules", "login")[1].count("## ") == 1 and run(".", "rules", "nope")[0] == 1
with open(g.SECURITY_MD) as f:
    assert len(f.read().splitlines()) <= 80
plan = g.extract("# T\n## Goal\ng\n## Security\nTopics: login\n## Changes\n- a\n")
assert plan["Security"] == ["Topics: login"]
print(f"ok: {len(RISKY)} risky, {len(SAFE)} safe, {len(SECRET)} secret, {len(CLEAN)} clean samples")
