# Looks – phong cách theo ngành (lõi sáng tạo của Cutkit)

Một **phong cách** (look) là một bộ chỉ đạo nghệ thuật trọn vẹn cho một nhóm ngành: màu, phông, chất liệu, cách chuyển động,
chuyển cảnh, kiểu phụ đề và một bộ **cảnh** dựng sẵn cho khung dọc 1080×1920. Hai phim khác ngành phải khác nhau ngay từ
khung hình đầu tiên – không chỉ khác chữ.

Một **cảnh** (scene) phủ kín khung và tự bố cục cả khung: ảnh trong khung vòm, trang tạp chí, hai ảnh xếp lệch, chữ lớn
chiếm khung, hình vẽ… Phim là một chuỗi cảnh. Phim **không** còn là «ảnh nền đẩy chậm + thẻ chữ đặt lên + phụ đề».

```
looks/
  _kit/            kit.js (CK.*: chữ, diễn hoạt, ảnh có tâm khung, vào cảnh) · kit.css · captions.html
  <id>/            look.json · look.css · look.js (tuỳ chọn) · fonts/ · scenes/*.html · posters/ · sample/
templates/look-hf/build.py      ráp film.json → dự án HyperFrames
scripts/look.py                 chọn phong cách theo đề bài / ngành, in bảng cảnh, dựng ảnh mẫu
```

## Trợ lý làm một phim như thế nào
1. `look.py pick "<đề bài>"` → phong cách chính + 2 phong cách khác hẳn (có ảnh mẫu) – người dùng chọn bằng mắt.
   Người dùng gọi đích danh một phong cách (vd câu chép từ nút «Dùng phong cách này» trên trang giới thiệu) mà công cụ báo
   «chỉ có trong Cutkit Studio» → nói thẳng với người dùng: bản Cutkit đang dùng không có phong cách đó, muốn dùng thì cần
   nâng cấp lên Cutkit Studio; rồi đề nghị phong cách có sẵn gần nhất (`look.py pick`). Không lặng lẽ đổi sang phong cách khác.
2. `look.py show <id>` → bảng cảnh: cảnh nào cho vai câu nào, cần mấy ảnh, biến gì, ảnh mẫu từng cảnh.
3. Xem ảnh / clip bằng mắt, có giọng đọc + mốc từng chữ rồi mới viết `film.json`: mỗi câu (hoặc mệnh đề) một cảnh,
   **đổi kiểu cảnh liên tục** (không dùng một kiểu cảnh hai lần liền), ảnh ngang cần thấy trọn thì chọn cảnh có khung ngang,
   hai ý trong một câu thì chọn cảnh hai ảnh, câu bước ngoặt / câu chốt thì chọn cảnh chữ chiếm khung.
4. Câu nào không có cảnh hợp → **tự viết cảnh riêng** (`"scene": "custom"`, tệp trong `<video>/scenes/`) bằng `CK.*` và
   token của phong cách. Đây là việc bình thường, không phải ngoại lệ: phim đẹp thường có 1–3 cảnh riêng.
5. `film_check.py <video>/plan.json` → sửa hết ✗ → `build.py` + `hyperframes snapshot` 10–14 khung → **nhìn** → dựng.

## Cách đọc của phong cách (VO-07)

Mỗi `look.json` có `"voice": {"delivery": …, "name_vi": …, "write": …}`. Viết kịch bản theo `write` (giới thiệu / review /
bản tin / … – không mặc nhiên kể chuyện) và để `voice.py` tự đọc theo `delivery` (thẻ eleven_v3 + tốc độ). Đề bài muốn
cách khác thì ghi `plan.script.delivery` (presenter, review, news, hype, lively, explainer, corporate, gentle, storytelling).
`voice.genre` là thể loại mặc định của phong cách (SCR-09, `data/genres.csv`) – đề bài nói rõ thể loại khác thì thể loại của đề bài
thắng (vd bản tin trên phong cách Tết). Phong cách hợp nhiều thể loại: Tết (bản tin / khuyến mãi / lời chúc), Bàn tiệc – Tiệm nhỏ
(quảng cáo dịch vụ / giới thiệu), Xếp hạng (review / khuyến mãi), Giáng sinh – Trung thu (khuyến mãi / lời chúc), Nét số (hướng dẫn / giới thiệu).

