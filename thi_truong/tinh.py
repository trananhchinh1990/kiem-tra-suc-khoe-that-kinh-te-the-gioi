#!/usr/bin/env python3
"""Nhanh 2 - Chung khoan Viet Nam: raw/ -> data/thi_truong.json, data/nhan_dinh.json. Chi dem, chia, trung vi.

1. Suc khoe: % co phieu HOSE dang thap hon dinh 1 nam tu 20% tro len.
2. Tien: gia tri khop lenh binh quan 20 phien / 250 phien. Tu 1 lan tro len la tien da quay lai.
   Ket luan = hai cau hoi: qua nua co phieu giam sau chua? tien quay lai chua?
3. Mua gi: co tuc binh quan 3 nam / gia, tra deu 3 nam, P/E, P/B, ROE so voi lai tiet kiem.
4. Phan ky: nam nay kinh te thuc tot hon bao nhieu % so nam truoc, chung khoan tot hon bao nhieu %; lay hieu.
5. Chay ngam: quy tac v1 dong bang 18/12/2026, cham diem toi 18/06/2027 (khong hien tren phan chinh).
Chay: python3 thi_truong/tinh.py [thu_muc_raw]
"""
import json, sys, os, gzip, datetime as dt
import numpy as np, pandas as pd

RAW = sys.argv[1] if len(sys.argv) > 1 else "raw"
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "data")
r2 = lambda x, k=2: None if x is None or (isinstance(x, float) and not np.isfinite(x)) else round(float(x), k)
def doc(ten):
    try: return json.load(open(os.path.join(DATA, ten)))
    except Exception: return {}

meta_tai = json.load(open(os.path.join(RAW, "meta.json")))
meta = meta_tai["meta"]
fi = pd.read_csv(os.path.join(RAW, "finfo.csv.gz"), parse_dates=["date"]).drop_duplicates(["code", "date"], keep="last")
ss = pd.read_csv(os.path.join(RAW, "ssi.csv.gz"), parse_dates=["date"]).drop_duplicates(["code", "date"], keep="last")
co_tuc = json.load(gzip.open(os.path.join(RAW, "co_tuc.json.gz"), "rt"))
NGAY_CUOI = fi.date.max()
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



# ------------------------------------------------------------------ 1. Suc khoe thi truong
nd_ = {}
if os.path.exists(os.path.join(RAW, "vnindex_ngay.json")):
    nd_ = json.load(open(os.path.join(RAW, "vnindex_ngay.json")))
vni_ngay = {**nd_.get("ssi", {}), **nd_.get("vndirect", {})}   # uu tien VNDirect, SSI bu ngay thieu
chung = sorted(set(nd_.get("vndirect", {})) & set(nd_.get("ssi", {})))
lech_vni = [abs(nd_["ssi"][k] / nd_["vndirect"][k] - 1) * 100 for k in chung]
dates = pd.DatetimeIndex(sorted(ss.date.unique()))
wide = lambda df, col: df.pivot(index="date", columns="code", values=col).reindex(dates)
P, V = wide(ss, "close"), wide(ss, "volume")
codes = P.columns
HO = wide(fi.assign(h=(fi.floor == "HOSE").astype(float)), "h").reindex(columns=codes).ffill(limit=130) == 1
dau = fi.sort_values("date").groupby("code").floor.first()
MEM = HO.copy()
for c in codes:  # truoc 2013 khong co san theo ngay: dung san o ban ghi dau tien (xap xi)
    MEM.loc[dates < "2013-01-01", c] = dau.get(c, meta.get(c, {}).get("floor")) == "HOSE"
