#!/usr/bin/env python3
"""Luu du lieu tho (giu MOI truong API tra ve) vao thu muc kho (nhanh du-lieu-tho cua repo).

Cach luu de repo khong phinh:
  goc/<ngay>/...            ban goc day du lich su, chia theo nam (ghi MOT lan, lan chay dau tien)
  hang_ngay/<nam>/<ngay>/   moi lan chay chi ghi them:
      - cac phien DA DONG CUA moi (sau ngay da luu gan nhat) cua gia VNDirect, gia SSI, VN-Index, khoi ngoai
      - su kien (co tuc, dai hoi, ...) chua tung luu
      - anh chup danh muc ma va so co phieu luu hanh cua ngay do (nho)
  trang_thai.json           ngay da luu gan nhat cua tung bo + lich su cac lan chay
  README.md                 tu dien truong du lieu (tu sinh, gom moi cot thuc te co trong file)
Gia dieu chinh (adClose, gia SSI) la gia TAI THOI DIEM TAI: khi co co tuc / tach, nguon se dieu chinh lai
ca lich su, con kho giu nguyen ban da ghi. Gia chua dieu chinh (close, open, ...) khong doi theo thoi gian.
Chay: python3 thi_truong/luu_tho.py <thu_muc_raw> <thu_muc_kho>
"""
import os, sys, json, gzip, hashlib, datetime as dt
import pandas as pd

RAW, KHO = sys.argv[1], sys.argv[2]
DD = os.path.join(RAW, "day_du")
BO = {  # ten file trong raw/day_du -> cot ngay (None = anh chup, luu nguyen moi ngay)
    "gia_vndirect.csv.gz": "date", "gia_ssi.csv.gz": "date", "vnindex.csv.gz": "date", "khoi_ngoai.csv.gz": "tradingDate",
    "su_kien.csv.gz": "su_kien", "danh_muc_ma.csv.gz": None, "so_co_phieu.csv.gz": None, "dinh_gia.csv.gz": None,
}
VN = dt.timezone(dt.timedelta(hours=7))
bay_gio = dt.datetime.now(VN)
hom_nay = bay_gio.date()
# Phien cuoi da dong cua: chay truoc 15:15 (gio VN) thi phien hom nay chua xong, khong luu
cat = hom_nay if (bay_gio.hour, bay_gio.minute) >= (15, 15) else hom_nay - dt.timedelta(days=1)
CAT = cat.isoformat()

p_tt = os.path.join(KHO, "trang_thai.json")
tt = json.load(open(p_tt)) if os.path.exists(p_tt) else {"bo": {}, "lan_chay": []}
lan_dau = not tt["bo"]
ngay_goc = hom_nay.isoformat()
thu_muc_ngay = os.path.join(KHO, "hang_ngay", str(hom_nay.year), hom_nay.isoformat())
ghi_chu, cot_thuc_te = [], {}


def doc(ten):
    p = os.path.join(DD, ten)
    if not os.path.exists(p):
        return None
    return pd.read_csv(p, dtype=str, keep_default_na=False)  # giu nguyen chuoi goc, khong lam tron


def ghi(df, duong_dan):
    os.makedirs(os.path.dirname(duong_dan), exist_ok=True)
    df.to_csv(duong_dan, index=False, compression={"method": "gzip", "compresslevel": 9, "mtime": 0})


def khoa_dong(df):
    return pd.util.hash_pandas_object(df, index=False).astype(str)


def su_kien_da_luu():
    """Khoa (hash cua ca dong) moi su kien da luu trong goc/ va hang_ngay/."""
    da = set()
    for goc, _, tep in os.walk(KHO):
        for t in tep:
            if t.startswith("su_kien") and t.endswith(".csv.gz"):
                d = pd.read_csv(os.path.join(goc, t), dtype=str, keep_default_na=False)
                da.update(d["_khoa"] if "_khoa" in d else [])
    return da


