# Old vs new scripts: the two industry samples

Text only: nothing was rendered and ElevenLabs was not called. Each new script was written with the new process:

1. `brainstorm.py` produced the script brief.
2. Pick a hook from the 3 offered.
3. Write to the 15 s beat sheet.
4. Write for the ear.
5. Read aloud and time it.
6. `script_check.py`.

The scripts use only footage that exists (`work/<sample>/ingest/clips.json`). Both brands are fictional (DAT-04).
Facts come only from their brand files (DAT-01). Pace is estimated at about 4 syllables/s (VI) and about 2.7 words/s (EN).

---

## 1. Sales – `retail-store-short`, brand Tiệm Lollo / Lollo Mart

**Footage:** `cupcakes-cherry` (2.5 s), `cupcakes-redvelvet` (2.4 s), `cupcakes-carrot` (2.5 s), `candy-shelves` (4.6 s, usable from 2 s),
`fruit-stall` (8.6 s), `produce-aisle` (8.5 s).

### Old script (as rendered, shop then called «Tiệm Mẫu»)

> Tiệm Mẫu có hàng mới về! / Giảm ngay hai mươi phần trăm cho đơn đầu tiên. / Bánh ngọt, kẹo dẻo, trái cây tươi, / rau củ xanh mướt, chọn thoải mái. / Ghé Tiệm Mẫu ngay hôm nay!

`script_check.py` result: **1 error, 4 warnings.**

| Level | Rule | Finding |
|---|---|---|
| ✗ | SCR-02 | Opens with the brand name |
| ! | SCR-02 | The first line has no hook |
| ! | SCR-03 | Line 3 is a 5-item catalogue |
| ! | SCR-03 | 2 of 4 lines end with «!» |
| ! | SCR-06 | Generic «ngay hôm nay» CTA |

The «−20 %» offer was not supplied by any client. It had to carry an «ưu đãi minh họa» (illustrative offer) label, so
it worked as a placeholder, not as a hook.

### What the upgraded brainstorm proposed
- **Script style:** `talk-to-one-friend`, from the sales recipe. A first-person voice in the mình–bạn register, warm
  and plain. Alternatives: POV, offer-straight, text + music.
- **Structure:** `tip-for-a-friend`, 15 s sheet:

  | Beat | Time | Purpose |
  |---|---|---|
  | hook | 0–2 s | the find |
  | find | 2–7 s | one item with one real detail |
  | why | 7–11 s | why it is worth it |
  | cta | 11–15 s | where and when, said as advice |

- **Hook options:**

  | # | Hook | Line | Fit |
  |---|---|---|---|
  | 1 | Offer first | «[Ưu đãi thật] – chỉ đến [ngày thật]» | Only if the shop gives a real offer, so not used here |
  | 2 | Just landed (POV) | «POV: bạn là người đầu tiên thấy khay cupcake anh đào ra tủ.» | On screen «VỪA RA TỦ». **Chosen**: the cherry close-up is the strongest first frame |
  | 3 | If you only buy one | «Ghé tiệm mà chỉ mua một món thì lấy cái red velvet này.» | On screen «CHỈ MUA 1 MÓN?» |

### New script – Vietnamese (≈ 42 syllables ≈ 11 s spoken; `script_check`: 0 errors, 0 warnings)

| Time | Shot | Voice | On screen |
|---|---|---|---|
| 0.0–2.5 | cupcakes-cherry | POV: khay anh đào vừa ra tủ. | VỪA RA TỦ |
| 2.5–4.6 | cupcakes-redvelvet | Mình định mua một cái thôi. | — |
| 4.6–7.4 | cupcakes-carrot → candy-shelves (from 2 s) | Ăn xong, quay lại lấy thêm hai. | — |
| 7.4–10.6 | fruit-stall | Ra về nhớ ghé sạp trái cây bên cạnh. | — |
| 10.7–15.0 | end card (brand) | Ghé Tiệm Lollo, số 8 đường Lollo – tuần nào cũng có mẻ mới. | GHÉ TIỆM NGAY · Số 8 Đường Lollo |

