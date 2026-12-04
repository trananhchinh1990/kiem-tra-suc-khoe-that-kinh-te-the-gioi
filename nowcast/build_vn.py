"""Chuong 4 ap dung: GDP quy Viet Nam co bi lam muot khong?

Buoc 1. Trich tang truong GDP quy (so voi cung ky, LAN CONG BO DAU) tu thong cao cua Cuc Thong ke (nso.gov.vn, WordPress API).
Buoc 2. Chi bao do doc lap: nhap khau cua My (FRED IMP5520) va EU (Eurostat) tu Viet Nam -> tang truong quy so voi cung ky.
Buoc 3. Uoc luong theta = (d_-1 - d_1)/(d_0 - d_2), d_m = Cov(y_t, x_{t+m}); bootstrap khoi; kiem dinh theta=0 <=> d_-1 = d_1.
Buoc 4. Gia duoc: cung phep do cho cac nuoc co thong ke tin cay (GDP quy FRED/IMF, nhap khau My tu nuoc do).
Khong ngoai suy: chi dung so tai duoc; thieu thi ghi 'Chua tim thay'."""
import json, re, time, csv, io, datetime, urllib.request, urllib.parse, html as H
import numpy as np

UA = {"User-Agent": "Mozilla/5.0 (research; github actions)"}
LOG = []
FAIL = {}
START = 2011  # tu 2011 Cuc Thong ke cong bo thong cao quy deu dan; truoc do so trich thieu va de nham


def fetch(url, t=90, tries=3):
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=t) as r:
                return r.read()
        except Exception as e:
            if k == tries - 1:
                raise
            time.sleep(3 * (k + 1))


# ---------------------------------------------------------------- Buoc 1: NSO
ROM = {1: "I", 2: "II", 3: "III", 4: "IV"}


def title_quarter(t):
    s = t.lower().replace("–", "-").replace("—", "-")
    if "tình hình" not in s or "xã hội" not in s:
        return None
    ys = re.findall(r"20\d\d", s)
    if not ys:
        return None
    y = int(ys[-1])
    if re.search(r"quý\s*iv\b", s) or "tháng mười hai" in s or "tháng 12" in s:
        return y, 4
    if re.search(r"quý\s*iii\b", s) or re.search(r"\b(9|chín) tháng", s):
        return y, 3
    if re.search(r"quý\s*ii\b", s) or re.search(r"\b(6|sáu) tháng", s):
        return y, 2
    if re.search(r"quý\s*i\b", s) or re.search(r"\b(3|ba) tháng", s) or "tháng ba" in s:
        return y, 1
    if re.search(r"xã hội\s*(cả\s*)?năm\s*20\d\d", s):
        return y, 4
    return None


def text_of(html):
    t = H.unescape(re.sub(r"<[^>]+>", " ", html))
    return re.sub(r"\s+", " ", t)


BAD = re.compile(r"tiêu dùng|khu vực|ngành|xuất khẩu|nhập khẩu|vốn|tích lũy|nông|công nghiệp|dịch vụ|thuế|đóng góp|thế giới|bình quân|GRDP|tỉnh|thành phố|nghìn|triệu|tỷ|tấn|đồng|đạt|sản lượng|diện tích", re.I)


