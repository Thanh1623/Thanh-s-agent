---
name: deploy
description: Kiểm tra trước, xin xác nhận, rồi deploy hoặc redeploy một service trên Railway
argument-hint: "<service> [status|redeploy|up]"
disable-model-invocation: true
allowed-tools: Bash(railway status *) Bash(railway logs *) Bash(gh run list *) Bash(gh pr view *)
---

Deploy theo tham số: `$ARGUMENTS`

Chế độ (mặc định `status` nếu không ghi):

- `status`: chỉ xem trạng thái, không thay đổi gì.
- `redeploy`: deploy lại bản **hiện tại** của service (không đưa code mới lên). Dùng khi
  cần khởi động lại hoặc nạp lại biến môi trường đã đổi trên dashboard.
- `up`: đưa code từ thư mục hiện tại lên (`railway up`). Chỉ dùng khi service **không** tự deploy
  từ GitHub. Với service nối GitHub, merge vào nhánh chính đã tự kích hoạt deploy rồi.

## Quy trình

1. Tìm service trong `agent.config.json` (trường `railway.service`). Không có trong config thì hỏi,
   không tự đoán.
2. **Kiểm tra trước** (chỉ đọc):
   - `railway status` để xem project, environment, service đang trỏ tới.
   - CI của nhánh chính: `gh run list --repo <repo> --branch main --limit 3`. Nếu run mới nhất đang
     fail hoặc chạy dở thì cảnh báo rõ.
   - Với `up`: thư mục làm việc phải sạch (`git status`), đang ở đúng nhánh, đã đồng bộ với remote.
3. Với `redeploy` và `up`: trình bày "sắp làm gì, ở environment nào, bản nào, rủi ro gì" rồi hỏi
   "Gõ ok để <redeploy|up> service <tên> trên <environment>". Environment là `production` thì
   nhắc lại điều đó một cách nổi bật.
4. **Chỉ khi có xác nhận rõ ràng**, chạy:
   - `railway redeploy --service <tên> --yes`, hoặc
   - `railway up --service <tên> --detach`
   Nếu phiên bản Railway CLI của Thanh khác tên cờ, chạy `railway <lệnh> --help` để xem cú pháp
   đúng rồi báo lại, đừng đoán.
5. **Theo dõi kết quả**: dùng `railway status` và `railway logs --service <tên>` (lấy khoảng 50 dòng
   cuối) để xem deployment lên được chưa, có lỗi khởi động không. Nếu `health_url` trong config có giá trị
   thì dùng `/health` để kiểm tra. Chỉ báo "deploy xong" khi thấy deployment ở trạng thái thành công.
6. Nếu deploy lỗi: tóm tắt nguyên nhân từ log, đề xuất `/ci` hoặc quay về bản trước trên dashboard
   Railway. Không tự rollback.

## Không làm

- Không đọc hay in biến môi trường (không `railway variables`, không `railway run`).
- Không deploy khi chưa có xác nhận ở bước 3, kể cả khi mọi kiểm tra đều xanh.
- Không deploy nhiều service trong một lần xác nhận.
