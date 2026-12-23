# Kho dữ liệu thô

Nhánh này lưu **nguyên văn** dữ liệu mà hệ thống tải về mỗi ngày (mọi trường API trả về, không làm tròn, không bỏ cột), để mọi kết quả trên trang có thể kiểm tra và tính lại. Do `thi_truong/luu_tho.py` ở nhánh `main` ghi tự động.

## Cấu trúc

- `goc/<ngày>/`: bản gốc đầy đủ lịch sử tại lần lưu đầu tiên, giá chia theo năm.
- `hang_ngay/<năm>/<ngày chạy>/`: mỗi lần chạy chỉ thêm phiên đã đóng cửa mới, sự kiện chưa từng lưu (`su_kien_moi`), và ảnh chụp danh mục mã, số cổ phiếu của ngày đó.
- `trang_thai.json`: ngày đã lưu gần nhất của từng bộ, các cột thực tế, lịch sử các lần chạy.

**Ghép lại một bộ đầy đủ:** đọc mọi file cùng tên trong `goc/` và `hang_ngay/` rồi nối lại. Một phiên không bao giờ bị lưu hai lần, vì mỗi lần chỉ lưu các ngày sau ngày đã lưu gần nhất.

**Lưu ý giá điều chỉnh:** `adClose` (VNDirect) và giá SSI là giá điều chỉnh *tại thời điểm tải*. Khi có cổ tức hoặc chia tách, nguồn sẽ điều chỉnh lại toàn bộ lịch sử, còn kho thì giữ nguyên bản đã ghi. Giá chưa điều chỉnh (`close`, `open`, ...) không đổi theo thời gian, nên có thể dựng lại giá điều chỉnh từ chúng cùng bảng sự kiện.

**Đơn vị:** giá cổ phiếu tính bằng nghìn đồng; giá trị giao dịch, vốn hóa tính bằng đồng; khối lượng tính bằng cổ phiếu; VN-Index tính bằng điểm.

## Từ điển trường

### `danh_muc_ma`

Đến ngày: – · từ ngày: – · lần lưu cuối: 2026-12-24T02:48:05+07:00

| Trường | Ý nghĩa |
|---|---|
| `code` | Mã |
| `companyId` | Mã công ty của nguồn |
| `companyName` | Tên công ty |
| `companyNameEng` | Tên công ty tiếng Anh |
| `delistedDate` | Ngày hủy niêm yết |
| `faceValue` | Mệnh giá (đồng) |
| `floor` | Sàn hiện tại |
| `indexCode` | Chỉ số mà mã thuộc về (nếu có) |
| `isin` | Mã ISIN |
| `listedDate` | Ngày niêm yết |
| `shortName` | Tên viết tắt |
| `shortNameEng` | Tên viết tắt tiếng Anh |
| `status` | listed (đang niêm yết) / delisted (đã hủy) |
| `taxCode` | Mã số thuế |
| `type` | Loại chứng khoán |

### `dinh_gia`

Đến ngày: – · từ ngày: – · lần lưu cuối: 2026-12-24T02:48:05+07:00

| Trường | Ý nghĩa |
|---|---|
| `code` | Mã cổ phiếu |
| `itemCode` | Mã chỉ tiêu của nguồn (tìm tự động theo tên: P/E, P/B, ROE) |
| `group` | Nhóm chỉ tiêu của nguồn |
| `itemName` | Tên chỉ tiêu của nguồn |
| `ratioCode` | Mã tỷ số của nguồn |
| `reportDate` | Ngày của số liệu |
| `value` | Giá trị chỉ tiêu (P/E, P/B: lần; ROE: theo cách ghi của nguồn, thường là tỷ lệ) |

### `gia_ssi`

Đến ngày: 2026-12-23 · từ ngày: 2000-07-28 · lần lưu cuối: 2026-12-24T02:48:05+07:00

| Trường | Ý nghĩa |
|---|---|
| `code` | Mã cổ phiếu |
| `date` | Ngày giao dịch (giờ Việt Nam) |
| `c` | Đóng cửa đã điều chỉnh (tại thời điểm tải) |
| `h` | Cao nhất đã điều chỉnh |
| `l` | Thấp nhất đã điều chỉnh |
| `o` | Mở cửa đã điều chỉnh (nghìn đồng) |
| `t` | Thời điểm (Unix, giây, UTC) |
| `v` | Khối lượng (cổ phiếu) |

### `gia_vndirect`

Đến ngày: 2026-12-23 · từ ngày: 2013-01-02 · lần lưu cuối: 2026-12-24T02:48:05+07:00

| Trường | Ý nghĩa |
|---|---|
| `code` | Mã cổ phiếu |
| `date` | Ngày giao dịch (YYYY-MM-DD) |
| `adAverage` | Giá bình quân đã điều chỉnh |
| `adChange` | Thay đổi giá đã điều chỉnh |
| `adClose` | Giá đóng cửa đã điều chỉnh cổ tức, chia tách (tại thời điểm tải) |
| `adHigh` | Giá cao nhất đã điều chỉnh |
| `adLow` | Giá thấp nhất đã điều chỉnh |
| `adOpen` | Giá mở cửa đã điều chỉnh (tại thời điểm tải) |
| `average` | Giá bình quân phiên |
| `basicPrice` | Giá tham chiếu (nghìn đồng) |
| `ceilingPrice` | Giá trần (nghìn đồng) |
| `change` | Thay đổi giá so với tham chiếu |
| `close` | Giá đóng cửa, chưa điều chỉnh (nghìn đồng) |
| `floor` | Sàn niêm yết ngày đó (HOSE, HNX, UPCOM) |
| `floorPrice` | Giá sàn (nghìn đồng) |
| `high` | Giá cao nhất, chưa điều chỉnh |
| `low` | Giá thấp nhất, chưa điều chỉnh |
| `nmValue` | Giá trị khớp lệnh (đồng) |
| `nmVolume` | Khối lượng khớp lệnh (cổ phiếu) |
| `open` | Giá mở cửa, chưa điều chỉnh (nghìn đồng) |
| `pctChange` | Thay đổi giá (%) |
| `ptValue` | Giá trị thỏa thuận (đồng) |
| `ptVolume` | Khối lượng thỏa thuận (cổ phiếu) |
| `time` | Giờ ghi nhận |
| `type` | Loại chứng khoán |

