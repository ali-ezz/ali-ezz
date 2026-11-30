# Study room

The animated picture on the profile, drawn by code. The workflow
`.github/workflows/readme-art.yml` redraws it every day.

| File | What it is |
|---|---|
| `collect.py` | gets the numbers and names and writes `data.json` |
| `data.json` | everything painted into the picture |
| `skills.json` | the approved skill list and how each skill is detected |
| `quotes.txt` | the approved quotes, one per day |
| `build.py` | draws `study-room-night.gif` and `study-room-day.gif` from `data.json` |
| `check_fit.py` | checks that every quote and large numbers fit |
| `publish.sh` | puts the two GIFs on the `readme-art-output` branch |
| `src/` | the picture itself |
| `font/` | Galmuri7 by Lee Minseo, SIL Open Font License 1.1 (`OFL-1.1.txt`) |

Locally (needs git and [scc](https://github.com/boyter/scc) 4.1.0):

    pip install -r art/requirements.txt
    GH_TOKEN="$(gh auth token)" python art/collect.py
    python art/build.py

### What is counted

Only the owner's own work, and only totals leave the collector (`sources.py`).

- Sources: public GitHub always. Private and organization repositories with the
  secret `GH_STATS_TOKEN`, gitlab.com with the secret `GITLAB_TOKEN`. A missing or
  failing one is skipped with a warning.
- Commits: the owner's commits on every branch; the same author time and message
  counts once (a squash merge whose branch still exists counts as one more).
  GitHub's own count is used when higher; GitLab adds what GitHub does not have.
- Contributions: GitHub's calendar, plus the commits beyond GitHub's count, plus
  merge requests and issues opened and approvals on GitLab (GitLab keeps about
  three years).
- Lines of code: lines the owner wrote that still exist on the default branch
  (`git blame`). Per file: scc's code lines times the owner's share of the
  non-blank lines. Notebooks count the lines of their code cells. Counted once
  across mirrors. No data files, documents, lock files, generated, minified or
  vendored files, or files over 2 MB. A single commit adding more than 200,000
  lines or 2,000 files of code is an imported code base and is not counted.
- Languages: ranked by those lines.
- Skills: from repositories where the owner made at least 20% of the non-merge
  commits or at least 20 of them, and only names in `skills.json`.
