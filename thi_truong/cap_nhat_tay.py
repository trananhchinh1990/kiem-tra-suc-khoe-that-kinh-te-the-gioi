#!/usr/bin/env python3
"""Cap nhat tay cac so khong co API (lai suat tiet kiem, GDP, dien, ban le thuc, tin dung) trong data/vietnam.json.

Ban tu chay khi muon, khong ton token. Script khong tu doan so: chi ghi so ban nhap, kem nguon.

  python3 thi_truong/cap_nhat_tay.py xem
      In so hien tai, so ngay tu lan nhap cuoi, va danh sach trang can kiem.
  python3 thi_truong/cap_nhat_tay.py thu-lay
      Thu doc lai suat 12 thang Vietcombank tu trang nguon (chi IN ra de ban doi chieu, khong ghi).
  python3 thi_truong/cap_nhat_tay.py lai-suat 5.2 --ngay 2027-01-02 --nguon "Vietcombank, bieu lai suat 02/01/2027" [--url ...]
      Ghi lai suat 12 thang moi.
  python3 thi_truong/cap_nhat_tay.py so gdp 2026 8.95 --nguon "Cuc Thong ke, thong cao 06/01/2027"
      Ghi mot so theo nam. Chuoi: gdp | dien_tang | ban_le_thuc | tin_dung_tang | tin_dung_gdp_nhnn.
      So chua du nam thi them --ky "9 thang"; khi co so ca nam, ghi lai khong co --ky la ghi chu tu xoa.

Moi lan ghi: cap nhat truong cap_nhat, them mot dong vao lich_su_sua (gia tri cu -> moi, nguon, ngay nhap).
Sau do tu commit/push (hoac them --git de script lam giup: git add + commit + push).
"""
import argparse, datetime as dt, json, os, re, subprocess, sys, urllib.request

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEP = os.path.join(GOC, "data", "vietnam.json")
CHUOI = {"gdp": "Tăng trưởng GDP (%)", "tin_dung_tang": "Tăng trưởng tín dụng (%)", "dien_tang": "Tăng tiêu thụ điện (%)", "ban_le_thuc": "Bán lẻ thực, đã trừ giá (%)", "tin_dung_gdp_nhnn": "Tín dụng / GDP (%)"}
TRANG = [
    ("Lãi suất 12 tháng Vietcombank (chính thức)", "https://www.vietcombank.com.vn/vi-VN/KHCN/Cong-cu-Tien-ich/KHCN---Lai-suat"),
    ("Lãi suất 12 tháng Vietcombank (tổng hợp)", "https://simplize.vn/lai-suat/VIETCOMBANK"),
    ("GDP, bán lẻ: Cục Thống kê (thông cáo quý / năm)", "https://www.nso.gov.vn/"),
    ("Tín dụng: Ngân hàng Nhà nước (họp báo, thống kê)", "https://www.sbv.gov.vn/"),
    ("Điện: EVN (tin tức)", "https://www.evn.com.vn/"),
]


def doc():
    return json.load(open(TEP, encoding="utf-8"))


