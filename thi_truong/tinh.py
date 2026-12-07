#!/usr/bin/env python3
"""Tinh du lieu thuc chien tu raw/ -> data/thi_truong.json. Chi dung phep tinh co ban: dem, ty le, trung binh, trung vi.

1. Pha thi truong
   - VN-Index (gia cuoi thang): pha xau bat dau khi gia giam 20% tu dinh, ket thuc khi hoi 20% tu day.
   - Do lan rong: B = ty le co phieu HOSE dang trong pha xau cua rieng no (cung quy tac 20%/20%, gia ngay).
     Thi truong vao pha xau khi B cuoi thang >= 60%, ra khi B <= 40%. Khong bi mot ma lon (VIC) chi phoi.
2. Thanh khoan: tong gia tri khop lenh HOSE moi phien; trung binh 20 phien so voi trung binh 250 phien.
3. Danh sach mua: moi ma HOSE: giam bao nhieu tu dinh 1 nam / 3 nam, co tuc tien mat binh quan nam / gia.
Chay: python3 thi_truong/tinh.py [thu_muc_raw]
"""
import json, sys, os, gzip, datetime as dt
import numpy as np, pandas as pd

RAW = sys.argv[1] if len(sys.argv) > 1 else "raw"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "data", "thi_truong.json")
r2 = lambda x, k=2: None if x is None or (isinstance(x, float) and not np.isfinite(x)) else round(float(x), k)

meta_tai = json.load(open(os.path.join(RAW, "meta.json")))
meta = meta_tai["meta"]
fi = pd.read_csv(os.path.join(RAW, "finfo.csv.gz"), parse_dates=["date"]).drop_duplicates(["code", "date"], keep="last")
ss = pd.read_csv(os.path.join(RAW, "ssi.csv.gz"), parse_dates=["date"]).drop_duplicates(["code", "date"], keep="last")
co_tuc = json.load(gzip.open(os.path.join(RAW, "co_tuc.json.gz"), "rt"))
NGAY_CUOI = fi.date.max()
months_between = lambda a, b: (b.year - a.year) * 12 + b.month - a.month


def zigzag(vals, d=0.2):
    """Trang thai tung diem (True = pha xau) va danh sach pha xau theo quy tac giam d tu dinh / hoi d tu day."""
    state = np.full(len(vals), np.nan)
    phases, bad, ref, ref_i, peak, peak_i = [], False, None, None, None, None
    for i, x in enumerate(vals):
        if x is None or not np.isfinite(x):
            if ref is not None:
                state[i] = bad
            continue
        if ref is None:
            ref, ref_i = x, i
        elif not bad:
            if x > ref:
                ref, ref_i = x, i
            if x <= (1 - d) * ref:
                bad, peak, peak_i, start = True, ref, ref_i, i
                ref, ref_i = x, i
        else:
            if x < ref:
                ref, ref_i = x, i
            if x >= (1 + d) * ref:
                phases.append(dict(dinh=peak_i, dinh_gia=peak, bat_dau=start, day=ref_i, day_gia=ref, ket_thuc=i))
                bad, ref, ref_i = False, x, i
        state[i] = bad
    hien_tai = None
    if bad:
        hien_tai = dict(dinh=peak_i, dinh_gia=peak, bat_dau=start, day=ref_i, day_gia=ref)
    else:
        hien_tai = dict(dinh=ref_i, dinh_gia=ref)
    return state, phases, bad, hien_tai


def thong_ke(do_dai, tuoi=None):
    s = sorted(do_dai)
    r = {"so_pha": len(s), "do_dai_thang": do_dai, "trung_vi": r2(np.median(s), 1) if s else None,
         "ngan_nhat": s[0] if s else None, "dai_nhat": s[-1] if s else None}
    if tuoi is not None:
        r["so_pha_dai_hon_hien_tai"] = sum(x > tuoi for x in s)
    return r


