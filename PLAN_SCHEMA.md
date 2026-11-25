# cutkit – plan.json (hợp đồng chung giữa phần xử lý và các bộ dựng)

Mọi thời gian tính bằng **giây, tuyệt đối từ đầu video**. Mọi đường dẫn tương đối với thư mục làm việc của video (`$CUTKIT_HOME/work/<slug>/`, mặc định `~/Cutkit/work/<slug>/`).

```jsonc
{
  "version": 1,
  "slug": "mau-do-be-tong",
  "engine": "remotion" | "hyperframes",
  "template": "doc-concrete-short",          // tên thư mục trong cutkit/templates/
  "format": { "w": 1080, "h": 1920, "fps": 30 },   // dọc 1080x1920 hoặc ngang 1920x1080
  "duration": 48.5,
  "brand": "brands/_demo/brand.json",    // tìm trong $CUTKIT_HOME (mặc định ~/Cutkit), rồi gốc cutkit

  "audio": {
    "voice": [ { "src": "voice/take1.mp3", "start": 0.3 } ],   // file lời dẫn = timeline.audioVoice (VO-05: một lượt đọc liền → một mục; rỗng nếu dùng tiếng gốc của clip)
    "music": { "src": "music.mp3", "offset": 0.535, "volume": 0.3, "duckUnderVoice": true } | null,
    "sfx":   [ { "src": "sfx/whoosh.mp3", "start": 3.3, "volume": 0.5 } ]
  },

  "words": [ { "w": "Trước", "s": 3.80, "e": 3.98 } ],          // mọi chữ của lời dẫn, tuyệt đối
  "captionGroups": [ { "text": "Trước mỗi đợt", "s": 3.76, "e": 4.30, "emph": false } ],   // đã ngắt theo cụm nghĩa

  "sections": [ { "id": "s2", "num": "01", "title": "CHUẨN BỊ", "sub": "TRƯỚC KHI ĐỔ BÊ TÔNG", "start": 3.5, "end": 12.5 } ],

  "shots": [
    {
      "id": "a1",
      "src": "shots/a1.mp4",          // đã cắt sẵn đúng kích thước khung, -g fps, không tiếng
      "start": 3.5, "dur": 1.5,
      "move": "in" | "out" | "punch" | "still" | "auto",
      "transitionIn": "cut" | "wipe" | "dip" | "whip" | "leak" | "flash" | "blur",
      "keepAudio": false,             // true cho clip người nói (giữ tiếng gốc)
      "note": "kỹ sư đi trên lưới thép"
    }
  ],

  "overlays": [
    // Kiểu chung – mỗi bộ dựng/mẫu tự vẽ theo phong cách riêng; mẫu nào không hỗ trợ kiểu nào thì bỏ qua và ghi cảnh báo.
    { "type": "hook",     "start": 0,    "dur": 3.5, "props": { "lines": ["ĐỔ BÊ TÔNG", "*ĐÚNG KỸ THUẬT*"], "sub": "…" } },
    { "type": "title",    "start": 3.5,  "dur": 2.6, "props": { "num": "01", "text": "CHUẨN BỊ", "sub": "…" } },
    { "type": "callout",  "start": 5.25, "dur": 1.25,"props": { "text": "CỐT THÉP", "sub": "ĐÃ KIỂM TRA", "target": [600, 700] } },
    { "type": "checklist","start": 4.6,  "dur": 5.3, "props": { "title": "…", "items": [ { "text": "Cốt thép", "at": 5.52 } ] } },
    { "type": "stat",     "start": 7.4,  "dur": 2.5, "props": { "value": 120, "unit": "mm", "label": "…" } },   // CHỈ số thật
    { "type": "word",     "start": 33.5, "dur": 4.5, "props": { "lines": [ { "text": "CHẤT LƯỢNG", "sub": "…", "at": 34.34 } ] } },
    { "type": "lower",    "start": 10.2, "dur": 2.7, "props": { "name": "…", "role": "…" } },
    { "type": "freeze",   "start": 18.0, "dur": 1.7, "props": { "shot": "b4", "flash": true } },
    { "type": "endcard",  "start": 38.0, "dur": 6.0, "props": { "cta": "LIÊN HỆ NGAY" } }
  ]
}
```

