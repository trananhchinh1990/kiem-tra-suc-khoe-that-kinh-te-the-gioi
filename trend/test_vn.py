"""Kiem 3 quy tac xu huong tren VN-Index thang. Tham so co dinh TRUOC khi xem du lieu:
cua so 10 thang gia (9 loi suat), quy tac 2 bac k=3 (cung do tre ly thuyet voi MA10),
dot giam = zigzag 25% tren gia dong cua cuoi thang. Khong toi uu tham so."""
import json, math, statistics as st

J = json.load(open("trend/vnindex_month.json"))
src = J["nguon"]
def thieu(P):
    a = sorted(P); y0, m0 = map(int, a[0].split("-")); y1, m1 = map(int, a[-1].split("-"))
    return sum(1 for y in range(y0, y1 + 1) for m in range(1, 13) if (y0, m0) <= (y, m) <= (y1, m1) and "%d-%02d" % (y, m) not in P)
main = max(src, key=lambda k: (thieu(src[k]["thang"]) == 0, len(src[k]["thang"])))   # chuoi LIEN TUC dai nhat
P = dict(src[main]["thang"])
# Ghep: tu khi co VNDirect (lien tuc, khop SSI) thi dung VNDirect; truoc do dung chuoi lien tuc dai nhat
ghep = None
if "vndirect" in src and main != "vndirect" and thieu(src["vndirect"]["thang"]) == 0:
    for m, v in src["vndirect"]["thang"].items(): P[m] = v
    ghep = "%s truoc %s, vndirect tu %s" % (main, min(src["vndirect"]["thang"]), min(src["vndirect"]["thang"]))
months = [m for m in sorted(P) if m < J["tao_luc"][:7]]   # bo thang chua ket thuc
# Doi chieu cheo giua cac nguon (sai lech tuong doi lon nhat tren thang chung)
cheo = {}
for k in src:
    if k == main: continue
    com = [m for m in months if m in src[k]["thang"] and m != months[-1]]
    if com:
        d = [abs(src[k]["thang"][m] / P[m] - 1) for m in com]
        cheo.setdefault("_thang_lech", {})[k] = [m for m, x in zip(com, d) if x > 0.01]
        cheo[k] = {"so_thang_chung": len(com), "lech_max_%": round(100 * max(d), 2),
                   "so_thang_lech_>1%": sum(x > 0.01 for x in d)}
p = [math.log(P[m]) for m in months]
N = len(p)

def S_ma(t):   return p[t] - sum(p[t - i] for i in range(10)) / 10
def S_two(t):  return (p[t] - p[t - 3]) / 3 + (p[t - 3] - p[t - 9]) / 6
def S_mom(t):  return p[t] - p[t - 9]
RULES = {"Trung bình động 10 tháng": S_ma, "Hai bậc (3|6)": S_two, "Động lượng 9 tháng": S_mom}

# Zigzag 25% de xac dinh dinh -> day
def zigzag(th=0.25):
    piv, mode, ext = [], None, 0
    for t in range(1, N):
        if mode is None:
            if P[months[t]] / P[months[ext]] - 1 >= th: mode, piv = "up", [("day", ext)]
            elif P[months[t]] / P[months[ext]] - 1 <= -th: mode, piv = "down", [("dinh", ext)]
            if mode: ext = t
            elif abs(p[t] - p[0]) < 1e-12: pass
            continue
        v, e = P[months[t]], P[months[ext]]
        if mode == "up":
            if v > e: ext = t
            elif v / e - 1 <= -th: piv.append(("dinh", ext)); mode, ext = "down", t
        else:
            if v < e: ext = t
            elif v / e - 1 >= th: piv.append(("day", ext)); mode, ext = "up", t
    return piv
piv = zigzag()
events = [(piv[i][1], piv[i + 1][1]) for i in range(len(piv) - 1) if piv[i][0] == "dinh" and piv[i + 1][0] == "day"]

T0 = 9
res = {}
for name, f in RULES.items():
    sig = {t: f(t) >= 0 for t in range(T0, N)}   # True = nam giu thang sau
    # Bao nham: moi lan chuyen sang "ra" ma gia luc vao lai >= gia luc ra
    trades, t = [], T0 + 1
    while t < N:
        if sig[t - 1] and not sig[t]:
            out = t; u = t + 1
            while u < N and not sig[u]: u += 1
            trades.append((out, u if u < N else None)); t = u
        t += 1
    nham = [(months[a], months[b]) for a, b in trades if b is not None and P[months[b]] >= P[months[a]]]
    ev = []
    for pk, tr in events:
        # Neu da o ngoai tu thang dinh -> tranh 100%; nguoc lai lenh ra dau tien trong (dinh, day]
        if not sig[pk - 1] if pk - 1 >= T0 else False: ex = pk
        else: ex = next((t for t in range(max(pk, T0), tr + 1) if not sig[t]), None)
        if ex is None:
            ev.append({"dinh": months[pk], "day": months[tr], "ra": None, "tre_thang": None, "tranh_duoc_%": 0.0}); continue
        tranh = (P[months[ex]] - P[months[tr]]) / (P[months[pk]] - P[months[tr]])
        ev.append({"dinh": months[pk], "day": months[tr], "ra": months[ex], "tre_thang": ex - pk,
                   "tranh_duoc_%": round(100 * min(max(tranh, 0), 1), 1)})
    # Loi suat tich luy de doi chieu (khong phai tieu chi chinh)
    val = 1.0
    for t in range(T0, N - 1):
        if sig[t]: val *= P[months[t + 1]] / P[months[t]]
    yrs = (N - 1 - T0) / 12
    res[name] = {
        "bat_duoc": sum(1 for e in ev if e["tranh_duoc_%"] >= 50), "so_dot": len(events),
        "tranh_duoc_TB_%": round(st.mean(e["tranh_duoc_%"] for e in ev), 1),
        "bao_nham": len(nham), "so_lan_ra": len(trades),
        "tre_trung_vi_thang": st.median(e["tre_thang"] for e in ev if e["tre_thang"] is not None),
        "chi_tiet_dot": ev, "bao_nham_chi_tiet": nham,
        "tang_truong_nam_%": round(100 * (val ** (1 / yrs) - 1), 1),
        "S": [round(f(t), 4) for t in range(T0, N)],
    }
bh = (P[months[-1]] / P[months[T0]]) ** (12 / (N - 1 - T0)) - 1
out = {"nguon_chinh": main, "ghep": ghep, "url": src[main]["url"], "doi_chieu_cheo": cheo, "tu": months[0], "den": months[-1],
       "gia": [round(P[m], 2) for m in months], "thang": months, "dot_giam": [(months[a], months[b], round(100 * (P[months[b]] / P[months[a]] - 1), 1)) for a, b in events],
       "mua_giu_nam_%": round(100 * bh, 1), "quy_tac": res}
json.dump(out, open("trend/vn_trend.json", "w"), ensure_ascii=False, indent=1)
print(main, months[0], months[-1], cheo)
print("Dot giam:", out["dot_giam"])
for k, v in res.items():
    print(k, {x: v[x] for x in ["bat_duoc", "so_dot", "tranh_duoc_TB_%", "bao_nham", "so_lan_ra", "tre_trung_vi_thang", "tang_truong_nam_%"]})
    for e in v["chi_tiet_dot"]: print("   ", e)
print("Mua giu %/nam", out["mua_giu_nam_%"])
