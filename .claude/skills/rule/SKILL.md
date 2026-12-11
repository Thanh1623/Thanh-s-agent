---
name: rule
description: Biến một bài học thành quy tắc ngắn và ghi vào docs/LESSONS.md sau khi Thanh duyệt
argument-hint: "<nội dung bài học>"
disable-model-invocation: true
allowed-tools: Read(docs/LESSONS.md)
---

Ghi một quy tắc mới từ bài học: `$ARGUMENTS`

## Cách làm

1. Đọc `docs/LESSONS.md` để biết các quy tắc hiện có.
2. Viết lại bài học thành **một dòng quy tắc**: ngắn, cụ thể, kiểm tra được, ở dạng mệnh lệnh.
   - Tốt: "Bỏ qua PR draft khi liệt kê PR chờ review."
   - Chưa tốt: "Hãy cẩn thận hơn với PR." (mơ hồ, không kiểm tra được)
3. Kiểm tra:
   - Trùng hoặc đã được quy tắc cũ bao hàm? Nếu có, đề xuất sửa quy tắc cũ thay vì thêm mới.
   - Mâu thuẫn với quy tắc cũ hoặc với "Nguyên tắc bất biến" trong `CLAUDE.md`? Nếu có, nói rõ
     và hỏi Thanh. **Không bao giờ** thêm quy tắc làm yếu cổng merge, bỏ bước xác nhận, hay cho phép
     in bí mật. Từ chối thẳng và giải thích lý do.
4. Cho Thanh xem dòng sẽ thêm (hoặc dòng sẽ sửa) và hỏi "Ghi vào không?".
5. Chỉ khi Thanh đồng ý, thêm dòng vào cuối `docs/LESSONS.md` (hoặc sửa dòng cũ) bằng công cụ sửa file.
   Không ghi ngày hay thông tin thừa vào dòng quy tắc.
6. Báo lại ngắn gọn đã ghi gì. Nhắc nếu file đã quá dài (trên khoảng 30 dòng) nên dọn bớt.
