"""Backtest quy tac giai ngan theo giai doan chu ky, chot truoc khi xem so.
Chay: python3 breadth/backtest.py -> breadth/backtest.json

Tin hieu cuoi thang t (chi dung du lieu den t), mua o phien ke tiep. Moi thang them 1 don vi von.
  D  : dau tu 1 don vi moi thang, trong so deu tren moi ma du dieu kien (thanh khoan, niem yet).
  S0 : chon loc: chi mua ma thoa dieu kien (1) [gia <= 80% dinh 252 phien] (va (2) neu co co tuc);
       von chua dung giu tien mat; moi thang giai ngan toi da cap x 1 don vi.
  S1 : nhu S0 nhung chi trong "vung giai doan": thi truong dang o pha xau (do lan rong B, 60/40) va B da
       giam >= 10 diem tu dinh cua pha, hoac trong 6 thang sau khi pha ket thuc.
Phi mua 0,15%; ban ket thuc 0,25%. Ma ngung giao dich giu o gia cuoi. Tien mat lai 0 (thu them 5%/nam).
Thanh khoan: trung vi gia tri khop lenh 126 phien >= 2 ty dong."""
import json, gzip, os, numpy as np, pandas as pd
D = os.path.dirname(os.path.abspath(__file__)) + "/"
ns = {"__file__": D + "analyze.py"}
exec(open(D + "analyze.py").read(), ns)
P, E, B, N, dates, codes, fi = ns["P"], ns["E"], ns["B"], ns["N"], ns["dates"], ns["codes"], ns["fi"]
rng = np.random.default_rng(20261207)
FEE_BUY, FEE_END = 0.0015, 0.0025
NV = fi.pivot(index="date", columns="code", values="nmvalue").reindex(dates).reindex(columns=codes)
LIQ = NV.rolling(126, min_periods=100).median() >= 2e9
s_ = pd.Series(dates, index=dates)
me_dates = s_.groupby([dates.year, dates.month]).last().values
pos = dates.get_indexer(pd.DatetimeIndex(me_dates))[:-1]          # thang cuoi chua co phien ke tiep
date_k = dates[pos]
Pf = P.ffill()
PX = P.iloc[pos + 1].values; PXf = Pf.iloc[pos + 1].values
rollmax = P.rolling(252, min_periods=200).max()
C1 = (P.iloc[pos] <= 0.8 * rollmax.iloc[pos]).values
ELIG = (E.iloc[pos] & LIQ.iloc[pos]).values & ~np.isnan(PX)
Bk, Nk = B.iloc[pos].values, N.iloc[pos].values

# vung giai doan theo B (60/40), thoi gian thuc
zone = np.zeros(len(pos), bool); bad = False; hi = 0.0; since = 99
for k in range(len(pos)):
    if date_k[k] < pd.Timestamp("2007-12-31") or Nk[k] < 50 or np.isnan(Bk[k]): continue
    b = Bk[k]; since += 1
    if not bad and b >= 0.6: bad, hi = True, b
    elif bad:
        hi = max(hi, b)
        if b <= 0.4: bad, since = False, 0
    zone[k] = (bad and b <= hi - 0.10) or (not bad and since <= 6)

def run(s, H, mode, cap, cond, zn, rf=0.0):
    g = (1 + rf) ** (1 / 12); cash = 0.0; sh = np.zeros(len(codes)); worst = 9.0; deployed = 0
    for j in range(H):
        k = s + j; cash = cash * g + 1.0
        el = ELIG[k]
        if mode == "D": sel, amt = el, min(cash, 1.0)
        else:
            sel = el & cond[k]
            if mode == "S1" and not zn[k]: sel = sel & False
            amt = min(cash, cap) if sel.any() else 0.0
        if sel.any() and amt > 0:
            sh[sel] += amt / sel.sum() * (1 - FEE_BUY) / PX[k][sel]; cash -= amt; deployed += amt
        val = np.where(sh > 0, sh * PXf[k], 0).sum() + cash
        worst = min(worst, val / (j + 1))
    ke = s + H
    stock = np.where(sh > 0, sh * PXf[ke], 0).sum()
    return (stock * (1 - FEE_END) + cash * g) / H, worst, cash * g / H

def summarize(wins, H, cond, cap=3.0, rf=0.0, placebo=0):
    out = {"so_cua_so": len(wins), "H": H, "cap": cap, "rf": rf}
    rows = []
    for s in wins:
        d = run(s, H, "D", 1, cond, zone, rf); a = run(s, H, "S0", cap, cond, zone, rf); b = run(s, H, "S1", cap, cond, zone, rf)
        r = {"s": s, "D": d[0], "S0": a[0], "S1": b[0], "wD": d[1], "wS0": a[1], "wS1": b[1], "cashS0": a[2], "cashS1": b[2],
             "zone_thang": int(zone[s:s + H].sum())}
        if placebo:
            zz = zone[s:s + H]; pl = []
            for _ in range(placebo):
                zp = zone.copy(); zp[s:s + H] = rng.permutation(zz); pl.append(run(s, H, "S1", cap, cond, zp, rf)[0])
            r["placebo"] = float(np.mean(pl)); r["p_placebo"] = float(np.mean(np.array(pl) >= b[0]))
        rows.append(r)
    R = pd.DataFrame(rows); R["date"] = date_k[R.s.values]
    for k in ("S0", "S1"):
        x = R[k] / R.D - 1
        out[k] = {"tb": round(float(x.mean()), 4), "trung_vi": round(float(x.median()), 4), "ti_le_hon_D": round(float((x > 0).mean()), 3),
                  "te_nhat": round(float(x.min()), 4), "tot_nhat": round(float(x.max()), 4),
                  "worst_tb": round(float(R["w" + k].mean()), 4), "tien_mat_cuoi_tb": round(float(R["cash" + k].mean()), 3)}
    out["D"] = {"wealth_tb": round(float(R.D.mean()), 4), "worst_tb": round(float(R.wD.mean()), 4)}
    out["zone_thang_tb"] = round(float(R.zone_thang.mean()), 2)
    if placebo:
        out["S1_vs_placebo"] = {"tb_chenh": round(float((R.S1 / R.placebo - 1).mean()), 4), "ti_le_hon_placebo": round(float((R.S1 > R.placebo).mean()), 3),
                                "p_tb": round(float(R.p_placebo.mean()), 3)}
    out["_rows"] = R
    return out

