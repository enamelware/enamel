# Copyright (c) 2026 Mario Carabotta
# SPDX-License-Identifier: MIT
"""Issue #41: /next leaves pull requests open, and moving a card to Done merges it.

The board script's pull request commands, with the GitHub command line replaced
by the same stand-in as tests/test_board_script.py (nothing reaches GitHub):

  - a card in Done with an open pull request is merged by the merge step and
    left open by close-done; one with no open pull request (merged under the
    old route) is only closed;
  - a pull request built on another issue's unmerged branch waits for it, and
    is pointed at main once that one is merged;
  - the merge step never touches a card outside Done, a bundle waits until
    every card in it is in Done, and another repo's or a hand-made pull
    request is never listed or merged;
  - a pull request is opened from issue-N into main or another issue branch,
    titled like the issue, its description "Refs #N" (never "Closes").

    scripts/test.sh unit tests.test_merge_step
"""
import fnmatch, json, os, unittest

from tests import test_board_script as harness

card, OTHER_REPO = harness.card, harness.OTHER_REPO


def pr(number, head, base="main", refs=None, url=None):
    refs = refs if refs is not None else [int(head.split("-")[1])]
    body = "".join(f"Refs #{n}\n" for n in refs) + "\nTry it in the launcher."
    return {"number": number, "headRefName": head, "baseRefName": base, "body": body,
            "title": f"Pull request {number}", "url": url or f"https://github.com/example/enamel/pull/{number}"}


