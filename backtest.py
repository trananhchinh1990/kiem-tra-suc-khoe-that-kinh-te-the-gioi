"""Kiem nghiem nguoc tren bang so lieu World Bank nhieu nuoc.
Tin hieu o nam t -> ket qua: tang truong GDP 2 nam sau (t+1,t+2) giam tu 2 diem % tro len
so voi trung binh 3 nam truoc (t-2..t). Bo moi cua so cham vao 2020-2021 (COVID)."""
import statistics as st
G, CR, INV = "NY.GDP.MKTP.KD.ZG", "FD.AST.PRVT.GD.ZS", "NE.GDI.TOTL.ZS"
BAD = (2020, 2021); SLOW = -2.0
CBINS = [("Giảm hoặc không đổi (<0 điểm %)", -1e9, 0), ("Tăng nhẹ (0–5 điểm %)", 0, 5),
         ("Tăng vừa (5–15 điểm %)", 5, 15), ("Tăng nhanh (≥15 điểm %)", 15, 1e9)]
IBINS = [("ICOR thấp (<4,5): hiệu quả tốt", 0, 4.5), ("ICOR trung bình (4,5–6,77)", 4.5, 6.77),
         ("ICOR cao (≥6,77): hiệu quả kém", 6.77, 1e9)]

def _get(d, iso, y): return d.get(iso, {}).get(str(y))

def _window_ok(y0, y1): return not any(y0 <= b <= y1 for b in BAD)

def _signals(panel, iso, t):
    g, cr, inv = panel[G], panel[CR], panel[INV]
    out = {}
    a, b = _get(cr, iso, t), _get(cr, iso, t - 3)
    if a is not None and b is not None: out["credit"] = a - b
    iv = [_get(inv, iso, y) for y in range(t - 4, t + 1)]; gv = [_get(g, iso, y) for y in range(t - 4, t + 1)]
    if None not in iv and None not in gv:
        m = sum(gv) / 5
        if m > 0.5: out["icor"] = (sum(iv) / 5) / m
    return out

def _outcome(panel, iso, t):
    g = panel[G]
    past = [_get(g, iso, y) for y in range(t - 2, t + 1)]; fut = [_get(g, iso, y) for y in (t + 1, t + 2)]
    if None in past or None in fut or not _window_ok(t - 2, t + 2): return None
    return sum(fut) / 2 - sum(past) / 3, sum(past) / 3

def _table(rows, bins):
    res = []
    for lab, lo, hi in bins:
        sel = [r for r in rows if lo <= r[0] < hi]
        n = len(sel)
        res.append({"nhan": lab, "n": n, "so_nuoc": len({r[3] for r in sel}),
                    "ty_le_cham": round(sum(1 for r in sel if r[1] <= SLOW) / n, 3) if n >= 30 else None,
                    "trung_vi_thay_doi": round(st.median(r[1] for r in sel), 2) if n >= 30 else None})
    return res

def build(panel, countries, vn="VNM", last_year=2025):
    rows = {"credit": [], "icor": []}
    for iso in countries:
        for t in range(1995, last_year):
            o = _outcome(panel, iso, t)
            if o is None: continue
            for k, v in _signals(panel, iso, t).items(): rows[k].append((v, o[0], o[1], iso))
    out = {"dinh_nghia": "Chậm lại = tăng trưởng GDP 2 năm sau thấp hơn trung bình 3 năm trước từ 2 điểm % trở lên. Bỏ mọi cửa sổ chạm 2020–2021. Ngưỡng báo cáo: mỗi nhóm cần ≥30 quan sát.",
           "so_nuoc": len({r[3] for v in rows.values() for r in v}), "nhom": {}}
    for name, flt in (("tat_ca", lambda r: True), ("tang_nhanh", lambda r: r[2] >= 5)):
        allr = [r for k in rows for r in rows[k]]
        base = [r for r in rows["credit"] if flt(r)]
        out["nhom"][name] = {
            "co_so": {"n": len(base), "ty_le_cham": round(sum(1 for r in base if r[1] <= SLOW) / len(base), 3) if base else None},
            "credit": _table([r for r in rows["credit"] if flt(r)], CBINS),
            "icor": _table([r for r in rows["icor"] if flt(r)], IBINS)}
    # tin hieu hien tai cua Viet Nam: nam moi nhat co du so lieu
    cur = {}
    for k in ("credit", "icor"):
        for t in range(last_year + 1, 1995, -1):
            s = _signals(panel, vn, t)
            if k in s: cur[k] = {"nam": t, "gia_tri": round(s[k], 2)}; break
    out["viet_nam"] = cur
    return out
