# doc-concrete-short — mẫu "tài liệu bê tông" (Remotion)

Mẫu Remotion của Cutkit cho phim tài liệu công trình, chạy theo `plan.json` (mã viết riêng cho Cutkit).
Mọi chữ, thời điểm, cảnh và âm thanh lấy từ plan; màu, phông, logo lấy từ `brand.json`.

```
node templates/doc-concrete-short/render.mjs <plan.json> <out.mp4> [--no-bgm]
```
Lần đầu tự `npm ci` (Remotion 4.0.484, React 19.2.7 – cùng bản với phim gốc). Media được hard-link (hoặc chép)
vào thư mục tạm `<thư mục out>/.stage-*`, rồi `npx remotion render`. Có nhạc → ra thêm `<out>_noBGM.mp4`.
`--no-bgm`: chỉ ra một file, không nhạc. Thêm: `--keep-stage`, `--frames=a-b`, `--concurrency=N`.
Chạy được từ thư mục bất kỳ. Cảnh báo về plan in ra trước khi dựng.

## Trông như thế nào
- Cảnh quay toàn khung, chỉnh màu chung (tương phản 1.07, bão hoà 0.88), máy quay chậm một ý mỗi cảnh, không rung.
- Chữ đặt thẳng lên hình: không thẻ, không viên thuốc, không icon, không đường chỉ dẫn, không gạch trên nhãn.
  Chữ vào bằng mờ→rõ + giãn chữ thu lại (ease-out mềm ~21 khung).
- Lớp phim: màn tối dưới (phụ đề) + nhẹ trên (nhãn phần), vignette, hạt phim.
- Mở đầu: chữ làm cửa sổ nhìn xuyên vào cảnh trên nền bê tông sáng, rồi chữ "nổ" phóng to chiếm khung.
- Kết: tường bê tông tối, đèn ấm trượt vào logo rồi cả tường sáng lên: logo, CTA, hotline, công ty, địa chỉ, email.

## Trường plan được dùng
- `format` (1080x1920 hoặc 1920x1080, bố cục ngang được sắp lại chứ không phóng), `duration`, `brand`.
- `shots[]`: `src start dur move transitionIn keepAudio` + tuỳ chọn `srcIn rate focus zoom moveAmount punchAt crop via`
  (`clip`/`in` là của clip gốc cho cut.py – mẫu bỏ qua, coi `src` là cảnh đã cắt).
  - `move`: `in`/`auto` đẩy chậm vào, `out` lùi ra, `still` đứng, `punch` = nhảy cắt 1→1.5→2.25 tại `punchAt` (mặc định 1/3, 2/3).
  - `transitionIn`: `cut`, `whip` (lia máy phanh gấp, cảnh trước là điểm xuất phát), `leak` (loé sáng cam, cắt ở đỉnh),
    `flash` (loé trắng ấm 10 khung), `dip` (về đen 6+8 khung), `wipe` (quét mềm, bắt đầu sớm 0,5 s, xong đúng `start` –
    src phải dư 0,5 s ở đầu như v1.1), `blur` (tan qua nhoè 10 khung), `punch` (cắt thẳng vào 1.08→1 trong 8 khung).
    `block` không hợp phong cách này → cắt thẳng + cảnh báo.
  - Khoảng trống giữa các cảnh = màn đen (dùng cho nhịp lặng sau đoạn mở).
- `captionGroups[]`: hiện trước lời 2 khung; giữ qua chỗ ngắt trong câu, hết câu (`. ! ? …`) thêm 14 khung; `|` = xuống dòng bắt buộc,
  cụm quá dài tự chia 2 dòng cân. `emph` → màu chính của brand. Không tự chia lại cụm.
- Nhãn phần: tiêu đề lớn giữa khung, đứng 22 khung, thu nhỏ bay lên góc trái trên thành nhãn
  `01 TIÊU ĐỀ`, ở đó tới hết phần. Plan có overlay `title` → nhãn lấy từ các `title` (section chỉ cho mốc kết thúc, đúng v1.1);
  không có `title` → lấy thẳng từ `sections[]`. Dòng nhỏ phía trên = `sub`, không có thì `PHẦN 01`.
- `audio`: `voice[]` (`start` + tuỳ chọn `in dur volume`), `music` (`offset` = cắt đầu file, `volume` khi nghỉ,
  `duckUnderVoice`, tuỳ chọn `start duckVolume fadeOut`; mặc định hạ còn 36 % dưới giọng), `sfx[]` (`start volume` + tuỳ chọn `in dur fadeIn fadeOut`).

