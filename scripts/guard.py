#!/usr/bin/env python3
"""Hook PreToolUse cho lệnh Bash: chặn các cách "đi vòng" qua luật quyền.

Luật trong .claude/settings.json chỉ khớp với dạng lệnh thông thường, ví dụ
`gh pr merge ...`. Chúng KHÔNG chặn các dạng như `bash -c "gh pr merge 1"`,
`/usr/bin/gh pr merge 1` hay `git -C . push`. Hook này chặn các dạng đó khi lệnh có
nhắc tới gh, git hoặc railway. Lệnh thông thường vẫn do luật ask/deny xử lý.

Claude Code gửi JSON qua stdin. Thoát với mã 2 nghĩa là chặn lệnh, lý do ghi ở stderr.
"""
from __future__ import annotations

import json
import re
import sys

BYPASS = re.compile(
    r"(\b(sh|bash|zsh|dash)\s+-\w*c\b"      # bash -c "..."
    r"|\beval\b"                              # eval ...
    r"|(^|[\s;&|(`])/\S*/(gh|git|railway)\b"  # /usr/bin/gh ...
    r"|\bgit\s+-[Cc]\b"                       # git -C ... / git -c ...
    r"|\benv\s+\S*\b(gh|git|railway)\b"       # env gh ...
    r"|\bbase64\b"                            # giải mã rồi chạy
    r")"
)
MENTIONS = re.compile(r"\b(gh|git|railway)\b")
# Luôn chặn, dù lệnh không nhắc tên công cụ nào: nội dung bị giấu nên luật không soi được.
ALWAYS_BLOCK = re.compile(
    r"(\|\s*(sudo\s+)?(sh|bash|zsh|dash)\b"            # ... | sh
    r"|\$\([^)]*base64\s+(-d|--decode)"                # $(... base64 -d)
    r"|`[^`]*base64\s+(-d|--decode)"                   # `... base64 -d`
    r")"
)


def check(command: str) -> str | None:
    """Trả về lý do chặn, hoặc None nếu cho qua để luật quyền xử lý tiếp."""
    if ALWAYS_BLOCK.search(command):
        return (
            "Lệnh đưa nội dung vào shell qua pipe hoặc giải mã base64 rồi chạy. "
            "Nội dung bị giấu nên không kiểm tra được, hãy viết lệnh rõ ràng."
        )
    if BYPASS.search(command) and MENTIONS.search(command):
        return (
            "Lệnh dùng dạng đi vòng (bash -c, eval, đường dẫn tuyệt đối, git -C, ...) "
            "với gh/git/railway. Hãy chạy lệnh ở dạng thông thường để luật quyền áp dụng."
        )
    return None


def main() -> int:
    try:
        data = json.load(sys.stdin)
    except Exception:  # noqa: BLE001 - dữ liệu lạ thì để luật quyền xử lý
        return 0
    if data.get("tool_name") != "Bash":
        return 0
    command = (data.get("tool_input") or {}).get("command", "")
    reason = check(command)
    if reason:
        print(f"[guard] {reason}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
