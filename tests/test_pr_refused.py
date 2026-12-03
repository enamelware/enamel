# Copyright (c) 2026 Mario Carabotta
# SPDX-License-Identifier: MIT
"""Issue #46: pull requests change only through the board script.

A pull request command typed directly that changes anything, and a direct call
to GitHub's interface that writes to pull requests, is refused by the shared
settings: never allowed and never only asked about, so a session goes back to
scripts/board.sh without stopping. Reading pull requests stays allowed, and the
board script's own pull request commands stay allowed (the settings only match
the command a session types, never the gh calls inside the script; the script's
pull request commands are run against a stand-in for GitHub in
tests/test_merge_step.py).

    scripts/test.sh unit tests.test_pr_refused
"""
import fnmatch, json, os, re, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SETTINGS = os.path.join(ROOT, ".claude", "settings.json")

PR_WRITES = ("create", "merge", "edit", "close", "reopen", "ready", "review", "comment",
             "revert", "update-branch", "lock", "unlock")
API_WRITES = (
    "gh api -X PATCH repos/example/enamel/pulls/12 -f base=main",
    "gh api repos/example/enamel/pulls/12 -X PATCH -f base=main",
    "gh api --method PUT repos/example/enamel/pulls/12/merge",
    "gh api repos/example/enamel/pulls/12/merge --method PUT",
    "gh api repos/example/enamel/pulls -f head=issue-1 -f base=main -f title=x",
    "gh api -f title=x repos/example/enamel/pulls",
    "gh api repos/example/enamel/pulls -F draft=true",
    "gh api -F draft=true repos/example/enamel/pulls",
    "gh api repos/example/enamel/pulls/12/reviews --input review.json",
    "gh api --input body.json repos/example/enamel/pulls",
)
READS = ("gh pr list", "gh pr list --state open", "gh pr view 12", "gh pr diff 12",
         "gh api repos/example/enamel/pulls", "gh api repos/example/enamel/pulls/12 --jq .base.ref",
         "gh api --paginate repos/example/enamel/pulls/12/files")


def pr_commands():
    for sub in PR_WRITES:
        yield f"gh pr {sub} 12"
        yield f"gh pr {sub} 12 --repo example/enamel"
    yield "gh pr create --base main --title x --body y"


class PullRequestsRefused(unittest.TestCase):
    def setUp(self):
        with open(SETTINGS, encoding="utf-8") as f:
            self.perms = json.load(f)["permissions"]

    def matches(self, kind, command):
        return [r for r in self.perms.get(kind, []) if r.startswith("Bash(")
                and fnmatch.fnmatchcase(command, r[len("Bash("):-1])]

    def outcome(self, command):
        for kind in ("deny", "ask", "allow"):
            if self.matches(kind, command):
                return kind
        return "none"

    def test_changing_a_pull_request_directly_is_refused(self):
        for command in pr_commands():
            self.assertEqual(self.outcome(command), "deny", command)

    def test_writing_to_pull_requests_through_the_api_is_refused(self):
        for command in API_WRITES:
            self.assertEqual(self.outcome(command), "deny", command)

    def test_no_pull_request_change_is_allowed_or_only_asked(self):
        for command in pr_commands():
            self.assertEqual(self.matches("allow", command), [], command)
            self.assertEqual(self.matches("ask", command), [], command)
        for kind in ("allow", "ask"):
            for rule in self.perms.get(kind, []):
                m = re.match(r"Bash\(gh pr ([a-z-]+)", rule)
                self.assertFalse(m and m.group(1) in PR_WRITES, f"{kind}: {rule}")
                self.assertFalse(rule.startswith("Bash(gh api") and "pulls" in rule, f"{kind}: {rule}")

    def test_every_changing_pull_request_rule_is_on_the_deny_list(self):
        for sub in PR_WRITES:
            self.assertIn(f"Bash(gh pr {sub}*)", self.perms["deny"], sub)

    def test_reading_pull_requests_is_still_allowed(self):
        for command in READS:
            self.assertEqual(self.outcome(command), "allow", command)

    def test_the_board_scripts_pull_request_commands_are_allowed(self):
        for command in ("scripts/board.sh pr-open main 46", "scripts/board.sh pr-merge 12 Refs",
                        "scripts/board.sh pr-retarget issue-46", "scripts/board.sh close-done",
                        "scripts/board.sh prs"):
            self.assertEqual(self.outcome(command), "allow", command)


if __name__ == "__main__":
    unittest.main()
