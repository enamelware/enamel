# Copyright (c) 2026 Mario Carabotta
# SPDX-License-Identifier: MIT
"""The release check (#19): nothing taken from Steam's files and nothing
personal goes public. Standard library only.

It reads every file that would be published (tracked or new, not ignored)
and fails on:
  - a reference folder;
  - a screenshot or other image, as a file or written into a page as a
    picture, unless it is one of the style guide's own assets (ASSETS) or a
    design snapshot's PNG in docs/designs/ (DESIGN_IMAGE), looked at by a
    person or Claude Code before it is saved, since no check reads pictures. The
    speckle is drawn in the tokens as a small SVG, which is allowed;
  - a name starting with Steam's variable prefix or its system or colour
    names;
  - the words for taking values out of Steam's files;
  - a Steam client version;
  - code that opens a debug connection to the Steam client (its debug port,
    its page list, or its debugger's commands). The browser check's own
    headless Firefox is not the Steam client and is allowed;
  - a tracked local settings file or CLAUDE.local.md;
  - a home folder or removable drive path, an email address other than the
    GitHub noreply address, a Steam ID or Steam user folder, a device's own
    login name, and anything that looks like a token, key or password.

Some patterns would match their own text, so they are built from parts.
Used by check_guide.py and tests/test_release_rules.py.

The public-text check (#23) reads the same published files for what the
"Public writing" section of CLAUDE.md rules out: a home folder path written
with a tilde, the project's owner named by role, the old account name, a
commit email address (the GitHub noreply address), a claude.ai link, and a
link to a private repo or to the private planning board. Every published
file counts, CLAUDE.md and .claude/ included; the few lines that need such
a text to work are listed in PUBLIC_TEXT_ALLOWED with the reason, and only
those exact lines pass. Any other finding is a failure: the rewrite in the
project voice (#24) cleared the text written before the rule. Used by
check_guide.py and tests/test_public_text.py.
"""
import json, os, re, subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# The style guide's own image files, as repo paths: the App artwork page's
# invented example app (#44), its motif drawn here and its five images
# rendered by tools/build_artwork.py, and the getting-started guide's two
# screenshots of Enamel's own example page (#60), taken by
# tools/getting_started_shots.py. Nothing else; the speckle is an SVG
# written into tokens/enamel.css by tools/build_speckle.py.
ASSETS = {"docs/artwork/example/motif.svg"} | {
    f"docs/artwork/example/{kind}.png" for kind in ("capsule", "wide-capsule", "hero", "logo", "icon")} | {
    f"docs/getting-started/{look}-look.png" for look in ("enamel", "baseline")}
# A design snapshot's board (#87): a PNG right inside its own folder in docs/designs/.
DESIGN_IMAGE = re.compile(r"docs/designs/[a-z0-9-]+/[a-z0-9-]+\.png")
IMAGE_EXT = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".avif", ".heic", ".tif", ".tiff", ".ico", ".svg")
LOCAL_FILES = (".claude/settings.local.json", "CLAUDE.local.md")
NOREPLY = re.compile(r"\d+\+enamelware@users\.noreply\.github\.com$")

GP = "g" + "p"
EXTRACT = "extract" + "ed"
VALVE_VARS = "Valve" + "['’]s variables"
DEBUG_PORT = "80" + "80"

