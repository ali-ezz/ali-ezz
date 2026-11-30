"""Where the numbers come from: GitHub, and optionally private GitHub and GitLab.

1. Find the repositories of each source.
2. Fetch every repository's commit list only (no files) and pick out the owner's.
3. For repositories with owner commits, blame the files the owner touched and
   keep the lines that are still theirs.

Counting rules:
- A file counts scc's code lines times the owner's share of its non-blank lines.
  In notebooks only the lines of code cells count (no blank or comment lines).
- A commit that adds more than IMPORT_LINES lines or IMPORT_FILES files of code
  at once brings in existing code; its lines are not counted.
- A line is counted once: mirrored repositories have the same (commit, file,
  line), and an identical file seen twice is skipped.
- Commits are the owner's commits on every branch; the same author time and
  message is one commit (mirrors, rebases, cherry-picks). GitHub's own count is
  used when it is higher; GitLab adds the commits that GitHub does not have.
  Contributions are GitHub's calendar, plus the commits beyond GitHub's count,
  plus merge requests and issues opened and approvals on GitLab.
- Skills come only from repositories where the owner made at least SKILL_SHARE
  of the non-merge commits of the default branch, or SKILL_COMMITS of them.
"""
import base64
import collections
import hashlib
import json
import os
import re
import subprocess
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import collect

GITHUB = "https://api.github.com"
GITLAB = "https://gitlab.com/api/v4"
SKILL_SHARE, SKILL_COMMITS = 0.20, 20
MAX_FILE = 2_000_000            # larger files are data or build output
IMPORT_LINES, IMPORT_FILES = 200_000, 2000
CODE_FILE = re.compile(r"\.(jsx?|mjs|cjs|tsx?|py|html?|css|less|s[ac]ss|vue|svelte|java|kt|swift|dart|go|rs|rb|php|"
                       r"c|h|cc|cpp|hpp|cs|m|mm|sh|lua|scala|sql)$", re.I)
BUDGET = int(os.environ.get("COLLECT_MINUTES") or 22) * 60
# names the owner commits under (already public); e-mail addresses are looked up
# while running and are never stored or printed
NAMES = {"ali-ezz", "ali ezz", "aliezz", "ali alyan", "ali ezz alyan"}
OWN_REPO_NAMES = {"ali"}        # too common to trust outside the owner's own repositories
LANGUAGE_OF = {"Notebook code": "Python", "C Header": "C", "C++ Header": "C++", "TypeScript Typings": "TypeScript",
               "TSX": "TypeScript", "JSX": "JavaScript", "BASH": "Shell", "Zsh": "Shell",
               "Sass": "SCSS", "LESS": "Less", "Objective C": "Objective-C",
               "Objective C++": "Objective-C++", "Powershell": "PowerShell", "Batch": "Batchfile"}


def warn(text):
    prefix = "::warning::" if os.environ.get("GITHUB_ACTIONS") else "warning: "
    print(prefix + text, flush=True)


def why(error):
    """A failure in words that cannot contain a name, address or token."""
    if isinstance(error, urllib.error.HTTPError):
        return "HTTP %d" % error.code
    if isinstance(error, subprocess.CalledProcessError):
        text = (error.stderr or b"").decode("utf-8", "replace").lower() if isinstance(error.stderr, bytes) else ""
        code = re.search(r"returned error: (\d{3})|http (\d{3})", text)
        if code:
            return "git HTTP %s" % (code.group(1) or code.group(2))
        for sign, words in (("authentication failed", "git sign-in refused"),
                            ("not allowed to download", "git download not allowed"),
                            ("repository not found", "git repository not found"),
                            ("rate limit", "git rate limit"), ("could not resolve", "network"),
                            ("early eof", "connection cut"), ("rpc failed", "connection cut")):
            if sign in text:
                return words
        return "git exit %d" % error.returncode
    return type(error).__name__


