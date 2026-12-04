"""Tham do nguon so lieu cong khai cho bai toan uoc tinh GDP quy hien tai (nowcasting) cua Viet Nam.
Moi nguon: co tai duoc khong (khong can khoa), tan suat, ky dau, ky moi nhat, so diem."""
import json, urllib.request, csv, io, datetime

UA = {"User-Agent": "Mozilla/5.0 (research; github actions)"}


def fetch(url, t=60):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=t) as r:
        return r.read()


def fred(sid):
    raw = fetch(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}").decode()
    rows = [r for r in csv.reader(io.StringIO(raw))][1:]
    rows = [r for r in rows if r[1] not in ("", ".")]
    return {"diem": len(rows), "dau": rows[0][0], "cuoi": rows[-1][0], "gia_tri_cuoi": rows[-1][1]}


def dbnomics(series):
    j = json.loads(fetch(f"https://api.db.nomics.world/v22/series/{series}?observations=1&format=json"))
    d = j["series"]["docs"][0]
    obs = [(p, v) for p, v in zip(d["period"], d["value"]) if v not in (None, "NA")]
    return {"ten": d.get("series_name", "")[:120], "diem": len(obs), "dau": obs[0][0], "cuoi": obs[-1][0], "gia_tri_cuoi": obs[-1][1]}


def dbn_search(provider_dataset, q):
    j = json.loads(fetch(f"https://api.db.nomics.world/v22/series/{provider_dataset}?q={urllib.parse.quote(q)}&limit=15&observations=0&format=json"))
    return [{"ma": f"{provider_dataset}/{d['series_code']}", "ten": d.get("series_name", "")[:110]} for d in j["series"]["docs"]]


import urllib.parse
def dbn_dims(dataset, dims, limit=500):
    q = urllib.parse.quote(json.dumps(dims))
    j = json.loads(fetch(f"https://api.db.nomics.world/v22/series/{dataset}?dimensions={q}&limit={limit}&observations=0&format=json"))
    return {"so_chuoi": j["series"]["num_found"], "mau": [d["series_code"] + " | " + d.get("series_name", "")[:90] for d in j["series"]["docs"]][:limit]}


def comtrade(reporter, period):
    j = json.loads(fetch(f"https://comtradeapi.un.org/public/v1/preview/C/M/HS?reporterCode={reporter}&partnerCode=704&period={period}&flowCode=M&cmdCode=TOTAL"))
    d = j.get("data") or []
    return [{"ky": r.get("period"), "gia_tri_usd": r.get("primaryValue")} for r in d][:3] or j.get("error") or "rong"


probes = {
    "IFS_VN_quy": lambda: dbn_dims("IMF/IFS", {"REF_AREA": ["VN"], "FREQ": ["Q"]}),
    "IFS_VN_thang": lambda: dbn_dims("IMF/IFS", {"REF_AREA": ["VN"], "FREQ": ["M"]}),
    "Comtrade_TQ_nhap_tu_VN_2026-06": lambda: comtrade(156, "202606"),
    "Comtrade_Nhat_nhap_tu_VN_2026-06": lambda: comtrade(392, "202606"),
    "Comtrade_HanQuoc_nhap_tu_VN_2026-06": lambda: comtrade(410, "202606"),
    "NSO_nso.gov.vn": lambda: {"bytes": len(fetch("https://www.nso.gov.vn/"))},
    "NSO_gso.gov.vn_khong_www": lambda: {"bytes": len(fetch("https://gso.gov.vn/"))},
    "Eurostat_nhap_tu_VN_chuoi": lambda: (lambda j: {"ky": sorted(j["dimension"]["time"]["category"]["index"], key=lambda k: j["dimension"]["time"]["category"]["index"][k])[-3:], "so_ky": len(j["value"])})(json.loads(fetch("https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/ext_st_eu27_2020sitc?format=JSON&lang=EN&partner=VN&sitc06=TOTAL&stk_flow=IMP&indic_et=TRD_VAL&freq=M&geo=EU27_2020&sinceTimePeriod=2010-01"))),
}
out = {"tao_luc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
for k, f in probes.items():
    try:
        out[k] = {"ok": True, "ket_qua": f()}
    except Exception as e:
        out[k] = {"ok": False, "loi": f"{type(e).__name__}: {str(e)[:200]}"}
    print(k, "OK" if out[k]["ok"] else out[k]["loi"])
json.dump(out, open("nowcast/probe.json", "w"), ensure_ascii=False, indent=1, default=str)