# ------------------------------------------------------------------ 1a. VN-Index theo thang
luu = json.load(open(os.path.join(HERE, "vnindex_thang_luu.json")))["thang"]
vni = dict(luu)
nguon_vni = "ban luu (DNSE truoc 2017-08, VNDirect tu 2017-08)"
doi_chieu = None
p = os.path.join(RAW, "vnindex_ngay.json")
if os.path.exists(p):
    nd = json.load(open(p))
    thang = {}
    for ten in ("vndirect", "ssi"):
        m = {}
        for d in sorted(nd.get(ten, {})):
            m[d[:7]] = nd[ten][d]
        thang[ten] = m
    chinh = "vndirect" if len(thang.get("vndirect", {})) >= 12 else "ssi"
    for k, v in thang.get(chinh, {}).items():
        if k >= "2017-08":
            vni[k] = round(v, 2)
    if thang.get(chinh):
        nguon_vni = "ban luu truoc 2017-08; %s tai moi ngay tu 2017-08" % chinh
    chung = sorted(set(thang.get("vndirect", {})) & set(thang.get("ssi", {})))
    if chung:
        lech = [abs(thang["ssi"][k] / thang["vndirect"][k] - 1) * 100 for k in chung]
        doi_chieu = {"so_thang_chung": len(chung), "lech_lon_nhat_%": r2(max(lech)), "so_thang_lech_tren_1%": sum(x > 1 for x in lech)}
thang_vni = sorted(vni)
gia_vni = [vni[k] for k in thang_vni]
_, ph, dang_xau, ht = zigzag(gia_vni)
idx_cuoi = len(gia_vni) - 1
pha_vni = [{"dinh": thang_vni[x["dinh"]], "bat_dau": thang_vni[x["bat_dau"]], "day": thang_vni[x["day"]], "ket_thuc": thang_vni[x["ket_thuc"]],
            "do_dai_thang": x["ket_thuc"] - x["bat_dau"], "tu_dinh_den_hoi_phuc_thang": x["ket_thuc"] - x["dinh"],
            "do_sau_%": r2((x["day_gia"] / x["dinh_gia"] - 1) * 100, 1), "dinh_gia": x["dinh_gia"], "day_gia": x["day_gia"]} for x in ph]
if dang_xau:
    tuoi = idx_cuoi - ht["bat_dau"]
    hien_vni = {"trang_thai": "xau", "bat_dau": thang_vni[ht["bat_dau"]], "dinh": thang_vni[ht["dinh"]], "dinh_gia": ht["dinh_gia"],
                "day_tam": thang_vni[ht["day"]], "day_gia": ht["day_gia"], "tuoi_thang": tuoi,
                "can_hoi_de_thoat": r2(ht["day_gia"] * 1.2, 0)}
else:
    tuoi = None
    hien_vni = {"trang_thai": "tot", "dinh": thang_vni[ht["dinh"]], "dinh_gia": ht["dinh_gia"],
                "cach_dinh_%": r2((gia_vni[-1] / ht["dinh_gia"] - 1) * 100, 1), "nguong_vao_pha_xau": r2(ht["dinh_gia"] * 0.8, 0)}
hien_vni.update(gia=gia_vni[-1], thang=thang_vni[-1])
res_vni = {"nguon": nguon_vni, "doi_chieu_vndirect_ssi": doi_chieu, "thang": thang_vni, "gia": gia_vni, "pha": pha_vni,
           "hien_tai": hien_vni, "thong_ke": thong_ke([x["do_dai_thang"] for x in pha_vni], tuoi)}

# ------------------------------------------------------------------ 1b. Do lan rong
dates = pd.DatetimeIndex(sorted(ss.date.unique()))
wide = lambda df, col: df.pivot(index="date", columns="code", values=col).reindex(dates)
P, V = wide(ss, "close"), wide(ss, "volume")
codes = P.columns
HO = wide(fi.assign(h=(fi.floor == "HOSE").astype(float)), "h").reindex(columns=codes).ffill(limit=130) == 1
dau = fi.sort_values("date").groupby("code").floor.first()
MEM = HO.copy()
for c in codes:  # truoc 2013 khong co san theo ngay: dung san o ban ghi dau tien (xap xi)
    MEM.loc[dates < "2013-01-01", c] = dau.get(c, meta.get(c, {}).get("floor")) == "HOSE"