## film.json
```json
{
  "look": "tap-chi-sang",
  "palette": {"accent": "#b38b4d"},
  "brandAccent": false,
  "scenes": [
    {"scene": "bia", "start": 0, "dur": 3.0,
     "vars": {"kicker": "CĂN HỘ VEN SÔNG", "title": "Thành phố này…|nhìn từ *nhà bạn*"},
     "media": [{"src": "media/01.jpg", "focus": [58, 60], "move": "in", "amt": 1.4}]},
    {"scene": "doi", "start": 8.1, "dur": 5.3, "in": "wipe-up", "vars": {"a": "Chiều về", "b": "Tối đến", "gap": 2.75},
     "media": [{"src": "media/06.jpg", "focus": [50, 70], "move": "panR"}, {"src": "media/clip.mp4", "from": 3.2}]},
    {"scene": "custom", "src": "scenes/ban-do.html", "start": 13.4, "dur": 3, "cap": "off"}
  ],
  "captions": {"phrases": [{"text": "cả dòng sông *lên đèn*"}, {"text": "Sáng ra, toà nhà"}]},
  "sfx": [{"src": "sfx/whoosh.mp3", "start": 8.0, "volume": 0.4}]
}
```
- `start` / `dur`: giây trên phim; các cảnh nối tiếp nhau kín từ 0 tới hết phim. Cảnh đổi ở đầu mệnh đề, không cắt giữa từ.
  **Đặt `start` ở đâu so với lời đọc:** 0,15–0,3 s TRƯỚC chữ đầu tiên của câu mà cảnh mang (xem `plan.words`). Chuyển cảnh được
  vẽ trong `pre` giây TRƯỚC `start`, tức là đè lên cuối câu trước: khoảng lặng giữa hai câu ngắn hơn `pre` thì ghi `"pre"` nhỏ
  lại (0,3–0,4) hoặc dùng `"in": "cut"`, đừng để chuyển cảnh quét qua chữ cuối của câu trước. Chữ / hình trong cảnh hiện theo
  giây tính từ `start` (biến `at` của cảnh), đặt đúng lúc chữ đó được đọc.
- `in`: cách vào cảnh (mặc định theo `look.json › transitions.default`). Chuyển cảnh do cảnh mới tự vẽ trong `pre` giây
  TRƯỚC `start` (xong đúng đường cắt). Có sẵn trong kit: `cut` `dissolve` `wipe-up|down|left|right|center-x|center-y`
  `iris` `slide-up` `slide-left` `zoom` `flash`; phong cách thêm kiểu riêng trong `look.js` (`CK.enters["tên"]`).
- `media[]`: `src` (ảnh hoặc clip, tính từ thư mục video), `focus: [x%, y%]` = tâm khung (mặt người, bàn tay, chi tiết đắt
  giá), `move`: `in out panL panR rise fall still`, `amt` = biên độ, `from` = giây bắt đầu trong clip.
- `vars`: chữ của cảnh. `*…*` = từ nhấn, `|` = xuống dòng (dòng KHÔNG tự xuống hàng – người viết ngắt).
  Chữ trên màn hình chỉ lấy từ lời đọc, đề bài, thương hiệu, dự án (DAT-01). Không bịa số, tên, năm.
- `cap`: vùng phụ đề của cảnh – `low` (y 1196) · `mid` · `high` · số px · `off` (cảnh chữ chiếm khung đã nói đúng câu đó).
  `capTone`: `light` = chữ sáng (cảnh có ảnh / nền tối phía sau phụ đề) · `dark` = chữ tối (nền sáng). Mặc định theo cảnh trong
  look.json; ghi đè trên từng cảnh khi cần. Lời đọc rơi vào cảnh `cap: off` thì KHÔNG ghi cụm phụ đề cho đoạn đó.
  Cụm phụ đề vắt qua chỗ đổi cảnh tự đổi màu chữ theo cảnh đang ở trên màn hình (giữa đoạn chuyển cảnh). Người viết cảnh lo
  phần còn lại: **thứ nằm dưới phụ đề (ảnh, mảng tối) phải có mặt ngay từ khung đầu của cảnh, kể cả trong lúc chuyển cảnh** –
  không cho nó mở dần sau; và vùng `cap` không được chạm nhãn / tiêu đề của cảnh (CAP-02). Chụp khung ở đúng chỗ đổi cảnh để nhìn.
- `_hold: true`: cảnh cố ý dài / ngắn hơn nhịp của phong cách (vd khung kết) – `film_check.py` không cảnh báo nữa.
- Cảnh riêng (`"scene": "custom"`): thêm `"roles": ["hook" | "cta" | …]` khi nó đứng đầu hoặc cuối phim, `"cap"`, `"capTone"`.
- `voice`: tiếng gốc của clip (video người nói trước camera) – xem mục «Người nói trước camera».
- `captions.phrases`: cụm 2–5 chữ theo nghĩa, đúng thứ tự lời đọc; `*từ khoá*` tô màu (3–6 từ khoá cả phim). `captions.mode`
  (`phrase` | `word`) và `captions.anim` (`none` | `fade` | `rise` | `pop`) mặc định theo phong cách – chỉ ghi khi người dùng muốn khác.
- Ô ảnh: `look.py show <id>` ghi kích thước từng ô ảnh của mỗi cảnh (`slots`) – chọn ảnh ngang / dọc và tâm khung theo đó
  (ô rất dọc chỉ thấy một dải của ảnh ngang; ảnh ngang cần thấy trọn thì dùng cảnh có ô ngang).
- `palette`: ghi đè token màu của phong cách cho riêng phim (`accent`, `accent-light`…). `brandAccent: true` = lấy màu chính
  của thương hiệu làm màu nhấn. Logo và liên hệ cảnh kết tự lấy từ `brand.json`.
