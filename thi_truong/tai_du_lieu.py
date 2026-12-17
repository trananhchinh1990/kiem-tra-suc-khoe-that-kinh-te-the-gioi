#!/usr/bin/env python3
"""Tai du lieu thi truong HOSE vao thu muc raw/ (khong commit; GitHub Actions chay moi ngay).

Nguon (deu la API cong khai, khong can khoa):
  - VNDirect finfo: danh sach ma; gia tung ngay (san, gia dong cua, gia dieu chinh, gia tri khop lenh) tu 2012;
    su kien co tuc bang tien.
  - SSI iboard: gia dieu chinh tung ngay tu 2000 (de tinh do lan rong truoc 2013).
  - VNDirect dchart (du phong SSI): VN-Index tung ngay tu 2017.
Nguon nao loi thi ghi vao raw/meta.json, khong bia so.
Ngoai cac file gon cho buoc tinh, moi ban ghi day du (giu MOI truong API tra ve) duoc ghi vao raw/day_du/
de luu_tho.py luu vao nhanh du-lieu-tho cua repo.
Chay: python3 thi_truong/tai_du_lieu.py [thu_muc_raw]
"""
import json, sys, os, time, gzip, datetime as dt, urllib.request
from concurrent.futures import ThreadPoolExecutor

RAW = sys.argv[1] if len(sys.argv) > 1 else "raw"
os.makedirs(os.path.join(RAW, "day_du"), exist_ok=True)
DD = os.path.join(RAW, "day_du")
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36"}
FINFO = "https://api-finfo.vndirect.com.vn/v4/"
LOI = []


def get(url, t=60):
    err = None
    for i in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=t) as r:
                return json.loads(r.read().decode("utf-8", "replace"))
        except Exception as e:
            err = e
            time.sleep(2 + 3 * i)
    raise err


def ghi_day_du(ten, ban_ghi, cot_dau=("code", "date")):
    """Ghi danh sach dict ra CSV gzip voi MOI khoa xuat hien (cot dau co dinh, cac cot con lai xep theo ten)."""
    khoa = []
    for r in ban_ghi:
        for k in r:
            if k not in khoa:
                khoa.append(k)
    cot = [k for k in cot_dau if k in khoa] + sorted(k for k in khoa if k not in cot_dau)
    import csv
    with gzip.open(os.path.join(DD, ten), "wt", newline="", compresslevel=6) as f:
        w = csv.writer(f)
        w.writerow(cot)
        for r in ban_ghi:
            w.writerow(["" if r.get(k) is None else r.get(k) for k in cot])
    return cot


def ghi_tam(nhom, c, ban_ghi):
    """Ghi ban ghi day du cua mot ma ra file tam (de khong giu het trong bo nho)."""
    import csv
    d = os.path.join(DD, "_tam_" + nhom)
    os.makedirs(d, exist_ok=True)
    khoa = []
    for r in ban_ghi:
        for k in r:
            if k not in khoa:
                khoa.append(k)
    with gzip.open(os.path.join(d, c + ".csv.gz"), "wt", newline="", compresslevel=1) as f:
        w = csv.DictWriter(f, fieldnames=khoa)
        w.writeheader()
        w.writerows(ban_ghi)


def gop_tam(nhom, ten, cot_dau=("code", "date")):
    """Gop cac file tam thanh mot file, giu MOI cot xuat hien o bat ky ma nao."""
    import csv, shutil
    d = os.path.join(DD, "_tam_" + nhom)
    if not os.path.isdir(d):
        return []
    tep = sorted(os.listdir(d))
    khoa = []
    for t in tep:
        with gzip.open(os.path.join(d, t), "rt", newline="") as f:
            for k in next(csv.reader(f), []):
                if k not in khoa:
                    khoa.append(k)
    cot = [k for k in cot_dau if k in khoa] + sorted(k for k in khoa if k not in cot_dau)
    with gzip.open(os.path.join(DD, ten), "wt", newline="", compresslevel=6) as g:
        w = csv.DictWriter(g, fieldnames=cot, restval="")
        w.writeheader()
        for t in tep:
            with gzip.open(os.path.join(d, t), "rt", newline="") as f:
                w.writerows(csv.DictReader(f))
    shutil.rmtree(d)
    return cot


