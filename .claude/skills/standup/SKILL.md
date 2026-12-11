---
name: standup
description: Nháp standup từ commit và PR của Thanh trong 24 giờ qua, không đăng ở đâu cả
disable-model-invocation: true
allowed-tools: Bash(gh pr list *) Bash(gh search commits *) Bash(gh pr view *)
---

Soạn nháp standup.

## Cách làm (chỉ đọc)

1. Lấy danh sách repo trong `agent.config.json`. Xác định mốc thời gian: 24 giờ qua, hoặc từ thứ Sáu
   nếu hôm nay là thứ Hai.
2. Với mỗi repo, thu thập hoạt động của chính Thanh (`@me`):
   - PR: `gh pr list --repo <repo> --author "@me" --state all --limit 20 --json number,title,state,updatedAt,mergedAt,url`
   - Commit: `gh search commits --author <owner trong config> --repo <repo> --committer-date ">=<YYYY-MM-DD>"`
     (dùng tên đăng nhập GitHub của Thanh, lấy từ trường `owner`; nếu không ra kết quả thì hỏi lại tên)
   - PR đang chờ Thanh review: `gh pr list --repo <repo> --search "review-requested:@me" --state open`
3. Chỉ viết dựa trên dữ liệu thật. Nếu không có hoạt động nào thì nói thẳng, đừng bịa.

## Định dạng

```
**Hôm qua**
- ...
**Hôm nay**
- ... (dựa trên PR đang mở và PR chờ review; ghi "đề xuất" nếu là suy đoán)
**Vướng mắc**
- ... (PR bị chặn, CI fail, đang chờ review; bỏ trống nếu không có)
```

Mỗi gạch đầu dòng ngắn, có số PR nếu có. Cuối cùng hỏi Thanh có muốn chỉnh gì không.
Không đăng lên Slack hay bất kỳ nơi nào.
