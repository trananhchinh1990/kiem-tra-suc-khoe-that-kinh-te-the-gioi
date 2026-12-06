"""Gia dong cua CHUA dieu chinh (dong/1000) va gia tri khop lenh, tu VNDirect finfo, de tinh ty suat co tuc = co tuc dong / gia luc do."""
import json, gzip, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36"}
def get(u, t=60):
    for i in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=t) as r:
                return json.loads(r.read().decode("utf-8", "replace"))
        except Exception as e: err = e; time.sleep(2 + 3 * i)
    raise err
codes = sorted(json.load(open("breadth/meta.json"))["meta"]); err = []
def one(c):
    try:
        d = get("https://api-finfo.vndirect.com.vn/v4/stock_prices?sort=date&q=code:%s~date:gte:2000-01-01&size=10000" % c)["data"]
        return c, [(x["date"], x.get("close"), x.get("adClose")) for x in d]
    except Exception as e: err.append("%s %r" % (c, e)); return c, []
with ThreadPoolExecutor(6) as ex: R = list(ex.map(one, codes))
with gzip.open("breadth/close_raw.csv.gz", "wt") as f:
    f.write("code,date,close,adclose\n")
    for c, rows in R:
        for r in sorted(rows): f.write("%s,%s,%s,%s\n" % ((c,) + tuple("" if v is None else v for v in r)))
print(sum(len(r) for _, r in R), err[:3])