class MergeStep(harness.BoardHarness):
    def plant_prs(self, open_prs, merged=()):
        self.write("gh/prs.json", json.dumps(open_prs))
        self.write("gh/merged.json", json.dumps(list(merged)))

    def prs(self):
        code, out, err = self.run_board("prs")
        self.assertEqual(code, 0, err)
        return {int(line.split("\t")[0]): line.split("\t")[1:] for line in out.splitlines()}

    # Cards in Done, with and without an open pull request.

    def test_done_card_with_an_open_pull_request_is_ready_to_merge(self):
        self.plant([card(50, status="Done"), card(51, status="Ready for testing")])
        self.plant_prs([pr(150, "issue-50"), pr(151, "issue-51")])
        table = self.prs()
        self.assertEqual(table[150], ["issue-50", "main", "#50", "merge"])
        self.assertEqual(table[151], ["issue-51", "main", "#51", "waits: #51 Ready for testing"])

    def test_merge_squashes_into_main_with_the_refs_commit(self):
        self.plant([card(50, status="Done")])
        self.plant_prs([pr(150, "issue-50")], merged=[pr(150, "issue-50")])
        code, out, err = self.run_board("pr-merge", "150", "Refs #50: a summary")
        self.assertEqual(code, 0, err)
        self.assertIn("merge 150 --squash --subject --body subject=Refs #50: a summary", self.calls())
        self.assertIn("pull request #150 merged into main", out)

    def test_close_done_leaves_an_issue_with_an_open_pull_request_open(self):
        self.plant([card(50, status="Done"), card(52, status="Done")])
        self.plant_prs([pr(150, "issue-50")])
        code, out, err = self.run_board("close-done")
        self.assertEqual(code, 0, err)
        self.assertEqual(self.calls(), ["close 52"], "only the card merged under the old route is closed")
        self.assertIn("#50 left open: its pull request #150 is not merged yet", out)
        self.assertIn("close-done: 1 closed", out)

    def test_close_done_closes_a_card_whose_pull_request_was_merged(self):
        self.plant([card(50, status="Done")])
        self.plant_prs([], merged=[pr(150, "issue-50")])
        code, out, err = self.run_board("close-done")
        self.assertEqual(code, 0, err)
        self.assertEqual(self.calls(), ["close 50"])

    # A dependent pull request waits for the one it is built on.

    def test_dependent_pull_request_waits_for_the_one_it_is_built_on(self):
        self.plant([card(60, status="Done"), card(61, status="Done")])
        self.plant_prs([pr(160, "issue-60"), pr(161, "issue-61", base="issue-60")])
        table = self.prs()
        self.assertEqual(table[160][3], "merge")
        self.assertEqual(table[161][3], "waits for #60")
        code, _, err = self.run_board("pr-merge", "161", "Refs #61: built on 60")
        self.assertNotEqual(code, 0)
        self.assertIn("not ready to merge: waits for #60", err)
        self.assertEqual([c for c in self.calls() if c.startswith("merge")], [])

    def test_merging_the_base_points_the_dependent_at_main(self):
        self.plant([card(60, status="Done"), card(61, status="Ready for testing")])
        self.plant_prs([pr(160, "issue-60"), pr(161, "issue-61", base="issue-60")],
                       merged=[pr(160, "issue-60")])
        code, out, err = self.run_board("pr-merge", "160", "Refs #60: the base")
        self.assertEqual(code, 0, err)
        self.assertEqual([c for c in self.calls() if c.startswith("retarget")], ["retarget 161 to main"])
        self.assertIn("pull request #161 now goes into main", out)

    def test_retarget_refuses_before_the_base_is_merged(self):
        self.plant([card(60, status="Ready for testing")])
        self.plant_prs([pr(160, "issue-60"), pr(161, "issue-61", base="issue-60")])
        code, _, err = self.run_board("pr-retarget", "issue-60")
        self.assertNotEqual(code, 0)
        self.assertIn("no merged pull request yet", err)
        self.assertEqual(self.calls(), [])

    # The merge step never touches a card outside Done.

    def test_never_merges_a_card_outside_done(self):
        for status in ("Ready for testing", "More to do", "Building", "Ready for dev", "Drafted"):
            with self.subTest(status=status):
                self.plant([card(70, status=status)])
                self.plant_prs([pr(170, "issue-70")])
                code, _, err = self.run_board("pr-merge", "170", "Refs #70: not yet")
                self.assertNotEqual(code, 0)
                self.assertIn("not ready to merge", err)
        self.assertEqual(self.calls(), [])

    def test_bundle_waits_until_every_card_is_in_done(self):
        self.plant([card(80, status="Done"), card(81, status="More to do")])
        self.plant_prs([pr(180, "issue-80", refs=[80, 81])])
        self.assertEqual(self.prs()[180], ["issue-80", "main", "#80,#81", "waits: #81 More to do"])
        code, _, err = self.run_board("pr-merge", "180", "Refs #80: bundle")
        self.assertNotEqual(code, 0)
        code, out, err = self.run_board("close-done")
        self.assertEqual(code, 0, err)
        self.assertEqual(self.calls(), [], "the bundle's Done card stays open while its pull request waits")

    def test_a_pull_request_waiting_to_move_onto_main_never_merges(self):
        """#41 round 4: an issue labelled restack holds its pull request back from a plain merge."""
        waiting = dict(card(95, status="Done"), labels=["size:S", "restack"])
        self.plant([waiting, card(96, status="Done")])
        self.plant_prs([pr(195, "issue-95"), pr(196, "issue-96")])
        table = self.prs()
        self.assertEqual(table[195][3], "waits: #95 restack onto main")
        self.assertEqual(table[196][3], "merge")
        code, _, err = self.run_board("pr-merge", "195", "Refs #95: not yet")
        self.assertNotEqual(code, 0)
        self.assertIn("restack onto main", err)
        code, _, err = self.run_board("close-done")
        self.assertEqual(code, 0, err)
        self.assertEqual(self.calls(), [], "both still have an open pull request, so neither is closed")

    def test_card_not_on_the_board_never_merges(self):
        self.plant([card(90, OTHER_REPO, "Done")])
        self.plant_prs([pr(190, "issue-90")])
        self.assertEqual(self.prs()[190][3], "waits: #90 not on the board")

    def test_hand_made_pull_requests_are_left_out(self):
        self.plant([card(50, status="Done")])
        self.plant_prs([pr(150, "issue-50"), dict(pr(151, "issue-50"), headRefName="feature-x")])
        self.assertEqual(sorted(self.prs()), [150])
        code, _, err = self.run_board("pr-merge", "151", "Refs #50: by hand")
        self.assertNotEqual(code, 0)
        self.assertIn("not an open pull request from an issue branch", err)

    def test_merge_subject_must_refer_to_the_issue(self):
        self.plant([card(50, status="Done")])
        self.plant_prs([pr(150, "issue-50")])
        code, _, err = self.run_board("pr-merge", "150", "Closes #50: no")
        self.assertNotEqual(code, 0)
        self.assertEqual(self.calls(), [])

    # Opening a pull request.

    def test_open_into_main_with_refs_never_closes(self):
        self.plant([card(41)])
        self.plant_prs([])
        code, out, err = self.run_board("pr-open", "main", "41")
        self.assertEqual(code, 0, err)
        [call] = self.calls()
        self.assertTrue(call.startswith("create issue-41 into main title=Title of issue 41 body=Refs #41|"), call)
        self.assertIn('"Try a branch": issue-41', call)
        self.assertNotIn("Closes", call)

    def test_open_a_bundle_and_one_built_on_another_branch(self):
        self.plant([card(80), card(81), card(82)])
        self.plant_prs([])
        code, _, err = self.run_board("pr-open", "main", "80", "81")
        self.assertEqual(code, 0, err)
        code, _, err = self.run_board("pr-open", "issue-80", "82")
        self.assertEqual(code, 0, err)
        first, second = self.calls()
        self.assertIn("body=Refs #80|Refs #81|", first)
        self.assertTrue(second.startswith("create issue-82 into issue-80 "), second)

    def test_open_is_safe_to_repeat(self):
        self.plant([card(41)])
        self.plant_prs([pr(141, "issue-41")])
        code, out, err = self.run_board("pr-open", "main", "41")
        self.assertEqual(code, 0, err)
        self.assertIn("already open", out)
        self.assertEqual(self.calls(), [])

    def test_open_refuses_other_bases(self):
        self.plant([card(41)])
        self.plant_prs([])
        for base in ("release", "issue-41", "main; rm"):
            code, _, _ = self.run_board("pr-open", base, "41")
            self.assertNotEqual(code, 0, base)
        self.assertEqual(self.calls(), [])