def ghi(ten, header, rows):
    with gzip.open(os.path.join(RAW, ten), "wt", compresslevel=6) as f:
        f.write(header + "\n")
        for r in rows:
            f.write(",".join("" if v is None else str(v) for v in r) + "\n")


# 1. Danh sach ma co phieu 3 ky tu (ca ma da huy niem yet, de do lan rong khong bi lech song sot)
meta, KHOA_STOCKS, STOCKS_DD = {}, [], {}
for q in ["type:STOCK~status:listed", "type:STOCK~status:delisted", "type:STOCK~floor:HOSE"]:
    for x in get(FINFO + "stocks?q=%s&size=5000" % q)["data"]:
        if x.get("code") and len(x["code"]) == 3:
            KHOA_STOCKS = KHOA_STOCKS or sorted(x)
            STOCKS_DD[x["code"]] = x
            meta[x["code"]] = {k: x.get(k) for k in ("floor", "status", "companyName", "listedDate", "delistedDate")}
            for k in ("listedShare", "listedShares", "outstandingShare", "issueShare"):
                if x.get(k):
                    meta[x["code"]]["cp_vnd_stocks"] = x[k]
print("so ma:", len(meta))


# 2. Gia finfo tung ma
def finfo(c):
    try:
        d = get(FINFO + "stock_prices?sort=date&q=code:%s~date:gte:2012-01-01&size=10000" % c)["data"]
        ghi_tam("vnd", c, sorted(d, key=lambda x: x["date"]))
        return c, sorted((x["date"], x.get("floor"), x.get("close"), x.get("adClose"), x.get("nmValue")) for x in d)
    except Exception as e:
        LOI.append("finfo %s %r" % (c, e))
        return c, []





with ThreadPoolExecutor(6) as ex:
    F = dict(ex.map(finfo, sorted(meta)))
hose = sorted(c for c in meta if meta[c]["floor"] == "HOSE" or any(r[1] == "HOSE" for r in F[c]))
print("ma tung o HOSE:", len(hose))
ghi("finfo.csv.gz", "code,date,floor,close,adclose,nmvalue", ((c,) + r for c in hose for r in F[c]))
import shutil
for c in set(os.listdir(os.path.join(DD, "_tam_vnd"))) if os.path.isdir(os.path.join(DD, "_tam_vnd")) else []:
    if c[:-7] not in hose:
        os.remove(os.path.join(DD, "_tam_vnd", c))  # chi luu cac ma tung o HOSE
COT_FINFO = gop_tam("vnd", "gia_vndirect.csv.gz")
ghi_day_du("danh_muc_ma.csv.gz", [STOCKS_DD[c] for c in sorted(STOCKS_DD)], cot_dau=("code",))

# 3. Gia SSI tu 2000 (chi cac ma tung o HOSE)
den = int(time.time())


def ssi(c):
    try:
        j = get("https://iboard-api.ssi.com.vn/statistics/charts/history?resolution=1D&symbol=%s&from=946684800&to=%d" % (c, den))
        j = j.get("data", j)
        mang = {k: v for k, v in j.items() if isinstance(v, list) and len(v) == len(j.get("t") or [])}
        ghi_tam("ssi", c, [dict(code=c, date=dt.datetime.fromtimestamp(int(t) + 25200, dt.timezone.utc).strftime("%Y-%m-%d"), **{k: mang[k][i] for k in mang})
                  for i, t in enumerate(j.get("t") or [])])
        return c, [(dt.datetime.fromtimestamp(int(t) + 25200, dt.timezone.utc).strftime("%Y-%m-%d"), cl, v)
                   for t, cl, v in zip(j.get("t") or [], j.get("c") or [], j.get("v") or [])]
    except Exception as e:
        LOI.append("ssi %s %r" % (c, e))
        return c, []


