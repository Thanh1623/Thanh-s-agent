#!/usr/bin/env python3
"""Cổng kiểm tra trước khi merge một pull request.

Script này CHỈ ĐỌC: nó lấy dữ liệu PR bằng `gh pr view` rồi quyết định PR có đủ điều
kiện merge hay không theo chính sách trong agent.config.json. Nó không merge gì cả.

Dùng:
    python3 scripts/merge_gate.py <owner/repo> <số PR> [--allow-sensitive]

Mã thoát: 0 = đủ điều kiện, 1 = bị chặn, 2 = lỗi (không lấy được dữ liệu...).
Kết quả in ra dạng JSON để agent đọc.
"""
from __future__ import annotations

import argparse
import fnmatch
import json
import re
import subprocess
import sys
from pathlib import Path

PR_FIELDS = (
    "number,title,state,isDraft,baseRefName,headRefName,headRefOid,mergeable,"
    "mergeStateStatus,reviewDecision,statusCheckRollup,files,author,labels,url"
)

DEFAULT_POLICY = {
    "method": "squash",
    "require_approval": True,
    "require_ci": True,
    "allowed_bases": ["main"],
    "blocked_labels": ["do-not-merge", "wip", "hold"],
    "sensitive_paths": [
        "**/migrations/**",
        "**/*.sql",
        "**/.env*",
        "**/Dockerfile",
        "**/railway.json",
        "**/railway.toml",
        "**/.github/workflows/**",
        "**/*.pem",
        "**/*.key",
    ],
}

GOOD_CONCLUSIONS = {"SUCCESS", "NEUTRAL", "SKIPPED"}
GOOD_MERGE_STATES = {"CLEAN", "HAS_HOOKS"}
MERGE_STATE_MESSAGES = {
    "BEHIND": "Nhánh PR tụt hậu so với nhánh gốc, cần cập nhật (rebase hoặc merge base)",
    "BLOCKED": "Bị chặn bởi branch protection (thiếu review hoặc check bắt buộc)",
    "UNSTABLE": "Có check không bắt buộc đang fail",
    "DIRTY": "Có conflict với nhánh gốc",
    "DRAFT": "PR đang là draft",
    "UNKNOWN": "GitHub chưa tính xong trạng thái merge",
}
REPO_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")


def resolve_policy(config: dict, repo: str) -> dict:
    """Gộp chính sách mặc định, chính sách chung và chính sách riêng của repo."""
    policy = dict(DEFAULT_POLICY)
    policy.update(config.get("merge_policy", {}))
    for item in config.get("repos", []):
        if item.get("github") == repo:
            policy.update(item.get("merge_policy", {}))
    return policy


def check_result(check: dict) -> tuple[str, str]:
    """Trả về (tên, 'ok' | 'pending' | 'fail') cho một mục trong statusCheckRollup."""
    name = check.get("name") or check.get("context") or "?"
    if "status" not in check and "conclusion" not in check and "state" in check:
        # StatusContext (trạng thái kiểu cũ)
        state = (check.get("state") or "").upper()
        if state == "SUCCESS":
            return name, "ok"
        if state in ("PENDING", "EXPECTED"):
            return name, "pending"
        return name, "fail"
    # CheckRun
    if (check.get("status") or "").upper() != "COMPLETED":
        return name, "pending"
    conclusion = (check.get("conclusion") or "").upper()
    return name, "ok" if conclusion in GOOD_CONCLUSIONS else "fail"


def sensitive_hits(paths: list[str], patterns: list[str]) -> list[str]:
    """Các đường dẫn khớp với một mẫu nhạy cảm bất kỳ."""
    hits = []
    for path in paths:
        norm = path.replace("\\", "/")
        for pattern in patterns:
            if fnmatch.fnmatch(norm, pattern) or fnmatch.fnmatch("/" + norm, pattern):
                hits.append(path)
                break
    return hits