class PullRequestPermissions(unittest.TestCase):
    """Only narrow pull request permissions: reading is allowed, changing goes through the board script."""

    def setUp(self):
        with open(os.path.join(harness.ROOT, ".claude", "settings.json"), encoding="utf-8") as f:
            self.perms = json.load(f)["permissions"]

    def matches(self, kind, command):
        return [r for r in self.perms[kind] if r.startswith("Bash(")
                and fnmatch.fnmatchcase(command, r[len("Bash("):-1])]

    def test_reading_pull_requests_is_allowed_and_never_asks(self):
        for command in ("gh pr view 12", "gh pr list", "gh pr list --state open", "gh pr diff 12"):
            self.assertTrue(self.matches("allow", command), command)
            self.assertEqual(self.matches("ask", command), [], command)

    def test_changing_a_pull_request_directly_asks(self):
        for command in ("gh pr create --base main", "gh pr merge 12 --squash", "gh pr edit 12 --base main",
                        "gh pr close 12", "gh pr comment 12 --body x", "gh pr review 12 --approve"):
            self.assertTrue(self.matches("ask", command), command)

    def test_no_broad_pull_request_rule(self):
        for kind in ("allow", "ask", "deny"):
            for rule in self.perms[kind]:
                self.assertNotIn(rule, ("Bash(gh pr *)", "Bash(gh pr*)", "Bash(gh *)", "Bash(gh)"), kind)
        self.assertTrue(self.matches("allow", "scripts/board.sh pr-merge 12 Refs"),
                        "the board script is the way pull requests change")


if __name__ == "__main__":
    unittest.main()
