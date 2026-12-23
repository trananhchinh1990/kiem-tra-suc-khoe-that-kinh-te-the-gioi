#!/usr/bin/env python3
"""Nhanh 1 - Kinh te the gioi: 5 chi so + o "kinh te thuc va tai chinh" -> data/the_gioi.json
  python3 the_gioi/tinh.py <thu_muc_raw>
Chi dung so that da cong bo va phep tinh co ban: thay doi 12 thang, dem ty le nuoc, trung binh, phan vi.
Nguon nao loi thi giu so cu va danh dau, khong uoc luong."""
import sys, os, json, datetime
import pandas as pd, numpy as np
RAW = sys.argv[1] if len(sys.argv) > 1 else "raw_tg"
RA = "data/the_gioi.json"
CU = json.load(open(RA)) if os.path.exists(RA) else {}
META = json.load(open(f"{RAW}/meta.json"))
NAY = datetime.datetime.now(datetime.timezone.utc)
HOM_NAY = pd.Timestamp(NAY.date())
TU = "2000-01"
PM = lambda s: pd.PeriodIndex(s, freq="M")

# ---------------------------------------------------------------- doc nguon
def fred(s):
    d = pd.read_csv(f"{RAW}/fred_{s}.csv"); d.columns = ["d", "v"]
    x = pd.Series(pd.to_numeric(d.v, errors="coerce").values, index=pd.to_datetime(d.d)).dropna()
    if x.empty: raise ValueError("rong")
    return x
def bis(f, cot="REF_AREA", loc=None):
    d = pd.read_csv(f"{RAW}/{f}.csv", low_memory=False)
    if loc: d = d.query(loc)
    d = d[pd.to_numeric(d.OBS_VALUE, errors="coerce").notna()].copy(); d["OBS_VALUE"] = d.OBS_VALUE.astype(float)
    d = d.drop_duplicates([cot, "TIME_PERIOD"], keep="last")
    p = d.pivot(index="TIME_PERIOD", columns=cot, values="OBS_VALUE")
    # quy -> thang cuoi quy
    p.index = pd.PeriodIndex([pd.Period(t.replace("-Q", "Q"), freq="Q").asfreq("M", "end") if "Q" in t else pd.Period(t, freq="M") for t in p.index], freq="M")
    return p.sort_index()
def thang(x):            # gia tri cuoi cung trong thang; nho ngay that cua diem cuoi
    y = x.groupby(PM(x.index)).last(); y.attrs["ngay"] = str(x.index[-1].date()); return y
def yoy(x):              # so voi dung thang nay nam truoc; thieu thang thi de trong
    y = x.reindex(pd.period_range(x.index[0], x.index[-1], freq="M")); r = (y / y.shift(12) - 1) * 100
    r = r.dropna(); r.attrs = dict(x.attrs); return r
def yoy_ngay(x, lui=pd.DateOffset(years=1)):         # so hang ngay / hang tuan: so voi dung ngay nay nam truoc (so gan nhat truoc do, cach toi da 10 ngay)
    k = x.index - lui; vt = x.index.searchsorted(k, side="right") - 1; ok = vt >= 0
    a = x.index[np.maximum(vt, 0)]; ok &= (k - a).days <= 10
    r = pd.Series(np.where(ok, (x.values / x.values[np.maximum(vt, 0)] - 1) * 100, np.nan), index=x.index).dropna()
    return thang(r)

LOI = {}
def thu(ten, f):
    try: return f()
    except Exception as e: LOI[ten] = f"{type(e).__name__}: {e}"[:200]; return None
LS = thu("bis_lai_suat", lambda: bis("bis_lai_suat")); LP = thu("bis_lam_phat", lambda: bis("bis_lam_phat"))
CLI = thu("oecd_cli", lambda: bis("oecd_cli"))
def ty_le(df, dk, toi_thieu):   # % so nuoc thoa dieu kien, chi tinh thang co du so nuoc
    ok = df.notna(); n = ok.sum(axis=1); r = (dk & ok).sum(axis=1) / n * 100
    return r[n >= toi_thieu]
def that_chat():                # % NHTW co lai suat cao hon 6 thang truoc, tru % co lai suat thap hon
    a = LS.drop(columns=[c for c in ("GR","HR","AR") if c in LS]).ffill(limit=2); b = a.shift(6); ok = a.notna() & b.notna()
    n = ok.sum(axis=1); r = (((a > b) & ok).sum(axis=1) - ((a < b) & ok).sum(axis=1)) / n * 100
    return r[n >= 20]
