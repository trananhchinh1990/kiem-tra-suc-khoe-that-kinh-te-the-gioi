"""Tham do nguon: danh sach ma HOSE (ca huy niem yet) va gia tung ma. Chi ghi cai nguon tra ve."""
import json, time, datetime as dt, urllib.request
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36"}
def get(url, t=60):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=t) as r:
        return r.read().decode("utf-8", "replace")
out = {}
def trial(k, f):
    try: out[k] = f()
    except Exception as e: out[k] = {"loi": repr(e)[:300]}
def universe(q):
    j = json.loads(get("https://api-finfo.vndirect.com.vn/v4/stocks?q=%s&size=5000" % q))
    d = j["data"]; from collections import Counter
    return {"n": len(d), "status": Counter(x.get("status") for x in d), "floor": Counter(x.get("floor") for x in d),
            "mau": d[:2], "mau_huy": [x for x in d if x.get("status") != "listed"][:3]}
for q in ["type:STOCK~floor:HOSE", "type:STOCK", "type:STOCK~status:delisted"]:
    trial("uni " + q, lambda: universe(q))
end = int(time.time())
def tv(base, s):
    j = json.loads(get(base.format(s=s, a=946684800, b=end))); j = j.get("data", j)
    t, c = j.get("t") or [], j.get("c") or []
    f = lambda i: [dt.datetime.utcfromtimestamp(int(t[i]) + 25200).strftime("%Y-%m-%d"), c[i], (j.get("v") or [None]*len(t))[i]]
    return {"n": len(t), "dau": [f(i) for i in range(min(3, len(t)))], "cuoi": [f(i) for i in range(max(0, len(t)-2), len(t))]}
SRC = {"dnse": "https://services.entrade.com.vn/chart-api/v2/ohlcs/stock?from={a}&to={b}&symbol={s}&resolution=1D",
       "ssi": "https://iboard-api.ssi.com.vn/statistics/charts/history?resolution=1D&symbol={s}&from={a}&to={b}",
       "vndchart": "https://dchart-api.vndirect.com.vn/dchart/history?resolution=D&symbol={s}&from={a}&to={b}"}
for s in ["REE", "FPT", "VIC", "FLC", "HAG", "KDC"]:
    for n, u in SRC.items():
        trial(n + " " + s, lambda: tv(u, s))
    def fin():
        d = json.loads(get("https://api-finfo.vndirect.com.vn/v4/stock_prices?sort=date&q=code:%s~date:gte:2000-01-01&size=10000" % s))["data"]
        d.sort(key=lambda x: x["date"])
        return {"n": len(d), "dau": d[:2], "cuoi": d[-1:]}
    trial("finfo " + s, fin)
json.dump(out, open("breadth/probe.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps(out)[:3000])
