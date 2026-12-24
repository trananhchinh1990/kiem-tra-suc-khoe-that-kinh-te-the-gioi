#!/usr/bin/env python3
"""Cham phep thu "tin dung NGAN HANG tang nhanh -> tang truong kem hon", dung theo GIAO_THUC.md cung thu muc.
  python3 nghien_cuu/tin_dung_ngan_hang/cham_nh.py <thu_muc_co_bis_tin_dung_nh.csv,_bis_tin_dung_rong.csv,_wb_gdp.csv>
Dung lai nguyen ham cham() va danh sach nuoc cua ../tin_dung/cham.py (khong sua). Khong sua tep nay sau khi du lieu duoc tai ve."""
import sys, pathlib, pandas as pd
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "tin_dung"))
import cham as C                                   # C.RAW = sys.argv[1]

def doc_nh():
    d = pd.read_csv(f"{C.RAW}/bis_tin_dung_nh.csv", low_memory=False); d["v"] = pd.to_numeric(d.OBS_VALUE, errors="coerce")
    d = d[d.v.notna() & d.TIME_PERIOD.str.endswith("Q4") & d.BORROWERS_CTY.isin(list(C.NHOM)) & (d.TC_BORROWERS == "P") & (d.TC_LENDERS == "B")]
    t = d.drop_duplicates(["BORROWERS_CTY", "TIME_PERIOD"], keep="last").pivot(index="TIME_PERIOD", columns="BORROWERS_CTY", values="v")
    t.index = [int(s[:4]) for s in t.index]; return t.reindex(range(1950, 2026))

if __name__ == "__main__":
    MOI_NGUON, _, G = C.doc(); NH = doc_nh(); tat = list(C.NHOM); mn = C.CUM["moi_noi"]
    print("=== PHEP THU CHINH"); r = C.cham("Tat ca nuoc co du so, tin dung ngan hang", NH, G, tat, 2002, 2022)
    if r: print("KET LUAN THEO GIAO THUC:", "XAC NHAN" if r[1] <= .05 else "BAC BO" if r[0] > -.10 else "KHONG KET LUAN")
    print("=== PHU"); m = C.cham("S1. Rieng nhom moi noi (dung cho Viet Nam)", NH, G, mn, 2002, 2022)
    if r and m: print("LUAT DUNG CHO VIET NAM:", "DUOC DUNG LAM DEN THEO DOI" if r[1] <= .05 and m[0] <= -.10 else "KHONG DU CO SO")
    C.cham("S2. 30 nuoc 'moi' cua phep thu truoc", NH, G, C.MOI, 2002, 2022)
    C.cham("S3. 13 nuoc 'cu'", NH, G, C.CU, 2002, 2022)
    C.cham("S4. Thoi ky truoc: 1973-1998", NH, G, tat, 1973, 1998)
    C.cham("S5. Tu 2010", NH, G, tat, 2010, 2022)
    co = [c for c in tat if c in NH and NH[c].loc[1999:2022].notna().all()]
    C.cham("S6a. Cung mau nuoc: tin dung ngan hang", NH, G, co, 2002, 2022)
    C.cham("S6b. Cung mau nuoc: tin dung moi nguon", MOI_NGUON, G, co, 2002, 2022)