- `variant`: mặc **biến thể** (bộ áo khác) của phong cách – `"look": "cho-pho", "variant": "dem"`; không ghi = bản gốc. Xem mục
  «Biến thể». Biến thể có hiệu ứng mặc định: cảnh nào không ghi `fx` loại đó thì nhận (ghi `"text": ""` để tắt ở một cảnh;
  `"fxDefaults": false` tắt cho cả phim).

## Biến thể – cùng phong cách, khác bộ áo
`looks/<id>/variants/<vid>/` – cùng thế giới đồ vật, chữ ký, ngữ pháp chuyển động, phụ đề của phong cách gốc; khác bảng màu, nền
(sáng ↔ tối ↔ màu đặc), chất liệu, có thể phông thứ hai, năng lượng ±1, hiệu ứng mặc định, cảnh ưu tiên, cảnh bố cục lại hoặc cảnh mới.
Tên luôn là «<phong cách> – <biến thể>» («Chợ phố – Đêm»). Đổi màu nhấn thôi KHÔNG phải biến thể (đó là `brandAccent`).
- `variant.json`: `id`, `name_vi`, `tagline_vi`, `axis` (`sang-toi` · `mau-dac` · `diu` · `mua-dip` · `chat-lieu`), `palette`
  (token `--ck-*` của look.css: `bg`, `ink`, `accent`…), `energy`, tuỳ chọn `fonts`, `keywords` (từ khoá RIÊNG – biến thể chỉ thắng
  bản gốc khi đề bài trúng chúng), `avoid_for_vi`, `fx` (hiệu ứng mặc định theo loại: `text`, `accent`, `photo`, `land`),
  `transitions` (ghi đè `default`, thêm `kinds`), `captions`, `prefer` (`open`: cảnh mở; `roles`: {vai: [cảnh ưu tiên]}),
  `scenes` (meta cảnh thay – cùng id – hoặc cảnh mới), `contrast` (cặp chữ / nền thêm), `contrast_runtime` (cặp look.js tự tính lại).
- `variant.css`: CHỈ ghi đè, nạp sau look.css (thương hiệu khách nạp sau cùng). `url("img/…")` / `url("fonts/…")` trỏ vào thư mục biến thể.
- `variant.js` (tuỳ chọn): chuyển động riêng của bộ áo, nạp SAU look.js – chỉ thêm hoặc bọc hàm của phong cách (vd nhịp nhấp nháy
  chậm hơn), giữ tất định (CK.rng, không hẹn giờ). Gói Studio niêm phong nó như look.js.
- `scenes/<cảnh>.html`: thay hẳn cảnh gốc cùng tên (giữ đủ biến của cảnh gốc) hoặc cảnh mới (khai trong `variant.json › scenes`).
- CSS riêng trong cảnh được HyperFrames gói theo id cảnh nên thắng variant.css khi cùng độ ưu tiên: ghi đè lớp của cảnh bằng
  tiền tố `html:not(#v) …`. Hiệu ứng thư viện viết style thẳng lên phần tử (vd `sang-len` đặt filter lên ảnh) thì ghi đè ở khung.
- `fonts/`, `img/`, `sample/` (không có thì dùng ảnh mẫu của bản gốc), `posters/` (ảnh mẫu của biến thể).
- Lệnh: `look.py new-variant <id> <vid> --name "…" --axis …` · `check <id>/<vid>` (tương phản ≥ 4,5 : 1 mọi cặp chữ / nền của bản
  gốc, phông đủ dấu, cảnh thay giữ biến, hiệu ứng mặc định có thật và không mạnh hơn năng lượng) · `posters <id> --variant <vid>
  [--reel]` · `show <id>/<vid>` · `list` kê biến thể dưới mỗi phong cách · `pick` trả cả `variant`.
- **Mã màu cứng**: trước khi mặc áo cho một phong cách, mọi hex viết thẳng trong cảnh / look.js thành `var(--…)` của bản gốc – ảnh
  mẫu của bản gốc phải y hệt trước và sau (`posters --only <cảnh> --out …` rồi so).
- Biến thể theo phong cách: phong cách Free → biến thể Free; Studio → Studio (gói Studio niêm phong `variant.css`, `scenes/`, `img/`).

## Người nói trước camera (giữ tiếng gốc của clip)
Cảnh `nguoi-noi` dùng chung cho mọi phong cách (`looks/_kit/scenes/`, có trong `look.py show <id>`): clip người nói phủ kín khung,
vài từ khoá bật quanh người nói đúng lúc được nói, máy đẩy nhẹ ở mỗi từ khoá, bảng tên tuỳ chọn; từ khoá và bảng tên mặc màu,
phông của phong cách (`.ck-kw-t`, `.ck-plate` trong look.css). Cách làm:
1. `talk.py transcribe <clip> [--lang vi|en]` (chép lời ngay trên máy) → `talk.py show <clip>`: lời kèm giây + các chỗ clip đổi
   cảnh. Xem tờ khung hình của clip để biết đoạn nào người nói đứng trước máy. Lời chép sai thì sửa trong `<clip>.words.json`.
