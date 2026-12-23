#!/usr/bin/env python3
"""Dung lai thu muc raw/ (dang gon cho tinh.py) tu kho du lieu tho (nhanh du-lieu-tho), khong can goi API.

Dung khi: chay lai/kiem tra tinh.py tren may khac, hoac khi nguon API tam hong.
Chay: python3 thi_truong/tu_kho.py <thu_muc_kho> <thu_muc_raw>
  <thu_muc_kho> = ban giai nen cua nhanh du-lieu-tho (co goc/<ngay>/ va hang_ngay/).
Ghep ban goc moi nhat + moi ban bo sung hang ngay sau no; bo trung theo khoa, giu ban ghi sau cung.
"""
import sys, os, glob, json, gzip, datetime as dt
import pandas as pd

KHO, RAW = sys.argv[1], sys.argv[2]
os.makedirs(os.path.join(RAW, "day_du"), exist_ok=True)
goc = sorted(glob.glob(os.path.join(KHO, "goc", "*")))[-1]
ngay_goc = os.path.basename(goc)
bo_sung = sorted(d for d in glob.glob(os.path.join(KHO, "hang_ngay", "*", "*")) if os.path.basename(d) > ngay_goc)


def doc(bo):
    tep = []
    for g in [goc] + bo_sung:
        p = os.path.join(g, bo)
        tep += sorted(glob.glob(os.path.join(p, "*.csv.gz"))) if os.path.isdir(p) else ([p + ".csv.gz"] if os.path.exists(p + ".csv.gz") else [])
    if not tep:
        return pd.DataFrame()
    return pd.concat([pd.read_csv(f, dtype=str, keep_default_na=False) for f in tep], ignore_index=True)


def anh_moi_nhat(bo):
    """Bo dang anh chup (danh_muc_ma, so_co_phieu): lay ban moi nhat."""
    for g in reversed([goc] + bo_sung):
        p = os.path.join(g, bo + ".csv.gz")
        if os.path.exists(p):
            return pd.read_csv(p, dtype=str, keep_default_na=False)
    return pd.DataFrame()


num = lambda s: pd.to_numeric(s, errors="coerce")
vnd = doc("gia_vndirect").drop_duplicates(["code", "date"], keep="last")
dm = anh_moi_nhat("danh_muc_ma")
hose = sorted(set(dm.loc[dm.floor == "HOSE", "code"]) | set(vnd.loc[vnd.floor == "HOSE", "code"]))
vnd = vnd[vnd.code.isin(hose)].sort_values(["code", "date"])
pd.DataFrame({"code": vnd.code, "date": vnd.date, "floor": vnd.floor, "close": num(vnd.close), "adclose": num(vnd.adClose),
              "nmvalue": num(vnd.nmValue)}).to_csv(os.path.join(RAW, "finfo.csv.gz"), index=False)
ssi = doc("gia_ssi").drop_duplicates(["code", "date"], keep="last")
ssi = ssi[ssi.code.isin(hose)].sort_values(["code", "date"])
pd.DataFrame({"code": ssi.code, "date": ssi.date, "close": num(ssi.c), "volume": num(ssi.v)}).to_csv(os.path.join(RAW, "ssi.csv.gz"), index=False)
ev = doc("su_kien")
if "_khoa" in ev:
    ev = ev.drop_duplicates("_khoa", keep="last")
GIU = ("code", "newsId", "typeDesc", "note", "dividend", "ratio", "divYear", "effectiveDate", "expiredDate")
ct = []
for r in ev[(ev.type == "DIVIDEND") & ev.code.isin(hose)].to_dict("records"):
    x = {k: (r.get(k) or None) for k in GIU}
    x["dividend"] = float(x["dividend"]) if x["dividend"] not in (None, "") else None
    ct.append(x)
with gzip.open(os.path.join(RAW, "co_tuc.json.gz"), "wt") as f:
    json.dump(ct, f, ensure_ascii=False)
cp = anh_moi_nhat("so_co_phieu")
json.dump({r["code"]: {"cp": float(r["so_co_phieu"]), "nguon": r["nguon"]} for r in cp.to_dict("records") if r.get("so_co_phieu")},
          open(os.path.join(RAW, "co_phieu.json"), "w"))
dg = anh_moi_nhat("dinh_gia")
if len(dg) and {"itemCode", "value"} <= set(dg.columns):
    nhan = {}
    for r in dg.to_dict("records"):
        ten = (str(r.get("ratioCode") or "") + " " + str(r.get("itemName") or "")).upper()
        k = "pe" if ("P/E" in ten or "PRICE_TO_EARN" in ten) else "pb" if ("P/B" in ten or "PRICE_TO_BOOK" in ten) else "roe" if ("ROE" in ten or "ROAE" in ten) else None
        if k and r.get("value") not in ("", None):
            nhan.setdefault(r["code"], {})[k] = float(r["value"]); nhan[r["code"]]["ngay_" + k] = r.get("reportDate")
    json.dump({"ma_chi_tieu": {}, "ma": nhan}, open(os.path.join(RAW, "dinh_gia.json"), "w"), ensure_ascii=False)
vi = doc("vnindex").drop_duplicates(["nguon", "date"], keep="last")
json.dump({n: {r["date"]: float(r["c"]) for r in g.to_dict("records")} for n, g in vi.groupby("nguon")}, open(os.path.join(RAW, "vnindex_ngay.json"), "w"))
kn = doc("khoi_ngoai")
if len(kn):
    kn.to_csv(os.path.join(RAW, "day_du", "khoi_ngoai.csv.gz"), index=False)
meta = {r["code"]: {k: (r.get(k) or None) for k in ("floor", "status", "companyName", "listedDate", "delistedDate")} for r in dm.to_dict("records") if r["code"] in hose}
json.dump({"tao_luc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "meta": meta, "so_ma_hose": len(hose),
           "finfo_rong": [], "ssi_rong": [], "loi": [], "tu_kho": {"goc": ngay_goc, "so_ngay_bo_sung": len(bo_sung)}},
          open(os.path.join(RAW, "meta.json"), "w"), ensure_ascii=False)
print("tu kho:", ngay_goc, "+", len(bo_sung), "ngay | ma HOSE:", len(hose), "| finfo:", len(vnd), "| ssi:", len(ssi), "| co tuc:", len(ct))
