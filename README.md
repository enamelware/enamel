# Enamel

Enamel is a design system for controller-first apps that feel at home in Steam's Gaming Mode: Steam's own baseline with one accent colour on top, like a thin coat of enamel over steel.

It holds design tokens (CSS custom properties), the rules for using them, and the first components.

Enamel is built with Claude Code from a designer's specs and decisions. [How this repo is built](docs/how-this-repo-is-built.md) explains how the work moves from an idea to a tested release: the planning board, the commands and helper agents, the issue sizes and their checks, and the decision log.

## Use Enamel in a project

Any web page can use Enamel: two stylesheets and one small script, loaded from a content delivery network (CDN) at a pinned version or copied in, with nothing to install and no build step.

- **[Getting started](docs/getting-started.md):** the lines to copy, the smallest page that works, marking focus, switching the accent, motion and look, what Enamel does and leaves to each app, pinning a version, and the browsers it has been tried in. It is also a page of the style guide.
- **[The example page](examples/minimal.html):** one page that loads Enamel from the CDN, with a list, buttons, a toggle, a picker, a toast and a few lines of plain JavaScript that move focus with the arrow keys.
- **The live style guide:** https://enamelware.github.io/enamel/, with every token and component in both looks.
- **The Penpot file:** "Enamel - Design System", for designing screens before they are built. (Penpot link to come.) [Enamel in Penpot](docs/penpot.md) says what it holds.

## The four token groups

All tokens live in [`tokens/enamel.css`](tokens/enamel.css), in one `:root` block, and start with `--en-`. After it come the rules that switch the accent and the look.

- **Group A, Steam baseline.** Greys, status colours, shadows, corner radius, gap, focus space and line height, matched to Steam's Gaming Mode so an Enamel app sits naturally beside it. Labelled *Steam baseline*.
- **Group B, Enamel brand.** The named accents (each a colour and its ink; coral is the default), the active accent with its ink and glow, and the pill radius. Labelled *Enamel*. Switch the accent with `data-en-accent`, and the whole look with `data-en-look`; see the Accents and Looks sections of `DESIGN.md`.
- **Group C, Semantic.** What apps actually use: surfaces, text, focus, status, font, type sizes, font weights, a tight line height, spacing and sizes. These point at Groups A and B. They're labelled *Enamel*, except the type sizes, gutter, inset and sizes, which are matched to Steam's Gaming Mode and labelled *Steam baseline*.
- **Group D, Motion.** Durations, curves, the focused tile's growth and the focus ring's breathing. Each is labelled *Steam baseline* (matched to how Gaming Mode moves) or *Enamel*. The components use them; reduced motion is described in the Motion section of `DESIGN.md`.

## Using it in an app

1. Copy `tokens/enamel.css` and `DESIGN.md` into the app.
2. Note the copied version (from [`VERSION`](VERSION), currently 0.23.0) next to them, for example in a comment at the top of the copied CSS or in the app's README.
3. Link `enamel.css` before the app's own styles. Use only the Group C tokens, and follow the rules in `DESIGN.md`.
4. To use the components, also copy [`components/enamel-components.css`](components/enamel-components.css) and link it after `enamel.css`.
5. For the picker dialog, the toast and the top bar, also copy [`components/enamel-components.js`](components/enamel-components.js) and load it after the stylesheets. Apps with their own key handling should read the "Behaviour script" part of `DESIGN.md`.

## Versions and tags, for apps

Every released version has an annotated git tag named `v` plus the version, for example `v0.11.1`. A version counts as released only when its `CHANGELOG.md` entry is written and its tag is pushed; work in progress on `main` is never a release, even when `VERSION` already shows the next number. Each changelog entry says which apps should adopt it and when. Pushed tags are never moved or deleted. The history starts at 0.11.1, the first tag; older versions are listed in `CHANGELOG.md` but have no tags.

