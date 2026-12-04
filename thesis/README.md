# Luận văn – Chương 3: AUC giả của chỉ báo dạng tỷ số dưới hồi quy về trung bình

| File | Nội dung |
|---|---|
| `chuong3.pdf`, `chuong3.tex` | Chương luận văn (XeLaTeX). `chuong3.tex` được sinh từ `chuong3_template.tex` bằng `build_chapter.py` |
| `montecarlo.py` → `montecarlo.json` | Mô phỏng Monte Carlo kiểm Định lý 3.9, Mệnh đề 3.12, Bổ đề 3.14 |
| `verify_icor.py` → `real_icor.json` | Đối chiếu với số liệu thật World Bank (chạy bằng GitHub Actions, workflow `thesis.yml`) |
| `auc_tools.py` | Hàm AUC, AUC phân tầng, bootstrap theo cụm |

Tái lập: `python3 montecarlo.py && python3 verify_icor.py && python3 build_chapter.py && xelatex chuong3.tex && xelatex chuong3.tex`