with ThreadPoolExecutor(6) as ex:
    S = dict(ex.map(ssi, hose))
ghi("ssi.csv.gz", "code,date,close,volume", ((c,) + r for c in hose for r in S[c]))
gop_tam("ssi", "gia_ssi.csv.gz")


# 4. Co tuc bang tien
def su_kien(c):
    ev = []
    try:
        for p in (1, 2, 3):
            d = get(FINFO + "events?q=code:%s&size=1000&page=%d&sort=effectiveDate:desc" % (c, p))["data"]
            ev += d
            if len(d) < 1000:
                break
    except Exception as e:
        LOI.append("events %s %r" % (c, e))
    return ev


with ThreadPoolExecutor(6) as ex:
    EV = [e for lst in ex.map(su_kien, hose) for e in lst]
ghi_day_du("su_kien.csv.gz", EV, cot_dau=("code", "type", "effectiveDate"))
GIU = ("code", "newsId", "typeDesc", "note", "dividend", "ratio", "divYear", "effectiveDate", "expiredDate")
co_tuc = [{k: e.get(k) for k in GIU} for e in EV if e.get("type") == "DIVIDEND"]
with gzip.open(os.path.join(RAW, "co_tuc.json.gz"), "wt") as f:
    json.dump(co_tuc, f, ensure_ascii=False)
print("dot co tuc:", len(co_tuc))

CP_LOI, TCBS_HONG = [], [0]
# 4b. So co phieu luu hanh hien tai (de tinh von hoa). Thu lan luot: VNDirect, SSI, TCBS, ghi lai nguon dung duoc.
def so_cp(c):
    if c not in hien_hose:
        return c, None
    if meta[c].get("cp_vnd_stocks"):
        return c, {"cp": float(meta[c]["cp_vnd_stocks"]), "nguon": "vndirect_stocks"}
    try:  # VNDirect: von hoa (itemCode 51003, dong) / gia
        d = get(FINFO + "ratios/latest?filter=itemCode:51003&where=code:%s&order=reportDate" % c, 30)["data"]
        if d and d[0].get("value") and F[c]:
            gia = F[c][-1][2]
            if gia:
                return c, {"cp": float(d[0]["value"]) / (gia * 1000), "nguon": "vndirect_von_hoa", "ban_ghi_goc": d[0], "gia_dung_de_chia": gia}
    except Exception as e:
        CP_LOI.append("cp vnd %s %r" % (c, e))
    if TCBS_HONG[0] < 15:  # TCBS loi lien tiep thi bo qua cho nhanh
        try:  # TCBS: outstandingShare tinh bang trieu co phieu
            j = get("https://apipubaws.tcbs.com.vn/tcanalysis/v1/ticker/%s/overview" % c, 30)
            if j.get("outstandingShare"):
                return c, {"cp": float(j["outstandingShare"]) * 1e6, "nguon": "tcbs"}
        except Exception as e:
            TCBS_HONG[0] += 1
            CP_LOI.append("cp tcbs %s %r" % (c, e))
    try:  # SSI
        j = get("https://iboard-query.ssi.com.vn/v2/stock/%s" % c, 30)
        j = j.get("data", j)
        for k in ("listedShare", "outstandingShare", "issueShare"):
            if isinstance(j, dict) and j.get(k):
                return c, {"cp": float(j[k]), "nguon": "ssi"}
    except Exception as e:
        CP_LOI.append("cp ssi %s %r" % (c, e))
    return c, None


hien_hose = {c for c in hose if F[c] and F[c][-1][1] == "HOSE"}
with ThreadPoolExecutor(6) as ex:
    CP = {c: v for c, v in ex.map(so_cp, hose) if v}
