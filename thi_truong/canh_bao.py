#!/usr/bin/env python3
"""So sanh ket qua moi voi lan truoc, viet noi dung canh bao (neu co) de workflow tao GitHub issue.

Canh bao khi:
  - nhan dinh (v1) cua phien moi khac phien truoc;
  - du lieu co dau hieu hong: thieu muc, so ma giam dot ngot, nhieu loi tai, ngay du lieu khong tien len qua 4 ngay lam viec,
    chi so dung lai lech VN-Index (khong dat), do tin cay gia VNDirect/SSI giam.
Chay: python3 thi_truong/canh_bao.py <thi_truong_cu.json> <thi_truong_moi.json> <nhan_dinh.json> <thu_muc_ra>
Ghi <thu_muc_ra>/canh_bao_<loai>.md (dong dau la tieu de issue). Khong co gi bat thuong thi khong ghi file nao.
"""
import json, sys, os, datetime as dt

cu_p, moi_p, nd_p, ra = sys.argv[1:5]
os.makedirs(ra, exist_ok=True)
doc = lambda p: json.load(open(p)) if os.path.exists(p) else {}
cu, moi, nk = doc(cu_p), doc(moi_p), doc(nd_p)
TEN = {"kho_khan": "Thị trường khó khăn", "cuoi_pha": "Cuối pha xấu", "tang_xac_nhan": "Tăng được xác nhận", "chua_xac_nhan": "Chưa xác nhận"}
TK = {"tram lang": "trầm lắng", "binh thuong": "bình thường", "soi dong": "sôi động"}
URL = "https://trananhchinh1990.github.io/kiem-tra-suc-khoe-that-kinh-te-the-gioi/viet-nam.html"

# 1. Nhan dinh doi
ngay = sorted(k for k, r in (nk.get("ngay") or {}).items() if r.get("nhan_dinh"))
if len(ngay) >= 2:
    a, b = nk["ngay"][ngay[-2]], nk["ngay"][ngay[-1]]
    if a["nhan_dinh"] != b["nhan_dinh"]:
        open(os.path.join(ra, "canh_bao_nhan_dinh.md"), "w").write(
            "Nhận định đổi %s: %s → %s\n\n" % (ngay[-1], TEN.get(a["nhan_dinh"]), TEN.get(b["nhan_dinh"])) +
            "- Phiên trước (%s): %s, độ lan rộng %s%%, thanh khoản %s\n" % (ngay[-2], TEN.get(a["nhan_dinh"]), a.get("B_%"), TK.get(a.get("thanh_khoan"), a.get("thanh_khoan"))) +
            "- Phiên mới (%s): %s, độ lan rộng %s%%, thanh khoản %s (tỷ lệ %s)\n" % (ngay[-1], TEN.get(b["nhan_dinh"]), b.get("B_%"), TK.get(b.get("thanh_khoan"), b.get("thanh_khoan")), b.get("ty_le_tk")) +
            "- Bản chạy ngầm v2: %s\n\nXem: %s\n" % (TEN.get(b.get("nhan_dinh_v2")), URL))

# 2. Suc khoe du lieu
van_de = []
for k in ("pha", "thanh_khoan", "danh_sach", "ngay", "bang_chung", "mo_phong", "nhan_dinh", "tin_cay"):
    if k not in moi:
        van_de.append("Thiếu mục `%s` trong kết quả mới" % k)
def so(d, *duong):
    for k in duong:
        d = (d or {}).get(k) if isinstance(d, dict) else None
    return d
for ten, duong in (("số mã trong danh sách mua", ("danh_sach", "so_ma")), ("số mã đo độ lan rộng", ("pha", "do_lan_rong", "hien_tai", "so_ma"))):
    a, b = so(cu, *duong), so(moi, *duong)
    if a and b is not None and b < 0.85 * a:
        van_de.append("%s giảm đột ngột: %s → %s" % (ten.capitalize(), a, b))
if (moi.get("so_loi_tai") or 0) >= 50:
    van_de.append("Nhiều lỗi khi tải: %s (mẫu: %s)" % (moi.get("so_loi_tai"), "; ".join((moi.get("loi_tai") or [])[:3])))
nd = moi.get("ngay_du_lieu")
if nd:
    tre = (dt.date.today() - dt.date.fromisoformat(nd)).days
    if tre > 6:
        van_de.append("Ngày dữ liệu mới nhất là %s (%d ngày trước): nguồn có thể đã ngừng cập nhật" % (nd, tre))
kh = so(moi, "tin_cay", "von_hoa")
if kh and kh.get("dat") is False:
    van_de.append("Chỉ số dựng lại không còn khớp VN-Index (tương quan %s, lệch trung vị %s điểm)" % (kh.get("tuong_quan"), kh.get("lech_tuyet_doi_trung_vi_diem")))
g = so(moi, "tin_cay", "gia_vnd_ssi")
if g and g.get("khop_trong_0_1_diem_%") is not None and g["khop_trong_0_1_diem_%"] < 97:
    van_de.append("Giá VNDirect và SSI khớp kém: %s%% cặp lệch ≤ 0,1 điểm (thường ≈ 99,5%%)" % g["khop_trong_0_1_diem_%"])
cot_cu, cot_moi = so(cu, "tin_cay", "tai", "cot_gia_vndirect"), so(moi, "tin_cay", "tai", "cot_gia_vndirect")
if cot_cu and cot_moi and set(cot_cu) - set(cot_moi):
    van_de.append("Nguồn giá VNDirect mất cột: %s" % ", ".join(sorted(set(cot_cu) - set(cot_moi))))
if van_de:
    open(os.path.join(ra, "canh_bao_du_lieu.md"), "w").write(
        "Dữ liệu cần kiểm tra %s\n\n" % (nd or dt.date.today().isoformat()) + "\n".join("- " + x for x in van_de) +
        "\n\nCác con số trên trang có thể sai cho tới khi xử lý. Xem tab Nguồn dữ liệu: %s\n" % URL)
print("canh bao:", sorted(os.listdir(ra)))
