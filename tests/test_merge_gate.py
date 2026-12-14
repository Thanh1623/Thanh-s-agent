import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import merge_gate as mg  # noqa: E402


def good_pr(**over):
    pr = {
        "number": 42,
        "title": "Thêm API",
        "state": "OPEN",
        "isDraft": False,
        "baseRefName": "main",
        "headRefName": "feat/x",
        "headRefOid": "abc123",
        "mergeable": "MERGEABLE",
        "mergeStateStatus": "CLEAN",
        "reviewDecision": "APPROVED",
        "statusCheckRollup": [
            {"name": "test", "status": "COMPLETED", "conclusion": "SUCCESS"},
            {"name": "lint", "status": "COMPLETED", "conclusion": "SKIPPED"},
        ],
        "files": [{"path": "src/app.ts", "additions": 3, "deletions": 1}],
        "author": {"login": "thanh"},
        "labels": [],
        "url": "https://github.com/o/r/pull/42",
    }
    pr.update(over)
    return pr


def policy(**over):
    p = copy.deepcopy(mg.DEFAULT_POLICY)
    p.update(over)
    return p


class EvaluateTests(unittest.TestCase):
    def test_good_pr_passes(self):
        r = mg.evaluate(good_pr(), policy())
        self.assertTrue(r["ok"], r["reasons"])
        self.assertEqual(r["pr"]["head_sha"], "abc123")

    def test_draft_blocked(self):
        r = mg.evaluate(good_pr(isDraft=True, mergeStateStatus="DRAFT"), policy())
        self.assertFalse(r["ok"])
        self.assertEqual(sum("draft" in x for x in r["reasons"]), 1)

    def test_closed_blocked(self):
        self.assertFalse(mg.evaluate(good_pr(state="MERGED"), policy())["ok"])

    def test_wrong_base_blocked(self):
        r = mg.evaluate(good_pr(baseRefName="develop"), policy())
        self.assertFalse(r["ok"])

    def test_conflict_reported_once(self):
        r = mg.evaluate(good_pr(mergeable="CONFLICTING", mergeStateStatus="DIRTY"), policy())
        self.assertFalse(r["ok"])
        self.assertEqual(sum("conflict" in x for x in r["reasons"]), 1)

    def test_unknown_mergeable_blocked(self):
        r = mg.evaluate(good_pr(mergeable="UNKNOWN", mergeStateStatus="UNKNOWN"), policy())
        self.assertFalse(r["ok"])
        self.assertEqual(len(r["reasons"]), 1)

    def test_behind_blocked(self):
        self.assertFalse(mg.evaluate(good_pr(mergeStateStatus="BEHIND"), policy())["ok"])

    def test_ci_failure_blocked(self):
        rollup = [{"name": "test", "status": "COMPLETED", "conclusion": "FAILURE"}]
        r = mg.evaluate(good_pr(statusCheckRollup=rollup), policy())
        self.assertFalse(r["ok"])
        self.assertTrue(any("CI fail" in x for x in r["reasons"]))

    def test_ci_pending_blocked(self):
        rollup = [{"name": "test", "status": "IN_PROGRESS", "conclusion": ""}]
        r = mg.evaluate(good_pr(statusCheckRollup=rollup), policy())
        self.assertTrue(any("chưa chạy xong" in x for x in r["reasons"]))

    def test_no_checks_blocked_unless_not_required(self):
        self.assertFalse(mg.evaluate(good_pr(statusCheckRollup=[]), policy())["ok"])
        self.assertTrue(mg.evaluate(good_pr(statusCheckRollup=[]), policy(require_ci=False))["ok"])

    def test_status_context_handled(self):
        ok = [{"context": "ci/legacy", "state": "SUCCESS"}]
        bad = [{"context": "ci/legacy", "state": "FAILURE"}]
        wait = [{"context": "ci/legacy", "state": "PENDING"}]
        self.assertTrue(mg.evaluate(good_pr(statusCheckRollup=ok), policy())["ok"])
        self.assertFalse(mg.evaluate(good_pr(statusCheckRollup=bad), policy())["ok"])
        self.assertFalse(mg.evaluate(good_pr(statusCheckRollup=wait), policy())["ok"])

    def test_approval_rules(self):
        self.assertFalse(mg.evaluate(good_pr(reviewDecision="REVIEW_REQUIRED"), policy())["ok"])
        self.assertFalse(mg.evaluate(good_pr(reviewDecision=""), policy())["ok"])
        self.assertTrue(mg.evaluate(good_pr(reviewDecision=""), policy(require_approval=False))["ok"])

    def test_blocked_only_by_review_passes_with_warning(self):
        pr = good_pr(mergeStateStatus="BLOCKED", reviewDecision="REVIEW_REQUIRED")
        r = mg.evaluate(pr, policy(require_approval=False))
        self.assertTrue(r["ok"], r["reasons"])
        self.assertTrue(any("cần approve" in w for w in r["warnings"]))
        # vẫn chặn khi CI fail, khi chính sách bắt buộc approve, hoặc BLOCKED vì lý do khác
        bad_ci = [{"name": "test", "status": "COMPLETED", "conclusion": "FAILURE"}]
        self.assertFalse(mg.evaluate(dict(pr, statusCheckRollup=bad_ci), policy(require_approval=False))["ok"])
        self.assertFalse(mg.evaluate(pr, policy())["ok"])
        self.assertFalse(mg.evaluate(good_pr(mergeStateStatus="BLOCKED"), policy(require_approval=False))["ok"])

    def test_changes_requested_always_blocks(self):
        r = mg.evaluate(good_pr(reviewDecision="CHANGES_REQUESTED"), policy(require_approval=False))
        self.assertFalse(r["ok"])

    def test_blocked_label(self):
        r = mg.evaluate(good_pr(labels=[{"name": "WIP"}]), policy())
        self.assertFalse(r["ok"])

    def test_sensitive_paths(self):
        files = [{"path": "db/migrations/001_init.sql"}, {"path": ".env.production"}]
        r = mg.evaluate(good_pr(files=files), policy())
        self.assertFalse(r["ok"])
        r2 = mg.evaluate(good_pr(files=files), policy(), allow_sensitive=True)
        self.assertTrue(r2["ok"])
        self.assertTrue(r2["warnings"])

    def test_root_level_sensitive_files(self):
        for path in ("Dockerfile", "railway.json", ".github/workflows/ci.yml", "svc/Dockerfile"):
            r = mg.evaluate(good_pr(files=[{"path": path}]), policy())
            self.assertFalse(r["ok"], path)

    def test_normal_files_not_sensitive(self):
        files = [{"path": "src/migrations-helper.ts"}, {"path": "README.md"}]
        self.assertTrue(mg.evaluate(good_pr(files=files), policy())["ok"])

    def test_many_files_warns(self):
        files = [{"path": f"src/f{i}.ts"} for i in range(100)]
        r = mg.evaluate(good_pr(files=files), policy())
        self.assertTrue(r["ok"])
        self.assertTrue(any("100 file" in w for w in r["warnings"]))


