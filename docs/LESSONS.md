# Bài học của agent

Mỗi dòng là một quy tắc ngắn, cụ thể, do Thanh duyệt. Thêm bằng lệnh `/rule`.
Định kỳ rà lại: xóa quy tắc lỗi thời hoặc mâu thuẫn.

- Báo cáo kết quả test bằng số thật từ log. Không viết "test đều qua" nếu chưa thấy log.
- PR do bot tạo (dependabot, renovate) vẫn phải qua cổng merge như PR thường.
- Khi CI chưa chạy xong, chờ và kiểm tra lại. Không coi "đang chạy" là "đã qua".