json.dump(CP, open(os.path.join(RAW, "co_phieu.json"), "w"))
ghi_day_du("so_co_phieu.csv.gz", [dict(code=c, so_co_phieu=v["cp"], nguon=v["nguon"], gia_dung_de_chia=v.get("gia_dung_de_chia"),
                                        **{"goc_" + k: x for k, x in (v.get("ban_ghi_goc") or {}).items()}) for c, v in sorted(CP.items())], cot_dau=("code",))

# 4c. Giao dich khoi ngoai tung ma (thu VNDirect; neu nguon khong tra ve thi ghi loi, khong bia)
KN_LOI = []
def khoi_ngoai(c):
    if c not in hien_hose:
        return []
    try:
        d = get(FINFO + "foreigns?q=code:%s~tradingDate:gte:2015-01-01&sort=tradingDate&size=10000" % c, 60)["data"]
        return d
    except Exception as e:
        KN_LOI.append("khoi ngoai %s %r" % (c, e))
        return []
KN = []
for c in sorted(hien_hose)[:3]:  # thu 3 ma truoc; neu ca 3 loi thi bo qua cho nhanh
    KN += khoi_ngoai(c)
if KN:
    with ThreadPoolExecutor(6) as ex:
        for lst in ex.map(khoi_ngoai, sorted(hien_hose)[3:]):
            KN += lst
    ghi_day_du("khoi_ngoai.csv.gz", KN, cot_dau=("code", "tradingDate"))
print("khoi ngoai:", len(KN), "ban ghi;", len(KN_LOI), "loi", KN_LOI[:2])

# 4d. Chi so dinh gia (P/E, P/B, ROE) tu VNDirect ratios. Ma chi tieu khong duoc cong bo nen DO TIM: hoi mot ma mau,
# doc ten tung chi tieu tra ve, chon chi tieu co ten khop. Khong tim thay thi ghi lai nhung gi nguon tra ve, khong bia.
import re
DG_LOI, DG_MAU, DG_MA = [], [], {}
TIM = {"pe": re.compile(r"(^|[^a-z])(p/?e|price.?to.?earn|pe_?ratio)([^a-z]|$)", re.I),
       "pb": re.compile(r"(^|[^a-z])(p/?b|price.?to.?book|pb_?ratio)([^a-z]|$)", re.I),
       "roe": re.compile(r"(^|[^a-z])roa?e([^a-z]|$)", re.I)}
UNG_VIEN = list(range(51001, 51061)) + list(range(52001, 52021)) + list(range(53001, 53021)) + list(range(57060, 57080))
for mau in ("VNM", "FPT", "HPG"):
    for url in (FINFO + "ratios/latest?where=code:%s&order=reportDate&size=500" % mau,
                FINFO + "ratios/latest?filter=itemCode:%s&where=code:%s&order=reportDate" % (",".join(map(str, UNG_VIEN)), mau)):
        try:
            DG_MAU += get(url, 30).get("data") or []
        except Exception as e:
            DG_LOI.append("ratios mau %s %r" % (mau, e))
    if DG_MAU:
        break
for x in DG_MAU:
    ten = " ".join(str(x.get(k) or "") for k in ("ratioCode", "itemName"))
    for k, rx in TIM.items():
        if k not in DG_MA and rx.search(ten) and isinstance(x.get("value"), (int, float)):
            DG_MA[k] = {"itemCode": x.get("itemCode"), "ratioCode": x.get("ratioCode"), "itemName": x.get("itemName")}
json.dump({"ma_chi_tieu_tim_duoc": DG_MA, "mau": [{k: x.get(k) for k in ("itemCode", "ratioCode", "itemName", "value", "reportDate")} for x in DG_MAU],
           "loi": DG_LOI}, open(os.path.join(DD, "chi_tieu_mau.json"), "w"), ensure_ascii=False)