def request(url, token, body=None, headers=False):
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body else None, headers={
        "Authorization": "Bearer " + token, "Accept": "application/json", "User-Agent": "readme-art"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                res = json.load(r)
                return (res, r.headers) if headers else res
        except urllib.error.HTTPError as e:
            if e.code < 500 and e.code != 429 or attempt == 2:
                raise
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            if attempt == 2:
                raise
        time.sleep(3 * (attempt + 1))


def pages(url, token, limit=200):
    sep = "&" if "?" in url else "?"
    for page in range(1, limit + 1):
        batch = request("%s%sper_page=100&page=%d" % (url, sep, page), token)
        yield from batch
        if len(batch) < 100:
            return


def graphql(token, query, **variables):
    res = request(GITHUB + "/graphql", token, {"query": query, "variables": variables})
    if res.get("errors"):
        raise RuntimeError("GraphQL error")
    return res["data"]


# ---------------------------------------------------------------- GitHub

def github_totals(login, token):
    """All-time (contributions, commits, repositories committed to)."""
    years = graphql(token, "query($l:String!){user(login:$l){contributionsCollection{contributionYears}}}",
                    l=login)["user"]["contributionsCollection"]["contributionYears"]
    q = ("query($l:String!,$a:DateTime!,$b:DateTime!){user(login:$l){contributionsCollection(from:$a,to:$b){"
         "totalCommitContributions contributionCalendar{totalContributions} "
         "commitContributionsByRepository(maxRepositories:100){repository{nameWithOwner}}}}}")
    contributions = commits = 0
    names = set()
    for y in years:
        c = graphql(token, q, l=login, a="%d-01-01T00:00:00Z" % y,
                    b="%d-12-31T23:59:59Z" % y)["user"]["contributionsCollection"]
        contributions += c["contributionCalendar"]["totalContributions"]
        commits += c["totalCommitContributions"]
        names.update(r["repository"]["nameWithOwner"] for r in c["commitContributionsByRepository"] if r["repository"])
    return contributions, commits, names


def contributed_to(login, token):
    q = ("query($l:String!,$c:String){user(login:$l){repositoriesContributedTo(first:100,after:$c,"
         "includeUserRepositories:true,contributionTypes:[COMMIT,PULL_REQUEST]){"
         "pageInfo{hasNextPage endCursor} nodes{nameWithOwner}}}}")
    cursor, names = None, set()
    while True:
        r = graphql(token, q, l=login, c=cursor)["user"]["repositoriesContributedTo"]
        names.update(n["nameWithOwner"] for n in r["nodes"] if n)
        if not r["pageInfo"]["hasNextPage"]:
            return names
        cursor = r["pageInfo"]["endCursor"]


def github_repo(login, r, token):
    owner = r["owner"]["login"].lower()
    return {"host": "github", "name": r["full_name"], "url": r["clone_url"], "token": token,
            "user": "x-access-token", "private": r["private"], "mine": owner == login.lower(),
            "topics": r.get("topics") or [], "empty": not r.get("size"),
            "profile": r["full_name"].lower() == ("%s/%s" % (login, login)).lower()}


def github_source(login, public_token, stats_tokens):
    """(contributions, commits, repositories, e-mail addresses). Public data must
    work; a failing stats token is skipped."""
    repos, emails, names = {}, set(), set()
    contributions, commits, found = github_totals(login, public_token)
    names |= found
    for r in pages("%s/users/%s/repos?type=owner" % (GITHUB, login), public_token):
        repos[r["full_name"].lower()] = github_repo(login, r, public_token)
    try:
        names |= contributed_to(login, public_token)
    except Exception as e:
        warn("GitHub: list of repositories contributed to is unavailable (%s)" % why(e))
    working = []
    for number, token in enumerate(stats_tokens, 1):
        try:
            if request(GITHUB + "/user", token)["login"].lower() != login.lower():
                warn("GH_STATS_TOKEN %d belongs to another account, skipped" % number)
                continue
            listed = list(pages(GITHUB + "/user/repos?affiliation=owner,collaborator,organization_member", token))
        except Exception as e:
            warn("GH_STATS_TOKEN %d failed (%s), skipped" % (number, why(e)))
            continue
        working.append(token)
        for r in listed:
            key = r["full_name"].lower()
            if key not in repos or r["private"]:
                repos[key] = github_repo(login, r, token)
        try:
            c, k, found = github_totals(login, token)
            contributions, commits = max(contributions, c), max(commits, k)
            names |= found | contributed_to(login, token)
        except Exception as e:
            warn("GH_STATS_TOKEN %d: private contribution counts unavailable (%s)" % (number, why(e)))
        try:
            emails.update(x["email"] for x in request(GITHUB + "/user/emails", token))
        except Exception:
            pass                # needs an extra permission; commits give the addresses too
    for name in sorted(names):
        if name.lower() in repos:
            continue
        for token in working + [public_token]:
            try:
                repos[name.lower()] = github_repo(login, request("%s/repos/%s" % (GITHUB, name), token), token)
                break
            except Exception:
                continue

    def authored(repo):
        try:
            batch = request("%s/repos/%s/commits?author=%s&per_page=100" % (GITHUB, repo["name"], login),
                            repo["token"])
            return {c["commit"]["author"]["email"] for c in batch}
        except Exception:
            return set()

    with ThreadPoolExecutor(8) as pool:
        for found in pool.map(authored, [r for r in repos.values() if not r["empty"]]):
            emails |= found
    return contributions, commits, list(repos.values()), emails, len(working)


# ---------------------------------------------------------------- GitLab

def gitlab_source(token):
    """(repositories, e-mail addresses, merge request / issue / approval count)."""
    me = request(GITLAB + "/user", token)
    emails = {me.get(k) for k in ("email", "commit_email", "public_email")}
    try:
        emails.update(x["email"] for x in pages(GITLAB + "/user/emails", token))
    except Exception:
        pass
    projects = {p["id"]: p for p in pages(GITLAB + "/projects?membership=true&order_by=id&sort=asc", token)}
    other, work = set(), 0
    try:
        for p in pages("%s/users/%d/contributed_projects?order_by=id" % (GITLAB, me["id"]), token):
            projects.setdefault(p["id"], p)
        for e in pages("%s/users/%d/events" % (GITLAB, me["id"]), token, limit=500):
            if e.get("project_id"):
                other.add(e["project_id"])
            action, kind = e.get("action_name"), e.get("target_type")
            work += action == "approved" or action == "opened" and kind in ("MergeRequest", "Issue", "WorkItem")
    except Exception as e:
        warn("GitLab: activity list is incomplete (%s)" % why(e))
    for i in sorted(other - set(projects)):
        try:
            projects[i] = request("%s/projects/%d" % (GITLAB, i), token)
        except Exception:
            continue
    repos = [{"host": "gitlab", "name": p["path_with_namespace"], "url": p["http_url_to_repo"], "token": token,
              "user": "oauth2", "private": p.get("visibility") != "public",
              "mine": (p.get("namespace") or {}).get("path", "").lower() == me["username"].lower(),
              "topics": p.get("topics") or [], "empty": bool(p.get("empty_repo")), "profile": False}
             for _, p in sorted(projects.items())]
    return repos, {e for e in emails if e}, work


# ---------------------------------------------------------------- git

class Repo:
    def __init__(self, info, root, deadline):
        self.info, self.deadline = info, deadline
        self.dir = root / hashlib.sha256((info["host"] + info["name"]).encode()).hexdigest()[:20]
        # the token travels in the environment, never in a URL or on a command line
        basic = base64.b64encode(("%s:%s" % (info["user"], info["token"])).encode()).decode()
        host = urllib.parse.urlsplit(info["url"])
        self.env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GIT_LFS_SKIP_SMUDGE="1",
                        GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_COUNT="2",
                        GIT_CONFIG_KEY_0="http.%s://%s/.extraheader" % (host.scheme, host.netloc),
                        GIT_CONFIG_VALUE_0="Authorization: Basic " + basic,
                        GIT_CONFIG_KEY_1="core.quotepath", GIT_CONFIG_VALUE_1="false")

    def git(self, *args, cwd=None, feed=None, env=None):
        left = self.deadline - time.monotonic()
        if left <= 0:
            raise TimeoutError
        return subprocess.run(["git", *args], cwd=cwd or self.dir, input=feed, check=True,
                              capture_output=True, env=dict(self.env, **(env or {})),
                              timeout=min(left, 900)).stdout

    def clone(self, dest, filter_, *options):
        for attempt in range(4):
            try:
                self.git("clone", "--quiet", "--bare", "--no-tags", "--filter=" + filter_, *options,
                         self.info["url"], str(dest), cwd=dest.parent)
                return
            except subprocess.CalledProcessError as e:
                # busy or rate limited servers: wait and try again
                again = re.search(r"HTTP (429|5\d\d)|rate limit|connection cut|network", why(e))
                if not again or attempt == 3:
                    raise
                time.sleep(min(20 * (attempt + 1), max(0, self.deadline - time.monotonic())))

    def commits(self):
        """[(sha, is merge, e-mail, name, (time, message), on the default branch)] of all branches."""
        self.clone(self.dir, "tree:0")
        if not self.git("for-each-ref", "--count=1", "refs/heads"):
            return []
        try:
            default = set(self.git("rev-list", "HEAD").decode().split())
        except subprocess.CalledProcessError:
            default = set()
        out = self.git("log", "--branches", "--no-mailmap", "--format=%H%x00%P%x00%ae%x00%an%x00%at%x00%s")
        rows = []
        for line in out.decode("utf-8", "replace").split("\n"):
            if line:
                sha, parents, email, name, when, subject = line.split("\0", 5)
                rows.append((sha, " " in parents, email, name, (when, subject), sha in default))
        return rows


