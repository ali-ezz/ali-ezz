#!/usr/bin/env bash
# Put the two GIFs, and nothing else, on the output branch as one fresh commit.
#   art/publish.sh <directory with the GIFs> <git remote URL>
set -euo pipefail
src=$(cd "$1" && pwd)
remote=$2
branch=readme-art-output
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cp "$src/study-room-night.gif" "$src/study-room-day.gif" "$work/"
cd "$work"
git init --quiet --initial-branch="$branch"
git add study-room-night.gif study-room-day.gif
git -c user.name="github-actions[bot]" \
    -c user.email="41898282+github-actions[bot]@users.noreply.github.com" \
    -c commit.gpgsign=false \
    commit --quiet -m "Redraw the study room"
git push --quiet --force "$remote" "HEAD:refs/heads/$branch"
