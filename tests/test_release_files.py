# Copyright (c) 2026 Mario Carabotta
# SPDX-License-Identifier: MIT
"""Issue #59: tools/release_files.py builds the four files each GitHub release
carries, shows them in a dry run that publishes nothing, and publishes a
release only for a tagged version with a changelog entry and no release yet.
No test reaches GitHub: every command the tool would run is stood in for.

    scripts/test.sh unit tests.test_release_files
"""
import json, os, re, shutil, subprocess, sys, tempfile, unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import enamel_tokens as en  # noqa: E402
import release_check  # noqa: E402
import release_files as rf  # noqa: E402

NAMES = ["enamel.css", "enamel-components.css", "enamel-components.js", "enamel-tokens.json"]


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def copy_of_repo(test):
    """A folder with the files the tool reads, removed after the test."""
    root = tempfile.mkdtemp()
    test.addCleanup(shutil.rmtree, root)
    for folder in ("tokens", "components"):
        shutil.copytree(os.path.join(ROOT, folder), os.path.join(root, folder))
    for name in ("VERSION", "CHANGELOG.md"):
        shutil.copy(os.path.join(ROOT, name), root)
    return root


class FakeCommands:
    """Stands in for git and gh: the tag on GitHub, its files, and whether it has a release."""

    def __init__(self, root, tagged=True, release="none", tag_files=None):
        self.root, self.tagged, self.release, self.tag_files = root, tagged, release, tag_files or {}
        self.calls, self.notes = [], None

    def __call__(self, cmd, root=None):
        self.calls.append(cmd)
        if cmd[:3] == ["git", "ls-remote", "--tags"]:
            tag = cmd[-1].rsplit("/", 1)[1]
            return 0, (f"abc123\trefs/tags/{tag}\n" if self.tagged else ""), ""
        if cmd[:2] == ["git", "show"]:
            rel = cmd[2].split(":", 1)[1]
            return 0, self.tag_files.get(rel, read(os.path.join(self.root, rel))), ""
        if cmd[:3] == ["gh", "release", "view"]:
            if self.release == "exists":
                return 0, '{"tagName": "%s"}' % cmd[3], ""
            if self.release == "offline":
                return 1, "", "error connecting to api.github.com"
            return 1, "", "release not found"
        if cmd[:3] == ["gh", "release", "create"]:
            self.notes = read(cmd[cmd.index("--notes-file") + 1])
            return 0, f"https://github.com/enamelware/enamel/releases/tag/{cmd[3]}\n", ""
        raise AssertionError(f"unexpected command {cmd}")

    def created(self):
        return [c for c in self.calls if c[:3] == ["gh", "release", "create"]]