def is_owner(email, name, emails, mine, login):
    email, name = email.strip().lower(), name.strip().lower()
    return (email in emails or name in NAMES or mine and name in OWN_REPO_NAMES
            or re.fullmatch(r"(\d+[+-])?%s@users\.noreply\.(github|gitlab)\.com" % re.escape(login), email) is not None)


def notebook_lines(text):
    """Line numbers that hold code in the code cells of a notebook."""
    found, kind, inside = set(), None, False
    for number, line in enumerate(text.split(b"\n"), 1):
        line = line.decode("utf-8", "replace").strip()
        cell = re.match(r'"cell_type":\s*"(\w+)"', line)
        if cell:
            kind, inside = cell.group(1), False
        elif re.match(r'"source":\s*\[$', line):
            inside = True
        elif inside and line.startswith("]"):
            inside = False
        elif inside and kind == "code":
            try:
                source = json.loads(line.rstrip(",")).strip()
            except (ValueError, AttributeError):
                continue
            if source and not source.startswith("#"):
                found.add(number)
    return found


def one_line_notebook(text):
    """Number of code lines of a notebook saved as a single line, otherwise 0."""
    if text.strip().count(b"\n"):
        return 0
    try:
        cells = json.loads(text)["cells"]
        source = ["".join(c["source"]) for c in cells if c["cell_type"] == "code"]
    except (ValueError, KeyError, TypeError):
        return 0
    return sum(bool(l.strip()) and not l.strip().startswith("#") for s in source for l in s.split("\n"))