2. Trong `film.json` ghi **`voice`** – các đoạn TIẾNG của clip xếp nối nhau trên phim, cắt ở ranh giới câu:
   `"voice": [{"src": "media/pv.mp4", "from": 0, "start": 0, "dur": 9.0}, {"src": "media/pv.mp4", "from": 19.0, "start": 9.0, "dur": 13.0}]`
   (`from` = giây trong clip, `start` = giây trên phim). Hình của clip trong cảnh luôn tắt tiếng; tiếng chỉ đi theo `voice`.
3. `scenes`: đoạn có mặt người → `{"scene": "nguoi-noi", "media": [{"src": clip, "from": <giây trong clip ứng với start của cảnh>,
   "move": "still"}], "vars": {"words": "từ khoá|từ khoá", "at": "1.3;2.8", "zoom": 1}}`; đoạn chỉ còn tiếng (cảnh phụ bị bỏ) →
   một cảnh khác của phong cách nói đúng ý câu đó (chữ chiếm khung, so sánh, danh sách…). Hai cảnh `nguoi-noi` liền nhau thì đổi
   `zoom` (1 ↔ 1.08) để chỗ cắt có chủ ý. Từ khoá lấy đúng chữ người nói, 1–3 chữ; không đặt tên / chức danh người nói khi
   đề bài không cho (DAT-01).
4. `talk.py words --work <video>` đổi mốc từng chữ của clip sang giây của phim (`plan.words`) → viết `captions.phrases`
   (`"mode": "word"`: cả cụm hiện mờ, từng chữ sáng lên đúng lúc được nói) → `film_check.py` → chụp khung và NHÌN: từ khoá
   không che mặt, phụ đề không che miệng / cằm (CAP-02).

## Thư viện hiệu ứng có tên (người dùng gọi tên – trợ lý đổi)
Phong cách quyết cách chuyển động MẶC ĐỊNH của từng cảnh. Khi người dùng muốn khác đi («cho chữ cảnh này gõ từng chữ», «đổi
chuyển cảnh thành mở rèm», «cảnh hồ bơi dùng kiểu hai ảnh»), trợ lý đổi đúng thứ đó trong `film.json` – không viết lại cảnh:

| Người dùng muốn đổi | Ghi vào cảnh trong film.json | Danh sách |
|---|---|---|
| cách CHỮ hiện ra | `"fx": {"text": "<id>"}` | `look.py fx [<phong cách>]` → trồi lên từng dòng / từng chữ, quét mở, hiện tại chỗ, giãn rồi khép, gõ từng chữ, rơi từng nấc, bật nảy, đập xuống, `so-le` so le hai phía, `chay-ngang` chữ chạy ngang, `in-xuong` in xuống, `khoi-hop` khối quét mở hộp, `viet-tay` viết tay, `mo-giua` mở từ giữa, `tu-dau` từ đầu phóng to, `thu-nhan` thu về làm nhãn, `cuon-so` số cuộn, `cuon-tu` cuộn đổi từ và `go-sua` gõ sai rồi sửa (hai cái này cần `"alt"`: `"fx": {"text": "cuon-tu", "alt": "tốt\|hời"}`) |
| DẤU trên từ *nhấn* | `"fx": {"accent": "<id>"}` | `look.py fx [<phong cách>]` → `but-da` bút dạ quang · `gach-chan` gạch chân · `khoanh` khoanh tròn · `gach-sua` gạch bỏ · `mui-ten` mũi tên chỉ vào |
| cách ẢNH hiện ra | `"fx": {"photo": "<id>"}` | `che-mo` khối che rồi mở · `sang-len` ảnh chờ rồi sáng · `mo-tron` mở tròn · `anh-luot` ảnh lướt vào · `truoc-sau` trước / sau · `xep-chong` xếp chồng rồi xoè · `nhay-gan` nhảy gần ba nấc |
| ĐẶT XUỐNG (tem, nhãn, tấm ảnh) | `"fx": {"land": "<id>"}` hoặc `{"land": {"id": "<id>", tuỳ chọn…}}` | `dong-dau` đóng dấu · `dan-nhan` dán nhãn (`"hang": true` = thẻ treo) · `ghim` ghim lên · `nem-anh` ném ảnh lên bàn · `truot-vao` trượt vào (`"from": "right"`, `"brake": 14` = phanh) |
| cách ĐỔI CẢNH | `"in": "<id>"` (+ `"pre": giây`) | `look.py fx <phong cách>` → 17 kiểu của kit (mới: `dai-mau` dải màu quét, `khep-cua` khép cửa, `la-sach` lá sách, `quet-thanh` quét có thanh dẫn, `xuyen-chu` xuyên qua chữ – `pre` 1,3) + kiểu riêng của phong cách |
| KIỂU CẢNH (bố cục) | đổi `"scene"` sang cảnh cùng vai câu | `look.py show <phong cách>` · `buildplan.py options / set` (giữ chữ và ảnh) |

