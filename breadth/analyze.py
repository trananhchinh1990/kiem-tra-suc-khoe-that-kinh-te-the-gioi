"""Do lan rong B(t) cua pha xau tren HOSE, bang pha, va can theo menh de 1-2.
Chay: python3 breadth/analyze.py  -> breadth/B_thang.csv, breadth/pha.json
Quy tac: tung ma vao pha xau khi giam 20% tu dinh, thoat khi hoi 20% tu day (gia SSI dieu chinh, theo ngay).
Tap U(t): dang o HOSE, co hon 250 phien lich su, co khop lenh >= 60% trong 126 phien truoc.
Truoc 2013 khong co san theo ngay: dung san o ban ghi finfo dau tien (xap xi)."""
import json, os, numpy as np, pandas as pd
D = os.path.dirname(os.path.abspath(__file__)) + "/"
fi = pd.read_csv(D + "finfo.csv.gz", parse_dates=["date"])
ss = pd.read_csv(D + "ssi.csv.gz", parse_dates=["date"]).drop_duplicates(["code", "date"], keep="last")
meta = json.load(open(D + "meta.json"))["meta"]
dates = pd.DatetimeIndex(sorted(ss.date.unique()))
wide = lambda df, col: df.pivot(index="date", columns="code", values=col).reindex(dates)
P, V = wide(ss, "close"), wide(ss, "volume")
codes = P.columns
HO = wide(fi.assign(h=(fi.floor == "HOSE").astype(float)), "h").reindex(columns=codes).ffill(limit=130) == 1
first = fi.sort_values("date").groupby("code").floor.first()
MEM = HO.copy()
for c in codes:
    MEM.loc[dates < "2013-01-01", c] = first.get(c, meta[c]["floor"]) == "HOSE"

def zstate(p, d=0.2):
    out = np.full(len(p), np.nan); bad = False; ref = None
    for i, x in enumerate(p):
        if np.isnan(x):
            if ref is not None: out[i] = bad
            continue
        if ref is None: ref = x
        elif not bad:
            ref = max(ref, x)
            if x <= (1 - d) * ref: bad, ref = True, x
        else:
            ref = min(ref, x)
            if x >= (1 + d) * ref: bad, ref = False, x
        out[i] = bad
    return out

Z = pd.DataFrame({c: zstate(P[c].values) for c in codes}, index=dates)
age = P.notna().cummax().cumsum()
traded = (P.notna() & (V > 0)).astype(float).rolling(126, min_periods=1).mean()
E = MEM & (age > 250) & (traded >= 0.6) & Z.notna()
N = E.sum(axis=1)
B = Z.where(E).sum(axis=1) / N.where(N > 0)
bm, nm = B.resample("ME").last(), N.resample("ME").last()
start = nm[nm >= 50].index[0]
months = lambda a, b: (b.year - a.year) * 12 + b.month - a.month
res = {"bat_dau": str(start.date()), "ngay_cuoi": str(dates[-1].date()), "B_cuoi": round(float(B.iloc[-1]), 3), "N_cuoi": int(N.iloc[-1]), "nguong": {}}
for hi, lo in ((0.6, 0.4), (0.5, 0.3), (0.7, 0.5)):
    bad, closed, s = False, [], None
    for t, v in bm[start:].items():
        if not bad and v >= hi: bad, s = True, t
        elif bad and v <= lo: bad = False; closed.append((s.strftime("%Y-%m"), t.strftime("%Y-%m"), months(s, t)))
    n = len(closed); dur = [c[2] for c in closed]
    r = {"da_dong": closed, "n": n, "dai_nhat": max(dur)}
    if bad:
        d = months(s, bm.index[-1]); m = sum(x > d for x in dur)
        r.update(dang_mo=s.strftime("%Y-%m"), d=d, m=m, can_md1=(max(dur) - d if m else None), xs_md1=round(m / (m + 1), 3),
                 can_md2_them=max(dur), xs_md2=round(n / (n + 1), 3))
    res["nguong"]["%d/%d" % (hi * 100, lo * 100)] = r
pd.DataFrame({"N": nm, "B": bm.round(4)})[start:].to_csv(D + "B_thang.csv", index_label="thang")
json.dump(res, open(D + "pha.json", "w"), indent=1)
