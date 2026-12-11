# Copyright (c) 2026 Mario Carabotta
# SPDX-License-Identifier: MIT
"""The Penpot export: a .penpot copy of the "Enamel - Design System" file.

    python3 tools/penpot_export.py           make the export for this version
    python3 tools/penpot_export.py --check   is this version's export there, and
                                             newer than the file's last change?
    --out FOLDER                             another folder than exports/

The export is made through Penpot's own API, as its documentation
(/api/main/doc on the Penpot server) describes it, and written to
exports/enamel-design-system-<VERSION>.penpot (the exports folder is ignored
by git, so an export is never committed). It is attached to the GitHub release
by hand.

The file is chosen by its id (FILE_ID below, the one place it is kept), not by
its name, so renaming it in Penpot changes nothing here. The tool signs in
with a Penpot access token, read from the environment variable
PENPOT_ACCESS_TOKEN; TOKEN_PLACE below says where in Penpot to make one, and
docs/penpot.md, "Set up the token", how to set it. The token is never kept in the
repo, never printed and never written anywhere: without it the tool says so
and stops, having written nothing. PENPOT_URL picks another Penpot server than
design.penpot.app.

The check exits 0 when the export for the version in VERSION is there and was
made after the file last changed in Penpot, 1 when it is missing or older, and
2 when it can't tell (no token, or Penpot can't be reached). The export also
checks itself: it must be a zip with a manifest (the form Penpot's import
reads), and its pages must be the file's pages; a real import isn't tried.
Standard library only.
"""
import argparse, datetime, http.client, json, os, re, sys, tempfile, urllib.error, urllib.parse, urllib.request, zipfile, zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXPORTS = os.path.join(ROOT, "exports")
NAME = "enamel-design-system"

# "Enamel - Design System" in the Enamelware team's Enamel project. Not a secret.
FILE_ID = "7d5e2cb5-c062-80eb-8009-100d6be6e6af"

TOKEN_VAR = "PENPOT_ACCESS_TOKEN"
URL_VAR = "PENPOT_URL"
DEFAULT_URL = "https://design.penpot.app"
TIMEOUT = 120
# Penpot's documented address for API calls, followed by the call's name.
METHODS = "/api/main/methods/"
# A plain name for this client: Penpot's server refuses Python's default one.
CLIENT = "design-file-export/1.0"

TOKEN_PLACE = "Penpot › Your account › Integrations › Personal access tokens"
NO_TOKEN = (f"No Penpot access token: {TOKEN_VAR} is not set. Make one in {TOKEN_PLACE}, "
            f"set it as docs/penpot.md \"Set up the token\" says, then run this again. Nothing was written.")
BAD_TOKEN = (f"The access token in {TOKEN_VAR} can't be used: it holds a space, a line break or a character that no "
             f"token has. Copy it again, all on one line, or make a new one in {TOKEN_PLACE}. Nothing was sent.")
BAD_URL = f"The address in {URL_VAR} can't be used: it must be a web address that starts with https://."
NO_FILE_ID = ("The id of the \"Enamel - Design System\" file isn't filled in yet: set FILE_ID in "
              "tools/penpot_export.py. Nothing was written.")

BLOCKED = ("Penpot's protection against bots stopped the request ({code}) before it reached Penpot. The access "
           "token is not the cause, so a new one won't help. Try again later; until it works, the export can be "
           "made by hand in Penpot.")


class PenpotError(Exception):
    """Something Penpot refused or sent back that can't be used; the message is plain and holds no token."""


def version(root=ROOT):
    with open(os.path.join(root, "VERSION"), encoding="utf-8") as f:
        return f.read().strip()


def export_path(ver, folder=None):
    return os.path.join(folder or EXPORTS, f"{NAME}-{ver}.penpot")


def _token():
    return os.environ.get(TOKEN_VAR, "").strip()


def _check_token(token):
    """Stops on a token that can't be sent as it is: Python's own error for one would quote it in full."""
    if not re.fullmatch(r"[!-~]+", token):
        raise PenpotError(BAD_TOKEN)


def _base_url():
    url = (os.environ.get(URL_VAR, "").strip() or DEFAULT_URL).rstrip("/")
    try:
        parts = urllib.parse.urlsplit(url)
        usable = parts.scheme in ("http", "https") and parts.hostname and (parts.port is None or parts.port)
    except ValueError:
        usable = False
    if not usable:
        raise PenpotError(BAD_URL)
    return url


def _hide(text, token):
    """The text with the token taken out, in case a server ever echoes it."""
    return text.replace(token, "[token]") if token else text


def _server(url):
    try:
        parts = urllib.parse.urlsplit(url)
    except ValueError:
        return None
    return parts.scheme, parts.netloc