def evaluate(pr: dict, policy: dict, allow_sensitive: bool = False) -> dict:
    reasons: list[str] = []
    warnings: list[str] = []

    state = (pr.get("state") or "").upper()
    if state != "OPEN":
        reasons.append(f"PR không ở trạng thái OPEN (hiện là {pr.get('state')})")
    if pr.get("isDraft"):
        reasons.append("PR đang là draft")

    base = pr.get("baseRefName")
    if base not in policy["allowed_bases"]:
        allowed = ", ".join(policy["allowed_bases"])
        reasons.append(f"Nhánh đích '{base}' không nằm trong danh sách cho phép ({allowed})")

    mergeable = (pr.get("mergeable") or "").upper()
    if mergeable == "CONFLICTING":
        reasons.append("Có conflict với nhánh gốc")
    elif mergeable != "MERGEABLE":
        reasons.append("GitHub chưa xác định được PR có merge được không, hãy thử lại sau ít phút")

    merge_state = (pr.get("mergeStateStatus") or "").upper()
    decision = (pr.get("reviewDecision") or "").upper()
    # BLOCKED chỉ vì thiếu review: skill /merge sẽ approve bằng vcb-dev; CI vẫn được kiểm ở dưới
    needs_review = merge_state == "BLOCKED" and decision == "REVIEW_REQUIRED"
    skip_state = (
        (merge_state == "DIRTY" and mergeable == "CONFLICTING")
        or (merge_state == "DRAFT" and pr.get("isDraft"))
        or (merge_state == "UNKNOWN" and mergeable != "MERGEABLE")
        or needs_review
    )
    if needs_review:
        warnings.append("GitHub bắt buộc review: cần approve (vcb-dev) trước khi merge")
    if merge_state not in GOOD_MERGE_STATES and not skip_state:
        reasons.append(MERGE_STATE_MESSAGES.get(merge_state, f"Trạng thái merge bất thường: {merge_state or 'trống'}"))

    if policy["require_ci"]:
        rollup = pr.get("statusCheckRollup") or []
        if not rollup:
            reasons.append("Không có CI check nào chạy trên PR này")
        results = [check_result(c) for c in rollup]
        failed = sorted({n for n, s in results if s == "fail"})
        pending = sorted({n for n, s in results if s == "pending"})
        if failed:
            reasons.append("CI fail: " + ", ".join(failed))
        if pending:
            reasons.append("CI chưa chạy xong: " + ", ".join(pending))

    if decision == "CHANGES_REQUESTED":
        reasons.append("Reviewer đã yêu cầu thay đổi (changes requested)")
    elif policy["require_approval"] and decision != "APPROVED":
        if decision == "REVIEW_REQUIRED":
            reasons.append("Chưa đủ approve")
        else:
            reasons.append(
                "Không xác minh được approve (repo chưa bật yêu cầu review). "
                "Nếu bạn làm một mình, đặt require_approval=false trong agent.config.json"
            )
    elif not policy["require_approval"] and decision != "APPROVED":
        warnings.append("Bỏ qua yêu cầu approve theo cấu hình")

    labels = {(label.get("name") or "").lower() for label in pr.get("labels") or []}
    blocked = sorted(labels & {x.lower() for x in policy["blocked_labels"]})
    if blocked:
        reasons.append("PR có label chặn merge: " + ", ".join(blocked))

    files = [f.get("path", "") for f in pr.get("files") or []]
    if len(files) >= 100:
        warnings.append("PR có từ 100 file trở lên, danh sách file có thể bị cắt, hãy xem diff thủ công")
    hits = sensitive_hits(files, policy["sensitive_paths"])
    if hits and not allow_sensitive:
        reasons.append("Chạm file nhạy cảm, cần người xem kỹ: " + ", ".join(hits))
    elif hits:
        warnings.append("Đã cho phép chạm file nhạy cảm (--allow-sensitive): " + ", ".join(hits))

    author = pr.get("author") or {}
    return {
        "ok": not reasons,
        "reasons": reasons,
        "warnings": warnings,
        "pr": {
            "number": pr.get("number"),
            "title": pr.get("title"),
            "url": pr.get("url"),
            "author": author.get("login") if isinstance(author, dict) else author,
            "base": base,
            "head": pr.get("headRefName"),
            "head_sha": pr.get("headRefOid"),
            "files_changed": len(files),
            "merge_method": policy["method"],
        },
    }


def fetch_pr(repo: str, number: int) -> dict:
    proc = subprocess.run(
        ["gh", "pr", "view", str(number), "--repo", repo, "--json", PR_FIELDS],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.strip() or "gh pr view thất bại")
    return json.loads(proc.stdout)


def load_config(path: str) -> dict:
    p = Path(path)
    if not p.exists():
        return {}
    with p.open(encoding="utf-8") as fh:
        return json.load(fh)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Cổng kiểm tra trước khi merge PR (chỉ đọc).")
    parser.add_argument("repo", help="dạng owner/name")
    parser.add_argument("number", type=int, help="số PR")
    parser.add_argument(
        "--config",
        default=str(Path(__file__).resolve().parent.parent / "agent.config.json"),
    )
    parser.add_argument("--allow-sensitive", action="store_true", help="chỉ dùng khi chủ repo đã đồng ý rõ ràng")
    parser.add_argument("--pr-json", help="đọc dữ liệu PR từ file JSON thay vì gọi gh (dùng để thử)")
    args = parser.parse_args(argv)

    if not REPO_RE.match(args.repo):
        print(json.dumps({"error": f"repo không hợp lệ: {args.repo}"}, ensure_ascii=False))
        return 2
    try:
        config = load_config(args.config)
        if args.pr_json:
            pr = json.loads(Path(args.pr_json).read_text(encoding="utf-8"))
        else:
            pr = fetch_pr(args.repo, args.number)
    except Exception as exc:  # noqa: BLE001 - báo lỗi gọn cho agent
        print(json.dumps({"error": str(exc)}, ensure_ascii=False))
        return 2

    result = evaluate(pr, resolve_policy(config, args.repo), allow_sensitive=args.allow_sensitive)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