### `khoi_ngoai`

Đến ngày: 2026-12-23 · từ ngày: 2018-08-30 · lần lưu cuối: 2026-12-24T02:48:05+07:00

| Trường | Ý nghĩa |
|---|---|
| `code` | Mã cổ phiếu |
| `tradingDate` | Ngày giao dịch |
| `buyVal` | Giá trị nhà đầu tư nước ngoài mua (đồng) |
| `buyVol` | Khối lượng nước ngoài mua (cổ phiếu) |
| `currentRoom` | Room còn lại cho nước ngoài (cổ phiếu) |
| `floor` | Sàn niêm yết |
| `netVal` | Giá trị mua ròng = mua − bán (đồng) |
| `netVol` | Khối lượng mua ròng (cổ phiếu) |
| `sellVal` | Giá trị nước ngoài bán (đồng) |
| `sellVol` | Khối lượng nước ngoài bán (cổ phiếu) |
| `totalRoom` | Tổng room cho nước ngoài (cổ phiếu) |
| `type` | Loại chứng khoán |

### `so_co_phieu`

Đến ngày: – · từ ngày: – · lần lưu cuối: 2026-12-24T02:48:05+07:00

| Trường | Ý nghĩa |
|---|---|
| `code` | Mã |
| `gia_dung_de_chia` | Giá đóng cửa dùng để chia (nghìn đồng) |
| `goc_code` | Mã do nguồn trả về |
| `goc_group` | Nhóm chỉ tiêu của nguồn |
| `goc_itemCode` | Mã chỉ tiêu của nguồn (51003 = vốn hóa) |
| `goc_itemName` | Tên chỉ tiêu của nguồn |
| `goc_ratioCode` | Mã tỷ số của nguồn |
| `goc_reportDate` | Ngày của số liệu vốn hóa |
| `goc_value` | Vốn hóa do nguồn trả về (đồng) |
| `nguon` | Nguồn dùng được (vndirect_von_hoa, ssi, tcbs) |
| `so_co_phieu` | Số cổ phiếu lưu hành ước tính = vốn hóa ÷ (giá × 1000) |

### `su_kien`

Đến ngày: – · từ ngày: – · lần lưu cuối: 2026-12-24T02:48:05+07:00

| Trường | Ý nghĩa |
|---|---|
| `code` | Mã cổ phiếu |
| `type` | Loại sự kiện (DIVIDEND, AGM, ...) |
| `effectiveDate` | Ngày giao dịch không hưởng quyền / hiệu lực |
| `actualDate` | Ngày thực hiện thực tế |
| `disclosureDate` | Ngày công bố thông tin |
| `divPeriod` | Kỳ cổ tức (đợt trong năm) |
| `divYear` | Năm tài chính của cổ tức |
| `dividend` | Cổ tức tiền mặt (đồng / cổ phiếu) |
| `expiredDate` | Ngày thanh toán / hết hạn |
| `group` | Nhóm sự kiện của nguồn (ví dụ investorRight: quyền cổ đông) |
| `id` | Mã sự kiện của nguồn |
| `locale` | Ngôn ngữ bản tin (VN, EN) |
| `newsId` | Mã bản tin của nguồn |
| `note` | Ghi chú của nguồn |
| `numberOfShares` | Số cổ phiếu liên quan (phát hành, niêm yết bổ sung, ...) |
| `prevDate` | Ngày liên quan trước đó do nguồn ghi |
| `price` | Giá liên quan (ví dụ giá phát hành, nghìn đồng) |
| `ratio` | Tỷ lệ (cổ tức cổ phiếu, phát hành thêm) |
| `registerEndDate` | Ngày kết thúc đăng ký / chốt quyền |
| `registerStartDate` | Ngày bắt đầu đăng ký |
| `status` | Trạng thái sự kiện |
| `tradingEndDate` | Ngày kết thúc giao dịch quyền |
| `tradingStartDate` | Ngày bắt đầu giao dịch (với niêm yết bổ sung) |
| `typeDesc` | Mô tả loại sự kiện |

### `vnindex`

Đến ngày: 2026-12-23 · từ ngày: 2000-07-28 · lần lưu cuối: 2026-12-24T02:48:05+07:00

| Trường | Ý nghĩa |
|---|---|
| `nguon` | vndirect (dchart) hoặc ssi (iboard) |
| `date` | Ngày giao dịch (giờ Việt Nam) |
| `c` | Đóng cửa (điểm) |
| `h` | Cao nhất (điểm) |
| `l` | Thấp nhất (điểm) |
| `o` | Mở cửa (điểm) |
| `t` | Thời điểm (Unix, giây, UTC) |
| `v` | Khối lượng |