## brand.json (`$CUTKIT_HOME/brands/<khach>/brand.json`, mặc định `~/Cutkit/brands/<khach>/brand.json`)

```jsonc
{
  "name": "Kavio",
  "colors": { "primary": "#3a5a78", "secondary": "#475569", "ink": "#ffffff", "paper": "#fbfaf8", "dark": "#11161c", "textDark": "#1e1e1e" },
  "fonts": { "display": "fonts/BeVietnamPro-Black.ttf", "displayBold": "fonts/BeVietnamPro-ExtraBold.ttf", "body": "fonts/BeVietnamPro-Medium.ttf" },
  "logo": "logo.png",
  "contact": { "company": "…", "address": "…", "phone": "…", "email": "…" },
  "cta": "LIÊN HỆ NGAY"
}
```
Đường dẫn trong brand.json tương đối với thư mục của brand đó. Dạng v2 (logo theo nền, giọng đọc, nhạc, giọng văn, từ cấm, bản tiếng Anh) và project.json: xem mục «Brand → Project → Video» cuối file.

## Quy ước bắt buộc
- Vùng an toàn dọc 1080x1920: chữ trong dải y 168–1330. Ngang 1920x1080: chữ trong 90% giữa, phụ đề cách đáy 80–120 px.
- Phụ đề luôn theo `captionGroups` (đã ngắt theo nghĩa) – bộ dựng không tự chia lại.
- Bộ dựng không bịa nội dung: chỉ vẽ chữ có trong plan/brand.
- Kết quả render: `work/<slug>/render/<slug>.mp4` (và `<slug>_noBGM.mp4` nếu có nhạc).

## Bổ sung v1.1 (tương thích ngược – mọi trường mới đều tùy chọn)

```jsonc
{
  "style": "chac-chan" | "nang-luong" | "sang-trong",               // chế độ nhịp: bộ chọn hiệu ứng (director.py) đọc để cân năng lượng; mẫu dựng không đọc
  "audio": { "music": { "src": "music.mp3", "offset": 0.535, "volume": 0.3, "duckUnderVoice": true,
                        "fadeOut": 1.5 } },                          // fadeOut: giây mờ dần cuối video (mặc định 1.5)
  "shots": [ {
      "clip": "IMG_1743",            // mã clip trong ingest/clips.json (hoặc đường dẫn file gốc) – cut.py cắt từ đây khi src chưa có
      "in": 2.4,                     // giây bắt đầu trong clip gốc
      "transitionIn": "cut" | "wipe" | "dip" | "whip" | "leak" | "flash" | "blur" | "block" | "punch"
                                     // thêm "block" (đẩy khối màu thương hiệu) và "punch" (giật zoom).
                                     // "wipe": cảnh mới bắt đầu sớm 0.5 s và quét mở xong đúng `start` → src phải dài ≥ dur + 0.5 (cut.py tự cắt dư)
  } ],
  "captionGroups": [ { "text": "…", "s": 0, "e": 1, "emph": false, "i": [0, 3] } ],   // i = [chỉ số chữ đầu, chỉ số sau chữ cuối] trong words (captions.py ghi)
  "overlays": [
    // callout: thêm vị trí nhãn
    { "type": "callout", "props": { "text": "CỐT THÉP", "sub": "ĐÃ KIỂM TRA", "target": [600, 700],
                                    "anchor": [430, 1000],      // đầu vai đường chỉ dẫn (chỗ đặt chữ) (tùy chọn – bỏ trống thì tự đặt)
                                    "side": "left" | "right",   // chữ nằm bên nào của vai đường (tùy chọn)
                                    "idx": "A.01" } },          // mã nhỏ trước dòng phụ (tùy chọn)
    // kiểu mới (mẫu không hỗ trợ thì bỏ qua + cảnh báo):
    { "type": "frame", "start": 3.5, "dur": 30, "props": { "series": "KAVIO — NHẬT KÝ THI CÔNG", "item": "HẠNG MỤC: …",
                                                           "sheets": [ { "num": "01", "at": 3.5 } ], "total": "04", "rec": true } },  // khung nhận diện phủ thân video
    { "type": "level", "start": 10.55, "dur": 1.9, "props": { "title": "ĐO ĐẠC CHÍNH XÁC", "sub": "…", "target": [760, 540], "y": 540, "lockAt": 11.3 } },  // tia đo cao độ
    { "type": "dim",   "start": 28.55, "dur": 1.4, "props": { "from": [330, 1050], "to": [980, 975], "off": -60, "label": "CÁN PHẲNG" } },  // đường ghi kích thước
    { "type": "tags",  "start": 23.6,  "dur": 4.1, "props": { "items": [ { "text": "ĐỔ LIÊN TỤC", "at": 23.83 } ], "top": 470 } },        // chồng nhãn nhấn ý
    // endcard: thêm "transitionIn" (mặc định "dip") – chuyển cảnh vào khung kết
    { "type": "endcard", "start": 38, "dur": 6, "props": { "cta": "LIÊN HỆ NGAY", "transitionIn": "dip" } }
  ]
}
```
- Mọi mốc `at` / `lockAt` trong props là giây TUYỆT ĐỐI (như `start`), bộ dựng tự đổi sang tương đối.
- Tọa độ (`target`, `anchor`, `from`, `to`, `y`, `top`) là px trên khung `format` (lấy từ ảnh lưới của ingest.py --grid).
- `sections` (chương) vẫn là thông tin; tiêu đề phần hiển thị bằng overlay `title`.
- `timeline.json` (do words.py/captions.py ghi) có `voice` [{id, src, start, dur, end, text}] = mốc từng phần (s1, s2…) để cắt cảnh/đặt chữ,
  `audioVoice` [{src, start, dur, text}] = các file tiếng cần phát → chép thẳng vào `plan.audio.voice`, `words`, `captionGroups` – plan chép sang.
  Lời đọc một lượt liền (VO-05, `voice/manifest.json` mode `take`): mọi phần có chung `src` = file take, `start`/`end` = chữ đầu/cuối của
  phần trong take; **không** lấy `timeline.voice` làm `audio.voice` (sẽ phát take nhiều lần – `validate.py` báo lỗi).