for ten, cot_ngay in BO.items():
    df = doc(ten)
    goc_ten = ten.replace(".csv.gz", "")
    if df is None or df.empty:
        ghi_chu.append("%s: khong co du lieu lan nay" % goc_ten)
        continue
    cot_thuc_te[goc_ten] = list(df.columns)
    tr = tt["bo"].setdefault(goc_ten, {})
    if cot_ngay == "su_kien":
        df["_khoa"] = khoa_dong(df)
        if not tr:
            ghi(df, os.path.join(KHO, "goc", ngay_goc, ten)); n = len(df)
        else:
            moi = df[~df["_khoa"].isin(su_kien_da_luu())]
            n = len(moi)
            if n:
                ghi(moi, os.path.join(thu_muc_ngay, "su_kien_moi.csv.gz"))
        tr.update(lan_cuoi=bay_gio.isoformat(timespec="seconds"), so_dong_lan_cuoi=int(n), tong_ban_ghi_nguon=int(len(df)))
        continue
    if cot_ngay is None:  # anh chup nho: luu moi ngay
        ghi(df, os.path.join(KHO, "goc", ngay_goc, ten) if not tr else os.path.join(thu_muc_ngay, ten))
        tr.update(lan_cuoi=bay_gio.isoformat(timespec="seconds"), so_dong_lan_cuoi=int(len(df)))
        continue
    df = df[df[cot_ngay] <= CAT]  # chi phien da dong cua
    if not tr.get("den_ngay"):
        # Ban goc: chia theo nam de moi file nho hon 100 MB
        for nam, g in df.groupby(df[cot_ngay].str[:4]):
            ghi(g, os.path.join(KHO, "goc", ngay_goc, goc_ten, "%s.csv.gz" % nam))
        n = len(df)
    else:
        moi = df[df[cot_ngay] > tr["den_ngay"]]
        n = len(moi)
        if n:
            ghi(moi, os.path.join(thu_muc_ngay, ten))
    if len(df):
        tr["den_ngay"] = max(tr.get("den_ngay") or "", df[cot_ngay].max())
    tr.update(lan_cuoi=bay_gio.isoformat(timespec="seconds"), so_dong_lan_cuoi=int(n), tu_ngay=tr.get("tu_ngay") or (df[cot_ngay].min() if len(df) else None))

meta = json.load(open(os.path.join(RAW, "meta.json"))) if os.path.exists(os.path.join(RAW, "meta.json")) else {}
tt["lan_chay"] = (tt.get("lan_chay") or [])[-400:] + [{"luc": bay_gio.isoformat(timespec="seconds"), "phien_da_dong_den": CAT,
                                                       "lan_dau": lan_dau, "so_loi_tai": len(meta.get("loi", [])), "ghi_chu": ghi_chu}]
tt["cot"] = cot_thuc_te
json.dump(tt, open(p_tt, "w"), ensure_ascii=False, indent=1, sort_keys=True)

