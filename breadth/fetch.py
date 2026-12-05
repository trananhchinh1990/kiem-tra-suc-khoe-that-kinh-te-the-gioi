"""Tai gia ngay tung ma tung o HOSE.
finfo (VNDirect): tu 2013, co san (floor) theo tung ngay, gia dieu chinh, gia tri khop lenh.
SSI chart: tu 2000, gia dieu chinh. Nguon loi thi ghi loi, khong bia."""
import json, time, gzip, io, datetime as dt, urllib.request
from concurrent.futures import ThreadPoolExecutor
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36"}
def get(url, t=60):
    for i in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=t) as r:
                return json.loads(r.read().decode("utf-8", "replace"))
        except Exception as e:
            err = e; time.sleep(2 + 3 * i)
    raise err
meta = {}
for q in ["type:STOCK~status:listed", "type:STOCK~status:delisted", "type:STOCK~floor:HOSE"]:
    for x in get("https://api-finfo.vndirect.com.vn/v4/stocks?q=%s&size=5000" % q)["data"]:
        if x.get("code") and len(x["code"]) == 3:
            meta[x["code"]] = {k: x.get(k) for k in ("floor", "status", "listedDate", "delistedDate")}
print("so ma can tham:", len(meta))
err = []
def finfo(s):
    try:
        d = get("https://api-finfo.vndirect.com.vn/v4/stock_prices?sort=date&q=code:%s~date:gte:2000-01-01&size=10000" % s)["data"]
        return s, sorted((x["date"], x.get("floor"), x.get("adClose"), x.get("nmValue")) for x in d)
    except Exception as e:
        err.append("finfo %s %r" % (s, e)); return s, []
with ThreadPoolExecutor(6) as ex: F = dict(ex.map(finfo, sorted(meta)))
hose = sorted(s for s in meta if meta[s]["floor"] == "HOSE" or any(r[1] == "HOSE" for r in F[s]))
print("ma tung o HOSE:", len(hose), "loi finfo:", len(err))
end = int(time.time())
def ssi(s):
    try:
        j = get("https://iboard-api.ssi.com.vn/statistics/charts/history?resolution=1D&symbol=%s&from=946684800&to=%d" % (s, end))
        j = j.get("data", j)
        return s, [(dt.datetime.utcfromtimestamp(int(t) + 25200).strftime("%Y-%m-%d"), c, v) for t, c, v in zip(j.get("t") or [], j.get("c") or [], j.get("v") or [])]
    except Exception as e:
        err.append("ssi %s %r" % (s, e)); return s, []
with ThreadPoolExecutor(6) as ex: S = dict(ex.map(ssi, hose))
def save(name, header, rows):
    with gzip.open("breadth/" + name, "wt", compresslevel=9) as f:
        f.write(header + "\n")
        for r in rows: f.write(",".join("" if v is None else str(v) for v in r) + "\n")
save("finfo.csv.gz", "code,date,floor,adclose,nmvalue", ((s,) + r for s in hose for r in F[s]))
save("ssi.csv.gz", "code,date,close,volume", ((s,) + r for s in hose for r in S[s]))
json.dump({"tao_luc": dt.datetime.utcnow().isoformat() + "Z", "meta": {s: meta[s] for s in hose}, "so_ma_tham": len(meta),
           "so_ma_hose": len(hose), "ssi_rong": [s for s in hose if not S[s]], "finfo_rong": [s for s in hose if not F[s]], "loi": err},
          open("breadth/meta.json", "w"), ensure_ascii=False)
print("xong", len(err))