Z = pd.DataFrame({c: zigzag(P[c].values)[0] for c in codes}, index=dates)
tuoi_ma = P.notna().cummax().cumsum()
co_khop = (P.notna() & (V > 0)).astype(float).rolling(126, min_periods=1).mean()
E = MEM & (tuoi_ma > 250) & (co_khop >= 0.6) & Z.notna()
N = E.sum(axis=1)
B = Z.where(E).sum(axis=1) / N.where(N > 0)
bm, nm = B.resample("ME").last(), N.resample("ME").last()
bat_dau = nm[nm >= 50].index[0]
bm, nm = bm[bat_dau:], nm[bat_dau:]
vni_m = pd.Series(gia_vni, index=pd.PeriodIndex(thang_vni, freq="M"))
pha_b, xau, s = [], False, None
for t, v in bm.items():
    if not xau and v >= 0.6:
        xau, s = True, t
    elif xau and v <= 0.4:
        xau = False
        a, b = vni_m.get(s.to_period("M")), vni_m.get(t.to_period("M"))
        pha_b.append({"bat_dau": s.strftime("%Y-%m"), "ket_thuc": t.strftime("%Y-%m"), "do_dai_thang": months_between(s, t),
                      "B_cao_nhat_%": r2(bm[s:t].max() * 100, 0), "vnindex_trong_pha_%": r2((b / a - 1) * 100, 1) if a and b else None})
if xau:
    tuoi_b = months_between(s, bm.index[-1])
    hien_b = {"trang_thai": "xau", "bat_dau": s.strftime("%Y-%m"), "tuoi_thang": tuoi_b, "B_cao_nhat_%": r2(bm[s:].max() * 100, 0)}
else:
    tuoi_b = None
    hien_b = {"trang_thai": "tot"}
hien_b.update({"B_%": r2(B.iloc[-1] * 100, 1), "ngay": str(dates[-1].date()), "so_ma": int(N.iloc[-1])})
res_b = {"thang": [t.strftime("%Y-%m") for t in bm.index], "B_%": [r2(x * 100, 1) for x in bm.values], "so_ma": [int(x) for x in nm.values],
         "pha": pha_b, "hien_tai": hien_b, "thong_ke": thong_ke([x["do_dai_thang"] for x in pha_b], tuoi_b),
         "nguong": "vao pha xau khi B cuoi thang >= 60%, ra khi <= 40%"}

# ------------------------------------------------------------------ 2. Thanh khoan HOSE
h = fi[fi.floor == "HOSE"].groupby("date").agg(gia_tri=("nmvalue", "sum"), n=("code", "count"))
h = h[h.n >= 50].gia_tri / 1e9  # ty dong / phien
tk20, tk250 = h.iloc[-20:].mean(), h.iloc[-250:].mean()
ty_le = tk20 / tk250
hm = h.resample("ME").mean()
ty_le_thang = (h.rolling(20).mean() / h.rolling(250).mean()).resample("ME").last()
res_tk = {"thang": [t.strftime("%Y-%m") for t in hm.index], "tb_phien_ty": [r2(x, 0) for x in hm.values],
          "ty_le_20_250": [r2(x) for x in ty_le_thang.values],
          "tb20_ty": r2(tk20, 0), "tb250_ty": r2(tk250, 0), "ty_le": r2(ty_le), "phien_cuoi": str(h.index[-1].date()),
          "phien_cuoi_ty": r2(h.iloc[-1], 0),
          "danh_gia": "soi dong" if ty_le >= 1.2 else "tram lang" if ty_le <= 0.8 else "binh thuong",
          "quy_uoc": "soi dong: TB 20 phien >= 1,2 lan TB 250 phien; tram lang: <= 0,8 lan",
          "nguon": "Tong gia tri khop lenh cac ma HOSE (VNDirect finfo, nmValue), khong gom thoa thuan"}