Hiệu ứng tự lấy màu và phông của phong cách. Mỗi hiệu ứng có mức năng lượng (1 nhẹ – 3 mạnh): hiệu ứng mạnh hơn phong cách thì
`film_check.py` cảnh báo «dễ lạc tông» nhưng vẫn dựng – người dùng đã yêu cầu thì giữ. Clip mẫu của từng hiệu ứng chữ trên một
phong cách: `look.py posters <phong cách> --fx` → `posters/_fx.mp4`, `_fx_mid.jpg`. Đổi hiệu ứng chữ áp cho cảnh dựng chữ bằng
`CK.text`; phong cách có cách dựng chữ riêng (vd mảnh giấy của `giay-muc`) khai `"fx": {"text": "all"}` trong look.json và tự
đọc `CK._fxNow`. Thêm một hiệu ứng mới: thêm hàm vào `CK.fx` (kit.js) + một dòng trong `looks/_kit/fx.json`.

**Dấu nhấn** (`fx.json › accent`, `CK.accents` + `CK.applyAccent` trong kit.js) vẽ lên mọi từ `*nhấn*` (`.ck-em`) của chữ dựng bằng
`CK.text` – không cần sửa cảnh. Mỗi từ được đánh dấu đúng lúc được ĐỌC (bộ dựng đưa mốc lời `plan.words` trong cảnh vào biến
`fxWords`); không có lời đọc thì ngay sau khi dòng chữ vào xong. Màu chỉ từ `--ck-accent` (`--ck-accent-light` trên nền tối) và màu
chữ của phong cách, nét theo cỡ và độ đậm của chữ; đo lại khi phông nạp xong và sau hiệu ứng chữ. Cảnh nhận dấu nhấn = cảnh dựng chữ
bằng `CK.text`; cảnh TỰ vẽ dấu lên chữ nhấn (CSS nền / viền / gạch trên `.ck-em`, hay mã của cảnh / look.js nhắm `.ck-em`) thì cảnh
thắng – bộ dựng bỏ qua và `film_check` báo. Phong cách có thể ghi `"fx": {"accent": "all" | ["cảnh", …]}` trong look.json để tự
quyết. Câu phải có `*từ*` thì mới có gì để vẽ. Clip mẫu: `look.py posters <phong cách> --fx accent [--out thư-mục]` → `_fx-accent.mp4`.

**Ảnh vào và đặt xuống** (`fx.json › photo`, `› land`; mã ở `looks/_kit/fx/photo.js`, `landing.js`). Người dùng nói «cho ảnh cảnh
này mở tròn», «ném tấm ảnh lên bàn», «đóng dấu cái tem» → trợ lý ghi `"fx": {"photo": "mo-tron"}` hay `"fx": {"land": "nem-anh"}` vào
đúng cảnh đó. Ảnh vào áp lên các ô ảnh `.ck-photo` của cảnh; đặt xuống áp lên phần tử có `data-land` của cảnh, không có thì lên «tấm
ảnh» không phủ kín khung (chỉ `nem-anh`, `ghim`, `truot-vao`). Cảnh TỰ diễn hoạt ảnh của nó (quét, che, mờ, trượt ô ảnh hay khung bao
ảnh) thì cảnh thắng; phong cách thay hẳn máy quay `CK.media` (vd `pixel`) thì tự lo mọi ảnh – bộ dựng bỏ qua và `film_check` báo
«bị bỏ qua ở cảnh này». `look.py fx <phong cách>` kê cảnh nào nhận ảnh vào, cảnh nào nhận đặt xuống. Phong cách có thể ghi
`"fx": {"photo": "all" | ["cảnh", …], "land": …}` trong look.json để tự quyết. Đặt xuống có tuỳ chọn: rung (`dong-dau` `"shake": 10`)
và phanh (`truot-vao` `"brake": 14`) là năng lượng 3 – `film_check` cảnh báo trên phong cách êm.

**Số liệu** (`fx.json › data`: `dem` đếm số, `vong` vòng lấp đầy, `cot` cột mọc, `duong` đường vẽ dần, `moc` trục mốc, `o-dem` ô sáng
dần, `thanh` thanh theo giá trị) là KHỐI DỰNG cho phong cách và cảnh riêng: `CK.data.vong(s, khung, {value, x, y, size, …})` hay
`CK.chart.*` (`looks/_kit/fx/data.js`). Chưa gọi theo tên trên cảnh được (`"callable": false`) – người dùng muốn số liệu thì chọn cảnh
số liệu của phong cách hoặc viết cảnh riêng.

**Từ thay thế** (`cuon-tu`, `go-sua`, `looks/_kit/fx/new-text.js`): `"fx": {"text": "cuon-tu", "alt": "tốt|hời"}` (chuỗi «a|b» hoặc
danh sách) → bộ dựng ghi biến cảnh `fxAlt`, `CK.fxVar` đọc. `cuon-tu` cuộn qua 2–4 từ rồi dừng ở từ *nhấn* của câu; `go-sua` gõ từ ĐẦU
TIÊN trước, xoá đi rồi gõ từ *nhấn*. Thiếu `alt` thì `film_check` báo lỗi (✗); `alt` trên hiệu ứng chữ khác thì cảnh báo, bỏ qua.

**Mở phim và khung kết** (`fx.json › opener`: `mo-xuyen-chu` → `CK.xuyenChu(s, {word, t, dur, hold})`; `› endcard`: `khoa-logo` →
`CK.khoaLogo(s, khung, {logo, name, sub, at, x, y, size})`, mã ở `looks/_kit/fx/new-scene.js`) cũng là KHỐI DỰNG (`"callable": false`):
cảnh mở / khung kết của phong cách tự vẽ chữ, logo và tên, chồng thêm thì trùng – nên chưa có móc trong film.json. Phong cách mới và cảnh
riêng gọi thẳng hàm. Chuyển cảnh `xuyen-chu` thì gọi được (`"in": "xuyen-chu"`).