PATTERNS = [
    ("Steam's variable names", re.compile(rf"(?<![\w-])--{GP}[A-Za-z0-9_-]|\b{GP}(?:System|Color)")),
    ("words for taking values out of Steam's files", re.compile(rf"\b{EXTRACT}\b|{VALVE_VARS}", re.I)),
    ("a Steam client version", re.compile(r"\bsteam\s+client\s+(?:version\s+|build\s+)?\d{4,}|\bclient\s+version\s*[:=]?\s*\d"
                                          r"|\bbuild\s?id\s*[:=]\s*\d{6,}", re.I)),
    ("a debug connection to the Steam client", re.compile(
        rf"(?:127\.0\.0\.1|localhost):{DEBUG_PORT}\b|remote-debugging-" + "address"
        + r"|cef-enable-" + "debugging|steam" + r"webhelper|/json/(?:list|version)\b"
        + r"|[\"'](?:Runtime|Page|CSS|DOM|Target|Network)\.[a-z]\w+[\"']")),
    ("a home folder path", re.compile(r"(?:/home|/var/home|/Users)/[a-z_][\w.-]*|[A-Z]:\\\\?Users\\\\?\w"
                                      r"|/run/media/(?!\*)[\w.-]+")),
    ("a Steam ID or Steam user folder", re.compile(r"\b7656119\d{10}\b|\bSTEAM_[0-5]:[01]:\d+|\[U:1:\d+\]"
                                                   r"|userdata/\d+|\.local/share/" + r"Steam\b|\.steam/" + r"steam\b")),
    ("a device's own login name", re.compile(r"\b\w+@steam" + r"deck\b", re.I)),
    ("something that looks like a secret", re.compile(
        r"\bgh[pousr]_[A-Za-z0-9]{20,}|\bgithub_pat_\w{20,}|\bAKIA[0-9A-Z]{16}\b|-----BEGIN [A-Z ]*PRIVATE " + "KEY"
        + r"|\bxox[abprs]-[\w-]{10,}|\bsk-[A-Za-z0-9_-]{20,}"
        + r"|\b(?:pass" + r"word|passwd|secret|api[_-]?key|token)\s*[:=]\s*[\"'](?!--|var\()[^\"'\s]{8,}[\"']", re.I)),
    ("an image written into a page", re.compile(r"data:image/(?:png|jpe?g|gif|webp|bmp|avif)", re.I)),
]
EMAIL = re.compile(r"(?<![\w.+-])[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
SSH_HOST = re.compile(r"^git@github\.com$")


# The public-text check. The GitHub account and its public repos (one name in
# parts, as its folder is also named so); any other repo of the account is private.
ACCOUNT = "enamelware"
PUBLIC_REPOS = {"enamel", "handbook", "kettle-" + "video"}
OLD_ACCOUNT = "steamos" + "tools"
HOME_PATH = "a home folder path"
OWNER_WORDING = "the " + "own" + "er"     # in parts, so this file doesn't use the words
BOARD_LINK = "a link to the private planning board"
PRIVATE_REPO = "a link to a private repo"
PUBLIC_TEXT = [
    (HOME_PATH, re.compile(r"(?<![\w/~])~/[\w.-]")),       # /home/... is a release problem already
    (OWNER_WORDING, re.compile(r"\bthe\s+" + "own" + r"er\b", re.I)),
    ("the old account name", re.compile(OLD_ACCOUNT, re.I)),
    ("a commit email address", re.compile(r"\d+\+[\w-]+@users\.noreply\.github\.com", re.I)),
    ("a claude.ai link", re.compile(r"\bclaude\.ai/", re.I)),
    (BOARD_LINK, re.compile(r"github\.com/(?:users|orgs)/[\w-]+/projects\b", re.I)),
]
# owner/name, alone or in a GitHub address; the board's users/<account>/projects is not a repo.
REPO_SLUG = re.compile(rf"(?<![\w.+-])(?<!users/)(?<!orgs/){ACCOUNT}/([\w-]+(?:\.[\w-]+)*)", re.I)

# The deny rules that keep Claude Code out of the secret folders in the home
# folder of whoever runs it: SSH keys, the GitHub login, git credentials and
# signing keys, and Claude Code's own login.
SECRET_RULE = re.compile(r"(?:Read|Edit)\(~/(?:\.ssh|\.config/gh|\.gnupg)/\*\*\)"
                         r"|(?:Read|Edit)\(~/(?:\.claude/\.credentials\.json|\.git-credentials|\.netrc)\)")
# The allow rule that lets Claude Code read the handbook plugin, where it is installed.
PLUGIN_RULE = "Read(" + "~" + "/.claude/plugins/**)"
BOARD_ADDRESS = re.compile(r"https://github\.com/users/[\w-]+/projects/\d+")


def _json(text):
    try:
        data = json.loads(text)
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def _line_value(line):
    """The JSON string a settings line holds on its own, or None."""
    try:
        value = json.loads(line.strip().rstrip(","))
    except ValueError:
        return None
    return value if isinstance(value, str) else None


def settings_rule_lines(text):
    """The numbers of the lines in a settings file that hold a deny rule for a secret folder or the
    allow rule for the plugin folder, and nothing else."""
    if not _json(text):
        return set()
    out, kind = set(), None
    for n, line in enumerate(text.splitlines(), 1):
        opened = re.fullmatch(r'\s*"(\w+)":\s*\[\s*', line)
        rule = _line_value(line) or ""
        if opened:
            kind = opened.group(1)
        elif re.match(r"\s*\]", line):
            kind = None
        elif kind == "deny" and SECRET_RULE.fullmatch(rule) or kind == "allow" and rule == PLUGIN_RULE:
            out.add(n)
    return out


def board_address_lines(text):
    """The number of the line in the workflow settings that holds the board's own address, and nothing else."""
    board = _json(text).get("board")
    if not isinstance(board, dict) or not BOARD_ADDRESS.fullmatch(str(board.get("projectUrl"))):
        return set()
    return {n for n, line in enumerate(text.splitlines(), 1)
            if re.fullmatch(r'\s*"projectUrl":\s*"' + BOARD_ADDRESS.pattern + r'",?\s*', line)}


# (file, kind): (why that file needs it, the line numbers it allows). Few, each one
# explained, and each allows only the exact lines its reason covers: the
# same kind of text anywhere else in that file is still a finding.
PUBLIC_TEXT_ALLOWED = {
    (".claude/settings.json", HOME_PATH): (
        "the deny rules keep Claude Code out of the secret folders (SSH keys, GitHub login, git credentials) in the "
        "home folder of whoever runs it, and one allow rule lets it read the handbook plugin installed there; they are "
        "written from the home folder's short form, with no name in them",
        settings_rule_lines),
    (".claude/enamelware.json", BOARD_LINK): (
        "the workflow settings: the board's own address, which the handbook plugin's board script reads",
        board_address_lines),
}


def private_repos(line):
    """The account's repo names on one line that are not its public repo."""
    out = []
    for m in REPO_SLUG.finditer(line):
        name = m.group(1).rstrip(".")
        if name.lower().endswith(".git"):
            name = name[:-4]
        if name.lower() not in PUBLIC_REPOS:
            out.append(m.group(0))
    return out


def public_text_findings(rel, text):
    """[(line number, kind, what was found)] for one file's text, exceptions left out."""
    found = []
    for n, line in enumerate(text.splitlines(), 1):
        for what, pattern in PUBLIC_TEXT:
            m = pattern.search(line)
            if m:
                found.append((n, what, m.group(0)))
        repos = private_repos(line)
        if repos:
            found.append((n, PRIVATE_REPO, repos[0]))
    allowed = {what: rule[1](text) for (where, what), rule in PUBLIC_TEXT_ALLOWED.items() if where == rel}
    return [f for f in found if f[0] not in allowed.get(f[1], ())]


def public_text(root=ROOT):
    """(findings, files): every finding as 'path line N: kind (found)', and how many files were read."""
    files = published_files(root)
    found = []
    for rel in files:
        try:
            with open(os.path.join(root, rel), encoding="utf-8") as f:
                text = f.read()
        except UnicodeDecodeError:
            continue
        found += [f"{rel} line {n}: {what} ({match[:60]!r})" for n, what, match in public_text_findings(rel, text)]
    return found, len(files)


def published_files(root=ROOT):
    """Every file that would be published: tracked, or new and not ignored."""
    out = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard"], cwd=root,
                         capture_output=True, text=True, check=True).stdout
    return sorted(f for f in out.splitlines() if os.path.isfile(os.path.join(root, f)))