def blame(repo, path, owner_shas, only=None):
    """({(commit, original file, line)} still the owner's, non-blank lines)."""
    out = repo.git("blame", "--line-porcelain", "--no-textconv", "HEAD", "--", path)
    mine, total, head, origin = set(), 0, None, path
    for line in out.split(b"\n"):
        if line.startswith(b"\t"):
            if line.strip() and (only is None or head[2] in only):
                total += 1
                if head[0] in owner_shas:
                    mine.add((head[0], origin, head[1]))
        elif re.match(rb"[0-9a-f]{40,64} \d+ \d+", line):
            sha, number, final = line.split()[:3]
            head = (sha.decode(), int(number), int(final))
        elif line.startswith(b"filename "):
            origin = line[9:].decode("utf-8", "replace")
    return mine, total


def vendored(path):
    return any(part in collect.VENDOR for part in path.split("/")[:-1])


def scc(folder):
    res = subprocess.run(["scc", "--format", "json", "--by-file", "--no-gen", "--no-min", "--no-cocomo",
                          str(folder)], check=True, capture_output=True, text=True, timeout=600)
    return [(f["Location"], row["Name"], f["Code"]) for row in json.loads(res.stdout) or []
            if row["Name"] in collect.CODE for f in row.get("Files") or []]


def imports(repo, owner_shas):
    """The owner's commits that bring in a whole existing code base."""
    out = repo.git("log", "--stdin", "--no-walk", "--numstat", "-M100%", "--format=%x01%H",
                   feed="".join(s + "\n" for s in sorted(owner_shas)).encode())
    size = collections.defaultdict(lambda: [0, 0])
    sha = None
    for line in out.decode("utf-8", "replace").split("\n"):
        if line.startswith("\x01"):
            sha = line[1:]
        elif line.count("\t") == 2:
            added, _, path = line.split("\t")
            if added.isdigit() and int(added) and CODE_FILE.search(path) and not vendored(path):
                size[sha][0] += int(added)
                size[sha][1] += 1
    return {sha for sha, (added, number) in size.items() if added > IMPORT_LINES or number > IMPORT_FILES}


