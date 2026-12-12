# Bài học của agent

Mỗi dòng là một quy tắc ngắn, cụ thể, do Thanh duyệt. Thêm bằng lệnh `/rule`.
Định kỳ rà lại: xóa quy tắc lỗi thời hoặc mâu thuẫn.

- Hai tài khoản GitHub, chia theo công cụ: `gh` luôn là `vcb-dev` (xem PR, approve, merge repo team); `git push` luôn là `Thanh1623` (cấu hình `credential.https://github.com.username`). Không tự `gh auth switch` sang tài khoản khác. Agent không dùng `gh pr create`: repo team thì PR đứng tên `vcb-dev` sẽ không tự approve được, repo cá nhân của Thanh thì `vcb-dev` không phải collaborator nên bị từ chối. Luôn push nhánh rồi đưa link `https://github.com/<owner>/<repo>/compare/<nhánh>?expand=1` để Thanh tạo PR bằng `Thanh1623`.
- Báo cáo kết quả test bằng số thật từ log. Không viết "test đều qua" nếu chưa thấy log.
- PR do bot tạo (dependabot, renovate) vẫn phải qua cổng merge như PR thường.
- Khi CI chưa chạy xong, chờ và kiểm tra lại. Không coi "đang chạy" là "đã qua".
- `chatvcb-be` chạy từ Docker image `viejhaf/chatvcb-be:latest`, không nối GitHub: merge vào `main` KHÔNG tự deploy, và không dùng `railway up`. Code mới chỉ lên khi image đã được build và push, rồi `/deploy chatvcb-be pull` (`redeploy --from-source`). `redeploy` thường chạy lại đúng image cũ (theo `railway redeploy --help`). Repo BE chưa có CI để build image. Sau `pull` phải so `imageDigest` trước và sau, rồi báo Thanh.
- Service Railway nằm ở 6 project khác nhau (xem `railway_projects` trong config). Mọi lệnh railway phải ghi rõ `--service <tên> --project <ID> --environment <env>`, không dựa vào project đang link.
- Repo không có khối `railway` trong config (các repo FE, Flutter, ToolReupVideo, VCBSalary...) thì không chạy trên Railway. `/deploy` và `/health` cho các repo này thì báo là không áp dụng.
- Image `vcbdev/vcb-be:latest` đang được dùng chung cho cả service `vcbAiAgent-be` và `CPW_BE`. Deploy một trong hai thì cảnh báo Thanh, vì có thể ảnh hưởng service kia khi image đổi.
