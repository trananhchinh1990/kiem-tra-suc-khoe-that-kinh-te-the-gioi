"""Kiem gia thiet cua Menh de 2 tren cac pha (do dai nguyen, thang).
Chay: python3 breadth/kiem_gia_thiet.py  -> breadth/kiem_gia_thiet.json
(1) NBU: V = ti le bo ba X_i > X_j + X_k; moc khong nho la phan phoi hinh hoc (khong nho).
(2) Weibull roi rac hoa theo thang, pha dang mo va pha dau (bi cat) chi cho can duoi.
(3) Doc lap/cung phan phoi: hoan vi. (4) Luc kiem dinh va do phu khi gia thiet sai. (5) Thu lui."""
import json, os, itertools, numpy as np
from scipy import optimize, stats
D = os.path.dirname(os.path.abspath(__file__)) + "/"
rng = np.random.default_rng(20261205)
pha = json.load(open(D + "pha.json"))["nguong"]

def triples(n):
    return np.array([(i, j, k) for i in range(n) for j, k in itertools.combinations(range(n), 2) if i not in (j, k)]).T

def V(X, T):  # X: (reps, n)
    i, j, k = T
    return (X[:, i] > X[:, j] + X[:, k]).mean(axis=1)

def nbu_test(x, reps=20000):
    x = np.asarray(x); T = triples(len(x)); v = V(x[None], T)[0]
    sim = rng.geometric(1 / x.mean(), (reps, len(x)))
    s = np.concatenate([V(c, T) for c in np.array_split(sim, 20)])
    return {"V": round(float(v), 4), "V_moc_trung_vi": round(float(np.median(s)), 4),
            "p_ung_ho_NBU": round(float((s <= v).mean()), 4), "p_bac_bo_NBU": round(float((s >= v).mean()), 4)}

def S(t, k, lam): return np.exp(-(np.maximum(t, 0) / lam) ** k)

def nll(th, exact, cens):
    k, lam = np.exp(th)
    p = S(exact - 1, k, lam) - S(exact, k, lam)   # D = ceil(W): k=1 la phan phoi hinh hoc
    return -(np.log(np.maximum(p, 1e-300)).sum() + np.log(np.maximum(S(cens - 1, k, lam), 1e-300)).sum())

def weibull(exact, cens):
    exact, cens = np.asarray(exact, float), np.asarray(cens, float)
    fit = optimize.minimize(nll, [0, np.log(exact.mean())], args=(exact, cens), method="Nelder-Mead",
                            options={"xatol": 1e-8, "fatol": 1e-10, "maxiter": 4000})
    def prof(lk):
        r = optimize.minimize_scalar(lambda ll: nll([lk, ll], exact, cens), bounds=(-2, 8), method="bounded")
        return r.fun - fit.fun - stats.chi2.ppf(0.95, 1) / 2
    khat = fit.x[0]
    lo = optimize.brentq(prof, khat - 3, khat); hi = optimize.brentq(prof, khat, khat + 3)
    return {"k": round(float(np.exp(khat)), 2), "ktc95": [round(float(np.exp(lo)), 2), round(float(np.exp(hi)), 2)],
            "lambda": round(float(np.exp(fit.x[1])), 2)}

def perm(x, f, reps=20000):
    obs = f(x); s = np.array([f(rng.permutation(x)) for _ in range(reps)])
    return {"gia_tri": round(float(obs), 3), "p_hai_phia": round(float((np.abs(s - s.mean()) >= abs(obs - s.mean()) - 1e-12).mean()), 4)}

lag1 = lambda x: stats.spearmanr(x[:-1], x[1:])[0]
trend = lambda x: stats.spearmanr(np.arange(len(x)), x)[0]

def backtest(dur, d_open, minpast=5):
    rows = []
    seq = dur + ([d_open] if d_open else [])
    for j in range(minpast, len(seq)):
        M = max(seq[:j]); Dj = seq[j]; mo = bool(d_open) and j == len(seq) - 1
        # can tai tuoi d la d + M; sai khi D > d + M, tuc cac tuoi d = 0..D-M-1
        rows.append({"pha": j + 1, "D": Dj, "M_truoc": M, "dang_mo": mo, "so_tuoi_can_sai": max(0, Dj - M), "so_tuoi": Dj})
    return rows

