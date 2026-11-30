"""Collect the numbers and names for the picture into art/data.json.

    GH_TOKEN=... [GH_STATS_TOKEN=...] [GITLAB_TOKEN=...] python art/collect.py

Counts the owner's own work only. GH_TOKEN reads public GitHub data. Two more
sources are optional and are skipped with a warning when missing or failing:
GH_STATS_TOKEN (private and organization repositories; several tokens may be
separated by spaces or new lines) and GITLAB_TOKEN (gitlab.com).

Only totals leave this script. The log of a public repository is public, so it
never prints repository names, e-mail addresses, tokens or git's own messages.
Nothing in a cloned repository is ever run or checked out. Needs git and scc.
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
# Data, docs and lock files are simply not in the list (notebooks: see sources.py).
CODE = {"Assembly", "BASH", "Batch", "C", "C Header", "C#", "C++", "C++ Header", "CMake", "CSS",
        "Dart", "Dockerfile", "Go", "HTML", "Java", "JavaScript", "JSX", "Kotlin", "LESS", "Lua",
        "Makefile", "Objective C", "Objective C++", "PHP", "Powershell", "Python", "R", "Ruby", "Rust", "Sass",
        "Scala", "Shell", "SQL", "Svelte", "Swift", "TypeScript", "TypeScript Typings", "TSX",
        "Vue", "Zsh", "Cython", "Julia", "MATLAB", "Solidity", "Zig"}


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
    import sources
    ap = argparse.ArgumentParser()
    ap.add_argument("--login", default=os.environ.get("GITHUB_REPOSITORY_OWNER") or "ali-ezz")
    ap.add_argument("--out", default=str(ART / "data.json"))
    ap.add_argument("--report", help="local runs only: write per-repository details to this file")
    a = ap.parse_args()
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not token:
        sys.exit("Set GH_TOKEN or GITHUB_TOKEN.")
    if a.report and (os.environ.get("GITHUB_ACTIONS") or Path(a.report).resolve().is_relative_to(ART.parent)):
        sys.exit("--report names repositories: local runs only, and outside this repository.")
    rules = json.loads((ART / "skills.json").read_text(encoding="utf-8"))
    got = sources.gather(a.login, token, rules)
    today = dt.datetime.now(dt.timezone.utc).date()
    data = {"date": today.isoformat(), "contributions": got["contributions"], "commits": got["commits"],
            "loc": got["loc"], "languages": got["languages"], "skills": got["skills"],
            "quote": quote_of(today)}
    # a broken collection must not repaint the picture: the old one stays
    if not (data["contributions"] and data["commits"] and data["loc"]
            and len(data["languages"]) >= 5 and len(data["skills"]) >= 10):
        sys.exit("Collected data looks wrong, keeping the old picture: " + json.dumps(data))
    Path(a.out).write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(data))
    print("lines by language:", json.dumps(got["lines"]))
    print("sources:", json.dumps(got["summary"]))
    if a.report:
        Path(a.report).write_text(json.dumps(got["report"], indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    sys.modules.setdefault("collect", sys.modules[__name__])
    main()
