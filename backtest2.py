#!/usr/bin/env python3
"""Kiem nghiem cac chi so ung vien tren bang so lieu World Bank nhieu nuoc.

Tieu chi chon ung vien: so lieu cong khai, nguon chinh thuc (IMF, World Bank, co quan thong ke quoc gia
qua WDI), cap nhat dinh ky, lay duoc qua API mien phi de bat ky ai kiem lai.

Su kien can du bao ("cham lai"): tang truong GDP thuc trung binh nam t+1, t+2 thap hon trung binh
t-2..t tu 2 diem % tro len. Bo moi cua so cham 2020-2021.

Ba phep thu:
 1. Do ben: AUC cua tung tin hieu (co cum bootstrap theo nuoc de lay khoang tin cay 90%),
    so voi moc co so la chinh muc tang truong qua khu (hoi quy ve trung binh).
 2. Ngoai mau theo thoi gian: chon chi so va chieu tren giai doan hoc (t <= 2007),
    cham diem tong hop, roi danh gia tren giai doan kiem (t = 2010..2017).
 3. Do that: tuong quan giua tang truong chi so vat ly va tang truong GDP.
"""
import json, math, random, sys, datetime, urllib.request

WB = "https://api.worldbank.org/v2/"
BC = "GFDD.OI.19"
Y1 = datetime.date.today().year
BAD = (2020, 2021)
SLOW = -2.0
random.seed(42)

IND = {
    "NY.GDP.MKTP.KD.ZG": "Tăng trưởng GDP thực",
    "NE.GDI.TOTL.ZS": "Tổng đầu tư / GDP",
    "FD.AST.PRVT.GD.ZS": "Tín dụng tư nhân / GDP",
    "FM.LBL.BMNY.ZG": "Tăng cung tiền M2",
    "FR.INR.RINR": "Lãi suất thực",
    "FP.CPI.TOTL.ZG": "Lạm phát CPI",
    "FI.RES.TOTL.MO": "Dự trữ (tháng nhập khẩu)",
    "BN.CAB.XOKA.GD.ZS": "Cán cân vãng lai / GDP",
    "DT.DOD.DSTC.IR.ZS": "Nợ ngắn hạn / dự trữ",
    "DT.DOD.DECT.GN.ZS": "Nợ nước ngoài / GNI",
    "FB.AST.NPER.ZS": "Nợ xấu ngân hàng",
    "NY.GNS.ICTR.ZS": "Tiết kiệm / GDP",
    "NE.EXP.GNFS.KD.ZG": "Tăng xuất khẩu thực",
    "NV.IND.TOTL.KD.ZG": "Tăng công nghiệp thực",
    "EG.USE.ELEC.KH.PC": "Điện / người",
    "NY.GDP.PCAP.KD.ZG": "Tăng GDP/người thực",
}
SRC = {"FD.AST.PRVT.GD.ZS": "IMF IFS qua WB", "FM.LBL.BMNY.ZG": "IMF IFS qua WB", "FR.INR.RINR": "IMF IFS qua WB",
       "FP.CPI.TOTL.ZG": "IMF IFS qua WB", "FI.RES.TOTL.MO": "IMF IFS qua WB", "BN.CAB.XOKA.GD.ZS": "IMF BOP qua WB",
       "DT.DOD.DSTC.IR.ZS": "WB International Debt Statistics", "DT.DOD.DECT.GN.ZS": "WB International Debt Statistics",
       "FB.AST.NPER.ZS": "IMF Financial Soundness Indicators qua WB", "EG.USE.ELEC.KH.PC": "IEA qua WB"}


def get(url):
    for k in range(4):
        try:
            with urllib.request.urlopen(url, timeout=120) as r:
                return json.load(r)
        except Exception as e:
            print("thu lai", k, url[:90], e, file=sys.stderr)
    raise RuntimeError(url)


