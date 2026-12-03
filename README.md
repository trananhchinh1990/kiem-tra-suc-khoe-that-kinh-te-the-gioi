# Kiểm tra sức khỏe thật của kinh tế thế giới

Dashboard tĩnh, chạy miễn phí trên GitHub Pages.
- **Thế giới**: 7 chỉ số World Bank cho 11 nền kinh tế, so sánh theo năm.
- **Việt Nam**: so với thế giới + bộ 3 chỉ số lõi (điện so GDP, ICOR, tín dụng/GDP) theo số chính thức 2016–2026.

## Chạy miễn phí
1. Settings → Pages → Source: *Deploy from a branch*, branch `main`, thư mục `/ (root)`.
2. Actions → "Cap nhat du lieu" → *Run workflow* (lần đầu). Sau đó tự chạy mỗi ngày, ghi `data/world.json`.
3. Mỗi lần mở trang hoặc bấm F5, trình duyệt tự gọi API World Bank để lấy số mới nhất. `data/world.json` và `data/backtest.json` chỉ là bản lưu dự phòng khi API không gọi được.
4. Tab *Kịch bản & cảnh báo* tự tải bảng số liệu hơn 200 nền kinh tế và tính tần suất lịch sử ngay trong trình duyệt (lưu 24 giờ, có nút "Tính lại"). Logic giống hệt `backtest.py`.

Số liệu Việt Nam chính thức nằm ở `data/vietnam.json` (sửa tay khi có số mới; ô trống = Chưa tìm thấy).

## Giao diện
- Thẻ tóm tắt Việt Nam ở đầu trang (độ thật, độ bền, tăng trưởng GDP, tín hiệu tín dụng).
- Chọn chỉ số bằng menu, nước chia nhóm ASEAN / Châu Á lớn / Tham chiếu; mỗi nước giữ màu cố định.
- Mỗi biểu đồ ghi năm số mới nhất, có chú thích màu, nút tải CSV.
- Nút **Chia sẻ** sao chép đường dẫn giữ nguyên tab, chỉ số, nước, khung thời gian.
- Nút sáng/tối/tự động; giao diện điện thoại.
