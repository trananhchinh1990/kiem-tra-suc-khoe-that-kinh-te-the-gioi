#!/usr/bin/env python3
"""Nhanh 1 - Kinh te the gioi: tai du lieu goc tu nguon cong khai, mien phi, khong can khoa.
  python3 the_gioi/tai_du_lieu.py <thu_muc_raw>
Moi nguon ghi nguyen ban (moi truong) ra file rieng; nguon nao loi thi ghi vao meta.json, khong uoc luong thay."""
import sys, os, json, time, datetime, urllib.request, csv, io
RAW = sys.argv[1] if len(sys.argv) > 1 else "raw_tg"
os.makedirs(RAW, exist_ok=True)

FRED = ["GDPC1", "INDPRO", "PCEC96", "UNRATE", "SAHMREALTIME", "ICSA", "CPIAUCSL", "PCEPILFE", "CP0000EZ19M086NEST",
        "DFF", "DGS10", "DFII10", "T10Y3M", "DTWEXBGS", "TWEXBMTH", "NFCI", "BAA10Y", "VIXCLS", "SP500",
        "DCOILBRENTEU", "PCOPPUSDM", "PALLFNFINDEXM", "PFOODINDEXM", "USREC", "WALCL", "M2SL", "DEXVZUS", "DEXCHUS"]
QG = "US+XM+CN+JP+GB+IN+KR+BR+DE+CA+AU+ID+TH+MY+PH+MX+CH+SE+NO+NZ+PL+TR+ZA+HU+CZ+IL+CL+CO+PE+SA+HK+RU+DK+IS+RO+AR+MA+MK+RS+HR+VN"
BIS = {
  "bis_lai_suat": f"https://stats.bis.org/api/v1/data/WS_CBPOL/M..?format=csv&startPeriod=1999-01",
  "bis_lam_phat": f"https://stats.bis.org/api/v1/data/WS_LONG_CPI/M..771?format=csv&startPeriod=1999-01",
  "bis_no": "https://stats.bis.org/api/v1/data/WS_TC/Q.US+CN+XM+JP+GB+KR+IN+TH+MY+ID+5A+5R+4T.C+P+G+H+N.A.M.770.A?format=csv&startPeriod=1999-Q1",
  "bis_chenh_tin_dung": "https://stats.bis.org/api/v1/data/WS_CREDIT_GAP/Q..P.A.C?format=csv&startPeriod=1999-Q1",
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

for s in FRED: lay("fred_" + s, f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={s}"); time.sleep(.4)
for k, u in {**BIS, **OECD}.items(): lay(k, u, 3)
json.dump(meta, open(f"{RAW}/meta.json", "w"), ensure_ascii=False, indent=1)
hong = [k for k, v in meta["nguon"].items() if not v["ok"]]
print("hong:", hong)
if len(hong) > len(meta["nguon"]) / 2: sys.exit("qua nua so nguon loi")