# ---------------------------------------------------------------- Tu dien truong (README)
NGHIA = {
    "gia_vndirect": {
        "code": "Mã cổ phiếu", "date": "Ngày giao dịch (YYYY-MM-DD)", "time": "Giờ ghi nhận", "floor": "Sàn niêm yết ngày đó (HOSE, HNX, UPCOM)",
        "type": "Loại chứng khoán", "basicPrice": "Giá tham chiếu (nghìn đồng)", "ceilingPrice": "Giá trần (nghìn đồng)", "floorPrice": "Giá sàn (nghìn đồng)",
        "open": "Giá mở cửa, chưa điều chỉnh (nghìn đồng)", "high": "Giá cao nhất, chưa điều chỉnh", "low": "Giá thấp nhất, chưa điều chỉnh",
        "close": "Giá đóng cửa, chưa điều chỉnh (nghìn đồng)", "average": "Giá bình quân phiên",
        "adOpen": "Giá mở cửa đã điều chỉnh (tại thời điểm tải)", "adHigh": "Giá cao nhất đã điều chỉnh", "adLow": "Giá thấp nhất đã điều chỉnh",
        "adClose": "Giá đóng cửa đã điều chỉnh cổ tức, chia tách (tại thời điểm tải)", "adAverage": "Giá bình quân đã điều chỉnh",
        "nmVolume": "Khối lượng khớp lệnh (cổ phiếu)", "nmValue": "Giá trị khớp lệnh (đồng)", "ptVolume": "Khối lượng thỏa thuận (cổ phiếu)",
        "ptValue": "Giá trị thỏa thuận (đồng)", "change": "Thay đổi giá so với tham chiếu", "adChange": "Thay đổi giá đã điều chỉnh",
        "pctChange": "Thay đổi giá (%)"},
    "gia_ssi": {"code": "Mã cổ phiếu", "date": "Ngày giao dịch (giờ Việt Nam)", "t": "Thời điểm (Unix, giây, UTC)", "o": "Mở cửa đã điều chỉnh (nghìn đồng)",
                "h": "Cao nhất đã điều chỉnh", "l": "Thấp nhất đã điều chỉnh", "c": "Đóng cửa đã điều chỉnh (tại thời điểm tải)", "v": "Khối lượng (cổ phiếu)",
                "s": "Trạng thái trả về của API"},
    "vnindex": {"nguon": "vndirect (dchart) hoặc ssi (iboard)", "date": "Ngày giao dịch (giờ Việt Nam)", "t": "Thời điểm (Unix, giây, UTC)", "o": "Mở cửa (điểm)",
                "h": "Cao nhất (điểm)", "l": "Thấp nhất (điểm)", "c": "Đóng cửa (điểm)", "v": "Khối lượng", "s": "Trạng thái trả về của API"},
    "su_kien": {"code": "Mã cổ phiếu", "type": "Loại sự kiện (DIVIDEND, AGM, ...)", "effectiveDate": "Ngày giao dịch không hưởng quyền / hiệu lực",
                "dividend": "Cổ tức tiền mặt (đồng / cổ phiếu)", "ratio": "Tỷ lệ (cổ tức cổ phiếu, phát hành thêm)", "expiredDate": "Ngày thanh toán / hết hạn",
                "divYear": "Năm tài chính của cổ tức", "note": "Ghi chú của nguồn", "newsId": "Mã bản tin của nguồn", "typeDesc": "Mô tả loại sự kiện",
                "_khoa": "Mã băm của cả dòng (do kho thêm, để biết sự kiện đã lưu chưa)", "actualDate": "Ngày thực hiện thực tế",
                "disclosureDate": "Ngày công bố thông tin", "divPeriod": "Kỳ cổ tức (đợt trong năm)", "group": "Nhóm sự kiện của nguồn (ví dụ investorRight: quyền cổ đông)",
                "id": "Mã sự kiện của nguồn", "locale": "Ngôn ngữ bản tin (VN, EN)", "numberOfShares": "Số cổ phiếu liên quan (phát hành, niêm yết bổ sung, ...)",
                "prevDate": "Ngày liên quan trước đó do nguồn ghi", "price": "Giá liên quan (ví dụ giá phát hành, nghìn đồng)",
                "registerEndDate": "Ngày kết thúc đăng ký / chốt quyền", "registerStartDate": "Ngày bắt đầu đăng ký", "status": "Trạng thái sự kiện",
                "tradingEndDate": "Ngày kết thúc giao dịch quyền", "tradingStartDate": "Ngày bắt đầu giao dịch (với niêm yết bổ sung)"},
    "danh_muc_ma": {"code": "Mã", "floor": "Sàn hiện tại", "status": "listed (đang niêm yết) / delisted (đã hủy)", "companyName": "Tên công ty",
                    "listedDate": "Ngày niêm yết", "delistedDate": "Ngày hủy niêm yết", "type": "Loại chứng khoán", "isin": "Mã ISIN",
                    "companyId": "Mã công ty của nguồn", "companyNameEng": "Tên công ty tiếng Anh", "faceValue": "Mệnh giá (đồng)", "indexCode": "Chỉ số mà mã thuộc về (nếu có)",
                    "shortName": "Tên viết tắt", "shortNameEng": "Tên viết tắt tiếng Anh", "taxCode": "Mã số thuế"},
    "so_co_phieu": {"code": "Mã", "so_co_phieu": "Số cổ phiếu lưu hành ước tính = vốn hóa ÷ (giá × 1000)", "nguon": "Nguồn dùng được (vndirect_von_hoa, ssi, tcbs)",
                    "gia_dung_de_chia": "Giá đóng cửa dùng để chia (nghìn đồng)", "goc_value": "Vốn hóa do nguồn trả về (đồng)",
                    "goc_itemCode": "Mã chỉ tiêu của nguồn (51003 = vốn hóa)", "goc_reportDate": "Ngày của số liệu vốn hóa",
                    "goc_code": "Mã do nguồn trả về", "goc_group": "Nhóm chỉ tiêu của nguồn", "goc_itemName": "Tên chỉ tiêu của nguồn", "goc_ratioCode": "Mã tỷ số của nguồn"},
    "khoi_ngoai": {"code": "Mã cổ phiếu", "tradingDate": "Ngày giao dịch", "buyVal": "Giá trị nhà đầu tư nước ngoài mua (đồng)", "buyVol": "Khối lượng nước ngoài mua (cổ phiếu)",
                   "sellVal": "Giá trị nước ngoài bán (đồng)", "sellVol": "Khối lượng nước ngoài bán (cổ phiếu)", "netVal": "Giá trị mua ròng = mua − bán (đồng)",
                   "netVol": "Khối lượng mua ròng (cổ phiếu)", "currentRoom": "Room còn lại cho nước ngoài (cổ phiếu)", "totalRoom": "Tổng room cho nước ngoài (cổ phiếu)",
                   "floor": "Sàn niêm yết", "type": "Loại chứng khoán"},
    "dinh_gia": {"code": "Mã cổ phiếu", "itemCode": "Mã chỉ tiêu của nguồn (tìm tự động theo tên: P/E, P/B, ROE)", "itemName": "Tên chỉ tiêu của nguồn",
                 "ratioCode": "Mã tỷ số của nguồn", "value": "Giá trị chỉ tiêu (P/E, P/B: lần; ROE: theo cách ghi của nguồn, thường là tỷ lệ)",
                 "reportDate": "Ngày của số liệu", "group": "Nhóm chỉ tiêu của nguồn"},
}
dong = ["# Kho dữ liệu thô", "",
        "Nhánh này lưu **nguyên văn** dữ liệu mà hệ thống tải về mỗi ngày (mọi trường API trả về, không làm tròn, không bỏ cột), "
        "để mọi kết quả trên trang có thể kiểm tra và tính lại. Do `thi_truong/luu_tho.py` ở nhánh `main` ghi tự động.", "",
        "## Cấu trúc", "",
        "- `goc/<ngày>/`: bản gốc đầy đủ lịch sử tại lần lưu đầu tiên, giá chia theo năm.",
        "- `hang_ngay/<năm>/<ngày chạy>/`: mỗi lần chạy chỉ thêm phiên đã đóng cửa mới, sự kiện chưa từng lưu (`su_kien_moi`), "
        "và ảnh chụp danh mục mã, số cổ phiếu của ngày đó.",
        "- `trang_thai.json`: ngày đã lưu gần nhất của từng bộ, các cột thực tế, lịch sử các lần chạy.", "",
        "**Ghép lại một bộ đầy đủ:** đọc mọi file cùng tên trong `goc/` và `hang_ngay/` rồi nối lại. "
        "Một phiên không bao giờ bị lưu hai lần, vì mỗi lần chỉ lưu các ngày sau ngày đã lưu gần nhất.", "",
        "**Lưu ý giá điều chỉnh:** `adClose` (VNDirect) và giá SSI là giá điều chỉnh *tại thời điểm tải*. Khi có cổ tức hoặc chia tách, "
        "nguồn sẽ điều chỉnh lại toàn bộ lịch sử, còn kho thì giữ nguyên bản đã ghi. Giá chưa điều chỉnh (`close`, `open`, ...) không đổi theo thời gian, "
        "nên có thể dựng lại giá điều chỉnh từ chúng cùng bảng sự kiện.", "",
        "**Đơn vị:** giá cổ phiếu tính bằng nghìn đồng; giá trị giao dịch, vốn hóa tính bằng đồng; khối lượng tính bằng cổ phiếu; VN-Index tính bằng điểm.", "",
        "## Từ điển trường", ""]
for bo, cot in sorted((tt.get("cot") or {}).items()):
    tr = tt["bo"].get(bo, {})
    dong += ["### `%s`" % bo, "", "Đến ngày: %s · từ ngày: %s · lần lưu cuối: %s" % (tr.get("den_ngay", "–"), tr.get("tu_ngay", "–"), tr.get("lan_cuoi", "–")), "",
             "| Trường | Ý nghĩa |", "|---|---|"]
    for c in cot:
        dong.append("| `%s` | %s |" % (c, NGHIA.get(bo, {}).get(c, "Giữ nguyên tên trường của nguồn (chưa có mô tả chính thức)")))
    dong.append("")
open(os.path.join(KHO, "README.md"), "w").write("\n".join(dong) + "\n")
print("luu tho xong:", {k: v.get("so_dong_lan_cuoi") for k, v in tt["bo"].items()}, "phien da dong den", CAT, "lan dau" if lan_dau else "")
