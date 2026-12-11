---
name: deps
description: Báo cáo thư viện lỗi thời và lỗ hổng bảo mật của một repo, chỉ báo cáo
argument-hint: "[repo]"
disable-model-invocation: true
allowed-tools: Bash(npm outdated *) Bash(npm audit *) Bash(pip list *)
---

Kiểm tra dependency của repo: `$ARGUMENTS`

## Cách làm

1. Xác định repo trong `agent.config.json` và hỏi Thanh repo đã clone ở thư mục nào trên máy
   (hoặc dùng `/add-dir`). Không có bản clone thì dừng và nói rõ, đừng đoán.
2. Chạy trong thư mục repo:
   - Node (Next/Nest/React): `npm outdated --json` và `npm audit --json`
   - Python: `pip list --outdated --format=json`. Nếu đã cài `pip-audit` thì dùng thêm.
3. Báo cáo: nhóm theo mức độ.
   - **Lỗ hổng** (critical/high trước), kèm gói, phiên bản đang dùng, bản vá.
   - **Lỗi thời nhiều phiên bản** (khác major) và **lỗi thời nhẹ** (minor/patch).
   - Đánh dấu gói nào nâng cấp có nguy cơ phá vỡ (major version), nên đọc changelog trước.
4. Đề xuất thứ tự nâng cấp: vá bảo mật trước, rồi patch/minor, major để sau.

Chỉ báo cáo. Không sửa `package.json`, không chạy `npm install`, không tạo PR, trừ khi Thanh yêu cầu
riêng sau khi đọc báo cáo.
