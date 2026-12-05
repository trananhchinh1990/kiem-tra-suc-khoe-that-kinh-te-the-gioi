"""Gop pha cua nhieu thi truong (chi so co phieu OECD, binh quan thang), quy tac 20/20.
Chay: python3 breadth/gop.py -> breadth/gop.json, breadth/pha_the_gioi.csv"""
import json, os, itertools, numpy as np, pandas as pd
from scipy import optimize, stats
D = os.path.dirname(os.path.abspath(__file__)) + "/"
rng = np.random.default_rng(20261205)
W = json.load(open(D + "world.json"))["oecd"]
mi = lambda s: int(s[:4]) * 12 + int(s[5:7]) - 1
ym = lambda i: "%d-%02d" % (i // 12, i % 12 + 1)

def phases(t, p, d=0.2):
    out, bad, ref, s = [], False, p[0], None
    for i, x in zip(t, p):
        if not bad:
            ref = max(ref, x)
            if x <= (1 - d) * ref: bad, ref, s = True, x, i
        else:
            ref = min(ref, x)
            if x >= (1 + d) * ref: out.append((s, i, i - s, True)); bad, ref = False, x
    if bad: out.append((s, t[-1], t[-1] - s, False))
    return out

def loc_tho(t, p):
    """Bo doan dau ma nguon lam tron qua tho: trong cua so 5 nam, buoc thay doi nho nhat khac 0 lon hon 1% gia tri."""
    p = np.asarray(p, float); last = -1
    for i in range(len(p)):
        w = np.abs(np.diff(p[max(0, i - 30): i + 31])); w = w[w > 0]
        if p[i] <= 0 or len(w) == 0 or w.min() / p[i] > 0.01: last = i
    return t[last + 1:], list(p[last + 1:]), last + 1

rows, gaps, cat = [], {}, {}
for c, v in W.items():
    if c.startswith("EA"): continue          # tong hop khu vuc, trung voi cac nuoc
    t = sorted(mi(k) for k in v["thang"]); p = [v["thang"][ym(i)] for i in t]
    t, p, bo = loc_tho(t, p)
    if bo: cat[c] = [bo, ym(t[0])]
    g = int((np.diff(t) > 1).sum())
    if g: gaps[c] = g
    for s, e, n, done in phases(t, p): rows.append((c, s, e, n, done))
F = pd.DataFrame(rows, columns=["nuoc", "bd", "kt", "D", "dong"])
F.assign(bd=F.bd.map(ym), kt=F.kt.map(ym)).to_csv(D + "pha_the_gioi.csv", index=False)
C = F[F.dong]
res = {"so_nuoc": F.nuoc.nunique(), "so_pha": len(F), "so_dong": len(C), "so_mo": int((~F.dong).sum()), "lo_hong": gaps, "doan_bo_vi_lam_tron": cat,
       "do_dai": {k: float(np.quantile(C.D, q)) for k, q in (("q25", .25), ("q50", .5), ("q75", .75), ("q90", .9), ("max", 1))},
       "tb": round(float(C.D.mean()), 2)}

# Kaplan-Meier (tinh ca pha dang mo)
def km(x, done):
    t = np.arange(0, int(x.max()) + 1); S = np.ones(len(t)); s = 1.0
    for u in t[1:]:
        risk = (x >= u).sum(); ev = ((x == u) & done).sum()
        if risk: s *= 1 - ev / risk
        S[u] = s
    return S
def ratios(f, ds=(3, 6, 8, 12, 18, 24), ts=(3, 6, 12, 24, 36)):
    S = km(f.D.values, f.dong.values); L = len(S)
    return {(d, t): (S[d + t] / S[d]) / S[t] for d in ds for t in ts if d + t < L and S[d] > 0 and S[t] > 0}

def weib(f):
    x, done = f.D.values.astype(float), f.dong.values
    def nll(th):
        k, lam = np.exp(th); S = lambda u: np.exp(-(np.maximum(u, 0) / lam) ** k)
        return -(np.log(np.maximum(S(x[done] - 1) - S(x[done]), 1e-300)).sum() + np.log(np.maximum(S(x[~done] - 1), 1e-300)).sum())
    r = optimize.minimize(nll, [0, np.log(x.mean())], method="Nelder-Mead", options={"xatol": 1e-6, "maxiter": 2000})
    return float(np.exp(r.x[0]))

# Bootstrap theo khoi: theo nuoc, va theo khoi lich 5 nam cua ngay bat dau (khung hoang dong thoi)
F["khoi"] = F.bd // 60
def boot(key, stat, B=600):
    groups = [g for _, g in F.groupby(key)]
    return np.array([stat(pd.concat([groups[i] for i in rng.integers(0, len(groups), len(groups))])) for _ in range(B)])
ci = lambda a: [round(float(np.nanquantile(a, .025)), 2), round(float(np.nanquantile(a, .975)), 2)]
res["weibull_k"] = {"gop": round(weib(F), 2), "ktc_theo_nuoc": ci(boot("nuoc", weib)), "ktc_theo_khoi": ci(boot("khoi", weib))}
per = {c: weib(g) for c, g in F.groupby("nuoc") if g.dong.sum() >= 5}
res["weibull_k_tung_nuoc"] = {"so_nuoc": len(per), "trung_vi": round(float(np.median(list(per.values()))), 2), "so_k_duoi_1": int(sum(v < 1 for v in per.values()))}
R = ratios(F)
c_d = {}
for d in (3, 6, 8, 12, 18, 24):
    keys = [k for k in R if k[0] == d]
    f_c = lambda f, d=d: max([v for k, v in ratios(f, ds=(d,)).items()] or [np.nan])
    c_d[d] = {"c_mu": round(float(f_c(F)), 2), "ktc_theo_khoi": ci(boot("khoi", f_c, 400)),
              "ti_so_theo_t": {str(k[1]): round(float(R[k]), 2) for k in keys}}
res["c_menh_de_3"] = c_d

# Phu thuoc dong thoi: log do dai co cum theo nam bat dau? (hoan vi)
y = np.log(C.D.values); yr = (C.bd // 12).values
def between(v): s = pd.Series(v).groupby(yr); return float((s.size() * (s.mean() - v.mean()) ** 2).sum() / ((v - v.mean()) ** 2).sum())
obs = between(y); sim = np.array([between(rng.permutation(y)) for _ in range(2000)])
res["phu_thuoc"] = {"ti_le_phuong_sai_giua_nam": round(obs, 3), "moc_neu_doc_lap": round(float(sim.mean()), 3), "p": round(float((sim >= obs).mean()), 4)}
res["pha_theo_nam_bd_top"] = {int(k): int(v) for k, v in C.groupby(C.bd // 12).size().sort_values(ascending=False).head(6).items()}

# Thu theo thoi gian thuc: can d + Q, Q = thong ke thu tu k=ceil(level*(n+1)) cua cac pha CAC NUOC KHAC da dong truoc thoi diem du bao
def backtest(frame, level, ages=(0, 3, 6, 12), minn=30):
    out = []
    for r in frame.itertuples():
        for d in ages:
            if r.D <= d: continue
            past = C[(C.kt <= r.bd + d) & (C.nuoc != r.nuoc)].D.values
            n = len(past); k = int(np.ceil(level * (n + 1) - 1e-9))
            if n < minn or k > n: continue
            bound = d + np.sort(past)[k - 1]
            if r.dong or r.D > bound: out.append((r.nuoc, r.bd, r.bd // 60, d, int(bound - d), bool(r.D <= bound)))
            else: out.append((r.nuoc, r.bd, r.bd // 60, d, int(bound - d), None))
    return pd.DataFrame(out, columns=["nuoc", "bd", "khoi", "d", "Q", "dung"])
bt = {}
for level in (0.8, 0.9):
    T = backtest(F, level)
    for d, g in T.groupby("d"):
        h = g.dropna(subset=["dung"]).copy(); h["dung"] = h.dung.astype(float)
        blocks = [b.dung.values for _, b in h.groupby("khoi")]
        bs = [np.concatenate([blocks[i] for i in rng.integers(0, len(blocks), len(blocks))]).mean() for _ in range(2000)]
        by = h.groupby("khoi").dung.mean()
        bt["%d%% d=%d" % (level * 100, d)] = {"so": len(h), "chua_biet": int(g.dung.isna().sum()), "do_phu": round(float(h.dung.mean()), 3),
            "ktc_theo_khoi": ci(bs), "khoi_te_nhat": [ym(int(by.idxmin()) * 60), round(float(by.min()), 2), int((h.khoi == by.idxmin()).sum())],
            "Q_cuoi": int(g.sort_values("bd").Q.iloc[-1])}
res["thu_thoi_gian_thuc"] = bt

# Q gop tren toan bo pha da dong (hom nay) va Viet Nam theo chi so VN-Index (chi de doi chieu)
def Q(x, level): x = np.sort(x); k = int(np.ceil(level * (len(x) + 1) - 1e-9)); return int(x[k - 1])
res["Q_hom_nay"] = {"80": Q(C.D.values, .8), "90": Q(C.D.values, .9), "n": len(C)}
vn = json.load(open(D + "../trend/vnindex_month.json"))["nguon"]["dnse"]["thang"]
t = sorted(mi(k) for k in vn); pv = phases(t, [vn[ym(i)] for i in t])
res["vnindex"] = {"do_dai": [p[2] for p in pv if p[3]], "tb": round(float(np.mean([p[2] for p in pv if p[3]])), 1),
                  "phan_vi_trong_the_gioi": [round(float((C.D <= p[2]).mean()), 2) for p in pv if p[3]]}
res["vnindex"]["p_Mann_Whitney"] = round(float(stats.mannwhitneyu(res["vnindex"]["do_dai"], C.D.values).pvalue), 3)

# Menh de 4 (theo dot): K dot hoan doi duoc, moi dot lay pha dai nhat. Do lon cua can neu dot = khoi lich 5 nam
M = C.groupby("khoi" if "khoi" in C else C.bd // 60).D.max() if "khoi" in C else C.groupby(C.bd // 60).D.max()
res["menh_de_4"] = {"so_dot": int(len(M)), "max_moi_dot": [int(v) for v in M.values], "dau_dot": [ym(int(k) * 60) for k in M.index]}
# Mo phong kiem Menh de 4 duoi cu soc chung manh: 20 thi truong, K = 12 dot
K, J = 12, 20
def sim(rho, reps=100000):
    common = rng.standard_normal((reps, K + 1, 1))
    z = np.sqrt(rho) * common + np.sqrt(1 - rho) * rng.standard_normal((reps, K + 1, J))
    x = np.ceil(10 * (-np.log(stats.norm.sf(z))) ** (1 / 1.5))
    new = x[:, K, 0]
    return {"theo_dot_max": round(float((new <= x[:, :K].reshape(reps, -1).max(1)).mean()), 4),
            "gop_ngay_tho_q90_cung_dot": None}
res["mo_phong_md4"] = {str(r): sim(r, 40000)["theo_dot_max"] for r in (0.0, 0.5, 0.9)}
res["mo_phong_md4"]["moc"] = round(K / (K + 1), 4)
json.dump(res, open(D + "gop.json", "w"), indent=1)

# Sai lech mau nho cua k theo tung nuoc neu that su khong nho
gs = [g for _, g in F.groupby("nuoc") if g.dong.sum() >= 5]
meds = [np.median([weib(pd.DataFrame({"D": rng.geometric(1 / g.D.mean(), len(g)), "dong": g.dong.values})) for g in gs]) for _ in range(60)]
res["weibull_k_tung_nuoc"]["trung_vi_neu_khong_nho"] = [round(float(np.mean(meds)), 2), round(float(np.quantile(meds, .975)), 2)]
y = np.log(C.D.values); lab = C.nuoc.values
def bw(l): s = pd.Series(y).groupby(l); return float((s.size() * (s.mean() - y.mean()) ** 2).sum() / ((y - y.mean()) ** 2).sum())
sim = [bw(rng.permutation(lab)) for _ in range(1000)]
res["khac_biet_giua_nuoc"] = {"ti_le_phuong_sai": round(bw(lab), 3), "moc_ngau_nhien": round(float(np.mean(sim)), 3), "p": round(float(np.mean(np.array(sim) >= bw(lab))), 4)}
res["pha_1_thang"] = {"so": int((C.D == 1).sum()), "tren": len(C)}
json.dump(res, open(D + "gop.json", "w"), indent=1)
