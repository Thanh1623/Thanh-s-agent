---
name: health
description: Kiểm tra sức khỏe các service Railway qua trạng thái, log gần nhất và URL sức khỏe
argument-hint: "[service|all]"
disable-model-invocation: true
allowed-tools: Bash(railway status *) Bash(railway logs *) Bash(gh run list *)
---

Kiểm tra sức khỏe theo tham số: `$ARGUMENTS` (bỏ trống nghĩa là `all`)

## Cách làm (chỉ đọc)

1. Lấy danh sách service từ `agent.config.json` (`railway.service`). Tham số là tên service thì chỉ
   kiểm tra service đó.
2. Với mỗi service:
   - `railway status` để xem trạng thái deployment.
   - `railway logs --service <tên>`, lấy khoảng 100 dòng cuối. Tìm: `ERROR`, `Exception`,
     `Traceback`, `ECONNREFUSED`, `timeout`, `out of memory`, mã HTTP 4xx/5xx lặp lại.
   - Nếu `health_url` có giá trị: gọi một yêu cầu GET đơn giản, chỉ lấy mã trạng thái.
3. Riêng dịch vụ crawl video (Threads, Facebook, TikTok): để ý các dấu hiệu nguồn chặn hoặc đổi
   giao diện, như 403, 429, trang đăng nhập bất ngờ, kết quả rỗng liên tục, hay lỗi parse. Nói rõ
   nếu thấy crawler của một nền tảng bị hỏng riêng.
4. Không in giá trị biến môi trường. Nếu log chứa token hoặc key thì che đi và cảnh báo.

## Định dạng trả lời

Một bảng ngắn, mỗi service một dòng:

| Service | Trạng thái | Vấn đề chính | Gợi ý |
|---|---|---|---|

Dùng ✅ (ổn), ⚠️ (cần theo dõi), ❌ (hỏng). Dưới bảng, nêu chi tiết cho các dòng ⚠️ và ❌ kèm
trích dẫn log ngắn. Không kết luận "ổn" khi không đọc được log, hãy nói rõ là không kiểm tra được.