def fetch():
    meta = get(WB + "country?format=json&per_page=400")[1]
    econ = {c["id"] for c in meta if c["region"]["value"] != "Aggregates"}
    P, upd = {}, {}
    for ind in IND:
        d, page = {}, 1
        while True:
            m, rows = get(f"{WB}country/all/indicator/{ind}?format=json&per_page=20000&page={page}&date=1985:{Y1}")
            upd[ind] = m.get("lastupdated")
            for r in rows or []:
                if r["value"] is not None and r["countryiso3code"] in econ:
                    d.setdefault(r["countryiso3code"], {})[int(r["date"])] = r["value"]
            if page >= m["pages"]:
                break
            page += 1
        P[ind] = d
        print(ind, len(d), "nuoc", file=sys.stderr)
    # Bien gia khung hoang ngan hang: Global Financial Development Database (nguon 32), lay tu Laeven & Valencia (IMF)
    try:
        d, page = {}, 1
        while True:
            m, rows = get(f"{WB}country/all/indicator/{BC}?source=32&format=json&per_page=20000&page={page}&date=1985:{Y1}")
            upd[BC] = m.get("lastupdated")
            for r in rows or []:
                if r["value"] is not None and r["countryiso3code"] in econ:
                    d.setdefault(r["countryiso3code"], {})[int(r["date"])] = r["value"]
            if page >= m["pages"]:
                break
            page += 1
        P[BC] = d
        print(BC, len(d), "nuoc", file=sys.stderr)
    except Exception as e:
        print("Khong tai duoc bien khung hoang:", e, file=sys.stderr)
        P[BC] = {}
    return P, sorted(econ), upd


def g(P, ind, c, y):
    return P[ind].get(c, {}).get(y)


def avg(P, ind, c, ys):
    v = [g(P, ind, c, y) for y in ys]
    return None if None in v else sum(v) / len(v)


# ---- Tin hieu do ben: (ham, chieu ky vong +1 = cao hon thi de cham lai hon, nhom) ----
def s_credit(P, c, t):
    a, b = g(P, "FD.AST.PRVT.GD.ZS", c, t), g(P, "FD.AST.PRVT.GD.ZS", c, t - 3)
    return None if a is None or b is None else a - b

def s_icor(P, c, t):
    i, gg = avg(P, "NE.GDI.TOTL.ZS", c, range(t - 4, t + 1)), avg(P, "NY.GDP.MKTP.KD.ZG", c, range(t - 4, t + 1))
    return None if i is None or gg is None or gg <= 0.5 else i / gg

def s_lvl(ind, n=1):
    return lambda P, c, t: avg(P, ind, c, range(t - n + 1, t + 1))

def s_savgap(P, c, t):
    a, b = avg(P, "NY.GNS.ICTR.ZS", c, range(t - 2, t + 1)), avg(P, "NE.GDI.TOTL.ZS", c, range(t - 2, t + 1))
    return None if a is None or b is None else a - b

def s_pastg(P, c, t):
    return avg(P, "NY.GDP.MKTP.KD.ZG", c, range(t - 2, t + 1))

SIG = {
    "toc_do_qua_khu": (s_pastg, +1, "Mốc cơ sở: tăng trưởng 3 năm qua", "NY.GDP.MKTP.KD.ZG"),
    "tin_dung_3n": (s_credit, +1, "Tín dụng tư nhân/GDP tăng trong 3 năm (điểm %)", "FD.AST.PRVT.GD.ZS"),
    "icor_5n": (s_icor, +1, "ICOR xấp xỉ 5 năm", "NE.GDI.TOTL.ZS"),
    "m2_3n": (s_lvl("FM.LBL.BMNY.ZG", 3), +1, "Tăng M2 bình quân 3 năm (%)", "FM.LBL.BMNY.ZG"),
    "lai_thuc": (s_lvl("FR.INR.RINR"), -1, "Lãi suất thực (%)", "FR.INR.RINR"),
    "lam_phat": (s_lvl("FP.CPI.TOTL.ZG"), +1, "Lạm phát (%)", "FP.CPI.TOTL.ZG"),
    "du_tru": (s_lvl("FI.RES.TOTL.MO"), -1, "Dự trữ (tháng nhập khẩu)", "FI.RES.TOTL.MO"),
    "vang_lai_3n": (s_lvl("BN.CAB.XOKA.GD.ZS", 3), -1, "Cán cân vãng lai/GDP bình quân 3 năm (%)", "BN.CAB.XOKA.GD.ZS"),
    "no_ngan_han_du_tru": (s_lvl("DT.DOD.DSTC.IR.ZS"), +1, "Nợ nước ngoài ngắn hạn / dự trữ (%)", "DT.DOD.DSTC.IR.ZS"),
    "no_nuoc_ngoai": (s_lvl("DT.DOD.DECT.GN.ZS"), +1, "Nợ nước ngoài / GNI (%)", "DT.DOD.DECT.GN.ZS"),
    "no_xau": (s_lvl("FB.AST.NPER.ZS"), +1, "Nợ xấu ngân hàng (% dư nợ)", "FB.AST.NPER.ZS"),
    "tiet_kiem_tru_dau_tu": (s_savgap, -1, "Tiết kiệm − đầu tư (% GDP, bình quân 3 năm)", "NY.GNS.ICTR.ZS"),
}