def examine(repo, owner_shas, skills_wanted, root):
    """The owner's surviving code in one repository, and its dependencies."""
    full = Path(str(repo.dir) + "-full")
    repo.clone(full, "blob:limit=%d" % MAX_FILE, "--single-branch")
    repo.dir = full
    bulk = imports(repo, owner_shas)
    owner_shas = owner_shas - bulk
    files = {}                          # path -> blob id, regular files only
    for entry in repo.git("ls-tree", "-r", "-z", "HEAD").split(b"\0"):
        if entry:
            meta, path = entry.split(b"\t", 1)
            mode, kind, oid = meta.split()
            if kind == b"blob" and mode.startswith(b"100"):
                files[path.decode("utf-8", "surrogateescape")] = oid.decode()
    touched = set()
    log = repo.git("log", "--reverse", "--no-merges", "--no-mailmap", "--name-status", "-M100%",
                   "--format=%x01%H", "HEAD").decode("utf-8", "surrogateescape")
    mine = False
    for line in log.split("\n"):
        if line.startswith("\x01"):
            mine = line[1:] in owner_shas
        elif "\t" in line:
            status, *paths = line.split("\t")
            if mine or status.startswith("R") and paths[0] in touched:
                touched.add(paths[-1])

    # no lazy fetch here: a file that was not downloaded is over the size limit
    ids = sorted(set(files.values()))
    present = set()
    if ids:
        out = repo.git("cat-file", "--batch-check", feed="".join(i + "\n" for i in ids).encode(),
                       env={"GIT_NO_LAZY_FETCH": "1"})
        present = {f[0] for f in (l.split() for l in out.decode().split("\n")) if len(f) == 3
                   and int(f[2]) <= MAX_FILE}

    def read(oid):
        return repo.git("cat-file", "blob", oid)

    found, deps = [], (set(), set(), False)
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        wanted = sorted(p for p in touched if p in files and files[p] in present and not vendored(p))
        where = {}
        for i, path in enumerate(wanted):
            dest = Path(tmp) / "code" / str(i) / path.rsplit("/", 1)[-1]
            dest.parent.mkdir(parents=True)
            dest.write_bytes(read(files[path]))
            where[str(dest)] = path
        counted = [(where[p], lang, code) for p, lang, code in scc(Path(tmp) / "code") if code] if wanted else []
        # notebooks are read whatever their size: their outputs make them large
        for path in sorted(p for p in touched if p.endswith(".ipynb") and p in files and not vendored(p)):
            text = read(files[path])
            only = notebook_lines(text)
            whole = 0 if only else one_line_notebook(text)
            if whole:                   # the one line stands for all its code
                mine, _ = blame(repo, path, owner_shas)
                if mine:
                    sha, origin, _ = next(iter(mine))
                    mine = {(sha, origin, i) for i in range(whole)}
                    found.append((files[path], "Notebook code", whole, mine, whole))
            elif only:
                mine, total = blame(repo, path, owner_shas, only)
                if mine:
                    found.append((files[path], "Notebook code", total, mine, total))
        with ThreadPoolExecutor(4) as pool:
            blamed = pool.map(lambda c: blame(repo, c[0], owner_shas), counted)
            for (path, lang, code), (mine, total) in zip(counted, blamed):
                if mine:
                    found.append((files[path], lang, code, mine, total))
        if skills_wanted:
            for path, oid in files.items():
                base = path.rsplit("/", 1)[-1].lower()
                if oid in present and not vendored(path) and re.fullmatch(
                        r"requirements[\w.-]*\.txt|pyproject\.toml|package\.json|dockerfile(\..*)?|"
                        r"(docker-)?compose[\w.-]*\.ya?ml", base):
                    dest = Path(tmp) / "deps" / path
                    if ".." in path.split("/"):
                        continue
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    dest.write_bytes(read(oid))
            deps = collect.dependencies(Path(tmp) / "deps")
    return found, deps, len(bulk)


