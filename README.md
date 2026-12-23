# Kiểm tra sức khỏe thật: kinh tế thế giới và chứng khoán Việt Nam

Dashboard tĩnh trên GitHub Pages, gồm **hai nhánh tách riêng**. Nút ở đầu trang chuyển qua lại; trang chủ mở lại nhánh xem lần trước (lần đầu: nhánh 1).

| | Nhánh 1 · Kinh tế thế giới | Nhánh 2 · Chứng khoán Việt Nam |
|---|---|---|
| Trang | `the-gioi.html` | `viet-nam.html` |
| Mã xử lý | `the_gioi/` | `thi_truong/` |
| Kết quả | `data/the_gioi.json`, `data/world.json` | `data/thi_truong.json`, `data/nhan_dinh.json`, `data/vietnam.json` |
| Lịch tự chạy | `the_gioi.yml`: 09:17 mỗi ngày | `thi_truong.yml`: 17:40 ngày giao dịch |
| Nguồn | OECD, BIS, FRED | VNDirect, SSI, World Bank, số chính thức nhập tay |

Dùng chung: `chung/giao-dien.css`, `chung/chung.js` (biểu đồ, sáng/tối). `index.html` chỉ chuyển hướng. Dữ liệu gốc của cả hai nhánh nằm ở nhánh git `du-lieu-tho`.

Triết lý: **đơn giản, hiệu quả, thiết thực**. Mỗi con số trả lời một câu hỏi thật và tự kiểm tra lại được bằng phép đếm, chia, lấy số đứng giữa. Quá trình chọn và bỏ từng chỉ số (kể cả những chỗ nghĩ sai) ghi trong mục Abstract của mỗi trang.

# Nhánh 1 · Kinh tế thế giới

| Câu hỏi | Con số |
|---|---|
| Thế giới đang lên hay xuống? | Chỉ báo dẫn dắt G20 (OECD) |
| Lạm phát có lan rộng không? | % số nước lạm phát trên 4% (BIS) |
| Tiền đang đắt lên hay rẻ đi? | % ngân hàng trung ương tăng lãi suất trừ % giảm, so 6 tháng trước (BIS) |
| Có sắp căng thẳng tài chính? | Điều kiện tài chính Mỹ, NFCI (FRED) |
| Áp lực lên nước mới nổi? | Đồng USD so với một năm trước (FRED) |

Kết luận là phép đếm màu: từ 3 đỏ là xấu; từ 3 xanh và không quá 1 đỏ là ổn; còn lại là cần thận trọng. Ô "Kinh tế thực và tài chính" đặt chu kỳ G20 cạnh NFCI, kèm tiêu dùng thực Mỹ.

# Nhánh 2 · Chứng khoán Việt Nam

| Câu hỏi | Con số |
|---|---|
| Thị trường thật khỏe hay yếu? | % cổ phiếu HOSE thấp hơn đỉnh 1 năm từ 20% |
| Tiền đã quay lại chưa? | Giá trị khớp lệnh bình quân 20 phiên ÷ 250 phiên |
| Mua mã nào? | Cổ tức tiền bình quân 3 năm ÷ giá, trả đều 3 năm |
| Rẻ thật hay là bẫy? | P/E, P/B, cổ tức ÷ lợi nhuận |
| Đồng vốn có hiệu quả không? | ROE − lãi tiết kiệm 12 tháng |
| Kinh tế thực có đi cùng chứng khoán không? | Độ phân kỳ: hạng trung bình của GDP, điện, bán lẻ thực − hạng của chứng khoán |

"Hạng" = năm nay tốt hơn bao nhiêu % số năm trước. Mọi bảng lịch sử đo trên rổ 100 mã giao dịch nhiều nhất, chia đều tiền mỗi tháng, trừ phí 0,2% mỗi chiều.

**Quy tắc v1** đóng băng từ 18/12/2026 vẫn chạy ngầm, ghi vào `data/nhan_dinh.json` để chấm điểm ngày 18/06/2027. Bản v2, mô phỏng Monte Carlo, ICOR và các bảng phụ đã bỏ ngày 23/12/2026; mã cũ xem trong lịch sử commit.

## Tệp

| Tệp | Việc |
|---|---|
| `the_gioi/tai_du_lieu.py` → `the_gioi/tinh.py` | Tải và tính nhánh 1 → `data/the_gioi.json` |
| `the_gioi/world_bank.py` | GDP theo năm → `data/world.json` (nhánh 2 dùng cho các năm trước 2016) |
| `thi_truong/tai_du_lieu.py` → `thi_truong/tinh.py` | Tải và tính nhánh 2 → `data/thi_truong.json`, `data/nhan_dinh.json` |
| `thi_truong/luu_tho.py`, `thi_truong/tu_kho.py` | Lưu dữ liệu gốc vào nhánh git `du-lieu-tho`; dựng lại `raw/` từ kho đó |
| `thi_truong/canh_bao.py` | Mở GitHub issue khi quy tắc v1 đổi nhận định hoặc dữ liệu bất thường |
| `thi_truong/cap_nhat_tay.py` | Ghi số không có API vào `data/vietnam.json` |

Chạy tay (cần pandas, numpy):
```bash
python3 the_gioi/tai_du_lieu.py raw_tg && python3 the_gioi/tinh.py raw_tg
python3 thi_truong/tai_du_lieu.py raw && python3 thi_truong/tinh.py raw
```

## Cập nhật số nhập tay
```bash
python3 thi_truong/cap_nhat_tay.py xem        # số hiện tại, bao lâu chưa cập nhật, trang cần kiểm
python3 thi_truong/cap_nhat_tay.py lai-suat 5.2 --ngay 2027-01-02 --nguon "Vietcombank, biểu lãi suất 02/01/2027" --git
python3 thi_truong/cap_nhat_tay.py so gdp 2026 8.95 --nguon "Cục Thống kê, thông cáo 06/01/2027" --git
python3 thi_truong/cap_nhat_tay.py so ban_le_thuc 2027 7.0 --ky "3 tháng" --nguon "Cục Thống kê" --git
```
Chuỗi: `gdp`, `dien_tang`, `ban_le_thuc`, `tin_dung_tang`, `tin_dung_gdp_nhnn`. `--ky` đánh dấu số chưa đủ năm; ghi lại không có `--ky` thì dấu này tự xóa. Mỗi lần ghi lưu giá trị cũ → mới và nguồn vào `lich_su_sua`.
Muốn Claude tìm số giúp (tốn token, chỉ khi bạn gõ): `claude -p "$(cat thi_truong/nhac_cap_nhat_prompt.md)"`.

Đây là công cụ theo dõi, không phải khuyến nghị đầu tư.