**Hiệu ứng riêng của phong cách** (chữ ký – lop-hoc viết phấn, can-ho mặt bằng tự vẽ…) KHÔNG nằm trong thư viện chung: mỗi phong cách
kê chúng trong look.json `"signatures": [{id, name_vi, desc_vi, scenes}]`; `look.py show <id>` và `look.py fx <id>` in ra mục «Hiệu ứng
riêng của phong cách». Người dùng muốn một chữ ký thì chọn đúng CẢNH có nó trong phong cách đó – không có móc `"fx"` mới.

Các tệp `looks/_kit/fx/*.js` (+ `.css` nếu có) được nạp SAU `kit.js` và TRƯỚC `look.js` của phong cách, thứ tự cố định (`lookpath.FX_ORDER`): text →
transition → photo → landing → data → new-text (cần `CK.data`) → new-scene (cần `CK.fxPhoto`); trang web nạp cùng thứ tự. Mỗi tệp chỉ THÊM vào `CK`, không ghi đè hàm có sẵn – phim không gọi hiệu ứng mới dựng y hệt như cũ.
Id hiệu ứng là duy nhất trên mọi loại và không trùng chuyển cảnh riêng của phong cách nào; chữ tiếng Anh ở `site/src/i18n/looks-i18n.json › fx`.

## Hợp đồng của một phong cách
Muốn xây một phong cách mới từ đầu: đọc `looks/BUILD-A-STYLE.md` trước (tiếng Việt: `looks/XAY-PHONG-CACH.md`) (cách ra đề, các cảnh phải có, vòng chụp – nhìn – sửa),
rồi `look.py new <id>` tạo khung trong `$CUTKIT_HOME/looks/<id>/`. Phần dưới đây là hợp đồng kỹ thuật mà phong cách nào cũng theo.

`look.json`: `id`, `name_vi`, `tagline_vi`, `industries` (cây ngành TikTok, `data/industries-tiktok.json`), `keywords`
(vi + en, để `look.py pick` khớp đề bài), `energy` 1–3, `feel_vi`, `avoid_for_vi`, `fonts`, `palette`, `motion_vi`, `pace`,
`transitions` {`default`, `kinds`: {tên: {`pre`}}}, `captions` {`mode`: phrase|word, `anim`: fade|rise|pop|none},
`music_vi`, và `scenes[]`: {`id`, `name_vi`, `roles` (vai câu), `media` (số ảnh), `slots` (kích thước / hướng từng ô ảnh, vd
`"1080×720 (ngang – thấy trọn)"`), `cap`, `capTone` (light = chữ sáng trên
ảnh / nền tối · dark = chữ tối trên nền sáng), `use_vi`, `vars` (chữ mẫu tiếng Việt cho ảnh mẫu)}.

Vai câu: `hook` câu mở · `locate` định vị · `label` nhãn theo cảnh · `term` thuật ngữ · `list` danh sách · `stat` số liệu
thật · `compare` so sánh · `proof` bằng chứng · `quote` câu tuyên bố · `turn` bước ngoặt · `payoff` chữ chốt · `chapter`
mở phần · `person` người nói · `cta` kêu gọi / khung kết.

Mỗi phong cách phải có ít nhất: 2 cảnh mở (`hook`), 3 kiểu cảnh ảnh khác bố cục (phủ khung · ảnh trong khung · nhiều ảnh),
1 cảnh chữ chiếm khung (`turn`/`quote`/`payoff`), 1 cảnh số liệu (`stat`), 1 cảnh danh sách (`list`), 1 khung kết (`cta`).

### Viết một cảnh (`looks/<id>/scenes/<tên>.html` hoặc cảnh riêng của phim)
```html
<!doctype html>
<html lang="vi" data-composition-variables='[
  {"id":"title","type":"string","label":"Tiêu đề","default":"…"},
  {"id":"dur","type":"number","label":"Thời lượng","default":3},
  {"id":"pre","type":"number","label":"Giây chuyển cảnh","default":0},
  {"id":"in","type":"string","label":"Cách vào","default":"cut"}
]'>
<body>
<template>
  <div id="root" data-composition-id="{{ID}}" data-duration="30">
    <style> #root { position: absolute; inset: 0; overflow: hidden; }  /* lớp riêng của cảnh: tiền tố riêng, vd .bia-* */ </style>
    <div class="ck-stage">
      <div class="ck-photo ck-full" data-slot="0"></div>      <!-- bộ dựng điền ảnh / clip thứ 0 vào đây -->
      <div class="x-title"></div>
    </div>
    <script>
      (function () {
      const tl = gsap.timeline({ paused: true });
      CK.scene(document.getElementById("root"), window.__hyperframes.getVariables(), tl, function (s) {
        const lines = CK.text(s.$(".x-title"), s.v.title, "line");   // "line" | "word" | "char"
        CK.fit(s.$(".x-title"), 880, 72);                            // thu cỡ chữ tới khi dòng rộng nhất vừa 880 px
        CK.rise(s.tl, lines, s.at(0.2), { dur: 1.0, stagger: 0.14 });
      });
      window.__timelines["{{ID}}"] = tl;
      })();
    </script>
  </div>
</template>
</body>
</html>
```
Bắt buộc:
- Đúng khung trên: `{{ID}}` ở cả `data-composition-id` và `__timelines`; timeline tạo và đăng ký TRONG script nội tuyến của
  cảnh (HyperFrames bọc script từng cảnh trong `window`/`document`/`gsap` riêng – `kit.js` không tự thấy biến của cảnh).
