"""Mo phong Monte Carlo kiem chung Dinh ly 1, Menh de 2 va Bo de 3.

Mo hinh: G > 0 (tang truong qua khu), S | G ~ Bernoulli(p(G)), p(g) = logistic(a + b g),
I doc lap voi (G, S), log I ~ N(mu, sigma^2), X = I / G (ICOR).
Khi do H(g1, g0) = P(I1/I0 > g1/g0) = 1 - Phi( log(g1/g0) / (sqrt(2) sigma) ),
nen AUC ly thuyet = int int H dnu1 dnu0 tinh duoc bang cau phuong (Dinh ly 1, cong thuc (3)).
"""
import json, numpy as np
from scipy.stats import norm
from scipy.special import expit
from auc_tools import auc, auc_strat

rng = np.random.default_rng(20261204)
N = 200_000
SIG = 0.25


def draw_G(n):
    return 0.5 + rng.gamma(4.0, 1.2, n)  # G > 0, trung binh khoang 5,3


def theory_auc(a, b, sigma=SIG, m=4000):
    """AUC ly thuyet duoi (A1)-(A3): tich phan so tren luoi phan vi cua G."""
    g = 0.5 + np.random.default_rng(1).gamma(4.0, 1.2, m)
    p = expit(a + b * g)
    w1 = p / p.sum(); w0 = (1 - p) / (1 - p).sum()
    H = 1 - norm.cdf(np.log(g[:, None] / g[None, :]) / (np.sqrt(2) * sigma))
    return float(w1 @ H @ w0)


res = {}

# E1-E2: (A1) dung; tang dan cuong do hoi quy ve trung binh b
rows = []
for b in (0.0, 0.15, 0.3, 0.5, 0.8):
    a = -1.5 - b * 5.3
    G = draw_G(N); S = rng.random(N) < expit(a + b * G)
    I = np.exp(np.log(25) + SIG * rng.standard_normal(N)); X = I / G
    rows.append({"b": b, "ty_le_su_kien": round(float(S.mean()), 3), "auc_tho": round(auc(X, S), 4),
                 "auc_ly_thuyet": round(theory_auc(a, b), 4), "auc_phan_tang_5": round(auc_strat(X, S, G, 5), 4),
                 "auc_phan_tang_50": round(auc_strat(X, S, G, 50), 4)})
res["E1_E2_gia_thiet_A1_dung"] = rows

# E3: Menh de 2 - I CO thong tin (I cao hon truoc khi cham lai) nhung AUC tho van < 1/2
rows = []
b = 0.5; a = -1.5 - b * 5.3
for kappa in (0.0, 0.05, 0.10, 0.20, 0.40):
    G = draw_G(N); S = rng.random(N) < expit(a + b * G)
    I = np.exp(np.log(25) + SIG * rng.standard_normal(N) + kappa * S); X = I / G
    rows.append({"kappa": kappa, "auc_tho": round(auc(X, S), 4), "auc_phan_tang_50": round(auc_strat(X, S, G, 50), 4),
                 "auc_cua_I_rieng": round(auc(I, S), 4)})
res["E3_I_co_thong_tin"] = rows

# E4: Bo de 3 - sai lech phan tang theo do rong tang h. Dung G ~ U[2,10] de moi tang rong dung h = 8/k.
b = 0.5; a = -1.5 - b * 6.0
NN = 4_000_000
G = rng.uniform(2, 10, NN); S = rng.random(NN) < expit(a + b * G)
I = np.exp(np.log(25) + SIG * rng.standard_normal(NN)); X = I / G
rows = []
for k in (2, 4, 8, 16, 32):
    edges = np.linspace(2, 10, k + 1); grp = np.clip(np.searchsorted(edges[1:-1], G, side="right"), 0, k - 1)
    num = den = 0.0
    for j in range(k):
        m = grp == j; n1 = int(S[m].sum()); n0 = int(m.sum()) - n1
        num += auc(X[m], S[m]) * n1 * n0; den += n1 * n0
    rows.append({"so_tang": k, "h": 8 / k, "sai_lech": round(0.5 - num / den, 6)})
# sai so Monte Carlo cua AUC ~ 0,5/sqrt(min(n1,n0)) / sqrt(3) ~ 3e-4; chi khop doan sai lech >> 3e-4
fit = [r for r in rows if r["sai_lech"] > 3e-3]
sl = float(np.polyfit(np.log([r["h"] for r in fit]), np.log([r["sai_lech"] for r in fit]), 1)[0])
res["E4_sai_lech_phan_tang"] = {"G": "U[2,10]", "bang": rows, "do_doc_log_log": round(sl, 2), "so_diem_khop": len(fit)}

json.dump(res, open("montecarlo.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps(res, ensure_ascii=False, indent=1))
