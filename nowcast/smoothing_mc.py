"""Mo phong Monte Carlo cho uoc luong do lam muot theta.

Mo hinh:
  y*_t = rho y*_{t-1} + eta_t                      (tang truong that)
  y_t  = theta y_{t-1} + (1-theta) y*_t + u_t      (so chinh thuc, bi lam muot)
  x_t  = lam y*_t + e_t                            (chi bao do doc lap)
Uoc luong:  theta_hat = (d_{-1} - d_1) / (d_0 - d_2),  d_m = cov(y_t, x_{t+m}).
"""
import json, numpy as np

rng = np.random.default_rng(42)


def simulate(T, theta, rho=0.6, lam=1.0, s_u=0.3, s_e=0.8, e_ar=0.0, lead=0.0, burn=200):
    n = T + burn
    eta = rng.standard_normal(n); ys = np.zeros(n)
    e = np.zeros(n); ee = rng.standard_normal(n) * s_e
    for t in range(1, n):
        ys[t] = rho * ys[t - 1] + eta[t]
        e[t] = e_ar * e[t - 1] + ee[t]
    x = lam * ys + e
    if lead:  # vi pham gia thiet: GDP that phan ung voi chi bao cua quy truoc
        ys2 = ys.copy(); ys2[1:] += lead * x[:-1]; ys = ys2
    y = np.zeros(n); u = rng.standard_normal(n) * s_u
    for t in range(1, n):
        y[t] = theta * y[t - 1] + (1 - theta) * ys[t] + u[t]
    return y[burn:], x[burn:]


def d(y, x, m):
    y = y - y.mean(); x = x - x.mean(); T = len(y)
    if m >= 0:
        return float(np.dot(y[:T - m], x[m:]) / T)
    return float(np.dot(y[-m:], x[:T + m]) / T)


def theta_hat(y, x):
    return (d(y, x, -1) - d(y, x, 1)) / (d(y, x, 0) - d(y, x, 2))


def block_boot_t(y, x, B=300, L=4):
    """Kiem dinh H0: d_{-1} = d_1 bang bootstrap khoi (khoi dai L) cho N = d_{-1} - d_1."""
    T = len(y); N = d(y, x, -1) - d(y, x, 1); vals = []
    nb = int(np.ceil(T / L))
    for _ in range(B):
        st = rng.integers(0, T - L + 1, nb); idx = np.concatenate([np.arange(s, s + L) for s in st])[:T]
        vals.append(d(y[idx], x[idx], -1) - d(y[idx], x[idx], 1))
    return N / np.std(vals)


res = {"mo_ta": "rho=0,6; lambda=1; sd(u)=0,3; sd(e)=0,8; 2000 lan lap moi o"}
rows = []
for T in (55, 200, 1000):
    for th in (0.0, 0.3, 0.6):
        est = np.array([theta_hat(*simulate(T, th)) for _ in range(2000)])
        rows.append({"T": T, "theta": th, "trung_binh": round(float(est.mean()), 3), "trung_vi": round(float(np.median(est)), 3),
                     "do_lech_chuan": round(float(est.std()), 3), "p5_p95": [round(float(np.quantile(est, .05)), 3), round(float(np.quantile(est, .95)), 3)]})
res["uoc_luong"] = rows

# kiem dinh H0: theta = 0 (co lam muot hay khong), T = 55
pw = []
for th in (0.0, 0.2, 0.4, 0.6):
    rej = np.mean([abs(block_boot_t(*simulate(55, th), B=200)) > 1.645 for _ in range(400)])
    pw.append({"theta": th, "ty_le_bac_bo_muc_10pct": round(float(rej), 3)})
res["kiem_dinh_T55"] = pw

# do vung: sai so e tu tuong quan (khong vi pham gia thiet) va vi pham gia thiet dong thoi
rob = []
for lab, kw in (("e tự tương quan 0,7 (không vi phạm)", {"e_ar": 0.7}),
                ("GDP thật phản ứng với chỉ báo quý trước, hệ số 0,3 (vi phạm A4)", {"lead": 0.3})):
    for th in (0.0, 0.4):
        est = np.array([theta_hat(*simulate(1000, th, **kw)) for _ in range(1000)])
        rob.append({"tinh_huong": lab, "theta": th, "trung_binh": round(float(est.mean()), 3), "do_lech_chuan": round(float(est.std()), 3)})
res["do_vung_T1000"] = rob

# vi du so trong chuong: theta=0,5; rho=0,6; lambda=1; gamma0=1
A = 0.5; k = 1 - 0.5 * 0.6
dd = {"d0": A / k, "d1": A * 0.6 / k, "d2": A * 0.36 / k, "dm1": A * (0.5 + 0.6 - 0.5 * 0.36) / k}
dd["theta"] = (dd["dm1"] - dd["d1"]) / (dd["d0"] - dd["d2"])
res["vi_du_so"] = {k2: round(v, 4) for k2, v in dd.items()}
json.dump(res, open("smoothing_mc.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps(res, ensure_ascii=False, indent=1))