# ---------------------------------------------------------------- everything

def collect_repos(repos, emails, login, deadline, root):
    """Phase 2 and 3. Returns one record per repository, in the given order."""
    def history(info):
        repo = Repo(info, root, deadline)
        try:
            return {"info": info, "repo": repo, "rows": [] if info["empty"] else repo.commits()}
        except Exception as e:
            return {"info": info, "repo": repo, "rows": [], "failed": why(e)}

    with ThreadPoolExecutor(8) as pool:
        records = list(pool.map(history, repos))

    def code(rec):
        rows = rec["rows"]
        mine = [r for r in rows if is_owner(r[2], r[3], emails, rec["info"]["mine"], login)]
        rec["keys"] = {r[4] for r in mine}
        rec["owner"] = {r[0] for r in mine if r[5]}
        plain = [r[0] for r in rows if r[5] and not r[1]]
        own = sum(s in rec["owner"] for s in plain)
        rec["share"] = own / len(plain) if plain else 0.0
        rec["skills"] = bool(own) and (rec["share"] >= SKILL_SHARE or own >= SKILL_COMMITS)
        rec["found"], rec["deps"], rec["imports"] = [], (set(), set(), False), 0
        if rec["owner"]:
            try:
                rec["found"], rec["deps"], rec["imports"] = examine(
                    rec["repo"], rec["owner"], rec["skills"], root)
            except Exception as e:
                rec["failed"] = why(e)
        return rec

    with ThreadPoolExecutor(4) as pool:
        return list(pool.map(code, records))