- `voice/manifest.json` (voice.py): `mode` `take` (mặc định) → `takes[]` {id, src, align, dur, text, hash, sections, repaired} +
  `sections[]` {id, text, take, c0, c1 (vị trí ký tự trong take), t0, t1 (giây trong take)}; `mode` `lines` (chỉ khi cần) → `sections[]` {id, src, align, dur}.

## Bổ sung doc-concrete-short (tương thích ngược – mọi trường đều tùy chọn, bộ dựng khác bỏ qua)

```jsonc
{
  "shots": [ {
      "srcIn": 0.4,                  // giây bắt đầu TRONG src (mặc định 0 = src đã cắt sẵn). Khác `in` (giây trong clip gốc, cho cut.py).
      "rate": 0.6,                   // tốc độ phát (mặc định 1)
      "focus": [620, 1150],          // px trên khung: tâm đẩy máy / nhảy cắt / dừng hình
      "zoom": 1.12, "moveAmount": 0.05,   // tỉ lệ nền, biên độ đẩy của move in/out
      "punchAt": [12.1, 13.0],       // move "punch": 2 mốc nhảy (giây tuyệt đối)
      "crop": [50, 64],              // object-position % khi tỉ lệ src khác khung (vd. clip dọc trong khung ngang)
      "via": [ { "src": "…mp4", "srcIn": 1.2 } ]   // transitionIn "whip": các tấm hình lướt qua giữa đường lia
  } ],
  "captionGroups": [ { "text": "kiến tạo những công trình|vững chắc" } ],   // "|" = xuống dòng bắt buộc trong một cụm
  "audio": {
    "voice": [ { "src": "voice/s3.mp3", "start": 20.6, "in": 3.73, "dur": 1.13, "volume": 1 } ],   // in/dur: dùng một đoạn của file
    "music": { "start": 1.1, "duckVolume": 0.15 },          // start: lúc nhạc vào; duckVolume: mức khi có giọng (mặc định volume×0.36)
    "sfx":   [ { "src": "…", "start": 5.2, "in": 0.33, "dur": 0.3, "fadeIn": 1, "fadeOut": 1.33 } ]
  },
  "overlays": [
    { "type": "hook", "props": { "takeoverAt": 5.17, "shot": "title", "origin": [186, 700] } },  // lúc chữ nổ chiếm khung; cảnh nhìn xuyên chữ; tâm nổ (mặc định tự tìm)
    { "type": "checklist", "props": { "items": [ { "text": "…", "at": 7.5, "until": 8.8 } ] } }    // until: lúc mục tắt (mặc định: mục sau / hết cảnh)
  ]
}
```
- brand.json: `logoMark` (ảnh biểu tượng riêng, tùy chọn), `colors.stage` (màu nền "bê tông" của mẫu, tùy chọn).

