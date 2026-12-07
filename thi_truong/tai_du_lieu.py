#!/usr/bin/env python3
"""Tai du lieu thi truong HOSE vao thu muc raw/ (khong commit; GitHub Actions chay moi ngay).

Nguon (deu la API cong khai, khong can khoa):
  - VNDirect finfo: danh sach ma; gia tung ngay (san, gia dong cua, gia dieu chinh, gia tri khop lenh) tu 2012;
    su kien co tuc bang tien.
  - SSI iboard: gia dieu chinh tung ngay tu 2000 (de tinh do lan rong truoc 2013).
  - VNDirect dchart (du phong SSI): VN-Index tung ngay tu 2017.
Nguon nao loi thi ghi vao raw/meta.json, khong bia so.
Chay: python3 thi_truong/tai_du_lieu.py [thu_muc_raw]
"""
import json, sys, os, time, gzip, datetime as dt, urllib.request
from concurrent.futures import ThreadPoolExecutor

RAW = sys.argv[1] if len(sys.argv) > 1 else "raw"
os.makedirs(RAW, exist_ok=True)
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36"}
FINFO = "https://api-finfo.vndirect.com.vn/v4/"
LOI = []


def get(url, t=60):
    err = None
    for i in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=t) as r:
                return json.loads(r.read().decode("utf-8", "replace"))
        except Exception as e:
            err = e
            time.sleep(2 + 3 * i)
    raise err


def ghi(ten, header, rows):
    with gzip.open(os.path.join(RAW, ten), "wt", compresslevel=6) as f:
        f.write(header + "\n")
        for r in rows:
            f.write(",".join("" if v is None else str(v) for v in r) + "\n")


# 1. Danh sach ma co phieu 3 ky tu (ca ma da huy niem yet, de do lan rong khong bi lech song sot)
meta = {}
for q in ["type:STOCK~status:listed", "type:STOCK~status:delisted", "type:STOCK~floor:HOSE"]:
    for x in get(FINFO + "stocks?q=%s&size=5000" % q)["data"]:
        if x.get("code") and len(x["code"]) == 3:
            meta[x["code"]] = {k: x.get(k) for k in ("floor", "status", "companyName", "listedDate", "delistedDate")}
print("so ma:", len(meta))


# 2. Gia finfo tung ma
def finfo(c):
    try:
        d = get(FINFO + "stock_prices?sort=date&q=code:%s~date:gte:2012-01-01&size=10000" % c)["data"]
        return c, sorted((x["date"], x.get("floor"), x.get("close"), x.get("adClose"), x.get("nmValue")) for x in d)
    except Exception as e:
        LOI.append("finfo %s %r" % (c, e))
        return c, []


with ThreadPoolExecutor(6) as ex:
    F = dict(ex.map(finfo, sorted(meta)))
hose = sorted(c for c in meta if meta[c]["floor"] == "HOSE" or any(r[1] == "HOSE" for r in F[c]))
print("ma tung o HOSE:", len(hose))
ghi("finfo.csv.gz", "code,date,floor,close,adclose,nmvalue", ((c,) + r for c in hose for r in F[c]))

# 3. Gia SSI tu 2000 (chi cac ma tung o HOSE)
den = int(time.time())


def ssi(c):
    try:
        j = get("https://iboard-api.ssi.com.vn/statistics/charts/history?resolution=1D&symbol=%s&from=946684800&to=%d" % (c, den))
        j = j.get("data", j)
        return c, [(dt.datetime.utcfromtimestamp(int(t) + 25200).strftime("%Y-%m-%d"), cl, v)
                   for t, cl, v in zip(j.get("t") or [], j.get("c") or [], j.get("v") or [])]
    except Exception as e:
        LOI.append("ssi %s %r" % (c, e))
        return c, []


with ThreadPoolExecutor(6) as ex:
    S = dict(ex.map(ssi, hose))
ghi("ssi.csv.gz", "code,date,close,volume", ((c,) + r for c in hose for r in S[c]))


# 4. Co tuc bang tien
def su_kien(c):
    ev = []
    try:
        for p in (1, 2, 3):
            d = get(FINFO + "events?q=code:%s&size=1000&page=%d&sort=effectiveDate:desc" % (c, p))["data"]
            ev += d
            if len(d) < 1000:
                break
    except Exception as e:
        LOI.append("events %s %r" % (c, e))
    return ev


with ThreadPoolExecutor(6) as ex:
    EV = [e for lst in ex.map(su_kien, hose) for e in lst]
GIU = ("code", "newsId", "typeDesc", "note", "dividend", "ratio", "divYear", "effectiveDate", "expiredDate")
co_tuc = [{k: e.get(k) for k in GIU} for e in EV if e.get("type") == "DIVIDEND"]
with gzip.open(os.path.join(RAW, "co_tuc.json.gz"), "wt") as f:
    json.dump(co_tuc, f, ensure_ascii=False)
print("dot co tuc:", len(co_tuc))

# 5. VN-Index tung ngay tu 2000, lay theo tung nam (API gioi han so diem moi lan goi)
vni = {}
for ten, base in [("vndirect", "https://dchart-api.vndirect.com.vn/dchart/history?resolution=D&symbol=VNINDEX"),
                  ("ssi", "https://iboard-api.ssi.com.vn/statistics/charts/history?resolution=1D&symbol=VNINDEX")]:
    ngay = {}
    for y in range(2000, dt.date.today().year + 1):
        a, b = int(dt.datetime(y, 1, 1).timestamp()), int(dt.datetime(y + 1, 1, 1).timestamp())
        try:
            j = get(base + "&from=%d&to=%d" % (a, min(b, den)))
            j = j.get("data", j)
            for t, c in zip(j.get("t") or [], j.get("c") or []):
                ngay[dt.datetime.utcfromtimestamp(int(t) + 25200).strftime("%Y-%m-%d")] = float(c)
        except Exception as e:
            LOI.append("vnindex %s %d %r" % (ten, y, e))
    vni[ten] = ngay
json.dump(vni, open(os.path.join(RAW, "vnindex_ngay.json"), "w"))

json.dump({"tao_luc": dt.datetime.utcnow().isoformat(timespec="seconds") + "Z", "meta": {c: meta[c] for c in hose},
           "so_ma_hose": len(hose), "finfo_rong": [c for c in hose if not F[c]], "ssi_rong": [c for c in hose if not S[c]],
           "vnindex_so_ngay": {k: len(v) for k, v in vni.items()}, "loi": LOI},
          open(os.path.join(RAW, "meta.json"), "w"), ensure_ascii=False)
print("loi:", len(LOI), LOI[:5])
