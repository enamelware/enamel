#!/usr/bin/env python3
# Copyright (c) 2026 Mario Carabotta
# SPDX-License-Identifier: MIT
"""The files each GitHub release of Enamel carries, and the step that publishes them.

    python3 tools/release_files.py                  a dry run: builds the files for the
                                                    version in VERSION and shows what its
                                                    release would carry; publishes nothing
    python3 tools/release_files.py publish 0.17.0   publishes the GitHub release of a
                                                    version that is already tagged
    --out FOLDER                                    another folder than exports/release-<version>/

The four files are the tokens stylesheet, the components stylesheet and the
script, each copied as it is (each carries its own licence header), and the
tokens as JSON, made from tokens/enamel.css and never written by hand. The
JSON's layout is described in docs/release-files.md, the one place it is kept.

Publishing stops with a plain message, and publishes nothing, when the
version isn't the one in VERSION, has no CHANGELOG.md entry, has no tag on
GitHub, differs from its tag, or already has a release. Otherwise it adds a
release to the existing tag (gh release create --verify-tag, so a tag is
never made or moved here), titled "Enamel <version>", with the changelog
entry as its notes and the four files attached. It is run on main once the
version is tagged (docs/release-files.md, "How a version is released"). The Penpot
export is attached by hand afterwards (docs/release-files.md).

Exits 0 when done, 1 when it stopped. Standard library only, with git and
GitHub's gh command for publishing.
"""
import argparse, json, os, re, subprocess, sys, tempfile
import enamel_tokens as en

ROOT = en.ROOT
REPO_URL = "https://github.com/enamelware/enamel"
LAYOUT_DOC = "docs/release-files.md"
FORMAT = 1  # the JSON layout's version; it goes up only when the layout changes
JSON_NAME = "enamel-tokens.json"
# (the repo's copy, the name on the release)
COPIES = [("tokens/enamel.css", "enamel.css"),
          ("components/enamel-components.css", "enamel-components.css"),
          ("components/enamel-components.js", "enamel-components.js")]
# What must be the same as at the tag before a release goes out.
SAME_AS_TAG = [src for src, _ in COPIES] + ["VERSION", "CHANGELOG.md"]
NOTHING = "Nothing was published."


class Stop(Exception):
    """A plain message saying why nothing was published."""


def run(cmd, root=ROOT):
    """(exit code, output, error output) of a command run in the repo's folder."""
    try:
        r = subprocess.run(cmd, cwd=root, capture_output=True, text=True, stdin=subprocess.DEVNULL)
    except OSError as e:
        return 127, "", f"{cmd[0]} could not be run: {e.strerror or e}"
    return r.returncode, r.stdout, r.stderr


def read(root, rel):
    with open(os.path.join(root, rel), encoding="utf-8") as f:
        return f.read()


def version(root=ROOT):
    return read(root, "VERSION").strip()


def changelog_entry(ver, root=ROOT):
    """The version's CHANGELOG.md entry as {"date", "kind", "notes"}, or None.
    The notes are the entry without its heading."""
    text = read(root, "CHANGELOG.md")
    head = re.compile(rf"^## {re.escape(ver)}, (\d{{4}}-\d\d-\d\d)(?: \(([a-z]+)\))?[ \t]*$", re.M)
    m = head.search(text)
    if not m:
        return None
    nxt = re.compile(r"^## ", re.M).search(text, m.end())
    notes = text[m.end():nxt.start() if nxt else len(text)].strip()
    if not notes:
        return None
    return {"date": m.group(1), "kind": m.group(2), "notes": notes + "\n"}


def copyright_line(css_text):
    m = re.search(r"Copyright \(c\) [^\n*]+", css_text)
    if not m:
        raise Stop(f"tokens/enamel.css has no copyright line in its header. {NOTHING}")
    return m.group(0).strip()


def tokens_json(root=ROOT):
    """The tokens as JSON text: every token in tokens/enamel.css with its value, in file order."""
    path = os.path.join(root, "tokens", "enamel.css")
    groups = en.load(path)
    data = {
        "name": "Enamel",
        "version": version(root),
        "format": FORMAT,
        "license": "MIT",
        "copyright": copyright_line(read(root, "tokens/enamel.css")),
        "notice": f"Released under the MIT licence; LICENSE and NOTICE.md are in {REPO_URL}.",
        "layout": f"{REPO_URL}/blob/main/{LAYOUT_DOC}",
        "source": "tokens/enamel.css",
        "groups": [{"key": g["key"], "title": g["title"],
                    "tokens": [{"name": t["name"], "value": t["value"], "source": t["label"]} for t in g["tokens"]]}
                   for g in groups],
        "looks": en.looks(path),
    }
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


def contents(root=ROOT):
    """[(name on the release, text, where it comes from)] for the four files."""
    out = [(name, read(root, src), f"{src}, as it is") for src, name in COPIES]
    out.append((JSON_NAME, tokens_json(root), "made from tokens/enamel.css"))
    return out


def build(out, root=ROOT):
    """Writes the four files into the folder out; returns [(path, where it comes from)]."""
    os.makedirs(out, exist_ok=True)
    written = []
    for name, text, origin in contents(root):
        path = os.path.join(out, name)
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(text)
        written.append((path, origin))
    return written


def default_out(ver, root=ROOT):
    return os.path.join(root, "exports", f"release-{ver}")