## Bổ sung bf-* (brand-film-wide)

Mẫu `templates/brand-film-wide` (Remotion, 1920x1080 @30, phim dài 2–5 phút: hồ sơ công ty, phim dự án, tổng kết năm).
Tương thích ngược – mọi kiểu/trường dưới đây là MỚI và tùy chọn; mẫu khác bỏ qua (+ cảnh báo). Thành phần catalog: `bf-*`.

```jsonc
{
  "template": "brand-film-wide", "format": { "w": 1920, "h": 1080, "fps": 30 },
  "shots": [ {
      "move": "drift" | "rise",        // MỚI: drift = trôi ngang chậm (driftDir "left" | "right", mặc định xen kẽ); rise = nâng như cần cẩu
                                       // (in/out/still/auto vẫn dùng; auto = in, drift, out, drift, rise xoay vòng). punch → in + cảnh báo.
      "moveAmount": 0.025,             // drift: tỉ lệ bề rộng (mặc định 0.025); rise: tỉ lệ chiều cao (0.03); in/out: 0.04
      "transitionIn": "dissolve" | "occlude",   // MỚI: dissolve = hoà tan chéo 20 khung (cảnh trước chạy dư 0,67 s × rate – src phải đủ);
                                       // occlude = cắt giấu sau tiền cảnh tối lướt qua (14 khung, cắt ở khung 7, hai cảnh bị đẩy ±28 px)
                                       // "dip" ở mẫu này chậm hơn: 10 khung ra + 2 đen + 14 khung vào. wipe/blur/leak → dissolve, flash → dip, whip → occlude.
      "grade": "neutral" | "warm" | "cool",     // chỉnh màu nhẹ theo cảnh (mặc định neutral)
      "srcIn": 0.4, "rate": 0.6, "focus": [x, y], "zoom": 1.2, "crop": [50, 50]   // như "Bổ sung doc-concrete-short"
  } ],
  "overlays": [
    // thẻ chương: số lớn + tên trên cảnh, đứng `hold` giây rồi thu về góc trái trên thành nhãn "01  TÊN" tới hết `dur`
    // (hoặc tới chương sau / khung kết). Tên ≤4 từ. `title` (v1.1) cũng được vẽ như chapter (text → title, sub → kicker).
    { "type": "chapter",   "start": 4.9,  "dur": 15.7, "props": { "num": "01", "kicker": "Chương một", "title": "Nền móng", "hold": 2.2 } },
    // tên người phỏng vấn (góc dưới trái). `lower` cũng được vẽ như interview. KHÔNG bịa tên/chức danh.
    { "type": "interview", "start": 16.8, "dur": 3.5,  "props": { "name": "…", "role": "…", "org": "…" } },
    // câu trích lớn: cảnh lùi lại (tối + mềm). Chỉ trích lời thật. '|' = xuống dòng. Thời lượng ≥ 1,2 s + số chữ / 2,6.
    { "type": "quote",     "start": 29.6, "dur": 5.4,  "props": { "text": "…|…", "by": "…", "role": "…" } },
    // địa danh bằng chữ (không bản đồ, không ghim). coords chỉ khi biết thật. pos: bl | tl | tr | br (mặc định bl).
    { "type": "place",     "start": 0.9,  "dur": 3.4,  "props": { "name": "Lyon", "region": "Auvergne-Rhône-Alpes · Pháp", "coords": "45,76° B · 4,86° Đ", "note": "…", "pos": "bl" } },
    // khung kết thương hiệu trên nền giấy (brand.colors.paper): logo, khẩu hiệu, cta, liên hệ từ brand.contact. `endcard` cũng được vẽ như brandcard.
    // Cảnh cuối nên chạy thêm ≥0,8 s sau `start` (cảnh hoà vào nền giấy).
    { "type": "brandcard", "start": 47.6, "dur": 6.4,  "props": { "tagline": "…", "cta": "Liên hệ ngay", "contact": true } },
    // stat: thêm props (mẫu khác bỏ qua) – vẫn CHỈ số thật, không đếm số
    { "type": "stat",      "start": 12.5, "dur": 3.5,  "props": { "value": 3, "unit": "…", "label": "…", "context": "…", "source": "Nguồn: …", "side": "left" | "right" } }
  ]
}
```
- brand.json: `tagline` (tùy chọn – khẩu hiệu mặc định cho brandcard), `contact.web` (tùy chọn).
- Phụ đề: `captionGroups` như cũ (cụm 4–6 chữ cho video dài), ẩn dưới khung kết. Kiểu không hỗ trợ ở mẫu này: hook, callout, checklist, tags, word, freeze, frame, level, dim → bỏ qua + cảnh báo.

