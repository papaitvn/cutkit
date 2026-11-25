# Writing a Cutkit script – the agent's guide

This guide applies whenever Cutkit writes narration or on-screen text (SKILL.md step «Kịch bản»; RULES SCR-01..07, STO-04).
The evidence behind it is in `RESEARCH.md`, and worked examples are in `EXAMPLES.md`.

**The one idea:** a Cutkit video talks to **one viewer**, the way a person would. It is not a presenter walking an
audience through features.

## Step 0 – Storyboard first (STO-01)
Run `brainstorm.py "<brief>" --work … --out`. The storyboard section **«Kịch bản – cách video nói / Script brief»**
lists:
- the script style, the voice (voice-over / text only / dialogue / on camera) and the POV
- 3 hook options, each with the words, frames 0–2 s and on-screen text
- a timed beat sheet with a word budget per beat
- retention beats, the CTA mode, and words to avoid

The user approves the style and picks a hook. Do not write a line before that.

## Step 0b – Learn from the user's references (SCR-07)
The storyboard lists 1–3 **reference patterns** that the user liked for this industry and format
(`data/reference-patterns.csv`, learned with `learn_ref.py`). Match their **pacing** (syllables/s, how much of the
runtime is speech, shot length), their **register** (xưng hô), their **turn** and their **fact density**. Write new
lines from the client's facts and never reuse a line from a reference. If none are listed, ask the user for 1–3 links
they like, then run `learn_ref.py add → analyze → notes → save`. The process and the copyright rule are in
`REFERENCES.md`; real-estate findings and the recipe are in `real-estate-references.md`.

A script has **substance** (SCR-07) when it has:
- at least one concrete thing the viewer did not know and will remember (a number, a place, a time, a price)
- natural Vietnamese, with no translated trend labels («POV», «chill», «vibe»)
- one reason to act tied to the viewer's life
- one turn

A narrated short speaks for most of its runtime: about 4 syllables/s (VO-04). A 30 s script is about 100 syllables,
not 60.

## Step 1 – Pick (keep) the script style (SCR-01)
Use the style from the storyboard (the industry recipe's `script_style`, or the video type's default). Change it only
when the user asks, or when the footage forces it: no real person on camera means no `customer-voice`, and no actors
means no `mini-skit`. Force a style with `--script-style <id>`, or look one up with
`search.py "<words>" --domain script`.

Ask yourself: **does a voice add something the picture can't?** If not, use `text-only-music` or `sensory-asmr` and
write on-screen text instead (SCR-04).

## Step 2 – Three hooks, then the user picks one (SCR-02)
Each hook has three parts that work together:
- **Verbal:** ≤ 10 syllables (VI) or ≤ 8 words (EN), heard within 2 s
- **Visual:** the first frame is already the thing (the product in hand, the door opening, the sizzle)
- **On-screen text:** ≤ 5 words, never ending on a function word

Make the three options different *types*, for example a first-person moment, a question and a result-first hook.

| ✗ Bad | Why | ✓ Better |
|---|---|---|
| Xin chào cả nhà, hôm nay mình giới thiệu… | Greeting plus announcement | Khay anh đào này vừa ra tủ lúc 7 giờ. |
| POV: căn hộ chill, vibe cực xịn. | Trend labels, no fact | Tầm ba tỷ – ở đây mua được gì? |
| Tiệm Lollo có hàng mới về! | Brand name first, no hook | Ghé tiệm mà chỉ mua một món thì lấy cái này. |
| Chúng tôi xin trân trọng giới thiệu dự án… | Presentation | 7 giờ sáng, bạn mở cửa – nắng đã chờ sẵn. |
| Bạn đang tìm căn hộ? | Vague yes/no question | Đoán xem tối đến ô cửa này nhìn ra gì? |
| Hi everyone, welcome to our showroom. | Greeting | Guess what one night in this room costs. |
| We are proud to present our new collection. | Presentation | Third box free – this one. |

## Step 3 – Write to the beat sheet (STO-04, SCR-05)
- Use the timed sheet for this length: `beats_15`, `beats_30` or `beats_60` in `data/story-structures.csv`. A 15 s
  short has 3–4 beats, not 6.
- Each beat gets **one idea**, and each sentence sits on the shot that proves it.
- Link beats with **nhưng / nên** (but / so), never «và rồi» (and then).
- The hook opens a loop, and the payoff closes it before the end card. A short of 25 s or more needs a **re-hook** in
  the middle: a «nhưng…», a question, or the second find.
- Put something new on screen every 2–3 s: a new shot, a new text card or a new angle.

## Step 4 – Write for the ear (SCR-03)
- **One viewer, one xưng hô pair**, kept throughout: mình–bạn (creator), em–anh/chị (shop), tụi mình (team). Use
  chúng tôi–quý khách only for formal B2B.