# ---------------------------------------------------------------- quy tac trang thai: 0 tot, 1 can chu y, 2 xau
def cao_xau(v, d): return lambda x: 2 if x >= d else 1 if x >= v else 0
def thap_xau(v, d): return lambda x: 2 if x < d else 1 if x < v else 0
F = lambda s: f"https://fred.stlouisfed.org/series/{s}"
B = "https://data.bis.org/topics/"; O = "https://www.oecd.org/en/data/indicators/composite-leading-indicator-cli.html"
# id, nhom, ten, don vi, so le, tan suat, ham lay chuoi, quy tac (None = quy tac CLI 4 pha), mo ta quy tac, vi sao xem, nguon, url
DS = [
 ("cli_g20","tang_truong","Chỉ báo dẫn dắt G20 (OECD)","điểm",2,"M",lambda:CLI["G20"].dropna(),None,"Xanh: trên 100 và đang tăng (so 6 tháng trước). Đỏ: dưới 100 và đang giảm. Vàng: còn lại","Đo nhịp chu kỳ của nhóm nước chiếm phần lớn GDP thế giới; 100 là xu hướng dài hạn","OECD",O),
 ("lp_rong","lam_phat","Tỷ lệ nước lạm phát trên 4%","% số nước",0,"M",lambda:ty_le(LP,LP>4,40),cao_xau(30,50),"Vàng ≥ 30%, đỏ ≥ 50% số nước BIS theo dõi (khoảng 60)","Lạm phát cục bộ hay lan khắp thế giới","BIS, tự đếm",B+"CPI"),
 ("that_chat","tien_te","Ngân hàng trung ương thắt chặt hay nới lỏng","điểm %",0,"M",that_chat,cao_xau(10,40),"% số nước có lãi suất cao hơn 6 tháng trước trừ % số nước thấp hơn. Vàng ≥ +10, đỏ ≥ +40; số âm là đang nới lỏng","Hướng đi chung của tiền rẻ hay tiền đắt","BIS, tự đếm",B+"CBPOL"),
 ("nfci","cang_thang","Điều kiện tài chính Mỹ (NFCI)","điểm",2,"W",lambda:thang(fred("NFCI")),cao_xau(-.25,0),"Vàng ≥ −0,25, đỏ ≥ 0 (chặt hơn bình quân dài hạn)","Gộp 105 chỉ số về vay mượn, rủi ro, đòn bẩy","FRED (Fed Chicago)",F("NFCI")),
 ("usd","tien_te","Sức mạnh đồng USD","% so cùng kỳ",1,"D",lambda:yoy_ngay(fred("DTWEXBGS")),cao_xau(3,6),"Vàng ≥ +3%, đỏ ≥ +6% trong 12 tháng","USD tăng mạnh gây áp lực tỷ giá và rút vốn ở nước mới nổi","FRED (Fed)",F("DTWEXBGS")),
 ("us_pce","tang_truong","Tiêu dùng thực Mỹ","% so cùng kỳ",1,"M",lambda:yoy(thang(fred("PCEC96"))),thap_xau(2,1),"Vàng < 2%, đỏ < 1%","Nguồn cầu lớn nhất cho hàng xuất khẩu","FRED (BEA)",F("PCEC96")),
]
CHINH = ["cli_g20", "lp_rong", "that_chat", "nfci", "usd"]            # us_pce chi dung cho o "thuc va tai chinh"
HAN = {"D":(1,14),"W":(1,28),"M":(3,125),"Q":(9,300)}   # (so thang duoc giu so gan nhat, so ngay toi da truoc khi coi la cu)

def trang_thai(x, f):
    if f is not None: return x.map(f)
    c = x - x.shift(6); r = pd.Series(1, index=x.index); r[(x >= 100) & (c > 0)] = 0; r[(x < 100) & (c <= 0)] = 2
    return r[c.notna()]
r_ = lambda v, n=3: None if v is None or not np.isfinite(v) else round(float(v), n)

