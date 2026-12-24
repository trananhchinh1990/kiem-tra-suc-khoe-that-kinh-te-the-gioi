# Dữ liệu gốc nhánh 1: Kinh tế thế giới

Ghi nguyên bản từ nguồn, đủ mọi trường, ghi đè mỗi ngày (bản cũ nằm trong lịch sử commit). `meta.json` ghi giờ tải, URL, số dòng, tên cột và lỗi của từng tệp.

| Tệp | Nguồn | Trường chính |
|---|---|---|
| `fred_<MÃ>.csv` | FRED, `https://fred.stlouisfed.org/series/<MÃ>` | `observation_date` ngày, cột còn lại là giá trị; ô trống = không có số |
| `bis_lai_suat.csv` | BIS WS_CBPOL, lãi suất điều hành cuối tháng | `REF_AREA` nước, `TIME_PERIOD` kỳ, `OBS_VALUE` %/năm, `COMPILATION` cách ghép lãi suất |
| `bis_lam_phat.csv` | BIS WS_LONG_CPI, mã 771 | `REF_AREA`, `TIME_PERIOD`, `OBS_VALUE` % so cùng kỳ |
| `bis_no.csv` | BIS WS_TC, nợ/GDP theo quý | `BORROWERS_CTY` nước; `TC_BORROWERS`: C tổng ngoài tài chính, P tư nhân, G nhà nước, H hộ gia đình, N doanh nghiệp; `OBS_VALUE` % GDP |
| `bis_chenh_tin_dung.csv` | BIS WS_CREDIT_GAP | `BORROWERS_CTY`, `CG_DTYPE`=C (thực tế trừ xu hướng), `OBS_VALUE` điểm % GDP |
| `bis_tin_dung_rong.csv` | BIS WS_TC, mọi nước, từ đầu chuỗi | như `bis_no.csv`, chỉ P (tư nhân) và H (hộ gia đình); dùng cho `nghien_cuu/tin_dung` |
| `bis_tin_dung_nh.csv` | BIS WS_TC, mọi nước, từ đầu chuỗi | như trên nhưng chỉ tín dụng của ngân hàng trong nước (TC_LENDERS = B), khu vực P; dùng cho `nghien_cuu/tin_dung_ngan_hang` |
| `wb_gdp.csv` | World Bank NY.GDP.MKTP.KD.ZG, mọi nước, mọi năm | `country_id` mã 2 chữ, `date` năm, `value` % tăng trưởng thực; ô trống = không có số |
| `oecd_cli.csv` | OECD DF_CLI, đã chỉnh biên độ, 100 = xu hướng | `REF_AREA`, `TIME_PERIOD`, `OBS_VALUE` |

Các cột khác (`OBS_STATUS`, `UNIT_MEASURE`, `DECIMALS`, `TITLE`…) giữ nguyên nghĩa của chuẩn SDMX.
