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

Đến ngày: – · từ ngày: – · lần lưu cuối: 2026-12-18T01:02:03+07:00

| Trường | Ý nghĩa |
|---|---|
| `code` | Mã |
| `companyId` | Giữ nguyên tên trường của nguồn (chưa có mô tả chính thức) |
| `companyName` | Tên công ty |
| `companyNameEng` | Giữ nguyên tên trường của nguồn (chưa có mô tả chính thức) |
| `delistedDate` | Ngày hủy niêm yết |
| `faceValue` | Giữ nguyên tên trường của nguồn (chưa có mô tả chính thức) |
| `floor` | Sàn hiện tại |
| `indexCode` | Giữ nguyên tên trường của nguồn (chưa có mô tả chính thức) |
| `isin` | Mã ISIN |
| `listedDate` | Ngày niêm yết |
| `shortName` | Giữ nguyên tên trường của nguồn (chưa có mô tả chính thức) |
| `shortNameEng` | Giữ nguyên tên trường của nguồn (chưa có mô tả chính thức) |
| `status` | listed (đang niêm yết) / delisted (đã hủy) |
| `taxCode` | Giữ nguyên tên trường của nguồn (chưa có mô tả chính thức) |
| `type` | Loại chứng khoán |

### `gia_ssi`

Đến ngày: 2026-12-17 · từ ngày: 2000-07-28 · lần lưu cuối: 2026-12-18T01:02:03+07:00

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

Đến ngày: 2026-12-17 · từ ngày: 2013-01-02 · lần lưu cuối: 2026-12-18T01:02:03+07:00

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

Đến ngày: 2026-12-17 · từ ngày: 2018-08-30 · lần lưu cuối: 2026-12-18T01:02:03+07:00

| Trường | Ý nghĩa |
|---|---|
| `code` | Mã cổ phiếu |
| `tradingDate` | Ngày giao dịch |
| `buyVal` | Giữ nguyên tên trường của nguồn (chưa có mô tả chính thức) |
| `buyVol` | Giữ nguyên tên trường của nguồn (chưa có mô tả chính thức) |
| `currentRoom` | Giữ nguyên tên trường của nguồn (chưa có mô tả chính thức) |
| `floor` | Giữ nguyên tên trường của nguồn (chưa có mô tả chính thức) |
| `netVal` | Giữ nguyên tên trường của nguồn (chưa có mô tả chính thức) |
| `netVol` | Giữ nguyên tên trường của nguồn (chưa có mô tả chính thức) |
| `sellVal` | Giữ nguyên tên trường của nguồn (chưa có mô tả chính thức) |
| `sellVol` | Giữ nguyên tên trường của nguồn (chưa có mô tả chính thức) |
| `totalRoom` | Giữ nguyên tên trường của nguồn (chưa có mô tả chính thức) |
| `type` | Giữ nguyên tên trường của nguồn (chưa có mô tả chính thức) |

### `so_co_phieu`

Đến ngày: – · từ ngày: – · lần lưu cuối: 2026-12-18T01:02:03+07:00

| Trường | Ý nghĩa |
|---|---|
| `code` | Mã |
| `gia_dung_de_chia` | Giá đóng cửa dùng để chia (nghìn đồng) |
| `goc_code` | Giữ nguyên tên trường của nguồn (chưa có mô tả chính thức) |
| `goc_group` | Giữ nguyên tên trường của nguồn (chưa có mô tả chính thức) |
| `goc_itemCode` | Mã chỉ tiêu của nguồn (51003 = vốn hóa) |
| `goc_itemName` | Giữ nguyên tên trường của nguồn (chưa có mô tả chính thức) |
| `goc_ratioCode` | Giữ nguyên tên trường của nguồn (chưa có mô tả chính thức) |
| `goc_reportDate` | Ngày của số liệu vốn hóa |
| `goc_value` | Vốn hóa do nguồn trả về (đồng) |
| `nguon` | Nguồn dùng được (vndirect_von_hoa, ssi, tcbs) |
| `so_co_phieu` | Số cổ phiếu lưu hành ước tính = vốn hóa ÷ (giá × 1000) |

### `su_kien`

Đến ngày: – · từ ngày: – · lần lưu cuối: 2026-12-18T01:02:03+07:00

| Trường | Ý nghĩa |
|---|---|
| `code` | Mã cổ phiếu |
| `type` | Loại sự kiện (DIVIDEND, AGM, ...) |
| `effectiveDate` | Ngày giao dịch không hưởng quyền / hiệu lực |
| `actualDate` | Giữ nguyên tên trường của nguồn (chưa có mô tả chính thức) |
| `disclosureDate` | Giữ nguyên tên trường của nguồn (chưa có mô tả chính thức) |
| `divPeriod` | Giữ nguyên tên trường của nguồn (chưa có mô tả chính thức) |
| `divYear` | Năm tài chính của cổ tức |
| `dividend` | Cổ tức tiền mặt (đồng / cổ phiếu) |
| `expiredDate` | Ngày thanh toán / hết hạn |
| `group` | Giữ nguyên tên trường của nguồn (chưa có mô tả chính thức) |
| `id` | Giữ nguyên tên trường của nguồn (chưa có mô tả chính thức) |
| `locale` | Giữ nguyên tên trường của nguồn (chưa có mô tả chính thức) |
| `newsId` | Mã bản tin của nguồn |
| `note` | Ghi chú của nguồn |
| `numberOfShares` | Giữ nguyên tên trường của nguồn (chưa có mô tả chính thức) |
| `prevDate` | Giữ nguyên tên trường của nguồn (chưa có mô tả chính thức) |
| `price` | Giữ nguyên tên trường của nguồn (chưa có mô tả chính thức) |
| `ratio` | Tỷ lệ (cổ tức cổ phiếu, phát hành thêm) |
| `registerEndDate` | Giữ nguyên tên trường của nguồn (chưa có mô tả chính thức) |
| `registerStartDate` | Giữ nguyên tên trường của nguồn (chưa có mô tả chính thức) |
| `status` | Giữ nguyên tên trường của nguồn (chưa có mô tả chính thức) |
| `tradingEndDate` | Giữ nguyên tên trường của nguồn (chưa có mô tả chính thức) |
| `tradingStartDate` | Giữ nguyên tên trường của nguồn (chưa có mô tả chính thức) |
| `typeDesc` | Mô tả loại sự kiện |

### `vnindex`

Đến ngày: 2026-12-17 · từ ngày: 2000-07-28 · lần lưu cuối: 2026-12-18T01:02:03+07:00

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