- **Short sentences:** ≤ 12 syllables (VI), hard limit 16; ≤ 10 words (EN), hard limit 14. One idea per sentence.
- **Verbs and details, not adjectives.** One real detail the footage shows beats three adjectives.
- **No lists of 3+ nouns.** Pick one thing and say why the viewer wants it.
- **No specs read aloud.** Numbers go on screen; the voice says what they mean.
- **No clichés** (`data/script-cliches.csv`): uy tín – chất lượng – chuyên nghiệp, hàng đầu, giải pháp tối ưu, mang
  đến trải nghiệm, đẳng cấp, giữa lòng thành phố, đa dạng – phong phú; in English, world-class, leading provider,
  seamless experience, in the heart of the city.
- **At most one «!»** in a short.
- **Nothing invented** (DAT-01): no offers, deadlines, prices, names or results the client did not supply. Illustrative
  material keeps its «minh họa / illustrative» label on screen.

| ✗ Written / presentation | ✓ Spoken / for one viewer |
|---|---|
| Bánh ngọt, kẹo dẻo, trái cây tươi, rau củ xanh mướt, chọn thoải mái. | Mình định mua một cái thôi. Ăn xong, quay lại lấy thêm hai. |
| Phòng khách thoáng, bàn ăn bên cửa sổ, phòng ngủ yên tĩnh. | Ly cà phê đầu tiên, ngay ô cửa này. |
| Căn hộ mẫu, giữa lòng thành phố. | Bạn tắt đèn – cả thành phố sáng lên ngoài cửa sổ. |
| Chúng tôi mang đến giải pháp thi công tối ưu, uy tín, chuyên nghiệp. | Mười ngày trước chỗ này còn là nền đất. Nhưng trời mưa ba hôm liền. Nên đội đổ sàn lúc 4 giờ sáng. |
| An open living room, dining by the window, a quiet bedroom. | First coffee by this window. |
| Contact us today for a world-class experience! | Want to open this door yourself? Book a viewing. |

## Step 5 – The CTA (SCR-06)
- **Sales / paid ad:** what + where + when, both spoken and on the end card. Example: «Ghé Tiệm Lollo, số 8 đường
  Lollo – tuần nào cũng có mẻ mới.»
- **Organic:** one native ask, such as «Lưu lại để lần sau kiểm tra nha» or «Bình luận câu bạn muốn hỏi tiếp».
- **Callback:** the CTA can answer the hook. «Muốn tự mở cánh cửa này?» echoes a hook about opening the door.
- **Never** a bare «liên hệ ngay / đừng bỏ lỡ / ghé ngay hôm nay».

## Step 6 – Read aloud, time, check
1. Read the script out loud at a normal pace and time it. Plan on about 4 syllables/s (VI) or 2.5–3 words/s (EN); a
   15 s short is about 40–50 syllables or 30–36 words. If it does not fit, cut words; do not speed the voice up.
2. Check each line against its shot: does the picture prove it? If the picture already says it, cut the line.
3. Run the script check:
   ```
   PY scripts/script_check.py work/<slug>/script.txt --lang vi --brand brands/<b>/brand.json --duration 15 --style <id>
   ```
   Fix every ✗ (greeting, brand-first or «xin giới thiệu» opener). Judge every ! (cliché, long sentence, list, weak
   hook, missing re-hook, generic CTA, and for SCR-07: no concrete detail, trend labels in Vietnamese, a thin script
   with too little information per second): fix it, or tell the user why it stays. Set
   `plan.script.allowTrendWords: true` (or `--allow-trend-words`) only when the channel really talks that way. `validate.py` runs the same check on
   `plan.json` and warns when `plan.script.style` is missing.
4. Show the script to the user (STO-01, SKILL.md) before `voice.py --sample`.

## Step 7 – Write it to be read in one take (VO-05)
`voice.py` reads the whole script as **one continuous take** in the delivery the script style needs (storytelling for
narrative, advisor and behind-the-scenes styles), so the intonation carries from one sentence to the next. Write for that:
- The pauses come from the text. A paragraph break (blank line) is a breath of about 0.6 s, a full stop a shorter one,
  a comma or «–» a short beat. Put the longest pause before the turn, not before every line.
- Keep one paragraph per shot or beat (`## s1`, `## s2`…); the per-line times are derived from the words, so cuts and
  captions still land on each line.
- eleven_v3 performance tags in square brackets (`[softly]`, `[pause]`, `[warmly]`) are not read aloud and never reach the
  captions. Use one or two where the feeling changes; most of the delivery should come from the words.
- A badly read line is fixed with `voice.py … --only s3`, which re-reads that line alone and splices it into the same pause
  in the take. Never re-read the script line by line (`--mode lines` is only for exceptional cases).
- Listen to the whole take once before editing. If it drags, cut words; do not speed the voice up.

## Text-only scripts (sensory, text + music, before/after)
- Write 3–4 text cards per 15 s, each ≤ 5–6 words, each saying what the image cannot (time, place, a feeling, a number
  that was supplied).
- Example (F&B): `[xèo]` · «Giòn rụm» · «Chỉ buổi sáng» · end card «Mở 6h · số 12 đường Lollo».
- Example (construction timelapse): «6 tuần» · «1 tầng mái» · end card. Only use numbers the client confirmed.
- Captions are not needed when there is no voice-over. On-screen text still follows VIS-06/07 and CAP-03.
