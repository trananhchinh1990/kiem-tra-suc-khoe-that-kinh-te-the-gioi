"""Tai su kien quyen co dong tu VNDirect finfo cho cac ma HOSE trong meta.json, giu cac dot co tuc bang tien.
Ghi nguyen cac truong nguon tra ve; khong suy dien."""
import json, gzip, time, collections, urllib.request
from concurrent.futures import ThreadPoolExecutor
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36"}
def get(u, t=40):
    for i in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=t) as r:
                return json.loads(r.read().decode("utf-8", "replace"))
        except Exception as e: err = e; time.sleep(2 + 3 * i)
    raise err
codes = sorted(json.load(open("breadth/meta.json"))["meta"])
types = collections.Counter(); keys = collections.Counter(); err = []; rows = []; sample = {}
def one(c):
    ev = []
    try:
        for p in (1, 2, 3):
            d = get("https://api-finfo.vndirect.com.vn/v4/events?q=code:%s&size=1000&page=%d&sort=effectiveDate:desc" % (c, p))["data"]
            ev += d
            if len(d) < 1000: break
    except Exception as e: err.append("%s %r" % (c, e))
    return c, ev
with ThreadPoolExecutor(6) as ex: R = list(ex.map(one, codes))
for c, ev in R:
    seen = set()
    for e in ev:
        types[(e.get("type"), e.get("typeDesc"))] += 1
        if e.get("type") == "DIVIDEND":
            for k in e: keys[k] += 1
            if c not in sample: sample[c] = e
            k = (e.get("newsId"), e.get("dividend"), e.get("effectiveDate"))
            if k in seen: continue
            seen.add(k)
            rows.append({k2: e.get(k2) for k2 in ("code", "newsId", "typeDesc", "note", "dividend", "ratio", "divPeriod", "divYear", "disclosureDate", "effectiveDate", "expiredDate", "recordDate", "exrightDate", "payoutDate") if k2 in e})
with gzip.open("breadth/div.json.gz", "wt") as f: json.dump(rows, f, ensure_ascii=False)
json.dump({"ma": len(codes), "so_dot": len(rows), "loai_su_kien": [[list(k), v] for k, v in types.most_common(40)], "truong": dict(keys),
           "mau": list(sample.values())[:3], "loi": err}, open("breadth/div_meta.json", "w"), ensure_ascii=False, indent=1)
print(len(rows), len(err))