def tracked(root=ROOT):
    out = subprocess.run(["git", "ls-files", "--cached"], cwd=root, capture_output=True, text=True, check=True).stdout
    return set(out.splitlines())


def text_problems(rel, text):
    """['path line N: what (found)'] for one file's text."""
    found = []
    for n, line in enumerate(text.splitlines(), 1):
        for what, pattern in PATTERNS:
            m = pattern.search(line)
            if m:
                found.append(f"{rel} line {n}: {what} ({m.group(0)[:60]!r})")
        for m in EMAIL.finditer(line):
            if not (NOREPLY.match(m.group(0)) or SSH_HOST.match(m.group(0))):
                found.append(f"{rel} line {n}: an email address other than the GitHub noreply address ({m.group(0)!r})")
    return found


def problems(root=ROOT):
    """Every release problem in the repo at `root`."""
    found = []
    if os.path.isdir(os.path.join(root, "reference")):
        found.append("reference/: the reference folder must not be published")
    files = published_files(root)
    for rel in tracked(root) & set(LOCAL_FILES):
        found.append(f"{rel}: a local Claude Code file is tracked by git")
    for rel in files:
        if DESIGN_IMAGE.fullmatch(rel):
            continue
        if rel.lower().endswith(IMAGE_EXT) and rel not in ASSETS:
            found.append(f"{rel}: an image that is not one of the style guide's own assets")
            continue
        if rel in ASSETS and not rel.lower().endswith(".svg"):
            continue  # one of the style guide's own pictures; an SVG is text and is still read
        try:
            with open(os.path.join(root, rel), encoding="utf-8") as f:
                text = f.read()
        except UnicodeDecodeError:
            found.append(f"{rel}: a binary file the release check cannot read")
            continue
        found += text_problems(rel, text)
    return found, len(files)
