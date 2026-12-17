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
vni_ngay = {}
if os.path.exists(p):
    nd = json.load(open(p))
    vni_ngay = {**nd.get("ssi", {}), **nd.get("vndirect", {})}  # uu tien VNDirect, SSI bu cho ngay thieu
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
    dd_ls = (A / pd.Series(A).rolling(250, min_periods=60).max().values - 1)[60:]
    dd_now = A[-1] / a1.max() - 1
    sau_hon = float(np.mean(dd_ls > dd_now + 1e-9)) if len(dd_ls) > 250 else None  # ty le ngay trong lich su ma nong hon hien tai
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
               "tt20_ty": r2(tt20, 1), "sau_hon_ls_%": r2(sau_hon * 100, 0) if sau_hon is not None else None, "pha_rieng": "xau" if xau_ma else "tot"})
res_ds = {"so_ma": len(ds), "ngay": str(NGAY_CUOI.date()), "ma": ds,
          "cach_tinh": ("Giam tu dinh = gia dieu chinh hien tai / gia dieu chinh cao nhat 250 hoac 750 phien gan nhat - 1. "
                        "Co tuc nam = tong co tuc tien mat co ngay GDKHQ trong 3 nam gan nhat (ma moi niem yet: so nam that, it nhat 1) chia so nam, "
                        "quy ve so co phieu hien tai neu co co tuc co phieu hoac tach. Ty suat = co tuc nam / gia hien tai. "
                        "Nguon: VNDirect finfo (gia, su kien co tuc); du lieu co tuc day du tu 2022."),
          "chua_co": "PB, PE: chua co nguon cong khai on dinh, chua dua vao."}

# ------------------------------------------------------------------ 4. Chuoi ngay va hieu chinh theo lich su thi truong
d0 = bm.index[0] - pd.offsets.MonthBegin(1)
R = P.pct_change(fill_method=None).where(E & E.shift(1, fill_value=False)).clip(-0.3, 0.3)
ew_ngay = (1 + R.mean(axis=1).fillna(0))[dates >= d0].cumprod() * 100  # can bang lai moi ngay (chi de so sanh: phong dai loi suat ma nho bien dong manh)
# Chi so dong trong so CAN BANG LAI MOI THANG: dau thang chia deu von cho cac ma du dieu kien, giu nguyen den cuoi thang
per = dates.to_period("M")
Gm = np.exp(np.log1p(R.fillna(0)).groupby(per).cumsum())           # gia tri tuong doi cua tung ma tu dau thang
Sm = E.groupby(per).last().shift(1, fill_value=False)             # ma du dieu kien o phien cuoi thang truoc
S_ = pd.DataFrame(Sm.reindex(per).values, index=dates, columns=E.columns).astype(bool)
V_ = Gm.where(S_).mean(axis=1)
cuoi = V_.groupby(per).last().fillna(1.0)
truoc = cuoi.cumprod().shift(1, fill_value=1.0)
L_ = V_.fillna(1.0) * truoc.reindex(per).values
ew = (L_ / L_[dates >= d0].iloc[0] * 100)[dates >= d0]           # chi so dong trong so: moi ma nhu nhau
# Chi so DAU TU DUOC: dau moi thang chia deu tien cho 100 ma HOSE du dieu kien co gia tri giao dich binh quan 60 phien lon nhat,
# giu den cuoi thang; tru phi 0,2% tren moi dong tien mua/ban (0,15% moi giao dich + thue ban 0,1%, chia deu hai chieu).
# Day la nen kiem chung cho moi bang "lich su noi gi", mo phong va cham diem nhan dinh (sat voi danh muc that hon chi so dong trong so).
TOP_DT, PHI = 100, 0.002
fv = fi.pivot(index="date", columns="code", values="nmvalue").reindex(index=dates, columns=P.columns)
GT = fv.where(fv.notna(), V * P * 1000)                           # gia tri giao dich (dong): khop lenh that tu 2012, truoc do = KL x gia
TB60 = GT.rolling(60, min_periods=40).mean()
cuoi_thang_phien = dates.to_series().groupby(per).max()
lv_dt = pd.Series(np.nan, index=dates)
Ldt, w_cu, so_ma_dt, vong_quay = 100.0, None, [], []
for k in range(1, len(cuoi_thang_phien)):
    t0, m = cuoi_thang_phien.iloc[k - 1], cuoi_thang_phien.index[k]
    if t0 < d0 - pd.Timedelta(days=40):
        continue
    ung = TB60.loc[t0].where(E.loc[t0]).dropna()
    S = ung.nlargest(TOP_DT).index
    ngay_m = dates[per == m]
    if len(S) < 20:
        lv_dt.loc[ngay_m] = Ldt
        continue
    w = pd.Series(1.0 / len(S), index=S)
    tv = 1.0 if w_cu is None else float((w.reindex(w.index.union(w_cu.index)).fillna(0) - w_cu.reindex(w.index.union(w_cu.index)).fillna(0)).abs().sum())
    Ldt *= 1 - PHI * tv
    G = Gm.loc[ngay_m, S]
    Vd = (G * w).sum(axis=1)
    lv_dt.loc[ngay_m] = Ldt * Vd
    Ldt *= Vd.iloc[-1]
    w_cu = G.iloc[-1] * w / Vd.iloc[-1]
    so_ma_dt.append(len(S)); vong_quay.append(tv)
dtu = lv_dt[dates >= d0].ffill()
dtu = dtu / dtu.dropna().iloc[0] * 100
NEN = dtu  # nen kiem chung
# Do lan rong theo trong so thanh khoan (de so sanh voi ban dem deu): ma giao dich nhieu co tieng noi lon hon
Wtk = TB60.where(E)
Btk = (Z.where(E) * Wtk).sum(axis=1) / Wtk.sum(axis=1).where(Wtk.sum(axis=1) > 0)
btk_m = Btk.resample("ME").last()[bat_dau:]
pha_btk, xau_, s_ = [], False, None
for t, v in btk_m.items():
    if not xau_ and v >= 0.6:
        xau_, s_ = True, t
    elif xau_ and v <= 0.4:
        xau_ = False
        pha_btk.append({"bat_dau": s_.strftime("%Y-%m"), "ket_thuc": t.strftime("%Y-%m"), "do_dai_thang": months_between(s_, t)})