def outcome(P, c, t):
    past, fut = avg(P, "NY.GDP.MKTP.KD.ZG", c, range(t - 2, t + 1)), avg(P, "NY.GDP.MKTP.KD.ZG", c, (t + 1, t + 2))
    if past is None or fut is None or any(t - 2 <= b <= t + 2 for b in BAD):
        return None
    return 1 if fut - past <= SLOW else 0, past


def outcome5(P, c, t):
    past, fut = avg(P, "NY.GDP.MKTP.KD.ZG", c, range(t - 2, t + 1)), avg(P, "NY.GDP.MKTP.KD.ZG", c, range(t + 1, t + 6))
    if past is None or fut is None or any(t - 2 <= b <= t + 5 for b in BAD):
        return None
    return 1 if fut - past <= SLOW else 0, past


def outcome_bc(P, c, t):
    d = P.get(BC, {}).get(c, {})
    if any(d.get(y) is None for y in range(t, t + 4)) or d.get(t) == 1:
        return None
    past = avg(P, "NY.GDP.MKTP.KD.ZG", c, range(t - 2, t + 1))
    if past is None:
        return None
    start = any(d.get(y) == 1 and d.get(y - 1) == 0 for y in range(t + 1, t + 4))
    return (1 if start else 0), past


EVENTS = {"cham_2n": (outcome, "Tăng trưởng 2 năm sau giảm ≥2 điểm % so với 3 năm trước"),
          "cham_5n": (outcome5, "Tăng trưởng bình quân 5 năm sau giảm ≥2 điểm % so với 3 năm trước"),
          "khung_hoang_nh": (outcome_bc, "Khủng hoảng ngân hàng hệ thống bắt đầu trong 3 năm tới (Laeven–Valencia, IMF)")}


def auc(pairs):
    """pairs: (score, label). Mann-Whitney, xu ly hoa."""
    pos = [s for s, y in pairs if y == 1]; neg = [s for s, y in pairs if y == 0]
    if len(pos) < 15 or len(neg) < 15:
        return None
    allv = sorted((s, y) for s, y in pairs)
    ranks, i = {}, 0
    rk = [0.0] * len(allv)
    while i < len(allv):
        j = i
        while j + 1 < len(allv) and allv[j + 1][0] == allv[i][0]:
            j += 1
        for k in range(i, j + 1):
            rk[k] = (i + j) / 2 + 1
        i = j + 1
    rp = sum(r for r, (s, y) in zip(rk, allv) if y == 1)
    return (rp - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg))


def strat_auc(rows):
    """rows: (score, label, country, past_growth). AUC trong tung nhom ngu phan vi tang truong qua khu, gop co trong so."""
    if len(rows) < 100:
        return None
    ps = sorted(r[3] for r in rows); cut = [ps[int(len(ps) * q / 5)] for q in range(1, 5)]
    import bisect
    grp = {}
    for r in rows:
        grp.setdefault(bisect.bisect_right(cut, r[3]), []).append((r[0], r[1]))
    num = den = 0.0
    for g_ in grp.values():
        npos = sum(y for _, y in g_); nneg = len(g_) - npos
        a = auc(g_)
        if a is not None:
            num += a * npos * nneg; den += npos * nneg
    return num / den if den else None