Z = pd.DataFrame({c: zigzag(P[c].values)[0] for c in codes}, index=dates)   # pha rieng tung ma: chi dung cho quy tac v1
tuoi_ma = P.notna().cummax().cumsum()
co_khop = (P.notna() & (V > 0)).astype(float).rolling(126, min_periods=1).mean()
E = MEM & (tuoi_ma > 250) & (co_khop >= 0.6) & Z.notna()
N = E.sum(axis=1)
B = Z.where(E).sum(axis=1) / N.where(N > 0)
bm, nm = B.resample("ME").last(), N.resample("ME").last()
bat_dau = nm[nm >= 50].index[0]
bm = bm[bat_dau:]
CAO1 = P.rolling(250, min_periods=200).max()
SAU = ((P <= 0.8 * CAO1) & E).sum(axis=1) / N.where(N >= 50) * 100      # % ma thap hon dinh 1 nam >= 20%

# ------------------------------------------------------------------ 2. Thanh khoan HOSE
h = fi[fi.floor == "HOSE"].groupby("date").agg(gia_tri=("nmvalue", "sum"), n=("code", "count"))
h = h[h.n >= 50].gia_tri / 1e9                                          # ty dong / phien
tkr = (h.rolling(20).mean() / h.rolling(250).mean()).dropna()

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
    tt20 = g.nmvalue.values[-20:].mean() / 1e9
        # Co tuc: quy ve so co phieu hien tai bang he so chi do co tuc co phieu / tach (bo phan do co tuc tien)
    co_tuc_nam, co_tuc_12t, cua_so = 0.0, 0.0, set()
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
        for ngay, dps, kt, _ in ev:
            if ngay <= tu:
                continue
            tien_sau = np.prod([x[3] for x in ev if x[0] > ngay]) if any(x[0] > ngay for x in ev) else 1.0
            he_so_cp = f[kt] / tien_sau
            co_tuc_nam += dps * min(1.0, he_so_cp)
            if ngay > NGAY_CUOI - pd.Timedelta(days=365):
                co_tuc_12t += dps * min(1.0, he_so_cp)
            cua_so.add((NGAY_CUOI - ngay).days // 365)   # 0, 1, 2: moi 12 thang gan day co tra khong
        co_tuc_nam /= nam_ls
    gia = float(C[-1])
    ds.append({"ma": c, "ten": (meta.get(c) or {}).get("companyName"), "gia": gia,
               "giam_1n_%": r2((A[-1] / a1.max() - 1) * 100, 1), "giam_3n_%": r2((A[-1] / a3.max() - 1) * 100, 1),
               "co_tuc_nam_d": r2(co_tuc_nam, 0), "ty_suat_%": r2(co_tuc_nam / (gia * 1000) * 100, 2), "ty_suat_12t_%": r2(co_tuc_12t / (gia * 1000) * 100, 2),
               "deu_3_nam": {0, 1, 2} <= cua_so, "tt20_ty": r2(tt20, 1)})
# Chi so dinh gia (neu buoc tai tim duoc chi tieu P/E, P/B, ROE cua VNDirect)
p_dg = os.path.join(RAW, "dinh_gia.json")
DGJ = json.load(open(p_dg)) if os.path.exists(p_dg) else {}
for r in ds:
    x = (DGJ.get("ma") or {}).get(r["ma"]) or {}
    r["pe"], r["pb"] = r2(x.get("pe"), 1), r2(x.get("pb"), 2)
    roe = x.get("roe")
    r["roe_%"] = r2(roe * 100 if roe is not None and abs(roe) < 2 else roe, 1)  # nguon ghi ty le (0,15) hoac % (15): quy ve %
    r["chi_tra_%"] = r2(r["ty_suat_%"] * x["pe"], 0) if x.get("pe") and x["pe"] > 0 else None   # co tuc / loi nhuan = ty suat x P/E
VNJ = doc("vietnam.json")
LS = VNJ.get("lai_suat_tiet_kiem_12t") or {}
LAI = float(LS["gia_tri"]) if LS.get("gia_tri") is not None else None
NGUONG_TY_SUAT = max(5.0, LAI or 0)
res_ds = {"so_ma": len(ds), "ngay": str(NGAY_CUOI.date()), "ma": ds, "lai_suat": LS, "nguong_ty_suat_%": NGUONG_TY_SUAT}
roe_ = pd.Series([r["roe_%"] for r in ds if r["roe_%"] is not None], dtype=float)
res_roe = {"so_ma": len(roe_), "trung_vi_%": r2(roe_.median(), 1), "lai_%": LAI, "hieu_qua_diem": r2(roe_.median() - LAI, 1) if LAI is not None and len(roe_) else None,
           "ty_le_khong_hon_lai_%": r2((roe_ <= LAI).mean() * 100, 0) if LAI is not None and len(roe_) else None, "ca_nuoc": VNJ.get("roe_doanh_nghiep")}

# ------------------------------------------------------------------ 4. Ro 100 co phieu (thuoc do "thi truong that" cho moi bang lich su)
d0 = bm.index[0] - pd.offsets.MonthBegin(1)
R = P.pct_change(fill_method=None).where(E & E.shift(1, fill_value=False)).clip(-0.3, 0.3)
per = dates.to_period("M")
Gm = np.exp(np.log1p(R.fillna(0)).groupby(per).cumsum())           # gia tri tuong doi cua tung ma tu dau thang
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
NHAN2 = {"kho_khan": "Khó khăn: cổ phiếu giảm sâu, tiền chưa quay lại", "tien_ve": "Tiền đang quay lại khi giá còn thấp",
         "khoe": "Thị trường khỏe, có tiền ủng hộ", "thieu_tien": "Giá chưa xấu nhưng thiếu tiền"}
def ket_luan(sau, tk):
    return ("tien_ve" if tk >= 1 else "kho_khan") if sau >= 50 else ("khoe" if tk >= 1 else "thieu_tien")
Sm, Tm = SAU.dropna().resample("ME").last(), tkr.resample("ME").last()
gm = NEN.resample("ME").last(); f6 = (gm.shift(-6) / gm - 1) * 100
km = pd.Series({t: ket_luan(Sm[t], Tm[t]) for t in Tm.index if t in Sm.index and pd.notna(Tm[t]) and pd.notna(Sm[t])})
def bang_kl(k):
    m = km == k; v = f6.reindex(km.index)[m].dropna()
    return {"ma": k, "nhan": NHAN2[k], "so_thang": int(len(v)), "so_dot": int((m & ~m.shift(1, fill_value=False)).sum()),
            "sau_6t_%": r2(v.median(), 1) if len(v) else None, "co_lai_%": r2((v > 0).mean() * 100, 0) if len(v) else None}
sau_, tk_ = float(SAU.dropna().iloc[-1]), float(tkr.iloc[-1])
kl = ket_luan(sau_, tk_)
res_kl = {"ma": kl, "nhan": NHAN2[kl], "ngay": str(SAU.dropna().index[-1].date()), "giam_sau_%": r2(sau_, 1), "so_ma": int(N.iloc[-1]), "thanh_khoan": r2(tk_),
          "tb20_ty": r2(h.iloc[-20:].mean(), 0), "tb250_ty": r2(h.iloc[-250:].mean(), 0), "giam_sau_1_nam_truoc_%": r2(SAU.dropna().iloc[-251], 1),
          "ro100_12t_%": r2((NEN.iloc[-1] / NEN.iloc[-251] - 1) * 100, 1), "lich_su": [bang_kl(k) for k in NHAN2], "tu": km.index[0].strftime("%Y-%m")}

# ------------------------------------------------------------------ 5. Kiem chung tieu chi mua theo tung nam (loi suat 12 thang sau, tru phi 0,4%)
fc, fa = fi.pivot(index="date", columns="code", values="close"), fi.pivot(index="date", columns="code", values="adclose")
Cm, Am = fc.resample("ME").last(), fa.resample("ME").last()
FA = (Am.shift(-12) / Am - 1) * 100 - 0.4
DDa = (fa / fa.rolling(250, min_periods=200).max() - 1).resample("ME").last()
TKa = fi.pivot(index="date", columns="code", values="nmvalue").rolling(20, min_periods=15).mean().resample("ME").last() >= 1e9
HOm = fi.assign(h=fi.floor == "HOSE").pivot(index="date", columns="code", values="h").resample("ME").last() == True
# Co tuc tien truoc 2022 nguon khong co: suy ra tu buoc nhay he so dieu chinh ngay GDKHQ (co tuc tien gan nhu luon la boi so 100 dong)
fs = fi.dropna(subset=["close", "adclose"]).sort_values(["code", "date"]).copy()
fs["f"] = fs.adclose / fs.close
fs["buoc"] = fs.groupby("code").f.shift(1) / fs.f
fs["c_truoc"] = fs.groupby("code").close.shift(1)
J = fs[(fs.buoc < 0.997) & (fs.buoc > 0.3)].copy()
J["D"] = J.c_truoc * 1000 * (1 - J.buoc)
J["la_tien"] = ((J.D - (J.D / 100).round() * 100).abs() <= 5) & (1 - J.buoc <= 0.2)
kv = J[J.date >= "2022-03-01"].merge(ct[["code", "date", "dividend"]].drop_duplicates(["code", "date"]), on=["code", "date"], how="left")
kc_ct = {"dung_%": r2((kv.la_tien & kv.dividend.notna()).sum() / max(1, kv.la_tien.sum()) * 100, 1), "bat_duoc_%": r2((kv.la_tien & kv.dividend.notna()).sum() / max(1, kv.dividend.notna().sum()) * 100, 1)}
# quy co tuc cu ve so co phieu luc mua: he so tich luy cua cac lan chia co phieu / tach
fs["ln_cp"] = np.log(fs.buoc.where(fs.index.isin(J.index[~J.la_tien]), 1.0)).fillna(0)
fs["ln_cp"] = fs.groupby("code").ln_cp.cumsum()
JT = J[J.la_tien].join(fs.ln_cp); JT["D0"] = (JT.D / 100).round() * 100 / np.exp(JT.ln_cp)
thang_ = pd.period_range("2013-01", Cm.index[-1].to_period("M"), freq="M")
D0m = JT.assign(m=JT.date.dt.to_period("M")).groupby(["code", "m"]).D0.sum().unstack(0).reindex(index=thang_, columns=Cm.columns).fillna(0)
CP = np.exp(fs.pivot(index="date", columns="code", values="ln_cp").resample("ME").last())
D12 = D0m.rolling(12).sum(); D12.index = D12.index.to_timestamp("M"); D12 = D12.reindex(Cm.index)
TS3 = (D12 + D12.shift(12) + D12.shift(24)) / 3 * CP.reindex_like(Cm) / (Cm * 1000) * 100
DEU = (D12 > 0) & (D12.shift(12) > 0) & (D12.shift(24) > 0)
OK = HOm.reindex_like(Cm).fillna(False).astype(bool) & DDa.notna() & TKa.reindex_like(Cm).fillna(False).astype(bool) & TS3.notna() & FA.notna()
DAT = (TS3 >= 5) & DEU
def tv(m):
    v = FA.where(m & OK).to_numpy(); v = v[np.isfinite(v)]
    return (r2(np.median(v), 1), int(len(v))) if len(v) >= 15 else (None, int(len(v)))
theo_nam = []
for y in sorted(set(OK.index[OK.any(axis=1)].year)):
    yy = pd.DataFrame(np.repeat((Cm.index.year == y)[:, None], Cm.shape[1], axis=1), index=Cm.index, columns=Cm.columns)
    a, b, c_ = tv(yy), tv(yy & DAT), tv(yy & (DDa <= -0.2))
    theo_nam.append({"nam": int(y), "moi_ma_%": a[0], "co_tuc_deu_%": b[0], "so_luot": b[1], "giam_20_%": c_[0]})
du = [x for x in theo_nam if x["co_tuc_deu_%"] is not None]
res_kc = {"theo_nam": theo_nam, "co_tuc_thang": sum(x["co_tuc_deu_%"] > x["moi_ma_%"] for x in du), "giam_20_thang": sum(x["giam_20_%"] > x["moi_ma_%"] for x in du if x["giam_20_%"] is not None),
          "so_nam": len(du), "suy_ra_co_tuc": kc_ct}

# ------------------------------------------------------------------ 6. Phan ky: kinh te thuc so voi chung khoan
so_nam = lambda d: {int(k): float(v) for k, v in (d or {}).items() if v is not None}
gdp = {**{k: v for k, v in so_nam(((doc("world.json").get("indicators") or {}).get("NY.GDP.MKTP.KD.ZG") or {}).get("VNM")).items() if k < 2016}, **so_nam(VNJ.get("gdp"))}
dien, le, td_gdp = so_nam(VNJ.get("dien_tang")), so_nam(VNJ.get("ban_le_thuc")), so_nam(VNJ.get("tin_dung_gdp_nhnn"))
cn = NEN.dropna(); cn = cn.groupby(cn.index.year).last(); ck = ((cn / cn.shift(1) - 1) * 100).dropna().to_dict()
res_pk = None
if gdp:
    Y = max(k for k in gdp if k in ck)
    hang = lambda d, y, tu=2010: (lambda q: r2(np.mean([v < d[y] for v in q]) * 100, 0) if q and y in d else None)([v for k, v in d.items() if tu <= k < y])
    hc = hang(ck, Y)
    ky = VNJ.get("ky_so_lieu") or {}
    thuc = [{"ma": m, "ten": t, "gia_tri_%": d.get(Y), "ky": (ky.get(k) or {}).get(str(Y)), "hang_%": hang(d, Y), "so_nam": len([x for x in d if 2010 <= x < Y])}
            for m, t, k, d in (("gdp", "GDP", "gdp", gdp), ("dien", "Tiêu thụ điện", "dien_tang", dien), ("ban_le", "Bán lẻ thực (đã trừ tăng giá)", "ban_le_thuc", le))]
    co = [x["hang_%"] for x in thuc if x["hang_%"] is not None]
    tieu_dung = [x["hang_%"] for x in thuc[1:] if x["hang_%"] is not None]
    ht = r2(np.mean(co), 0)                                            # kinh te thuc = trung binh hang cua GDP, dien, ban le
    khoe = lambda y: len([k for k in range(y - 5, y) if k in gdp]) == 5 and gdp[y] >= np.median([gdp[k] for k in range(y - 5, y)])
    res_pk = {"nam": Y, "thuc": thuc, "hang_thuc_%": ht, "ck_%": r2(ck[Y], 1), "hang_ck_%": hc, "do_lech": r2(ht - hc, 0), "so_nam": len([k for k in ck if 2010 <= k < Y]),
              "gdp_tru_tieu_dung": r2(thuc[0]["hang_%"] - np.mean(tieu_dung), 0) if tieu_dung else None,
              "bang": [{"nam": y, "gdp_%": r2(gdp[y], 1), "dien_%": dien.get(y), "ban_le_%": le.get(y), "ck_%": r2(ck[y], 1)} for y in range(2010, Y + 1) if y in gdp and y in ck],
              "tien_le": [{"nam": y, "gdp_%": r2(gdp[y], 1), "ck_%": r2(ck[y], 1), "nam_sau_%": r2(ck.get(y + 1), 1)} for y in range(2010, Y) if y in gdp and y in ck and ck[y] < 0 and khoe(y)],
              "tin_dung_gdp": td_gdp, "von": VNJ.get("von_dau_tu")}

# ------------------------------------------------------------------ 7. Chuoi ngay cho bieu do
ngay = dates[dates >= d0]
vs = pd.Series({pd.Timestamp(k): v for k, v in vni_ngay.items()}).sort_index() if vni_ngay else pd.Series(dtype=float)
al = lambda ser, k=1: [r2(x, k) for x in ser.reindex(ngay).values]
res_ngay = {"d": [t.strftime("%Y-%m-%d") for t in ngay], "sau": al(SAU), "tk": al(tkr, 2), "ro": al(NEN), "vni": al(vs, 0) if len(vs) else None}

# ------------------------------------------------------------------ 8. Quy tac v1 CHAY NGAM: nhat ky va cham diem toi 18/06/2027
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
p_nd = os.path.join(DATA, "nhan_dinh.json")
nk = json.load(open(p_nd)) if os.path.exists(p_nd) else {"ngay": {}}
so_ma_mua = sum(1 for r in ds if (r["giam_1n_%"] or 0) <= -20 and (r["ty_suat_%"] or 0) >= NGUONG_TY_SUAT and (r["tt20_ty"] or 0) >= 1)
luc = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
def ban_ghi(d, nguon):
    xau, tk = xau_ngay(d), tk_ngay(d)
    if tk is None:
        return None
    n1 = ma_nhan(xau, tk)
    return {"nhan_dinh": n1, "pha_xau": bool(xau), "B_%": r2(B.get(d) * 100, 1), "thanh_khoan": tk, "ty_le_tk": r2(tkr.get(d)),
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
for k_ in ("quy_tac_v2", "cham_diem_truc_tiep_v2"):
    nk.pop(k_, None)                                                     # v2 dung ngay 23/12/2026 (ban ghi cu van giu trong tung ngay)
json.dump(nk, open(p_nd, "w"), ensure_ascii=False, separators=(",", ":"), sort_keys=True)

# ------------------------------------------------------------------ 9. Do tin cay tung nguon (doi chieu cheo, tinh lai moi ngay)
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
                  "khoi_ngoai_so_ban_ghi": meta_tai.get("khoi_ngoai_so_ban_ghi"), "khoi_ngoai_so_loi": meta_tai.get("khoi_ngoai_so_loi"),
                  "cot_gia_vndirect": meta_tai.get("cot_gia_vndirect"), "dinh_gia_chi_tieu": meta_tai.get("dinh_gia_chi_tieu"),
                  "dinh_gia_so_ban_ghi": meta_tai.get("dinh_gia_so_ban_ghi"), "dinh_gia_loi_mau": meta_tai.get("dinh_gia_loi_mau"), "tu_kho": meta_tai.get("tu_kho")}
tin_cay["vnindex"] = {"so_phien_chung": len(chung), "lech_lon_nhat_%": r2(max(lech_vni)), "lech_trung_vi_%": r2(float(np.median(lech_vni)), 3)} if chung else None
tin_cay["vietnam"] = {"cap_nhat": VNJ.get("cap_nhat")}

out = {"cap_nhat": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "ngay_du_lieu": str(NGAY_CUOI.date()), "tai_luc": meta_tai.get("tao_luc"),
       "loi_tai": meta_tai.get("loi", [])[:20], "so_loi_tai": len(meta_tai.get("loi", [])), "ket_luan": res_kl, "danh_sach": res_ds, "roe": res_roe,
       "kiem_chung": res_kc, "phan_ky": res_pk, "ngay": res_ngay, "tin_cay": tin_cay}
json.dump(out, open(os.path.join(DATA, "thi_truong.json"), "w"), ensure_ascii=False, separators=(",", ":"), allow_nan=False)
print(res_kl["nhan"], "| giam sau", res_kl["giam_sau_%"], "| thanh khoan", res_kl["thanh_khoan"], "| v1:", nk["ngay"].get(k_nay, {}).get("nhan_dinh"), "| so ma:", len(ds))
