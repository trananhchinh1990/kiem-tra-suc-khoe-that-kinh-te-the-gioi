#!/usr/bin/env python3
"""Lay du lieu that tu API World Bank (mien phi, khong can khoa) -> data/world.json"""
import json, urllib.request, datetime, sys
COUNTRIES = ["WLD","VNM","CHN","IND","IDN","THA","MYS","PHL","KOR","JPN","USA","EMU","DEU","GBR","BRA","MEX","TUR"]
INDICATORS = ["NY.GDP.MKTP.KD.ZG","EG.USE.ELEC.KH.PC","NE.GDI.TOTL.ZS",
              "FD.AST.PRVT.GD.ZS","FP.CPI.TOTL.ZG","FI.RES.TOTL.MO","BN.CAB.XOKA.GD.ZS","NE.EXP.GNFS.KD.ZG","FR.INR.DPST"]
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
