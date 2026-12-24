#!/usr/bin/env python3
"""Cham phep thu "tin dung tang nhanh -> tang truong kem hon", dung theo GIAO_THUC.md.
  python3 nghien_cuu/tin_dung/cham.py <thu_muc_co_bis_tin_dung_rong.csv_va_wb_gdp.csv>
Khong sua tep nay sau khi du lieu duoc tai ve; neu buoc phai sua loi, ghi ro trong GIAO_THUC.md."""
import sys, numpy as np, pandas as pd
RAW = sys.argv[1]; B, HAT = 99999, 20261224
CUM = {"euro": "AT BE DE ES FI FR GR IE IT LU NL PT".split(),
       "phat_trien": "AU CA CH CZ DK GB HK IL JP KR NO NZ SE SG US".split(),
       "moi_noi": "AR BR CL CN CO HU ID IN MX MY PL RU SA TH TR ZA".split()}
NHOM = {c: g for g, v in CUM.items() for c in v}
CU = "BR CN DE GB ID IN JP KR MX MY TH TR US".split()          # 13 nuoc da xem ket qua o ban 4
MOI = [c for c in NHOM if c not in CU]                          # 30 nuoc moi: phep thu chinh
NHIN_QUA = "AU CA ES FR IT ZA".split()                          # da nhin qua voi thuoc do khac

def doc():
    d = pd.read_csv(f"{RAW}/bis_tin_dung_rong.csv", low_memory=False); d["v"] = pd.to_numeric(d.OBS_VALUE, errors="coerce")
    d = d[d.v.notna() & d.TIME_PERIOD.str.endswith("Q4") & d.BORROWERS_CTY.isin(list(NHOM))]
    t = {k: d[d.TC_BORROWERS == k].drop_duplicates(["BORROWERS_CTY", "TIME_PERIOD"], keep="last").pivot(index="TIME_PERIOD", columns="BORROWERS_CTY", values="v") for k in "PH"}
    for k in t: t[k].index = [int(s[:4]) for s in t[k].index]; t[k] = t[k].reindex(range(1950, 2026))
    g = pd.read_csv(f"{RAW}/wb_gdp.csv", keep_default_na=False); g["v"] = pd.to_numeric(g.value, errors="coerce")   # keep_default_na: ma nuoc "NA" khong phai o trong
    g = g[g.country_id.isin(list(NHOM)) & g.v.notna()].pivot(index="date", columns="country_id", values="v"); g.index = g.index.astype(int)
    return t["P"], t["H"], g.reindex(range(1950, 2026))

def cham(ten, no, gdp, nuoc, y0, y1):
    x = no - no.shift(3); y = sum(gdp.shift(-i) for i in (1, 2, 3)) / 3
    co = [c for c in nuoc if c in x and c in y and x[c].loc[y0:y1].notna().all() and y[c].loc[y0:y1].notna().all()]
    co = [c for c in co if sum(NHOM[z] == NHOM[c] for z in co) >= 3]        # cum duoi 3 nuoc thi bo
    if len(co) < 6: print(f"{ten}: khong du nuoc ({len(co)})"); return
    X, Y = x[co].loc[y0:y1].values, y[co].loc[y0:y1].values; cum = np.array([NHOM[c] for c in co])
    def tru(A):                                                             # tru trung binh nuoc va trung binh cum-nam
        A = A - A.mean(0)
        for g in set(cum): A[:, cum == g] -= A[:, cum == g].mean(1, keepdims=True)
        return A
    X, Y = tru(X.copy()), tru(Y.copy()); b = (X * Y).sum() / (X ** 2).sum()
    z, w = X / X.std(0), Y / Y.std(0); K = z.T @ w / z.size; P = len(co); rng = np.random.default_rng(HAT); t = np.empty(B + 1); t[0] = np.trace(K); ar = np.arange(P)
    vt = [np.where(cum == g)[0] for g in sorted(set(cum))]
    for i in range(1, B + 1):
        q = ar.copy()
        for v in vt: q[v] = rng.permutation(v)
        t[i] = K[ar, q].sum()
    p = (t <= t[0] + 1e-12).mean(); bo = [K[np.ix_(k, k)].trace() * P / (P - 1) for k in (np.delete(ar, i) for i in range(P))]
    print(f"{ten}\n   nuoc {P} ({', '.join(f'{g} {(cum == g).sum()}' for g in sorted(set(cum)))}), nam {y0}-{y1}, tuong quan {t[0]:+.3f}, p mot phia {p:.4f}, he so {b:+.4f} diem %/nam cho +1 diem % GDP, bo tung nuoc {min(bo):+.3f}..{max(bo):+.3f}")
    thieu = [c for c in nuoc if c not in co]
    if thieu: print("   thieu so nen bo:", " ".join(thieu))
    return t[0], p

if __name__ == "__main__":
    P_, H_, G = doc(); tat = list(NHOM)
    print("=== PHEP THU CHINH"); r = cham("30 nuoc moi, tin dung tu nhan moi nguon", P_, G, MOI, 2002, 2022)
    if r: print("KET LUAN THEO GIAO THUC:", "XAC NHAN" if r[1] <= .05 else "BAC BO" if r[0] > -.10 else "KHONG KET LUAN")
    print("=== PHU (chi de tham khao)")
    cham("P1. Tat ca 43 nuoc", P_, G, tat, 2002, 2022)
    cham("P2. 24 nuoc chua tung nhin", P_, G, [c for c in MOI if c not in NHIN_QUA], 2002, 2022)
    cham("P3. Thoi ky truoc: 1973-1998", P_, G, tat, 1973, 1998)
    cham("P4. Tu 2010, 43 nuoc", P_, G, tat, 2010, 2022)
    cham("P5. No ho gia dinh, nuoc co du so", H_, G, tat, 2002, 2022)
    cham("P6. 30 nuoc moi, bo LU IE HK SG", P_, G, [c for c in MOI if c not in ("LU", "IE", "HK", "SG")], 2002, 2022)
    cham("P7. 13 nuoc cu, cham lai bang cach moi", P_, G, CU, 2002, 2022)
