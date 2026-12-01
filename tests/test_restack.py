# Copyright (c) 2026 Mario Carabotta
# SPDX-License-Identifier: MIT
"""Issue #41: a pull request built on another issue's branch merges without conflicts
after that one is squashed into main.

scripts/restack.sh runs in a throwaway repo with its own throwaway "GitHub" (a
bare repo in a temporary folder), with real git. Issue 1 changes a line in two
work-in-progress commits; issue 2, built on issue 1, changes the same line
again. The merge step squashes issue 1 into main as "Refs #1: ...", and main
moves on. The tests check that:

  - a plain merge of main into issue 2 would conflict (the problem);
  - after scripts/restack.sh 2 1, issue 2 holds its own change, issue 1's work
    and main's later change, merges into main with no conflict, and is pushed;
  - it refuses, changing nothing, when issue 1's branch is already gone, when
    issue 1 isn't on main yet, or when main's "Refs #1" commit has other files
    than issue 1's final commit;
  - a stop after it switched branches (a push that fails, a real conflict)
    leaves issue 2 as it was and the folder back on the branch it started on;
    a failed push exits 2 (try again later) and a real conflict exits 3 (a
    rework), after which merging issue 1's final commit by hand lets it go
    through;
  - when main holds issue 1's commits themselves (a bundle's merge), it is a
    plain merge.

    scripts/test.sh unit tests.test_restack
"""
import os, shutil, subprocess, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV = dict(os.environ, GIT_AUTHOR_NAME="Example", GIT_AUTHOR_EMAIL="restack-test",
           GIT_COMMITTER_NAME="Example", GIT_COMMITTER_EMAIL="restack-test",
           GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_SYSTEM=os.devnull)
LINES = ["one", "two", "three", "four", "five"]