### New script – English, Lollo Mart (≈ 30 words ≈ 11–12 s; `script_check`: 0 errors, 0 warnings)

| Time | Shot | Voice | On screen |
|---|---|---|---|
| 0.0–2.5 | cupcakes-cherry | POV: the cherry tray just came out. | JUST OUT |
| 2.5–4.6 | cupcakes-redvelvet | I came in for one. | — |
| 4.6–7.4 | cupcakes-carrot → candy-shelves | Went back for two more. | — |
| 7.4–10.6 | fruit-stall | Grab fruit next door on the way out. | — |
| 10.7–15.0 | end card | Pop into Lollo Mart, 8 Lollo Street – new batches every week. | VISIT THE SHOP · 8 Lollo Street |

### Why it is better
- **The hook is a moment, not an announcement.** The viewer is placed at the counter in the first frame, the cherry
  close-up. The brand name comes last, on the sign and the end card, which keeps the brand visible as ABCD advises.
- **One find instead of a catalogue.** "Bought one, went back for two" is a mini-story with a turn. It gives a reason
  to want the cupcakes without listing them. The fruit stall becomes a reason to visit, not item number four.
- **Nothing invented.** The discount is gone; the line «tuần nào cũng có mẻ mới» comes from the brand tagline «Hàng
  mới mỗi tuần». If the shop supplies a real offer, hook 1 (offer first) is ready.
- **The CTA is specific.** It says where (số 8 đường Lollo) and why now (new batches every week), not «ngay hôm nay».

---

## 2. Real estate – `real-estate-walkthrough-short`, brand Aurelle Residences

**Footage (3D renders, illustrative):** `tower-facade` (5.0 s, drone rising), `hallway` (6.0 s, door opens, light at
the end), `living` (4.5 s, grey sofa, bright window), `dining` (4.5 s, long table, pendant lamp, sheer curtains),
`bedroom` (4.5 s), `skyline` (7.0 s, dusk to night, lights coming on).

### Old script (v2 as rendered)

> **VI:** Căn hộ mẫu, giữa lòng thành phố. / Bước vào, ánh sáng trải khắp không gian. / Phòng khách thoáng, bàn ăn bên cửa sổ, phòng ngủ yên tĩnh. / Khi đêm xuống, thành phố lên đèn. / Đặt lịch tham quan ngay hôm nay.
>
> **EN:** A show home in the heart of the city. / Step inside, into soft daylight. / An open living room, dining by the window, a quiet bedroom. / As night falls, the city lights up. / Book your viewing today.

`script_check.py` result: **0 errors, 4 warnings in each language.**

| Rule | Finding |
|---|---|
| SCR-03 | Cliché «giữa lòng thành phố» / "in the heart of the city" |
| SCR-02 | The first line has no hook |
| SCR-03 | Line 3 is a room list, like reading a floor plan |
| SCR-06 | Generic «ngay hôm nay» / "today" CTA |

The images were good; the words were a floor plan.

### What the upgraded brainstorm proposed
- **Script style:** `pov-first-person` ("you are there"), from the real-estate recipe. Calm, close, present tense,
  one sense per line. Alternatives: talking to one friend, text + music, tour host.
- **Structure:** `pov-walk`, 15 s sheet:

  | Beat | Time | Purpose |
  |---|---|---|
  | hook | 0–2 s | a POV moment with a time or sense cue |
  | move | 2–8 s | two spaces, each with one use |
  | payoff | 8–12 s | the signature view answering the hook |
  | cta | 12–15 s | an invitation in the same voice |

