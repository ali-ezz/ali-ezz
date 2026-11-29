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

Lines of code are the code lines scc counts (no blank lines or comments) in the
public repositories, forks and this repository excluded: programming languages,
markup, styles and build files; no data files, documents, lock files,
notebooks, generated or minified files, or vendored and build directories.
