# Giao thức: tín dụng tăng nhanh có đi trước tăng trưởng kém hơn không?

Chốt ngày 24/12/2026, **trước khi tải dữ liệu**. Giờ commit của tệp này là bằng chứng.

## Đã biết gì trước khi chốt
- Phép thử trên 13 nước (BR, CN, DE, GB, ID, IN, JP, KR, MX, MY, TH, TR, US), số BIS, 2002–2022, cho tương quan −0,27 và p = 0,007, với hoán vị tự do giữa các nước. Đó là phép thử phụ; phép thử chính khi đó (tín dụng ngân hàng, World Bank) không đạt.
- Đã nhìn qua quan hệ chênh tín dụng → chỉ báo OECD ở AU, CA, ES, FR, IT, ZA.
- Mô phỏng cho thấy hoán vị tự do báo nhầm 10–21% khi các nước đi theo cụm. Vì vậy giao thức này chỉ đổi chỗ **trong từng cụm**.

## Phép thử chính (một phép thử duy nhất)
- **Giả thuyết:** tín dụng/GDP tăng nhiều trong 3 năm thì tăng trưởng GDP bình quân 3 năm sau thấp hơn. Một phía, mức 5%.
- **Nước:** 30 nước có trong dữ liệu BIS mà bản 4 chưa dùng. Nước thiếu bất kỳ năm nào thì bỏ.
- **Tín dụng:** BIS WS_TC, khu vực tư nhân phi tài chính, mọi nguồn cho vay, % GDP, quý 4.
- **Tăng trưởng:** World Bank NY.GDP.MKTP.KD.ZG.
- **Năm:** 2002 đến 2022 (kết quả lấy đến 2025).
- **Xử lý:** trừ trung bình nước, trừ trung bình của cụm trong từng năm, đưa mỗi nước về cùng độ lớn.
- **Cụm:** khối euro, phát triển khác, mới nổi (danh sách trong `cham.py`).
- **Kiểm định:** 99.999 hoán vị trong từng cụm, hạt giống 20261224.

## Luật kết luận
| Kết quả | Kết luận |
|---|---|
| p ≤ 0,05 | **Xác nhận** trên nước mới |
| p > 0,05 và tương quan > −0,10 | **Bác bỏ** |
| p > 0,05 và tương quan ≤ −0,10 | **Không kết luận** |

Theo mô phỏng với 30 nước, nếu hiệu ứng thật bằng −0,27 thì phép thử này phát hiện được khoảng 98% số lần.

## Phép thử phụ
P1 đến P7 trong `cham.py`. Chỉ để hiểu thêm, không thay được kết luận chính dù đẹp hơn hay xấu hơn.

## Sửa đổi sau khi chốt
(chưa có)
