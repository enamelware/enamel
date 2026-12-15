# How this repo is built

Enamel is built with [Claude Code](https://www.anthropic.com/claude-code), Anthropic's coding agent, working from a designer's specs and decisions. The designer decides what Enamel should be and how it should look and behave, writes that down as ideas and specs, and tests every finished change in the style guide before it reaches `main`. Claude Code turns the specs into issues, builds them, checks them and records what it decided along the way. This page explains how that work moves, for a curious designer or developer reading the repo.

The commands and the helper agents described below come from the public [Enamelware handbook](https://github.com/enamelware/handbook), a Claude Code plugin that every Enamelware repo shares. What is specific to Enamel is in this repo: [`CLAUDE.md`](../CLAUDE.md) holds its rules, and [`.claude/enamelware.json`](../.claude/enamelware.json) holds its workflow settings.

## The planning board

Every piece of work is a GitHub issue in this repo and a card on a planning board. The board itself is private; the issues are public. A card moves through six columns:

- **Drafted**: an idea written up as an issue, waiting for the designer to read it and leave notes.
- **Ready for dev**: approved by the designer and waiting to be built, top of the column first.
- **Building**: being built on its own branch, with one progress comment on the issue that is kept up to date.
- **More to do**: tested by the designer and sent back with feedback; these are built again before anything new.
- **Ready for testing**: built and checked, with its pull request open but not merged; waiting for the designer to try it in the style guide.
- **Done**: tested and approved by the designer; the next run merges it into `main` and closes the issue.

Moving a card to Done is the approval. Nothing else merges a change or closes an issue.

## The commands

Three commands drive the work. Each is a written set of steps in the [handbook](https://github.com/enamelware/handbook).

- **/enamelware:draft** turns an idea or spec into one or more issues in Drafted. It splits an idea that holds several features into separate issues (a series), labels each with a size, and builds nothing.
- **/enamelware:next** first merges what the designer approved: the pull request of every card moved to Done goes into `main` as one commit, and its issue is closed. Then it resumes anything interrupted, and takes the top card from More to do, or else from Ready for dev. It builds on a branch named after the issue, runs the checks the issue's size calls for, opens a pull request only when they pass, and moves the card to Ready for testing with a comment naming the branch and listing what to try. `/enamelware:next all` works through every waiting issue in a row and stops when none is left; `/enamelware:next 3` stops after three.
- **/enamelware:tidy** is idle work, run only when the designer chooses (`/enamelware:tidy deep` gives refactor-scout a stronger model): it adds missing tests or fixes docs that no longer match the code, and proposes refactors as new Drafted issues for the designer to approve.

While building, Claude Code never stops to ask. A choice that can be undone and has a clear best option is made, at the three levels of the Enamelware handbook's decisions skill. Most choices, such as how code is arranged, which test cases to write or how a doc is worded, are simply made. The ones someone may disagree with, such as a default the spec didn't give or a small visible detail needed to meet it, are written on the issue as "Decided: …, Why: …", with the `decided` label, so the designer can review those together. Only the hard stops of the Enamelware handbook stop the work, such as a new dependency or licence question, anything that can't be undone, a product change nobody asked for, a spec that can be read two ways that would look different, security or privacy: the issue then gets one plain question with numbered options and a recommendation, and the `blocked` label, and the run moves on.

## Testing before main

Nothing reaches `main` until the designer has tried it. `main` is what apps copy Enamel from and what the published style guide shows, so an untested change there would reach both.

1. A finished build waits as an open pull request on its own branch, and its card moves to Ready for testing.
2. The designer opens the style guide with the launcher's "Try a branch" and picks that branch. The launcher shows it from a separate copy next to the repo's folder, with a strip naming the branch on every page, so the folder apps copy from stays on `main`. "Back to main" returns to it.
3. A change sent back to More to do is fixed on the same branch, and the fixes join the same pull request.
4. Moving the card to Done approves it. The next /enamelware:next brings the branch up to date with `main`, runs the quick checks again, merges the pull request as one commit and closes the issue. A new version is released (tagged) only there, after the full checks pass on `main`.
5. An issue built on another that isn't merged yet starts from that issue's branch, and merges after it. The issues of a series are built on top of each other, reviewed together, then tested and merged in order.

## The helper agents

Each issue is built and checked by separate agents, so the one that wrote a change is never the only one that checked it. Their instructions are in the [handbook](https://github.com/enamelware/handbook).

- **builder** builds the issue and writes the tests it needs.
- **fixer** fixes what the checks found.
- **finisher** opens the pull request and writes the testing comment, once every check has passed.
- **reviewer** checks the change against the issue and the rules, fixes small tidy-ups itself, and says PASS or FAIL with a numbered list of real problems.
- **test-checker** checks, on larger issues, that every point of the issue is covered by a test that would fail if the feature broke, and adds any that are missing.
- **test-writer** adds missing tests and fixes out-of-date docs during idle work.
- **refactor-scout** reads the code during idle work and proposes the most worthwhile refactors as issues. It changes nothing itself.

## Sizes and checks

/enamelware:draft labels every issue with a size, and the size decides how it is checked.

| Size | What it is | Checks before the pull request opens |
|---|---|---|
| S | One small change, about three files or fewer (tests, the decision log, the changelog, the version file and generated pages don't count), no new component or style guide page, nothing in the tokens, data formats or settings format | the reviewer, and the quick checks |
| M | One feature, or one component or style guide page | the reviewer, and the quick checks |
| L | Several components or pages, or a change across the design system | test-checker, then the reviewer, the quick checks, and the full checks once |

The quick checks run the unit tests, rebuild the generated pages to see nothing was edited by hand, check that every colour and size comes from a token, check contrast, and open the style guide pages the change touches in Firefox, in full and reduced motion. The full checks open every page, in four motion modes and with a larger font, and run every browser check. They also run before any new version is released, on `main` once the issues that make it are merged, since apps only take released versions.

A failed check sends the issue to the fixer; after two rounds of fixes that still fail, the issue is blocked with an explanation. An issue that turns out bigger than its label is moved up a size and takes the bigger path. Small neighbouring issues in the same area are built together on one branch and one pull request, which merges once all their cards are in Done, and the issues of a series get one more review of their combined change once the last one is built.

## The Penpot export

Enamel's Penpot file, described in [penpot.md](penpot.md), goes with each release as a .penpot export that anyone can open in Penpot. `tools/penpot_export.py` makes it through Penpot's API, signed in with an access token that is read from the environment and never kept in the repo, and names it after the version. `tools/penpot_export.py --check` flags a version whose export is missing, or older than the last change to the Penpot file. The export is attached to the GitHub release by hand. This tool and the release files tool below are the Enamel tools that talk to an outside service, and the automated checks never let either of them do so. The one automated check that goes online is the Getting started check in the full checks: it loads the example from jsDelivr and opens the guide's links to GitHub and other public pages, and reports "NOT RUN" for those parts when there is no connection.

## Release files

Each GitHub release carries Enamel's files ready to download: the two stylesheets, the script and the tokens as JSON. `tools/release_files.py` builds them, shows in a dry run what a release would carry, and publishes the release once the version is tagged, as the step that follows the tag. [release-files.md](release-files.md) describes the files, the JSON's layout and the release steps.

## The decision log

[`DECISIONS.md`](../DECISIONS.md) records why things are the way they are: each real design decision, with its date and reason. The "Decided" comments on issues are the day-to-day record; the ones that shape the design system are copied into the log. [`CHANGELOG.md`](../CHANGELOG.md) records what changed in each version, and which apps should adopt it and when.

## Public writing

Everything in this repo is written for a stranger to read: in the project's voice, with nothing private in it and only invented examples. The rule is the "Public writing" section of [`CLAUDE.md`](../CLAUDE.md), and a check in the quick checks catches the patterns it can, such as personal paths and links to private places.

## Gaps found by apps

When an app built on Enamel needs something Enamel lacks, the app doesn't style around it. The gap becomes an issue of its own here, in Drafted, labelled `gap` and linked to the app's issue that waits for it, and is fixed like any other issue.
