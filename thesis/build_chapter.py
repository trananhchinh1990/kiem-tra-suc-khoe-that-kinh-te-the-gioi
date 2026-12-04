"""Dien so lieu tu montecarlo.json va real_icor.json vao chuong3_template.tex -> chuong3.tex."""
import json

mc = json.load(open("montecarlo.json")); rl = json.load(open("real_icor.json"))


def vn(x, d=3):
    return f"{x:.{d}f}".replace(".", "{,}")


def ci(a):
    return f"{vn(a[0])}; {vn(a[1])}"


e1 = "".join(f"{vn(r['b'],2)} & {vn(r['ty_le_su_kien'])} & {vn(r['auc_tho'],4)} & {vn(r['auc_ly_thuyet'],4)} & {vn(r['auc_phan_tang_5'],4)} & {vn(r['auc_phan_tang_50'],4)}\\\\\n"
             for r in mc["E1_E2_gia_thiet_A1_dung"])
e3 = "".join(f"{vn(r['kappa'],2)} & {vn(r['auc_cua_I_rieng'],4)} & {vn(r['auc_tho'],4)} & {vn(r['auc_phan_tang_50'],4)}\\\\\n"
             for r in mc["E3_I_co_thong_tin"])
e4rows = mc["E4_sai_lech_phan_tang"]["bang"]; e4 = ""
for i, r in enumerate(e4rows):
    ratio = "--" if i == 0 else vn(e4rows[i - 1]["sai_lech"] / r["sai_lech"], 2)
    e4 += f"{r['so_tang']} & {vn(r['h'],3)} & {vn(r['sai_lech'],6)} & {ratio}\\\\\n"

obs, perm = rl["auc_tho_quan_sat"], rl["auc_du_bao_A1_hoan_vi_toan_bo"]["trung_binh"]
share = (0.5 - perm) / (0.5 - obs)
st = rl["auc_phan_tang_theo_G5"]
sub = {
    "N": f"{rl['n']:,}".replace(",", "."), "NC": str(rl["so_nuoc"]), "RATE": vn(rl["ty_le_su_kien"]),
    "AUC_OBS": vn(obs), "AUC_OBS_CI": ci(rl["auc_tho_KTC90"]),
    "AUC_PERM": vn(perm), "AUC_PERM_CI": ci(rl["auc_du_bao_A1_hoan_vi_toan_bo"]["p5_p95"]),
    "AUC_PERMY": vn(rl["auc_du_bao_A1_hoan_vi_trong_nam"]["trung_binh"]), "AUC_PERMY_CI": ci(rl["auc_du_bao_A1_hoan_vi_trong_nam"]["p5_p95"]),
    "SHARE": f"{share*100:.0f}\\%", "INFO": vn(obs - perm),
    "STRAT": " / ".join(vn(st[k]) for k in ("5", "10", "20", "40")),
    "STRAT20": vn(st["20"]), "STRAT20_CI": ci(rl["auc_phan_tang_theo_G5_k20_KTC90"]),
    "STRATP3": vn(rl["auc_phan_tang_theo_P3_k5"]),
    "I5S": vn(rl["auc_I5_phan_tang_G5_k20"]), "I5S_CI": ci(rl["auc_I5_phan_tang_G5_k20_KTC90"]),
    "A2": "; ".join(vn(v) for v in rl["A2_ty_le_theo_thap_phan_vi_G5"]), "A2INC": str(rl["A2_so_cap_ke_tang"]),
    "E1_ROWS": e1, "E3_ROWS": e3, "E4_ROWS": e4,
    "E3_MAXI": vn(max(r["auc_cua_I_rieng"] for r in mc["E3_I_co_thong_tin"]), 2),
}
t = open("chuong3_template.tex", encoding="utf-8").read()
for k, v in sub.items():
    t = t.replace(f"@@{k}@@", v)
assert "@@" not in t, t[t.index("@@") - 50:t.index("@@") + 50]
open("chuong3.tex", "w", encoding="utf-8").write(t)
print("da ghi chuong3.tex; ty le co hoc =", round(share, 3))
