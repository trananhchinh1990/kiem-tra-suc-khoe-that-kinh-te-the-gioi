"""Tach tac dong cua bo loc 're' (gia <= 80% dinh 252 phien): so S0 voi DCA va voi nhom ngau nhien cung so ma moi thang."""
import json, numpy as np, pandas as pd, os
D_ = os.path.dirname(os.path.abspath(__file__)) + "/"
src = open(D_ + "backtest.py").read().split("res = {")[0]
exec(src)
H = 36; cap = 3.0
w0 = int(np.argmax(date_k >= pd.Timestamp("2013-07-31"))); wins = [s for s in range(w0, len(pos) - H - 1) if zone[:s + 1].any()]
rg = np.random.default_rng(11)
def run2(s, mode):
    cash = 0.0; sh = np.zeros(len(codes))
    for j in range(H):
        k = s + j; cash += 1.0; el = ELIG[k]
        if mode == "D": sel, amt = el, min(cash, 1.0)
        else:
            ch = el & C1[k]; sel = ch
            if mode == "R" and ch.any():
                idx = np.flatnonzero(el); sel = np.zeros(len(codes), bool); sel[rg.choice(idx, min(len(idx), ch.sum()), replace=False)] = True
            amt = min(cash, cap) if sel.any() else 0.0
        if sel.any() and amt > 0:
            sh[sel] += amt / sel.sum() * (1 - FEE_BUY) / PX[k][sel]; cash -= amt
    stock = np.where(sh > 0, sh * PXf[s + H], 0).sum()
    return (stock * (1 - FEE_END) + cash) / H
rows = []
for s in wins:
    d = run2(s, "D"); c = run2(s, "S"); r = np.mean([run2(s, "R") for _ in range(40)])
    ch = np.array([ (ELIG[s+j] & C1[s+j]).sum() for j in range(H)]); el = np.array([ELIG[s+j].sum() for j in range(H)])
    rows.append(dict(s=s, D=d, cheap=c, rand=r, mo_co_re=int((ch>0).sum()), so_re_tb=float(ch[ch>0].mean()) if (ch>0).any() else 0, so_dk_tb=float(el.mean())))
R = pd.DataFrame(rows)
out = {"so_cua_so": len(R), "cheap_vs_D": float((R.cheap/R.D-1).mean()), "rand_vs_D": float((R.rand/R.D-1).mean()),
       "cheap_vs_rand": float((R.cheap/R.rand-1).mean()), "cheap_hon_rand": float((R.cheap>R.rand).mean()),
       "thang_co_ma_re_tb": float(R.mo_co_re.mean()), "so_ma_re_tb": float(R.so_re_tb.mean()), "so_ma_dk_tb": float(R.so_dk_tb.mean())}
print(json.dumps({k: round(v, 4) for k, v in out.items()}, indent=1))
json.dump(out, open(D_ + "kiem_loc_re.json", "w"))
