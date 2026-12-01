#!/usr/bin/env bash
# Copyright (c) 2026 Mario Carabotta
# SPDX-License-Identifier: MIT
#
# The one way /next changes the Kettle board, progress comments and pull
# requests, so a single narrow permission rule covers them (see CLAUDE.md,
# "How the work is done"). The Kettle board is shared with Kettle Video; this
# script only ever reads, moves, labels or closes cards whose issue belongs to
# this repo (Enamel), and only opens, merges or retargets this repo's pull
# requests from issue branches. The repo and the board are read from
# .claude/board.json. Draft cards, which have no issue behind them, are left
# out as well.
#
#   scripts/board.sh list                     this repo's cards: number, status, labels, title
#   scripts/board.sh add N                    put issue N on the board (no-op if there)
#   scripts/board.sh status N "Ready for dev" move issue N's card to that column
#   scripts/board.sh label N add|remove NAME  add or remove a label on issue N
#   scripts/board.sh progress N               print issue N's progress comment
#   scripts/board.sh progress N FILE          create or update it from FILE
#   scripts/board.sh close-done               close every open issue whose card is in Done,
#                                             unless a pull request for it is still open
#   scripts/board.sh prs                      open pull requests: number, branch, base, issues,
#                                             and "merge" or what it waits for
#   scripts/board.sh pr-open BASE N [M ...]   open the pull request for branch issue-N into
#                                             BASE (main or issue-K), titled like issue N, its
#                                             description "Refs #N" (and each bundled #M)
#   scripts/board.sh pr-merge P "SUBJECT"     squash-merge pull request P into main as one
#                                             commit SUBJECT, only if every card it refers
#                                             to is in Done; then retarget the ones built on it
#   scripts/board.sh pr-retarget issue-N      point the open pull requests built on issue-N
#                                             at main, once issue-N's own pull request is merged
#
# A pull request names its issues with lines "Refs #N" (never "Closes", so
# only the merge step closes issues). It is ready to merge when it goes into
# main and every card it refers to is in Done; one built on another issue's
# branch waits until that one is merged, and one whose issue is labelled
# "restack" waits until its branch has been moved onto main (scripts/restack.sh).
#
# A progress comment starts with the line <!-- kettle-progress -->; FILE must
# start with it too. There is only ever one per issue: it is edited in place.

set -euo pipefail
cd "$(dirname "$0")/.."

MARKER="<!-- kettle-progress -->"

# Values from .claude/board.json, by key path (e.g. statusOptions.Building).
board() {
    python3 -c '
import json, sys
value = json.load(open(".claude/board.json"))
for key in sys.argv[1].split("."):
    value = value.get(key) if isinstance(value, dict) else None
if value is None:
    sys.exit(1)
print(value)
' "$1"
}

REPO="$(board repo)"
OWNER="$(board owner)"
NUMBER="$(board projectNumber)"

fail() { echo "board.sh: $*" >&2; exit 2; }

issue_number() {
    [[ "$1" =~ ^[0-9]+$ ]] || fail "not an issue number: $1"
}

# Up to 1,000 cards: the board is shared, so it fills up with both repos' issues.
items_json() {
    gh project item-list "$NUMBER" --owner "$OWNER" --format json --limit 1000
}

# The card ID of issue N on the board (only cards from this repo). A card that
# was just added can be missing from the board's card list for a minute or
# more, so when the list doesn't have it, the card is looked up through the
# issue itself, which knows its cards at once.
item_id() {
    items_json | python3 -c '
import json, sys
number, repo = int(sys.argv[1]), sys.argv[2]
for item in json.load(sys.stdin)["items"]:
    content = item.get("content") or {}
    if content.get("number") == number and content.get("repository") == repo:
        print(item["id"])
        sys.exit(0)
sys.exit(1)
' "$1" "$REPO" || card_from_issue "$1" || fail "issue #$1 is not on the board"
}

# The card ID of issue N, asked of this repo's issue N: of the boards it is on,
# only the Kettle board (its number and account from .claude/board.json) counts.
card_from_issue() {
    gh api graphql -F owner="${REPO%%/*}" -F repo="${REPO#*/}" -F issue="$1" -f query='
query($owner: String!, $repo: String!, $issue: Int!) {
  repository(owner: $owner, name: $repo) {
    issue(number: $issue) {
      projectItems(first: 100) {
        nodes { id project { number owner { ... on User { login } ... on Organization { login } } } }
      }
    }
  }
}' 2>/dev/null | python3 -c '
import json, sys
number, owner = int(sys.argv[1]), sys.argv[2]
try:
    reply = json.load(sys.stdin)
except ValueError:
    sys.exit(1)  # no reply, for example when offline
issue = ((reply.get("data") or {}).get("repository") or {}).get("issue") or {}
for card in (issue.get("projectItems") or {}).get("nodes") or []:
    project = card.get("project") or {}
    if project.get("number") == number and (project.get("owner") or {}).get("login") == owner:
        print(card["id"])
        sys.exit(0)
sys.exit(1)
' "$NUMBER" "$OWNER"
}