class Restack(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="enamel-restack-")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.origin = os.path.join(self.tmp, "origin.git")
        self.repo = os.path.join(self.tmp, "enamel")
        self.git("init", "--quiet", "--bare", "--initial-branch=main", self.origin, cwd=self.tmp)
        self.git("clone", "--quiet", self.origin, self.repo, cwd=self.tmp)
        os.makedirs(os.path.join(self.repo, "scripts"))
        shutil.copy(os.path.join(ROOT, "scripts", "restack.sh"), os.path.join(self.repo, "scripts"))
        self.write(LINES)
        self.git("switch", "--quiet", "-c", "main")
        self.commit("start", "-A")
        self.git("push", "--quiet", "-u", "origin", "main")
        # Issue 1: line 2 changed twice.
        self.git("switch", "--quiet", "-c", "issue-1")
        self.edit(1, "two, issue 1 draft")
        self.commit("WIP issue-1: code")
        self.edit(1, "two, issue 1 final")
        self.commit("WIP issue-1: fixes round 1")
        self.git("push", "--quiet", "-u", "origin", "issue-1")
        # Issue 2, built on issue 1: line 2 again, and line 3.
        self.git("switch", "--quiet", "-c", "issue-2")
        self.edit(1, "two, issue 2")
        self.edit(2, "three, issue 2")
        self.commit("WIP issue-2: code")
        self.git("push", "--quiet", "-u", "origin", "issue-2")

    def git(self, *args, cwd=None, check=True):
        r = subprocess.run(["git", *args], cwd=cwd or self.repo, env=ENV, capture_output=True, text=True)
        if check and r.returncode:
            self.fail(f"git {' '.join(args)}: {r.stdout}{r.stderr}")
        return r

    def write(self, lines):
        with open(os.path.join(self.repo, "page.txt"), "w") as f:
            f.write("\n".join(lines) + "\n")

    def read(self, ref):
        return self.git("show", f"{ref}:page.txt").stdout.splitlines()

    def edit(self, i, text):
        with open(os.path.join(self.repo, "page.txt")) as f:
            lines = f.read().splitlines()
        lines[i] = text
        self.write(lines)

    def commit(self, message, *add):
        self.git("add", *(add or ["page.txt"]))
        self.git("commit", "--quiet", "-m", message)

    def squash_issue_1(self, subject="Refs #1: issue one", tamper=False):
        """What GitHub's squash merge does: one commit on main with issue 1's final files."""
        self.git("switch", "--quiet", "main")
        self.git("restore", "--source=origin/issue-1", "--staged", "--worktree", ".")
        if tamper:
            self.edit(4, "five, changed by hand")
        self.commit(subject, "-A")
        self.edit(4, "five, main later")  # main moves on after the merge
        self.commit("Refs #3: something else")
        self.git("push", "--quiet", "origin", "main")

    def restack(self):
        r = subprocess.run(["bash", "scripts/restack.sh", "2", "1"], cwd=self.repo, env=ENV,
                           capture_output=True, text=True, timeout=60)
        return r.returncode, r.stdout + r.stderr

    def test_a_plain_merge_would_conflict(self):
        self.squash_issue_1()
        self.git("switch", "--quiet", "issue-2")
        self.assertNotEqual(self.git("merge", "--no-edit", "origin/main", check=False).returncode, 0)
        self.git("merge", "--abort")

    def test_restack_merges_cleanly_and_keeps_every_change(self):
        self.squash_issue_1()
        code, out = self.restack()
        self.assertEqual(code, 0, out)
        self.git("fetch", "--quiet", "origin")
        lines = self.read("origin/issue-2")
        self.assertEqual(lines, ["one", "two, issue 2", "three, issue 2", "four", "five, main later"])
        # Now the pull request merges into main with no conflict, and holds all of main.
        self.assertEqual(self.git("merge-base", "--is-ancestor", "origin/main", "origin/issue-2",
                                  check=False).returncode, 0)
        self.assertEqual(self.git("branch", "--show-current").stdout.strip(), "main", "left on the start branch")
        self.assertEqual(self.git("status", "--porcelain").stdout, "")

    def test_refuses_once_the_base_branch_is_gone(self):
        self.squash_issue_1()
        self.git("push", "--quiet", "origin", "--delete", "issue-1")
        self.git("fetch", "--quiet", "--prune", "origin")
        before = self.git("rev-parse", "origin/issue-2").stdout
        code, out = self.restack()
        self.assertNotEqual(code, 0)
        self.assertIn("before issue-1 is deleted", out)
        self.assertEqual(self.git("rev-parse", "origin/issue-2").stdout, before)

    def test_refuses_before_the_base_is_merged(self):
        self.git("switch", "--quiet", "main")
        code, out = self.restack()
        self.assertNotEqual(code, 0)
        self.assertIn("merge issue-1 first", out)

    def test_refuses_when_the_squash_has_other_files(self):
        self.squash_issue_1(tamper=True)
        before = self.git("rev-parse", "origin/issue-2").stdout
        code, out = self.restack()
        self.assertNotEqual(code, 0)
        self.assertIn("differs from issue-1", out)
        self.assertEqual(self.git("rev-parse", "origin/issue-2").stdout, before)

    def assert_stopped_cleanly(self, before):
        self.assertEqual(self.git("branch", "--show-current").stdout.strip(), "main")
        self.assertEqual(self.git("status", "--porcelain").stdout, "")
        self.assertEqual(self.git("rev-parse", "issue-2").stdout, before, "issue-2 was left changed")

    def test_a_failed_push_goes_back_and_can_run_again(self):
        self.squash_issue_1()
        before = self.git("rev-parse", "issue-2").stdout
        self.git("remote", "set-url", "--push", "origin", os.path.join(self.tmp, "nowhere.git"))
        code, out = self.restack()
        self.assertNotEqual(code, 0)
        self.assertIn("couldn't push issue-2", out)
        self.assertEqual(code, 2, "trying again later may work")
        self.assert_stopped_cleanly(before)
        self.git("remote", "set-url", "--push", "origin", self.origin)
        code, out = self.restack()
        self.assertEqual(code, 0, out)

    def test_a_real_conflict_goes_back(self):
        # Issue 1's final commit changes line 3 after issue 2 was built: a real conflict.
        self.git("switch", "--quiet", "issue-1")
        self.edit(2, "three, issue 1 late fix")
        self.commit("WIP issue-1: fixes round 2")
        self.git("push", "--quiet", "origin", "issue-1")
        self.squash_issue_1()
        before = self.git("rev-parse", "issue-2").stdout
        code, out = self.restack()
        self.assertNotEqual(code, 0)
        self.assertIn("conflicts with issue-1's final commit", out)
        self.assertEqual(code, 3, "a real conflict needs a rework, not another try")
        self.assert_stopped_cleanly(before)
        # The rework: issue-1's final commit merged by hand, then the script goes through.
        self.git("switch", "--quiet", "issue-2")
        self.assertNotEqual(self.git("merge", "--no-edit", "origin/issue-1", check=False).returncode, 0)
        self.write(["one", "two, issue 2", "three, issue 2 with issue 1's late fix", "four", "five"])
        self.commit("WIP issue-2: issue-1's final commit merged", "-A")
        self.git("push", "--quiet", "origin", "issue-2")
        self.git("switch", "--quiet", "main")
        code, out = self.restack()
        self.assertEqual(code, 0, out)
        self.git("fetch", "--quiet", "origin")
        self.assertEqual(self.read("origin/issue-2"),
                         ["one", "two, issue 2", "three, issue 2 with issue 1's late fix", "four", "five, main later"])

    def test_a_merge_that_keeps_the_commits_is_a_plain_merge(self):
        self.git("switch", "--quiet", "main")
        self.git("merge", "--quiet", "--no-ff", "--no-edit", "origin/issue-1")
        self.git("push", "--quiet", "origin", "main")
        code, out = self.restack()
        self.assertEqual(code, 0, out)
        self.git("fetch", "--quiet", "origin")
        self.assertEqual(self.read("origin/issue-2")[1:3], ["two, issue 2", "three, issue 2"])


if __name__ == "__main__":
    unittest.main()
