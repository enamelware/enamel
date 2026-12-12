# Release files

Each GitHub release of Enamel, from 0.17.0 on, carries Enamel's files ready to download, so a project can use Enamel without copying the repo and without a content delivery network (CDN). Versions tagged before 0.17.0 have no release files.

## What each release carries

| File | What it is |
|---|---|
| `enamel.css` | The tokens stylesheet, `tokens/enamel.css` as it is at the version's tag |
| `enamel-components.css` | The components stylesheet, `components/enamel-components.css` as it is |
| `enamel-components.js` | The behaviour script, `components/enamel-components.js` as it is |
| `enamel-tokens.json` | The tokens as JSON, made from `tokens/enamel.css` and never written by hand (below) |

The release's notes are the version's entry in [`CHANGELOG.md`](../CHANGELOG.md). Enamel is released under the MIT licence: each stylesheet and the script start with the copyright and licence header, and the JSON names them in its `copyright`, `license` and `notice` fields. [`LICENSE`](../LICENSE) and [`NOTICE.md`](../NOTICE.md) are in the repo, and in the source archives GitHub adds to every release.

A release may also carry the Penpot file as a `.penpot` export, attached by hand (below).

## The tokens as JSON

`enamel-tokens.json` is for tools that read JSON rather than CSS. It holds every token in `tokens/enamel.css`, with the same name and the same value, in the same order. This section is the one place its layout is described.

```json
{
  "name": "Enamel",
  "version": "0.17.0",
  "format": 1,
  "license": "MIT",
  "copyright": "Copyright (c) 2026 Mario Carabotta",
  "notice": "Released under the MIT licence; LICENSE and NOTICE.md are in https://github.com/enamelware/enamel.",
  "layout": "https://github.com/enamelware/enamel/blob/main/docs/release-files.md",
  "source": "tokens/enamel.css",
  "groups": [
    {
      "key": "A",
      "title": "Steam baseline (matched to Steam's Gaming Mode)",
      "tokens": [
        { "name": "--en-grey-1", "value": "#DCDEDF", "source": "Steam baseline" }
      ]
    }
  ],
  "looks": {
    "baseline": { "--en-radius-face": "var(--en-radius)" }
  }
}
```

- `version` is the Enamel version; `format` is the version of this layout, which goes up only when the layout itself changes.
- `groups` are the four token groups, A to D, in the tokens file's order, each with its `key`, its `title` and its `tokens`.
- Each token has its `name` (always starting `--en-`), its `value` exactly as the tokens file writes it, and its `source`: `Steam baseline` or `Enamel`, as on the token reference. A value can point at another token, as in `var(--en-grey-1)`, just as in CSS.
- `looks` holds each look besides Enamel's own: the tokens it gives another value, with that value. The accent is switched by name, so the named accents are ordinary tokens.

Building the file twice from the same tokens gives the same file.

## The tool

`tools/release_files.py` builds the four files and publishes a release. With no arguments it is a dry run:

```
python3 tools/release_files.py
```

It builds the files for the version in `VERSION` into `exports/release-<version>/` (the `exports` folder is ignored by git; `--out` picks another folder), then shows the version, the notes and each file it would publish. It publishes nothing.

```
python3 tools/release_files.py publish 0.17.0
```

publishes the version's GitHub release with the `gh` command. It stops with a plain message, and publishes nothing, when the version isn't the one in `VERSION`, has no changelog entry, has no tag on GitHub, differs from its tag, or already has a release. A release is only added to the tag the release step already made: the tool never makes, moves or deletes a tag, and never replaces a release.

## How a version is released

1. The merge step of the issue that finishes a version runs the full checks on `main`, then tags the version ([how this repo is built](how-this-repo-is-built.md)).
2. Once the tag is on GitHub, `python3 tools/release_files.py publish <version>` publishes the release, run on `main`. It is meant as the command the workflow settings name to run after a release (`releases.afterRelease` in `.claude/enamelware.json`), so that the merge step runs it; until the settings name it, it is a manual step, run right after the tag is pushed. A failure there is reported on the issue and never undoes the tag.
3. **The Penpot export** is then attached by hand: `python3 tools/penpot_export.py` writes `exports/enamel-design-system-<version>.penpot` and `python3 tools/penpot_export.py --check` says whether it is up to date ([penpot.md](penpot.md), "The .penpot export"). It is uploaded to the version's release on GitHub's releases page, next to the four files.

4. **The getting-started guide and the example page** load Enamel from jsDelivr at a released version, by the full id of the commit its tag points at, which exists only once the version is tagged, so they always load the newest version released before the one being built. The first issue that moves `VERSION` past a release moves `docs/getting-started.md` and `examples/minimal.html` to that release: the commit id in every CDN line (`git rev-parse "v<version>^{commit}"` prints it), and the version and tag named in their text. `tests/test_getting_started.py` fails until both load it, and when they load a commit that isn't the named version's tag or load different versions; `tests/getting_started_check.py` then loads the example from the CDN.

Versions tagged before this tool get no release unless one is asked for in an issue.