def extract_gdp(text, y, q):
    """So dau tien 'quy Q[/YYYY|nam YYYY] ... tang|giam X%' sau lan nhac GDP dau tien,
    bo qua cum co tu chi thanh phan (tieu dung, khu vuc, nganh...)."""
    m0 = re.search(r"GDP|Tổng sản phẩm trong nước", text)
    if not m0:
        return None
    sub = text[m0.start():m0.start() + 5000]
    R = ROM[q]
    pat = (r"quý\s*" + R + r"(?![IVXivx])(?:\s*(?:/|năm)\s*" + str(y) + r")?"
           r"([^%.;]{0,70}?)(tăng|giảm)\s*([^\d%.;]{0,15}?)(\d{1,2}[,.]\d{1,2})\s*%")
    for m in re.finditer(pat, sub, flags=re.I):
        if BAD.search(m.group(1)) or BAD.search(m.group(3)) or BAD.search(sub[max(0, m.start() - 25):m.start()]):
            continue
        before = sub[max(0, m.start() - 300):m.start()]
        g = [x.end() for x in re.finditer(r"GDP|Tổng sản phẩm trong nước", before, flags=re.I)]
        if not g or BAD.search(before[g[-1]:]):
            continue  # phai co GDP ngay truoc, va khong co cum thanh phan xen giua
        v = float(m.group(4).replace(",", "."))
        if m.group(2).lower() == "giảm":
            v = -v
        a = max(0, m.start() - 60)
        return v, sub[a:m.end() + 40]
    return None


def wp_search(q, maxpage=12):
    out = []
    for pg in range(1, maxpage + 1):
        u = ("https://www.nso.gov.vn/wp-json/wp/v2/posts?search=" + urllib.parse.quote(q)
             + f"&per_page=50&page={pg}&_fields=id,date,link,title,content")
        try:
            j = json.loads(fetch(u))
        except Exception as e:
            LOG.append(f"wp '{q}' trang {pg}: {str(e)[:60]}")
            break
        if not j:
            break
        out += j
        time.sleep(1)
    return out


def nso_posts():
    posts = {}
    for q in ["Thông cáo báo chí tình hình kinh tế xã hội", "Báo cáo tình hình kinh tế xã hội quý",
              "tình hình kinh tế xã hội quý", "tình hình kinh tế xã hội 6 tháng", "tình hình kinh tế xã hội 9 tháng",
              "tình hình kinh tế xã hội tháng mười hai và năm", "tình hình kinh tế xã hội năm", "GDP quý"]:
        for p in wp_search(q):
            posts[p["id"]] = p
    LOG.append(f"NSO: {len(posts)} bai khac nhau")
    return posts