# This repo's open pull requests from issue branches, as JSON.
prs_json() {
    gh pr list --repo "$REPO" --state open --limit 200 \
        --json number,headRefName,baseRefName,body,title
}

# One line per open pull request from an issue branch: number, branch, base,
# the issues it refers to, and "merge" or what it waits for. Reads the board's
# card list from file $1 and the pull requests from file $2.
pr_table() {
    python3 -c '
import json, re, sys
repo = sys.argv[3]
status, restack = {}, set()
for item in json.load(open(sys.argv[1]))["items"]:
    content = item.get("content") or {}
    if content.get("repository") == repo and content.get("number"):
        status[content["number"]] = item.get("status")
        if "restack" in (item.get("labels") or []):
            restack.add(content["number"])
for pr in json.load(open(sys.argv[2])):
    head, base = pr.get("headRefName") or "", pr.get("baseRefName") or ""
    if not re.fullmatch(r"issue-[0-9]+", head):
        continue  # not made by /next: never touched from here
    issues = [int(n) for n in re.findall(r"(?mi)^\s*refs\s+#([0-9]+)\s*$", pr.get("body") or "")]
    issues = list(dict.fromkeys(issues)) or [int(head.split("-")[1])]
    if base != "main":
        verdict = "waits for " + ("#" + base.split("-")[1] if re.fullmatch(r"issue-[0-9]+", base) else base)
    elif restack.intersection(issues):
        verdict = "waits: " + ", ".join("#%d restack onto main" % n for n in issues if n in restack)
    else:
        waiting = [n for n in issues if status.get(n) != "Done"]
        verdict = "merge" if not waiting else "waits: " + ", ".join(
            "#%d %s" % (n, status.get(n) or "not on the board") for n in waiting)
    print(pr["number"], head, base, ",".join("#%d" % n for n in issues), verdict, sep="\t")
' "$1" "$2" "$REPO"
}

progress_comment_id() {
    gh api "repos/$REPO/issues/$1/comments" --paginate \
        --jq ".[] | select(.body | startswith(\"$MARKER\")) | .id" | head -n 1
}

case "${1:-}" in
    list)
        items_json | python3 -c '
import json, sys
repo = sys.argv[1]
for item in json.load(sys.stdin)["items"]:
    content = item.get("content") or {}
    if content.get("repository") != repo or not content.get("number"):
        continue  # a Kettle Video card or a draft card: never listed or touched from here
    labels = ",".join(item.get("labels") or [])
    print(content.get("number"), item.get("status"), labels, item.get("title"), sep="\t")
' "$REPO"
        ;;
    add)
        [ "$#" -eq 2 ] || fail "usage: board.sh add N"
        issue_number "$2"
        gh project item-add "$NUMBER" --owner "$OWNER" \
            --url "https://github.com/$REPO/issues/$2" >/dev/null
        echo "#$2 is on the board"
        ;;
    status)
        [ "$#" -eq 3 ] || fail 'usage: board.sh status N "Column name"'
        issue_number "$2"
        option="$(board "statusOptions.$3")" || fail "no column called \"$3\""
        item="$(item_id "$2")"
        gh project item-edit --project-id "$(board projectId)" --id "$item" \
            --field-id "$(board statusFieldId)" --single-select-option-id "$option" >/dev/null
        echo "#$2 moved to $3"
        ;;
    label)
        [ "$#" -eq 4 ] || fail "usage: board.sh label N add|remove NAME"
        issue_number "$2"
        [[ "$4" =~ ^[A-Za-z0-9:_.\ -]+$ ]] || fail "not a label name: $4"
        case "$3" in
            add) gh issue edit "$2" --repo "$REPO" --add-label "$4" >/dev/null ;;
            remove) gh issue edit "$2" --repo "$REPO" --remove-label "$4" >/dev/null ;;
            *) fail "label: say add or remove" ;;
        esac
        echo "#$2 label $3: $4"
        ;;
    progress)
        [ "$#" -eq 2 ] || [ "$#" -eq 3 ] || fail "usage: board.sh progress N [FILE]"
        issue_number "$2"
        id="$(progress_comment_id "$2")"
        if [ "$#" -eq 2 ]; then
            [ -n "$id" ] || fail "issue #$2 has no progress comment yet"
            gh api "repos/$REPO/issues/comments/$id" --jq .body
            exit 0
        fi
        [ -f "$3" ] || fail "no such file: $3"
        [ "$(head -n 1 "$3")" = "$MARKER" ] || fail "the file must start with $MARKER"
        if [ -n "$id" ]; then
            gh api -X PATCH "repos/$REPO/issues/comments/$id" -F "body=@$3" --jq .html_url
        else
            gh issue comment "$2" --repo "$REPO" --body-file "$3"
        fi
        ;;
    close-done)
        [ "$#" -eq 1 ] || fail "usage: board.sh close-done"
        cards="$(mktemp)"; open_prs="$(mktemp)"
        trap 'rm -f "$cards" "$open_prs"' EXIT
        items_json > "$cards"
        prs_json > "$open_prs"
        done_cards="$(python3 -c '
