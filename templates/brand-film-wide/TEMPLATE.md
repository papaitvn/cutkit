# brand-film-wide — phim thương hiệu dài, khổ ngang (Remotion)

Phim 16:9 dài 2–5 phút kiểu **tài liệu biên tập cao cấp**: hồ sơ công ty, phim dự án, tổng kết năm, phim bàn giao.
Chạy theo `plan.json` (PLAN_SCHEMA.md, mục "Bổ sung bf-*"); màu, phông, logo, liên hệ lấy từ `brand.json`.

```
node templates/brand-film-wide/render.mjs <plan.json> <out.mp4> [--no-bgm] [--keep-stage] [--frames=a-b] [--concurrency=N] [--scale=s]
```
Cùng hợp đồng với `doc-concrete-short` (render.mjs chép từ đó): lần đầu tự `npm ci` (Remotion 4.0.484, React 19.2.7 – cùng
lockfile), media được hard-link vào `<thư mục out>/.stage-*`, có nhạc → thêm `<out>_noBGM.mp4`. Cảnh báo về plan in ra trước khi dựng.
`render.py` gọi đúng file này khi `plan.template = "brand-film-wide"`; `demo.py` dựng demo `bf-*` qua `render.mjs` của mẫu.

Phim mẫu: `work/_demo-brand-film-wide/` (`make_plan.py` → `plan.json` → `render/_demo-brand-film-wide.mp4`, 54 s, 3 chương,
cảnh `demo-assets/stock` – Wikimedia Commons CC0 / CC BY 4.0, ghi công trong `demo-assets/stock/LICENSES.md`).

## Trông như thế nào
- Cảnh quay toàn khung, chỉnh màu chung (tương phản 1.05, bão hoà 0.86), vignette + hạt phim nhẹ, bóng mềm trên/dưới.
- **Máy quay chậm**, mỗi cảnh một ý: `in`/`out` (±4 %), `drift` (trôi ngang 2,5 % bề rộng), `rise` (nâng kiểu cần cẩu: đi nhanh lúc đầu,
  đáp mềm), `still`. `auto` xoay vòng in → drift → out → drift → rise. Không rung, không giật.
- **Chuyển cảnh**: `cut`, `dissolve` (hoà tan 20 khung), `dip` (về đen 10+2+14 khung – nhịp thở giữa chương), `occlude`
  (cắt giấu sau tiền cảnh tối mờ nét lướt qua, cắt đúng khung che kín, hai cảnh bị "gió" đẩy ±28 px).
- **Chữ đặt thẳng lên hình** với vùng tối mềm cục bộ: không thẻ kính, không viên thuốc, không icon/✓, không gạch trên nhãn,
  không "mờ rồi trồi lên" (RULES 3–5). Chữ vào bằng mặt nạ quét mềm trái→phải (như dòng chữ được in ra), giãn chữ thu lại, khe chữ số.
- Phông chỉ của brand (display 900 / displayBold 800 / body 500). Tiếng Việt có dấu: mặt nạ chỉ theo chiều ngang nên dấu không bị cắt.

## Lớp phủ
| type | cách vẽ |
|---|---|
| `chapter` (`title`) | số chương rất lớn (body 500) + kicker màu brand + tên chương (900) trên vùng tối bên trái; đứng `hold` (2,2 s) rồi thu nhỏ về góc trái trên và tan thành nhãn `Phần 1  TÊN` (số màu brand) tới hết chương. |
| `interview` (`lower`) | tên (900) + `CHỨC DANH · ĐƠN VỊ` (đơn vị màu brand) góc dưới trái, quét vào. |
| `quote` | cảnh tối 50 % + mờ 5 px + đẩy 1,5 %; dấu “ lớn màu brand; từng dòng quét vào cách 12 khung; tên người nói cuối cùng. |
| `stat` | cảnh tối 32 %; từng ký tự trượt vào khe riêng (không đếm số); đơn vị màu brand; nhãn, ngữ cảnh, nguồn. `side` trái/phải. |
| `place` | tên nơi chốn lớn + vùng/quốc gia màu brand + toạ độ gõ từng ký tự; góc theo `pos`. Không bản đồ, không ghim. |
| `brandcard` (`endcard`) | cảnh hoà vào nền giấy `colors.paper` (24 khung), logo đúng màu lắng 3 %, khẩu hiệu in vào trái→phải, giãn chữ 0.3→0.16 em, CTA màu brand, dòng liên hệ. |
| phụ đề | `captionGroups`, giữa đáy (cách đáy 96 px), 46 px, cụm theo nghĩa, `emph` màu brand, ẩn dưới khung kết. |

Không vẽ (bỏ qua + cảnh báo): `hook`, `callout`, `checklist`, `tags`, `word`, `freeze`, `frame`, `level`, `dim`.

## Luật thời gian
- 30 fps (fps khác được quy đổi). Cảnh 2–4 s (cảnh báo <1,5 s); `rate` 0.5–0.8 cho chuyển động chậm kiểu phim.
- `dissolve`: cảnh trước phải còn dư 0,67 s × `rate` trong src. `occlude`: tối đa vài lần mỗi phim; khung cắt gần như đen 1 khung (đúng ý đồ).
- Chương: ≥4,5 s để đủ hiện (18 khung) + đứng (66) + bay (26). Câu trích: ≥1,2 s + số chữ/2,6 s. Khung kết ≥4 s, cảnh cuối chạy thêm ≥0,8 s dưới nó.
- Vùng an toàn ngang: chữ trong 90 % giữa; lề 96 px; phụ đề cách đáy 96 px; tên người nói đáy ở 860 px (trên 2 dòng phụ đề).

## Nguồn kỹ thuật (LIB-02)
- Mã viết riêng cho Cutkit. Dùng chung với doc-concrete-short: render.mjs, brand.tsx, `src/lib/fx.tsx` (đường cong, hạt phim,
  vignette, nhòe chuyển động), `src/lib/Clip.tsx`, trộn tiếng, logic phụ đề.

## Giới hạn đã biết
- Không tự dò chủ thể: chọn khung bằng `focus`/`zoom`/`crop`. Cảnh khác tỉ lệ bị cắt kiểu cover.
- Khung kết dùng logo nguyên màu trên nền giấy sáng; logo trắng (dành cho nền tối) sẽ không đọc được – cần bản logo màu.
- Không có dấu thời gian/thanh tiến trình chương, không có bản đồ (có chủ đích). Chưa có bản dọc – dùng `doc-concrete-short` cho short.
- Phim mẫu tái dùng 5 clip stock với `srcIn`/`zoom` khác nhau; video thật nên dùng mỗi cảnh một lần.
