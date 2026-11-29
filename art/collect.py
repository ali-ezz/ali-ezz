"""Collect the numbers and names for the picture into art/data.json.

    GH_TOKEN=... python art/collect.py

Reads only public data of the owner: GitHub's API and a shallow clone of each
repository (forks and the profile repository itself are skipped). Nothing in a
cloned repository is ever run. Needs git and scc on PATH.
"""
import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
import tempfile
import tomllib
import urllib.request
from pathlib import Path

ART = Path(__file__).resolve().parent
API = "https://api.github.com"
# not languages here: a file format, tiny build files, build/config files
NOT_LANGUAGES = {"Jupyter Notebook", "Just", "Mako", "Dockerfile", "Makefile"}
# directories that hold other people's code or build output
VENDOR = ["node_modules", "vendor", "vendors", "third_party", "third-party", "bower_components",
          "dist", "build", "out", "target", ".next", ".nuxt", "coverage", "venv", ".venv", "env",
          "site-packages", "__pycache__", "migrations", ".git"]
# what scc may count: programming languages, markup and styles, build files.
# Data, docs, lock files and notebooks are simply not in the list.
CODE = {"Assembly", "BASH", "Batch", "C", "C Header", "C#", "C++", "C++ Header", "CMake", "CSS",
        "Dart", "Dockerfile", "Go", "HTML", "Java", "JavaScript", "JSX", "Kotlin", "LESS", "Lua",
        "Makefile", "Objective C", "Objective C++", "PHP", "Powershell", "Python", "R", "Ruby", "Rust", "Sass",
        "Scala", "Shell", "SQL", "Svelte", "Swift", "TypeScript", "TypeScript Typings", "TSX",
        "Vue", "Zsh", "Cython", "Julia", "MATLAB", "Solidity", "Zig"}


