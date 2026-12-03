# Kiểm tra sức khỏe thật của kinh tế thế giới

Dashboard tĩnh, chạy miễn phí trên GitHub Pages.
- **Thế giới**: 7 chỉ số World Bank cho 11 nền kinh tế, so sánh theo năm.
- **Việt Nam**: so với thế giới + bộ 3 chỉ số lõi (điện so GDP, ICOR, tín dụng/GDP) theo số chính thức 2016–2026.

## Chạy miễn phí
1. Settings → Pages → Source: *Deploy from a branch*, branch `main`, thư mục `/ (root)`.
2. Actions → "Cap nhat du lieu" → *Run workflow* (lần đầu). Sau đó tự chạy mỗi ngày, ghi `data/world.json`.
3. Chưa có `data/world.json` thì trang tự gọi API World Bank trực tiếp từ trình duyệt.

Số liệu Việt Nam chính thức nằm ở `data/vietnam.json` (sửa tay khi có số mới; ô trống = Chưa tìm thấy).
