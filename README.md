# Kiểm tra sức khỏe thật: kinh tế thế giới và chứng khoán Việt Nam

Dashboard tĩnh trên GitHub Pages, gồm **hai nhánh tách riêng**. Nút ở đầu trang chuyển qua lại; trang chủ mở lại nhánh xem lần trước (lần đầu: nhánh 1).

| | Nhánh 1 · Kinh tế thế giới | Nhánh 2 · Chứng khoán Việt Nam |
|---|---|---|
| Trang | `the-gioi.html` | `viet-nam.html` |
| Mã xử lý | `the_gioi/` | `thi_truong/` |
| Kết quả | `data/the_gioi.json`, `data/world.json` | `data/thi_truong.json`, `data/nhan_dinh.json`, `data/vietnam.json` |
| Lịch tự chạy | `the_gioi.yml`: 09:17 mỗi ngày | `thi_truong.yml`: 17:40 ngày giao dịch |
| Nguồn | FRED, OECD, BIS, World Bank | VNDirect, SSI, DNSE, số chính thức nhập tay |

Dùng chung: `chung/giao-dien.css`, `chung/chung.js` (biểu đồ, sáng/tối). `index.html` chỉ chuyển hướng. Dữ liệu gốc của cả hai nhánh nằm ở nhánh git `du-lieu-tho`.

# Nhánh 1 · Kinh tế thế giới

25 chỉ báo trong 7 nhóm: tăng trưởng, việc làm, lạm phát, tiền tệ và lãi suất, căng thẳng tài chính, nợ tăng nóng, hàng hóa.

1. Mỗi chỉ báo so với ngưỡng cố định: xanh 0, vàng 50, đỏ 100. Ngưỡng và tỷ lệ thời gian từng đỏ ghi ngay trên trang; khai báo trong `DS` của `the_gioi/tinh.py`.
2. Điểm nhóm = trung bình các chỉ báo. **Điểm yếu** = trung bình 7 nhóm, nặng như nhau.
3. "Yếu" khi điểm trong 20% tháng cao nhất từ 2000, "khỏe" khi trong 20% thấp nhất.

Chỉ dùng số đã công bố, không dùng dự báo, không nhập tay. Nguồn lỗi thì giữ số cũ và ghi rõ.

**Giới hạn.** Lịch sử dùng số đã sửa lại sau này. Nhiều chỉ báo là của Mỹ. Từ 2000 chỉ có 3 đợt suy thoái Mỹ, nên điểm này mô tả hiện tại, không phải công cụ dự báo.

Chạy tay: `python3 the_gioi/world_bank.py && python3 the_gioi/tai_du_lieu.py raw_tg && python3 the_gioi/tinh.py raw_tg` (cần pandas, numpy).

# Nhánh 2 · Chứng khoán Việt Nam

Đi theo đúng thứ tự ra quyết định đầu tư:

1. **Pha thị trường.** Đo bằng hai cách đặt cạnh nhau:
   - **VN-Index** (giá cuối tháng): pha xấu bắt đầu khi giảm 20% từ đỉnh, kết thúc khi hồi 20% từ đáy.
   - **Độ lan rộng HOSE**: tỷ lệ cổ phiếu HOSE đang ở pha xấu của riêng nó (cùng quy tắc 20%/20%). Thị trường vào pha xấu khi tỷ lệ cuối tháng ≥ 60%, thoát khi ≤ 40%. Cách đo này không bị VIC hay vài mã lớn chi phối.
   - Với mỗi cách đo: danh sách các pha xấu trước, số tháng, trung vị, dài nhất, và số pha trước dài hơn pha hiện tại.
2. **Thanh khoản.** Tổng giá trị khớp lệnh HOSE. So trung bình 20 phiên với trung bình 250 phiên: ≥ 1,2 lần là sôi động, ≤ 0,8 lần là trầm lắng.
3. **Danh sách mua.** Mọi mã HOSE kèm mức giảm từ đỉnh 1 năm / 3 năm, cổ tức tiền mặt bình quân 3 năm và 12 tháng gần nhất, tỷ suất trên giá hiện tại, thanh khoản. Bộ lọc mặc định: giảm ≥ 20%, tỷ suất ≥ 5%, thanh khoản ≥ 1 tỷ/phiên. Có đánh dấu mã đang cắt cổ tức (bẫy cổ tức).
4. **Kinh tế thật.** Bộ chỉ số chính thức Việt Nam (GDP, điện, ICOR, tín dụng) và so sánh World Bank.

Chỉ dùng số liệu thật có nguồn và phép tính cơ bản (đếm, tỷ lệ, trung bình, trung vị, phân vị). Không có mô hình dự báo.