class Build(unittest.TestCase):
    def setUp(self):
        self.out = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.out)

    def test_it_builds_the_four_files_and_the_copies_match_the_repo(self):
        written = rf.build(self.out)
        self.assertEqual([os.path.basename(p) for p, _ in written], NAMES)
        self.assertEqual(sorted(os.listdir(self.out)), sorted(NAMES))
        for src, name in (("tokens/enamel.css", "enamel.css"),
                          ("components/enamel-components.css", "enamel-components.css"),
                          ("components/enamel-components.js", "enamel-components.js")):
            with open(os.path.join(ROOT, src), "rb") as a, open(os.path.join(self.out, name), "rb") as b:
                self.assertEqual(a.read(), b.read(), src)

    def test_the_json_holds_every_token_with_the_same_value(self):
        rf.build(self.out)
        data = json.loads(read(os.path.join(self.out, "enamel-tokens.json")))
        groups = en.load()
        built = [(t["name"], t["value"]) for g in data["groups"] for t in g["tokens"]]
        self.assertEqual(built, [(t["name"], t["value"]) for t in en.all_tokens(groups)])
        self.assertEqual([g["key"] for g in data["groups"]], en.GROUPS)
        self.assertEqual(data["looks"], en.looks())
        # Every token the CSS declares on :root, read straight from the file, is there.
        css = read(os.path.join(ROOT, "tokens", "enamel.css"))
        root_block = css[:css.index("}")]
        declared = dict(re.findall(r"^\s*(--en-[a-z0-9-]+)\s*:\s*([^;]+?)\s*;", root_block, re.M))
        self.assertEqual(dict(built), declared)
        self.assertEqual(data["version"], read(os.path.join(ROOT, "VERSION")).strip())

    def test_the_json_carries_the_licence(self):
        data = json.loads(rf.tokens_json())
        self.assertEqual(data["license"], "MIT")
        self.assertIn("Copyright (c) 2026", data["copyright"])
        self.assertIn("NOTICE.md", data["notice"])
        for name in NAMES[:3]:
            head = read(os.path.join(ROOT, dict((n, s) for s, n in rf.COPIES)[name]))[:300]
            self.assertIn("SPDX-License-Identifier: MIT", head, name)

    def test_building_twice_gives_the_same_files(self):
        other = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, other)
        rf.build(self.out)
        first = {n: read(os.path.join(self.out, n)) for n in NAMES}
        rf.build(self.out)
        rf.build(other)
        for n in NAMES:
            self.assertEqual(read(os.path.join(self.out, n)), first[n], n)
            self.assertEqual(read(os.path.join(other, n)), first[n], n)

    def test_the_documented_layout_matches_the_file(self):
        doc = read(os.path.join(ROOT, "docs", "release-files.md"))
        example = json.loads(re.search(r"```json\n(.*?)```", doc, re.S).group(1))
        data = json.loads(rf.tokens_json())
        self.assertEqual(list(example), list(data))
        self.assertEqual(list(example["groups"][0]), list(data["groups"][0]))
        self.assertEqual(list(example["groups"][0]["tokens"][0]), list(data["groups"][0]["tokens"][0]))
        self.assertEqual(example["groups"][0]["tokens"][0], data["groups"][0]["tokens"][0])
        for name, value in example["looks"]["baseline"].items():
            self.assertEqual(data["looks"]["baseline"][name], value)
        for key in ("format", "license", "copyright", "notice", "layout", "source"):
            self.assertEqual(example[key], data[key], key)


class DryRun(unittest.TestCase):
    def setUp(self):
        self.out = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.out)

    def test_it_lists_the_version_the_notes_and_the_files(self):
        r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "release_files.py"), "--out", self.out],
                           capture_output=True, text=True, cwd=tempfile.gettempdir())
        self.assertEqual((r.returncode, r.stderr), (0, ""))
        ver = rf.version()
        self.assertIn("nothing is published", r.stdout)
        self.assertIn(f"Version: {ver}", r.stdout)
        self.assertIn(f"tag v{ver}", r.stdout)
        first_line = rf.changelog_entry(ver)["notes"].splitlines()[0]
        self.assertIn(first_line, r.stdout)
        for name in NAMES:
            self.assertRegex(r.stdout, rf"\n  {re.escape(name)} +\d+ bytes")
        self.assertEqual(sorted(os.listdir(self.out)), sorted(NAMES))

    def test_it_runs_no_command_at_all(self):
        with mock.patch.object(rf, "run", side_effect=AssertionError("a dry run ran a command")):
            report = rf.dry_run(self.out)
        self.assertIn("nothing is published", report)

    def test_without_a_changelog_entry_it_stops(self):
        root = copy_of_repo(self)
        with open(os.path.join(root, "VERSION"), "w", encoding="utf-8") as f:
            f.write("9.9.9\n")
        with self.assertRaises(rf.Stop) as e:
            rf.dry_run(self.out, root)
        self.assertIn("9.9.9 has no entry in CHANGELOG.md", str(e.exception))


