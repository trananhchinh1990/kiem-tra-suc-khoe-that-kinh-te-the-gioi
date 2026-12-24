#!/usr/bin/env python3
"""Nhanh 1 - Kinh te the gioi: tai du lieu goc tu nguon cong khai, mien phi, khong can khoa.
  python3 the_gioi/tai_du_lieu.py <thu_muc_raw>
Moi nguon ghi nguyen ban (moi truong) ra file rieng; nguon nao loi thi ghi vao meta.json, khong uoc luong thay."""
import sys, os, json, time, datetime, urllib.request, csv, io, zipfile
RAW = sys.argv[1] if len(sys.argv) > 1 else "raw_tg"
os.makedirs(RAW, exist_ok=True)

FRED = ["GDPC1", "INDPRO", "PCEC96", "SAHMREALTIME", "ICSA", "CPIAUCSL", "CP0000EZ19M086NEST", "T10Y3M", "DFII10",
        "DTWEXBGS", "NFCI", "BAA10Y", "VIXCLS", "DCOILBRENTEU", "PCOPPUSDM", "PFOODINDEXM", "USREC"]
BIS = {
  "bis_lai_suat": "https://stats.bis.org/api/v1/data/WS_CBPOL/M..?format=csv&startPeriod=1999-01",
  "bis_lam_phat": "https://stats.bis.org/api/v1/data/WS_LONG_CPI/M..771?format=csv&startPeriod=1999-01",
  "bis_no": "https://stats.bis.org/api/v1/data/WS_TC/Q.US+CN+XM+JP+GB+KR+IN+TH+MY+ID+DE+BR+MX+TR+PH+5A+5R+4T.C+P+G+H+N.A.M.770.A?format=csv&startPeriod=1999-Q1",
  "bis_chenh_tin_dung": "https://stats.bis.org/api/v1/data/WS_CREDIT_GAP/Q..P.A.C?format=csv&startPeriod=1999-Q1",
  "bis_tin_dung_rong": "https://stats.bis.org/api/v1/data/WS_TC/Q..P+H.A.M.770.A?format=csv",   # moi nuoc, tu dau chuoi; dung cho nghien_cuu/tin_dung
  "bis_tin_dung_nh": "https://stats.bis.org/api/v1/data/WS_TC/Q..P.B.M.770.A?format=csv",       # rieng ngan hang trong nuoc; dung cho nghien_cuu/tin_dung_ngan_hang
}
OECD = {
  "oecd_cli": "https://sdmx.oecd.org/public/rest/data/OECD.SDD.STES,DSD_STES@DF_CLI,/.M.LI...AA...H?startPeriod=1999-01&dimensionAtObservation=AllDimensions&format=csvfilewithlabels",
}
meta = {"tai_luc": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"), "nguon": {}}

def lay(ten, url, lan=4):
    loi = None
    for i in range(lan):
        try:
            rq = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) kinh-te-the-gioi-dashboard", "Accept": "text/csv, */*"})
            with urllib.request.urlopen(rq, timeout=90) as r:
                t = r.read().decode("utf-8-sig")
            rows = list(csv.reader(io.StringIO(t)))
            if len(rows) < 3 or len(rows[0]) < 2: raise ValueError("noi dung khong phai csv: " + t[:120].replace("\n", " "))
            open(f"{RAW}/{ten}.csv", "w", encoding="utf-8", newline="").write(t)
            meta["nguon"][ten] = {"url": url, "ok": True, "so_dong": len(rows) - 1, "cot": rows[0]}
            print("ok ", ten, len(rows) - 1, rows[0][:14], rows[-1][:14]); return
        except Exception as e:
            loi = f"{type(e).__name__}: {e}"[:250]
            if hasattr(e, "read"):
                try: loi += " | " + e.read().decode("utf-8", "ignore")[:200]
                except Exception: pass
            time.sleep(4 * (i + 1))
    meta["nguon"][ten] = {"url": url, "ok": False, "loi": loi}
    print("LOI", ten, loi)

def lay_wb(ten, ma, lan=3):      # World Bank tra JSON: ghi lai du moi truong ra csv, moi nuoc, moi nam
    url = f"https://api.worldbank.org/v2/country/all/indicator/{ma}?format=json&per_page=20000"; loi = None
    for i in range(lan):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 kinh-te-the-gioi-dashboard"}), timeout=120) as r: dau, dong = json.load(r)
            if dau["pages"] != 1 or len(dong) < 5000: raise ValueError(f"thieu trang: {dau}")
            cot = ["indicator_id", "indicator", "country_id", "country", "countryiso3code", "date", "value", "unit", "obs_status", "decimal"]
            with open(f"{RAW}/{ten}.csv", "w", encoding="utf-8", newline="") as f:
                w = csv.writer(f); w.writerow(cot)
                for d in dong: w.writerow([d["indicator"]["id"], d["indicator"]["value"], d["country"]["id"], d["country"]["value"], d["countryiso3code"], d["date"], "" if d["value"] is None else repr(d["value"]), d["unit"], d["obs_status"], d["decimal"]])
            meta["nguon"][ten] = {"url": url, "ok": True, "so_dong": len(dong), "cot": cot, "ban_cua_nguon": dau.get("lastupdated")}; print("ok ", ten, len(dong)); return
        except Exception as e: loi = f"{type(e).__name__}: {e}"[:250]; time.sleep(5 * (i + 1))
    meta["nguon"][ten] = {"url": url, "ok": False, "loi": loi}; print("LOI", ten, loi)

def loc_bis(f, giu):             # doc csv "phang" cua BIS: ten cot va ma co the kem chu thich "MA: giai thich", chi giu phan ma
    r = csv.reader(f); cot = [c.split(":")[0].strip() for c in next(r)]; vt = {c: i for i, c in enumerate(cot)}; ma = [vt[c] for c in giu]; ra = []
    boc = [vt[c] for c in ("FREQ","BORROWERS_CTY","TC_BORROWERS","TC_LENDERS","VALUATION","UNIT_TYPE","TC_ADJUST") if c in vt]
    for d in r:
        for i in boc: d[i] = d[i].split(":")[0].strip()
        if all(d[i] in giu[cot[i]] for i in ma): ra.append(d)
    return cot, ra
def lay_bis_tron_bo(ten, bo, giu, toi_thieu):   # duong du phong khi API nghen: tep tron bo chinh thuc cua BIS
    url = f"https://data.bis.org/static/bulk/{bo}_csv_flat.zip"
    for i in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 kinh-te-the-gioi-dashboard"}), timeout=180) as r: z = zipfile.ZipFile(io.BytesIO(r.read()))
            with z.open(next(n for n in z.namelist() if n.endswith(".csv"))) as f: cot, dong = loc_bis(io.TextIOWrapper(f, "utf-8-sig", newline=""), giu)
            if len(dong) < toi_thieu: raise ValueError(f"it dong: {len(dong)}, cot {cot[:14]}")
            with open(f"{RAW}/{ten}.csv", "w", encoding="utf-8", newline="") as f: w = csv.writer(f); w.writerow(cot); w.writerows(dong)
            meta["nguon"][ten] = {"url": url, "ok": True, "so_dong": len(dong), "cot": cot, "ghi_chu": "tep tron bo, vi API loi"}; print("ok ", ten, "tron bo", len(dong), dong[-1][:14]); return
        except Exception as e: loi = f"{type(e).__name__}: {e}"[:250]; time.sleep(5 * (i + 1))
    meta["nguon"][ten]["loi_tron_bo"] = loi; print("LOI", ten, "tron bo", loi)

for s in FRED: lay("fred_" + s, f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={s}"); time.sleep(.4)
for k, u in {**BIS, **OECD}.items(): lay(k, u, 3)
if not meta["nguon"]["bis_tin_dung_rong"]["ok"]:
    lay_bis_tron_bo("bis_tin_dung_rong", "WS_TC", {"FREQ": "Q", "TC_BORROWERS": ("P", "H"), "TC_LENDERS": "A", "VALUATION": "M", "UNIT_TYPE": "770", "TC_ADJUST": "A"}, 5000)
if not meta["nguon"]["bis_tin_dung_nh"]["ok"]:
    lay_bis_tron_bo("bis_tin_dung_nh", "WS_TC", {"FREQ": "Q", "TC_BORROWERS": ("P",), "TC_LENDERS": "B", "VALUATION": "M", "UNIT_TYPE": "770", "TC_ADJUST": "A"}, 3000)
lay_wb("wb_gdp", "NY.GDP.MKTP.KD.ZG")
json.dump(meta, open(f"{RAW}/meta.json", "w"), ensure_ascii=False, indent=1)
hong = [k for k, v in meta["nguon"].items() if not v["ok"]]
print("hong:", hong)
if len(hong) > len(meta["nguon"]) / 2: sys.exit("qua nua so nguon loi")