- **Hook options:**

  | # | Hook | VI | EN | On screen | Fit |
  |---|---|---|---|---|---|
  | 1 | Morning in the home | «7 giờ sáng. Bạn mở cửa – nắng chạy tới tận bàn ăn.» | "7 a.m. You open the door – light all the way to the table." | «7:00 SÁNG» | **Chosen**: the `hallway` door-opening shot *is* this moment |
  | 2 | Guess the view | «Đoán xem tối đến ô cửa này nhìn ra gì?» | | «ĐOÁN XEM?» | Strong open loop. It needs a window close-up as frame 0, which this footage lacks |
  | 3 | Best feature first | «Căn này có một ô cửa mà tối nào bạn cũng muốn ngồi cạnh.» | | | |

### New script – Vietnamese (≈ 46 syllables ≈ 11.5 s; `script_check`: 0 errors, 0 warnings)

| Time | Shot | Voice | On screen |
|---|---|---|---|
| 0.0–2.6 | hallway (door opens) | 7 giờ sáng, bạn mở cửa – nắng đã chờ sẵn. | 7:00 SÁNG · HÌNH MINH HỌA |
| 2.6–4.9 | living | Ly cà phê đầu tiên, ngay ô cửa này. | — |
| 4.9–6.6 | dining | Bữa tối dưới ngọn đèn thả. | — |
| 6.6–7.9 | bedroom | *(no voice, a breath)* | — |
| 7.9–11.2 | skyline (dusk → lights on) | Bạn tắt đèn – cả thành phố sáng lên ngoài cửa sổ. | — |
| 11.2–15.0 | end card (brand) | Muốn tự mở cánh cửa này? Đặt lịch xem nhà. | ĐẶT LỊCH THAM QUAN · Aurelle Residences |

### New script – English (≈ 36 words ≈ 13 s; `script_check`: 0 errors, 0 warnings)

| Time | Shot | Voice | On screen |
|---|---|---|---|
| 0.0–2.6 | hallway | 7 o'clock. You open the door – sun's already in. | 7:00 AM · ILLUSTRATIVE |
| 2.6–4.9 | living | First coffee by this window. | — |
| 4.9–6.6 | dining | Dinner under the pendant light. | — |
| 6.6–7.9 | bedroom | *(breath)* | — |
| 7.9–11.2 | skyline | Lights off – and the city lights up outside. | — |
| 11.2–15.0 | end card | Want to open this door yourself? Book a viewing. | BOOK A VIEWING · Aurelle Residences |

`tower-facade` is no longer the opener; an exterior with a project name is the classic brand-first anti-pattern. It
can sit under the end card if the template shows footage there.

### Why it is better
- **A day in the home, not a floor plan.** Morning light, first coffee, dinner and the city at night form a small arc
  from day to night. That arc is the re-hook: the viewer waits to see the evening. Every line is a use of the space,
  which TikTok's real-estate guide recommends ("why it matters, not what it is"), and there are no room names.
- **The hook is the strongest real frame.** The hallway door opening is the first shot. The time cue «7:00» is
  on-screen text, so muted viewers get it too.
- **The loop closes.** The CTA «Muốn tự mở cánh cửa này?» calls back the door from the hook. "Book a viewing" is the
  brand's own CTA. No area, price or date is invented. The renders keep their «hình minh họa» (illustrative) label
  (DAT-01).
- **Room to breathe.** The bedroom shot has no voice. Not every shot needs a sentence (SCR-04).

---

## How to reproduce
```
PY scripts/brainstorm.py "Short 15 giây bán hàng cho một cửa hàng bán lẻ: hàng mới về, … cho TikTok/Reels" \
   --work work/_ind-sales-short --duration 15 --platform tiktok            # add --out to write storyboard.md
PY scripts/brainstorm.py "Short 15 giây giới thiệu căn hộ mẫu cho một dự án bất động sản cao cấp, …" \
   --work work/_ind-real-estate-short-v2 --duration 15 --platform tiktok --brand _demo-realestate [--lang en]
PY scripts/script_check.py <script.txt> --lang vi --brand brands/_demo-sales/brand.json --duration 15 --style talk-to-one-friend
```
`--out` was not used on the sample folders, so their existing storyboards stay as they were.
