# Giao thức: chỉ riêng tín dụng ngân hàng có báo trước tăng trưởng kém hơn không?

Chốt ngày 25/12/2026, **trước khi tải số tín dụng ngân hàng của BIS**. Giờ commit của tệp này là bằng chứng.

## Đã biết gì trước khi chốt
- Với tín dụng **mọi nguồn** (BIS), phép thử trước xác nhận: 30 nước, tương quan −0,23, p = 0,0018; 43 nước −0,23; riêng nhóm mới nổi −0,16, p = 0,14.
- Với tín dụng ngân hàng theo **World Bank**, 15 nước, phép thử ở bản 4 **không đạt** (tương quan −0,06, p = 0,24).
- Các nước và năm ở đây đã được xem với số mọi nguồn. Hai bộ số trùng nhau phần lớn. Vì vậy đây **không phải mẫu chưa ai nhìn**: đạt thì là bằng chứng yếu hơn lần trước; không đạt thì có giá trị cảnh báo.
- Chưa tải, chưa xem số tín dụng ngân hàng của BIS.

## Phép thử chính
- **Giả thuyết:** tín dụng ngân hàng/GDP tăng nhiều trong 3 năm thì tăng trưởng GDP bình quân 3 năm sau thấp hơn. Một phía, mức 5%.
- **Tín dụng:** BIS WS_TC, khu vực tư nhân phi tài chính, **người cho vay là ngân hàng trong nước** (TC_LENDERS = B), % GDP, đã chỉnh đứt gãy, quý 4.
- **Nước:** mọi nước trong danh sách của `../tin_dung/cham.py` có đủ số.
- **Năm, tăng trưởng, cách xử lý, cụm, số hoán vị, hạt giống:** y như phép thử trước, dùng lại nguyên hàm `cham()`.

## Luật kết luận
| Kết quả | Kết luận |
|---|---|
| p ≤ 0,05 | **Xác nhận** |
| p > 0,05 và tương quan > −0,10 | **Bác bỏ** |
| p > 0,05 và tương quan ≤ −0,10 | **Không kết luận** |

## Luật dùng cho Việt Nam (chốt trước)
Số tín dụng của Ngân hàng Nhà nước chỉ được dùng làm **đèn theo dõi** (không phải dự báo) khi **cả hai** đúng:
1. phép thử chính xác nhận;
2. riêng nhóm mới nổi có tương quan ≤ −0,10.

Thiếu một trong hai: kết luận là không đủ cơ sở.

## Phép thử phụ
S1 đến S6 trong `cham_nh.py`. Ngoài S1 (dùng trong luật trên), chỉ để hiểu thêm.

## Sửa đổi sau khi chốt
- Mã chấm: không sửa.
- Đường tải: API của BIS vẫn báo lỗi 503, dùng tệp trọn bộ chính thức (`WS_TC_csv_flat.zip`).

## Kết quả (chấm một lần, 25/12/2026)
**Xác nhận.** 42 nước, tương quan −0,255, p < 0,0001. Nhóm mới nổi (16 nước) −0,194, p = 0,021. Theo luật đã chốt: được dùng làm đèn theo dõi, không phải dự báo. Đầy đủ trong `KET_QUA.txt`.

Thử phá sau khi chấm (ngoài giao thức): kiểm soát tăng trưởng 3 năm trước, nhóm mới nổi −0,19 (p = 0,02); bỏ năm gốc dính 2008–09 và 2020, −0,19 (p = 0,045).
Chưa mô phỏng lại phần tương quan giả do cách tính cho bộ số ngân hàng.