def nso_gdp():
    posts = nso_posts()
    rows = pick(posts)
    have = {r["quy"] for r in rows}
    now = datetime.date.today()
    miss = [(y, q) for y in range(START, now.year + 1) for q in (1, 2, 3, 4)
            if f"{y}Q{q}" not in have and (y, q) < (now.year, (now.month - 1) // 3 + 1)]
    LOG.append("thieu sau luot 1: " + ",".join(f"{y}Q{q}" for y, q in miss))
    for y, q in miss:
        for qq in (f"tình hình kinh tế xã hội quý {ROM[q]} {y}", f"GDP quý {ROM[q]}/{y}"):
            for p in wp_search(qq, maxpage=1):
                posts[p["id"]] = p
    return pick(posts)


def pick(posts):
    cand = {}
    for p in posts.values():
        tt = H.unescape(p["title"]["rendered"])
        tq = title_quarter(tt)
        if not tq:
            continue
        r = extract_gdp(text_of(p["content"]["rendered"]), *tq)
        if not r:
            FAIL.setdefault(f"{tq[0]}Q{tq[1]}", []).append(tt[:90] + " | " + p["link"])
            continue
        rank = 0 if "thông cáo" in tt.lower() else (1 if "báo cáo" in tt.lower() or tt.lower().startswith("tình hình") else 2)
        cand.setdefault(tq, []).append({"gia_tri": r[0], "trich": r[1], "tieu_de": tt, "link": p["link"],
                                        "ngay_dang": p["date"][:10], "hang": rank})
    rows = []
    for (y, q), cs in sorted(cand.items()):
        if y < START:
            continue
        cs.sort(key=lambda c: (c["hang"], c["ngay_dang"]))
        vals = sorted({c["gia_tri"] for c in cs})
        best = cs[0]
        rows.append({"quy": f"{y}Q{q}", "gdp_yoy": best["gia_tri"], "nguon": best["link"], "tieu_de": best["tieu_de"],
                     "trich": best["trich"], "cac_gia_tri_khac": [v for v in vals if v != best["gia_tri"]],
                     "so_bai": len(cs), "canh_bao": "cac bai cho so khac nhau" if len(vals) > 1 else ""})
    return rows


# ---------------------------------------------------------------- Buoc 2: chi bao
def fred(sid):
    raw = fetch(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}").decode()
    rows = list(csv.reader(io.StringIO(raw)))[1:]
    return {r[0][:7]: float(r[1]) for r in rows if r[1] not in ("", ".")}


def eurostat_vn():
    base = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/ext_st_eu27_2020sitc"
    tries = ["?format=JSON&lang=EN&freq=M&reporter=EU27_2020&partner=VN&sitc06=TOTAL&stk_flow=IMP",
             "?format=JSON&lang=EN&freq=M&geo=EU27_2020&partner=VN&sitc06=TOTAL&stk_flow=IMP"]
    for t in tries:
        try:
            j = json.loads(fetch(base + t))
        except Exception as e:
            LOG.append("eurostat: " + str(e)[:80]); continue
        ids, size, dims = j["id"], j["size"], j["dimension"]
        # chon indic_et: gia tri thuong mai (khong dieu chinh mua vu)
        pick = {}
        for d in ids:
            cats = dims[d]["category"]["index"]
            if d == "time":
                continue
            if len(cats) == 1:
                pick[d] = next(iter(cats))
            else:
                keys = list(cats)
                pref = [k for k in keys if k in ("TRD_VAL", "MIO_EUR", "VALUE_IN_EUROS")] or keys
                pick[d] = pref[0]
        LOG.append("eurostat chon: " + json.dumps(pick))
        mult = [int(np.prod(size[i + 1:])) for i in range(len(size))]
        tcat = dims["time"]["category"]["index"]
        out = {}
        for tk, ti in tcat.items():
            pos = 0
            for i, d in enumerate(ids):
                idx = ti if d == "time" else dims[d]["category"]["index"][pick[d]]
                pos += idx * mult[i]
            v = j["value"].get(str(pos))
            if v is not None:
                out[tk.replace("M", "-")[:7]] = float(v)
        if out:
            return out
    return {}


def quarterly(monthly, shift=0):
    """Tong 3 thang -> quy; shift=1: thang nhap khau t gan voi thang xuat t-1 (van chuyen bien ~1 thang)."""
    q = {}
    for k, v in monthly.items():
        y, m = int(k[:4]), int(k[5:7])
        m -= shift
        if m < 1:
            y, m = y - 1, m + 12
        q.setdefault((y, (m - 1) // 3 + 1), []).append(v)
    return {k: sum(v) for k, v in q.items() if len(v) == 3}


def yoy(level):
    return {(y, q): 100 * (v / level[(y - 1, q)] - 1) for (y, q), v in level.items() if (y - 1, q) in level and level[(y - 1, q)] > 0}


# ---------------------------------------------------------------- Buoc 3: uoc luong
def products(y, x, mask):
    """z_t cho cac do tre m = -2,-1,0,1,2,3 (chi giu cap (t,t+m) deu hop le)."""
    T = len(y)
    yv, xv = y.copy(), x.copy()
    yv[mask] -= yv[mask].mean(); xv[mask] -= xv[mask].mean()
    Z = {}
    for m in (-2, -1, 0, 1, 2, 3):
        z = np.full(T, np.nan)
        for t in range(T):
            s = t + m
            if 0 <= s < T and mask[t] and mask[s]:
                z[t] = yv[t] * xv[s]
        Z[m] = z
    return Z


def theta_from(D):
    th = (D[-1] - D[1]) / (D[0] - D[2])
    th2 = (D[-2] - D[2]) / (D[-1] - D[3]) if abs(D[-1] - D[3]) > 1e-12 else float("nan")
    return th, th2


def estimate(keys, y, x, excl=(), B=3000, L=6, seed=1):
    y, x = np.array(y, float), np.array(x, float)
    mask = np.array([k not in excl for k in keys])
    Z = products(y, x, mask)
    D = {m: np.nanmean(Z[m]) for m in Z}
    th, th2 = theta_from(D)
    N = D[-1] - D[1]
    T = len(y)
    rng = np.random.default_rng(seed)
    nb = int(np.ceil(T / L))
    bt, bn = [], []
    for _ in range(B):
        st = rng.integers(0, T - L + 1, nb)
        idx = np.concatenate([np.arange(s, s + L) for s in st])[:T]
        Db = {m: np.nanmean(Z[m][idx]) for m in Z}
        den = Db[0] - Db[2]
        if abs(den) < 1e-12:
            continue
        bt.append((Db[-1] - Db[1]) / den); bn.append(Db[-1] - Db[1])
    bt, bn = np.array(bt), np.array(bn)
    p = float(np.mean(np.abs(bn - N) >= abs(N)))
    sy, sx = np.nanstd(y[mask]), np.nanstd(x[mask])
    r = {m: float(D[m] / (sy * sx)) for m in D}
    return {"T": int(mask.sum()), "theta": float(th), "ci90": [float(np.percentile(bt, 5)), float(np.percentile(bt, 95))],
            "theta_kiem_cheo_m2": float(th2), "p_theta0": p, "d": {str(m): float(D[m]) for m in D},
            "tuong_quan_cheo": {str(m): r[m] for m in r}, "dau_mau_so_duong": bool(D[0] - D[2] > 0)}


COVID = {(2020, q) for q in (1, 2, 3, 4)} | {(2021, q) for q in (1, 2, 3, 4)}


def run_pair(ygr, xgr, name):
    keys = sorted(set(ygr) & set(xgr))
    # chuoi lien tuc
    if not keys:
        return {"ten": name, "loi": "Chua tim thay du lieu trung ky"}
    full = []
    y0, q0 = keys[0]
    while (y0, q0) <= keys[-1]:
        full.append((y0, q0)); q0 += 1
        if q0 == 5:
            y0, q0 = y0 + 1, 1
    miss = [k for k in full if k not in ygr or k not in xgr]
    yv = [ygr.get(k, np.nan) for k in full]; xv = [xgr.get(k, np.nan) for k in full]
    excl_base = set(miss)
    out = {"ten": name, "tu": f"{full[0][0]}Q{full[0][1]}", "den": f"{full[-1][0]}Q{full[-1][1]}",
           "thieu": [f"{a}Q{b}" for a, b in miss]}
    yv = np.nan_to_num(np.array(yv)); xv = np.nan_to_num(np.array(xv))
    out["toan_mau"] = estimate(full, yv, xv, excl=excl_base)
    out["bo_covid"] = estimate(full, yv, xv, excl=excl_base | COVID)
    return out


# ---------------------------------------------------------------- main
def main():
    res = {"tao_luc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
    try:
        gdp = nso_gdp()
    except Exception as e:
        gdp = []; LOG.append("NSO loi: " + str(e)[:150])
    res["vn_gdp_quy"] = gdp
    ygr = {(int(r["quy"][:4]), int(r["quy"][-1])): r["gdp_yoy"] for r in gdp}

    ind = {}
    try:
        us = fred("IMP5520"); ind["My_nhap_tu_VN"] = us
    except Exception as e:
        LOG.append("FRED IMP5520: " + str(e)[:80])
    try:
        eu = eurostat_vn()
        if eu:
            ind["EU_nhap_tu_VN"] = eu
    except Exception as e:
        LOG.append("Eurostat: " + str(e)[:80])

    res["chi_bao_quy"] = {}
    res["vn"] = []
    for nm, mo in ind.items():
        for sh in (0, 1):
            xg = yoy(quarterly(mo, sh))
            res["chi_bao_quy"][f"{nm}_lech{sh}"] = {f"{a}Q{b}": round(v, 2) for (a, b), v in sorted(xg.items())}
            res["vn"].append(run_pair(ygr, xg, f"{nm}, lệch {sh} tháng"))
    # chi bao ket hop: trung binh chuan hoa My + EU (lech 1)
    if len(ind) == 2:
        a = yoy(quarterly(ind["My_nhap_tu_VN"], 1)); b = yoy(quarterly(ind["EU_nhap_tu_VN"], 1))
        ks = sorted(set(a) & set(b))
        za = np.array([a[k] for k in ks]); zb = np.array([b[k] for k in ks])
        comb = {k: (a[k] - za.mean()) / za.std() + (b[k] - zb.mean()) / zb.std() for k in ks}
        res["vn"].append(run_pair(ygr, comb, "Mỹ+EU chuẩn hóa, lệch 1 tháng"))

    # Gia duoc
    PL = {"Hàn Quốc": ("KR", "IMP5800"), "Mexico": ("MX", "IMP2010"), "Nhật": ("JP", "IMP5880"), "Canada": ("CA", "IMP1220"),
          "Anh": ("GB", "IMP4120"), "Đức": ("DE", "IMP4280"), "Thái Lan": ("TH", "IMP5490"), "Malaysia": ("MY", "IMP5570"),
          "Indonesia": ("ID", "IMP5600"), "Philippines": ("PH", "IMP5650"), "Ấn Độ": ("IN", "IMP5330"),
          "Trung Quốc": ("CN", "IMP5700"), "Đài Loan": ("TW", "IMP5830"), "Chile": ("CL", "IMP3370"), "Brazil": ("BR", "IMP3510")}
    res["gia_duoc"] = []
    for nm, (cc, imp) in PL.items():
        g = None
        for sid in (f"NGDPRSAXDC{cc}Q", f"NGDPRNSAXDC{cc}Q", f"CLVMNACSCAB1GQ{cc}"):
            try:
                lv = fred(sid); g = (sid, lv); break
            except Exception:
                time.sleep(1)
        if not g:
            res["gia_duoc"].append({"ten": nm, "loi": "Chua tim thay GDP quy tren FRED"}); continue
        mo = None
        for sid in (imp, "IMP" + cc, {"CN": "IMPCH", "DE": "IMPGE", "GB": "IMPUK"}.get(cc, "")):
            if not sid:
                continue
            try:
                mo = fred(sid); imp = sid; break
            except Exception:
                time.sleep(1)
        if mo is None:
            res["gia_duoc"].append({"ten": nm, "loi": "Chua tim thay chuoi nhap khau My tren FRED"}); continue
        lvq = {}
        for k, v in g[1].items():
            y, m = int(k[:4]), int(k[5:7]); lvq[(y, (m - 1) // 3 + 1)] = v
        yg = yoy(lvq)
        for sh in (0, 1):
            r = run_pair(yg, yoy(quarterly(mo, sh)), f"{nm}, lệch {sh} tháng")
            r["nguon_gdp"] = g[0]; r["nguon_chi_bao"] = imp; r["lech"] = sh
            res["gia_duoc"].append(r)
        time.sleep(1)

    have = {r["quy"] for r in gdp}
    res["vn_gdp_quy_thieu"] = {k: FAIL.get(k, ["khong thay bai nao"]) for k in
                               [f"{y}Q{q}" for y in range(START, 2027) for q in (1, 2, 3, 4)] if k not in have and k <= max(have or ["0"])}
    res["nhat_ky"] = LOG
    json.dump(res, open("nowcast/vn_theta.json", "w"), ensure_ascii=False, indent=1)
    print("\n".join(LOG))
    print("so quy GDP:", len(gdp))
    for r in res["vn"] + res["gia_duoc"]:
        if "toan_mau" in r:
            a, b = r["toan_mau"], r["bo_covid"]
            print(f"{r['ten']:32s} T={a['T']:3d} th={a['theta']:.3f} ci={a['ci90'][0]:.2f},{a['ci90'][1]:.2f} p={a['p_theta0']:.3f} | boCovid th={b['theta']:.3f} p={b['p_theta0']:.3f}")
        else:
            print(r)


if __name__ == "__main__":
    main()