class _SameServer(urllib.request.HTTPRedirectHandler):
    """Follows a redirect only on the same server, so the token never goes to another one."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if _server(newurl) != _server(req.full_url):
            raise PenpotError("Penpot redirected the request to another server, so it wasn't followed.")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _refusal(error, token):
    """The plain message for an answer that is an error: from Penpot, or from the bot protection before it."""
    kind = error.headers.get("Content-Type", "")
    try:
        info = json.loads(error.read().decode("utf-8", "replace"))
    except (ValueError, OSError, http.client.HTTPException):
        info = None
    info = info if isinstance(info, dict) else {}
    if error.code in (401, 403) and info.get("type") in ("authentication", "authorization"):
        return f"Penpot refused the access token ({error.code}). Make a new one in {TOKEN_PLACE} and try again."
    # The protection answers with a web page, or with its own kind of JSON when JSON is asked for.
    if error.code == 403 and ("text/html" in kind or info.get("cloudflare_error")):
        return BLOCKED.format(code=error.code)
    detail = info.get("code") or info.get("type") or ""
    return _hide(f"Penpot answered {error.code}" + (f" ({detail})" if detail else "") + ".", token)


def _request(url, token, body=None, accept="application/json"):
    _check_token(token)
    headers = {"Accept": accept, "Authorization": f"Token {token}", "User-Agent": CLIENT}
    data = None
    if body is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method="POST" if data else "GET")
    try:
        with urllib.request.build_opener(_SameServer).open(req, timeout=TIMEOUT) as resp:
            return resp.headers.get("Content-Type", ""), resp.read()
    except urllib.error.HTTPError as e:
        raise PenpotError(_refusal(e, token))
    except (urllib.error.URLError, OSError, http.client.HTTPException) as e:
        reason = getattr(e, "reason", e)
        raise PenpotError(_hide(f"Penpot can't be reached at {_base_url()}: {reason}.", token))
    except ValueError:
        # An address Python can't use. Its own message isn't repeated, as it may quote what was sent.
        raise PenpotError(BAD_URL if url.startswith(_base_url() + METHODS)
                          else "Penpot's export link can't be used.") from None


def _call(method, params, token):
    return _request(_base_url() + METHODS + method, token, params)


def _parse_time(value):
    value = str(value).strip()
    if value.endswith("Z"):
        value = value[:-1] + "+00:00"
    moment = datetime.datetime.fromisoformat(value)
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=datetime.timezone.utc)
    return moment


def file_info(token, file_id):
    """The file's name, its last change (an aware datetime) and its page names, in order."""
    _, raw = _call("get-file", {"id": file_id}, token)
    try:
        info = json.loads(raw.decode("utf-8"))
    except ValueError:
        raise PenpotError("Penpot sent back something that isn't the file's details.")
    changed = info.get("modifiedAt") if isinstance(info, dict) else None
    if not changed:
        raise PenpotError("Penpot didn't say when the file last changed.")
    try:
        pages = [info["data"]["pagesIndex"][page]["name"] for page in info["data"]["pages"]]
    except (KeyError, TypeError):
        raise PenpotError("Penpot didn't say which pages the file has.")
    try:
        changed = _parse_time(changed)
    except ValueError:
        raise PenpotError("Penpot's date for the file's last change can't be read.")
    return {"name": info.get("name", ""), "changed": changed, "pages": pages}


def _sse_events(text):
    """(event, data) pairs from a server-sent events stream."""
    for block in re.split(r"\r?\n\r?\n", text):
        event, data = "message", []
        for line in block.splitlines():
            if line.startswith("event:"):
                event = line[6:].strip()
            elif line.startswith("data:"):
                data.append(line[5:].lstrip())
        if data:
            yield event, "\n".join(data)


def _download_link(stream):
    """The link to the finished export from Penpot's event stream."""
    for event, data in _sse_events(stream):
        if event == "error":
            raise PenpotError("Penpot couldn't make the export.")
        if event == "end":
            # Events are in Penpot's transit encoding, where a link is {"~#uri": "https://..."}.
            try:
                link = json.loads(data)["~#uri"]
            except (ValueError, KeyError, TypeError):
                link = None
            if not isinstance(link, str) or not link:
                raise PenpotError("Penpot's export ended without a link to the file.")
            return link
    raise PenpotError("Penpot's export ended without a file.")


def download_export(token, file_id):
    """The .penpot file's bytes."""
    # merge-libraries: anything the file uses from a library goes into the export.
    kind, body = _call("export-binfile", {"fileId": file_id, "type": "merge-libraries"}, token)
    if "text/event-stream" not in kind:
        return body
    link = _download_link(body.decode("utf-8", "replace"))
    if _server(link) != _server(_base_url()):
        raise PenpotError("Penpot's export link points to another server, so it wasn't followed.")
    return _request(link, token, accept="*/*")[1]


