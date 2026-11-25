# Duyệt hình ảnh trước khi giao (QA-02)

`validate.py` và `qa.py` chỉ bắt lỗi kỹ thuật. Video vẫn có thể qua hết mà nhạt. Bước này trả lời câu hỏi của người xem:
**«có đáng xem không?»** – bằng số đo trên thành phẩm và bằng mắt.

## 1. Chạy cổng đo
```
PY scripts/review.py check <video.mp4> [--profile vertical-short]
```
So video với ngưỡng lập từ video tham chiếu (bản dựng tay đã duyệt + video người dùng gửi làm mẫu –
`data/quality-profiles.json`). Rớt số nào thì sửa số đó rồi dựng lại; không giao video rớt.

| Số đo | Ý nghĩa | Khi rớt |
|---|---|---|
| thời lượng bị nền mờ lấn | ảnh/cảnh nhỏ nằm giữa nền blur | cắt đầy khung và lia qua ảnh; bố cục ghép 2–3 ảnh; khối màu thương hiệu mang chữ lớn |
| diện tích có chi tiết | khung hình trống | phóng cảnh, thêm lớp đồ họa |
| chuyển động liên tục | hình đứng im | hành trình máy 8–12 %, parallax, vệt sáng, hạt |
| sự kiện đổi hình / 10 s, đoạn đứng hình dài nhất | không có gì xảy ra | cắt theo nhịp nhạc, chuyển cảnh, đồ họa theo từng câu (VIS-11) |
| chuyển động 3 giây đầu | mở đầu tĩnh | chuỗi cắt nhanh + tiêu đề động (VIS-11) |

Thêm video tham chiếu mới (ví dụ video triệu view cùng ngành): `PY scripts/review.py profile <tên> <video…>`.
Video tham chiếu nằm ngoài kit (`$CUTKIT_HOME/refs/`); trong kit chỉ lưu số đo.

## 2. Duyệt bằng mắt – bắt buộc, số đo đạt không thay được
Mở `review/sheet.jpg` (một khung mỗi 3 giây) **cạnh bảng khung hình của video tham chiếu** và trả lời từng câu. Một câu
«không» = sửa.

1. **Mở đầu:** 3 khung đầu có khác hẳn nhau và có tiêu đề/đồ họa không? Người lướt qua có dừng lại không?
2. **Đầy khung:** có khung nào mà hơn 1/3 diện tích là nền mờ, khoảng trống hay màu chết không?
3. **Chữ:** chữ chính có to, đậm, có thứ bậc (nhãn nhỏ → chữ chính → dòng phụ) không? Có chữ nào đè lên chữ có sẵn
   trong ảnh/cảnh, đè lên mặt người, hay nhỏ và nhạt không?
4. **Phụ đề:** nằm ở 1/3 dưới, trong vùng an toàn, đọc được ngay, không che mặt?
5. **Một hệ thống hình ảnh:** màu, phông, nhãn góc, kiểu khung có nhất quán từ đầu tới cuối không – hay mỗi khung một kiểu?
6. **Nhịp:** nhìn dọc bảng, có đoạn nào 3 khung liền nhau trông giống hệt nhau không?
7. **Điểm nhấn:** câu quan trọng nhất của kịch bản có khung hình riêng đáng nhớ không?
8. **Khung kết:** logo rõ, lời kêu gọi và liên hệ đọc được?
9. **So với tham chiếu:** đặt cạnh bản dựng tay / video mẫu – video này có kém hơn ở điểm nào không? (VIS-11)

Ghi câu trả lời vào `review/review.md` (dưới phần số đo). Người dùng chỉ được mời xem sau khi cả hai phần đạt.

## 3. Thứ tự trong quy trình
mẫu 5–10 s cho người dùng chọn (STO-05) → kịch bản → kế hoạch hiệu ứng → `validate.py` (VIS-10, VIS-11) → dựng →
`qa.py --stt` (QA-01) → `review.py check` + duyệt bằng mắt (QA-02) → giao.

## Sau bảng này (2026-11-19)
- `qa.py` kiểm chữ đọc ≥ 28 px (VIS-13); `review.py check` dùng ngưỡng THEO NGÀNH khi video có edit-system.json.
- Người chấm độc lập (QA-03): `critic.py pack` → `critic.py run` → sửa must-fix, tối đa 2 vòng. Ví dụ lần chạy thử: `docs/quality/critic-dryrun-m2demo.json`.
- Sau khi sửa luật / bộ đồ nghề phong cách: `look.py posters <id> --only <cảnh>` cho vài phong cách và xem các tờ ảnh.
