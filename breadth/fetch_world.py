"""Chi so co phieu nhieu nuoc. Yahoo (gia ngay -> cuoi thang) va OECD qua FRED (binh quan thang).
Nguon loi thi ghi loi, khong bia."""
import json, time, datetime as dt, urllib.request
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36"}
def get(url, t=60):
    for i in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=t) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:
            err = e; time.sleep(5 * (i + 1))
    raise err
out = {"yahoo": {}, "oecd_fred": {}, "loi": []}
Y = "^GSPC ^FTSE ^GDAXI ^FCHI ^N225 ^HSI ^KS11 ^TWII ^BSESN ^JKSE ^KLSE ^STI ^SET.BK PSEI.PS 000001.SS ^AXJO ^NZ50 ^GSPTSE ^BVSP ^MXX ^MERV ^IPSA ^SSMI ^AEX ^IBEX FTSEMIB.MI ^OMX ^BFX ^ATX ^TA125.TA XU100.IS ^CASE30 WIG20.WA".split()
for s in Y:
    try:
        u = "https://query2.finance.yahoo.com/v8/finance/chart/%s?period1=-1000000000&period2=%d&interval=1d" % (s.replace("^", "%5E"), int(time.time()))
        r = json.loads(get(u))["chart"]["result"][0]
        off = r["meta"].get("gmtoffset", 0); m = {}; n = 0
        for t, c in zip(r["timestamp"], r["indicators"]["quote"][0]["close"]):
            if c: m[(dt.datetime(1970, 1, 1) + dt.timedelta(seconds=t + off)).strftime("%Y-%m")] = round(c, 4); n += 1
        out["yahoo"][s] = {"so_ngay": n, "thang": m}
    except Exception as e: out["loi"].append("yahoo %s %r" % (s, e))
    time.sleep(1.5)
for c in "US GB DE FR JP KR IN ID ZA BR MX CA AU NZ CH NL ES IT SE BE AT NO DK FI IE PT GR PL CZ HU TR IL CL RU CN".split():
    try:
        txt = get("https://fred.stlouisfed.org/graph/fredgraph.csv?id=SPASTT01%sM661N" % c, 90)
        m = {}
        for line in txt.splitlines()[1:]:
            d, v = line.split(",")[:2]
            if v not in ("", "."): m[d[:7]] = float(v)
        if m: out["oecd_fred"][c] = {"thang": m}
        else: out["loi"].append("fred %s rong %s" % (c, txt[:80]))
    except Exception as e: out["loi"].append("fred %s %r" % (c, e))
out["tao_luc"] = dt.datetime.utcnow().isoformat() + "Z"
json.dump(out, open("breadth/world.json", "w"))
for k in ("yahoo", "oecd_fred"):
    print(k, len(out[k]), {s: (min(v["thang"]), max(v["thang"]), len(v["thang"])) for s, v in out[k].items()})
print(out["loi"])