def export_pages(path):
    """The page names inside a .penpot export. Raises PenpotError when it holds none that can be read."""
    names = []
    with zipfile.ZipFile(path) as z:
        files = z.namelist()
        if "manifest.json" not in files:
            raise PenpotError("The export has no manifest, so Penpot couldn't import it, and it wasn't kept.")
        for entry in files:
            if re.fullmatch(r"files/[^/]+/pages/[^/]+\.json", entry):
                try:
                    page = json.loads(z.read(entry).decode("utf-8"))
                except (ValueError, UnicodeDecodeError, zipfile.BadZipFile, zlib.error, EOFError):
                    raise PenpotError("One of the export's pages can't be read, so it wasn't kept.")
                if not isinstance(page, dict):
                    raise PenpotError("One of the export's pages can't be read, so it wasn't kept.")
                names.append(page.get("name", ""))
    if not names:
        raise PenpotError("No pages could be read in the export, so it wasn't kept.")
    return names


def make_export(out=None, file_id=None):
    """Writes this version's export, after checking it. Returns the path and the file's details."""
    token = _token()
    if not token:
        raise PenpotError(NO_TOKEN)
    _check_token(token)
    file_id = FILE_ID if file_id is None else file_id
    if not file_id:
        raise PenpotError(NO_FILE_ID)
    info = file_info(token, file_id)
    data = download_export(token, file_id)
    out = out or EXPORTS
    target = export_path(version(), out)
    try:
        _write_export(data, target, info["pages"])
    except OSError as e:
        raise PenpotError(f"The export can't be written to the folder {out}: {e.strerror or e}. It wasn't kept.")
    return target, info


def _write_export(data, target, expected):
    """Writes the export's bytes to target, once they prove to be a .penpot file with the expected pages."""
    out = os.path.dirname(target)
    os.makedirs(out, exist_ok=True)
    fd, temp = tempfile.mkstemp(dir=out, suffix=".part")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        if not zipfile.is_zipfile(temp):
            raise PenpotError("Penpot's export isn't a .penpot file, so it wasn't kept.")
        pages = export_pages(temp)
        if sorted(pages) != sorted(expected):
            raise PenpotError("The export's pages aren't the file's pages, so it wasn't kept: "
                              f"{', '.join(pages)} instead of {', '.join(expected)}.")
        os.replace(temp, target)
    finally:
        if os.path.exists(temp):
            os.remove(temp)


def check(out=None, file_id=None):
    """(exit code, plain message) for this version's export."""
    ver = version()
    path = export_path(ver, out)
    rel = os.path.relpath(path, ROOT)
    if not os.path.isfile(path):
        return 1, f"Missing: no Penpot export for {ver} ({rel}). Make it with python3 tools/penpot_export.py."
    token = _token()
    if not token:
        return 2, (f"{rel} is there, but whether it is up to date can't be told: {TOKEN_VAR} is not set. "
                   f"Make a token in {TOKEN_PLACE}.")
    file_id = FILE_ID if file_id is None else file_id
    if not file_id:
        return 2, NO_FILE_ID.replace(" Nothing was written.", "")
    try:
        changed = file_info(token, file_id)["changed"]
    except PenpotError as e:
        return 2, f"{rel} is there, but whether it is up to date can't be told: {e}"
    made = datetime.datetime.fromtimestamp(os.path.getmtime(path), datetime.timezone.utc)
    if made < changed:
        return 1, (f"Out of date: {rel} was made {made:%Y-%m-%d %H:%M} UTC, before the Penpot file last "
                   f"changed ({changed:%Y-%m-%d %H:%M} UTC). Make it again with python3 tools/penpot_export.py.")
    return 0, f"Up to date: {rel} was made after the Penpot file last changed."


def main(argv=None):
    parser = argparse.ArgumentParser(description="Export the Enamel - Design System file from Penpot.")
    parser.add_argument("--check", action="store_true",
                        help="check that this version's export is there and newer than the file")
    parser.add_argument("--out", metavar="FOLDER", help="the folder for the export (default: exports)")
    args = parser.parse_args(argv)
    token = _token()
    if args.check:
        code, message = check(args.out)
        print(_hide(message, token))
        return code
    try:
        path, info = make_export(args.out)
    except PenpotError as e:
        print(_hide(str(e), token), file=sys.stderr)
        return 1
    print(f"Exported \"{info['name']}\" to {os.path.relpath(path, ROOT)}.")
    print(f"Pages: {', '.join(info['pages'])}.")
    print("Attach it to the GitHub release by hand.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