## Bổ sung kế hoạch hiệu ứng (VIS-10, scripts/director.py)

- `brainstorm.py` chọn cho mỗi nhịp: chuyển cảnh vào + giữa các cảnh, chuyển động máy từng cảnh, một hiệu ứng chữ/overlay và
  một thiết bị nhấn (điểm nhấn: mở / ngoặt / chốt) từ từ vựng của chính Cutkit mà mẫu Remotion chạy được. Phim theo phong cách (look-hf) không qua bộ chọn này.
- Ghi vào `plan.draft.json`: `shots[].transitionIn/move` (+ `dir`),
  overlay mới có `"_effect": "<khóa>"`, và `_draft.effects = {rows: [...mỗi nhịp...], summary, energy}`.
- VIS-10 trong `validate.py` (≥ 6 cảnh): ✗ toàn cắt thẳng; ✗ một chuyển cảnh/chuyển động > 60% số cảnh; ✗ cùng chuyển cảnh
  (khác cut) hoặc cùng chuyển động 3 lần liên tiếp (cut: !); ✗ 30 s liền chỉ có cắt thẳng (≥ 4 cú); ! cùng hiệu ứng chữ 3 lần liền.

## Bổ sung look (VIS-08) và tương phản chữ (VIS-07)

Mọi trường đều tùy chọn. Mẫu Remotion đọc `look.style` và `look.grade` cho màu hình; phim theo phong cách lấy màu, phông và tương phản từ phong cách (looks/README.md).

```jsonc
{
  "look": {
    "style": "real-estate-premium",        // id trong data/styles.csv – brainstorm.py ghi sẵn; mẫu đọc dòng đó:
                                           //   color_grade → màu hình cảnh quay (contrast xA, saturation xB, vignette, grain %, warm/cool, bright/airy)
                                           //   implemented_by / motion_personality → mẫu dựng và nhịp chuyển động gợi ý
                                           //   category/id → biến thể mặc định: title/lower/endcard/hook (props.look) khi overlay không ghi
                                           //   caption_style → kiểu phụ đề (captions.csv)
    "typography": "cormorant-montserrat",  // id trong data/typography.csv (thông tin; phông thật lấy từ brand.json)
    "variants": { "lower": "rule" },       // ghi đè biến thể theo kiểu overlay
    "grade": { "saturation": -0.1 },       // ghi đè thông số màu hình (exposure, contrast, temperature, saturation, blacks, vignette, grain)
    "captions": "editorial",               // ghi đè kiểu phụ đề ("" = phụ đề mặc định của chế độ)
    "contrast": "auto",                    // "off" = không tự chọn tông chữ / lớp nền (chỉ để thử nghiệm – VIS-07 vẫn bắt buộc)
    "captionTone": "light"                 // tùy chọn: ép tông phụ đề mặc định (light | dark) khi qa.py đo tông tự chọn không đạt
                                           //   (vd chữ tối trên dải sáng trong mờ trước lưới thép); độ đậm dải vẫn tự tính
  }
}
```
- VIS-07: phim theo phong cách (`look-hf`) tự đặt lớp nền cho chữ trên ảnh (`look.py check`); `qa.py` đo tương phản trên
  thành phẩm và xuất `qa/contrast_sheet.jpg`. Phụ đề giữ MỘT tông cho cả video (CAP-02).
