---
name: deploy
description: Kiểm tra trước, xin xác nhận, rồi deploy hoặc redeploy một service trên Railway
argument-hint: "<service> [status|restart|redeploy|pull|up]"
disable-model-invocation: true
allowed-tools: Bash(railway status *) Bash(railway logs *) Bash(railway deployment list *) Bash(gh run list *) Bash(gh pr view *)
---

Deploy theo tham số: `$ARGUMENTS`

<!-- Phỏng theo railwayapp/railway-skills (MIT, © 2026 Railway Corporation), đã bỏ phần tự duyệt lệnh. -->

Chế độ (mặc định `status` nếu không ghi):

- `status`: chỉ xem trạng thái, không thay đổi gì.
- `restart`: chỉ khởi động lại container, không build, không đổi bản (`railway restart`).
- `redeploy`: tạo lại deployment mới nhất, **cùng image/commit cũ**. Dùng khi cần nạp lại biến
  môi trường đã đổi trên dashboard.
- `pull`: redeploy và **kéo commit hoặc image mới nhất** từ nguồn đã cấu hình
  (`railway redeploy --from-source`). Đây là cách đưa code mới lên cho service chạy từ image.
- `up`: đưa code từ thư mục hiện tại lên (`railway up`). Chỉ dùng khi service **không** tự deploy
  từ GitHub và **không** chạy từ image. Với service nối GitHub, merge vào nhánh chính đã tự kích
  hoạt deploy rồi.

## Quy trình

1. Tìm service trong `agent.config.json` (`repos[].railway.service` hoặc `railway_only[].service`).
   Không có trong config thì hỏi, không tự đoán. Mọi lệnh railway bên dưới đều thêm
   `--project <ID> --environment <env>` (ID tra từ `railway_projects`), vì service nằm ở nhiều project.
   Service ghi chú "bản cũ" hoặc là database (Redis, Postgres) thì cảnh báo và hỏi lại trước.
2. **Kiểm tra trước** (chỉ đọc):
   - `railway status` để xem project, environment, service đang trỏ tới.
   - CI của nhánh chính: `gh run list --repo <repo> --branch main --limit 3`. Nếu run mới nhất đang
     fail hoặc chạy dở thì cảnh báo rõ.
   - Với `up`: thư mục làm việc phải sạch (`git status`), đang ở đúng nhánh, đã đồng bộ với remote.
   - Ghi lại deployment hiện tại để so sánh sau: `railway deployment list --service <tên> --limit 3 --json`.
3. Với mọi chế độ trừ `status`: trình bày "sắp làm gì, ở environment nào, bản nào, rủi ro gì" rồi hỏi
   "Gõ ok để <chế độ> service <tên> trên <environment>". Environment là `production` thì
   nhắc lại điều đó một cách nổi bật.
4. **Chỉ khi có xác nhận rõ ràng**, chạy đúng một lệnh, luôn có `--service`:
   - `restart`: `railway restart --service <tên> --yes`
   - `redeploy`: `railway redeploy --service <tên> --yes`
   - `pull`: `railway redeploy --service <tên> --from-source --yes`
   - `up`: `railway up --service <tên> --detach -m "<tóm tắt>"`
   Nếu phiên bản Railway CLI của Thanh khác tên cờ, chạy `railway <lệnh> --help` để xem cú pháp
   đúng rồi báo lại, đừng đoán.
5. **Theo dõi kết quả**: lệnh trả về exit 0 chỉ có nghĩa là đã gửi, chưa phải đã lên. Hỏi lại
   `railway deployment list --service <tên> --limit 3 --json` mỗi 10–15 giây, theo đúng deployment vừa
   tạo (không nhầm với deployment khác chạy cùng lúc):
   - `QUEUED`, `INITIALIZING`, `WAITING`, `BUILDING`, `DEPLOYING`: đang chạy, tiếp tục chờ.
   - `SUCCESS`: mới được báo "deploy xong". Sau đó gọi `health_url` (nếu có) và đọc
     `railway logs --service <tên> --lines 50` để xem lỗi khởi động.
   - `FAILED`, `CRASHED`: báo lỗi, đọc `railway logs --service <tên> --lines 200` (và `--build` nếu
     lỗi lúc build).
   - `NEEDS_APPROVAL`, `SLEEPING`, `SKIPPED`, `REMOVED` hoặc trạng thái lạ: báo đúng trạng thái đó,
     không coi là thành công.
   Với `pull`, so image/commit của deployment mới với deployment đã ghi ở bước 2 và nói rõ có đổi không.
6. Nếu deploy lỗi: tóm tắt nguyên nhân từ log, đề xuất `/ci` hoặc quay về bản trước trên dashboard
   Railway. Không tự rollback.

## Không làm

- Không đọc hay in biến môi trường (không `railway variables`, không `railway run`).
- Không deploy khi chưa có xác nhận ở bước 3, kể cả khi mọi kiểm tra đều xanh.
- Không deploy nhiều service trong một lần xác nhận.
- Không chạy `railway down`, `railway service delete`, `railway environment edit`, `railway ssh`,
  không tự cài hay cập nhật Railway skill/MCP (`railway setup agent`, `railway skills update`).
