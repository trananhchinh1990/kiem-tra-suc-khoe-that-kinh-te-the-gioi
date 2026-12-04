"""Doi chieu Dinh ly 1 voi so lieu that World Bank (chay tren GitHub Actions).

Quan sat (c, t): G5 = tang truong binh quan t-4..t (mau so ICOR), I5 = dau tu/GDP binh quan t-4..t,
X = I5 / G5 (chi giu G5 > 0,5 nhu backtest2.py), S = 1 neu tang truong binh quan t+1,t+2 thap hon
binh quan t-2..t tu 2 diem % tro len; bo moi cua so cham 2020-2021.

Kiem:
 (A2)  ty le S theo thap phan vi G5 co tang dan khong.
 (ii)  AUC tho quan sat so voi AUC du bao duoi (A1): hoan vi I5 doc lap voi (G5, S)
       (uoc luong thuc nghiem cua cong thuc (3) trong chuong).
 (i)   AUC phan tang theo chinh G5 voi k = 5, 10, 20 tang: phai <= 1/2 va tien ve 1/2 (Bo de 3).
 (A1)  AUC cua rieng I5 trong cac tang G5: do truc tiep phan thong tin cua dau tu.
"""
import json, sys, datetime, urllib.request
import numpy as np
from auc_tools import auc, auc_strat, cluster_boot

WB = "https://api.worldbank.org/v2/"
Y1 = datetime.date.today().year
BAD = (2020, 2021)


def get(url):
    for _ in range(4):
        try:
            with urllib.request.urlopen(url, timeout=120) as r:
                return json.load(r)
        except Exception as e:
            print("thu lai", e, file=sys.stderr)
    raise RuntimeError(url)


def panel(ind, econ):
    d, page = {}, 1
    while True:
        m, rows = get(f"{WB}country/all/indicator/{ind}?format=json&per_page=20000&page={page}&date=1985:{Y1}")
        for r in rows or []:
            if r["value"] is not None and r["countryiso3code"] in econ:
                d.setdefault(r["countryiso3code"], {})[int(r["date"])] = r["value"]
        if page >= m["pages"]:
            return d
        page += 1


def mean(d, ys):
    v = [d.get(y) for y in ys]
    return None if None in v else sum(v) / len(v)


meta = get(WB + "country?format=json&per_page=400")[1]
econ = {c["id"] for c in meta if c["region"]["value"] != "Aggregates"}
GR, INV = panel("NY.GDP.MKTP.KD.ZG", econ), panel("NE.GDI.TOTL.ZS", econ)

rows = []
for c in sorted(econ):
    g, iv = GR.get(c, {}), INV.get(c, {})
    for t in range(1995, Y1):
        if any(t - 4 <= b <= t + 2 for b in BAD):
            continue
        G5, I5 = mean(g, range(t - 4, t + 1)), mean(iv, range(t - 4, t + 1))
        p3, f2 = mean(g, range(t - 2, t + 1)), mean(g, (t + 1, t + 2))
        if None in (G5, I5, p3, f2) or G5 <= 0.5:
            continue
        rows.append((c, t, G5, I5, p3, 1 if f2 - p3 <= -2 else 0))

C = np.array([r[0] for r in rows]); T = np.array([r[1] for r in rows])
G5 = np.array([r[2] for r in rows]); I5 = np.array([r[3] for r in rows]); P3 = np.array([r[4] for r in rows])
S = np.array([r[5] for r in rows]); X = I5 / G5
rng = np.random.default_rng(7)
out = {"tao_luc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "n": int(len(S)),
       "so_nuoc": int(len(set(C))), "ty_le_su_kien": round(float(S.mean()), 4)}

# (A2) ty le su kien theo thap phan vi G5
q = np.quantile(G5, np.linspace(0, 1, 11)); grp = np.clip(np.searchsorted(q[1:-1], G5, side="right"), 0, 9)
rates = [round(float(S[grp == j].mean()), 3) for j in range(10)]
out["A2_ty_le_theo_thap_phan_vi_G5"] = rates
out["A2_so_cap_ke_tang"] = int(sum(rates[j + 1] >= rates[j] for j in range(9)))

# (ii) AUC tho quan sat va du bao duoi (A1)
out["auc_tho_quan_sat"] = round(auc(X, S), 4)
out["auc_tho_KTC90"] = [round(v, 4) for v in cluster_boot(lambda ii: auc(X[ii], S[ii]), C, B=400, seed=1)]
perm_all = [auc(rng.permutation(I5) / G5, S) for _ in range(500)]
perm_yr = []
for _ in range(500):
    Ip = I5.copy()
    for y in np.unique(T):
        m = T == y; Ip[m] = rng.permutation(I5[m])
    perm_yr.append(auc(Ip / G5, S))
out["auc_du_bao_A1_hoan_vi_toan_bo"] = {"trung_binh": round(float(np.mean(perm_all)), 4), "p5_p95": [round(float(np.quantile(perm_all, .05)), 4), round(float(np.quantile(perm_all, .95)), 4)]}
out["auc_du_bao_A1_hoan_vi_trong_nam"] = {"trung_binh": round(float(np.mean(perm_yr)), 4), "p5_p95": [round(float(np.quantile(perm_yr, .05)), 4), round(float(np.quantile(perm_yr, .95)), 4)]}

# (i) + Bo de 3: phan tang theo chinh G5
out["auc_phan_tang_theo_G5"] = {str(k): round(auc_strat(X, S, G5, k), 4) for k in (5, 10, 20, 40)}
out["auc_phan_tang_theo_G5_k20_KTC90"] = [round(v, 4) for v in cluster_boot(lambda ii: auc_strat(X[ii], S[ii], G5[ii], 20), C, B=300, seed=2)]
# Doi chung voi backtest2: phan tang theo tang truong 3 nam (bien thay the, khong phai mau so)
out["auc_phan_tang_theo_P3_k5"] = round(auc_strat(X, S, P3, 5), 4)

# (A1) phan thong tin rieng cua dau tu, trong cac tang G5
out["auc_I5_phan_tang_G5_k20"] = round(auc_strat(I5, S, G5, 20), 4)
out["auc_I5_phan_tang_G5_k20_KTC90"] = [round(v, 4) for v in cluster_boot(lambda ii: auc_strat(I5[ii], S[ii], G5[ii], 20), C, B=300, seed=3)]
out["auc_I5_tho"] = round(auc(I5, S), 4)

json.dump(out, open("real_icor.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps(out, ensure_ascii=False, indent=1))