- Khai báo mọi biến trong `data-composition-variables` (kể cả `dur`, `pre`, `in`). `s.at(x)` = x giây sau khi cảnh vào xong.
- Chỉ `fromTo` / `set` qua các hàm `CK.*` hoặc `s.tl.fromTo`; không `from`, không CSS `transform` trên phần tử mà GSAP
  biến đổi, không `Math.random()` / `Date.now()` / hẹn giờ / `repeat: -1`, không tải gì từ mạng.
- Ảnh / clip: `<div class="ck-photo …" data-slot="N"></div>` (để trống) – tâm khung và chuyển động máy do kit làm.
- Chữ đọc được nằm trong **y 168–1330**, cách mép trái / phải ≥ 90 px; dưới 1330 chỉ hình và chất liệu (giao diện TikTok che).
  Nhưng **cả khung phải được thiết kế**: không để 40 % khung dưới trống trơn – ảnh tràn xuống, bóng phản chiếu, hoạ tiết.
- Không chữ nào dưới 28 px; nhãn / tiêu đề cảnh ≥ 72 px; chữ trên ảnh có nền đỡ mềm (không viền hộp cứng) – tương phản ≥ 4,5:1.
- Cảnh chừa chỗ cho phụ đề ở vùng `cap` của nó, hoặc khai `cap: "off"` khi chữ của cảnh chính là câu đang đọc.
- Không gì đứng im quá 3 s: ảnh luôn có chuyển động máy, nền trơn có một thứ trôi rất chậm (`CK.drift`).
- Cảnh không được trống lúc mới vào: ảnh / khối chính bắt đầu mở NGAY trong lúc chuyển cảnh (`s.at(-0.3)`), không đợi cảnh vào
  xong rồi mới hiện – 0,4 s trang trống hoặc tối ở mỗi chỗ đổi cảnh là lỗi.
- Phông phải có đủ dấu tiếng Việt (ế ệ ữ ộ ẫ ờ ỡ ự ỳ đ Ơ Ư) – tệp phông nằm trong `fonts/`, khai `@font-face` trong `look.css`
  với `url("fonts/…")`. Chỉ dùng phông giấy phép mở (OFL / Apache) và ghi vào `look.json › fonts`.

### Luật trong RULES.md mà mọi cảnh phải giữ
- **VIS-02** không thành phần kiểu giao diện web: thẻ bo tròn nền kính, nhãn hình viên thuốc, dấu ✓ trong vòng tròn, chữ
  «mờ rồi trồi lên». Chữ đặt trực tiếp trên hình hoặc trên mảng màu / giấy phẳng, góc vuông hoặc cắt xéo.
- **VIS-03** không phong cách bản vẽ kỹ thuật (đường chỉ dẫn mảnh, vạch thước, khung tờ bản vẽ).
- **VIS-04** không vạch / gạch màu ngắn phía trên chữ nhãn.
- **VIS-05** mặt nạ chữ chừa chỗ cho dấu (kit đã làm trong `.ck-m`); chữ in hoa có dấu (Ẫ, Ộ, Ữ) không bị cắt đầu.
- **VIS-07 / CAP-04** tương phản ≥ 4,5:1 trên điểm ảnh phía sau; thiếu thì nền đỡ mềm hoặc dải nền chữ nhật sát chữ.
- **VIS-09** không số thứ tự trơn («01», «1/3») – ghi «Bước 1», «Lý do 2».
- **VIS-01** rung, nảy, chớp, lấp lánh chỉ có ở phong cách năng lượng cao (energy 3), và ở đúng khoảnh khắc đáng nhấn.
- **CAP-02** một kiểu phụ đề cả phim, đổi cụm tức thì, hiện trước lời ~2 khung (kit đã làm); không che mặt / chữ có sẵn.
- **DAT-01 / DAT-02** không bịa số, tên, liên hệ; ảnh mẫu trong kit chỉ là ảnh giấy phép tự do, không có khách thật.

### `CK.*` (looks/_kit/kit.js)
`CK.text(el, chữ, "line|word|char")` → mảng đơn vị có mặt nạ · `CK.rich(el, chữ)` · `CK.fit(el, rộng, cỡ nhỏ nhất, cao)` ·
`CK.rise` (trồi lên sau mặt nạ) · `CK.fade` · `CK.pop` (bật nảy) · `CK.slam` (đập xuống) · `CK.wipe` (mở bằng clip-path:
up|down|left|right|center-x|center-y) · `CK.grow` (đường / khối mọc ra) · `CK.draw` (nét SVG tự vẽ, cần `pathLength="1"`) ·
`CK.type` (gõ chữ) · `CK.count` (số đếm) · `CK.out` · `CK.drift` · phần tử có `data-t="tên biến"` được điền chữ sẵn.