## Lớp phủ (`overlays[]`)
| type | cách vẽ |
|---|---|
| `hook` | chữ làm mặt nạ trên cảnh đang chạy (`lines`, `sub`, tuỳ chọn `takeoverAt`, `shot`, `origin`). Logo dạng biểu tượng làm eyebrow. Điểm nổ tự tìm trong nét chữ đặc nhất của dòng 1. |
| `title` | nhãn phần (xem trên); kéo tới hết section chứa nó, không có section thì hết `dur`. |
| `callout` | chữ đặt tại `anchor` (hoặc cạnh `target`, phải/trái theo `side`, tự lật nếu tràn), kẹp trong vùng an toàn; `idx` đứng trước dòng phụ. Không vẽ đường chỉ dẫn. |
| `checklist` | từng `items[].text` hiện đúng `at` ở góc dưới trái, tới mục sau / hết cảnh / hết overlay (hoặc `until`). `title` không vẽ. |
| `tags` | chồng nhãn: mỗi mục hiện ở `at`, xếp dọc (từ `top` nếu có), tắt cùng lúc. |
| `freeze` | `shot` dừng hình tại `start` trong `dur` (≥45 khung), chớp màn trập 3 khung nếu `flash`, rồi tan băng nhanh. |
| `word` | khẩu hiệu: các dòng lớn giữa khung, mỗi dòng hiện ở `at`, `sub` màu brand. |
| `lower` | `name` + `role` góc dưới trái. |
| `stat` | số thật lớn + `unit` + `label` (không đếm số). |
| `endcard` | tường tối, đèn ấm bật chập chờn, vệt sáng trượt vào logo rồi cả tường sáng lên; `cta` hoặc `brand.cta`; liên hệ lấy từ `brand.contact`. `transitionIn`: `dip` (mặc định), `cut`, `flash`. |

Kiểu khác (`frame`, `level`, `dim` – phong cách bản vẽ, VIS-03): bỏ qua và in cảnh báo.

## Luật thời gian mẫu cần
- Phim 30 fps (fps khác được quy đổi). Cắt chính nên nằm trên phách nhạc — mẫu không tự dò phách; plan phải đặt sẵn
  (phim gốc: 120 BPM, lệch âm thanh đầu ra 1.28 khung đã tính trong `start` của sfx). Nhạc mặc định mờ 1,5 s cuối.
- Hook: ≥56 khung trước lúc nổ, giữ ≥30 khung sau khi nổ. Phụ đề trên nền sáng tự rút 24 khung trước lúc nổ.
- Nhãn phần: mỗi phần ≥70 khung, tiêu đề ≤3 từ (cảnh báo khi >4 âm tiết). Lia máy: cảnh trước giữ ≥20 khung, cảnh đáp ≥40 khung.
  Dừng hình ≥45 khung. Phụ đề không bắt đầu trong đỉnh loé sáng (tự dời +6 khung).
- Tối đa 3 cú đập toàn khung (nổ hook, chớp dừng hình, flash) và tối đa 2 hiệu ứng ánh sáng (leak + flash) mỗi phim;
  vượt thì cảnh báo.
- Vùng an toàn: dọc chữ trong y 168–1330 (phụ đề đáy 1300); ngang chữ trong 90 % giữa, phụ đề cách đáy 100 px.

## Giới hạn đã biết
- Cảnh nguồn khác tỉ lệ khung bị cắt kiểu cover; chọn vùng bằng `crop` (% object-position) — mẫu không tự dò chủ thể.
- `whip` không có `via` thì tự lấy cảnh trước/sau làm 2 tấm giữa (đủ tốc độ ≥300 px/khung nhưng nội dung trùng).
- Không tự sinh sfx, không dò phách, không cân LUFS — việc của pipeline.
- `word`, `lower`, `callout`, `wipe`, `blur`, `flash`, `dip` không có trong phim gốc – vẽ theo cùng ngôn ngữ, đã thử ở test 2
  (ngang). `stat`, `tags`, `punch` (chuyển cảnh) mới thử ngắn (work/sample-remotion-3).
- Tên công ty dài được chia 2 dòng cân (có `|` trong `contact.company` thì ngắt đúng chỗ đó).
- Logo dạng chồng (biểu tượng trên, chữ dưới) được tự cắt lấy biểu tượng cho hook; logo ngang thì dùng cả logo
  (hoặc khai `logoMark` trong brand.json).
- Màu nền "bê tông" là màu của mẫu (pha 12 % màu `paper` của brand; ghi đè bằng `colors.stage`).