# ------------------------------------------------------------------ 3. Danh sach mua
ct = pd.DataFrame([x for x in co_tuc if x.get("dividend") and x.get("effectiveDate")])
ct["date"] = pd.to_datetime(ct.effectiveDate)
ct = ct.drop_duplicates(["code", "date", "dividend"])
ct = ct[ct.date <= NGAY_CUOI]
CT = {c: g.sort_values("date") for c, g in ct.groupby("code")}
ds = []
for c, g in fi.groupby("code"):
    g = g.sort_values("date").dropna(subset=["close", "adclose"])
    if g.empty or g.floor.iloc[-1] != "HOSE" or (NGAY_CUOI - g.date.iloc[-1]).days > 10:
        continue
    C, A, D = g.close.values, g.adclose.values, g.date.values
    f = A / C  # he so dieu chinh: gom ca co tuc tien mat va co phieu thuong / tach
    a1, a3 = A[-250:], A[-750:]
    i3 = len(A) - len(a3) + int(np.argmax(a3))
    tt20 = g.nmvalue.values[-20:].mean() / 1e9
    st, _, xau_ma, ht_ma = zigzag(A)
    # Co tuc: quy ve so co phieu hien tai bang he so chi do co tuc co phieu / tach (bo phan do co tuc tien)
    co_tuc_nam, co_tuc_12t, so_nam, dot = 0.0, 0.0, 0, 0
    if c in CT:
        ev = []
        for _, e in CT[c].iterrows():
            k = np.searchsorted(D, np.datetime64(e.date))  # phien GDKHQ; phien truoc do la k-1
            if k <= 0:
                continue
            truoc = C[k - 1]
            ev.append((e.date, float(e.dividend), k - 1, (truoc - e.dividend / 1000) / truoc if truoc > e.dividend / 1000 else 1.0))
        tu = NGAY_CUOI - pd.Timedelta(days=3 * 365)
        nam_ls = max(1.0, min(3.0, (NGAY_CUOI - g.date.iloc[0]).days / 365))
        tu = max(tu, NGAY_CUOI - pd.Timedelta(days=int(nam_ls * 365)))
        nam_tra = set()
        for ngay, dps, kt, _ in ev:
            if ngay <= tu:
                continue
            tien_sau = np.prod([x[3] for x in ev if x[0] > ngay]) if any(x[0] > ngay for x in ev) else 1.0
            he_so_cp = f[kt] / tien_sau
            co_tuc_nam += dps * min(1.0, he_so_cp)
            if ngay > NGAY_CUOI - pd.Timedelta(days=365):
                co_tuc_12t += dps * min(1.0, he_so_cp)
            nam_tra.add(ngay.year)
            dot += 1
        co_tuc_nam /= nam_ls
        so_nam = len(nam_tra)
    gia = float(C[-1])
    ds.append({"ma": c, "ten": (meta.get(c) or {}).get("companyName"), "gia": gia,
               "giam_1n_%": r2((A[-1] / a1.max() - 1) * 100, 1), "giam_3n_%": r2((A[-1] / a3.max() - 1) * 100, 1),
               "dinh_3n": str(pd.Timestamp(D[i3]).date())[:7],
               "co_tuc_nam_d": r2(co_tuc_nam, 0), "ty_suat_%": r2(co_tuc_nam / (gia * 1000) * 100, 2), "so_nam_tra": so_nam, "so_dot": dot,
               "co_tuc_12t_d": r2(co_tuc_12t, 0), "ty_suat_12t_%": r2(co_tuc_12t / (gia * 1000) * 100, 2),
               "tt20_ty": r2(tt20, 1), "pha_rieng": "xau" if xau_ma else "tot"})
res_ds = {"so_ma": len(ds), "ngay": str(NGAY_CUOI.date()), "ma": ds,
          "cach_tinh": ("Giam tu dinh = gia dieu chinh hien tai / gia dieu chinh cao nhat 250 hoac 750 phien gan nhat - 1. "
                        "Co tuc nam = tong co tuc tien mat co ngay GDKHQ trong 3 nam gan nhat (ma moi niem yet: so nam that, it nhat 1) chia so nam, "
                        "quy ve so co phieu hien tai neu co co tuc co phieu hoac tach. Ty suat = co tuc nam / gia hien tai. "
                        "Nguon: VNDirect finfo (gia, su kien co tuc); du lieu co tuc day du tu 2022."),
          "chua_co": "PB, PE: chua co nguon cong khai on dinh, chua dua vao."}

out = {"cap_nhat": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "ngay_du_lieu": str(NGAY_CUOI.date()),
       "tai_luc": meta_tai.get("tao_luc"), "loi_tai": meta_tai.get("loi", [])[:20], "so_loi_tai": len(meta_tai.get("loi", [])),
       "pha": {"vnindex": res_vni, "do_lan_rong": res_b}, "thanh_khoan": res_tk, "danh_sach": res_ds}
os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump(out, open(OUT, "w"), ensure_ascii=False, separators=(",", ":"))
print("VN-Index:", hien_vni, "| do lan rong:", hien_b, "| thanh khoan:", res_tk["tb20_ty"], res_tk["tb250_ty"], res_tk["danh_gia"], "| so ma:", len(ds))