cu = {c["id"]: c for c in CU.get("chi_bao", [])}; ra = []; bang_tt = {}
MOC = pd.period_range(TU, HOM_NAY.to_period("M"), freq="M")
for id_, nh, ten, dv, le, ts, ham, qt, mo_qt, vs, ng, url in DS:
    x = thu(id_, ham); giu = False
    if x is None:
        if id_ not in cu: continue
        c = cu[id_]; x = pd.Series(c["chuoi"]["v"], index=PM(c["chuoi"]["t"])).dropna(); x.attrs["ngay"] = c["ngay"]; giu = True
    ngay = x.attrs.get("ngay") if ts in "DW" else None
    if ts == "W" or ts == "D": moi = pd.Timestamp(ngay)
    else: moi = x.index[-1].to_timestamp("M").normalize(); ngay = str(x.index[-1])
    tt = trang_thai(x, qt); x = x[x.index >= pd.Period(TU, "M")]; tt = tt[tt.index >= pd.Period(TU, "M")]
    cu_ky = (HOM_NAY - moi).days > HAN[ts][1]
    t1 = x.get(x.index[-1] - 12)
    bang_tt[id_] = (nh, tt.reindex(MOC).ffill(limit=HAN[ts][0]))
    ra.append({"id": id_, "nhom": nh, "ten": ten, "don_vi": dv, "so_le": le, "tan_suat": ts, "gia_tri": r_(x.iloc[-1]), "ngay": ngay,
        "truoc_1_nam": r_(t1), "truoc_6_thang": r_(x.get(x.index[-1] - 6)), "trang_thai": None if cu_ky else int(tt.iloc[-1]), "trang_thai_6t": (lambda z: None if pd.isna(z) else int(z))(bang_tt[id_][1].iloc[-7]), "cu_ky": cu_ky, "giu_so_cu": giu,
        "phan_vi": r_((x < x.iloc[-1]).mean() * 100, 0), "lich_su_%": [r_((tt == k).mean() * 100, 0) for k in (0, 1, 2)], "tu": str(x.index[0]),
        "quy_tac": mo_qt, "vi_sao": vs, "nguon": ng, "url": url, "chuoi": {"t": [str(i) for i in x.index], "v": [r_(v) for v in x]}})

# ---------------------------------------------------------------- ket luan: dem den do, vang, xanh cua 5 chi so
T = pd.DataFrame({k: bang_tt[k][1] for k in CHINH if k in bang_tt})
def ket_luan(r):
    do, xanh = int((r == 2).sum()), int((r == 0).sum())
    return "xau" if do >= 3 else "on" if xanh >= 3 and do <= 1 else "than_trong"
du = T[T.notna().sum(axis=1) == len(CHINH)]
kl = du.apply(ket_luan, axis=1)
nay = T.iloc[-1].dropna()
hn = ket_luan(nay) if len(nay) == len(CHINH) else None
res_kl = {"ma": hn, "do": int((nay == 2).sum()), "vang": int((nay == 1).sum()), "xanh": int((nay == 0).sum()), "tu": str(kl.index[0]),
          "lich_su_%": {k: r_((kl == k).mean() * 100, 0) for k in ("on", "than_trong", "xau")}, "truoc_6_thang": kl.get(kl.index[-1] - 6)}

# ---------------------------------------------------------------- kinh te thuc (chu ky G20) doi chieu tai chinh (NFCI)
tc = CU.get("thuc_tai_chinh")
rec = thu("fred_USREC", lambda: fred("USREC"))
if rec is not None and "cli_g20" in bang_tt and "nfci" in bang_tt:
    rec = rec.groupby(PM(rec.index)).last()
    yeu, de = bang_tt["cli_g20"][1] == 2, bang_tt["nfci"][1] == 0
    co = bang_tt["cli_g20"][1].notna() & bang_tt["nfci"][1].notna()
    sau = pd.Series({m: rec.loc[m + 1:m + 12].max() for m in MOC if m + 12 <= rec.index[-1]})
    bang = []
    for ma, a, b in (("khoe_de", False, True), ("yeu_de", True, True), ("khoe_cang", False, False), ("yeu_cang", True, False)):
        m = co & (yeu == a) & (de == b); k = [t for t in sau.index if m[t]]
        bang.append({"ma": ma, "so_thang": len(k), "so_dot": int((m & ~m.shift(1, fill_value=False)).sum()), "suy_thoai_%": r_(np.mean([sau[t] == 1 for t in k]) * 100, 0) if k else None})
    tc = {"hien_tai": ("yeu" if yeu.iloc[-1] else "khoe") + ("_de" if de.iloc[-1] else "_cang"), "bang": bang,
          "so_suy_thoai": int(((rec[TU:] == 1) & (rec[TU:].shift(1) != 1)).sum())}
    vung = []; b = None
    for m, v in rec[TU:].items():
        if v == 1 and b is None: b = m
        if v != 1 and b is not None: vung.append([str(b), str(m)]); b = None
    if b is not None: vung.append([str(b), str(rec.index[-1] + 1)])
    tc["vung"] = vung

NG = {k: {kk: v.get(kk) for kk in ("url", "ok", "so_dong", "loi")} for k, v in META["nguon"].items()}
out = {"cap_nhat": NAY.isoformat(timespec="seconds"), "tai_luc": META["tai_luc"], "ket_luan": res_kl, "chi_bao": ra, "thuc_tai_chinh": tc, "nguon": NG, "loi": LOI}
json.dump(out, open(RA, "w"), ensure_ascii=False, separators=(",", ":"), allow_nan=False)
print("ket luan", res_kl, "loi", LOI)
if len(ra) < len(DS): sys.exit("thieu chi bao")
