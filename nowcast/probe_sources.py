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


import time
def last(series):
    try:
        return dbnomics(series)
    except Exception as e:
        return str(e)[:120]


def comtrade_slow(reporter, period):
    time.sleep(8)
    return comtrade(reporter, period)


probes = {
    "IFS_moi_nhat": lambda: {k: last("IMF/IFS/" + k) for k in ("Q.VN.AIP_IX", "Q.VN.AIPEE_IX", "M.VN.AIP_IX", "M.VN.AIPEE_IX", "M.VN.PCPI_IX", "M.VN.TXG_FOB_USD", "Q.VN.TXG_FOB_USD", "Q.TH.NGDP_R_SA_XDC", "Q.MY.NGDP_R_XDC")},
    "NSO_pxweb": lambda: {u: (lambda b: len(b))(fetch(u)) for u in ("https://pxweb.nso.gov.vn/pxweb/vi/", "https://www.nso.gov.vn/so-lieu-thong-ke/")},
    "NSO_tin_GDP_quy": lambda: (lambda h: [m for m in __import__("re").findall(r'href="([^"]+)"[^>]*>([^<]{0,140}(?:GDP|tổng sản phẩm|TỔNG SẢN PHẨM)[^<]{0,80})<', h)][:15])(fetch("https://www.nso.gov.vn/?s=t%E1%BB%95ng+s%E1%BA%A3n+ph%E1%BA%A9m+qu%C3%BD").decode("utf-8", "ignore")),
    "Comtrade_TQ_nhap_tu_VN_2025-12": lambda: comtrade_slow(156, "202512"),
    "Comtrade_Nhat_nhap_tu_VN_2025-12": lambda: comtrade_slow(392, "202512"),
    "Comtrade_HanQuoc_nhap_tu_VN_2025-12": lambda: comtrade_slow(410, "202512"),
}
out = {"tao_luc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
for k, f in probes.items():
    try:
        out[k] = {"ok": True, "ket_qua": f()}
    except Exception as e:
        out[k] = {"ok": False, "loi": f"{type(e).__name__}: {str(e)[:200]}"}
    print(k, "OK" if out[k]["ok"] else out[k]["loi"])
json.dump(out, open("nowcast/probe.json", "w"), ensure_ascii=False, indent=1, default=str)