- **Files at a given tag:** in a clone, `git fetch --tags origin`, then `git show v0.11.1:DESIGN.md` prints one file as it was at that version, and `git archive v0.11.1 tokens components DESIGN.md VERSION LICENSE NOTICE.md | tar -x -C <folder>` writes those files into a folder.
- **The newest tag:** `git ls-remote --tags --sort=-v:refname origin "v*"` lists the tags on GitHub, newest first (ignore lines ending in `^{}`); in a clone, `git tag --list "v*" --sort=-v:refname` does the same.
- **Files to download:** from 0.17.0 on, each version's GitHub release carries `enamel.css`, `enamel-components.css`, `enamel-components.js` and the tokens as JSON, `enamel-tokens.json`. [Release files](docs/release-files.md) describes them and the JSON's layout.
- **An app's check** compares its copy with the files at the tag for the version it records. It fails only when the copy differs from that tag. When a newer tag exists it at most warns, so an app is never failed by work in progress here or by a release it hasn't adopted yet.

## Components

`components/enamel-components.css` has twelve components, in plain CSS: hint bar, tabs, list row, tile, button, toggle, progress, side menu, action bar, top bar, picker dialog and toast. The picker, the toast and the top bar get their behaviour from `components/enamel-components.js`. Class names start with `en-`. State comes from standard attributes (`aria-selected`, `aria-pressed`, `aria-current`, `disabled`), and focus shows on keyboard focus or on `data-focused="true"`. DESIGN.md Part 3 lists each one's classes and states.

Components move on their own (focus, state changes) and honour reduced motion; see the Motion section of `DESIGN.md`.

Token names are version 0 and may change until Kettle Video ships, so an app checks `CHANGELOG.md` and `DECISIONS.md` when it updates. [`MIGRATION.md`](MIGRATION.md) lists every name from before the move to the `en` prefix next to its new name, file names included.

## Who uses this

- Kettle Video, the first app built on Enamel, uses this system through an unmodified copy in its `vendor/enamel/` folder. Its repo is public.
- Apps update by re-running their own sync script after a new VERSION here. Nothing in this repo reaches into an app.
- Nothing in this repo edits an app's files.
- Renaming or removing a token, a component class or a state attribute breaks apps, so what would break is reported before any such change is made.
- Gaps found while building an app are fixed here, then the app re-syncs. Apps never style around a missing part: they file the gap as its own issue here, labelled `gap`.

## Style guide

To browse the style guide, open the published site at https://enamelware.github.io/enamel/. It shows the same pages the launcher opens, served from `main` with GitHub Pages.

To work on Enamel, open the style guide with the Enamel style guide launcher, never by double-clicking the html files.

The launcher is a shortcut called "Enamel style guide". It runs `tools/serve.py`, which serves this repo to the same machine only (127.0.0.1) and opens the page in the browser. Closing the launcher's terminal window stops the server.

The launcher can also show an issue's branch before it reaches `main`: press Enter in its window (or open the "Try a branch" address it prints) and pick a branch. The branch is shown from one separate copy in a folder next to the repo folder, brought up to the branch's latest pushed commit each time it is picked, and every page then carries a strip naming the branch. "Back to main" shows the repo folder again. The repo folder, its branch and its files never change, so apps that copy Enamel from it never see a branch. Branches fetched before can still be tried offline.

Without the launcher, anyone with a copy of the repo can do the same: run `python3 tools/serve.py` from the repo's folder (Python 3, nothing to install) and open the page it prints if no browser opens by itself. `python3 tools/serve.py --no-open` only serves and prints the address. Ctrl+C stops it.

The pages are served rather than opened as files because a sandboxed Firefox (for example a Flatpak install) can't read `tokens/enamel.css` from a page opened as a file, so a double-clicked page shows up unstyled.

It has eight pages, with the same left menu on each:

- [`docs/overview.html`](docs/overview.html), the overview (written by hand).
- [`docs/how-to-read.html`](docs/how-to-read.html), How to read this guide, made from the glossary [`docs/glossary.json`](docs/glossary.json): how the token tables, the component sections, the motion demos and the switches work, and what every term, value format and label in the guide means.
- [`docs/getting-started.html`](docs/getting-started.html), the Getting started page, made from the guide [`docs/getting-started.md`](docs/getting-started.md): how to add Enamel to any web page.
- [`docs/index.html`](docs/index.html), the token reference: every token with its value, a sample and where it came from, plus contrast results and the rules.
- [`docs/components.html`](docs/components.html), the Components page: every component in every state, with the HTML to copy.
- [`docs/motion.html`](docs/motion.html), the Motion page: every motion token with a demo, focus moving along tiles and rows, working controls, and the same focus demo in reduced motion.
- [`docs/resize.html`](docs/resize.html), the Resize page: every component in a frame that resizes by dragging its corner, and a row of fixed frames from the smallest supported box to very wide, each labelled by its width.
- [`docs/artwork.html`](docs/artwork.html), the App artwork page: the five Steam library images the app artwork kit renders, shown for an invented example app with the safe areas drawn over them, what an app provides and the one command that renders its set.