res_b["theo_thanh_khoan"] = {"thang": [t.strftime("%Y-%m") for t in btk_m.index], "B_%": [r2(x * 100, 1) for x in btk_m.values], "pha": pha_btk,
                             "hien_tai": ({"trang_thai": "xau", "bat_dau": s_.strftime("%Y-%m"), "tuoi_thang": months_between(s_, btk_m.index[-1])} if xau_ else {"trang_thai": "tot"})
                                         | {"B_%": r2(Btk.iloc[-1] * 100, 1)},
                             "thong_ke": thong_ke([x["do_dai_thang"] for x in pha_btk], months_between(s_, btk_m.index[-1]) if xau_ else None),
                             "cach_tinh": "trong so = gia tri giao dich binh quan 60 phien; cung nguong 60/40 de so sanh, KHONG dung trong quy tac nhan dinh"}
ngay = dates[dates >= d0]
tkr = (h.rolling(20).mean() / h.rolling(250).mean()).dropna()
vs = pd.Series({pd.Timestamp(k): v for k, v in vni_ngay.items()}).sort_index() if vni_ngay else pd.Series(dtype=float)
al = lambda ser, k=1: [r2(x, k) for x in ser.reindex(ngay).values]
res_ngay = {"d": [t.strftime("%Y-%m-%d") for t in ngay], "B_%": al(B * 100), "Btk_%": al(Btk * 100), "ew": al(ew), "dt": al(dtu), "vni": al(vs, 2) if len(vs) else None,
            "tk_ty": al(h, 0), "tk_tl": al(tkr, 2)}

pv = lambda ser, x: r2(float((ser < x).mean() * 100), 0)
Bd = B[B.index >= bat_dau].dropna()
q20, q80 = tkr.quantile(0.2), tkr.quantile(0.8)
tl_now = tkr.iloc[-1]
res_tk["nguong_lich_su"] = {"p20": r2(q20), "p50": r2(tkr.median()), "p80": r2(q80), "phan_vi_hien_tai": pv(tkr, tl_now),
                            "ty_le_thoi_gian_tren_1_2_%": r2((tkr >= 1.2).mean() * 100, 0), "ty_le_thoi_gian_duoi_0_8_%": r2((tkr <= 0.8).mean() * 100, 0),
                            "tu": str(tkr.index[0].date())}
res_tk["danh_gia"] = "soi dong" if tl_now >= q80 else "tram lang" if tl_now <= q20 else "binh thuong"
res_tk["quy_uoc"] = "theo lich su: soi dong khi ty le 20/250 phien thuoc 20% cao nhat tung co, tram lang khi thuoc 20% thap nhat"
res_b["phan_bo"] = {"p20": r2(Bd.quantile(.2) * 100, 0), "p50": r2(Bd.median() * 100, 0), "p80": r2(Bd.quantile(.8) * 100, 0),
                    "phan_vi_hien_tai": pv(Bd, B.iloc[-1]), "ty_le_thoi_gian_tren_60_%": r2((Bd >= .6).mean() * 100, 0),
                    "ty_le_thoi_gian_duoi_40_%": r2((Bd <= .4).mean() * 100, 0)}

# Lich su noi gi: loi suat 6 / 12 thang sau cua CHI SO DAU TU DUOC, nhom theo trang thai cuoi thang.
# Kem so DOT doc lap (chuoi cac thang lien nhau cung nhom) va khoang tin cay 90% bang cach lay mau lai THEO DOT.
rng_kt = np.random.default_rng(11)
ewm = NEN.resample("ME").last()
f12 = (ewm.shift(-12) / ewm - 1) * 100
f6 = (ewm.shift(-6) / ewm - 1) * 100
def cac_dot(mask_arr):
    idx = np.where(np.asarray(mask_arr, bool))[0]
    return np.split(idx, np.where(np.diff(idx) > 1)[0] + 1) if len(idx) else []
def kt90(nhom_gia_tri, B=2000):
    """Khoang 90% cua trung vi khi lay mau lai cac nhom (dot / thang) co hoan lai."""
    g = [v for v in nhom_gia_tri if len(v)]
    if len(g) < 2:
        return None
    k = len(g)
    tv = [np.median(np.concatenate([g[j] for j in rng_kt.integers(0, k, k)])) for _ in range(B)]
    return [r2(np.percentile(tv, 5), 1), r2(np.percentile(tv, 95), 1)]