def boot_fn(rows, fn, B=200):
    by = {}
    for r in rows:
        by.setdefault(r[2], []).append(r)
    cs = list(by); vals = []
    for _ in range(B):
        a = fn([r for c in (random.choice(cs) for _ in cs) for r in by[c]])
        if a is not None:
            vals.append(a)
    vals.sort()
    if len(vals) < 50:
        return None, None
    return vals[int(.05 * len(vals))], vals[int(.95 * len(vals)) - 1]


def boot(rows, B=300):
    """rows: (score, label, country). Cum bootstrap theo nuoc -> khoang 5%-95%."""
    by = {}
    for r in rows:
        by.setdefault(r[2], []).append(r)
    cs = list(by)
    vals = []
    for _ in range(B):
        smp = [r for c in (random.choice(cs) for _ in cs) for r in by[c]]
        a = auc([(s, y) for s, y, _ in smp])
        if a is not None:
            vals.append(a)
    vals.sort()
    if len(vals) < 50:
        return None, None
    return vals[int(.05 * len(vals))], vals[int(.95 * len(vals)) - 1]


def collect(P, cs, t0, t1, fast=False, outf=None):
    outf = outf or outcome
    out = {k: [] for k in SIG}
    for c in cs:
        for t in range(t0, t1 + 1):
            o = outf(P, c, t)
            if o is None or (fast and o[1] < 5):
                continue
            for k, (fn, d, _, _) in SIG.items():
                v = fn(P, c, t)
                if v is not None and math.isfinite(v):
                    out[k].append((d * v, o[0], c, t, o[1]))
    return out


def evaluate(rows):
    res = {}
    for k, rr in rows.items():
        a = auc([(s, y) for s, y, _, _, _ in rr])
        lo, hi = boot([(s, y, c) for s, y, c, _, _ in rr]) if a is not None else (None, None)
        sa = strat_auc([(s, y, c, pg) for s, y, c, _, pg in rr]) if k != "toc_do_qua_khu" else None
        slo, shi = boot_fn([(s, y, c, pg) for s, y, c, _, pg in rr], strat_auc) if sa is not None else (None, None)
        res[k] = {"auc": None if a is None else round(a, 3), "ci90": [None if lo is None else round(lo, 3), None if hi is None else round(hi, 3)],
                  "auc_phan_tang": None if sa is None else round(sa, 3), "ci90_phan_tang": [None if slo is None else round(slo, 3), None if shi is None else round(shi, 3)],
                  "n": len(rr), "so_nuoc": len({r[2] for r in rr}), "ty_le_su_kien": round(sum(r[1] for r in rr) / len(rr), 3) if rr else None}
    return res


def pct_rank(sorted_ref, v):
    import bisect
    return bisect.bisect_left(sorted_ref, v) / len(sorted_ref) if sorted_ref else None


