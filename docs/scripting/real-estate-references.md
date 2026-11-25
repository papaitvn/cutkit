# Real estate – what the user's reference videos teach (SCR-07)

**Source.** The user supplied eight Vietnamese real-estate videos as local files. All are 576×1024 vertical, from 43 s
to 240 s long. Each was analysed with `scripts/learn_ref.py`: transcript, shot cuts, contact sheets and audio numbers.
Then the sheets were viewed and one abstract pattern per video was saved to `data/reference-patterns.csv` (ids `re-01` …
`re-08`). This page summarises the patterns. It quotes no lines and names no developers, agencies or brokers. The
media stays in `$CUTKIT_HOME/refs/`. The process is described in `REFERENCES.md`.

## The eight at a glance

| id | Format | Who speaks | Hook | Turn | Facts | CTA | Strength |
|---|---|---|---|---|---|---|---|
| re-01 | 95 s show-unit tour | broker on camera | price/m² + "what does it buy?" | "the difference is outside, not inside" | high | visit the show unit with me | strong |
| re-02 | 72 s 3 reasons | broker on camera + B-roll | "why do I always advise buying here?" | 10 years living there = lived proof | medium | none | medium |
| re-03 | 43 s lifestyle villa | broker on camera, lifestyle B-roll | evening routine with the sea behind the house | "on holiday elsewhere – here every day" | low (one price) | contact the broker by name | strong |
| re-04 | 69 s project card | broker on camera at site | name + "worth the money" (after a 4 s branded intro) | closing aphorism | very high | booking deposit + phone banner | medium |
| re-05 | 240 s market analysis | studio presenter + maps | "a clear shift in where people live" | "infrastructure is necessary, not sufficient" | high | none (summary) | strong (long) |
| re-06 | 60 s catalyst | broker walk-and-talk + drive | "every project has one hot point" | the buyer's doubt answered by a dated road opening | medium | soft sign-off | strong |
| re-07 | 121 s luxury presentation | presenter over renders | "this is for wealthy, demanding buyers" | the cheaper tier vs this tier | very high | slogan | weak |
| re-08 | 92 s villa reveal | broker on camera + B-roll | "ever seen a villa whose basement is the best room?" | the bright, livable basement | high (payment terms) | message for the layout | strong |

## What they have in common (the numbers)

- **A real person sells.** Seven of the eight use an on-camera broker or presenter; the eighth is a studio anchor. They
  speak in the first person (often using their own name as «em» or by name) and address «anh chị», «cô chú» or «mọi
  người». The tone is a consultant's, not an announcer's.
- **Almost continuous talk.** Speech fills 86–95% of the runtime in six of the eight. The voice reaches 4.3–5.4
  syllables/s while speaking (median ≈ 4.6) and 3.8–5.1 syllables/s over the whole runtime. The first word comes within
  0.5 s in seven of the eight; re-04 is the exception, at 4 s, and is weaker for it. Cutkit's old word budget, 2.4
  syllables/s over the runtime, was half this, which is one cause of "thin" scripts. `brainstorm.py` now budgets
  4 × 0.85 = 3.4 syllables/s.
- **Fast pictures under steady speech.** The median shot is 1.4–3.2 s (overall ≈ 2 s) at 13–24 cuts/min. The fastest
  bursts (0.5–1 s) land on lists and on the price line. The presenter's shots are longer (4–10 s); B-roll shots are
  short.
- **Concrete facts carry the video.** Every strong reference gives at least three hard facts:
  - the price or price per m², or the up-front share
  - minutes to a known place
  - area, counts or density
  - legal status or handover year
  - a dated event
  - the track record of a delivered project

  The strong ones attach a human reason to each fact: family evenings, an unfinished area that is now connected, a
  small down-payment.
- **Captions are keywords, not subtitles.** Five of the eight show only one or two key words per sentence: room names,
  "5 PHÚT", "12 TỶ", a date or "VÌ SAO?". They use big type, a yellow or primary-colour highlight word, and often a
  serif or sans pairing with one italic word. Only the analysis video uses small phrase subtitles (lower-left, with an
  accent bar).
- **Location is shown, not listed.** Map or aerial footage with a pin, a route line or a glowing plot outline, plus
  badges that pair minutes with a landmark. Several amenities are shown at once as stacked split-screen shots or a
  2×2 grid instead of being read aloud.
- **Sound is quiet.** The music bed sits about 10–16 dB under the voice. Whooshes appear on 0–21% of cuts (median
  ≈ 3%), which confirms AUD-02: no whoosh on every cut.
- **Brand presence.** Some keep agency or project logos in the top corners or a diagonal watermark. None uses an end
  card; they end on the person or on a CTA banner.

## Strong vs weak