class PolicyTests(unittest.TestCase):
    CONFIG = {
        "merge_policy": {"require_approval": True, "allowed_bases": ["main"]},
        "repos": [{"github": "o/solo", "merge_policy": {"require_approval": False}}],
    }

    def test_repo_override(self):
        self.assertFalse(mg.resolve_policy(self.CONFIG, "o/solo")["require_approval"])
        self.assertTrue(mg.resolve_policy(self.CONFIG, "o/team")["require_approval"])

    def test_defaults_fill_missing(self):
        p = mg.resolve_policy({}, "o/x")
        self.assertEqual(p["method"], "squash")
        self.assertTrue(p["sensitive_paths"])


class CliTests(unittest.TestCase):
    def run_cli(self, pr, *extra, repo="o/r"):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "pr.json"
            f.write_text(json.dumps(pr), encoding="utf-8")
            return mg.main([repo, "42", "--pr-json", str(f), "--config", str(Path(tmp) / "none.json"), *extra])

    def test_exit_codes(self):
        self.assertEqual(self.run_cli(good_pr()), 0)
        self.assertEqual(self.run_cli(good_pr(isDraft=True)), 1)
        self.assertEqual(self.run_cli(good_pr(), repo="không hợp lệ"), 2)


if __name__ == "__main__":
    unittest.main()
