---
name: ci
description: Tìm nguyên nhân CI đỏ trên một PR hoặc workflow run và đề xuất bản sửa
argument-hint: "[repo] <số PR hoặc run id>"
disable-model-invocation: true
allowed-tools: Bash(gh pr checks *) Bash(gh pr view *) Bash(gh run list *) Bash(gh run view *)
---

Chẩn đoán CI theo tham số: `$ARGUMENTS`

## Cách làm

1. Xác định repo (đọc `agent.config.json`, hỏi nếu chưa rõ).
2. Nếu tham số là số PR: `gh pr checks <số> --repo <repo>` để thấy job nào fail, rồi lấy run id
   từ link của check. Nếu là run id thì dùng thẳng.
3. Đọc log phần lỗi: `gh run view <run-id> --repo <repo> --log-failed`. Chỉ đọc đoạn quanh lỗi,
   không dán nguyên log dài vào câu trả lời.
4. Phân loại nguyên nhân:
   - **Lỗi code thật** (test fail, lỗi type, lint): chỉ ra file, dòng, và vì sao.
   - **Lỗi môi trường hoặc flaky** (timeout mạng, runner hết bộ nhớ, test không ổn định):
     nói rõ là nghi ngờ, và đề xuất chạy lại.
   - **Lỗi cấu hình** (thiếu secret, sai phiên bản Node/Python, cache hỏng).
5. Đề xuất cách sửa cụ thể. Nếu cần sửa code:
   - Hỏi Thanh có muốn bạn sửa không, và repo đã clone ở thư mục nào trên máy.
   - Làm trên nhánh `claude/fix-ci-<chủ-đề>`, chạy lệnh test/lint/build trong `agent.config.json`
     của repo đó để xác nhận trước khi đề xuất push. Config không ghi lệnh thì lấy từ `scripts` trong
     `package.json` (hoặc `pyproject.toml`, `pubspec.yaml`) và nói rõ đã dùng lệnh nào.
   - Mọi `git push` đều cần Thanh xác nhận. Không push vào `main`.

## Định dạng trả lời

- Dòng 1: nguyên nhân chính trong một câu.
- Bằng chứng: trích tối đa vài dòng log quan trọng.
- Mức độ chắc chắn (chắc / nghi ngờ) và cách kiểm chứng.
- Đề xuất hành động tiếp theo.

Tuyệt đối không in secret nếu thấy chúng xuất hiện trong log, hãy che đi và cảnh báo Thanh.
