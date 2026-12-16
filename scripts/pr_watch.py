#!/usr/bin/env python3
"""Thông báo trên Mac khi có PR mới ở các repo trong agent.config.json. Chỉ đọc, không gọi Claude.

launchd chạy mỗi 2 phút: xem scripts/com.thanh.agent.pr-watch.plist.
Lần chạy đầu chỉ ghi nhớ các PR đang có, không thông báo.
"""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from morning_report import run  # noqa: E402

# File ẩn: agent tìm báo cáo mới nhất trong reports/ sẽ không nhặt nhầm
SEEN = ROOT / "reports" / ".pr-watch-seen.json"


def new_prs(prs: list[dict], seen: set[str], repos: set[str]) -> list[dict]:
    return [p for p in prs if p["url"] not in seen and p["repository"]["nameWithOwner"] in repos]


def notify(title: str, text: str) -> None:
    # Nội dung do người khác viết (tiêu đề PR): truyền qua argv để không bị hiểu thành lệnh AppleScript
    run(["osascript", "-e", "on run argv",
         "-e", 'display notification (item 1 of argv) with title (item 2 of argv) sound name "Glass"',
         "-e", "end run", "--", text, title])


def main() -> int:
    repos = {r["github"] for r in json.loads((ROOT / "agent.config.json").read_text())["repos"]}
    owners = [a for o in sorted({r.split("/")[0] for r in repos}) for a in ("--owner", o)]
    # shortcut: chỉ xem 50 PR mới nhất, tăng --limit nếu có hơn 50 PR được tạo trong lúc máy tắt
    # Không lọc --state: PR mở rồi merge ngay trong 2 phút vẫn được báo
    raw = run(["gh", "search", "prs", *owners, "--sort", "created", "--order", "desc", "--limit", "50",
               "--json", "repository,number,title,author,isDraft,url"])
    now = f"{dt.datetime.now():%Y-%m-%d %H:%M}"
    if raw is None:
        print(f"{now} pr_watch: không đọc được PR (mất mạng hoặc gh auth hết hạn)")
        return 1
    prs = json.loads(raw)
    first = not SEEN.exists()
    seen = set() if first else set(json.loads(SEEN.read_text()))
    if not first:
        for p in new_prs(prs, seen, repos):
            notify(f"PR mới: {p['repository']['name']} #{p['number']}" + (" [draft]" if p["isDraft"] else ""),
                   f"{p['author']['login']}: {p['title']}")
            print(f"{now} pr_watch: đã báo {p['url']}")
    SEEN.parent.mkdir(exist_ok=True)
    SEEN.write_text(json.dumps(sorted(seen | {p["url"] for p in prs})))
    return 0


if __name__ == "__main__":
    sys.exit(main())