res = {}
for name, r in pha.items():
    dur = [c[2] for c in r["da_dong"]]; x = np.array(dur); d = r["d"] - 1
    first_cut = r["da_dong"][0][0] <= "2008-01"
    out = {"n": len(x), "do_dai": dur, "NBU": nbu_test(x), "NBU_bo_pha_dau": nbu_test(x[1:]),
           "weibull": weibull(x[1:], [x[0], d + 1]), "tu_tuong_quan_bac1": perm(x, lag1), "xu_the": perm(x, trend)}
    early = np.array([c[0] < "2016" for c in r["da_dong"]]); n1 = int(early.sum())
    out["hai_giai_doan"] = {"tb_truoc_2016": round(float(x[early].mean()), 2), "tb_sau_2016": round(float(x[~early].mean()), 2),
                            **perm(x, lambda y: y[:n1].mean() - y[n1:].mean())}
    out["bo_pha_dau"] = {"n": len(x) - 1, "dai_nhat": int(x[1:].max())}
    out["thu_lui"] = backtest(dur, d + 1)
    out["xu_the_ke_ca_pha_mo"] = perm(np.append(x, d + 1), trend)   # pha mo lay can duoi
    cb = {}
    for ten, y in (("giu_pha_dau", x), ("bo_pha_dau", x[1:])):
        n, M, m = len(y), int(y.max()), int((y > d).sum())
        cb[ten] = {"d": d, "n": n, "M": M, "md2_tong_toi_da": d + M, "md2_xs": "%d/%d" % (n, n + 1),
                   "md1_m": m, "md1_tong_toi_da": int(y.max()) if m else None, "md1_xs": "%d/%d" % (m, m + 1)}
    out["can_sua"] = cb
    res[name] = out

# Luc kiem dinh va do phu, n = 12 (bo pha dau), trung binh nhu so that 60/40, tuoi hien tai d
r = pha["60/40"]; x = np.array([c[2] for c in r["da_dong"]])[1:]; n, mean, d = len(x), x.mean(), r["d"] - 1
T = triples(n)
def sample(k, size):
    ED = lambda lam: S(np.arange(0, 20000), k, lam).sum()
    lam = optimize.brentq(lambda l: ED(l) - mean, 0.05, 100)
    return np.maximum(1, np.ceil(lam * rng.weibull(k, size))).astype(int)
g = rng.geometric(1 / mean, (20000, n)); s = np.concatenate([V(c, T) for c in np.array_split(g, 20)])
hi, lo = np.quantile(s, 0.95), np.quantile(s, 0.05)
power = {}
for k in (0.5, 0.7, 1.0, 1.5, 2.0):
    v = np.concatenate([V(c, T) for c in np.array_split(sample(k, (10000, n)), 10)])
    big = sample(k, (4_000_000, 1)).ravel(); tail = big[big > d]
    M = sample(k, (len(tail), n)).max(axis=1) if len(tail) < 400000 else sample(k, (400000, n)).max(axis=1)
    tail = tail[:len(M)]
    power[str(k)] = {"luc_phat_hien_vi_pham": round(float((v > hi).mean()), 3), "luc_ung_ho": round(float((v < lo).mean()), 3),
                     "do_phu_menh_de_2_tai_d": round(float((tail <= d + M).mean()), 3), "so_mau_D>d": int(len(tail))}
res["luc_va_do_phu"] = {"n": n, "trung_binh": round(float(mean), 2), "d": d, "moc_danh_nghia": round(n / (n + 1), 3), "theo_k": power}
# Luc cua phep kiem tu tuong quan: chuoi Gauss AR(1) bien doi sang bien do Weibull k=1.5
crit = np.quantile([abs(lag1(rng.permutation(x))) for _ in range(4000)], 0.95)
acp = {}
for rho in (0.3, 0.6):
    hit = 0
    for _ in range(3000):
        z = np.empty(n); z[0] = rng.standard_normal()
        for t in range(1, n): z[t] = rho * z[t - 1] + np.sqrt(1 - rho ** 2) * rng.standard_normal()
        y = np.maximum(1, np.ceil((mean - 0.5) / 0.9027 * (-np.log(stats.norm.sf(z))) ** (1 / 1.5)))
        hit += abs(lag1(y)) > crit
    acp[str(rho)] = round(hit / 3000, 3)
res["luc_tu_tuong_quan"] = acp
json.dump(res, open(D + "kiem_gia_thiet.json", "w"), indent=1)
