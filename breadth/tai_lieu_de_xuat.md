# Tài liệu liên quan và đề xuất cải thiện

Ghi chú đọc: mọi bài dưới đây tôi mới đọc **tóm tắt hoặc trích đoạn** (not read in full), chưa đọc toàn văn; các mệnh đề về nội dung định lý cần đối chiếu với bài gốc trước khi dùng trong luận văn.

## 1. Cận không phân phối và suy luận dự đoán phi tham số

Mệnh đề 1 (xác suất m/(m+1)) chính là giả định A(n) của Hill: với n quan sát trao đổi được, quan sát kế tiếp rơi vào mỗi khoảng giữa các thống kê thứ tự với xác suất 1/(n+1) ([Hill 1968](https://doi.org/10.1080/01621459.1968.11009286)) (not read in full). Cần ghi công Hill và Coolen cho phần này; đóng góp riêng của luận văn nằm ở phần kết hợp với NBU và ở các mệnh đề 3, 4.

Hướng "nonparametric predictive inference" (NPI) của Coolen dựa trên A(n), dùng xác suất khoảng, và có bản cho dữ liệu bị kiểm duyệt phải ([Coolen và Yan 2004](https://doi.org/10.1016/j.jspi.2003.07.004)) (not read in full). Bản này phù hợp với pha đang mở (kiểm duyệt phải) và pha đầu tiên (cắt bên trái), hiện đang bị bỏ qua hoặc loại.

## 2. Giả thiết NBU

Kiểm định chuẩn cho NBU là của [Hollander và Proschan 1972](https://doi.org/10.1214/aoms/1177692466) (not read in full); nên thay thống kê ba điểm tự đặt bằng kiểm định này, kèm công suất. Lớp NBU chỉ tại một tuổi t0 (NBU-t0) được định nghĩa trong [Hollander, Park và Proschan 1986](https://doi.org/10.1080/01621459.1986.10478242) (not read in full). Chứng minh Mệnh đề 2 chỉ dùng bất đẳng thức tại đúng tuổi d hiện tại, nên giả thiết có thể yếu đi thành NBU tại d (nhận xét của tôi, cần kiểm lại với định nghĩa gốc).

## 3. Phụ thuộc giữa các thị trường

- Mô hình hai tầng, trong đó các nhóm là độc lập còn trong nhóm tùy ý, được [Dunn, Wasserman và Ramdas 2022](https://doi.org/10.1080/01621459.2022.2060112) xử lý bằng gộp CDF và lấy mẫu con (not read in full). Gợi ý: lấy "nhóm" là từng cuộc khủng hoảng toàn cầu (2008, 2020...) thay cho khối 5 năm cố định của Mệnh đề 4.
- [Barber, Candès, Ramdas và Tibshirani 2023](https://doi.org/10.1214/23-AOS2276) mở rộng conformal cho dữ liệu không trao đổi được bằng phân vị có trọng số, với mức mất độ phủ được chặn (not read in full; chưa xem dạng định lý). Gợi ý: giảm trọng số các pha cùng đợt khủng hoảng và các pha cũ.
- Điều chỉnh thích nghi khi phân phối đổi theo thời gian: [Gibbs và Candès 2021](https://arxiv.org/abs/2106.00170) (preprint, not read in full). Phù hợp với xu thế độ dài pha ngắn dần.
- [Candelon, Piplack và Straetmans 2008](https://doi.org/10.1016/j.jbankfin.2007.08.003) đo mức đồng bộ của pha tăng/giảm giữa các thị trường Đông Á (not read in full), hỗ trợ lập luận rằng các thị trường không độc lập.

## 4. Độ dài pha thị trường

- [Pagan và Sossounov 2003](https://doi.org/10.1002/jae.664) đề xuất khung xác định pha tăng/giảm bằng quy tắc điểm ngoặt (not read in full), để so với quy tắc 20/20 và độ lan rộng.
- [Lunde và Timmermann 2004](https://doi.org/10.1198/073500104000000136): theo tóm tắt, bear market càng kéo dài thì xác suất kết thúc càng tăng (not read in full). Điều này ủng hộ giả thiết nguy cơ không giảm (IFR, suy ra NBU), nhưng đó là chỉ số giá Mỹ, không phải độ lan rộng.
- [Zakamulin 2022](https://doi.org/10.1080/00036846.2022.2089344): trên hơn hai thế kỷ dữ liệu Mỹ, phụ thuộc theo độ dài của bear market luôn dương, nhưng phi tuyến (not read in full).

## 5. Quy tắc đầu tư

[George và Hwang 2004](https://doi.org/10.1111/j.1540-6261.2004.00695.x): mức gần đỉnh 52 tuần dự báo lợi suất tương lai tốt hơn lợi suất quá khứ (not read in full). Đây là bằng chứng ở thị trường Mỹ, nhưng cùng hướng với kết quả backtest: cổ phiếu xa đỉnh 20% kém hơn nhóm ngẫu nhiên cùng số mã 4,66% trên HOSE. [Constantinides 1979](https://doi.org/10.2307/2330513) (not read in full) bàn về việc DCA không tối ưu về lý thuyết.

## Đề xuất theo thứ tự ưu tiên

1. Viết lại phần toán theo khung A(n)/NPI, ghi công Hill, nêu NBU tại tuổi d, và dùng NPI cho dữ liệu kiểm duyệt để dùng cả pha đầu và pha đang mở.
2. Thay khối 5 năm của Mệnh đề 4 bằng nhóm theo đợt khủng hoảng (kiểu hai tầng), rồi mô phỏng và thử lùi thời gian thực trên 47 thị trường.
3. Thử phân vị có trọng số/thích nghi cho phần cận phân vị.
4. Thay kiểm định NBU tự đặt bằng Hollander–Proschan và báo cáo công suất.
5. Bỏ bộ lọc "thấp hơn đỉnh 20%" ở cấp cổ phiếu; thử dùng vùng giai đoạn để quyết định thời điểm vào nhưng giải ngân vào cả thị trường hoặc lọc theo chất lượng/độ bền cổ tức.
