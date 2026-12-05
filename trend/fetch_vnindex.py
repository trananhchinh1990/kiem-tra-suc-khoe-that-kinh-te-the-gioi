"""Lay VN-Index ngay tu nhieu nguon, gom ve gia dong cua cuoi thang.
Moi nguon luu rieng de doi chieu cheo. Nguon nao loi thi ghi loi, khong bia."""
import json, time, datetime as dt, urllib.request, traceback
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36"}
def get(url, t=60):
    for i in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=t) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:
            err = e; time.sleep(3)
    raise err
def monthly(daily):  # daily: {YYYY-MM-DD: close}
    m = {}
    for d in sorted(daily):
        m[d[:7]] = daily[d]
    return m
out, log = {}, []
# 1. Yahoo
try:
    j = json.loads(get("https://query1.finance.yahoo.com/v8/finance/chart/%5EVNINDEX.VN?period1=946684800&period2=" + str(int(time.time())) + "&interval=1d"))
    r = j["chart"]["result"][0]; c = r["indicators"]["quote"][0]["close"]
    daily = {dt.datetime.utcfromtimestamp(t + 7*3600).strftime("%Y-%m-%d"): v for t, v in zip(r["timestamp"], c) if v}
    out["yahoo"] = {"url": "query1.finance.yahoo.com ^VNINDEX.VN", "thang": monthly(daily), "so_ngay": len(daily)}
except Exception as e: log.append("yahoo: %r" % e)
# 2. CafeF lich su gia
try:
    daily = {}
    for p in range(1, 12):
        j = json.loads(get("https://s.cafef.vn/Ajax/PageNew/DataHistory/PriceHistory.ashx?Symbol=VNINDEX&StartDate=&EndDate=&PageIndex=%d&PageSize=1000" % p))
        if not j.get("Data"): log.append("cafef raw: " + json.dumps(j)[:200]); break
        rows = j["Data"]["Data"]
        if not rows: break
        for x in rows:
            d = dt.datetime.strptime(x["Ngay"], "%d/%m/%Y").strftime("%Y-%m-%d")
            daily[d] = float(x["GiaDongCua"])
    if daily: out["cafef"] = {"url": "s.cafef.vn PriceHistory VNINDEX", "thang": monthly(daily), "so_ngay": len(daily)}
    else: log.append("cafef: rong")
except Exception as e: log.append("cafef: %r" % e)
# 3. Stooq
try:
    txt = get("https://stooq.com/q/d/l/?s=%5Evnindex&i=d")
    daily = {}
    for line in txt.splitlines()[1:]:
        f = line.split(",")
        if len(f) >= 5 and f[4]: daily[f[0]] = float(f[4])
    if daily: out["stooq"] = {"url": "stooq ^vnindex", "thang": monthly(daily), "so_ngay": len(daily)}
    else: log.append("stooq: rong: " + txt[:80])
except Exception as e: log.append("stooq: %r" % e)
# 5. API kieu TradingView (t, c)
for name, base in [("vndirect", "https://dchart-api.vndirect.com.vn/dchart/history?resolution=D&symbol=VNINDEX&from=946684800&to="),
                   ("ssi", "https://iboard-api.ssi.com.vn/statistics/charts/history?resolution=1D&symbol=VNINDEX&from=946684800&to=")]:
    try:
        j = json.loads(get(base + str(int(time.time()))))
        j = j.get("data", j)
        daily = {dt.datetime.utcfromtimestamp(int(t) + 7*3600).strftime("%Y-%m-%d"): float(c) for t, c in zip(j["t"], j["c"])}
        if daily: out[name] = {"url": base.split("?")[0], "thang": monthly(daily), "so_ngay": len(daily)}
    except Exception as e: log.append(name + ": %r" % e)
# 6. Lay theo tung nam (API co the gioi han so diem moi lan goi)
def ts(y): return int(dt.datetime(y, 1, 1).timestamp())
for name, tmpl in [("ssi_nam", "https://iboard-api.ssi.com.vn/statistics/charts/history?resolution=1D&symbol=VNINDEX&from={a}&to={b}"),
                   ("vndirect_nam", "https://dchart-api.vndirect.com.vn/dchart/history?resolution=D&symbol=VNINDEX&from={a}&to={b}"),
                   ("dnse", "https://services.entrade.com.vn/chart-api/v2/ohlcs/index?from={a}&to={b}&symbol=VNINDEX&resolution=1D")]:
    daily = {}
    for y in range(2000, dt.date.today().year + 1):
        try:
            j = json.loads(get(tmpl.format(a=ts(y), b=ts(y + 1))))
            j = j.get("data", j)
            for t, c in zip(j.get("t", []), j.get("c", [])):
                daily[dt.datetime.utcfromtimestamp(int(t) + 7*3600).strftime("%Y-%m-%d")] = float(c)
        except Exception as e: log.append("%s %d: %r" % (name, y, e))
    if daily: out[name] = {"url": tmpl.split("?")[0] + " (tung nam)", "thang": monthly(daily), "so_ngay": len(daily)}
try:
    j = json.loads(get("https://api-finfo.vndirect.com.vn/v4/vnmarket_prices?sort=date&q=code:VNINDEX~date:gte:2000-01-01&size=10000&page=1"))
    daily = {x["date"]: float(x["close"]) for x in j["data"]}
    if daily: out["vndirect_finfo"] = {"url": "api-finfo.vndirect.com.vn vnmarket_prices", "thang": monthly(daily), "so_ngay": len(daily)}
except Exception as e: log.append("finfo: %r" % e)
# 4. vnstock (VCI)
try:
    import subprocess, sys
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--break-system-packages", "vnstock"], check=True)
    from vnstock import Vnstock
    df = Vnstock().stock(symbol="VNINDEX", source="VCI").quote.history(start="2000-07-01", end=dt.date.today().isoformat(), interval="1D")
    daily = {str(t)[:10]: float(c) for t, c in zip(df["time"], df["close"])}
    if daily: out["vnstock_vci"] = {"url": "vnstock VCI", "thang": monthly(daily), "so_ngay": len(daily)}
except Exception as e: log.append("vnstock: %r" % e)
json.dump({"tao_luc": dt.datetime.utcnow().isoformat() + "Z", "nguon": out, "loi": log},
          open("trend/vnindex_month.json", "w"), ensure_ascii=False, indent=1)
print({k: (v["so_ngay"], min(v["thang"]), max(v["thang"])) for k, v in out.items()}, log)
