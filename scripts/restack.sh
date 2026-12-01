#!/usr/bin/env bash
# Copyright (c) 2026 Mario Carabotta
# SPDX-License-Identifier: MIT
#
# After the merge step squashes issue-K's pull request into main, moves a
# branch that was built on issue-K (issue-N) onto main without conflicts.
#
#   scripts/restack.sh N K
#
# issue-N still holds issue-K's work-in-progress commits, not the one squashed
# commit on main, so a plain merge of main would see two versions of every
# line both issues changed. Instead, issue-N first takes issue-K's final
# commit (it already holds everything up to it), then records the squashed
# commit "Refs #K: ..." as merged without changing any file: its files are
# exactly issue-K's final ones. The rest of main is then merged as usual and
# issue-N is pushed. Run it before issue-K's branch is deleted. Nothing is
# forced and no pushed history is rewritten; it stops at the first problem,
# leaving issue-N as it was and the folder on the branch it started on, so it
# can simply be run again. It exits 2 when trying again later may work (for
# example a push that failed) and 3 on a real conflict, which needs a rework.

set -euo pipefail
cd "$(dirname "$0")/.."

fail() { echo "restack.sh: $*" >&2; exit 2; }
# A real conflict exits 3: it needs a person (a rework), not another try.
conflict() { echo "restack.sh: $*" >&2; exit 3; }

[ "$#" -eq 2 ] && [[ "$1" =~ ^[0-9]+$ ]] && [[ "$2" =~ ^[0-9]+$ ]] || fail "usage: scripts/restack.sh N K"
branch="issue-$1"
base="issue-$2"
[ -z "$(git status --porcelain)" ] || fail "the folder has uncommitted changes"

git fetch --quiet origin
git rev-parse --verify --quiet "refs/remotes/origin/$branch" >/dev/null || fail "origin/$branch not found"
git rev-parse --verify --quiet "refs/remotes/origin/$base" >/dev/null \
    || fail "origin/$base not found: restack before $base is deleted"

if git merge-base --is-ancestor "origin/$base" origin/main; then
    squash=""   # main holds issue-K's commits themselves (a bundle's merge): a plain merge is enough
else
    squash="$(git log origin/main --format=%H --grep="^Refs #$2[:,]" -n 1)"
    [ -n "$squash" ] || fail "no Refs #$2 commit on main yet: merge $base first"
    git diff --quiet "origin/$base" "$squash" \
        || fail "the Refs #$2 commit on main differs from $base's final files; bring $branch up to date by hand"
fi

start="$(git branch --show-current)"
before="$(git rev-parse --verify --quiet "refs/heads/$branch" || true)"
# However it ends, the folder goes back to the branch it started on; a stop puts
# issue-N back where it was (its local copy; nothing is pushed until the end).
finish() {
    code=$?
    if [ "$code" -ne 0 ]; then
        git merge --abort >/dev/null 2>&1 || true
        if [ -n "$before" ] && [ "$(git branch --show-current)" = "$branch" ]; then
            git reset --quiet --keep "$before" >/dev/null 2>&1 || true
        fi
    fi
    [ "$(git branch --show-current)" = "$start" ] || git switch --quiet "$start" || true
    exit "$code"
}
trap finish EXIT

git switch --quiet "$branch"
git merge --quiet --ff-only "origin/$branch" || fail "$branch has local commits not on GitHub; push them first"
before="$(git rev-parse HEAD)"
git merge --quiet --no-edit "origin/$base" || conflict "$branch conflicts with $base's final commit"
if [ -n "$squash" ]; then
    git merge --quiet -s ours --no-edit -m "WIP $branch: $base merged into main as ${squash:0:7}" "$squash"
fi
git merge --quiet --no-edit origin/main || conflict "$branch conflicts with the rest of main"
git push --quiet origin "$branch" || fail "couldn't push $branch; nothing on GitHub changed, so run it again"
echo "$branch now builds on main (after $base)"
