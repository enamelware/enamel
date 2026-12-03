---
description: First merge the pull requests of cards the designer moved to Done (and close their issues), resume any interrupted issue, then rework the top More to do issue on the Kettle board, or else build the top Ready for dev one (or a named one, or a bundle of small ones), on its own issue-N branch. Runs the checks its size calls for (reviewer for S and M; test-checker, reviewer and the full check for L), opens a pull request and moves the card to Ready for testing without merging (a series waits for its series review). "all" or a number works through several issues in a row and stops when nothing is left to build; idle work runs only through /tidy.
argument-hint: "[#N | all | N]"
---

Build or rework issues end to end. Argument: $ARGUMENTS

Follow CLAUDE.md throughout, especially the hard rules, "Who uses this", "How the work is done" and "Reports to the designer", and DESIGN.md.

**Modes**, from the argument:
- *(empty)*: **single mode**, one issue picked from the board.
- `#N`: **single mode**, issue N.
- `all`: **batch mode**, no limit.
- `N` (a plain number without `#`): **batch mode**, at most N issues built or reworked. Blocked and skipped issues do not count towards N; resumed issues do.

Nothing reaches `main` until the designer has tested it (the handbook's operations skill, "Testing before main"): a build ends with an open pull request, the designer tries the branch with the style guide launcher's "Try a branch", and moving the card to Done is what lets the next /next merge it.

Pull requests only through `scripts/board.sh`; direct `gh pr` commands that change anything are refused.

Single mode runs step 0, then steps 1 to 13 once (a bundle of small issues counts as one). Batch mode is described after step 13.

**Never stop to ask the designer, in either mode, and never use the interactive question prompt.** Questions go in the issue. Every choice is either decided and recorded, or a hard stop that becomes one plain-language question in the issue's comments and the `blocked` label (see "Decide or block" and "Blocked"); the branch is kept. In batch mode the run then goes on with the next issue; single mode builds one issue, so it ends with its report.

## Decide or block

"The design system" means this repo's own tokens and components (CLAUDE.md, "Decide more, stop less").

Every choice is sorted into the handbook's three levels (its decisions skill, "Three levels"): **decide**, **decide and flag**, or **escalate**. Decide yourself, without asking or stopping, whenever the choice can be undone with a git revert, you would recommend one option and none of the hard stops below applies. An unclear spec, a spec that conflicts with the code or DESIGN.md, or a choice between ways to build it is decided this way, unless the spec can be read two ways and the readings would look different to the user: that is a hard stop.

- **Decide** (the handbook's examples: how to structure code, test cases, wording of docs and reports, tidy-ups, picking between equivalent approaches): just decide. No comment and no label; add a `DECISIONS.md` line only if a future reader would ask "why?".
- **Decide and flag** (someone may disagree, or a rule had to be read one way: a default the spec didn't give, a small visible detail needed to meet the spec, a source that disagrees with a recorded decision). These, and only these:
  - comment on the issue, written to a file and posted with `gh issue comment N --body-file ...`: `Decided: <what>. Why: <one line>. To change it, reply on this issue.` One comment per decision; on a resume, don't post one that is already there;
  - add the label if it isn't there: `scripts/board.sh label N add decided`, so the designer can review all of these together on the board;
  - record it in `DECISIONS.md` too if it is a real design decision, as usual, and list it under "Decided" in the testing comment (step 11).
- **Escalate**: the hard stops below.

**Hard stops**, the only reasons to stop, are the handbook's (its decisions skill, "Hard stops"). Here they also cover:
- anything copied from Valve's CSS, class names, icons, logos or fonts, or doing more to the Steam client than read it (a licence question);
- a product change nobody asked for that doesn't come from the issue or the design system: adding, renaming or removing a token, component class, state attribute, or function or event of `components/enamel-components.js` that the issue doesn't ask for counts (apps use these names), and so does adding a rule the issue doesn't ask for;
- anything that could change, move or delete files outside the repo, and anything a git revert can't undo;
- security;
- the issue and CLAUDE.md contradicting each other.

For a hard stop: handle the issue as **Blocked** (see "Blocked") with one plain-language question, with numbered options and a recommendation, and move on.

**Not stops:**
- *Design system changes are expected.* When the issue changes sizes, spacing, colours or components, everything in this repo that uses them (components, style guide pages, docs, tests) follows, and that is in scope. Never hardcode a size the design system provides: read its token or measure the element, in code and in tests. Only treat it as a problem if something stops working (can't be reached, read or used), not because it looks different, and even then fix it here if you can.
- *Kettle Video would need to change:* never edit it from here; note what it needs in the testing comment and the report.
- *The workflow's own steps* (opening and merging pull requests, pushing, tagging the release a merged issue ships) are not choices to stop on.

**Time limit:** if one problem takes more than about 30 minutes without progress, write what you found and what you tried in the issue, and handle it as **Blocked**.

## Size and path

Sizes are defined in the handbook's operations skill ("Sizes"), with CLAUDE.md's additions ("Sizes"). Read the issue's size label at step 3; an issue with no size label gets one there by those definitions (one line on the issue, as for an upgrade). The size decides the path:

| Size | Builder | Checks (step 8) | Test runs |
|---|---|---|---|
| S, M | builds it and writes the tests it needs | `reviewer` only (it also checks the tests) | quick |
| L | builds it and writes the tests it needs | `test-checker`, then `reviewer` | quick, and `scripts/test.sh full` once, run by you before the pull request opens (step 9) |

Every size keeps its own branch, a pull request opened only when the checks pass, the progress comment, the testing comment and the board moves; it merges only once the designer has moved its card to Done (step 0, "Merge step"). The full check also runs before any `VERSION` bump, whatever the size, and it too runs once, by you, in step 9; the merge step runs it again on `main` before a version is released. test-checker never runs it. The sizes are the handbook's (its operations skill, "Sizes") with CLAUDE.md's additions.

**Upgrades, automatic.** While building (steps 5 to 7, and again before step 8), compare the change with the size. The limits are the handbook's (its operations skill, "Sizes", the column "Becomes the next size when"), and the files behind them are named in CLAUDE.md ("Sizes"). When a change crosses its size's limits, upgrade it: `scripts/board.sh label N remove size:S` and `scripts/board.sh label N add size:M` (or M to L), one comment on the issue `Size: S → M. Why: <one line>.` (once; not again on a resume), update the progress comment's `Size:` line, and follow the new size's path from here. Sizes only go up during a build. Note every upgrade for the report.

**Tidy-ups.** The reviewer fixes tidy-ups itself in one commit, `WIP issue-N: reviewer tidy-ups`, and lists them; they never fail a review. Tidy-ups it couldn't make (in `tokens/`, `components/` or `docs/`) come back under "Tidy-ups left": make them before opening the pull request (step 9), re-run the build scripts if they apply and the quick suite, with no new review round. If one of them would change anything apps or the style guide show, it isn't a tidy-up: skip it and note it in the testing comment.

### Bundles of small issues

At step 2, when the issue taken from **Ready for dev** is `size:S`, look at the cards right below it in Ready for dev, in board order. Each one that is also `size:S`, not `blocked`, not waiting on an unbuilt dependency outside the bundle, the same kind (`refactor` with `refactor` only), and **touches the same area** (the same component, style guide page or tools, judged from the bodies and topic labels) joins the bundle; stop at the first card that doesn't. A bundle of one is just a normal issue. Issues from More to do are never bundled.

- **Branch:** one branch, named after the first issue: `issue-N`. Every bundled issue's card moves to Building, and each gets its own progress comment with `Branch: issue-N (bundle: #N, #M, …)`; the plan for all of them lives in the first issue's progress comment.
- **One issue at a time on the branch**, in board order. Each ends with a commit `WIP issue-N: #M done` (`--allow-empty` if nothing is left to commit), which marks where its work ends; WIP commits in between are named `WIP issue-N: #M <checkpoint>`.
- **Upgrades:** if a bundled issue becomes M, it stays in the bundle (S and M take the same path); if one becomes L, the whole bundle takes the L path.
- **One review** (step 8) over the whole branch, prompted with every issue: `Issues #N, #M. Check the change on branch issue-N against main. Round R. Handed over: commit <short>, quick checks exit code <n>.`
- **One pull request for the bundle** (step 9), whose description refers to every issue in it. It merges only once every card in it is in Done; a card sent back to More to do keeps the whole bundle on its branch, and the fixes go on that branch. It lands on `main` as one commit per issue (step 0, "Merge step"). Fixes made after the review go into the last issue's commit; its message says which issue each fix is for.
- **Each issue** still gets its own card move, its own testing comment, and its own line in the report.

### Series

Issues that /draft split from one feature share a label `series: <name>` and link to each other. Each one is built on its own size's path as usual, **on top of the one before**: its branch starts from the previous issue's branch, and its pull request goes into that branch (see "Dependencies"). What changes is the end:

- **Not the last one:** after its pull request opens (step 9), the card **stays in Building**. Post the testing comment as usual (step 11) with the line `Series: waits in Building for the "<name>" series review, after #X and #Y are built.` and set the progress comment's `Next: series review, after #X and #Y`. It counts as built for dependencies.
- **The last one** (every other issue in the series is built, merged or closed): after its own pull request opens, run the **series review** before step 10.
  - It covers the whole series: the last branch against `main`.
  - Run the `reviewer` agent with: `Series review: "<name>", issues #A, #B, #C. Check the combined change on branch issue-<last> against main.`
  - **A series that holds a `size:L` issue** also gets the full check in its review: run `scripts/test.sh full` once on the last branch, brought up to date with `main`, in the foreground with the longest command timeout. A failure counts as a FAIL of the series review, with what failed as its numbered problems.
  - **PASS:** move every card in the series to Ready for testing together, post on each issue one comment `Series review passed: <the verdict word for word>`, and update each progress comment (`Next: designer testing`). The designer tests them in order, and the merge step merges them in order: each pull request waits for the one it is built on.
  - **FAIL:** file one small follow-up issue in the same series: title `<name>: fixes from the series review`, body with What / Watch for / Done when (the numbered problems, plus any "Tidy-ups left"), labels `size:S` (or bigger, by CLAUDE.md's sizes) and the series label, a line linking the series, then `scripts/board.sh add F` and `scripts/board.sh status F "Ready for dev"` (it goes straight there: it only fixes what the designer already approved for building). Comment on every series issue `Series review found problems; fixes in #F. The cards move to Ready for testing once it passes.` Building #F is the next issue to take, on top of the last branch; once its pull request opens it is the last of the series, so the series review runs again over everything.
  - **Still FAIL after two follow-ups:** handle the last follow-up as **Blocked** with the verdict word for word; the series' cards stay in Building.
  - Tidy-ups left from a passing series review go in the report, not into a new issue.
- Note each series review and its result for the report.

## Safe to interrupt

A run can stop at any moment: usage limit, the session closed, the device turned off. Everything below is built so that the next /next can pick up where it stopped:

- **One branch per issue** (or per bundle of small issues), named `issue-N`, started from the latest `main` (or from the branch of the unmerged issue it is built on). Work in progress is committed and pushed to that branch at each checkpoint, and ends as one open pull request. `main` only ever receives tested work: merged by the merge step (step 0) once the designer has moved the card to Done, and only when all automated tests pass on the final code. Kettle Video copies its Enamel files from this folder with its own sync script, so nothing untested may reach `main`, and every run ends with the folder back on `main`. The designer tries a branch with the style guide launcher's "Try a branch", which never changes this folder.
- **One progress comment per issue**, edited in place at each checkpoint (see "Progress comment").
- **Every step is safe to repeat.** Before moving a card, pushing, merging, commenting or labelling, check whether it already happened. A resume never duplicates a comment, a commit or a board move.
- **Never start a new issue while there are uncommitted changes from another one.**

Work-in-progress commits are named `WIP issue-N: <checkpoint>` (no `#`, so they don't clutter the issue's timeline). The single commit that lands on `main` is named `Refs #N: <summary>`, as before. WIP commits may hold unfinished code and failing tests; the merge into `main` may not.

## Progress comment

Each issue has exactly one progress comment from /next, recognised by its first line `<!-- kettle-progress -->`. It is reused for every round on the issue (a new build, a rework, a resume), and edited in place, never posted twice.

- **Read it:** `scripts/board.sh progress N` (says so if there is none yet).
- **Create or update it:** write the whole body to a file in the scratchpad, then `scripts/board.sh progress N <file>`. It edits the existing comment in place, or creates it if there is none.

Body, in plain language:

```
<!-- kettle-progress -->
**Progress** (kept up to date by /next)
Branch: issue-N <(bundle: #N, #M) | > · From: <More to do | Ready for dev> · Round started: <YYYY-MM-DD HH:MM>
Size: <S | M | L> · Path: <reviewer | test-checker, reviewer, full> <· Series: <name> | >
Checks passed on: <short commit, and which agents; or "not yet">
Pull request: <#P into main | #P into issue-K | not yet> · Releases: <the version it completes, e.g. 0.14.0 | no>
<Restack: onto main after #K   (only while its branch waits to be moved onto main; see the merge step)>
Done: <checkpoints so far, e.g. plan, code, checks round 1>
Next: <what comes next, e.g. fixes from round 1, then checks round 2>
Plan:
- <the 3–5 bullet plan for this round>
Last update: <YYYY-MM-DD HH:MM>
```

`Checks passed on:` is written as soon as every agent of the path has said PASS, with the commit the branch was on after the reviewer's tidy-ups. A resume uses it to decide whether the agents need to run again.

When the build is finished, `Done:` ends with `pull request #P opened, moved to Ready for testing, testing comment posted` and `Next:` says `designer testing, then merge once the card is in Done`. After the merge step, `Done:` ends with `merged into main as <short commit>` (and `tagged v<version>` if it released one) and `Next:` says `nothing: closed`. When it is blocked, `Next:` says `blocked: <one line>`.

`Releases:` says whether this issue completes a version (step 6, "Released means tagged"); the merge step reads it to know whether to tag.

**Checkpoints** (commit to `issue-N` if anything changed, push, then update the progress comment):
1. **plan**: branch created and pushed, card in Building, plan written in the progress comment. Commit `WIP issue-N: plan` with `--allow-empty` (the plan itself lives in the comment).
2. **code**: the main code change is written and the suite has run.
3. **fixes round R**: after fixing what the checking agents reported in round R, including tests test-checker added and the reviewer's tidy-up commit.
4. **pull request opened**, **card moved**, **testing comment posted**: after each of those in steps 9 to 11.
5. **merged**: in the merge step (step 0), after the pull request is merged, then again after the tag (if any), the branch clean-up and the issue closed.

## 0. Merge step, housekeeping, then resume

### Merge step

Runs first in every /next, before resuming or building, so that what the designer approved reaches `main` before anything new is built on it. Every part of it is safe to repeat: an interrupted merge step is simply run again, like any other checkpoint.

- If `git status --porcelain` isn't empty, skip the merge step and go on to the checks below, which deal with an unclear folder first.
- `git fetch origin --prune`, `git switch main`, `git pull --ff-only`.
- **Finish an interrupted merge first.** For each issue whose progress comment's `Done:` says its pull request was merged but not yet that it is tagged (when `Releases:` names a version), cleaned up and closed: do the remaining parts below (release, clean-up), then go on. For each open issue M labelled `restack` whose card isn't in More to do: run `scripts/restack.sh M K` again, with K from its progress comment's `Restack:` line, and handle the result as part 5 says.
- List the pull requests: `scripts/board.sh prs` (number, branch, base, issues, and `merge` or what it waits for). Take every line marked `merge`, lowest pull request first. Lines that wait are left alone: one built on another issue's branch (`waits for #K`) is merged after that one, and one whose card isn't in Done (`waits: #N Ready for testing`) waits for the designer. The merge step never touches a card that isn't in Done, with one exception: a branch built on one just merged that can't be moved onto `main` (part 5) is labelled, and on a real conflict its card goes to More to do. For each pull request P from branch `issue-N` marked `merge`:
  1. Read the progress comment of each issue in it (`scripts/board.sh progress N`).
  2. **Bring the branch up to date:** `git switch issue-N`, `git pull --ff-only`, `git merge origin/main`. Fix small conflicts as part of the merge and commit them with the merge. If a conflict can only be fixed by changing what the designer tested: `git merge --abort`, `git switch main`, move the card back to Ready for testing with one comment headed "Not merged" saying what conflicts and what would change, update the progress comment, and go on with the next pull request.
  3. **Check it:** `scripts/test.sh` on the branch (it says "already passed" when nothing changed). On a `size:L` issue, `scripts/test.sh full` as well, which only runs again if `main` moved since it last passed. If a check fails: don't merge; `git switch main`, move the card to More to do with one comment headed "Not merged" saying what fails, and go on. `git push` the branch.
  4. **Merge it**, so that GitHub shows the pull request as merged:
     - **One issue:** `scripts/board.sh pr-merge P "Refs #N: <summary>"`. It squash-merges into `main` as that one commit, only if every card the pull request refers to is in Done, and points any pull request built on `issue-N` at `main` (it lists them).
     - **A bundle** keeps one commit per issue. On `main`: for each bundled issue M in order except the last, find where its work ends (`git log issue-N --format=%H --grep="^WIP issue-N: #M done"`), `git restore --source=<that commit> --staged --worktree .`, and commit `Refs #M: <summary>`. For the last issue, `git merge --no-ff --no-commit issue-N`, then `git restore --source=issue-N --staged --worktree .`, and commit `Refs #L: <summary>`: that commit holds the last issue's work and joins the branch, so GitHub sees the pull request as merged. `git diff --quiet issue-N` must show `main` now holds exactly the branch's files; run `scripts/test.sh` (it says "already passed" on this code) and `git push origin main`, then `scripts/board.sh pr-retarget issue-N`. If a `main` merge into the branch came after the first issue's `done` commit, the per-issue split can't be made cleanly: use `scripts/board.sh pr-merge P "Refs #N, #M: <summary>"` instead and say so in each issue's progress comment. If anything here fails, leave `main` unpushed and handle the bundle as **Blocked** (the checks below pick it up).
  5. `git switch main`, `git pull --ff-only`. Update each progress comment (`Done: … merged into main as <short commit>`).
     - **Branches built on it:** for each pull request just pointed at `main` (from `issue-M`), run `scripts/restack.sh M N` before `issue-N` is deleted. `issue-M` still holds `issue-N`'s work-in-progress commits rather than the one squashed commit, so a plain merge of `main` would conflict on every line both changed; the script takes `issue-N`'s final commit, records the squashed commit as already included without changing any file, merges the rest of `main` and pushes `issue-M`. However it ends, it leaves `issue-M` as it was (unless it worked) and the folder on `main`.
       - **It worked** (exit 0): if issue M is labelled `restack`, `scripts/board.sh label M remove restack` and drop the `Restack:` line from its progress comment.
       - **It stopped, and trying again may work** (exit 2, for example a push that failed): `scripts/board.sh label M add restack` (create the `restack` label first with `gh label create` if it is missing), add `Restack: onto main after #N` to its progress comment, and comment once on issue M, headed "Not moved onto main yet", what it said. The label holds M's pull request back (`scripts/board.sh prs` shows it waiting), so it is never merged the plain way, and the next merge step tries again. The card keeps its column.
       - **A real conflict** (exit 3: `issue-N` changed after M was built on it, or the rest of `main` clashes): label and progress line as above, then move M's card to **More to do** with one comment headed "Needs a rework to move onto main" saying what conflicts. Its rework (step 4) resolves it.
  6. **Release**, only when the progress comment's `Releases:` names a version (step 6, "Released means tagged"). If `git ls-remote --tags origin v<version>` already shows the tag, skip this. Otherwise run the pre-release check: `scripts/test.sh full` on `main`, in the foreground with the longest command timeout, since this is the first time the separately tested issues run together. If it passes, make an annotated tag on the `Refs #N:` commit just merged, named `v` plus the version, with the version and its changelog date as its message (`git tag -a v<version> -m "Enamel <version>, <changelog date>"`), then push it with one plain `git push origin v<version>`. One push per tag, never forced; a pushed tag is never moved or deleted (a mistake is fixed by releasing the next version). If it fails, don't tag: comment on the issue, headed "Full check failed", what fails, and note for the report that the version waits until a fix passes it.
  7. **Clean-up:** `scripts/branch-done.sh N`, unless an open issue labelled `restack` still says `Restack: onto main after #N`: `issue-N` is then kept until that one is moved (the restack needs it), and the merge step that moves the last one runs this clean-up for it. It deletes `issue-N` locally and on GitHub only once `main` on GitHub holds the same files, and skips whatever is already gone. Update the progress comment.
- After the last merge, run `scripts/board.sh prs` again: a pull request built on one just merged now goes into `main`, and is merged in this same step if its own card is in Done.
- **Then close:** `scripts/board.sh close-done`. It closes every open issue whose card is in Done, unless a pull request for it is still open, with the one-line comment "Closed by /next: its card is in Done but the issue was still open." A card in Done with no open pull request was merged under the old route (before #41) or just now: it is only closed. Issues are closed only here, never otherwise.
- Note for the report: each pull request merged (with its commit and any tag), each one not merged and why, and the issues closed.

### Resume

Then, before taking anything new, look for unfinished work. Read step 1 first, then:

- `git fetch origin --prune`
- `git status --porcelain` and `git branch --show-current`: uncommitted changes, and which branch they are on.
- `git branch --list "issue-*"` and `git branch -r --list "origin/issue-*"`: issue branches, local or on GitHub.
- For the current branch, `main` and every local `issue-*` branch: `git rev-list --count origin/<branch>..<branch>` (unpushed commits; a local branch with no copy on GitHub counts as unpushed).
- The board (step 2's list): cards in **Building**.

Each finding belongs to an issue N: `issue-N` branches by name, Building cards by number. An `issue-N` branch whose pull request is open and whose card is in Ready for testing or Done is **waiting**, not unfinished: leave it (the merge step merges it once its card is in Done). A Building card whose progress comment names a bundle branch (`Branch: issue-N (bundle: …)`) belongs to that bundle, which is resumed as one. A Building card whose progress comment says `Next: series review` is **waiting**, not unfinished: leave it, unless every issue in its series is merged or closed, in which case the series review was interrupted: run it now (see "Series"). An issue with the `blocked` label is **parked**, not unfinished: leave its branch alone; it is picked up as normal once the designer removes the label (step 4 then continues from its branch). An issue labelled `tests` is idle work: /next leaves it to `.claude/commands/tidy.md` ("Resume"), which only /tidy runs; just mention it in the report.

Handle what you find in this order:

1. **Uncommitted changes on `issue-N`**: commit them as `WIP issue-N: saved after interruption` and push. Then treat N as unfinished.
2. **Uncommitted changes on `main` or any other branch**, or **unpushed commits on `main`** that are not explained below: the state is unclear, and no issue can be built safely on top of it. Touch nothing, start nothing new, and end the whole run with a plain-language report of what you found (which files or commits, on which branch) and one question for the designer, with numbered options and a recommendation. This is the one case where batch mode ends early: it isn't waiting on an issue, and nothing else can run until the folder is clean.
3. **Unpushed commits on `main` that are the `Refs #` commits of some or all the issues of one bundle** whose cards are all in Done, where `git diff --quiet main issue-N` shows it holds the same files as `issue-N` (for a bundle cut short, the same files as the last merged issue's `#M done` commit): the merge step stopped part way. Finish it as the merge step says (from part 4, "A bundle"), then go on.
4. **Every other unfinished issue** (a Building card, or an `issue-N` branch that is not blocked): treat N as unfinished.

For each unfinished issue N, in issue-number order:
- Read the issue, its comments and its progress comment (step 3). The progress comment says where it stopped, which column it came from, and the plan.
- **Unclear or broken state**: no progress comment and no branch but a Building card is fine (it stopped right at the start: begin it again from step 4). Anything that doesn't add up, such as a branch that won't switch, history that doesn't match the progress comment, or a merge conflict with `main`, counts as unclear. Then: keep the branch exactly as it is (never reset, delete or rewrite it), comment once in plain language what you found, headed "Blocked", add the `blocked` label, move the card back to the column it came from (if known), switch back to `main`, and move on.
- **Otherwise continue from the last checkpoint**, going through the remaining steps as normal. Whatever the checkpoint, **run the quick suite again before opening the pull request** (`scripts/test.sh`; on the exact code it already passed, it says so, and that counts). **Re-run the checking agents only if the code changed since they last passed**: when the progress comment's `Checks passed on:` names a commit and `git diff --quiet <that commit>` shows nothing changed since (no new commits other than merging `main`, nothing uncommitted), their PASS stands and step 8 is skipped. Note each resumed issue for the report.

**Single mode:** if anything was resumed, finish it, report (step 12, saying it was resumed from an earlier interruption) and stop: the next /next takes the next issue. With `#N`, resume first, then go on with #N. If nothing was unfinished, go on to step 1.

## Steps

1. **Board and tests.** Board changes only through `scripts/board.sh` (it reads the IDs in `.claude/board.json` itself); tests only through `scripts/test.sh`. Run one simple command at a time: no `&&`, `;` or pipes, no `cd`, no `export`; to filter output, do it in a separate step or with the built-in tools. Run git from this repo's folder without `git -C` (it keeps asking); read Kettle Video only with `scripts/peek.sh` (log, show, status, diff, tag, rev-parse, ls-files). Every helper agent follows the same rules, written into its own instructions, and any general-purpose helper you start (the builder, or any other) gets them in its prompt. Also:
   - **Permission rules.** A new ask or deny rule must never catch a read-only command. Check it against git log, show, status and diff; gh issue view and list; ls, cat and grep; `scripts/board.sh list`; and `scripts/peek.sh`, and narrow any existing ask rule that catches one. `tests/test_agent_guard.py` checks this for the shared settings.
   - **Removing files.** `git rm` on a file git tracks inside this repo needs no approval, because like any edit it can be undone. Plain `rm`, `git rm` with force or on anything outside the repo, `git clean`, and anything that deletes untracked files still ask first.
   - **Memory notes.** To delete one of your own memory notes, use `scripts/forget-note.sh` (allowed without approval; it works out this project's memory folder and accepts only a plain .md file name in it), never `rm`.

2. **Pick the issue.**
   - List the board: `scripts/board.sh list` (number, status, labels, title).
   - If an issue number was given, use it. **Its Status must be More to do or Ready for dev** (or Building, when step 0 is resuming it). If it is anything else, say which status it has and stop. If it has the `blocked` label, say so, point to the open question in its comments, and stop: the designer unblocks it by removing the label.
   - Otherwise, **first** take the first item (board order) whose Status is More to do. **Only if** none is in More to do, take the first item whose Status is Ready for dev **and that is not labelled `refactor`**. **Only if** none of those is left, take the first Ready for dev item labelled `refactor`: refactors always come after every other Ready for dev issue (see "Refactor issues"). In every case skip items with the `blocked` label, and items that depend on a blocked or unbuilt issue (see "Dependencies" below).
   - If nothing is left to take, say "Nothing in More to do or Ready for dev" (mentioning any blocked or skipped issues) and stop.
   - Note its issue number N, and whether it came from **More to do** (a rework) or **Ready for dev** (a new build).
   - **Bundle:** if it came from Ready for dev and is `size:S`, check the cards right below it for a bundle (see "Bundles of small issues"). Steps 3 to 11 then run once for the bundle, each issue read, built, committed and reported in turn.

3. **Read it fully**: `gh issue view N --json body,comments,labels` (`--comments` alone prints nothing here), the body, labels and ALL comments. Note its size and any `series:` label (see "Size and path"). The designer's review notes and failure reports are in the comments; they override the original body where they differ.
   - **For a rework (More to do):** these are issues the designer tested and sent back. Find when it last left Building (your last "Ready for testing" comment) and focus on the designer's feedback since then. List each point of feedback separately; every one must be addressed.
   - **For a previously blocked issue** (it has a "Blocked" comment from you, and the designer has since removed the label): the designer's answer is in the comments after it. Follow that answer.

4. **Branch and plan** (checkpoint "plan"). Check `git status --porcelain` is empty first; if not, go back to step 0.
   - `git switch main` and `git pull --ff-only`.
   - **The base:** `main`, unless the issue depends on one that is built but not merged yet (its pull request is still open; see "Dependencies"), or it comes after another in its series: then the base is that issue's branch, `issue-K`.
   - If `issue-N` exists locally, `git switch issue-N`; if it only exists on GitHub, `git switch issue-N` (it follows `origin/issue-N`). If it exists, bring it up to date with `git merge main` (or `git merge origin/issue-K` when its base is `issue-K`; a conflict counts as unclear state, see step 0). If it doesn't exist, `git switch -c issue-N` from the fresh `main`, or from `origin/issue-K` (`git switch -c issue-N origin/issue-K`).
   - **A rework** (More to do) continues on the same branch, and its fixes go to the same pull request: it stays open while the issue is reworked.
   - **A rework labelled `restack`** (the merge step couldn't move it onto `main`): K is in its progress comment's `Restack:` line. Instead of the plain `git merge main` above (which would show the false conflicts), first `git merge origin/issue-K` and resolve the conflicts as part of the rework, keeping both issues' tested changes, commit as `WIP issue-N: issue-K's final commit merged` and push. Then `scripts/restack.sh N K`, which now goes through (if it still conflicts, it is the rest of `main`: `git merge origin/main`, resolve, commit, push, and run it again). Then `scripts/board.sh label N remove restack`, drop the `Restack:` line, and run `scripts/branch-done.sh K` if no other open issue labelled `restack` still needs `issue-K`. The rest of the rework goes on as usual: checks, the same pull request, and Ready for testing, so the designer tests the resolved branch.
   - `git push -u origin issue-N`.
   - Move the card to **Building** if it isn't there already: `scripts/board.sh status N Building`
   - Write the plan (3–5 bullets) and create or update the progress comment. A new round (a fresh build, a rework, or a blocked issue picked up again) gets a new "Round started" time; a resume keeps the old one.
   - Commit `WIP issue-N: plan` (`--allow-empty`) unless the branch already has it for this round, and push.

5. **Build.** Build without asking for plan approval, and never ask during the build. **Write the tests the change needs as part of building it**, whatever the size: for each acceptance point that can be checked from the terminal, a test that would fail if the feature broke (`tests/test_*.py`, or a `tests/*_check.py` script for what needs the device's Firefox; standard library only, the MIT SPDX header, a docstring naming the issue). On S and M no one else writes tests: the reviewer only checks them. Keep an eye on the size as the change grows (see "Upgrades"). Each choice is decided (with the comment and the `decided` label only when it is a "decide and flag" one) or a hard stop (Blocked), as "Decide or block" says. A visible change counts as a stop only when it goes beyond the spec and doesn't come from the issue or the design system. Record real decisions in `DECISIONS.md`, as usual.

6. **Test everything you can yourself.** Never ask the designer to run commands or test cases.
   - After any change to tokens, rules or components, run `python3 tools/build_design_md.py`, then `python3 tools/build_styleguide.py`, and run both again to see that the second run changes nothing (CLAUDE.md).
   - Run `scripts/test.sh` (quick: the unit tests, the build and structure checks, and the device's Firefox on the style guide pages the change touches, in full and reduced motion). If anything fails, fix it and run again. Every issue runs quick before it is merged; quick aims to finish in under 2 minutes, so if it grows past that, speed it up without checking less. Slower checks for the code you touched: `scripts/test.sh check <name>`.
   - Work through every item under "Checked automatically" in "Done when": run the scripts and read their output, look at screenshots of the style guide in the device's Firefox (`tools/check_guide.py --screenshots` can save them), measure timings.
   - **Version and changelog.** If apps would notice the change (any token, component, rule or script change), bump `VERSION` (the next minor version for additions or visual changes, a note "breaking" for renames or removals), add a plain-language `CHANGELOG.md` entry marked "visual" or "breaking" that also says which apps should adopt it and when, and re-run the build scripts so the version is stamped. A rename or removal is only allowed when the issue asks for it, and its entry says exactly what apps need to change. **Before any `VERSION` bump, and before a `size:L` issue's pull request opens, the full check runs once, in step 9,** on the final code: apps only sync released versions.
   - **Released means tagged.** A version counts as released only when its `CHANGELOG.md` entry is written and its tag is pushed, and only the merge step of the issue that finishes it does that (step 0, "Merge step"), on `main`, after the pre-release check. Never tag from a branch. Work on a branch or on `main` never counts, even when `VERSION` already shows the new number: a version built over several issues is released by the issue that finishes it (its entry is complete and the issue says it ships the version; its progress comment says `Releases: <version>`), and only that issue's merge tags it, with an annotated tag named `v` plus the version (for example `v0.11.1`). Apps record a version and compare their copy with the files at its tag. So apps only see a version once it is merged and tagged.
   - **Never run the same check twice on the same code.** `scripts/test.sh` remembers a pass against the exact code and says "already passed" instead of running again; that counts as a pass. Only `--again` forces a re-run, and only when there is a reason to doubt the earlier result.
   - If you cannot make it pass, or one problem takes more than about 30 minutes without progress, handle it as **Blocked** with a plain explanation of what fails and what you tried.

7. **Checkpoint "code":** stage only the files for this issue (check `git status`), commit `WIP issue-N: code`, push, update the progress comment.
   - **The builder's report** (the hand-over to the checking agents, after this checkpoint and after every fix round): once the last change is committed and nothing is uncommitted, run `scripts/test.sh` on that exact commit and write down the commit its "Code checked:" line names and the run's exit code (the command result shows a non-zero exit code; a run that ends "All checks passed." or "Already passed on this exact code" exits 0). The report quotes both as `Handed over: commit <short>, quick checks exit code <n>.` A pass on any earlier commit doesn't count, and a run with uncommitted changes names no commit to hand over. Why: DECISIONS.md, 2026-11-25.

8. **Independent checks** by the project agents in `.claude/agents/` that the size calls for (see "Size and path"), on the change on `issue-N` compared with `main`: the `reviewer` alone for S and M; `test-checker`, then the `reviewer`, for L. No pull request opens until every agent of the path says PASS. Skip this step on a resume whose checks already passed on the same code (step 0).
   - First make sure the branch holds the latest `main` (or the latest of its base branch `issue-K`): `git fetch origin`, and if it has moved, `git merge origin/main` (or `git merge origin/issue-K`) into `issue-N` (a conflict counts as unclear state) and run the suite again. An issue built on `issue-K` is checked against that branch: say `against issue-K` in the prompts instead of `against main`.
   - **Round 1:** run the agents of the path (Agent tool, `subagent_type` set to each name), one after the other. Prompt each with: `Issue #N. Check the change on branch issue-N against main. Round 1. Handed over: commit <short>, quick checks exit code <n>.`, the last line copied from the builder's report (step 7). On L, run the reviewer even if test-checker failed, so you get every problem at once. Keep every verdict word for word.
   - **Report check:** when the reviewer's answer says the handed-over commit or exit code didn't match (its `Report check:` line), post that line on the issue, written to a file and posted with `gh issue comment N --body-file ...`, headed "Report check", once per round. It is not a FAIL by itself: the reviewer ran the quick checks on the latest commit instead, and its verdict counts.
   - **All PASS:** push the reviewer's tidy-up commit if it made one, write `Checks passed on:` in the progress comment, and go on to step 9.
   - **Any FAIL:** fix every numbered problem (the system's own files for the system, a test only if test-checker's test is itself wrong), run the quick suite again (step 6; it only re-runs what changed), commit and push checkpoint "fixes round R", write a new builder's report for that commit (step 7), then run the path's agents again, as round 2, with its `Handed over:` line. At most **2 fix rounds** (rounds 2 and 3), and always every agent of the path each round. The reviewer's tidy-ups never count as a FAIL.
   - **Still FAIL after round 3**, or a problem marked "Needs the designer" (that is a hard stop, not something to fix): handle it as **Blocked** (see "Blocked") with one plain-language question or explanation built from the remaining problems. In single mode, then report and stop; in batch mode, move on.

9. **Open the pull request** (checkpoint "pull request opened"), only after every agent of the path said PASS in step 8. Nothing is merged here: the merge step (step 0) merges it once the designer moves the card to Done.
   - Make any "Tidy-ups left" from the reviewer (see "Tidy-ups"), then commit anything left on `issue-N` (such as tests test-checker added) as `WIP issue-N: checked`, and push.
   - **The full check**, on a `size:L` issue or when the change bumps `VERSION`: run `scripts/test.sh full` once on the branch's final code (everything, including the complete style guide check; about 12 minutes), in the foreground with the longest command timeout. On the exact code it already passed, it says so, and that counts. If it fails, fix it on `issue-N` and go back to step 6; the fixed code goes through step 8 again.
   - `scripts/board.sh pr-open <base> N` (a bundle: `scripts/board.sh pr-open <base> N M …`, every bundled issue in order), where the base is `main` or the `issue-K` it is built on (step 4). It opens the pull request from `issue-N`, titled like the issue, its description `Refs #N` for each issue (never "Closes", so only the merge step closes issues) and the branch to try; on a rework or a resume it only prints the one already open. Write its number in the progress comment's `Pull request:` line, and `Releases:` (step 6).
   - `git switch main`, so the folder is back on `main`.

10. **Move to Ready for testing** if it isn't there already (`scripts/board.sh status N "Ready for testing"`), with the pull request open and nothing merged. Update the progress comment. **In a series**, only once the series review has passed (see "Series"): until then the card stays in Building. In a bundle, move each issue's card.

11. **Comment on the issue**, unless you already posted a "Ready for testing" comment after this round started. Write it to a file and use `gh issue comment N --body-file ...`, in plain language, with:
   - **For a rework only — Feedback addressed**: each point of the designer's feedback, and what you changed in response (or why nothing needed changing).
   - **Decided**: one line per flagged decision you made on this round (the "Decided" comments), or "nothing".
   - **Verified automatically**: one line per thing you checked and its result.
   - **Not verified automatically**: anything in "Done when" you could not check from the terminal, and why. Write "nothing" if so.
   - **Try the branch**: the branch to pick in the Enamel style guide launcher's "Try a branch" (`issue-N`), the pull request (#P), and that moving the card to Done merges it on the next /next; then "Back to main" when done. In a series, test in order.
   - **Things to try**: one short list of things to look at or try in the style guide on that branch. Never commands. Write "nothing visible to check" when that is true. For a rework, give the updated list if it changed, or say it is unchanged.
   - **Version**: the new version and its changelog line, and whether its merge releases (tags) it, or "no version change: apps see nothing new".
   - **For Kettle Video**: what Kettle Video must do to pick this up once it is merged (and released, if it brings a version): re-sync, new files for its sync script, markup or key handling to change; or "nothing". Never change Kettle Video from here.
   - **Size and path**: the size (and any upgrade, with its reason), the path it took (reviewer only, or test-checker, reviewer and the full check), whether it was built in a bundle (with which issues) and whether it belongs to a series.
   - **Checks**: the final verdict of each agent of the path from step 8 (test-checker's then reviewer's on L), word for word, how many rounds it took, and any tidy-ups the reviewer made or left.
   - **Series** (only in a series that isn't finished): the line from "Series" saying the card waits in Building for the series review.
   - **Resumed** (only if it was): one line saying it was picked up after an interruption, from which checkpoint.
   Then update the progress comment to its finished form.

12. **Report back** in plain language, no code or jargon, as three short parts:
    - **What changed** in the design system and the style guide (say "nothing visible yet" when that is true), and the new version if there is one. Mention it if the issue was resumed from an earlier interruption.
    - **What to try** in the style guide, on the branch to pick in the launcher's "Try a branch", or "nothing visible yet". Say that moving the card to Done merges it on the next /next.
    - **What Kettle Video needs to do**, or "nothing".
    - **Decided along the way**: each flagged decision made without asking (all labelled `decided` on the board), or "nothing".
    - **Blocked**, if it was: the question waiting in the issue.

13. **Never merge or close the issue here.** It moves on when the designer moves its card, or through the "#N failed" phrase in CLAUDE.md ("How the work is done"); once it is in Done, step 0's merge step merges its pull request and closes it.

## Refactor issues

Issues labelled `refactor` (proposed by refactor-scout through /tidy, approved by the designer moving them to Ready for dev) change how the code is organised, never what the design system does. On top of the steps above:
- **Tests pass before:** right after step 4, run the quick suite on the fresh branch before changing anything. If it fails, handle as Blocked ("the tests already fail before the refactor"); never refactor on a failing suite.
- **Tests first:** if the issue's "How the tests cover it" names behaviour without a test, add those tests first and see them pass on the unchanged code.
- **Behaviour stays the same:** no token value, component look, motion, script behaviour or generated page changes, no token, class, state attribute or script function renamed, no version bump, and no existing test loosened or removed (tests may be added or moved, checking the same things). Anything else is a hard stop: a product change nobody asked for.
- **Tests pass after:** the quick suite on the final code, as always.
- The testing comment's things to try are a short smoke check ("nothing visible should change").

## Dependencies

An issue depends on another when its body or comments say so ("Needs #M first", "Depends on #M"). Issue M counts as **built** once its Status is Ready for testing or Done, or it is closed, or it is in a series and waits in Building for the series review (its pull request open; its progress comment says `Next: series review`). It counts as **blocked** if it has the `blocked` label. Anything else (Drafted, Ready for dev, Building, More to do) is **unbuilt**.

A built dependency that isn't merged yet (its pull request still open) doesn't hold an issue back: the issue is built on top of that branch (step 4), and its pull request goes into that branch and merges only after it (the merge step points it at `main` once the one it is built on is merged). A dependency on work in another repo waits until that work is merged there.

Skip an issue whose dependency is blocked or unbuilt. Leave it in its column without a label, and comment once (not again on later runs if your last comment already says the same): "Skipped by /next: needs #M first, which is <blocked / not built yet>." Check this when the issue comes up, not at the start of a batch: a dependency built earlier in the same batch counts as built.

## Blocked

When an issue is blocked (a hard stop, tests that still fail, a problem past the 30-minute time limit, step 8 still failing after round 3, or unclear state found on resume; in either mode): nothing goes to `main`. Keep the work on its branch instead of throwing it away:
- if the state is clear, commit what is there as `WIP issue-N: blocked` and push `issue-N`; if it was unclear, leave the branch exactly as it is;
- `git switch main`, so the next issue starts clean;
- comment on the issue, headed "Blocked", unless your latest comment already says the same. Give ONE plain-language question (at most 3 numbered options, your recommendation and one sentence why) or, for failing tests or checks, a plain explanation of what fails and what you tried. When step 8 caused it, include the last verdict of each agent of the path word for word;
- add the label if it isn't there: `scripts/board.sh label N add blocked`;
- move it back to the column it came from (More to do or Ready for dev) if it isn't there already;
- update the progress comment (`Next: blocked: <one line>`).

The branch stays parked. When the designer removes the label, the next /next continues from it (step 4).

## Batch mode (`/next all`, `/next N`)

Start with step 0 (the merge step and housekeeping, then its checks). Resumed issues come first, then every issue in More to do (board order, top to bottom), then every issue in Ready for dev (top to bottom, small neighbours bundled as in "Bundles of small issues"), with `refactor` issues after all the others. A series follow-up issue filed during the run is taken next. Before each issue, list the board again (step 2), since statuses change as you go, and check `git status --porcelain` is empty and you are on `main`.

**Keep the main session small.** It only holds the queue, the checking agents' verdicts and the final summary. Each issue (or bundle) is built in its own fresh helper agent:

1. **Start a builder**: Agent tool, `subagent_type` `general-purpose`, prompt:
   `You are the builder for Enamel issue #N in a /next batch run. Read CLAUDE.md and .claude/commands/next.md, especially "Decide or block". Never ask the designer and never use the interactive question prompt: decide what a git revert can undo and you would recommend, at the handbook's three levels (only a "decide and flag" choice gets the comment "Decided: ..." and the decided label), and handle a hard stop, tests that still fail, or one problem stuck for about 30 minutes as Blocked. Changes that come from the issue or the design system are in scope; never hardcode a size a token provides. Write the tests the change needs as part of building it, and upgrade the size label yourself if the change grows past its size (next.md "Size and path"). <"It is size S|M|L." | "It is a bundle of #N, #M: one issue at a time, as next.md "Bundles of small issues" says."> Run one plain command at a time (never chain with &&, ; or |), run git from this repo's folder without git -C, and read Kettle Video only with scripts/peek.sh. Pull requests only through scripts/board.sh; direct gh pr commands that change anything are refused. <"This is a new build from <column>." | "This is a resume: continue from the progress comment, then re-run the quick suite.">  Do steps 3 to 7 (or the remaining ones), then stop: you cannot run the checking agents yourself. Reply in at most 5 lines, starting with READY FOR CHECKS or BLOCKED, plus the issue title, its size now (and any upgrade) and any decisions made; a READY FOR CHECKS reply ends with the builder's report line from step 7: "Handed over: commit <short>, quick checks exit code <n>."`
2. **Run the checks** yourself (step 8, the agents of the issue's size, in order), with the same prompts as single mode, ending with the `Handed over:` line from the builder's reply (if it has none, say so in the prompt: `Handed over: no commit or exit code given.`). Use the size from the builder's reply: an upgrade changes the path. On a resume whose checks already passed on the same code, skip them (step 0).
3. **Any FAIL**: send the builder every verdict word for word with SendMessage, asking it to fix them, commit and push checkpoint "fixes round R", and reply READY FOR CHECKS with a new `Handed over:` line for that commit (step 7). Then run the path's agents again. The same limit applies: at most 2 fix rounds.
4. **All PASS**: send the builder the final verdicts (with any "Tidy-ups left") and the number of rounds, asking it to do steps 9 to 11 and reply in one line: `DONE: #N title — pull request #P, branch issue-N, what to try in the style guide` (or "nothing visible yet"), or `WAITING: #N title — pull request #P open, waits for the series review` for a series issue that isn't the last, or `FULL CHECK FAILED: #N title — fixed, READY FOR CHECKS, Handed over: commit <short>, quick checks exit code <n>.` when step 9's full check failed and it fixed the code on `issue-N` without opening the pull request. In that last case, run the path's agents again as the next fix round (the same limit of 2 fix rounds applies), then send this step again.
5. **Last of a series**: after its DONE, run the series review yourself (see "Series"), then move the cards and comment, or file the follow-up issue.
6. **Still FAIL after round 3**, or a "Needs the designer" problem: ask the builder to handle it as Blocked with those verdicts and reply in one line with what the designer needs to answer.

If helper agents aren't available, do the same steps in the main session. If a builder stops without replying, run step 0's checks for that issue and carry on from its progress comment.

For each issue, the steps are the same as in single mode, with these differences:

- **Skip** issues with the `blocked` label, and issues whose dependencies are blocked or unbuilt (see "Dependencies").
- **A hard stop** (step 5), **tests that still fail** or **the time limit** (step 6): handle the issue as **Blocked** and move on to the next issue.
- Skip step 12 per issue; report once at the end instead.

**Never stop to ask.** Every choice is decided or, for a hard stop, becomes Blocked; every failing test or check becomes Blocked; and the run moves on. The only early end is step 0's unclear state on `main`.

**Stop** when no issue is left to take in More to do or Ready for dev (apart from blocked and skipped ones), or when N issues have reached Ready for testing.

**Release check** (`/next all` only, once, if the run's merge step merged anything into `main`): on a clean, up-to-date `main`, run `scripts/test.sh full`, in the foreground with the longest command timeout (it says "already passed" if the merge step's pre-release check already ran on this code). If it passes, say so in the final report. If it fails, find from the commits merged during this run which issue caused it: read the failure, then `git log` and `git show` the run's `Refs #N:` commits. Move that issue to More to do with one plain-language comment headed "Full check failed" (what fails and why that issue), and note in the final report that no `VERSION` may be bumped until full passes again. Never revert or fix it here: the next /next reworks it. If the cause can't be pinned to one issue, comment on each candidate and say so in the report.

**Idle work** is paused in batch mode: once nothing is left to take, after the release check, give the final report and stop. Never run test-writer or refactor-scout from /next; the designer runs idle work with /tidy when they choose.

**Final report**, in plain language, no code or jargon:
- **Merged**: one line per pull request the merge step merged (`#N title`, its commit and any tag), one per pull request not merged and why, and the issues closed; or "nothing".
- **Size and path**: one line per issue built or reworked: `#N title — size, path` (reviewer only, or test-checker, reviewer and full), adding "upgraded from S: <why>", "bundled with #M" or "series <name>" where they apply. Then one line per series review: `Series "<name>" (#A, #B, #C): passed` or `found problems, fixes in #F`.
- **Resumed**: one line per issue picked up from an earlier interruption: `#N title`, which checkpoint it continued from, and where it ended (Ready for testing or blocked). Write "nothing" if none.
- **Ready for testing**: one line per issue (a series' issues only once its review passed; the others are listed as waiting in Building): `#N title`, its pull request and the branch to pick in the launcher's "Try a branch", the new version if any, what to look at in the style guide (or "nothing visible yet"), and what Kettle Video needs to do once it is merged (or "nothing").
- **Decided**: one line per flagged decision made without asking: `#N title` and what was decided. Then: "All labelled decided on the board; reply on the issue to change one." Write "nothing" if none.
- **Blocked**: one line per issue: `#N title`, and what it needs from the designer. Then: "Answer in the issue comments and remove the blocked label; the next /next picks it up."
- **Skipped**: one line per issue: `#N title`, and which issue it is waiting for.
- **Left over** (only when the N limit was reached): how many issues are still waiting in More to do and Ready for dev.
- **Release check** (`/next all` only): the full check passed, or which issue it sent back to More to do and why; or "nothing merged, not run".

Then one line: moving a card to Done approves it, and the next /next merges it.

The `blocked` label is the designer's switch: once they remove it, the issue is picked up again by any /next as normal.
