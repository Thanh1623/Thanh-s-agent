---
name: merge
description: Chạy cổng merge, xin xác nhận, rồi squash merge pull request
argument-hint: "[repo] <số PR>"
disable-model-invocation: true
allowed-tools: Bash(gh pr view *) Bash(python3 scripts/merge_gate.py *)
---

Merge pull request theo tham số: `$ARGUMENTS`

## Quy trình bắt buộc, theo đúng thứ tự

1. Xác định repo và số PR như lệnh `/pr` (đọc `agent.config.json`, hỏi nếu chưa rõ).
2. Chạy cổng: `python3 scripts/merge_gate.py <repo> <số>`.
   - Mã thoát 0: đủ điều kiện, sang bước 3.
   - Mã thoát 1: **dừng**. Báo từng lý do. Không tìm cách lách. Chỉ khi lý do duy nhất là
     "chạm file nhạy cảm" và Thanh nói rõ đã xem kỹ những file đó, mới chạy lại với
     `--allow-sensitive`. Mọi lý do khác không được ghi đè.
   - Mã thoát 2: báo lỗi, dừng.
3. Xem GitHub có bắt buộc approve không: `gh pr view <số> --repo <repo> --json reviewDecision`.
   Nếu là `REVIEW_REQUIRED` hoặc `CHANGES_REQUESTED`:
   - Tác giả PR là `vcb-dev`: **dừng**, `vcb-dev` không tự approve được. Báo Thanh nhờ người khác review.
   - `CHANGES_REQUESTED`: **dừng**, báo ai yêu cầu sửa gì. Không approve đè lên.
   - `REVIEW_REQUIRED` và tác giả khác `vcb-dev`: cần approve bằng `vcb-dev` trước khi merge.
4. Trình bày để Thanh quyết định: tiêu đề PR, tác giả, số file, kết quả CI, các cảnh báo
   (nếu có), có cần approve không, phương thức merge (squash) và mã commit đầu nhánh (`head_sha`).
   Hỏi: "Gõ ok để merge PR #<số> vào <base>", hoặc khi cần approve:
   "Gõ ok để approve (vcb-dev) rồi merge PR #<số> vào <base>".
5. **Chỉ khi Thanh trả lời xác nhận rõ ràng** (ví dụ "ok", "merge đi") thì mới chạy.
   Nếu cần approve, chạy trước:
   `gh pr review <số> --repo <repo> --approve`
   (luôn bằng `vcb-dev`, không đổi tài khoản), rồi merge:
   `gh pr merge <số> --repo <repo> --squash --match-head-commit <head_sha>`
   Nếu owner của repo là `Thanh1623` thì merge bằng `Thanh1623` (xem LESSONS):
   `gh auth switch -u Thanh1623 && gh pr merge ... ; gh auth switch -u vcb-dev`, rồi
   `gh auth status` để chắc đã về `vcb-dev`.
   Cờ `--match-head-commit` đảm bảo chỉ merge đúng phiên bản vừa kiểm tra. Nếu có người
   push thêm commit trong lúc chờ thì lệnh sẽ thất bại, khi đó chạy lại từ bước 2.
6. Kiểm tra lại: `gh pr view <số> --repo <repo> --json state,mergedAt,mergeCommit`.
   Chỉ báo "đã merge" khi `state` là `MERGED`.
7. Nếu repo có cấu hình `railway` trong config, gợi ý một dòng: "Muốn deploy thì chạy
   `/deploy <service>`". Không tự deploy.

## Không làm

- Không merge, không approve nếu chưa có xác nhận ở bước 5, kể cả khi cổng báo đủ điều kiện.
- Không approve PR mà cổng merge chặn, và không approve chỉ để làm nó qua cổng.
- Không dùng `--admin`, không bỏ `--match-head-commit`, không dùng `gh api` để merge.
- Không xóa nhánh sau khi merge (không dùng `--delete-branch`): nhánh như `thanhnd_fe_dev` được dùng tiếp lâu dài.
- Không merge nhiều PR cùng lúc. Mỗi PR một lần xác nhận.
