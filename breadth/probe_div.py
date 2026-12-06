"""Tham do nguon co tuc tien mat theo dot. Ghi lai nguyen van tra ve, khong suy dien."""
import json, time, urllib.request, urllib.parse
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36"}
def get(u, t=40):
    with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=t) as r:
        return r.read().decode("utf-8", "replace")
out = {}
def trial(k, f):
    try: out[k] = f()
    except Exception as e: out[k] = {"loi": repr(e)[:300]}
Q = urllib.parse.quote
cands = []
for s in ("VNM", "REE", "FPT", "DHG"):
    cands += [
     ("finfo events " + s, "https://api-finfo.vndirect.com.vn/v4/events?q=code:%s&size=300&sort=effectiveDate:desc" % s),
     ("finfo events2 " + s, "https://finfo-api.vndirect.com.vn/v4/events?q=code:%s&size=300&sort=effectiveDate:desc" % s),
     ("finfo dividends " + s, "https://api-finfo.vndirect.com.vn/v4/dividends?q=code:%s&size=300" % s),
     ("finfo corporate_actions " + s, "https://api-finfo.vndirect.com.vn/v4/corporate_actions?q=code:%s&size=300" % s),
     ("ssi events " + s, "https://iboard-query.ssi.com.vn/v2/stock/%s/corporate-actions" % s),
     ("ssi events2 " + s, "https://fiin-core.ssi.com.vn/Master/GetListEventHistory?language=vi&OrganCode=%s&Page=1&PageSize=300" % s),
     ("vci " + s, "https://iq.vietcap.com.vn/api/iq-insight-service/v1/company/%s/events" % s),
     ("cafef " + s, "https://s.cafef.vn/Ajax/PageNew/ListEvent.ashx?Symbol=%s&PageIndex=1&PageSize=300" % s),
     ("dnse " + s, "https://api.dnse.com.vn/market-api/v1/events/%s" % s),
    ]
for k, u in cands:
    def f(u=u):
        t = get(u); return {"len": len(t), "dau": t[:700]}
    trial(k, f); time.sleep(0.5)
json.dump(out, open("breadth/probe_div.json", "w"), ensure_ascii=False, indent=1)
for k, v in out.items(): print(k, json.dumps(v, ensure_ascii=False)[:260])