import json, sys
repo = sys.argv[2]
for item in json.load(open(sys.argv[1]))["items"]:
    content = item.get("content") or {}
    if content.get("repository") == repo and content.get("number") and item.get("status") == "Done":
        print(content["number"])
' "$cards" "$REPO")"
        closed=0
        for n in $done_cards; do
            [ "$(gh issue view "$n" --repo "$REPO" --json state --jq .state)" = "OPEN" ] || continue
            waiting="$(pr_table "$cards" "$open_prs" | awk -F'\t' -v n="#$n" '{ split($4, refs, ","); for (i in refs) if (refs[i] == n) { print $1; exit } }')"
            if [ -n "$waiting" ]; then
                echo "#$n left open: its pull request #$waiting is not merged yet"
                continue
            fi
            gh issue close "$n" --repo "$REPO" \
                --comment "Closed by /next: its card is in Done but the issue was still open." >/dev/null
            echo "#$n closed (its card is in Done)"
            closed=$((closed + 1))
        done
        echo "close-done: $closed closed"
        ;;
    prs)
        [ "$#" -eq 1 ] || fail "usage: board.sh prs"
        cards="$(mktemp)"; open_prs="$(mktemp)"
        trap 'rm -f "$cards" "$open_prs"' EXIT
        items_json > "$cards"
        prs_json > "$open_prs"
        pr_table "$cards" "$open_prs"
        ;;
    pr-open)
        [ "$#" -ge 3 ] || fail "usage: board.sh pr-open BASE N [M ...]"
        base="$2"
        [[ "$base" == main || "$base" =~ ^issue-[0-9]+$ ]] || fail "base must be main or an issue branch: $base"
        shift 2
        for n in "$@"; do issue_number "$n"; done
        head="issue-$1"
        [ "$base" != "$head" ] || fail "a branch can't go into itself"
        existing="$(gh pr list --repo "$REPO" --state open --head "$head" --json url --jq '.[0].url')"
        if [ -n "$existing" ]; then
            echo "$existing (already open)"
            exit 0
        fi
        title="$(gh issue view "$1" --repo "$REPO" --json title --jq .title)"
        body="$(printf 'Refs #%s\n' "$@")"
        body="$body

Try it in the style guide launcher's \"Try a branch\": $head. It merges into main once its card is in Done."
        gh pr create --repo "$REPO" --head "$head" --base "$base" --title "$title" --body "$body"
        ;;
    pr-merge)
        [ "$#" -eq 3 ] || fail 'usage: board.sh pr-merge P "Refs #N: summary"'
        issue_number "$2"
        [[ "$3" =~ ^Refs\ \#[0-9]+ ]] || fail "the commit must start with Refs #N: $3"
        cards="$(mktemp)"; open_prs="$(mktemp)"
        trap 'rm -f "$cards" "$open_prs"' EXIT
        items_json > "$cards"
        prs_json > "$open_prs"
        row="$(pr_table "$cards" "$open_prs" | awk -F'\t' -v p="$2" '$1 == p')"
        [ -n "$row" ] || fail "#$2 is not an open pull request from an issue branch in this repo"
        verdict="$(printf '%s' "$row" | cut -f5)"
        [ "$verdict" = merge ] || fail "pull request #$2 is not ready to merge: $verdict"
        head="$(printf '%s' "$row" | cut -f2)"
        gh pr merge "$2" --repo "$REPO" --squash --subject "$3" --body "" >/dev/null
        echo "pull request #$2 merged into main as: $3"
        scripts/board.sh pr-retarget "$head"
        ;;
    pr-retarget)
        [ "$#" -eq 2 ] || fail "usage: board.sh pr-retarget issue-N"
        [[ "$2" =~ ^issue-[0-9]+$ ]] || fail "not an issue branch: $2"
        state="$(gh pr list --repo "$REPO" --state merged --head "$2" --json number --jq 'length')"
        [ "${state:-0}" -gt 0 ] || fail "$2 has no merged pull request yet"
        moved=0
        for p in $(gh pr list --repo "$REPO" --state open --base "$2" --json number --jq '.[].number'); do
            gh pr edit "$p" --repo "$REPO" --base main >/dev/null
            echo "pull request #$p now goes into main"
            moved=$((moved + 1))
        done
        echo "pr-retarget: $moved moved"
        ;;
    *)
        fail "usage: board.sh list | add N | status N COLUMN | label N add|remove NAME | progress N [FILE] | close-done | prs | pr-open BASE N [M ...] | pr-merge P SUBJECT | pr-retarget issue-N"
        ;;
esac