def out_of_sample(P, cs, outf=None, tr=(1995, 2007), te=(2010, 2017), label=None):
    outf = outf or outcome
    train = collect(P, cs, tr[0], tr[1], outf=outf)
    ev = evaluate(train)
    base = ev["toc_do_qua_khu"]["auc"] or 0.5
    chosen = [k for k, v in ev.items() if k != "toc_do_qua_khu" and v["auc_phan_tang"] and v["auc_phan_tang"] >= 0.53
              and v["ci90_phan_tang"][0] and v["ci90_phan_tang"][0] > 0.5 and v["so_nuoc"] >= 40]
    ref = {k: sorted(r[0] for r in train[k]) for k in chosen}

    def comp(c, t):
        sc = []
        for k in chosen:
            fn, d, _, _ = SIG[k]
            v = fn(P, c, t)
            if v is not None and math.isfinite(v):
                sc.append(pct_rank(ref[k], d * v))
        return sum(sc) / len(sc) if sc and len(sc) >= math.ceil(len(chosen) / 2) else None

    def test(t0, t1, fast=False):
        pr, pb = [], []
        for c in cs:
            for t in range(t0, t1 + 1):
                o = outf(P, c, t)
                if o is None or (fast and o[1] < 5):
                    continue
                v = comp(c, t)
                b = s_pastg(P, c, t)
                if v is not None and b is not None:
                    pr.append((v, o[0], c, o[1])); pb.append((b, o[0], c))
        a, ab = auc([(r[0], r[1]) for r in pr]), auc([(s, y) for s, y, _ in pb])
        sa = strat_auc(pr); slo, shi = boot_fn(pr, strat_auc) if sa is not None else (None, None)
        lo, hi = boot([(r[0], r[1], r[2]) for r in pr]) if a is not None else (None, None)
        # tinh rieng: ty le cham lai theo nhom diem
        qs = {}
        for s, y, _, _ in pr:
            q = min(4, int(s * 5)); qs.setdefault(q, []).append(y)
        return {"auc": a and round(a, 3), "ci90": [lo and round(lo, 3), hi and round(hi, 3)], "auc_moc_co_so": ab and round(ab, 3), "auc_phan_tang": sa and round(sa, 3), "ci90_phan_tang": [slo and round(slo, 3), shi and round(shi, 3)],
                "n": len(pr), "so_nuoc": len({r[2] for r in pr}),
                "ty_le_theo_ngu_phan_vi": {str(q + 1): round(sum(v) / len(v), 3) for q, v in sorted(qs.items()) if len(v) >= 20}}

    # gia tri hien tai cua Viet Nam
    vn = {}
    for k in chosen + ["toc_do_qua_khu"]:
        fn, d, _, _ = SIG[k]
        for t in range(Y1, 1995, -1):
            v = fn(P, "VNM", t)
            if v is not None:
                vn[k] = {"nam": t, "gia_tri": round(v, 2), "phan_vi_rui_ro": round(pct_rank(ref.get(k, sorted(r[0] for r in train[k])), d * v), 3)}
                break
    vc = {}
    for t in range(Y1, 2015, -1):
        v = comp("VNM", t)
        if v is not None:
            vc = {"nam": t, "diem_rui_ro": round(v, 3)}
            break
    return {"giai_doan_hoc": f"t = {tr[0]}–{tr[1]}", "giai_doan_kiem": label or f"t = {te[0]}–{te[1]}",
            "auc_moc_co_so_giai_doan_hoc": base, "tieu_chi_chon": "AUC phân tầng giai đoạn học ≥ 0,53, cận dưới khoảng tin cậy 90% > 0,5, ≥ 40 nước", "chi_so_duoc_chon": chosen, "kiem_tat_ca": test(*te),
            "kiem_nuoc_tang_nhanh": test(te[0], te[1], True), "viet_nam": vn, "viet_nam_tong_hop": vc}


def realness(P, cs):
    """Do that: tuong quan tang truong chi so vat ly/thuc voi tang truong GDP (gop moi nuoc, bo 2020-21)."""
    def corr(xs, ys):
        n = len(xs); mx, my = sum(xs) / n, sum(ys) / n
        sxy = sum((a - mx) * (b - my) for a, b in zip(xs, ys)); sx = math.sqrt(sum((a - mx) ** 2 for a in xs)); sy = math.sqrt(sum((b - my) ** 2 for b in ys))
        return sxy / (sx * sy) if sx and sy else None
    out = {}
    for key, ind, conv, ref in (("dien_nguoi", "EG.USE.ELEC.KH.PC", True, "NY.GDP.PCAP.KD.ZG"),
                                ("xuat_khau", "NE.EXP.GNFS.KD.ZG", False, "NY.GDP.MKTP.KD.ZG"),
                                ("cong_nghiep", "NV.IND.TOTL.KD.ZG", False, "NY.GDP.MKTP.KD.ZG")):
        xs, ys, last_vn, last_all = [], [], None, None
        for c in cs:
            for t in range(1991, Y1 + 1):
                if t in BAD:
                    continue
                if conv:
                    a, b = g(P, ind, c, t), g(P, ind, c, t - 1)
                    x = None if a is None or b is None or b <= 0 else (a / b - 1) * 100
                else:
                    x = g(P, ind, c, t)
                y = g(P, ref, c, t)
                if x is not None and y is not None and abs(x) < 60:
                    xs.append(x); ys.append(y)
        ycs = [max(P[ind][c]) for c in P[ind] if P[ind][c]]
        out[key] = {"tuong_quan_voi_gdp": round(corr(xs, ys), 3) if len(xs) > 30 else None, "n": len(xs),
                    "nam_moi_nhat_vn": max(P[ind].get("VNM", {0: 0})), "nam_moi_nhat_pho_bien": max(set(ycs), key=ycs.count) if ycs else None}
    return out


