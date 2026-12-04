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


def px(path=""):
    return json.loads(fetch("https://pxweb.nso.gov.vn/api/v1/vi/" + urllib.parse.quote(path)))


def px_walk(path, depth=0, acc=None):
    acc = [] if acc is None else acc
    if depth > 3 or len(acc) > 400:
        return acc
    for it in px(path):
        p = (path + "/" if path else "") + it["id"]
        if it.get("type") == "t":
            acc.append(p + " | " + it.get("text", "")[:110])
        elif it.get("type") == "l":
            time.sleep(0.3); px_walk(p, depth + 1, acc)
    return acc


import re, html as H
def nso_search(q, page=1):
    u = "https://www.nso.gov.vn/" + (f"page/{page}/" if page > 1 else "") + "?s=" + urllib.parse.quote(q)
    h = fetch(u).decode("utf-8", "ignore")
    return list(dict.fromkeys(re.findall(r'href="(https://www\.nso\.gov\.vn/(?:du-lieu-va-so-lieu-thong-ke|tin-tuc-thong-ke)/\d{4}/\d{2}/[^"]+)"', h)))


def gdp_from(url):
    t = H.unescape(re.sub(r"<[^>]+>", " ", fetch(url).decode("utf-8", "ignore")))
    t = re.sub(r"\s+", " ", t)
    m = re.findall(r"(?:Tổng sản phẩm trong nước|GDP)[^.%]{0,160}?quý\s*([IV]{1,3}|[1-4])[^.%]{0,60}?(\d{4})[^.%]{0,120}?tăng\s*(\d+[,.]\d+)\s*%", t)
    return m[:3]


def wp(q, page=1, per=50):
    u = f"https://www.nso.gov.vn/wp-json/wp/v2/posts?search={urllib.parse.quote(q)}&per_page={per}&page={page}&_fields=id,date,link,title"
    return json.loads(fetch(u))


def scan():
    out = {}
    try:
        posts = []
        for pg in (1, 2, 3):
            try:
                posts += wp("GDP quý", pg)
            except Exception as e:
                out["loi_trang_" + str(pg)] = str(e)[:80]; break
            time.sleep(1)
        out["so_bai"] = len(posts)
        out["mau"] = [(p["date"][:10], H.unescape(p["title"]["rendered"])[:100]) for p in posts[:40]]
        tr = []
        for p in [p for p in posts if "quý" in H.unescape(p["title"]["rendered"]).lower()][:10]:
            try:
                tr.append({"ngay": p["date"][:10], "tieu_de": H.unescape(p["title"]["rendered"])[:90], "gdp": gdp_from(p["link"])})
            except Exception as e:
                tr.append({"link": p["link"], "loi": str(e)[:80]})
            time.sleep(1)
        out["trich"] = tr
    except Exception as e:
        out["loi"] = str(e)[:200]
    return out


probes = {"NSO_wp_json": scan,
    "NSO_danh_muc": lambda: [(c["id"], H.unescape(c["name"]), c["count"]) for c in json.loads(fetch("https://www.nso.gov.vn/wp-json/wp/v2/categories?per_page=100&_fields=id,name,count"))],
    "NSO_bai_moi": lambda: [(p["date"][:10], H.unescape(p["title"]["rendered"])[:90]) for p in json.loads(fetch("https://www.nso.gov.vn/wp-json/wp/v2/posts?per_page=20&_fields=date,title"))]}
out = {"tao_luc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
for k, f in probes.items():
    try:
        out[k] = {"ok": True, "ket_qua": f()}
    except Exception as e:
        out[k] = {"ok": False, "loi": f"{type(e).__name__}: {str(e)[:200]}"}
    print(k, "OK" if out[k]["ok"] else out[k]["loi"])
json.dump(out, open("nowcast/probe.json", "w"), ensure_ascii=False, indent=1, default=str)