- brand.json: `fonts.bodyBold` (tùy chọn) – có thì mẫu dùng HAI họ phông: tiêu đề = display/displayBold, chữ thường =
  body/bodyBold (phông biến thiên `[wght]` được khai báo theo dải độ đậm). `industries`, `style`, `typography` (tùy chọn) –
  thương hiệu mẫu theo ngành `brands/_demo-<ngành>` để brainstorm.py tự chọn khi chưa có thương hiệu khách.
- VIS-09: danh sách `checklist` / `tags` / `list` nhận `props.noun` (danh từ trước số thứ tự, vd "Bước", "Phòng", "Step");
  bỏ trống → mặc định theo `plan.locale` (vi: Bước / Ý, en: Step / Point). `title.num` / `sections[].num` dạng số trơn
  ("01") được mẫu Remotion đổi thành «Phần 1» / «Part 1». `validate.py` cảnh báo chữ dạng «1/3», «01 / 03», «02».

## Bổ sung script (SCR-01..06)

Tương thích ngược, tùy chọn; bộ dựng bỏ qua. `brainstorm.py` ghi sẵn; `validate.py` / `script_check.py` đọc để kiểm lời dẫn.

```jsonc
{
  "script": {
    "style": "talk-to-one-friend",   // id trong data/script-styles.csv (cách video nói) – thiếu mà plan có lời → cảnh báo SCR-01
    "voice": "vo",                   // vo | text-only | dialogue | on-camera | mixed (text-only: để audio.voice trống – SCR-04)
    "pov": "first-person",           // ngôi kể
    "genre": "quang-cao-dich-vu",    // SCR-09: id trong data/genres.csv – script_check kiểm câu mở / phải có / cấm theo thể loại
    "delivery": "presenter"          // cách đọc (voice.py DELIVERY) – brainstorm lấy từ thể loại, hoặc từ phong cách khi cùng thể loại
  },
  "_draft": { "script": { "hooks": [ { "id": "sales-just-landed", "verbal": "…", "visual": "…", "text": "VỪA RA TỦ" } ],
                          "beat_sheet": [ { "id": "hook", "start": 0, "end": 2, "purpose": "…", "words": 5 } ],
                          "retention": [ { "t": 0, "what": "…" } ], "cta": { "style": "…", "mode": "…", "brand": "…" },
                          "avoid_words": ["…"], "budget_total": 36 } }   // bản tóm tắt kịch bản của storyboard (chỉ để tham khảo)
}
```
- Lời dẫn được kiểm từ `audio.voice[].text` (không có thì ghép `words`); thời điểm kết thúc câu đầu lấy từ `words`.

## Brand → Project → Video (brand.json v2 + project.json)

Ba tầng, video ghi đè sau cùng: **thương hiệu** (nhận diện dùng cho mọi video của khách) → **dự án** (một chiến dịch / một
công trình: mục tiêu, nền tảng, cảnh quay chung) → **video** (plan.json). Tầng nào cũng tùy chọn: video nhanh không có
thương hiệu/dự án vẫn chạy như cũ (brainstorm.py chọn thương hiệu MẪU theo ngành `brands/_demo-<ngành>`).
Lệnh: `scripts/brand.py` (new · import · check · card · approve · list) và `scripts/project.py` (new · list · add-video · show).

### brand.json v2 (`$CUTKIT_HOME/brands/<slug>/brand.json`)

Tương thích ngược: mọi khóa v1 giữ nguyên ý nghĩa (mẫu dựng vẫn đọc `colors`, `fonts`, `logo`, `logoMark`, `contact`,
`contactLabels`, `cta`, `tagline`, `style`, `typography`). brand.json v1 (không có `schema`) được đọc như v2 `status: approved`.