Each page's menu is written with that page already marked, so it works without scripts. The menu's layout is in `docs/site.css`; `docs/site.js` marks the section in view while scrolling, runs the accent, look, motion and lighter fallback switches at the bottom of the menu, and runs the Motion page demos.

## Other files

- `DESIGN.md`: tokens and rules for people and AI coding tools.
- `DECISIONS.md`: why things are the way they are.
- `docs/how-this-repo-is-built.md`: how the work is planned, built and checked.
- `docs/penpot.md`: Enamel's Penpot file, its rules, and how to set up and use the export tool.
- `docs/release-files.md`: the files each GitHub release carries, the layout of the tokens as JSON, and the release steps.
- `examples/minimal.html`: the example page the getting-started guide describes, loading Enamel from the CDN.
- `CHANGELOG.md`: what changed in each version.
- `LICENSE` and `NOTICE.md`: the licence and the notice that goes with it.
- `tools/`: scripts (system Python, standard library only).
  - `build_design_md.py` regenerates the token tables and the Glossary section in `DESIGN.md`.
  - `build_styleguide.py` regenerates `docs/how-to-read.html` (from the glossary `docs/glossary.json`, with `glossary_page.py`), `docs/index.html`, `docs/components.html` (whose examples live in `components_page.py`), `docs/motion.html` (from `motion_page.py`), `docs/resize.html` (from `resize_page.py`), `docs/artwork.html` (from `artwork_page.py`, with the example images it renders with `build_artwork.py`) and `docs/getting-started.html` (from the guide `docs/getting-started.md`, with `getting_started_page.py`), writes the left menu into `docs/overview.html` between its menu markers, and writes the version from `VERSION` into the header comments of the two stylesheets. On every page it writes, `glossary_links.py` links the first use of each glossary term to its entry and adds the line leading to How to read this guide; the hand-written overview has both added by hand, and `check_guide.py` fails if any page misses one. The page frame the Components, Motion, Resize and App artwork pages share, and the text-escaping helper most page builders use, are in `page_frame.py`.
  - `check_guide.py` checks the style guide and components: pages, menu, colours, sizes, contrast and motion, and that nothing in the tokens, components, style guide, `DESIGN.md` or this README names a device, an aspect ratio or a screen size. With `browser_check.py` it also loads every page in the device's Firefox, in full and in reduced motion.
  - `check_accent.py` says in plain words whether any accent and its ink pass the accent check, for example `python3 tools/check_accent.py EE8A72 0E141B`.
  - `release_check.py`, run by `check_guide.py`, fails if anything that would be published holds Steam's own names or anything personal (personal paths, email addresses, Steam IDs, secrets); it allows a GitHub noreply address. Its public-text check also fails on what the "Public writing" rule in `CLAUDE.md` rules out and a pattern can find: home folder paths, "owner" wording, the old account name, the commit form of that noreply address (the one git records as a commit's author), claude.ai links, and links to private repos or the private planning board.
  - `serve.py` serves the repo locally and opens the style guide (used by the launcher).
  - `penpot_export.py` makes a `.penpot` copy of the "Enamel - Design System" file through Penpot's API, and `--check` says whether that copy is there for this version and newer than the file's last change. It needs a Penpot access token in the environment, which is never kept in the repo; the export is attached to the GitHub release by hand.
  - `getting_started_shots.py` takes the getting-started guide's two screenshots of the example page, in the Enamel look and the baseline look, in the device's Firefox; it is run by hand when the look changes.
  - `release_files.py` builds the files each GitHub release carries, the tokens as JSON included; on its own it is a dry run that shows what the next release would carry and publishes nothing, and `publish <version>` publishes a tagged version's release with GitHub's `gh` command.

## Licence

MIT. See [`LICENSE`](LICENSE). [`NOTICE.md`](NOTICE.md) covers the values matched to Steam's Gaming Mode, trademarks, and the Enamel and Kettle names and the Kettle wordmark, which the licence does not cover.

Enamel is not affiliated with Valve. Steam and Steam Deck are trademarks of Valve Corporation.