def coverage(P):
    out = {}
    for ind in IND:
        d = P[ind]
        lasts = [max(v) for v in d.values() if v]
        out[ind] = {"ten": IND[ind], "nguon": SRC.get(ind, "Tài khoản quốc gia qua WB"), "so_nuoc": len(d),
                    "vn_nam_moi_nhat": max(d["VNM"]) if d.get("VNM") else None,
                    "vn_so_nam": len(d.get("VNM", {})),
                    "nam_moi_nhat_pho_bien": max(set(lasts), key=lasts.count) if lasts else None}
    return out


def quantiles(P, cs):
    allr = collect(P, cs, 1995, Y1)
    out = {}
    for k, (fn, d, _, _) in SIG.items():
        ref = sorted(r[0] for r in allr[k])
        if ref:
            out[k] = {"chieu": d, "q": [round(ref[min(len(ref) - 1, int(i / 100 * len(ref)))], 3) for i in range(101)]}
    return out


def vn_percentiles(P, cs):
    """Phan vi rui ro hien tai cua Viet Nam so voi phan phoi lich su moi nuoc 1995-nay (chieu da quy ve: cao = rui ro hon)."""
    allr = collect(P, cs, 1995, Y1)
    out = {}
    for k, (fn, d, _, ind) in SIG.items():
        ref = sorted(r[0] for r in allr[k])
        for t in range(Y1, 1995, -1):
            v = fn(P, "VNM", t)
            if v is not None and math.isfinite(v):
                out[k] = {"nam": t, "gia_tri": round(v, 2), "phan_vi_rui_ro": round(pct_rank(ref, d * v), 3),
                          "tre": Y1 - 1 - t}
                break
    return out


if __name__ == "__main__":
    P, cs, upd = fetch()
    res = {"tao_luc": datetime.datetime.utcnow().isoformat(timespec="seconds") + "Z",
           "su_kien": "Chậm lại = tăng trưởng GDP thực bình quân t+1,t+2 thấp hơn bình quân t−2..t từ 2 điểm % trở lên; bỏ mọi cửa sổ chạm 2020–2021.",
           "wb_cap_nhat": upd, "phu_song": coverage(P),
           "chi_so": {k: {"mo_ta": v[2], "chieu": v[1], "ma_wb": v[3]} for k, v in SIG.items()},
           "toan_mau": evaluate(collect(P, cs, 1995, Y1)),
           "nuoc_tang_nhanh": evaluate(collect(P, cs, 1995, Y1, fast=True)),
           "ngoai_mau": out_of_sample(P, cs, label="t = 2010–2017 (sự kiện đến 2019; sau đó vướng COVID)"),
           "khung_hoang_theo_giai_doan": {"1990–2003": evaluate(collect(P, cs, 1990, 2003, outf=outcome_bc)),
                                          "2004–2014": evaluate(collect(P, cs, 2004, 2014, outf=outcome_bc))},
           "ngoai_mau_khung_hoang": out_of_sample(P, cs, outcome_bc, (1990, 2003), (2004, 2014), "t = 2004–2014 (gồm làn sóng khủng hoảng 2007–2009)"), "vn_phan_vi": vn_percentiles(P, cs), "phan_phoi": quantiles(P, cs),
           "theo_su_kien": {k: {"mo_ta": m, "toan_mau": evaluate(collect(P, cs, 1995, Y1, outf=f)),
                                "nuoc_tang_nhanh": evaluate(collect(P, cs, 1995, Y1, fast=True, outf=f))} for k, (f, m) in EVENTS.items()}, "do_that": realness(P, cs)}
    json.dump(res, open("data/backtest2.json", "w"), ensure_ascii=False, indent=1)
    print(json.dumps(res["ngoai_mau"], ensure_ascii=False, indent=1))
