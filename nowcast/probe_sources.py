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
probes = {
    # Nhap khau cua doi tac tu Viet Nam (so lieu doi xung, kiem cheo xuat khau)
    "My_nhap_tu_VN_thang_FRED_IMP5520": lambda: fred("IMP5520"),
    # GDP quy Viet Nam qua DBnomics (IMF IFS)
    "IMF_IFS_tim_GDP_quy_VN": lambda: dbn_search("IMF/IFS", "Viet Nam Gross Domestic Product Real quarterly"),
    "IMF_IFS_tim_CN_VN": lambda: dbn_search("IMF/IFS", "Viet Nam industrial production"),
    "IMF_IMTS_tim_xuat_khau_VN": lambda: dbn_search("IMF/IMTS", "Viet Nam exports World monthly"),
    "IMF_DOT_tim_xuat_khau_VN": lambda: dbn_search("IMF/DOT", "Viet Nam exports goods world monthly"),
    "Eurostat_nhap_tu_VN": lambda: json.loads(fetch("https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/ext_st_eu27_2020sitc?format=JSON&lang=EN&partner=VN&sitc06=TOTAL&stk_flow=IMP&indic_et=TRD_VAL&freq=M&sinceTimePeriod=2024-01"))["size"],
    "GSO_trang_chu": lambda: {"bytes": len(fetch("https://www.gso.gov.vn/"))},
    "NHNN_trang_chu": lambda: {"bytes": len(fetch("https://www.sbv.gov.vn/"))},
    "DBnomics_tim_Viet_Nam_GDP_quy": lambda: [d for d in json.loads(fetch("https://api.db.nomics.world/v22/search?q=Viet%20Nam%20quarterly%20GDP&limit=20"))["results"]["docs"]][:12],
}
out = {"tao_luc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
for k, f in probes.items():
    try:
        out[k] = {"ok": True, "ket_qua": f()}
    except Exception as e:
        out[k] = {"ok": False, "loi": f"{type(e).__name__}: {str(e)[:200]}"}
    print(k, "OK" if out[k]["ok"] else out[k]["loi"])
json.dump(out, open("nowcast/probe.json", "w"), ensure_ascii=False, indent=1, default=str)
