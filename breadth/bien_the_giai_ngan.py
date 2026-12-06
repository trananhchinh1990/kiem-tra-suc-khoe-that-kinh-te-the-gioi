"""Thu cac bien the quy tac giai ngan (khai bao truoc): vung giai doan + ca thi truong; + bo loc on dinh; co tuc khong loc gia.
Chay: python3 breadth/bien_the_giai_ngan.py -> breadth/bien_the_giai_ngan.json"""
import json, os, numpy as np, pandas as pd
D_ = os.path.dirname(os.path.abspath(__file__)) + "/"
g = {"__file__": D_ + "backtest.py", "__name__": "bt"}
exec(open(D_ + "backtest.py").read(), g)
summarize, ELIG, zone, P, pos, date_k, C1, YLD, k0, np_ = g["summarize"], g["ELIG"], g["zone"], g["P"], g["pos"], g["date_k"], g["C1"], g["YLD"], g["k0"], np
H = 36
w0 = int(np.argmax(date_k >= pd.Timestamp("2013-07-31"))); wins = [s for s in range(w0, len(pos) - H - 1) if zone[:s + 1].any()]
ALL = np.ones_like(C1)
lo126 = P.rolling(126, min_periods=100).min().iloc[pos].values
STAB = C1 & (P.iloc[pos].values >= 1.10 * lo126)
out = {}
def keep(r): r.pop("_rows", None); return r
for name, cond in (("tat_ca_thi_truong", ALL), ("xa_dinh20_va_on_dinh", STAB)):
    for cap in (1.0, 3.0):
        for rf in (0.0, 0.05):
            out["%s|cap=%g|rf=%g" % (name, cap, rf)] = keep(summarize(wins, H, cond, cap, rf, placebo=60 if (cap == 3.0 and rf == 0.0) else 0))
# co tuc khong loc gia, tu 2023
for thr in (0.05,):
    cond = YLD >= thr
    for H2 in (12, 24):
        w2 = [s for s in range(k0, len(pos) - H2 - 1)]
        out["co_tuc>=%g%%|H=%d" % (thr * 100, H2)] = keep(summarize(w2, H2, cond, 3.0, 0.0))
json.dump(out, open(D_ + "bien_the_giai_ngan.json", "w"), indent=1)
for k, v in out.items():
    print(k, v["so_cua_so"], "S0", v["S0"]["tb"], "S1", v["S1"]["tb"], "S1>D", v["S1"]["ti_le_hon_D"], "worst", v["S1"]["worst_tb"], "/", v["D"]["worst_tb"], "cash", v["S1"]["tien_mat_cuoi_tb"], v.get("S1_vs_placebo"))
