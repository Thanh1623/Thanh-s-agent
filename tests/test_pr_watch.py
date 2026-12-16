import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from pr_watch import new_prs  # noqa: E402


def pr(repo, n):
    return {"url": f"https://github.com/{repo}/pull/{n}", "repository": {"nameWithOwner": repo}}


class NewPrs(unittest.TestCase):
    def test_only_unseen_prs_of_configured_repos(self):
        old, new, other = pr("o/a", 1), pr("o/a", 2), pr("o/khac", 3)
        self.assertEqual(new_prs([new, other, old], {old["url"]}, {"o/a"}), [new])


if __name__ == "__main__":
    unittest.main()