DG = []
if DG_MA:
    ma_ct = ",".join(str(v["itemCode"]) for v in DG_MA.values())
    def dinh_gia(c):
        try:
            return get(FINFO + "ratios/latest?filter=itemCode:%s&where=code:%s&order=reportDate" % (ma_ct, c), 30).get("data") or []
        except Exception as e:
            DG_LOI.append("ratios %s %r" % (c, e))
            return []
    with ThreadPoolExecutor(6) as ex:
        for lst in ex.map(dinh_gia, sorted(hien_hose)):
            DG += lst
    nguoc = {str(v["itemCode"]): k for k, v in DG_MA.items()}
    gon = {}
    for x in DG:
        k = nguoc.get(str(x.get("itemCode")))
        if k and isinstance(x.get("value"), (int, float)):
            gon.setdefault(x["code"], {})[k] = x["value"]
            gon[x["code"]]["ngay_" + k] = x.get("reportDate")
    json.dump({"ma_chi_tieu": DG_MA, "ma": gon}, open(os.path.join(RAW, "dinh_gia.json"), "w"), ensure_ascii=False)
    ghi_day_du("dinh_gia.csv.gz", DG, cot_dau=("code", "itemCode"))
print("dinh gia: chi tieu tim duoc", DG_MA, "| ban ghi", len(DG), "| loi", len(DG_LOI), DG_LOI[:2])
print("so co phieu:", len(CP), "/", len(hien_hose))

# 5. VN-Index tung ngay tu 2000, lay theo tung nam (API gioi han so diem moi lan goi)
vni, VDD = {}, []
for ten, base in [("vndirect", "https://dchart-api.vndirect.com.vn/dchart/history?resolution=D&symbol=VNINDEX"),
                  ("ssi", "https://iboard-api.ssi.com.vn/statistics/charts/history?resolution=1D&symbol=VNINDEX")]:
    ngay = {}
    for y in range(2000, dt.date.today().year + 1):
        a, b = int(dt.datetime(y, 1, 1).timestamp()), int(dt.datetime(y + 1, 1, 1).timestamp())
        try:
            j = get(base + "&from=%d&to=%d" % (a, min(b, den)))
            j = j.get("data", j)
            mang = {k: v for k, v in j.items() if isinstance(v, list) and len(v) == len(j.get("t") or [])}
            for i, (t, c) in enumerate(zip(j.get("t") or [], j.get("c") or [])):
                d_ = dt.datetime.fromtimestamp(int(t) + 25200, dt.timezone.utc).strftime("%Y-%m-%d")
                ngay[d_] = float(c)
                VDD.append(dict(nguon=ten, date=d_, **{k: mang[k][i] for k in mang}))
        except Exception as e:
            LOI.append("vnindex %s %d %r" % (ten, y, e))
    vni[ten] = ngay
json.dump(vni, open(os.path.join(RAW, "vnindex_ngay.json"), "w"))
ghi_day_du("vnindex.csv.gz", VDD, cot_dau=("nguon", "date"))

json.dump({"tao_luc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "meta": {c: meta[c] for c in hose},
           "so_ma_hose": len(hose), "finfo_rong": [c for c in hose if not F[c]], "ssi_rong": [c for c in hose if not S[c]],
           "vnindex_so_ngay": {k: len(v) for k, v in vni.items()}, "khoa_stocks": KHOA_STOCKS,
           "co_phieu_nguon": {n: sum(1 for v in CP.values() if v["nguon"] == n) for n in {v["nguon"] for v in CP.values()}}, "co_phieu_so_ma_hose": len(hien_hose), "co_phieu_loi_mau": CP_LOI[:8], "co_phieu_so_loi": len(CP_LOI), "loi": LOI,
           "khoi_ngoai_so_ban_ghi": len(KN), "khoi_ngoai_loi_mau": KN_LOI[:5], "khoi_ngoai_so_loi": len(KN_LOI), "cot_gia_vndirect": COT_FINFO,
           "dinh_gia_chi_tieu": DG_MA, "dinh_gia_so_ban_ghi": len(DG), "dinh_gia_loi_mau": DG_LOI[:5]},
          open(os.path.join(RAW, "meta.json"), "w"), ensure_ascii=False)
print("loi:", len(LOI), LOI[:5])