def nhom(mask, nhan):
    mask = pd.Series(mask, index=ewm.index).fillna(False).astype(bool)
    a, b = f12[mask].dropna(), f6[mask].dropna()
    dot = cac_dot(mask.values)
    v12 = [f12.values[d][~np.isnan(f12.values[d])] for d in dot]
    khoi = [f12.values[k][~np.isnan(f12.values[k])] for d in dot for k in np.array_split(d, max(1, len(d) // 12))]  # dot dai: chia khoi 12 thang
    return {"nhan": nhan, "so_thang": int(len(a)), "so_dot": int(sum(1 for v in v12 if len(v))),
            "trung_vi_12t_%": r2(a.median(), 1) if len(a) else None, "kt90_12t": kt90(khoi),
            "ty_le_duong_12t_%": r2((a > 0).mean() * 100, 0) if len(a) else None, "trung_vi_6t_%": r2(b.median(), 1) if len(b) else None}
Bm = B.resample("ME").last().reindex(ewm.index)
Tm = tkr.resample("ME").last().reindex(ewm.index)
trong_pha = pd.Series(False, index=ewm.index)
for p_ in pha_b + ([{"bat_dau": hien_b["bat_dau"], "ket_thuc": "2100-01"}] if hien_b["trang_thai"] == "xau" else []):
    trong_pha |= (ewm.index.strftime("%Y-%m") >= p_["bat_dau"]) & (ewm.index.strftime("%Y-%m") < p_["ket_thuc"])
bang_chung = {
    "tat_ca": [nhom(ewm.notna(), "Mọi tháng")],
    "do_lan_rong": [nhom((Bm >= lo) & (Bm < hi), "%d–%d%% cổ phiếu ở pha xấu" % (lo * 100, hi * 100)) for lo, hi in ((0, .2), (.2, .4), (.4, .6), (.6, .8), (.8, 1.01))],
    "pha": [nhom(trong_pha, "Trong pha xấu (độ lan rộng)"), nhom(~trong_pha, "Ngoài pha xấu")],
    "thanh_khoan": [nhom(Tm <= q20, "Trầm lắng (20% thấp nhất)"), nhom((Tm > q20) & (Tm < q80), "Bình thường"), nhom(Tm >= q80, "Sôi động (20% cao nhất)")],
    "ket_hop": [nhom(trong_pha & (Tm <= q20), "Pha xấu + thanh khoản trầm lắng"), nhom(trong_pha & (Tm > q20), "Pha xấu + thanh khoản không trầm lắng")],
}
# Tieu chi giam tu dinh cua tung ma: loi suat 12 thang sau cua chinh ma do, CHI ma du thanh khoan (>= 1 ty dong/phien binh quan 20 phien)
# va TRU phi mua + ban 0,4%. Khoang tin cay lay mau lai THEO THANG MUA (cac ma cung thang chiu chung mot thi truong).
PHI_KHU_HOI = 0.4
Pm = P.resample("ME").last()
DDm = (P / P.rolling(250, min_periods=200).max() - 1).resample("ME").last()
Em = E.resample("ME").last()
TKm = (GT.rolling(20, min_periods=15).mean().resample("ME").last() >= 1e9)
F12 = (Pm.shift(-12) / Pm - 1) * 100 - PHI_KHU_HOI
F12 = F12.where(Em & DDm.notna() & TKm)
def tom_theo_thang(Fm, mask_df, nhan):
    X = Fm.where(mask_df)
    theo_thang = [r.dropna().values for _, r in X.iterrows()]
    a = np.concatenate([v for v in theo_thang if len(v)]) if any(len(v) for v in theo_thang) else np.array([])
    return {"nhan": nhan, "so_quan_sat": int(len(a)), "so_thang_mua": int(sum(1 for v in theo_thang if len(v))),
            "trung_vi_12t_%": r2(np.median(a), 1) if len(a) else None, "kt90_12t": kt90(theo_thang),
            "ty_le_duong_12t_%": r2((a > 0).mean() * 100, 0) if len(a) else None}
def nhom_ma(mask, nhan):
    return tom_theo_thang(F12, mask, nhan)
tp = pd.DataFrame({c: trong_pha.reindex(Pm.index).fillna(False).values for c in Pm.columns}, index=Pm.index)
bang_chung["giam_tu_dinh"] = [nhom_ma(DDm > -0.2, "Cách đỉnh 1 năm dưới 20%"), nhom_ma((DDm <= -0.2) & (DDm > -0.4), "Giảm 20–40%"),
                              nhom_ma((DDm <= -0.4) & (DDm > -0.6), "Giảm 40–60%"), nhom_ma(DDm <= -0.6, "Giảm trên 60%"),
                              nhom_ma((DDm <= -0.2) & tp, "Giảm ≥20% và thị trường trong pha xấu"),
                              nhom_ma((DDm <= -0.2) & ~tp, "Giảm ≥20% và thị trường ngoài pha xấu")]
# Tieu chi day du cua ban: giam >= 20% VA co tuc 12 thang / gia >= nguong (du lieu co tuc tu 2022 nen chi kiem duoc 2023 tro di)
fc = fi.pivot(index="date", columns="code", values="close")
fa = fi.pivot(index="date", columns="code", values="adclose")
fvv = fi.pivot(index="date", columns="code", values="nmvalue")
Cm, Am = fc.resample("ME").last(), fa.resample("ME").last()
DDa = (fa / fa.rolling(250, min_periods=200).max() - 1).resample("ME").last()
FA = (Am.shift(-12) / Am - 1) * 100 - PHI_KHU_HOI
TKa = (fvv.rolling(20, min_periods=15).mean().resample("ME").last() >= 1e9).reindex(index=Cm.index, columns=Cm.columns).fillna(False)
ctm = ct.assign(m=ct.date.dt.to_period("M")).groupby(["code", "m"]).dividend.sum().unstack(0).reindex(columns=Cm.columns)
ctm = ctm.reindex(pd.period_range("2021-01", Cm.index[-1].to_period("M"), freq="M")).fillna(0)
ttm = ctm.rolling(12).sum()
ttm.index = ttm.index.to_timestamp("M")
TS = ttm.reindex(Cm.index) / (Cm * 1000) * 100
HOm = fi.assign(h=fi.floor == "HOSE").pivot(index="date", columns="code", values="h").resample("ME").last() == True
ok = (Cm.index >= "2023-01-01")[:, None] & HOm.reindex(Cm.index).fillna(False).values & DDa.notna().values & TS.notna().values & TKa.values
def nhom_ct(mask, nhan):
    return tom_theo_thang(FA, pd.DataFrame(mask & ok, index=Cm.index, columns=Cm.columns), nhan)
dd20, y5 = (DDa <= -0.2).values, (TS >= 5).values
bang_chung["tieu_chi_mua"] = [nhom_ct(np.ones_like(dd20), "Mọi mã HOSE đủ thanh khoản"), nhom_ct(dd20 & ~y5, "Giảm ≥20%, cổ tức <5%"),
                              nhom_ct(~dd20 & y5, "Chưa giảm 20%, cổ tức ≥5%"), nhom_ct(dd20 & y5, "Giảm ≥20% và cổ tức ≥5% (tiêu chí của bạn)")]
bang_chung["tieu_chi_mua_giai_doan"] = "tháng mua 01/2023–%s, lợi suất 12 tháng sau" % (FA.dropna(how="all").index[-1].strftime("%m/%Y"))
bang_chung["ghi_chu"] = ("Nền kiểm chứng là chỉ số đầu tư được: 100 mã HOSE thanh khoản nhất, chia đều tiền đầu mỗi tháng, đã trừ phí 0,2% mỗi chiều giao dịch. "
                         "Với từng mã: chỉ tính mã có thanh khoản ≥ 1 tỷ đồng/phiên lúc mua và đã trừ 0,4% phí mua + bán. "
                         "Khoảng tin cậy 90% có được bằng cách lấy mẫu lại theo đợt (hoặc theo tháng mua với từng mã) 2.000 lần. "
                         "Các tháng chồng lấn nhau nên số đợt mới là số lần độc lập gần đúng. Mã bị hủy niêm yết giữa chừng không có lợi suất 12 tháng nên bị bỏ.")
bang_chung["nen"] = {"ten": "chỉ số đầu tư được", "so_ma": TOP_DT, "phi_moi_chieu_%": PHI * 100, "vong_quay_thang_tb_%": r2(np.mean(vong_quay) * 100 / 2, 1) if vong_quay else None,
                     "tang_12t_%": r2((dtu.iloc[-1] / dtu.iloc[-251] - 1) * 100, 1), "tang_tu_dau_%": r2((dtu.iloc[-1] / 100 - 1) * 100, 0),
                     "ew_tang_tu_dau_%": r2((ew.iloc[-1] / 100 - 1) * 100, 0)}

# ------------------------------------------------------------------ 5. Chi so von hoa dung lai va ban bo cac ma lam meo
res_meo = None
pcp = os.path.join(RAW, "co_phieu.json")
CPd = json.load(open(pcp)) if os.path.exists(pcp) else {}
D13 = pd.Timestamp("2013-01-01")  # truoc 2013 khong co san theo ngay va thieu ma da huy: chi so dung lai lech (tuong quan thang 0,92) nen khong dung
if len(CPd) >= 100:
    sh = pd.Series({c: v["cp"] for c, v in CPd.items()}).reindex(P.columns)
    cap = (P * sh).where(E)                          # von hoa xap xi = so cp hien tai x gia dieu chinh
    W_ = cap.shift(1).div(cap.shift(1).sum(axis=1), axis=0).fillna(0)  # ty trong dau phien
    C_ = W_ * R.fillna(0)                            # dong gop tung ma vao loi suat chi so moi phien
    Rc = C_.sum(axis=1)
    idx_cap = (1 + Rc[dates >= D13]).cumprod() * 100
    # Doi chieu voi VN-Index that (loi suat thang)
    cm = idx_cap.resample("ME").last(); cm.index = cm.index.to_period("M")
    vm = vni_m.reindex(cm.index)
    a, b = cm.pct_change() * 100, vm.pct_change() * 100
    ok_ = a.notna() & b.notna()
    lech = (a - b)[ok_]
    khop = {"tu": "2013", "so_thang": int(ok_.sum()), "tuong_quan": r2(np.corrcoef(a[ok_], b[ok_])[0, 1], 3),
            "lech_tuyet_doi_trung_vi_diem": r2(lech.abs().median(), 2), "lech_tren_2_diem_%": r2((lech.abs() > 2).mean() * 100, 0)}
    if len(vs):
        rd = Rc.reindex(vs.index).dropna(); vd = vs.pct_change().reindex(rd.index)
        k_ = vd.notna() & (rd.index >= "2017-08-01")
        khop["tuong_quan_ngay_tu_2017"] = r2(np.corrcoef(rd[k_], vd[k_])[0, 1], 3)
    khop["dat"] = bool(khop["tuong_quan"] is not None and khop["tuong_quan"] >= 0.97 and khop["lech_tuyet_doi_trung_vi_diem"] <= 1.0)
    t1 = vm.dropna().index.intersection(cm.dropna().index)[-1]  # thang cuoi co ca hai
    khop["den_thang"] = str(t1)
    for y in (1, 3, 5):
        t0 = t1 - 12 * y
        if t0 in vm.index and pd.notna(vm.get(t0)) and pd.notna(cm.get(t0)):
            khop["tang_%d_nam" % y] = {"dung_lai_%": r2((cm[t1] / cm[t0] - 1) * 100, 1), "vnindex_%": r2((vm[t1] / vm[t0] - 1) * 100, 1)}
    # 5 ma dong gop lon nhat (tri tuyet doi) vao bien dong 250 phien gan nhat
    dg = C_.iloc[-250:].sum() * 100
    tt = W_.iloc[-1] * 100
    X = list(dg.abs().sort_values(ascending=False).index[:5])
    ten = lambda c: (meta.get(c) or {}).get("companyName")
    bang = [{"ma": c, "ten": ten(c), "ty_trong_%": r2(tt[c], 2), "dong_gop_12t_diem": r2(dg[c], 2), "tang_12t_%": r2(((1 + R[c].iloc[-250:].fillna(0)).prod() - 1) * 100, 1)}
            for c in dg.abs().sort_values(ascending=False).index[:15]]
    Rx = (Rc - C_[X].sum(axis=1)) / (1 - W_[X].sum(axis=1))
    idx_bo = (1 + Rx[dates >= D13]).cumprod() * 100
    res_ngay["cap"] = al(idx_cap, 2); res_ngay["bo"] = al(idx_bo, 2)
    # Du lieu thang cho top 30 de nguoi dung tu chon ma bo (mua giu trong thang nen cong thuc chinh xac)
    last = dates.to_series().groupby(dates.to_period("M")).max()
    last = last[last >= D13 - pd.Timedelta(days=40)]
    capL, PL = cap.reindex(last.values), P.reindex(last.values)
    wm = capL.div(capL.sum(axis=1), axis=0).shift(1)
    rm = (PL / PL.shift(1) - 1).where(capL.shift(1).notna()).fillna(0)
    tong = (wm * rm).sum(axis=1)
    top = list(dict.fromkeys(X + list(tt.sort_values(ascending=False).index[:30])))
    thang_m = [t.strftime("%Y-%m") for t in last.index]
    ma_m = {c: [[r2(w * 100, 3), r2(r * 100, 2)] for w, r in zip(wm[c].fillna(0).values, rm[c].values)] for c in top}
    # Trang thai pha cua chi so bo ma (thang, quy tac 20/20)
    bm_ = idx_bo.resample("ME").last()
    _, ph_bo, xau_bo, ht_bo = zigzag(list(bm_.values))
    th_bo = [t.strftime("%Y-%m") for t in bm_.index]
    hien_bo = {"trang_thai": "xau" if xau_bo else "tot", "cach_dinh_%": r2((bm_.iloc[-1] / ht_bo["dinh_gia"] - 1) * 100, 1), "dinh": th_bo[ht_bo["dinh"]]}
    if xau_bo:
        hien_bo.update(bat_dau=th_bo[ht_bo["bat_dau"]], tuoi_thang=len(th_bo) - 1 - ht_bo["bat_dau"])
    r12 = lambda ser: r2((ser.iloc[-1] / ser.iloc[-251] - 1) * 100, 1)
    nguon_cp = {}
    for v in CPd.values():
        nguon_cp[v["nguon"]] = nguon_cp.get(v["nguon"], 0) + 1
    res_meo = {"ma_bo": X, "bang": bang, "khop": khop, "nguon_co_phieu": nguon_cp, "so_ma_co_cp": len(CPd),
               "tang_12t_%": {"dung_lai": r12(idx_cap), "bo_ma": r12(idx_bo), "dong_trong_so": r12(ew)},
               "hien_tai_bo": hien_bo, "pha_bo": [{"bat_dau": th_bo[x["bat_dau"]], "ket_thuc": th_bo[x["ket_thuc"]], "do_dai_thang": x["ket_thuc"] - x["bat_dau"]} for x in ph_bo],
               "thang": {"t": thang_m, "tong": [r2(x * 100, 3) for x in tong.values], "ma": ma_m, "ten": {c: ten(c) for c in top}}}

# ------------------------------------------------------------------ 6. Mo phong Monte Carlo co dieu kien
# Ghep 2 doan 6 thang CO THAT cua chi so dong trong so. Moi doan bat dau tu mot thang trong lich su co cung trang thai voi diem noi.
# Trang thai = (trong/ngoai pha xau theo do lan rong, do sau: chi so cach dinh 12 thang > -10%, -10..-25%, < -25%).
# Bien the nay duoc chon vi sai so ngoai mau thap nhat trong 4 bien the (bang so sanh duoc tinh lai moi ngay).
# Khong gia dinh phan phoi nao. Neu qua it thoi diem khop (< 12) thi bo bot dieu kien tu cuoi.
rng = np.random.default_rng(2026)
mr = ewm.pct_change().values
lvm = ewm.values
M = len(mr)
pha_a = trong_pha.values.astype(int)
Tv = Tm.values
tl_a = np.full(M, -1)                                # thanh khoan tram lang (nguong tinh chi voi du lieu den thoi diem do); -1 = chua biet
for i in range(M):
    past = Tv[:i + 1][~np.isnan(Tv[:i + 1])]
    if len(past) >= 24 and not np.isnan(Tv[i]):
        tl_a[i] = int(Tv[i] <= np.quantile(past, 0.2))
dd_a = np.array([lvm[i] / np.nanmax(lvm[max(0, i - 12):i + 1]) - 1 for i in range(M)])
ds_a = np.where(dd_a > -0.10, 0, np.where(dd_a > -0.25, 1, 2))
BL, NMIN = 6, 12

def mo_phong(han, state, n):
    def pool(st):
        s_ = np.arange(1, han - BL + 1)
        for k in range(len(st), -1, -1):
            m_ = np.ones(len(s_), bool)
            for j in range(k):
                m_ &= state[j][s_] == st[j]
            if m_.sum() >= NMIN:
                return s_[m_], k
        return s_, 0
    p0, k0 = pool(tuple(sv[han] for sv in state))
    st = rng.choice(p0, n)
    seg1 = np.array([mr[x + 1:x + 1 + BL] for x in st])
    end = st + BL
    keys = np.array([tuple(sv[e] for sv in state) for e in end]) if state else np.zeros((n, 0), int)
    seg2 = np.empty_like(seg1)
    for kk in set(map(tuple, keys)):
        m_ = np.all(keys == np.array(kk), axis=1) if state else np.ones(n, bool)
        p2, _ = pool(kk)
        seg2[m_] = np.array([mr[x + 1:x + 1 + BL] for x in rng.choice(p2, m_.sum())])
    mo_phong.p0 = p0
    return np.cumprod(1 + np.hstack([seg1, seg2]), axis=1), k0, len(p0)

Q = np.array([.1, .25, .5, .75, .9])
def danh_gia(state, n=800):
    L_, C_, W_ = {6: [], 12: []}, {6: [], 12: []}, {6: [], 12: []}
    for t in range(60, M - 12):
        l_, _, _ = mo_phong(t, state, n)
        for h in (6, 12):
            y = np.log(lvm[t + h] / lvm[t]); qs = np.log(np.quantile(l_[:, h - 1], Q))
            L_[h].append(np.mean(np.maximum(Q * (y - qs), (Q - 1) * (y - qs))))
            C_[h].append((qs[0] <= y <= qs[4])); W_[h].append(qs[4] - qs[0])
    return {"%d_thang" % h: {"sai_so": r2(np.mean(L_[h]) * 100, 2), "trong_10_90_%": r2(np.mean(C_[h]) * 100, 0),
                             "do_rong_log_%": r2(np.mean(W_[h]) * 100, 0)} for h in (6, 12)}

BIEN_THE = [("Không điều kiện (mọi tháng)", []), ("Pha", [pha_a]), ("Pha + thanh khoản", [pha_a, tl_a]), ("Pha + độ sâu (đang dùng)", [pha_a, ds_a])]
so_sanh = [dict(ten=t, **danh_gia(st)) for t, st in BIEN_THE]
CHON = [pha_a, ds_a]
han = M - 1
lv, k0, n_doan = mo_phong(han, CHON, 10000)
dot_khoi_dau = cac_dot(np.isin(np.arange(M), mo_phong.p0))
khoi_dau_thang = [ewm.index[d[0]].strftime("%Y-%m") + "→" + ewm.index[d[-1]].strftime("%Y-%m") for d in dot_khoi_dau]
quat = {"p%d" % int(q * 100): [100.0] + [r2(x * 100, 1) for x in np.quantile(lv, q, axis=0)] for q in Q}
lvu, _, _ = mo_phong(han, [], 10000)
# Tu kiem tra chi tiet cho bien the dang dung
kt = {6: [], 12: []}
for t in range(60, M - 12):
    l_, _, _ = mo_phong(t, CHON, 1000)
    for h in (6, 12):
        that = lvm[t + h] / lvm[t]
        kt[h].append((np.quantile(l_[:, h - 1], .1), np.quantile(l_[:, h - 1], .9), that, np.quantile(l_[:, h - 1], .5)))
def tom(v):
    v = np.array(v)
    return {"so_lan": len(v), "trong_10_90_%": r2(np.mean((v[:, 2] >= v[:, 0]) & (v[:, 2] <= v[:, 1])) * 100, 0),
            "duoi_10_%": r2(np.mean(v[:, 2] < v[:, 0]) * 100, 0), "tren_90_%": r2(np.mean(v[:, 2] > v[:, 1]) * 100, 0),
            "that_tren_trung_vi_%": r2(np.mean(v[:, 2] > v[:, 3]) * 100, 0)}
kiem = {"6_thang": tom(kt[6]), "12_thang": tom(kt[12]), "tu": ewm.index[60].strftime("%Y-%m"), "den": ewm.index[M - 13].strftime("%Y-%m")}
phu = kiem["12_thang"]["trong_10_90_%"]
res_mc = {"tu_thang": ewm.index[-1].strftime("%Y-%m"), "chi_so": "chi so dau tu duoc (100 ma thanh khoan nhat, can bang thang, da tru phi)",
          "trang_thai": {"pha_xau": bool(pha_a[han]), "cach_dinh_12t_%": r2(dd_a[han] * 100, 1), "nhom_do_sau": int(ds_a[han])},
          "so_dieu_kien_dung": int(k0), "so_doan_khoi_dau": int(n_doan), "so_dot_khoi_dau": len(dot_khoi_dau), "cac_dot_khoi_dau": khoi_dau_thang, "so_duong": 10000, "quat": quat,
          "p_tang_6_%": r2(np.mean(lv[:, 5] > 1) * 100, 0), "p_tang_12_%": r2(np.mean(lv[:, 11] > 1) * 100, 0),
          "p_giam_hon_20_12_%": r2(np.mean(lv[:, 11] < 0.8) * 100, 0),
          "khong_dieu_kien": {"p50_12": r2(np.median(lvu[:, 11]) * 100, 1), "p_tang_12_%": r2(np.mean(lvu[:, 11] > 1) * 100, 0)},
          "kiem_tra": kiem, "so_sanh_bien_the": so_sanh, "tin_cay": bool(phu is not None and 70 <= phu <= 90)}

# ------------------------------------------------------------------ 6b. Lai suat tiet kiem (moc cho ty suat co tuc) va boi canh vi mo
try:
    VNJ = json.load(open(os.path.join(os.path.dirname(OUT), "vietnam.json")))
except Exception:
    VNJ = {}
LS = VNJ.get("lai_suat_tiet_kiem_12t") or {}
NGUONG_TY_SUAT = max(5.0, float(LS["gia_tri"])) if LS.get("gia_tri") is not None else 5.0
for r in ds:
    r["vuot_lai_suat_diem"] = r2((r["ty_suat_%"] or 0) - LS["gia_tri"], 2) if LS.get("gia_tri") is not None and r["ty_suat_%"] is not None else None
res_ds["lai_suat"] = LS
res_ds["nguong_ty_suat_%"] = NGUONG_TY_SUAT
# Khoi ngoai: tong mua rong cac ma HOSE (neu nguon tra ve du lieu)
res_kn = None
p_kn = os.path.join(RAW, "day_du", "khoi_ngoai.csv.gz")
if os.path.exists(p_kn):
    try:
        kn = pd.read_csv(p_kn)
        cot_ngay_kn = "tradingDate" if "tradingDate" in kn else "date"
        if "netVal" in kn:
            kn["rong"] = pd.to_numeric(kn["netVal"], errors="coerce")
        elif "buyVal" in kn and "sellVal" in kn:
            kn["rong"] = pd.to_numeric(kn["buyVal"], errors="coerce") - pd.to_numeric(kn["sellVal"], errors="coerce")
        kn_ngay = kn.groupby(pd.to_datetime(kn[cot_ngay_kn])).rong.sum().sort_index() / 1e9
        if len(kn_ngay) >= 60:
            r20 = kn_ngay.rolling(20).sum()
            res_kn = {"ngay": str(kn_ngay.index[-1].date()), "rong_20_phien_ty": r2(r20.iloc[-1], 0), "rong_60_phien_ty": r2(kn_ngay.iloc[-60:].sum(), 0),
                      "phan_vi_20_phien": pv(r20.dropna(), r20.iloc[-1]), "tu": str(kn_ngay.index[0].date()),
                      "thang": [t.strftime("%Y-%m") for t in kn_ngay.resample("ME").sum().index], "rong_thang_ty": [r2(x, 0) for x in kn_ngay.resample("ME").sum().values]}
    except Exception as e:
        res_kn = {"loi": repr(e)}
td = VNJ.get("tin_dung_tang") or {}
gdp_ = VNJ.get("gdp") or {}
nam_td = sorted((k for k, v in td.items() if v is not None), key=int)
res_bc = {"lai_suat": LS, "khoi_ngoai": res_kn,
          "tin_dung": {"nam": nam_td[-1], "tang_%": td[nam_td[-1]], "gdp_%": gdp_.get(nam_td[-1])} if nam_td else None,
          "ghi_chu": "Bối cảnh, KHÔNG nằm trong quy tắc nhận định đã đóng băng (v1). Sẽ xét đưa vào phiên bản sau khi chấm điểm v1."}

# ------------------------------------------------------------------ 7. Nhan dinh hang ngay + nhat ky 90 ngay
# QUY TAC V1 (DONG BANG): khong tinh chinh nua; tu nay cham diem bang nhat ky ghi truc tiep.
QUY_TAC = {"phien_ban": "v1", "dong_bang_ngay": "2026-12-18", "cham_diem_tu": "2026-12-09", "xem_lai_ngay": "2027-06-18",
           "pha": "độ lan rộng đếm đều mã HOSE; vào pha xấu khi B cuối tháng ≥ 60%, thoát khi ≤ 40% (trong tháng: trạng thái cuối tháng trước + B của ngày)",
           "thanh_khoan": "TB 20 phiên ÷ TB 250 phiên giá trị khớp lệnh HOSE; trầm lắng ≤ phân vị 20%, sôi động ≥ phân vị 80% của chính tỷ lệ này tính đến ngày đó",
           "nhan_dinh": "pha xấu + trầm lắng = khó khăn; pha xấu + không trầm lắng = cuối pha; ngoài pha + sôi động = tăng được xác nhận; còn lại = chưa xác nhận",
           "nen_cham_diem": "chỉ số đầu tư được (100 mã thanh khoản nhất, cân bằng tháng, trừ phí)"}
# Quy tac (giong phan Abstract): pha xau (do lan rong) x thanh khoan (nguong phan vi lich su).
NHAN = {"kho_khan": "Thị trường khó khăn, dòng tiền chưa quay lại", "cuoi_pha": "Vẫn trong pha xấu nhưng dòng tiền đã khá hơn",
        "tang_xac_nhan": "Ngoài pha xấu, dòng tiền sôi động: xu hướng tăng được xác nhận", "chua_xac_nhan": "Ngoài pha xấu nhưng dòng tiền chưa xác nhận"}
def ma_nhan(xau, tk):
    return ("kho_khan" if tk == "tram lang" else "cuoi_pha") if xau else ("tang_xac_nhan" if tk == "soi dong" else "chua_xac_nhan")
# Trang thai pha tung ngay, chi dung du lieu den ngay do: lay trang thai cuoi thang truoc, ap quy tac 60/40 voi B cua ngay do
Bq = B[B.index >= bat_dau].dropna()
cuoi_thang, xau_ = {}, False
for t, v in Bq.resample("ME").last().items():
    xau_ = True if (not xau_ and v >= .6) else (False if (xau_ and v <= .4) else xau_)
    cuoi_thang[t.to_period("M")] = xau_
def xau_ngay(d):
    truoc = cuoi_thang.get(d.to_period("M") - 1, False)
    b = B.get(d)
    if b is None or not np.isfinite(b):
        return truoc
    return True if (not truoc and b >= .6) else (False if (truoc and b <= .4) else truoc)
q20e, q80e = tkr.expanding(250).quantile(.2), tkr.expanding(250).quantile(.8)   # nguong tinh chi voi du lieu den ngay do
def tk_ngay(d):
    if d not in tkr.index or pd.isna(q20e.get(d)):
        return None
    v = tkr[d]
    return "soi dong" if v >= q80e[d] else "tram lang" if v <= q20e[d] else "binh thuong"
p_nd = os.path.join(os.path.dirname(OUT), "nhan_dinh.json")
nk = json.load(open(p_nd)) if os.path.exists(p_nd) else {"ngay": {}}
so_ma_mua = sum(1 for r in ds if (r["giam_1n_%"] or 0) <= -20 and (r["ty_suat_%"] or 0) >= NGUONG_TY_SUAT and (r["tt20_ty"] or 0) >= 1)
luc = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
def ban_ghi(d, nguon):
    xau, tk = xau_ngay(d), tk_ngay(d)
    if tk is None:
        return None
    return {"nhan_dinh": ma_nhan(xau, tk), "pha_xau": bool(xau), "B_%": r2(B.get(d) * 100, 1), "thanh_khoan": tk, "ty_le_tk": r2(tkr.get(d)),
            "vnindex": r2(vs.get(d), 2) if len(vs) else None, "nguon": nguon}
phien = [d for d in dates if d in tkr.index][-90:]
for d in phien[:-1]:
    k = str(d.date())
    if k not in nk["ngay"]:
        b_ = ban_ghi(d, "tinh_lai")
        if b_:
            nk["ngay"][k] = b_
# Ban ghi hom nay (ngay du lieu): ghi de neu trong ngay chay nhieu lan -> luon giu lan cuoi
k_nay = str(NGAY_CUOI.date())
b_ = ban_ghi(NGAY_CUOI if NGAY_CUOI in B.index else dates[-1], "truc_tiep")
if b_:
    cu = nk["ngay"].get(k_nay, {})
    b_.update(so_ma_mua=so_ma_mua, nguong_ty_suat=NGUONG_TY_SUAT, phien_ban=QUY_TAC["phien_ban"], luc=luc, so_lan=(cu.get("so_lan", 0) + 1) if cu.get("nguon") == "truc_tiep" else 1)
    nk["ngay"][k_nay] = b_
# Ket qua sau do (tinh lai moi lan): chi so dau tu duoc va VN-Index sau 5, 20, 60, 120 phien
vi = {d: i for i, d in enumerate(NEN.index)}
for k, r in nk["ngay"].items():
    for n in (5, 20, 60):
        r.pop("ew_sau_%d_%%" % n, None)  # ban cu do tren chi so dong trong so: bo, thay bang nen dau tu duoc
    i = vi.get(pd.Timestamp(k))
    if i is None:
        continue
    for n in (5, 20, 60, 120):
        r["sau_%d_%%" % n] = r2((NEN.iloc[i + n] / NEN.iloc[i] - 1) * 100, 1) if i + n < len(NEN) else None
        if len(vs) and pd.Timestamp(k) in vs.index:
            j = vs.index.get_loc(pd.Timestamp(k))
            r["vni_sau_%d_%%" % n] = r2((vs.iloc[j + n] / vs.iloc[j] - 1) * 100, 1) if j + n < len(vs) else None
nk["cap_nhat"] = luc
nk["quy_tac"] = "pha xau theo do lan rong (60/40, trang thai cuoi thang truoc + B cua ngay do) x thanh khoan (TB20/TB250 so voi phan vi 20/80 tinh den ngay do)"
# Kiem tra dai han: ap dung quy tac cho tung ngay tu khi co nguong thanh khoan, xem chi so dong trong so sau 20/60/120 phien
ngay_dai = [d for d in q20e.dropna().index if d in B.index and d in NEN.index and pd.notna(NEN.get(d))]
ma_dai = pd.Series({d: ma_nhan(xau_ngay(d), tk_ngay(d)) for d in ngay_dai})
ewi = NEN.reindex(ngay_dai)
tong_ket = []
for m_ in ("kho_khan", "cuoi_pha", "chua_xac_nhan", "tang_xac_nhan"):
    sel = ma_dai == m_
    dot = cac_dot(sel.values)
    r_ = {"ma": m_, "nhan": NHAN[m_], "so_ngay": int(sel.sum()), "so_dot": len(dot)}
    for n in (20, 60, 120):
        fa_ = (ewi.shift(-n) / ewi - 1).values * 100
        f_ = pd.Series(fa_)[sel.values].dropna()
        r_["sau_%d" % n] = {"trung_vi_%": r2(f_.median(), 1) if len(f_) else None, "ty_le_duong_%": r2((f_ > 0).mean() * 100, 0) if len(f_) else None,
                            "kt90": kt90([fa_[d][~np.isnan(fa_[d])] for d in dot]) if n == 120 else None}
    tong_ket.append(r_)
dem_doi = int((ma_dai != ma_dai.shift()).sum() - 1)
ky = {"kho_khan": "K", "cuoi_pha": "C", "chua_xac_nhan": "N", "tang_xac_nhan": "T"}
lich_su_dai = {"tu": str(ngay_dai[0].date()), "den": str(ngay_dai[-1].date()), "so_ngay": len(ngay_dai), "so_lan_doi": dem_doi,
               "tong_ket": tong_ket, "chuoi": "".join(ky[x] for x in ma_dai.values), "ngay_dau": [str(d.date()) for d in ngay_dai][:1]}
# Cham diem truc tiep (chi ban ghi ghi that, tu ngay bat dau cham diem): kiem chung that su cua quy tac da dong bang
song = {k: r for k, r in nk["ngay"].items() if r.get("nguon") == "truc_tiep" and k >= QUY_TAC["cham_diem_tu"]}
cham = []
for m_ in ("kho_khan", "cuoi_pha", "chua_xac_nhan", "tang_xac_nhan"):
    rr = [r for r in song.values() if r["nhan_dinh"] == m_]
    o = {"ma": m_, "so_phien": len(rr)}
    for n in (20, 60, 120):
        v = [r.get("sau_%d_%%" % n) for r in rr if r.get("sau_%d_%%" % n) is not None]
        o["sau_%d" % n] = {"so_co_ket_qua": len(v), "trung_vi_%": r2(np.median(v), 1) if v else None}
    cham.append(o)
nk["quy_tac_dong_bang"] = QUY_TAC
nk["cham_diem_truc_tiep"] = {"tu": QUY_TAC["cham_diem_tu"], "so_phien": len(song), "theo_nhan_dinh": cham}
json.dump(nk, open(p_nd, "w"), ensure_ascii=False, separators=(",", ":"), sort_keys=True)
hom_nay = nk["ngay"].get(k_nay)
res_nd = {"ngay": k_nay, **(hom_nay or {}), "nhan": NHAN.get((hom_nay or {}).get("nhan_dinh")), "nhan_ten": NHAN, "lich_su_dai": lich_su_dai,
          "quy_tac": QUY_TAC, "cham_diem_truc_tiep": nk["cham_diem_truc_tiep"], "boi_canh": res_bc,
          "ngay_chuoi": [str(d.date()) for d in ngay_dai]}

# ------------------------------------------------------------------ 8. Do tin cay tung nguon (doi chieu cheo, tinh lai moi ngay)
tin_cay = {}
# a) Gia: loi suat ngay VNDirect (adClose) so voi SSI tren cung ma, cung cac phien co ca hai nguon (250 phien gan nhat)
mg = fi[["code", "date", "adclose"]].merge(ss[["code", "date", "close"]], on=["code", "date"])
mg = mg[mg.date >= sorted(mg.date.unique())[-250]].sort_values(["code", "date"])
rf_, rs_ = mg.groupby("code").adclose.pct_change(), mg.groupby("code").close.pct_change()
lech_ = ((rf_ - rs_).abs() * 100).dropna()
tin_cay["gia_vnd_ssi"] = {"so_cap": int(len(lech_)), "khop_trong_0_1_diem_%": r2((lech_ <= 0.1).mean() * 100, 1),
                          "lech_tren_1_diem_%": r2((lech_ > 1).mean() * 100, 2), "lech_trung_vi_diem": r2(lech_.median(), 3)}
# b) Co tuc tien mat: buoc nhay he so dieu chinh ngay GDKHQ co khop (gia truoc - co tuc)/gia truoc khong
ok_ct, tong_ct, them_ct = 0, 0, 0
for c, g in CT.items():
    gg = fi[fi.code == c].sort_values("date").dropna(subset=["close", "adclose"])
    if len(gg) < 3:
        continue
    D_, C2, F2 = gg.date.values, gg.close.values, (gg.adclose / gg.close).values
    for _, e in g[g.date >= "2022-01-01"].iterrows():
        k = np.searchsorted(D_, np.datetime64(e.date))
        if k <= 0 or k >= len(D_) or pd.Timestamp(D_[k]) != e.date:
            continue
        tong_ct += 1
        kv = (C2[k - 1] - e.dividend / 1000) / C2[k - 1]
        ob = F2[k - 1] / F2[k]
        ok_ct += abs(ob - kv) < 0.003
        them_ct += ob < kv - 0.003   # gia con dieu chinh them: thuong do co tuc co phieu / dot khac cung ngay
tin_cay["co_tuc"] = {"so_dot_kiem": tong_ct, "khop_buoc_gia_%": r2(ok_ct / tong_ct * 100, 1) if tong_ct else None,
                     "dieu_chinh_them_%": r2(them_ct / tong_ct * 100, 1) if tong_ct else None,
                     "khong_giai_thich_%": r2((tong_ct - ok_ct - them_ct) / tong_ct * 100, 1) if tong_ct else None}
# c) San niem yet: ma dang o HOSE theo VNDirect
tin_cay["tai"] = {"so_ma_hose_lich_su": meta_tai.get("so_ma_hose"), "finfo_rong": len(meta_tai.get("finfo_rong", [])), "ssi_rong": len(meta_tai.get("ssi_rong", [])),
                  "so_loi": len(meta_tai.get("loi", [])), "vnindex_so_ngay": meta_tai.get("vnindex_so_ngay"), "co_phieu_nguon": meta_tai.get("co_phieu_nguon"),
                  "co_phieu_so_ma_hose": meta_tai.get("co_phieu_so_ma_hose"), "tai_luc": meta_tai.get("tao_luc"),
                  "khoi_ngoai_so_ban_ghi": meta_tai.get("khoi_ngoai_so_ban_ghi"), "khoi_ngoai_so_loi": meta_tai.get("khoi_ngoai_so_loi")}
tin_cay["vnindex"] = res_vni.get("doi_chieu_vndirect_ssi")
tin_cay["von_hoa"] = (res_meo or {}).get("khop")
for f_, k_ in (("world.json", "world_bank"), ("vietnam.json", "vietnam")):
    try:
        w_ = json.load(open(os.path.join(os.path.dirname(OUT), f_)))
        tin_cay[k_] = {"cap_nhat": w_.get("updated") or w_.get("cap_nhat")}
    except Exception:
        tin_cay[k_] = None

out = {"cap_nhat": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "ngay_du_lieu": str(NGAY_CUOI.date()),
       "tai_luc": meta_tai.get("tao_luc"), "loi_tai": meta_tai.get("loi", [])[:20], "so_loi_tai": len(meta_tai.get("loi", [])),
       "pha": {"vnindex": res_vni, "do_lan_rong": res_b}, "thanh_khoan": res_tk, "danh_sach": res_ds,
       "ngay": res_ngay, "bang_chung": bang_chung, "bo_ma_meo": res_meo, "mo_phong": res_mc, "nhan_dinh": res_nd, "tin_cay": tin_cay}
os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump(out, open(OUT, "w"), ensure_ascii=False, separators=(",", ":"))
print("VN-Index:", hien_vni, "| do lan rong:", hien_b, "| thanh khoan:", res_tk["tb20_ty"], res_tk["tb250_ty"], res_tk["danh_gia"], "| so ma:", len(ds))