class Publish(unittest.TestCase):
    def setUp(self):
        self.root = copy_of_repo(self)
        self.ver = rf.version(self.root)
        self.out = os.path.join(self.root, "out")

    def publish(self, fake, ver=None):
        with mock.patch.object(rf, "run", fake):
            return rf.publish(ver or self.ver, self.out, self.root)

    def refused(self, fake, ver=None):
        with self.assertRaises(rf.Stop) as e:
            self.publish(fake, ver)
        self.assertEqual(fake.created(), [], "a release was created")
        self.assertIn("Nothing was published.", str(e.exception))
        return str(e.exception)

    def test_it_publishes_on_the_existing_tag_with_the_notes_and_the_four_files(self):
        fake = FakeCommands(self.root)
        address = self.publish(fake)
        self.assertEqual(address, f"https://github.com/enamelware/enamel/releases/tag/v{self.ver}")
        [cmd] = fake.created()
        self.assertEqual(cmd[3], f"v{self.ver}")
        self.assertIn("--verify-tag", cmd)
        self.assertEqual(cmd[cmd.index("--title") + 1], f"Enamel {self.ver}")
        self.assertEqual([os.path.basename(p) for p in cmd if p.startswith(self.out)], NAMES)
        self.assertEqual(fake.notes, rf.changelog_entry(self.ver, self.root)["notes"])
        self.assertFalse(fake.notes.startswith("## "))
        # The release check comes before the release, and the notes file is gone afterwards.
        self.assertLess(fake.calls.index(next(c for c in fake.calls if c[:3] == ["gh", "release", "view"])),
                        fake.calls.index(cmd))
        self.assertFalse(os.path.exists(cmd[cmd.index("--notes-file") + 1]))

    def test_no_tag_stops_it(self):
        message = self.refused(FakeCommands(self.root, tagged=False))
        self.assertIn(f"{self.ver} has no tag: v{self.ver} isn't on GitHub", message)

    def test_no_changelog_entry_stops_it(self):
        path = os.path.join(self.root, "CHANGELOG.md")
        text = read(path).replace(f"## {self.ver},", "## 0.0.0,", 1)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        fake = FakeCommands(self.root)
        message = self.refused(fake)
        self.assertIn(f"{self.ver} has no entry in CHANGELOG.md", message)
        self.assertEqual(fake.calls, [])

    def test_an_existing_release_stops_it(self):
        message = self.refused(FakeCommands(self.root, release="exists"))
        self.assertIn(f"{self.ver} already has a release", message)

    def test_when_github_cant_say_it_stops(self):
        message = self.refused(FakeCommands(self.root, release="offline"))
        self.assertIn("can't say whether", message)

    def test_another_version_than_in_VERSION_stops_it(self):
        fake = FakeCommands(self.root)
        message = self.refused(fake, "0.11.1")
        self.assertIn(f"0.11.1 isn't the version in VERSION, which is {self.ver}", message)
        self.assertEqual(fake.calls, [])

    def test_files_that_differ_from_the_tag_stop_it(self):
        fake = FakeCommands(self.root, tag_files={"tokens/enamel.css": "/* older */\n"})
        message = self.refused(fake)
        self.assertIn(f"aren't the same here as at v{self.ver}: tokens/enamel.css", message)

    def test_the_command_line_needs_a_version_and_says_so(self):
        r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "release_files.py"), "publish"],
                           capture_output=True, text=True, cwd=tempfile.gettempdir())
        self.assertEqual(r.returncode, 1)
        self.assertIn("Give the version to publish", r.stderr)
        self.assertIn("Nothing was published.", r.stderr)


class PublicText(unittest.TestCase):
    def test_everything_the_tool_writes_passes_the_public_text_check(self):
        out = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, out)
        report = rf.dry_run(out)
        texts = {name: read(os.path.join(out, name)) for name in NAMES}
        texts["dry run"] = report
        texts["notes"] = rf.changelog_entry(rf.version())["notes"]
        for name, text in texts.items():
            self.assertEqual(release_check.public_text_findings(name, text), [], name)
            self.assertEqual(release_check.text_problems(name, text), [], name)

    def test_the_changelog_entry_names_this_issue(self):
        # 0.17.0 is the release that brought the release files; later versions have entries of their own.
        self.assertIn("#59", rf.changelog_entry("0.17.0")["notes"])


if __name__ == "__main__":
    unittest.main()
