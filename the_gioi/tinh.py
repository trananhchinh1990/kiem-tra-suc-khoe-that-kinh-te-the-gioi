#!/usr/bin/env python3
"""Nhanh 1 - Kinh te the gioi: tinh trang thai tung chi bao -> data/the_gioi.json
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
def yoy_q(x):
    q = pd.Series(x.values, index=pd.PeriodIndex(x.index, freq="Q")); r = (q / q.shift(4) - 1).dropna() * 100
    r.index = r.index.asfreq("M", "end"); return r

LOI = {}
def thu(ten, f):
    try: return f()
    except Exception as e: LOI[ten] = f"{type(e).__name__}: {e}"[:200]; return None
LS = thu("bis_lai_suat", lambda: bis("bis_lai_suat")); LP = thu("bis_lam_phat", lambda: bis("bis_lam_phat"))
NO = thu("bis_no", lambda: bis("bis_no", "BORROWERS_CTY", "TC_BORROWERS=='C'"))
CG = thu("bis_chenh_tin_dung", lambda: bis("bis_chenh_tin_dung", "BORROWERS_CTY"))
CLI = thu("oecd_cli", lambda: bis("oecd_cli"))
CLI_NUOC = ["USA","CHN","JPN","DEU","GBR","FRA","ITA","ESP","CAN","AUS","KOR","IND","IDN","BRA","MEX","TUR","ZAF"]

def ty_le(df, dk, toi_thieu):   # % so nuoc thoa dieu kien, chi tinh thang co du so nuoc
    ok = df.notna(); n = ok.sum(axis=1); r = (dk & ok).sum(axis=1) / n * 100
    return r[n >= toi_thieu]
def that_chat():                # % NHTW co lai suat cao hon 6 thang truoc, tru % co lai suat thap hon
    a = LS.drop(columns=[c for c in ("GR","HR","AR") if c in LS]).ffill(limit=2); b = a.shift(6); ok = a.notna() & b.notna()
    n = ok.sum(axis=1); r = (((a > b) & ok).sum(axis=1) - ((a < b) & ok).sum(axis=1)) / n * 100
    return r[n >= 20]
def cli_giam():
    a = CLI[[c for c in CLI_NUOC if c in CLI]]; return ty_le(a, (a < 100) & (a < a.shift(6)), 12).iloc[6:]

# ---------------------------------------------------------------- quy tac trang thai: 0 tot, 1 can chu y, 2 xau
def cao_xau(v, d): return lambda x: 2 if x >= d else 1 if x >= v else 0
def thap_xau(v, d): return lambda x: 2 if x < d else 1 if x < v else 0
def lam_phat(x): return 2 if x < 0 or x > 4 else 1 if x < 1 or x > 3 else 0
def dau(x): return 2 if x >= 40 or x <= -30 else 1 if x >= 20 or x <= -15 else 0
F = lambda s: f"https://fred.stlouisfed.org/series/{s}"
B = "https://data.bis.org/topics/"; O = "https://www.oecd.org/en/data/indicators/composite-leading-indicator-cli.html"
# id, nhom, ten, don vi, so le, tan suat, ham lay chuoi, quy tac (None = quy tac CLI 4 pha), mo ta quy tac, vi sao xem, nguon, url
DS = [
 ("cli_g20","tang_truong","Chỉ báo dẫn dắt G20 (OECD)","điểm",2,"M",lambda:CLI["G20"].dropna(),None,"Xanh: trên 100 và đang tăng (so 6 tháng trước). Đỏ: dưới 100 và đang giảm. Vàng: còn lại","Đo nhịp chu kỳ của nhóm nước chiếm phần lớn GDP thế giới; 100 là xu hướng dài hạn","OECD",O),
 ("cli_giam","tang_truong","Tỷ lệ nước đang suy giảm","% số nước",0,"M",cli_giam,cao_xau(30,50),"Vàng ≥ 30%, đỏ ≥ 50% trong 17 nước có chỉ báo OECD dưới 100 và đang giảm","Độ lan rộng: khó khăn ở vài nước hay ở khắp nơi","OECD, tự đếm",O),
 ("cli_cn","tang_truong","Chỉ báo dẫn dắt Trung Quốc (OECD)","điểm",2,"M",lambda:CLI["CHN"].dropna(),None,"Như G20","Bạn hàng lớn nhất của nhiều nước châu Á, trong đó có Việt Nam","OECD",O),
 ("us_gdp","tang_truong","GDP thực Mỹ","% so cùng kỳ",1,"Q",lambda:yoy_q(fred("GDPC1")),thap_xau(2,1),"Vàng < 2%, đỏ < 1%","Nền kinh tế lớn nhất","FRED (BEA)",F("GDPC1")),
 ("us_ip","tang_truong","Sản xuất công nghiệp Mỹ","% so cùng kỳ",1,"M",lambda:yoy(thang(fred("INDPRO"))),thap_xau(1,0),"Vàng < 1%, đỏ < 0%","Sản lượng thật, không phụ thuộc giá","FRED (Fed)",F("INDPRO")),
 ("us_pce","tang_truong","Tiêu dùng thực Mỹ","% so cùng kỳ",1,"M",lambda:yoy(thang(fred("PCEC96"))),thap_xau(2,1),"Vàng < 2%, đỏ < 1%","Nguồn cầu lớn nhất cho hàng xuất khẩu","FRED (BEA)",F("PCEC96")),
 ("sahm","viec_lam","Quy tắc Sahm (thất nghiệp Mỹ)","điểm %",2,"M",lambda:thang(fred("SAHMREALTIME")),cao_xau(.3,.5),"Vàng ≥ 0,3, đỏ ≥ 0,5 (mốc 0,5 của Claudia Sahm)","Thất nghiệp bình quân 3 tháng đã tăng bao nhiêu so với mức thấp nhất 12 tháng","FRED",F("SAHMREALTIME")),
 ("icsa","viec_lam","Đơn xin trợ cấp thất nghiệp Mỹ (4 tuần)","% so cùng kỳ",1,"W",lambda:yoy_ngay(fred("ICSA").rolling(4).mean().dropna(), pd.Timedelta(days=364)),cao_xau(5,15),"Vàng ≥ +5%, đỏ ≥ +15%","Số liệu việc làm ra nhanh nhất, hằng tuần","FRED (Bộ Lao động Mỹ)",F("ICSA")),
 ("us_cpi","lam_phat","Lạm phát Mỹ","% so cùng kỳ",1,"M",lambda:yoy(thang(fred("CPIAUCSL"))),lam_phat,"Xanh 1–3%; vàng 0–1% hoặc 3–4%; đỏ dưới 0% hoặc trên 4%","Quyết định lãi suất của Fed","FRED (BLS)",F("CPIAUCSL")),
 ("eu_cpi","lam_phat","Lạm phát khu vực euro","% so cùng kỳ",1,"M",lambda:yoy(thang(fred("CP0000EZ19M086NEST"))),lam_phat,"Như trên","Quyết định lãi suất của ECB","FRED (Eurostat)",F("CP0000EZ19M086NEST")),
 ("cn_cpi","lam_phat","Lạm phát Trung Quốc","% so cùng kỳ",1,"M",lambda:LP["CN"].dropna(),lam_phat,"Như trên. Dưới 0% là giảm phát, dấu hiệu cầu yếu","Đo sức cầu trong nước của Trung Quốc","BIS",B+"CPI"),
 ("lp_rong","lam_phat","Tỷ lệ nước lạm phát trên 4%","% số nước",0,"M",lambda:ty_le(LP,LP>4,40),cao_xau(30,50),"Vàng ≥ 30%, đỏ ≥ 50% số nước BIS theo dõi (khoảng 60)","Lạm phát cục bộ hay lan khắp thế giới","BIS, tự đếm",B+"CPI"),
 ("that_chat","tien_te","Ngân hàng trung ương thắt chặt hay nới lỏng","điểm %",0,"M",that_chat,cao_xau(10,40),"% số nước có lãi suất cao hơn 6 tháng trước trừ % số nước thấp hơn. Vàng ≥ +10, đỏ ≥ +40; số âm là đang nới lỏng","Hướng đi chung của tiền rẻ hay tiền đắt","BIS, tự đếm",B+"CBPOL"),
 ("cong","tien_te","Chênh lãi suất Mỹ 10 năm và 3 tháng","điểm %",2,"D",lambda:thang(fred("T10Y3M")),thap_xau(.5,0),"Vàng < 0,5, đỏ < 0 (đường cong đảo ngược)","Đảo ngược thường đi trước suy thoái Mỹ, nhưng thời gian trễ rất khác nhau","FRED",F("T10Y3M")),
 ("lai_thuc","tien_te","Lãi suất thực Mỹ 10 năm","%",2,"D",lambda:thang(fred("DFII10")),cao_xau(1.5,2),"Vàng ≥ 1,5%, đỏ ≥ 2%","Giá thật của vốn dài hạn; cao thì tài sản rủi ro kém hấp dẫn","FRED",F("DFII10")),
 ("usd","tien_te","Sức mạnh đồng USD","% so cùng kỳ",1,"D",lambda:yoy_ngay(fred("DTWEXBGS")),cao_xau(3,6),"Vàng ≥ +3%, đỏ ≥ +6% trong 12 tháng","USD tăng mạnh gây áp lực tỷ giá và rút vốn ở nước mới nổi","FRED (Fed)",F("DTWEXBGS")),
 ("nfci","cang_thang","Điều kiện tài chính Mỹ (NFCI)","điểm",2,"W",lambda:thang(fred("NFCI")),cao_xau(-.25,0),"Vàng ≥ −0,25, đỏ ≥ 0 (chặt hơn bình quân dài hạn)","Gộp 105 chỉ số về vay mượn, rủi ro, đòn bẩy","FRED (Fed Chicago)",F("NFCI")),
 ("baa","cang_thang","Chênh lãi suất trái phiếu doanh nghiệp Baa","điểm %",2,"D",lambda:thang(fred("BAA10Y")),cao_xau(2.5,3),"Vàng ≥ 2,5, đỏ ≥ 3","Thị trường đòi thêm bao nhiêu để cho doanh nghiệp vay","FRED (Moody's)",F("BAA10Y")),
 ("vix","cang_thang","Mức lo ngại của thị trường (VIX)","điểm",1,"D",lambda:thang(fred("VIXCLS")),cao_xau(20,30),"Vàng ≥ 20, đỏ ≥ 30","Biến động kỳ vọng của chứng khoán Mỹ 30 ngày tới","FRED (CBOE)",F("VIXCLS")),
 ("cg_cn","no","Tín dụng nóng: Trung Quốc","điểm % GDP",1,"Q",lambda:CG["CN"].dropna(),cao_xau(2,10),"Vàng ≥ 2, đỏ ≥ 10 (hai mốc của Ủy ban Basel)","Nợ tư nhân/GDP cao hơn xu hướng dài hạn bao nhiêu. Âm nghĩa là vay chậm hơn xu hướng","BIS",B+"CREDIT_GAPS"),
 ("cg_us","no","Tín dụng nóng: Mỹ","điểm % GDP",1,"Q",lambda:CG["US"].dropna(),cao_xau(2,10),"Như trên","Như trên","BIS",B+"CREDIT_GAPS"),
 ("cg_rong","no","Tỷ lệ nước có tín dụng nóng","% số nước",0,"Q",lambda:ty_le(CG.drop(columns="XM",errors="ignore"),CG.drop(columns="XM",errors="ignore")>=10,25),cao_xau(15,30),"Vàng ≥ 15%, đỏ ≥ 30% số nước vượt mốc 10","Nợ nóng cục bộ hay lan rộng","BIS, tự đếm",B+"CREDIT_GAPS"),
 ("brent","hang_hoa","Dầu Brent","% so cùng kỳ",0,"D",lambda:yoy_ngay(fred("DCOILBRENTEU")),dau,"Vàng khi tăng ≥ 20% hoặc giảm ≥ 15%; đỏ khi tăng ≥ 40% (sốc chi phí) hoặc giảm ≥ 30% (cầu sụt)","Tăng mạnh thì đẩy lạm phát, giảm mạnh thường là cầu yếu","FRED (EIA)",F("DCOILBRENTEU")),
 ("dong","hang_hoa","Đồng","% so cùng kỳ",0,"M",lambda:yoy(thang(fred("PCOPPUSDM"))),thap_xau(0,-15),"Vàng < 0%, đỏ < −15%","Dùng trong xây dựng, điện, máy móc nên theo sát nhu cầu công nghiệp","FRED (IMF)",F("PCOPPUSDM")),
 ("luong_thuc","hang_hoa","Giá lương thực thế giới","% so cùng kỳ",0,"M",lambda:yoy(thang(fred("PFOODINDEXM"))),cao_xau(10,20),"Vàng ≥ +10%, đỏ ≥ +20%","Ảnh hưởng nặng nhất tới nước thu nhập thấp","FRED (IMF)",F("PFOODINDEXM")),
]
NHOM = [("tang_truong","Tăng trưởng"),("viec_lam","Việc làm"),("lam_phat","Lạm phát"),("tien_te","Tiền tệ và lãi suất"),("cang_thang","Căng thẳng tài chính"),("no","Nợ tăng nóng"),("hang_hoa","Hàng hóa")]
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

# ---------------------------------------------------------------- diem yeu tong hop: trung binh trong nhom, roi trung binh 7 nhom
T = pd.DataFrame({k: v[1] for k, v in bang_tt.items()}) / 2 * 100
G = pd.DataFrame({n: T[[k for k, v in bang_tt.items() if v[0] == n]].mean(axis=1) for n, _ in NHOM if any(v[0] == n for v in bang_tt.values())})
diem = G.mean(axis=1)[G.notna().sum(axis=1) >= 5]
p20, p80 = np.percentile(diem, [20, 80]); hn = diem.iloc[-1]
nd = "yeu" if hn >= p80 else "khoe" if hn <= p20 else "binh_thuong"

# Doi chieu: suy thoai My (NBER) co bat dau / dang dien ra trong 12 thang sau khong
dc = None
rec = thu("fred_USREC", lambda: fred("USREC"))
if rec is not None:
    rec = rec.groupby(PM(rec.index)).last().reindex(pd.period_range(TU, rec.index[-1].to_period("M"), freq="M"))
    sau = pd.Series({m: rec.loc[m + 1:m + 12].max() for m in diem.index if m + 12 <= rec.index[-1]}); d2 = diem.reindex(sau.index)
    ngoai = rec.reindex(sau.index) == 0
    dc = {"so_dot_suy_thoai": int(((rec == 1) & (rec.shift(1) != 1)).sum()), "bang": []}
    for nhan, m in (("20% tháng yếu nhất", d2 >= p80), ("Khoảng giữa", (d2 < p80) & (d2 > p20)), ("20% tháng khỏe nhất", d2 <= p20)):
        k = m & ngoai; dc["bang"].append({"nhan": nhan, "so_thang": int(k.sum()), "co_suy_thoai_12t": int((sau[k] == 1).sum())})
    dc["trong_suy_thoai"] = r_(diem.reindex(rec.index)[rec == 1].mean(), 1); dc["ngoai_suy_thoai"] = r_(diem.reindex(rec.index)[rec == 0].mean(), 1)
    vung = []; b = None
    for m, v in rec.items():
        if v == 1 and b is None: b = m
        if v != 1 and b is not None: vung.append([str(b), str(m)]); b = None
    if b is not None: vung.append([str(b), str(rec.index[-1] + 1)])
    dc["vung"] = vung
elif CU.get("doi_chieu"): dc = CU["doi_chieu"]

# ---------------------------------------------------------------- so sanh cac nuoc
WB = json.load(open("data/world.json"))["indicators"] if os.path.exists("data/world.json") else {}
NUOC = [("Mỹ","US","USA","USA"),("Khu vực euro","XM",None,"EMU"),("Trung Quốc","CN","CHN","CHN"),("Nhật Bản","JP","JPN","JPN"),("Đức",None,"DEU","DEU"),("Anh","GB","GBR","GBR"),
        ("Hàn Quốc","KR","KOR","KOR"),("Ấn Độ","IN","IND","IND"),("Indonesia","ID","IDN","IDN"),("Thái Lan","TH",None,"THA"),("Malaysia","MY",None,"MYS"),("Philippines","PH",None,"PHL"),
        ("Brazil","BR","BRA","BRA"),("Mexico","MX","MEX","MEX"),("Thổ Nhĩ Kỳ","TR","TUR","TUR"),("Việt Nam",None,None,"VNM")]
nuoc_cu = {n["ten"]: n for n in CU.get("nuoc", [])}; nuoc = []
def c_(df, k, le):
    if df is None or k is None or k not in df: return None
    s = df[k].dropna(); s = s[s.index >= pd.Period(TU, "M")]
    return {"t": [str(i) for i in s.index], "v": [r_(v, le) for v in s]}
for ten, b, o, w in NUOC:
    e = {"ten": ten, "ma": w, "chuoi": {}}
    for k, df, kk, le in (("cli", CLI, o, 2), ("lam_phat", LP, b or ("DE" if w == "DEU" else None), 1), ("lai_suat", LS, b, 2), ("no", NO, b, 1)):
        s = c_(df, kk, le) if df is not None else nuoc_cu.get(ten, {}).get("chuoi", {}).get(k)
        if s and s["v"]: e["chuoi"][k] = s
    for k, i in (("gdp_wb", "NY.GDP.MKTP.KD.ZG"), ("cpi_wb", "FP.CPI.TOTL.ZG")):
        z = (WB.get(i) or {}).get(w) or {}
        if z: n = max(z); e[k] = {"nam": n, "v": r_(z[n], 1)}
    nuoc.append(e)

NG = {k: {kk: v.get(kk) for kk in ("url", "ok", "so_dong", "loi")} for k, v in META["nguon"].items()}
out = {"cap_nhat": NAY.isoformat(timespec="seconds"), "tai_luc": META["tai_luc"],
  "tong_hop": {"diem": r_(hn, 1), "nhan_dinh": nd, "phan_vi": r_((diem < hn).mean() * 100, 0), "p20": r_(p20, 1), "p80": r_(p80, 1), "trung_vi": r_(diem.median(), 1),
     "truoc_6_thang": r_(diem.iloc[-7], 1), "truoc_1_nam": r_(diem.iloc[-13], 1), "chuoi": {"t": [str(i) for i in diem.index], "v": [r_(v, 1) for v in diem]}, "tu": str(diem.index[0])},
  "nhom": [{"id": n, "ten": t, "diem": r_(G[n].iloc[-1], 0), "truoc_6_thang": r_(G[n].iloc[-7], 0), "truoc_1_nam": r_(G[n].iloc[-13], 0)} for n, t in NHOM if n in G],
  "chi_bao": ra, "doi_chieu": dc, "nuoc": nuoc, "nguon": NG, "loi": LOI}
json.dump(out, open(RA, "w"), ensure_ascii=False, separators=(",", ":"), allow_nan=False)
print("diem", out["tong_hop"]["diem"], nd, "phan vi", out["tong_hop"]["phan_vi"], "loi", LOI)
if len(ra) < 20: sys.exit("thieu chi bao")