def ghi(d, thay_doi):
    hom_nay = dt.date.today().isoformat()
    d["cap_nhat"] = hom_nay
    d.setdefault("lich_su_sua", []).append({"ngay_nhap": hom_nay, **thay_doi})
    with open(TEP, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print("Đã ghi data/vietnam.json:", json.dumps(thay_doi, ensure_ascii=False))


def git_day(thong_diep):
    for lenh in (["git", "add", "data/vietnam.json"], ["git", "commit", "-m", thong_diep], ["git", "pull", "--rebase", "-q"], ["git", "push", "-q"]):
        print("$", " ".join(lenh))
        if subprocess.run(lenh, cwd=GOC).returncode:
            sys.exit("Lệnh git lỗi, dừng lại. File đã ghi, bạn tự commit/push.")


def xem(_):
    d = doc()
    L = d.get("lai_suat_tiet_kiem_12t") or {}
    hom_nay = dt.date.today()
    tuoi = lambda s: (hom_nay - dt.date.fromisoformat(s)).days if s else None
    print("=== data/vietnam.json, cập nhật lần cuối %s (%s ngày trước)\n" % (d.get("cap_nhat"), tuoi(d.get("cap_nhat"))))
    print("Lãi suất 12 tháng %s: %s%%/năm | số liệu ngày %s (%s ngày trước) | nguồn: %s" % (
        L.get("ngan_hang"), L.get("gia_tri"), L.get("ngay_so_lieu"), tuoi(L.get("ngay_so_lieu")), L.get("nguon")))
    if (tuoi(L.get("ngay_so_lieu")) or 0) > 45:
        print("  -> đã quá 45 ngày, nên kiểm lại.")
    nam = hom_nay.year
    for k, ten in CHUOI.items():
        s = d.get(k) or {}
        print("%-28s" % ten, "  ".join("%s: %s" % (y, s.get(str(y), "–")) for y in range(nam - 3, nam + 1)))
    print("\nTrang cần kiểm:")
    for t, u in TRANG:
        print("  -", t + ":", u)
    print("\nGhi số mới, ví dụ:\n  python3 thi_truong/cap_nhat_tay.py lai-suat 5.2 --ngay %s --nguon \"...\" --git\n"
          "  python3 thi_truong/cap_nhat_tay.py so gdp %d 8.9 --nguon \"...\" --git" % (hom_nay.isoformat(), nam))


def thu_lay(_):
    """Doc trang tong hop, tim con so canh chu '12 thang'. Chi de goi y, ban phai tu doi chieu."""
    url = TRANG[1][1]
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        html = urllib.request.urlopen(req, timeout=20).read().decode("utf-8", "ignore")
    except Exception as e:
        sys.exit("Không đọc được %s (%r). Mở trang bằng trình duyệt và nhập tay." % (url, e))
    chu = re.sub(r"<[^>]+>", " ", html)
    chu = re.sub(r"\s+", " ", chu)
    goi_y = []
    for m in re.finditer(r"12 ?tháng", chu):
        doan = chu[m.end(): m.end() + 80]
        so = re.findall(r"(\d{1,2}[.,]\d{1,2}) ?%", doan)
        if so:
            goi_y.append((so[0].replace(",", "."), chu[max(0, m.start() - 60): m.end() + 60].strip()))
    if not goi_y:
        print("Không tìm thấy con số cạnh '12 tháng' trên %s. Trang có thể đã đổi cách hiển thị: mở bằng trình duyệt." % url)
        return
    print("Gợi ý (chưa ghi gì, hãy đối chiếu trên trang):")
    for so, ngu_canh in goi_y[:5]:
        print("  %s%%  ←  …%s…" % (so, ngu_canh))
    print("Hiện tại trong file:", (doc().get("lai_suat_tiet_kiem_12t") or {}).get("gia_tri"), "%")


def lai_suat(a):
    if not 0 < a.gia_tri < 20:
        sys.exit("Lãi suất %s%% nằm ngoài khoảng hợp lý (0–20%%). Kiểm lại." % a.gia_tri)
    dt.date.fromisoformat(a.ngay)
    d = doc()
    L = d.setdefault("lai_suat_tiet_kiem_12t", {})
    cu = {k: L.get(k) for k in ("gia_tri", "ngay_so_lieu", "nguon")}
    L.update({"gia_tri": a.gia_tri, "ngay_so_lieu": a.ngay, "ngay_nhap": dt.date.today().isoformat(), "nguon": a.nguon})
    if a.url:
        L["url"] = a.url
    if a.ngan_hang:
        L["ngan_hang"] = a.ngan_hang
    ghi(d, {"muc": "lai_suat_tiet_kiem_12t", "cu": cu, "moi": a.gia_tri, "ngay_so_lieu": a.ngay, "nguon": a.nguon})
    if a.git:
        git_day("Lai suat 12 thang: %s%% (%s)" % (a.gia_tri, a.ngay))


def so(a):
    if a.chuoi not in CHUOI:
        sys.exit("Chuỗi phải là một trong: " + ", ".join(CHUOI))
    if not 1990 <= a.nam <= dt.date.today().year + 1:
        sys.exit("Năm không hợp lệ.")
    if not (0 < a.gia_tri < 300 if a.chuoi == "tin_dung_gdp_nhnn" else -30 < a.gia_tri < 60):
        sys.exit("Giá trị %s ngoài khoảng hợp lý. Kiểm lại." % a.gia_tri)
    d = doc()
    s = d.setdefault(a.chuoi, {})
    cu = s.get(str(a.nam))
    s[str(a.nam)] = a.gia_tri
    d[a.chuoi] = dict(sorted(s.items()))
    ky = d.setdefault("ky_so_lieu", {}).setdefault(a.chuoi, {})
    ky.pop(str(a.nam), None)
    if a.ky:
        ky[str(a.nam)] = a.ky
    ghi(d, {"muc": a.chuoi, "nam": a.nam, "cu": cu, "moi": a.gia_tri, "nguon": a.nguon})
    if a.ghi_chu:
        d = doc(); d.setdefault("luu_y", []).append(a.ghi_chu)
        with open(TEP, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, indent=1); f.write("\n")
    if a.git:
        git_day("%s %d: %s" % (a.chuoi, a.nam, a.gia_tri))


p = argparse.ArgumentParser(description="Cập nhật tay data/vietnam.json (không tốn token).")
sp = p.add_subparsers(dest="lenh", required=True)
sp.add_parser("xem", help="in số hiện tại và trang cần kiểm").set_defaults(f=xem)
sp.add_parser("thu-lay", help="thử đọc lãi suất Vietcombank từ trang tổng hợp (chỉ in, không ghi)").set_defaults(f=thu_lay)
q = sp.add_parser("lai-suat", help="ghi lãi suất 12 tháng mới")
q.add_argument("gia_tri", type=float); q.add_argument("--ngay", required=True, help="ngày áp dụng của biểu lãi suất, YYYY-MM-DD")
q.add_argument("--nguon", required=True); q.add_argument("--url"); q.add_argument("--ngan-hang", dest="ngan_hang")
q.add_argument("--git", action="store_true", help="tự git add/commit/push"); q.set_defaults(f=lai_suat)
q = sp.add_parser("so", help="ghi một số theo năm")
q.add_argument("chuoi"); q.add_argument("nam", type=int); q.add_argument("gia_tri", type=float)
q.add_argument("--nguon", required=True); q.add_argument("--ghi-chu", dest="ghi_chu", help="thêm một dòng vào lưu ý (ví dụ: số lũy kế 9 tháng)")
q.add_argument("--ky", help="số chưa đủ năm, ví dụ: \"9 tháng\""); q.add_argument("--git", action="store_true"); q.set_defaults(f=so)
a = p.parse_args()
a.f(a)
