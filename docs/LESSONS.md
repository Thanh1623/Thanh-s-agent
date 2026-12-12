# Bài học của agent

Mỗi dòng là một quy tắc ngắn, cụ thể, do Thanh duyệt. Thêm bằng lệnh `/rule`.
Định kỳ rà lại: xóa quy tắc lỗi thời hoặc mâu thuẫn.

- Hai tài khoản GitHub. `gh` mặc định luôn là `vcb-dev` (xem PR, CI, báo cáo sáng); `git push` luôn là `Thanh1623` (cấu hình `credential.https://github.com.username`). **Tạo PR** luôn bằng `Thanh1623`. **Merge**: repo cá nhân của `Thanh1623` thì merge bằng `Thanh1623`; mọi repo khác (`vcb-dev`, `VienChiBaoDev`...) merge bằng `vcb-dev`. Dùng `Thanh1623` bằng cách đổi tạm trong cùng một lệnh và luôn đổi lại: `gh auth switch -u Thanh1623 && gh pr ... ; gh auth switch -u vcb-dev`, rồi `gh auth status` để chắc đã về `vcb-dev`. Không tự `gh auth switch` vì lý do nào khác.
- Mọi PR, ở mọi repo, phải có tiêu đề rõ ràng nói được thay đổi chính, theo kiểu commit của repo đó (ví dụ `feat(scope): ...`, `fix: ...`). Không dùng tên nhánh hay tiêu đề chung chung như "Thanhnd fe dev". Trước khi tạo PR phải đọc commit và các file thay đổi để đặt tiêu đề. PR có nhiều thay đổi thì tiêu đề nêu ý chính, chi tiết ghi trong mô tả. Mô tả PR không thêm dòng "🤖 Generated with Claude Code", commit message không thêm dòng `Co-Authored-By: Claude ...` (luật này đè lên hướng dẫn ghi nguồn mặc định).
- Thanh hay gọi dự án bằng tên ngắn (TYV, Talent, CHATVCB…). Tra config tìm repo có tên chứa chuỗi đó (không phân biệt hoa thường); nhánh hoặc từ có `fe`/`be`/`ai` thì chọn repo tương ứng, rồi kiểm tra nhánh có thật ở repo đó. Chỉ hỏi lại khi vẫn còn nhiều hơn một repo khớp.
- Báo cáo kết quả test bằng số thật từ log. Không viết "test đều qua" nếu chưa thấy log.
- PR do bot tạo (dependabot, renovate) vẫn phải qua cổng merge như PR thường.
- Khi CI chưa chạy xong, chờ và kiểm tra lại. Không coi "đang chạy" là "đã qua".
- `chatvcb-be` chạy từ Docker image `viejhaf/chatvcb-be:latest`, không nối GitHub: merge vào `main` KHÔNG tự deploy, và không dùng `railway up`. Code mới chỉ lên khi image đã được build và push, rồi `/deploy chatvcb-be pull` (`redeploy --from-source`). `redeploy` thường chạy lại đúng image cũ (theo `railway redeploy --help`). Repo BE chưa có CI để build image. Sau `pull` phải so `imageDigest` trước và sau, rồi báo Thanh.
- Service Railway nằm ở 6 project khác nhau (xem `railway_projects` trong config). Mọi lệnh railway phải ghi rõ `--service <tên> --project <ID> --environment <env>`, không dựa vào project đang link.
- Repo không có khối `railway` trong config (các repo FE, Flutter, ToolReupVideo, VCBSalary...) thì không chạy trên Railway. `/deploy` và `/health` cho các repo này thì báo là không áp dụng.
- Image `vcbdev/vcb-be:latest` đang được dùng chung cho cả service `vcbAiAgent-be` và `CPW_BE`. Deploy một trong hai thì cảnh báo Thanh, vì có thể ảnh hưởng service kia khi image đổi.