**Đồ nghề dùng chung** (một bản trong kit – phong cách MỚI dùng thẳng, không chép bản riêng vào `look.js`; phong cách cũ giữ bản của chúng):
- `CK.ready(s, fn, {fonts, probe, after})` – chạy bố cục ngay; phông còn đang nạp thì chạy lại một lần khi nạp xong (chỉ khi cảnh
  đang hiện). `fonts` = danh sách «800 80px "X Sans"» để nạp sớm + kiểm; `after` = móc sau mỗi lần bố cục. fn chỉ đổi style.
- `CK.fitBox(el, {w, h, min, start, pref, wrap, by, text})` → mảng đơn vị MỚI (`.fs` = cỡ cuối): chữ dựng bằng `CK.text` vừa hộp
  w × h (cao = số dòng × line-height); dòng ở cỡ sàn vẫn quá rộng thì ngắt đôi ở khoảng trắng cân nhất (giữ `*nhấn*`) và dựng
  lại. `pref` = ngắt dòng TRƯỚC khi chữ nhỏ hơn pref px (giữ chữ to); `wrap: false` = chỉ thu cỡ. Gọi trước khi thêm tween.
  `CK.fit` cũ không đổi.
- `CK.fitLine(el, rộng, cỡ nhỏ nhất, cỡ đầu)` – một dòng chữ thường: thu cỡ tới khi vừa; tới cỡ nhỏ nhất vẫn dài thì xuống dòng
  trong đúng bề rộng.
- `CK.parseNum(v, {dec})` → `{ok, to, abs, dec, grp, dm, pre, sign, num, suf, unit, mult, amount, final}` – «1.250», «4,8»,
  «12.500,5», «2.5», «1,250,000», «+12%», «−3,5 %», «$ 40», «2,1 triệu» (`amount` = 2 100 000), số JSON; «24/7», «8:30» → `ok: false`.
  `CK.fmtNum(p, x)` / `CK.fmtVal(p, x)` viết x theo kiểu của p.
- `CK.countTo(tl, el, v, t, {dur, ease, from, part})` – số đếm từ `from` (0) lên, đúng kiểu người viết; xong hiện ĐÚNG chuỗi
  gốc; `part: "num"` = el chỉ nhận phần số. `CK.count` cũ giữ nguyên chữ ký.
- `CK.list(chuỗi)` – **một luật**: có «;» thì tách theo «;», không thì theo «|»; dấu «,» không bao giờ tách («Hà Nội, Huế»,
  «4,8» nguyên vẹn); bỏ mục rỗng; nhận cả mảng.
- `CK.times(chuỗi, n, t0, gap)` – **một luật**: mốc i lấy từ chuỗi nếu có, thiếu thì `t0 + i·gap` (không nối tiếp mốc trước);
  tách theo «;» / «|» (khi đó «1,4» = 1,4 giây), chuỗi không có «;» «|» thì tách theo «,».
- `CK.rng(seed)` – hàm ngẫu nhiên [0, 1) có hạt giống (mulberry32), cùng hạt giống cùng dãy. Không bao giờ `Math.random`.
- `CK.tones(accent, {paper, ink, set})` → `{accent, on, onPaper, onInk}`: màu chữ trên nền nhấn, màu nhấn đạt 4,5:1 trên giấy và
  4,6:1 trên mực (VIS-07); bỏ trống accent thì đọc `--ck-accent / --ck-paper / --ck-ink`; `set: phần tử` ghi `--ck-on-accent`,
  `--ck-accent-paper`, `--ck-accent-ink`. `CK.contrast(a, b)` = tỉ lệ tương phản.
- `CK.el(host, css, cls, tag)` – phần tử trang trí (mặc định div, có `data-layout-ignore`) · `CK.svg(host, tag, attrs)` – nút
  SVG. Cả hai tạo bằng `host.ownerDocument`, không bằng `document` toàn cục.
- `CK.applyAccent(s, id, words)` – dấu nhấn có tên (`CK.accents`) trên mọi `.ck-em` của chữ trong cảnh; `CK.scene` tự gọi khi
  film.json có `"fx": {"accent": …}` (biến `fxAccent`, `fxWords` = «chữ@giây;…» tính từ đầu host). Trả về số cụm đã đánh dấu.

## Kiểm một phong cách trước khi coi là xong
`look.py posters <id>` dựng ảnh mẫu từng cảnh bằng chữ tiếng Việt trong `look.json` → **mở xem từng ảnh** (QA-02):
chữ đủ lớn, không tràn, không đè chủ thể, cả khung có thiết kế, hai cảnh bất kỳ nhìn khác nhau, và đặt cạnh ảnh mẫu của
một phong cách khác thì **không thể nhầm**. Rồi dựng phim mẫu `sample/` 10–15 s và xem chuyển động.
