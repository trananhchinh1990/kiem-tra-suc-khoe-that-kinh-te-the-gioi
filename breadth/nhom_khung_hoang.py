"""Mệnh đề 4 cải tiến: nhóm theo đợt khủng hoảng (kiểu hai tầng, Dunn-Wasserman-Ramdas) + lấy mẫu con một pha mỗi nhóm.
Khai báo trước: đợt = chuỗi tháng liên tiếp có >=25% thị trường (trong số đang có dữ liệu) ở pha xấu, gộp khe <=6 tháng; pha thuộc đợt chứa tháng bắt đầu của nó;
pha bắt đầu ngoài mọi đợt thành nhóm theo năm bắt đầu. Pha tham chiếu: đã đóng trước tháng bắt đầu của pha đích, thuộc nhóm có chỉ số nhỏ hơn.
Chay: python3 breadth/nhom_khung_hoang.py -> nhom_khung_hoang.json"""
import json, os, numpy as np, pandas as pd
D_ = os.path.dirname(os.path.abspath(__file__)) + "/"
W = pd.read_csv(D_ + "pha_the_gioi.csv"); W = W[W.dong].copy()
to_m = lambda s: pd.Period(s, "M").ordinal
W["b"], W["e"] = W.bd.map(to_m), W.kt.map(to_m)
months = np.arange(W.b.min(), W.e.max() + 1)
# dem so thi truong dang o pha xau va so thi truong co du lieu (tu thang phan dau cua nuoc den thang cuoi pha cuoi)
act = np.zeros(len(months)); cov = np.zeros(len(months))
for c, g in W.groupby("nuoc"):
    lo, hi = g.b.min(), g.e.max(); cov[(months >= lo) & (months <= hi)] += 1
    for _, r in g.iterrows(): act[(months >= r.b) & (months < r.e)] += 1
share = np.where(cov >= 8, act / np.maximum(cov, 1), 0)
hot = share >= 0.25
ep = np.zeros(len(months), int); cur = 0; gap = 99
for i, h in enumerate(hot):
    if h:
        if gap > 6: cur += 1
        ep[i] = cur; gap = 0
        # tro lai khe: gan nhan cac thang trong khe
    else: gap += 1
# gop khe <=6: dien lai nhan trong khe cho cung dot
last = 0
for i in range(len(ep)):
    if ep[i]: last = ep[i]
    elif last and any(ep[i:i + 7]) and ep[i:i + 7].max() == last: ep[i] = last
W["nhom"] = [("E%d" % ep[b - months[0]]) if ep[b - months[0]] else "Y%d" % (pd.Period(ordinal=b, freq="M").year) for b in W.b]
# thu tu thoi gian cua nhom = thang bat dau som nhat
order = W.groupby("nhom").b.min().sort_values(); gi = {k: i for i, k in enumerate(order.index)}; W["gi"] = W.nhom.map(gi)
G = len(order); print("so nhom", G, "so dot E", sum(k.startswith("E") for k in order.index), "co nhom 1 pha", int((W.groupby("nhom").size() == 1).sum()))
rng = np.random.default_rng(5); R = 300
def kq(r, reps, g):
    o = {}
    srt = np.sort(reps, 1)[:, ::-1]
    for L in (0.8, 0.9):
        k = int(np.floor((1 - L) * (g + 1)))
        key = int(L * 100)
        if k < 1: o["cov%d" % key] = o["thr%d" % key] = o["lb%d" % key] = np.nan; continue
        o["cov%d" % key] = float((r.D <= srt[:, k - 1]).mean()); o["thr%d" % key] = float(np.median(srt[:, k - 1])); o["lb%d" % key] = 1 - k / (g + 1)
    return o
rows = []
for j, r in W.iterrows():
    ref = W[(W.e < r.b) & (W.gi < r.gi)]
    gs = ref.groupby("gi").D.apply(np.array)
    if len(gs) < 5: continue
    thr = np.array([max(rng.choice(a) for _ in [0]) for a in gs for _ in range(1)])  # placeholder
    reps = np.array([[rng.choice(a) for a in gs] for _ in range(R)])         # R x G
    mx = reps.max(1)
    rows.append(dict(nhom=r.nhom, gi=r.gi, D=r.D, G=len(gs), cov=float((r.D <= mx).mean()), med_thr=float(np.median(mx)),
                     nom=len(gs) / (len(gs) + 1), max_all=float(ref.D.max()), q90_all=float(np.quantile(ref.D, 0.9)),
                     cov_maxall=float(r.D <= ref.D.max()), cov_q90=float(r.D <= np.quantile(ref.D, 0.9)),
                     **kq(r, reps, len(gs))))
T = pd.DataFrame(rows)
pe = T.groupby("nhom").agg(c80=("cov80", "mean"), c90=("cov90", "mean"), t80=("thr80", "median"), t90=("thr90", "median"), l80=("lb80", "mean"), l90=("lb90", "mean"), cov=("cov", "mean"), nom=("nom", "mean"), n=("D", "size"), thr=("med_thr", "median"), cq90=("cov_q90", "mean"), cmax=("cov_maxall", "mean"))
out = {"k_lon_nhat": {L: {"do_phu_theo_pha": round(float(T["cov%d" % L].mean()), 3), "do_phu_theo_nhom": round(float(pe["c%d" % L].mean()), 3), "can_duoi_ly_thuyet": round(float(T["lb%d" % L].mean()), 3), "can_trung_vi": round(float(T["thr%d" % L].median()), 1), "nhom_te_nhat": [pe["c%d" % L].idxmin(), round(float(pe["c%d" % L].min()), 3)]} for L in (80, 90)}, "G": G, "so_pha_danh_gia": len(T), "so_nhom_danh_gia": len(pe),
       "do_phu_theo_pha": round(float(T["cov"].mean()), 3), "moc_ly_thuyet_tb": round(float(T.nom.mean()), 3),
       "do_phu_theo_nhom": round(float(pe["cov"].mean()), 3), "nhom_te_nhat": [pe["cov"].idxmin(), round(float(pe["cov"].min()), 3), int(pe.loc[pe["cov"].idxmin(), "n"])],
       "so_nhom_duoi_moc_0.1": int(((pe.nom - pe["cov"]) > 0.1).sum()),
       "can_trung_vi": round(float(T.med_thr.median()), 1), "max_moi_pha_trung_vi": round(float(T.max_all.median()), 1),
       "do_phu_max_gop": round(float(T.cov_maxall.mean()), 3), "do_phu_q90_gop": round(float(T.cov_q90.mean()), 3),
       "do_phu_q90_gop_theo_nhom": round(float(pe.cq90.mean()), 3), "q90_gop_nhom_te_nhat": [pe.cq90.idxmin(), round(float(pe.cq90.min()), 3)]}
print(json.dumps(out, ensure_ascii=False, indent=1)); json.dump(out, open(D_ + "nhom_khung_hoang.json", "w"), ensure_ascii=False, indent=1)
