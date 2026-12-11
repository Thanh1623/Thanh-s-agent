# Bài học của agent

Mỗi dòng là một quy tắc ngắn, cụ thể, do Thanh duyệt. Thêm bằng lệnh `/rule`.
Định kỳ rà lại: xóa quy tắc lỗi thời hoặc mâu thuẫn.

- Báo cáo kết quả test bằng số thật từ log. Không viết "test đều qua" nếu chưa thấy log.
- PR do bot tạo (dependabot, renovate) vẫn phải qua cổng merge như PR thường.
- Khi CI chưa chạy xong, chờ và kiểm tra lại. Không coi "đang chạy" là "đã qua".
- `chatvcb-be` chạy từ Docker image `viejhaf/chatvcb-be:latest`, không nối GitHub: merge vào `main` KHÔNG tự deploy, và không dùng `railway up`. Code mới chỉ lên khi image đã được build và push, rồi `/deploy chatvcb-be pull` (`redeploy --from-source`). `redeploy` thường chạy lại đúng image cũ (theo `railway redeploy --help`). Repo BE chưa có CI để build image. Sau `pull` phải so `imageDigest` trước và sau, rồi báo Thanh.
- Thư mục agent link với project Railway `alluring-mercy`, project này có nhiều service khác (warehouse-be, cqa-be...). Mọi lệnh railway phải ghi rõ `--service <tên>`.
- CHATVCB_FE và Chat_App_Flutter không có service trên Railway. `/deploy` và `/health` cho hai repo này thì báo là không áp dụng.