**Hiệu chỉnh theo thị trường.** Ngưỡng thanh khoản lấy theo phân vị lịch sử (sôi động = 20% cao nhất, trầm lắng = 20% thấp nhất). Ngưỡng 60/40 của độ lan rộng được đối chiếu với phân bố lịch sử. Mỗi tiêu chí có bảng "Lịch sử nói gì": trung vị lợi suất 6 và 12 tháng sau, nhóm theo trạng thái lúc mua (chỉ số đồng trọng số HOSE; với tiêu chí mua là lợi suất từng mã).

**Bỏ các mã làm méo.** Dựng lại chỉ số theo vốn hóa từ giá từng mã HOSE (cần số cổ phiếu lưu hành: TCBS, VNDirect hoặc SSI), đối chiếu với VN-Index thật, rồi bỏ 5 mã đóng góp nhiều nhất vào biến động 250 phiên gần nhất (người xem tự chọn thêm/bớt được).

**Mô phỏng 12 tháng (Monte Carlo có điều kiện).** Ghép các đoạn 6 tháng có thật của chỉ số đồng trọng số, chọn theo trạng thái (pha, thanh khoản); tự kiểm tra ngoài mẫu xem kết quả thật có rơi vào vùng 10–90% khoảng 80% số lần không.

**Kiểm chứng sát thực tế (từ 18/12/2026).** Nền kiểm chứng là *chỉ số đầu tư được*: 100 mã HOSE thanh khoản nhất, chia đều tiền đầu mỗi tháng, trừ phí 0,2% mỗi chiều. Mọi bảng lịch sử ghi số đợt độc lập và khoảng tin cậy 90% (lấy mẫu lại theo đợt / theo tháng mua). Tiêu chí mua: lọc thanh khoản ≥ 1 tỷ/phiên, trừ 0,4% phí mua + bán, ngưỡng cổ tức = max(5%, lãi tiết kiệm 12 tháng Vietcombank). Độ lan rộng có thêm bản theo trọng số thanh khoản để so sánh.

**Quy tắc nhận định v1 đóng băng từ 18/12/2026**, chấm điểm bằng nhật ký ghi trực tiếp, xem lại 18/06/2027. Lãi suất, tín dụng, khối ngoại là bối cảnh, chưa vào quy tắc.

**Dữ liệu thô.** Mọi dữ liệu tải về, đủ mọi trường API, được lưu tự động vào nhánh [`du-lieu-tho`](../../tree/du-lieu-tho) (bản gốc theo năm + phần thêm mỗi ngày), kèm từ điển trường trong README của nhánh đó. Script: `thi_truong/luu_tho.py`.

**Nhận định hằng ngày.** Mỗi phiên lưu đúng một nhận định (chạy nhiều lần trong ngày thì giữ lần cuối) vào `data/nhan_dinh.json`; tab Nhận định hiện 90 phiên gần nhất kèm diễn biến 5/20/60 phiên sau đó, và kiểm tra quy tắc nhận định trên toàn bộ lịch sử từ 2014.

**Nguồn dữ liệu.** Tab riêng liệt kê từng nguồn, cách lấy (tự động / thủ công) và độ tin cậy đo bằng đối chiếu chéo mỗi ngày (giá VNDirect–SSI, cổ tức với bước nhảy giá, VN-Index hai nguồn, chỉ số vốn hóa dựng lại với VN-Index). Phần thủ công duy nhất: `data/vietnam.json`.

**Cập nhật 18/12/2026: kiểm chứng "chu kỳ méo mó, không lặp lại".**
- Mọi thống kê, mô phỏng, kiểm chứng chỉ dùng dữ liệu **từ 2010** (thập niên 2000 biến động gấp đôi, là thị trường khác) và được **tách theo giai đoạn** 2010–2015, 2016–2019, 2020–nay.
- **Khó khăn còn kéo dài bao lâu:** đếm trên ~4.000 đợt pha xấu của từng cổ phiếu từ 2010; tỷ lệ thoát trong 3/6/12/24 tháng theo tuổi đợt và trạng thái thị trường (mã hủy niêm yết khi chưa thoát = không thoát).
- **Chỉ báo lệch:** lợi suất 250 phiên của VN-Index trừ của cổ phiếu trung vị; bảng theo năm.
- **Cổ tức 2013–2021 suy ra** từ bước nhảy giá điều chỉnh (kiểm chứng với sự kiện thật từ 2022: đúng ~95%, bắt được ~82%); tiêu chí mua được kiểm tra 01/2014–nay, tách giai đoạn.
- **P/E, P/B, ROE** (VNDirect, chỉ tiêu tìm tự động theo tên; chỉ để xem thêm).
- **Bản v2 chạy ngầm** (khai báo 18/12/2026): thêm chỉ báo hồi lan rộng, chấm điểm song song với v1.
- **Kiểm tra giải ngân dần** (một lần / 6 / 12 tháng khi vào pha xấu) trên chỉ số đầu tư được.
- **Mô phỏng** tự chọn cách khớp có sai số ngoài mẫu thấp nhất mỗi ngày.
- **Cảnh báo GitHub issue** khi nhận định đổi hoặc dữ liệu bất thường.
- **Cập nhật số thủ công bằng dòng lệnh** (bạn tự chạy, không tốn token): xem mục "Cập nhật tay" bên dưới.
- Trang **Tóm tắt** mặc định: 4 con số + 3 điều nên biết.