def gather(login, public_token, rules):
    deadline = time.monotonic() + BUDGET
    stats = (os.environ.get("GH_STATS_TOKEN") or "").replace(",", " ").split()
    if not stats:
        warn("The README_STATS secret (GH_STATS_TOKEN) is not set: private and organization repositories are not counted")
    contributions, commits, repos, emails, tokens = github_source(login, public_token, stats)
    gitlab_token = (os.environ.get("GITLAB_TOKEN") or "").strip()
    work, gitlab_ok = 0, False
    if not gitlab_token:
        warn("GITLAB_TOKEN is not set: GitLab is not counted")
    else:
        try:
            more, found, work = gitlab_source(gitlab_token)
            repos += more
            emails |= found
            gitlab_ok = True
        except Exception as e:
            warn("GitLab failed (%s), skipped" % why(e))
    emails = {e.strip().lower() for e in emails if e}
    # public GitHub first, so a repository mirrored elsewhere is credited there
    repos.sort(key=lambda r: (r["host"] != "github", r["private"], not r["mine"], r["name"].lower()))

    with tempfile.TemporaryDirectory() as tmp:
        records = collect_repos(repos, emails, login, deadline, Path(tmp))

    seen_lines, seen_files, lines = set(), set(), collections.defaultdict(float)
    py, npm, docker, topics = set(), set(), False, set()
    keys = {"github": set(), "gitlab": set()}
    summary = collections.defaultdict(lambda: {"repos": 0, "with_owner_commits": 0, "failed": 0})
    report = []
    for rec in records:
        info = rec["info"]
        group = info["host"] if info["host"] == "gitlab" else "github " + (
            "private" if info["private"] else "public own" if info["mine"] else "public others")
        s = summary[group]
        rec["group"] = group
        s["repos"] += 1
        s["with_owner_commits"] += bool(rec["keys"])
        s["failed"] += "failed" in rec
        keys[info["host"]] |= rec["keys"]
        added = 0.0
        for oid, lang, code, mine, total in rec["found"]:
            if oid in seen_files:
                continue
            seen_files.add(oid)
            new = mine - seen_lines
            seen_lines |= new
            share = code * len(new) / total
            lines[lang] += share
            added += share
        qualifies = rec["skills"]
        if qualifies:
            p, n, d = rec["deps"]
            py |= p
            npm |= n
            docker = docker or d
            topics.update(info["topics"])
        report.append({"repo": info["name"], "group": group, "lines": round(added), "share": round(rec["share"], 3),
                       "owner_commits": len(rec["keys"]), "imports": rec["imports"], "failed": rec.get("failed"),
                       "topics": info["topics"] if qualifies else [],
                       "py": sorted(rec["deps"][0]), "npm": sorted(rec["deps"][1])})

    for group, s in sorted(summary.items()):
        if s["failed"]:
            reasons = collections.Counter(r["failed"] for r in records if "failed" in r and r["group"] == group)
            warn("%s: %d of %d repositories could not be read (%s)" % (
                group, s["failed"], s["repos"], ", ".join("%s: %d" % x for x in reasons.most_common())))
    own = summary.get("github public own", {"repos": 0, "failed": 0})
    if own["failed"] * 4 > own["repos"]:
        raise SystemExit("Too many public repositories failed, keeping the old picture.")

    only_gitlab = len(keys["gitlab"] - keys["github"])
    total_commits = max(commits, len(keys["github"])) + only_gitlab
    by_language = collections.Counter()
    for k, v in lines.items():
        if k not in collect.NOT_LANGUAGES:
            by_language[LANGUAGE_OF.get(k, k)] += v
    return {"contributions": contributions + total_commits - commits + work, "commits": total_commits,
            "loc": round(sum(lines.values())),
            "languages": sorted((k for k in by_language if by_language[k] >= 0.5),
                                key=lambda k: (-by_language[k], k))[:9],
            "skills": collect.match_skills(rules, py, npm, docker, topics),
            "lines": {k: round(v) for k, v in sorted(lines.items(), key=lambda kv: -kv[1])},
            "summary": {"github_stats_tokens_working": tokens, "gitlab": gitlab_ok,
                        "github_contributions": contributions, "github_commits": commits,
                        "github_commits_all_branches": len(keys["github"]), "gitlab_only_commits": only_gitlab, "gitlab_requests_issues_approvals": work,
                        "imported_codebase_commits_left_out": sum(r["imports"] for r in records),
                        "repositories": dict(sorted(summary.items()))},
            "report": report}