```jsonc
{
  "schema": 2, "slug": "song-xanh-mau", "status": "draft" | "approved",   // nháp = brand.draft.json; approve → brand.json
  "name": "Vireo Xây Dựng",
  "logo": "logo.png", "logoMark": "logo-mark.png",                    // v1 (mẫu dựng đọc)
  "logos": { "primary": "logo.png", "onDark": "logo-on-dark.png", "onLight": "…", "mark": "logo-mark.png" },
                                                                       // onDark: logo trên nền tối (khung kết)
  "colors": { "primary": "#1f6f5c", "secondary": "#e0a526", "ink": "#ffffff", "paper": "#f6f4ef", "dark": "#1b2421", "textDark": "#1b2421" },
  "palette": [ { "hex": "#1f6f5c", "role": "primary", "src": "logo (k-means) + style.css", "names": ["--brand-primary"] } ],
  "fonts": { "display": "fonts/…ttf", "displayBold": "…", "body": "…", "bodyBold": "…" },   // PHẢI đủ dấu tiếng Việt (VIS-05, tự kiểm)
  "fontFamilies": { "display": "Be Vietnam Pro", "body": "Be Vietnam Pro" },
  "style": "corporate-solid",             // id data/styles.csv – phong cách mặc định mọi video (VIS-08)
  "typography": "be-vietnam-documentary", // id data/typography.csv
  "voice": { "vi": { "voiceId": "3VnrjnYrskPMDsapTr8X", "name": "Tùng Đặng", "speed": 1.0 } },   // voice.py tự dùng
  "music": { "mood": "confident-corporate" },          // id data/music.csv
  "captions": { "style": "documentary-subtitle-calm" }, // id data/captions.csv
  "tone": { "summary": "Trang trọng, đáng tin – …", "notes": [] },
  "wording": { "prefer": [], "banned": ["rẻ nhất"], "bannedClaims": ["cam kết 100%"] },   // validate.py ✗ nếu xuất hiện
  "contact": { "company": "…", "phone": "…", "email": "…", "address": "…", "web": "…", "social": [] },
  "contactLabels": ["ĐỊA CHỈ", "HOTLINE", "EMAIL"],
  "cta": "LIÊN HỆ TƯ VẤN", "tagline": "…",
  "endcard": { "look": "brand" | "cta", "showContact": true },
  "legal": "",                              // dòng pháp lý (brainstorm nhắc; mẫu chưa tự vẽ)
  "industries": ["construction"],
  "variants": { "en": { "name": "…", "cta": "…", "contactLabels": ["ADDRESS", "PHONE", "EMAIL"], "voice": { "en": { … } } } },
                                            // approve sinh brand.en.json = brand.json + variants.en (mẫu dựng đọc file đó)
  "sources": { "colors.primary": "logo (k-means điểm ảnh) + style.css", "contact.email": "index.html (JSON-LD)" }   // DAT-01
}
```
- `brand.py check`: VIS-07 tỉ lệ tương phản các cặp chữ/nền mẫu dùng (ink/dark, textDark/paper = ✗ nếu < 4,5:1; màu chính làm
  chữ = cảnh báo vì mẫu tự thay), phông đủ 146 chữ tiếng Việt (đọc bảng cmap), logo (trong suốt, ≥ 600 px, tương phản trên
  giấy/nền tối), trường bắt buộc, id có trong data/*.csv, chữ `‹…›` (✗ khi `--strict` / `approve`), từ cấm trong cta/tagline.

### project.json (`$CUTKIT_HOME/projects/<slug>/project.json`)

```jsonc
{
  "schema": 1, "slug": "cong-trinh-a", "name": "…", "brand": "song-xanh-mau",
  "goal": "…", "audience": "…", "platforms": ["tiktok", "youtube-shorts"], "lang": "vi", "langs": ["vi", "en"],
  "footage": ["/…/footage"], "intro": null, "outro": null,         // intro/outro: ghi nhận, chưa tự ghép
  "defaults": { "template": "look-hf", "style": "…", "typography": "…", "captions": "…",
                "music": "…", "duration": 45, "platform": "tiktok", "cta": "…", "endcard": "cta",
                "voice": { "vi": { "voiceId": "…", "speed": 1.0 } } },   // ghi đè thương hiệu
  "naming": "{project}-{video}-{lang}",
  "videos": [ { "slug": "video-1", "title": "…", "work": "projects/cong-trinh-a/videos/video-1" } ]
}
```
- Video của dự án: `projects/<p>/videos/<v>/` (thư mục làm việc như `work/<slug>`), hoặc thư mục work có sẵn liên kết bằng
  `project.py add-video <p> <v> --link work/<x>` (ghi `project.link.json`). Script tự nhận dự án từ thư mục, `plan.project`
  hoặc `--project`.

### plan.json – trường mới (tùy chọn)
```jsonc
{ "project": "projects/cong-trinh-a/project.json",           // brainstorm.py ghi khi video thuộc dự án
  "prefs": { "captions": "…", "music": "…", "voice": { "voiceId": "…", "speed": 1.0 } },   // video ghi đè riêng
  "_draft": { "inherited": { "style": { "value": "corporate-solid", "source": "brand" } } } }
```
Thứ tự kế thừa từng thiết lập (brand, lang, platform, duration, template, mode, style, typography, captions, music, voice,
voiceSpeed, cta, endcard, legal, intro, outro, naming): mặc định → thương hiệu → dự án → video. `validate.py` in bảng giá
trị + tầng nguồn (`--json`: `resolved`). `render.py` điền thiết lập kế thừa mà plan chưa ghi (brand, look.style,
look.typography, style, endcard.look, cta của dự án) vào `plan.resolved.json` cạnh plan.json rồi dựng từ đó – không sửa
plan.json, không bao giờ đè giá trị video đã ghi. Chữ `‹…›` trong plan không tính là giá trị của video.

## Bổ sung 2026-11-17 – ảnh tĩnh, mẫu trước, duyệt hình ảnh

- **Ảnh tĩnh làm cảnh** (`ingest.py --stills`): `cut.py` không cắt từ clip tĩnh của ingest (ảnh nhỏ trên nền nhòe) mà dựng lại
  từ ảnh gốc bằng `still_fx.py`: phủ kín khung, chuyển động máy được nướng vào hình với hành trình thật.
  - `shots[].crop: [x%, y%]` = tâm khung trên ảnh (bộ đạo diễn đổi `crop` cho từng phần khi tách cảnh dài).
  - `shots[].move` (`in`, `out`, `still`, `punch`) quyết định hành trình; `cut.py` ghi `shots[].stillBaked: true` và mẫu dựng
    không áp chuyển động lần hai.
  - `shots[].still: {…}` ghi đè đặc tả still_fx cho cảnh đó (`from`, `to`, `sweep`, `flash`, `sparks`, `layout: stack|panel`, `cut`, `par`).
  - Nổi người khỏi nền (2.5D) chỉ bật khi người dùng chọn: `choices.json → effects.subjectPop = on | soft` (mặc định `off`);
    ảnh tách nền nằm ở `work/cut/<clip>.png` (tự tạo bằng `hyperframes remove-background`).
  - `cut.py --no-still-fx` = cách cũ.
- **Mẫu trước (STO-05):** `previews/options.json` `{voices[], looks[], hooks[], effects[]}` và `choices.json`
  `{look, voice, hook, effects{}, by, at}` – xem `scripts/preview.py`, `scripts/ui.py`. `render.py` từ chối plan dài hơn 12 s
  khi chưa có `choices.json` (trừ slug `_demo*`, `--check-only`, hoặc `preview.py skip` do người dùng yêu cầu).
- **Mật độ và mở đầu (VIS-11):** `validate.py` báo lỗi khi 5 giây đầu có ít hơn 3 thủ pháp (cắt nhanh, chuyển cảnh, máy quay
  mạnh, tiêu đề, đồ họa thứ hai, âm thanh nhấn) hoặc hơn 10 giây không có overlay chữ/đồ họa nào. Chỉ người dùng mới được miễn:
  `look.sparse.approvedBy`.

## film.json – phim dựng theo phong cách (`template: "look-hf"`, LOOK-01…06)
plan.json của phim theo phong cách chỉ cần `slug`, `engine: "hyperframes"`, `template: "look-hf"`, `format` (1080×1920), `duration`, `brand`, `audio`, `words` và `"film": "film.json"` – không có `shots` / `overlays` / `edit`; phim là một chuỗi CẢNH trong `film.json` (`look`, `scenes[]` {`scene`, `start`, `dur`, `in`, `vars`, `media`, `cap`, `fx`}, `captions`, `palette`, `sfx`).
Từng trường, danh sách cảnh của mỗi phong cách (`look.py show <id>`), thư viện hiệu ứng có tên (`look.py fx`), cách viết cảnh riêng và hợp đồng của một phong cách: `looks/README.md`. Kiểm: `film_check.py` (validate.py tự gọi); `buildplan.py` và `preview.py cut` đọc và cắt `film.json`.