def request(url, token, body=None):
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body else None, headers={
        "Authorization": "Bearer " + token, "Accept": "application/vnd.github+json",
        "User-Agent": "readme-art"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def graphql(token, query, **variables):
    res = request(API + "/graphql", token, {"query": query, "variables": variables})
    if res.get("errors"):
        sys.exit("GraphQL error: " + "; ".join(e.get("message", "?") for e in res["errors"]))
    return res["data"]


def totals(login, token):
    """All-time contributions and commits, one contributionsCollection per year."""
    years = graphql(token, "query($l:String!){user(login:$l){contributionsCollection{contributionYears}}}",
                    l=login)["user"]["contributionsCollection"]["contributionYears"]
    q = ("query($l:String!,$a:DateTime!,$b:DateTime!){user(login:$l){contributionsCollection(from:$a,to:$b){"
         "totalCommitContributions contributionCalendar{totalContributions}}}}")
    contributions = commits = 0
    for y in years:
        c = graphql(token, q, l=login, a="%d-01-01T00:00:00Z" % y,
                    b="%d-12-31T23:59:59Z" % y)["user"]["contributionsCollection"]
        contributions += c["contributionCalendar"]["totalContributions"]
        commits += c["totalCommitContributions"]
    return contributions, commits


def repositories(login, token):
    out, page = [], 1
    while True:
        batch = request("%s/users/%s/repos?type=owner&per_page=100&page=%d" % (API, login, page), token)
        out += batch
        if len(batch) < 100:
            break
        page += 1
    return sorted((r for r in out if not r["fork"] and not r["private"]
                   and r["name"].lower() != login.lower()), key=lambda r: r["name"].lower())


def languages(login, repos, token):
    total = {}
    for r in repos:
        for k, v in request("%s/repos/%s/%s/languages" % (API, login, r["name"]), token).items():
            total[k] = total.get(k, 0) + v
    ranked = sorted((k for k in total if k not in NOT_LANGUAGES), key=lambda k: (-total[k], k))
    return ranked[:9]


def clone(repo, dest):
    env = dict(os.environ, GIT_LFS_SKIP_SMUDGE="1", GIT_TERMINAL_PROMPT="0")
    subprocess.run(["git", "-c", "core.symlinks=false", "clone", "--quiet", "--depth", "1",
                    repo["clone_url"], str(dest)], check=True, env=env)


def count_lines(path):
    res = subprocess.run(["scc", "--format", "json", "--no-gen", "--no-min", "--no-cocomo",
                          "--exclude-dir", ",".join(VENDOR), str(path)],
                         check=True, capture_output=True, text=True)
    return {row["Name"]: row["Code"] for row in json.loads(res.stdout) if row["Name"] in CODE}


def _norm(name):
    return name.strip().lower().replace("_", "-")


def _requirement(line):
    m = re.match(r"\s*([A-Za-z0-9][A-Za-z0-9._-]*)", line)
    return _norm(m.group(1)) if m else None


def dependencies(path):
    """({python packages}, {npm packages}, has Docker files) of one clone."""
    py, npm, docker = set(), set(), False
    for root, dirs, files in os.walk(path):
        dirs[:] = [d for d in dirs if d not in VENDOR]
        for f in files:
            p = Path(root) / f
            low = f.lower()
            if p.is_symlink() or p.stat().st_size > 1_000_000:
                continue
            if low == "dockerfile" or low.startswith("dockerfile.") or \
                    re.fullmatch(r"(docker-)?compose[\w.-]*\.ya?ml", low):
                docker = True
            elif re.fullmatch(r"requirements[\w.-]*\.txt", low):
                text = p.read_text(encoding="utf-8", errors="ignore").replace("\x00", "")
                py.update(filter(None, (_requirement(l) for l in text.splitlines())))
            elif low == "pyproject.toml":
                try:
                    t = tomllib.loads(p.read_text(encoding="utf-8"))
                except (ValueError, UnicodeDecodeError):
                    continue
                pr = t.get("project", {})
                deps = list(pr.get("dependencies", []))
                for group in pr.get("optional-dependencies", {}).values():
                    deps += group
                py.update(filter(None, map(_requirement, deps)))
                py.update(map(_norm, t.get("tool", {}).get("poetry", {}).get("dependencies", {})))
            elif low == "package.json":
                try:
                    j = json.loads(p.read_text(encoding="utf-8"))
                    for k in ("dependencies", "devDependencies"):
                        npm.update(j.get(k, {}))
                except (ValueError, AttributeError, UnicodeDecodeError):
                    continue
    return py, npm, docker


def match_skills(rules, py, npm, docker, topics):
    found = [r["name"] for r in rules["keep"]
             if py & {_norm(x) for x in r.get("py", [])} or npm & set(r.get("npm", []))
             or topics & set(r.get("topics", [])) or (docker and r.get("docker_files"))]
    return found[:rules["max_books"]]


def quote_of(day, path=ART / "quotes.txt"):
    quotes = [l.split("|") for l in path.read_text(encoding="utf-8").splitlines()
              if l.strip() and not l.startswith("#")]
    text, author = quotes[day.toordinal() % len(quotes)][:2]
    return {"text": text.strip(), "author": author.strip()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--login", default=os.environ.get("GITHUB_REPOSITORY_OWNER") or "ali-ezz")
    ap.add_argument("--out", default=str(ART / "data.json"))
    ap.add_argument("--verbose", action="store_true", help="print lines of code per repository")
    a = ap.parse_args()
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not token:
        sys.exit("Set GH_TOKEN or GITHUB_TOKEN.")
    rules = json.loads((ART / "skills.json").read_text(encoding="utf-8"))
    contributions, commits = totals(a.login, token)
    repos = repositories(a.login, token)
    langs = languages(a.login, repos, token)
    py, npm, docker, topics = set(), set(), False, set()
    per_language, per_repo = {}, {}
    with tempfile.TemporaryDirectory() as tmp:
        for r in repos:
            topics.update(r.get("topics") or [])
            if not r["size"]:
                continue
            dest = Path(tmp) / r["name"]
            clone(r, dest)
            lines = count_lines(dest)
            per_repo[r["name"]] = sum(lines.values())
            for k, v in lines.items():
                per_language[k] = per_language.get(k, 0) + v
            p, n, d = dependencies(dest)
            py |= p
            npm |= n
            docker = docker or d
    today = dt.datetime.now(dt.timezone.utc).date()
    data = {"date": today.isoformat(), "contributions": contributions, "commits": commits,
            "loc": sum(per_language.values()), "languages": langs,
            "skills": match_skills(rules, py, npm, docker, topics), "quote": quote_of(today)}
    # a broken collection must fail the run, never repaint the picture with it
    if not (contributions and commits and data["loc"] and len(langs) >= 5 and len(data["skills"]) >= 10):
        sys.exit("Collected data looks wrong, keeping the old picture: " + json.dumps(data))
    Path(a.out).write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(data))
    print("repositories:", len(repos), "| lines by language:",
          json.dumps(dict(sorted(per_language.items(), key=lambda kv: -kv[1]))))
    if a.verbose:
        for k, v in sorted(per_repo.items(), key=lambda kv: -kv[1]):
            print("  %8d  %s" % (v, k))


if __name__ == "__main__":
    main()