res = {"vung_giai_doan": [str(d.date()) for d in date_k[zone]]}
H = 36
w0 = int(np.argmax(date_k >= pd.Timestamp("2013-07-31"))); wins = [s for s in range(w0, len(pos) - H - 1) if zone[:s + 1].any()]
res["gia"] = {}
for cap in (1.0, 3.0, 1e9):
    for rf in (0.0, 0.05):
        r = summarize(wins, H, C1, cap, rf, placebo=60 if (cap == 3.0 and rf == 0.0) else 0)
        R = r.pop("_rows"); res["gia"]["cap=%g,rf=%g" % (cap, rf)] = r
        if cap == 3.0 and rf == 0.0:
            R["nam"] = R.date.dt.year
            sub = {}
            for a, b in ((2013, 2016), (2017, 2019), (2020, 2023)):
                m = R[(R.nam >= a) & (R.nam <= b)]
                sub["%d-%d" % (a, b)] = {"n": len(m), "S0_vs_D": round(float((m.S0 / m.D - 1).mean()), 4), "S1_vs_D": round(float((m.S1 / m.D - 1).mean()), 4)}
            res["gia_theo_giai_doan_bat_dau"] = sub
            res["gia_cua_so_dau_cuoi"] = [str(R.date.iloc[0].date()), str(R.date.iloc[-1].date())]
# co tuc
dv = pd.DataFrame(json.load(gzip.open(D + "div.json.gz", "rt")))
dv["ex"] = pd.to_datetime(dv.effectiveDate, errors="coerce"); dv = dv.dropna(subset=["ex", "dividend"]).drop_duplicates(["code", "ex", "dividend"])
CR = pd.read_csv(D + "close_raw.csv.gz", parse_dates=["date"]).pivot(index="date", columns="code", values="close").reindex(dates).ffill().reindex(columns=codes) * 1000
cr = CR.iloc[pos].values
TTM = np.zeros((len(pos), len(codes))); FWD = np.zeros_like(TTM); ci = {c: i for i, c in enumerate(codes)}
for k, t in enumerate(date_k):
    m = dv[(dv.ex > t - pd.Timedelta(days=365)) & (dv.ex <= t)].groupby("code").dividend.sum()
    f = dv[(dv.ex > t) & (dv.ex <= t + pd.Timedelta(days=365))].groupby("code").dividend.sum()
    for c, v in m.items():
        if c in ci: TTM[k, ci[c]] = v
    for c, v in f.items():
        if c in ci: FWD[k, ci[c]] = v
YLD = np.where(cr > 0, TTM / cr, 0.0)
res["co_tuc"] = {"nguon_tu": str(dv.ex[dv.ex >= "2022-01-01"].min().date()), "cua_so_hop_le_tu": "2023-01-31"}
k0 = int(np.argmax(date_k >= pd.Timestamp("2023-01-31")))
cnt = []
for k in range(k0, len(pos)):
    el = ELIG[k]; c1 = C1[k]
    cnt.append({"thang": str(date_k[k].date())[:7], "du_DK": int(el.sum()), "DK1": int((el & c1).sum()), "DK2_5": int((el & (YLD[k] >= 0.05)).sum()), "ca_hai": int((el & c1 & (YLD[k] >= 0.05)).sum()), "zone": bool(zone[k])})
res["so_ma_theo_thang"] = cnt
res["co_tuc_bt"] = {}
for thr in (0.04, 0.05, 0.06):
    cond = C1 & (YLD >= thr)
    for H2 in (12, 24):
        wins2 = [s for s in range(k0, len(pos) - H2 - 1)]
        if not wins2: continue
        r = summarize(wins2, H2, cond, 3.0, 0.0, placebo=0); r.pop("_rows")
        res["co_tuc_bt"]["%g%%,H=%d" % (thr * 100, H2)] = r
# co tuc duoc giu khong sau khi mua (bay co tuc cao)
sig = [(k, j) for k in range(k0, len(pos)) if date_k[k] <= pd.Timestamp("2025-12-31") for j in np.where(ELIG[k] & C1[k] & (YLD[k] >= 0.05))[0]]
if sig:
    t_, f_ = np.array([TTM[k, j] for k, j in sig]), np.array([FWD[k, j] for k, j in sig])
    res["bay_co_tuc"] = {"so_tin_hieu": len(sig), "so_ma": len({j for _, j in sig}), "giu_>=80%": round(float((f_ >= 0.8 * t_).mean()), 3), "khong_tra": round(float((f_ == 0).mean()), 3), "cat_<50%": round(float((f_ < 0.5 * t_).mean()), 3)}
json.dump(res, open(D + "backtest.json", "w"), indent=1, ensure_ascii=False)
