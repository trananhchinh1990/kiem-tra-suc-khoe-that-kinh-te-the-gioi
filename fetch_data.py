#!/usr/bin/env python3
"""Lay du lieu that tu API World Bank (mien phi, khong can khoa) -> data/world.json"""
import json, urllib.request, datetime, sys
COUNTRIES = ["WLD","VNM","CHN","IND","IDN","THA","MYS","PHL","KOR","JPN","USA"]
INDICATORS = ["NY.GDP.MKTP.KD.ZG","EG.USE.ELEC.KH.PC","NE.GDI.TOTL.ZS",
              "FD.AST.PRVT.GD.ZS","FP.CPI.TOTL.ZG","FI.RES.TOTL.MO","BN.CAB.XOKA.GD.ZS","NE.EXP.GNFS.KD.ZG"]
out = {"updated": datetime.datetime.utcnow().isoformat(timespec="seconds")+"Z",
       "source": "World Bank Open Data (api.worldbank.org)", "indicators": {}}
for ind in INDICATORS:
    url = (f"https://api.worldbank.org/v2/country/{';'.join(COUNTRIES)}/indicator/{ind}"
           f"?format=json&per_page=10000&date=2000:{datetime.date.today().year}")
    with urllib.request.urlopen(url, timeout=60) as r:
        meta, rows = json.load(r)
    d = {}
    for row in rows or []:
        if row["value"] is not None:
            d.setdefault(row["countryiso3code"], {})[row["date"]] = row["value"]
    out["indicators"][ind] = d
    print(ind, sum(len(v) for v in d.values()), "diem", file=sys.stderr)
json.dump(out, open("data/world.json","w"), ensure_ascii=False, separators=(",",":"))

# ---- Bang nhieu nuoc cho kiem nghiem nguoc ----
import backtest
def get(url):
    with urllib.request.urlopen(url, timeout=120) as r: return json.load(r)
meta = get("https://api.worldbank.org/v2/country?format=json&per_page=400")[1]
econ = {c["id"] for c in meta if c["region"]["value"] != "Aggregates"}
panel = {}
for ind in (backtest.G, backtest.CR, backtest.INV):
    d, page = {}, 1
    while True:
        m, rows = get(f"https://api.worldbank.org/v2/country/all/indicator/{ind}?format=json&per_page=10000&page={page}&date=1990:{datetime.date.today().year}")
        for row in rows or []:
            if row["value"] is not None and row["countryiso3code"] in econ:
                d.setdefault(row["countryiso3code"], {})[row["date"]] = row["value"]
        if page >= m["pages"]: break
        page += 1
    panel[ind] = d
    print(ind, len(d), "nuoc", file=sys.stderr)
res = backtest.build(panel, sorted(econ), last_year=datetime.date.today().year)
res["updated"] = out["updated"]; res["nguon"] = "World Bank, " + str(res["so_nuoc"]) + " nền kinh tế"
json.dump(res, open("data/backtest.json","w"), ensure_ascii=False, indent=1)