**Giao diện.** Tổng quan dạng đèn tín hiệu ở đầu trang; dùng tốt trên máy tính, máy tính bảng và điện thoại (biểu đồ vẽ theo bề rộng thật của màn hình); mọi biểu đồ chọn được khung Ngày / Tuần / Tháng / Năm và khoảng 1, 3, 5, 10 năm hoặc tất cả; phần Abstract ở chân trang mô tả cách đánh giá.

## Tệp

| Tệp | Việc |
|---|---|
| `thi_truong/tai_du_lieu.py` | Tải giá từng mã HOSE (VNDirect finfo từ 2012, SSI từ 2000), cổ tức tiền mặt, VN-Index vào `raw/` (không commit) |
| `thi_truong/tinh.py` | Tính pha, độ lan rộng, thanh khoản, danh sách mua, bằng chứng, mô phỏng, nhận định → `data/thi_truong.json`, `data/nhan_dinh.json` |
| `thi_truong/luu_tho.py` | Lưu dữ liệu thô (mọi trường) vào nhánh `du-lieu-tho` |
| `thi_truong/tu_kho.py` | Dựng lại `raw/` từ nhánh `du-lieu-tho`, không cần gọi API: `python3 thi_truong/tu_kho.py <kho> raw` |
| `thi_truong/canh_bao.py` | So kết quả mới với lần trước, viết nội dung GitHub issue khi nhận định đổi / dữ liệu bất thường |
| `thi_truong/vnindex_thang_luu.json` | VN-Index cuối tháng từ 2000 (bản lưu; từ 2017-08 được ghi đè bằng số tải mới) |
| `the_gioi/world_bank.py` | World Bank → `data/world.json` |
| `data/vietnam.json` | Số chính thức Việt Nam, sửa tay khi có số mới (ô trống = chưa tìm thấy) |
| `viet-nam.html` | Giao diện |

## Tự động
- `.github/workflows/thi_truong.yml`: 17:40 giờ Việt Nam mỗi ngày giao dịch, tải dữ liệu và ghi `data/thi_truong.json`.
- `.github/workflows/the_gioi.yml`: nhánh 1 và World Bank, 09:17 mỗi ngày.

Chạy tay: `python3 thi_truong/tai_du_lieu.py raw && python3 thi_truong/tinh.py raw` (cần pandas, numpy).

## Cập nhật tay (lãi suất, GDP, tín dụng, điện, ICOR)
```bash
python3 thi_truong/cap_nhat_tay.py xem        # số hiện tại, bao lâu chưa cập nhật, trang cần kiểm
python3 thi_truong/cap_nhat_tay.py thu-lay    # thử đọc lãi suất Vietcombank để đối chiếu (chỉ in, không ghi)
python3 thi_truong/cap_nhat_tay.py lai-suat 5.2 --ngay 2027-01-02 --nguon "Vietcombank, biểu lãi suất 02/01/2027" --git
python3 thi_truong/cap_nhat_tay.py so gdp 2026 8.95 --nguon "Cục Thống kê, thông cáo 06/01/2027" --git
```
`--git` tự add/commit/push; bỏ đi nếu muốn tự commit. Mỗi lần ghi lưu giá trị cũ → mới và nguồn vào `lich_su_sua` trong `data/vietnam.json`.
Muốn Claude tìm số giúp (tốn token, chỉ khi bạn gõ): `claude -p "$(cat thi_truong/nhac_cap_nhat_prompt.md)"`; lời nhắc chỉ in bảng và dòng lệnh để bạn tự chạy, không sửa file.

## Giới hạn đã biết
- P/E, P/B, ROE phụ thuộc việc tìm được mã chỉ tiêu của VNDirect; nếu nguồn không trả về thì cột để trống, không ước lượng.
- Sự kiện cổ tức của VNDirect đầy đủ từ 2022; trước đó cổ tức là số suy ra từ giá (bỏ sót ngày vừa trả tiền vừa chia cổ phiếu).
- Trước 2013 không có sàn niêm yết theo ngày; độ lan rộng giai đoạn đó dùng sàn ở bản ghi đầu tiên (xấp xỉ).
- Số pha xấu trong lịch sử ít (8 pha VN-Index, 13 pha độ lan rộng). Các con số so sánh chỉ là mô tả, không phải xác suất.

Đây là công cụ theo dõi, không phải khuyến nghị đầu tư.
