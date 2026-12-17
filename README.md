# Thực chiến: pha thị trường → thanh khoản → vùng giải ngân

Dashboard tĩnh, chạy miễn phí trên GitHub Pages. Đi theo đúng thứ tự ra quyết định đầu tư:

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

**Nhận định hằng ngày.** Mỗi phiên lưu đúng một nhận định (chạy nhiều lần trong ngày thì giữ lần cuối) vào `data/nhan_dinh.json`; tab Nhận định hiện 90 phiên gần nhất kèm diễn biến 5/20/60 phiên sau đó, và kiểm tra quy tắc nhận định trên toàn bộ lịch sử từ 2015.

**Nguồn dữ liệu.** Tab riêng liệt kê từng nguồn, cách lấy (tự động / thủ công) và độ tin cậy đo bằng đối chiếu chéo mỗi ngày (giá VNDirect–SSI, cổ tức với bước nhảy giá, VN-Index hai nguồn, chỉ số vốn hóa dựng lại với VN-Index). Phần thủ công duy nhất: `data/vietnam.json`.

**Giao diện.** Tổng quan dạng đèn tín hiệu ở đầu trang; dùng tốt trên máy tính, máy tính bảng và điện thoại (biểu đồ vẽ theo bề rộng thật của màn hình); mọi biểu đồ chọn được khung Ngày / Tuần / Tháng / Năm và khoảng 1, 3, 5, 10 năm hoặc tất cả; phần Abstract ở chân trang mô tả cách đánh giá.

## Tệp

| Tệp | Việc |
|---|---|
| `thi_truong/tai_du_lieu.py` | Tải giá từng mã HOSE (VNDirect finfo từ 2012, SSI từ 2000), cổ tức tiền mặt, VN-Index vào `raw/` (không commit) |
| `thi_truong/tinh.py` | Tính pha, độ lan rộng, thanh khoản, danh sách mua → `data/thi_truong.json` |
| `thi_truong/vnindex_thang_luu.json` | VN-Index cuối tháng từ 2000 (bản lưu; từ 2017-08 được ghi đè bằng số tải mới) |
| `fetch_data.py` | World Bank → `data/world.json` |
| `data/vietnam.json` | Số chính thức Việt Nam, sửa tay khi có số mới (ô trống = chưa tìm thấy) |
| `index.html` | Giao diện |

## Tự động
- `.github/workflows/thi_truong.yml`: 17:40 giờ Việt Nam mỗi ngày giao dịch, tải dữ liệu và ghi `data/thi_truong.json`.
- `.github/workflows/update.yml`: World Bank mỗi ngày.

Chạy tay: `python3 thi_truong/tai_du_lieu.py raw && python3 thi_truong/tinh.py raw` (cần pandas, numpy).

## Giới hạn đã biết
- Chưa có PB, PE: chưa tìm được nguồn công khai ổn định.
- Dữ liệu cổ tức của VNDirect đầy đủ từ 2022, nên chỉ tính bình quân 3 năm.
- Trước 2013 không có sàn niêm yết theo ngày; độ lan rộng giai đoạn đó dùng sàn ở bản ghi đầu tiên (xấp xỉ).
- Số pha xấu trong lịch sử ít (8 pha VN-Index, 13 pha độ lan rộng). Các con số so sánh chỉ là mô tả, không phải xác suất.

Đây là công cụ theo dõi, không phải khuyến nghị đầu tư.