| Strong (re-03, re-06, re-08, re-01; re-05 for long form) | Weak or medium (re-07, re-04, re-02) |
|---|---|
| The first sentence opens a loop: a money question, a curiosity question, a daily moment or the buyer's own doubt | Opens with who the product is for, or with the project name plus "worth buying", or after a branded intro |
| One clear turn: holiday vs every day, inside vs outside, the doubt vs the dated fact, a dark basement vs a sunny one | No turn, or the turn arrives in the last line as a slogan |
| Facts are attached to a benefit, one or two per sentence, and proven by the shot on screen | Brochure lists: 5–6 travel times in a row, three brand names in one sentence, specs in mm |
| Price as the **payoff** after desire is built ("only need to prepare …"), or money made easy (small up-front share, interest-free months) | Price read in passing in the middle of a spec list |
| CTA as a next step with a reason: see the show unit, message for the layouts, ask the named advisor | Slogans and rhymes, "xin được giới thiệu", or no CTA at all |
| Natural spoken Vietnamese with consistent xưng hô | Brochure clichés (đẳng cấp, thượng lưu, siêu phẩm, lời giải hoàn hảo); presenter phrases |

Weaknesses common to all eight are left-in fillers («ờ», «à») and run-on sentences delivered too fast (5+ syllables/s
with no breath). Cutkit should not copy either.

## Recipe – a Cutkit real-estate short (AI voice + stock, 30–45 s)

The kit has no presenter footage. An AI avatar or HeyGen is not allowed without the user's approval, and VO-03 forbids an
AI voice over a person speaking. So the default recipe is **«Lời tư vấn viên» (`property-advisor-vo`)**: an AI voice
speaks as an advisor to one buyer over footage and renders. `brainstorm.py` now picks this style, the
`re-lifestyle-turn-price` structure and the real-estate hooks for `real-estate-walkthrough-short`.

### Script (beat sheet for 30 s; scale for 45 s)

| Time | Beat | What it says | Example shape (write new lines from the client's facts) |
|---|---|---|---|
| 0–3 s | hook | A daily moment the home gives you, a money question, or the buyer's doubt (`re-everyday-holiday`, `re-price-question`, `re-buyer-doubt`, `re-odd-best-room`) | «Tầm ‹giá› – ở đây mua được gì?» |
| 3–7 s | contrast | Where people usually have to go for that | «Thường phải đi nghỉ mới có.» |
| 7–11 s | turn | But here it is every day – the shot proves it | «Ở đây, chiều nào cũng vậy.» |
| 11–20 s | use | Two spaces, each with one use and one real detail (a number on screen) | «‹N› phút đi bộ ra ‹nơi quen›.» |
| 20–26 s | payoff | The price or payment fact, said plainly (from the client) | «Chỉ cần chuẩn bị từ ‹giá›.» |
| 26–30 s | cta | A low-pressure next step with where and when | «Nhắn em chữ LAYOUT – em gửi bảng giá căn góc.» |

Writing rules:
- Xưng em–anh chị (or mình–bạn for small units and young buyers) throughout.
- At most 12 syllables per sentence.
- At least three client facts (price or up-front share, minutes to a known place, legal status or handover).
- No lists of three or more amenities; show them with `stack` instead.
- No trend labels.
- No «xin giới thiệu».
- Read it aloud: about 100 syllables for 30 s.
- Then run `script_check.py --duration 30`. It now warns when there is no concrete detail, when there are trend words,
  and when the script is thin.

### Editing spec (style `real-estate-premium`)

| Element | Spec |
| --- | --- |
| Shots | Median 1.8–2.2 s; 0.8–1.2 s bursts on the payoff line; the signature view held for 3 s or more on the turn |
| Keyword captions | One or two key words per sentence, big and centred in the safe band; one highlight word in the primary colour (when it passes VIS-07) |
| Location | A pin on the aerial or skyline shot, with the route to a known place and the minutes |
| Amenities | Two or three spaces stacked in one frame while the voice says one benefit |
| Price / numbers | A big number with a unit and a short label ("Chỉ từ") |
| Transitions | Hard cuts; one soft transition at the turn (a glass sweep or a luma key suits interiors) |
| Sound | Music bed 11 dB under the voice (AUD-01); no whoosh on cuts; at most one hit on the price |
| Brand | Wordmark small in a corner, or only on the end card; never the first words (SCR-02) |
| End | 2–3 s end card with the CTA and where/when (the references skip it; Cutkit keeps it for SCR-06) |

### What a real presenter shot would add
Every strong reference relies on a person, who adds trust, a face, gestures toward the space, a walk-and-talk, and the
broker's name as the CTA. With presenter footage, use `broker-on-camera` (`re-doubt-answer` or
`re-lifestyle-turn-price`), with the talking head and B-roll alternating on every sentence. Keep the person's real voice
(VO-03), cut the fillers, and put the person's name on the end card. Until the client films one, the AI-voice recipe
above is the honest version. An avatar needs the user's approval first.

### Sample to render next
Use brand `_demo-realestate` (Aurelle Residences, fictional, DAT-04) and stock from `demo-assets/stock/realestate/`
(living, dining, bedroom, hallway, skyline, tower-facade). There is no aerial or map shot, so put the location pin on
`skyline.mp4`. The demo brand has no real facts. Mark every number and price on screen «minh họa / illustrative», or
use ‹…› placeholders, per DAT-01.
