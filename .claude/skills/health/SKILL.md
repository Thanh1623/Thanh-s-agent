---
name: health
description: Kiểm tra sức khỏe các service Railway qua trạng thái, log gần nhất và URL sức khỏe
argument-hint: "[service|all]"
disable-model-invocation: true
allowed-tools: Bash(railway status *) Bash(railway logs *) Bash(railway deployment list *) Bash(railway metrics *) Bash(gh run list *)
---

Kiểm tra sức khỏe theo tham số: `$ARGUMENTS` (bỏ trống nghĩa là `all`)

<!-- Phỏng theo railwayapp/railway-skills (MIT, © 2026 Railway Corporation), chỉ giữ phần đọc. -->

## Cách làm (chỉ đọc)

1. Lấy danh sách service từ `agent.config.json`: `repos[].railway` và `railway_only[]`. Tham số là tên
   service, tên repo hoặc tên dự án (ví dụ "CQA") thì chỉ kiểm tra các service khớp. `all` thì bỏ qua
   database (Redis, Postgres) và service đã ghi là "bản cũ", trừ khi Thanh hỏi riêng.
   Mỗi lệnh chạy riêng, luôn có `--service <tên> --project <ID> --environment <env>` (ID tra từ
   `railway_projects`) và `--lines` hoặc `--since` (thiếu giới hạn thì `railway logs` chạy mãi không dừng).
   Service đang `SLEEPING` thì báo là đang ngủ, không gọi `health_url` để khỏi đánh thức.
2. Với mỗi service:
   - `railway deployment list --service <tên> --limit 3 --json`: trạng thái deployment gần nhất.
   - `railway logs --service <tên> --since 1h --lines 200 --filter "@level:error"`: lỗi trong 1 giờ.
     Không có gì thì đọc thêm `--filter "@level:warn"`. Ngoài ra để ý `Exception`, `Traceback`,
     `ECONNREFUSED`, `timeout`, `out of memory`.
   - `railway logs --service <tên> --http --status ">=400" --since 1h --lines 100`: request lỗi,
     gom theo đường dẫn và mã.
   - `railway metrics --service <tên> --since 1h --json`: CPU, RAM, mạng. Báo nếu gần chạm giới hạn.
   - Nếu `health_url` có giá trị: gọi một yêu cầu GET đơn giản, chỉ lấy mã trạng thái.
   Cờ nào CLI báo không hỗ trợ thì bỏ cờ đó và nói rõ, không đoán.
3. Có lỗi thì phân loại trước khi gợi ý cách sửa:
   - **Build**: deployment `FAILED` lúc build, xem `railway logs --service <tên> --build --lines 200`.
   - **Runtime**: build xong nhưng `CRASHED` hoặc restart liên tục: lệnh start sai, không nghe `$PORT`,
     thiếu biến môi trường (chỉ nói tên biến nghi thiếu, không đọc giá trị), dịch vụ phụ thuộc chết.
   - **Cấu hình**: chạy tốt rồi hỏng sau khi đổi cấu hình: hỏi Thanh vừa đổi gì trên dashboard.
   - **Mạng**: domain lỗi, gọi giữa service thất bại: xem log HTTP và `--network --status dropped`.
   Nếu Thanh hỏi về cấu hình (CPU, RAM) hoặc RAM/CPU cao, xem thêm 7 ngày:
   `railway metrics --service <tên> --since 7d --raw --json --cpu --memory` (thiếu `--raw` thì CLI báo lỗi
   `stepSeconds`). Rồi đề xuất, kèm số đo làm căn cứ:
   - Số theo giờ bị cộng dồn khi bản cũ và bản mới chạy chồng lúc deploy, nên có thể vượt cả giới hạn.
     Thấy đỉnh lạ thì đối chiếu `railway deployment list` và lấy lại `--since/--until` hẹp quanh giờ đó.
   - RAM nhiều lần trên 85% giới hạn khi không deploy: đề xuất tăng, và tìm việc gì gây ra trong log.
   - RAM chỉ tăng, không giảm khi hết việc: nghi rò rỉ, tăng giới hạn chỉ là tạm.
   - Không có giới hạn thật (ví dụ 24 GB): đề xuất đặt khoảng 2 lần đỉnh, tối thiểu 512 MB.
   - Đang dư nhiều thì không cần hạ: Railway tính tiền theo lượng dùng thật, không theo giới hạn.
   Không tự đổi cấu hình. Thanh tự chỉnh trên dashboard: service → Settings → Resource Limits.
4. Riêng dịch vụ crawl video (Threads, Facebook, TikTok): để ý các dấu hiệu nguồn chặn hoặc đổi
   giao diện, như 403, 429, trang đăng nhập bất ngờ, kết quả rỗng liên tục, hay lỗi parse. Nói rõ
   nếu thấy crawler của một nền tảng bị hỏng riêng.
5. Không in giá trị biến môi trường. Nếu log chứa token hoặc key thì che đi và cảnh báo.

## Định dạng trả lời

Một bảng ngắn, mỗi service một dòng:

| Service | Dự án | Trạng thái | Vấn đề chính | Gợi ý |
|---|---|---|---|---|

Cột Dự án luôn ghi tên repo (ví dụ `CQA_BE`), service không gắn repo thì ghi `Railway <tên project>`.

Dùng ✅ (ổn), ⚠️ (cần theo dõi), ❌ (hỏng). Dưới bảng, nêu chi tiết cho các dòng ⚠️ và ❌ kèm
trích dẫn log ngắn. Không kết luận "ổn" khi không đọc được log, hãy nói rõ là không kiểm tra được.