def entry_or_stop(ver, root=ROOT):
    entry = changelog_entry(ver, root)
    if not entry:
        raise Stop(f"{ver} has no entry in CHANGELOG.md (a heading \"## {ver}, <date>\" with text under it). "
                   f"Write it first. {NOTHING}")
    return entry


def dry_run(out=None, root=ROOT):
    """The dry run's report, after building the files. Publishes nothing."""
    ver = version(root)
    entry = entry_or_stop(ver, root)
    out = out or default_out(ver, root)
    written = build(out, root)
    tokens = json.loads(tokens_json(root))
    count = sum(len(g["tokens"]) for g in tokens["groups"])
    lines = [f"Dry run: nothing is published.",
             f"Version: {ver}, from VERSION. Its release would go on the tag v{ver}, titled \"Enamel {ver}\".",
             f"Notes, the CHANGELOG.md entry of {entry['date']}:", ""]
    lines += ["    " + l if l else "" for l in entry["notes"].splitlines()]
    lines += ["", f"Files, built in {os.path.relpath(out, root)}:"]
    for path, origin in written:
        lines.append(f"  {os.path.basename(path):<24}{os.path.getsize(path):>8} bytes  {origin}")
    looks = ", ".join(f"the {len(v)} values the {k} look changes" for k, v in tokens["looks"].items())
    lines += [f"{JSON_NAME} holds all {count} tokens" + (f", and {looks}." if looks else "."),
              f"Publishing checks that v{ver} is on GitHub, matches these files and has no release yet.",
              f"The Penpot export is attached by hand afterwards: {LAYOUT_DOC}, \"The Penpot export\"."]
    return "\n".join(lines)


def tag_on_github(tag, root=ROOT):
    code, out, err = run(["git", "ls-remote", "--tags", "origin", f"refs/tags/{tag}"], root)
    if code != 0:
        raise Stop(f"GitHub can't be reached to see whether {tag} is there ({err.strip() or code}). {NOTHING}")
    return bool(out.strip())


def differs_from_tag(tag, root=ROOT):
    """The files that aren't the same here as at the tag."""
    differ = []
    for rel in SAME_AS_TAG:
        code, out, err = run(["git", "show", f"{tag}:{rel}"], root)
        if code != 0:
            raise Stop(f"{tag} can't be read in this copy of the repo; git fetch --tags origin brings it. {NOTHING}")
        if out != read(root, rel):
            differ.append(rel)
    return differ


def has_release(tag, root=ROOT):
    code, _, err = run(["gh", "release", "view", tag, "--json", "tagName"], root)
    if code == 0:
        return True
    if "release not found" in err:
        return False
    raise Stop(f"GitHub can't say whether {tag} already has a release ({err.strip() or code}). {NOTHING}")


def publish(ver, out=None, root=ROOT):
    """Publishes the version's release; returns its address. Raises Stop when it can't."""
    tag = f"v{ver}"
    here = version(root)
    if ver != here:
        raise Stop(f"{ver} isn't the version in VERSION, which is {here}. {NOTHING}")
    entry = entry_or_stop(ver, root)
    if not tag_on_github(tag, root):
        raise Stop(f"{ver} has no tag: {tag} isn't on GitHub. A release only goes on a version that is "
                   f"already tagged. {NOTHING}")
    differ = differs_from_tag(tag, root)
    if differ:
        raise Stop(f"These files aren't the same here as at {tag}: {', '.join(differ)}. Publish from main as "
                   f"tagged. {NOTHING}")
    if has_release(tag, root):
        raise Stop(f"{ver} already has a release on GitHub. A release is never replaced here. {NOTHING}")
    out = out or default_out(ver, root)
    files = [path for path, _ in build(out, root)]
    fd, notes = tempfile.mkstemp(prefix="enamel-notes-", suffix=".md")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(entry["notes"])
        code, stdout, err = run(["gh", "release", "create", tag, "--verify-tag", "--title", f"Enamel {ver}",
                                 "--notes-file", notes, *files], root)
    finally:
        os.remove(notes)
    if code != 0:
        raise Stop(f"GitHub didn't publish the release of {ver}: {err.strip() or code}. Check the releases page "
                   f"before trying again.")
    return stdout.strip()


def main(argv=None):
    parser = argparse.ArgumentParser(description="Build Enamel's release files, and publish a tagged version's release.")
    parser.add_argument("step", nargs="?", choices=["publish"], help="publish the release (default: a dry run)")
    parser.add_argument("version", nargs="?", help="the version to publish, for example 0.17.0")
    parser.add_argument("--out", metavar="FOLDER", help="the folder for the files (default: exports/release-<version>)")
    args = parser.parse_args(argv)
    try:
        if args.step is None:
            if args.version:
                parser.error("a version is only given with publish")
            print(dry_run(args.out))
            return 0
        if not args.version or not re.fullmatch(r"\d+\.\d+\.\d+", args.version):
            raise Stop(f"Give the version to publish, for example: python3 tools/release_files.py publish "
                       f"{version()}. {NOTHING}")
        address = publish(args.version, args.out)
        print(f"Published the release of {args.version}" + (f": {address}" if address else "."))
        print(f"Attach the Penpot export by hand: {LAYOUT_DOC}, \"The Penpot export\".")
        return 0
    except (Stop, en.TokenError) as e:
        print(str(e), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
