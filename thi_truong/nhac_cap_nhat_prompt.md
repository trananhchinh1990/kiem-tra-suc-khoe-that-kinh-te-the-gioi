Lời nhắc để TỰ CHẠY khi bạn muốn Claude tìm số giúp (tốn token, chỉ chạy khi bạn gõ lệnh):

    claude -p "$(cat thi_truong/nhac_cap_nhat_prompt.md)"

---
Trong repo này, chạy `python3 thi_truong/cap_nhat_tay.py xem` để thấy số hiện tại trong data/vietnam.json.
Tìm trên web số MỚI NHẤT có nguồn rõ ràng cho: lãi suất tiết kiệm 12 tháng Vietcombank (cá nhân, tại quầy, kèm ngày áp dụng);
tăng trưởng GDP và tổng mức bán lẻ đã loại trừ yếu tố giá (Cục Thống kê); dư nợ tín dụng / GDP (NHNN); tăng tiêu thụ điện (EVN).
Chỉ in ra bảng: mục | số hiện tại | số mới | ngày số liệu | link nguồn, và với mỗi số khác số hiện tại, in sẵn đúng một dòng lệnh
`python3 thi_truong/cap_nhat_tay.py ...` để tôi tự chạy. KHÔNG sửa file, KHÔNG commit, KHÔNG bịa hay ước lượng số; không tìm được thì ghi "chưa tìm thấy".
