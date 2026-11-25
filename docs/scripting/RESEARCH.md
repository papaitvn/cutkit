# Scripting research – how good short-form scripts work

Research behind Cutkit's scripting rules (RULES.md SCR-01..06, STO-04), the knowledge base (`data/script-styles.csv`,
`data/script-cliches.csv`, industry rows in `data/hooks.csv`, beat sheets in `data/story-structures.csv`) and
`scripts/script_check.py`. Compiled 2026-11-17. How to apply it: `GUIDE.md`. Before/after: `EXAMPLES.md`.

## 0. Diagnosis: why Cutkit scripts sounded like presentations

The two industry samples had the same shape:

- **Sales:** «Tiệm Mẫu có hàng mới về! / Giảm ngay 20% … / Bánh ngọt, kẹo dẻo, trái cây tươi, rau củ … / Ghé Tiệm Mẫu ngay hôm nay!»
- **Real estate:** «Căn hộ mẫu, giữa lòng thành phố. / … Phòng khách thoáng, bàn ăn bên cửa sổ, phòng ngủ yên tĩnh. / … Đặt lịch tham quan ngay hôm nay.»

Each one opens with the brand name or the category, reads a list of nouns, and ends on a generic order. That is a
narrator showing slides to an audience. The cause was built into Cutkit, not just the writing:

| Cause in Cutkit | Effect |
|---|---|
| RULES.md STO-02 put one spine on every video: hook → credibility → one point per shot → result → CTA. SKILL.md repeated it as "Khung 5 bước". | Every format became "here are our points" |
| `brainstorm.py` filled each beat with «‹Nói về: …›» from the clip descriptions. | One sentence per shot, so a list of shots became a list of nouns |
| No idea of narration mode, point of view or tone. | Voice-over was always third-person and announcing |
| Hook examples in `hooks.csv` were mostly about construction. The retail sample was offered "5 giờ sáng, xe bê tông…". | The writer got no usable model for the industry |
| No script check. Validation covered timing and captions, never wording. | Nothing caught the brand-first opener, the list or the cliché |

## 1. Sources

These are the most important sources. "Verified" means the page was fetched and read. Platform figures come from the
platforms' own research, which is vendor research and not peer reviewed.

| # | Source | Type | Key claims (paraphrased) | Verified |
|---|---|---|---|---|
| 1 | TikTok Ads Help – Creative best practices (https://ads.tiktok.com/help/article/creative-best-practices) | Official | Value proposition in the first 3 s, hook within 6 s. Structure: hook → USPs → clear CTA. Creators, employees or customers on camera. A DIY, native look. Sound on. 3–5 genuinely different creatives. | yes |
| 2 | TikTok – Video advertising guide (https://ads.tiktok.com/business/en/guides/video-advertising-guide) | Official | Hook in 3 s; product visible in 2 s for demos. No long intros or logo animations. 21–34 s for most ads. Listicle points under 4 s. CTA on screen and spoken. A soft CTA ("Tap to see more colors") often beats "Buy now". Casual first-person delivery, because scripted ads feel fake. Specific testimonials beat general praise. | yes |
| 3 | TikTok – Creative Codes (https://ads.tiktok.com/business/en/blog/creative-best-practices-top-performing-ads) | Official (vendor stats) | Six codes: TikTok-first, trends, production, structure (hook-body-close), stimulation, sound. 90% of ad recall impact is captured in the first 6 s. Product on screen: +65% brand affinity, +25% recall. CTA cards: +45% recall. | yes |
| 4 | TikTok – Evolution of Sound vol. 2 (https://ads.tiktok.com/business/en-US/amp-blog/evolution-of-sound-volume-2) | Official (vendor stats) | Narration, music and sound effects each tell part of the story. Sound effects punctuate a twist or payoff. Sound-first ads get less skipping (Hotspex). 73% "stop and look" at ads with sound (Kantar). | yes |
| 5 | TikTok VN – Real-estate guide (https://ads.tiktok.com/business/vi/guides/real-estate-advertising-guide) | Official, translated | A timed 60 s tour: 0–3 s hook on the best feature, 3–7 s exterior and area name, … 55–60 s one CTA. Say why a feature matters, not what it is. Talk "như thể bạn đang trò chuyện với một người bạn". Sell a lifestyle, not specs. Name the area in voice and captions for muted viewers. | yes |
| 6 | TikTok VN – Food guide (https://ads.tiktok.com/business/vi/guides/food-advertising-guide) | Official | "Bắt đầu video bằng một đoạn gợi mở trong ba giây đầu tiên". Formats: recipe reveal, behind the scenes, signature dish, education, series, challenges. 80% value or entertainment, 20% promotion. | yes |
| 7 | TikTok VN – TikTok Shop short video (https://ads.tiktok.com/business/vi/blog/tiktok-short-video-best-practice) | Official | The hook is a striking visual or a curiosity line. Formats: trend, problem/solution, tips, demo, unboxing. Urgency only if real; one clear path to buy. | yes |
| 8 | Google Ads Help – ABCDs of effective video ads (https://support.google.com/google-ads/answer/14783551?hl=en) | Official (vendor stats) | Attract, Brand, Connect, Direct. Show the brand early but woven in; a spoken brand mention reinforces it. For **Shorts the order is Connection first**, with real people giving their own views, organic branding, and what you see matching what you hear. One deliberate CTA; for action goals, ask after the context is set. Google/Kantar report up to +30% short-term sales likelihood. | yes |
| 9 | Meta – The science of the hook (https://www.facebook.com/business/news/the-science-of-the-hook-how-to-supercharge-your-reels-performance) | Official (vendor stats) | A hook is text, visual and audio together. Three types: value promise, statement of intent, question/invitation. Reels with music or voice-over: up to +13% incremental conversions. Creator and real-people footage drove the case results. A/B-test hooks. | yes |
| 10 | Loewenstein (1994), "The psychology of curiosity", Psychological Bulletin 116(1) (https://stafforini.com/works/loewenstein-1994-psychology-curiosity-review/) | Academic | Curiosity is an aversive "information gap": intense, short-lived, and often disappointing once closed. An open loop works only if the payoff arrives and is worth it. | yes (abstract) |
| 11 | UBC – Writing for the ear (https://wiki.ubc.ca/Course:LFS400/Workshops/Writing_For_the_Ear) | Academic/practice | One thought per sentence, each sayable in one breath. About 3 spoken words/s (English). Active subject-verb-object sentences. No jargon or clichés. One telling detail instead of a pile of adjectives. Listeners cannot rewind. | yes |
| 12 | No Film School – Parker & Stone's "but/therefore" (https://nofilmschool.com/2015/04/tony-zhou-storytelling-video-essay-f-fake-therefore-but-and-then) | Practitioner | Link beats with "but" or "therefore" to get cause and effect; "and then" makes a boring list. | yes |
| 13 | Hiếu Suro – "Tại sao bán hàng trên TikTok mãi không ra đơn?" (https://hieusuro.substack.com/p/tai-sao-ban-hang-tren-tiktok-mai) | VN practitioner | Product content (specs) gets forgotten; sales content speaks to needs and emotions. Open on a relatable situation. No long logo, intro or greeting. | yes |
| 14 | NPR Training – "Would you say it that way?" (https://www.npr.org/sections/npr-training/2025/05/31/g-s1-66074/would-you-say-it-that-way-tips-on-writing-for-your-voice) | Practitioner | The test for a line: would you actually say it out loud? Short sentences; edit by ear. | snippet only |
| 15 | Vietcetera – CareerTok / employer content (https://vietcetera.com/vn/nguoi-tre-va-nha-tuyen-dung-dang-tim-nhau-tren-tiktok-nhu-the-nao) | VN media | "Một ngày làm việc" vlogs, office POV and quick interviews are the main employer formats. | snippet only |
| 16 | GHN – customer communication (https://ghn.vn/blogs/tip-ban-hang/cach-giao-tiep-voi-khach-hang-hieu-qua) | VN practitioner | Shop voice "em – anh/chị … ạ". Suggest rather than command. | snippet only |

**Failed or unverified, so not used as evidence:** the Meta figures that circulate on secondary sites ("captions +12%
view time", "65% who watch 3 s watch 10 s"), the "+63% purchase intent from creator voice-over" claim, and the exact
phrase "Don't make ads, make TikToks". TikTok Creative Center pages returned errors, and several Vietnamese trade
articles returned 403 (Brands Vietnam, Advertising Vietnam).

## 2. Evidence vs opinion

- **Strongest (platform research):** the first seconds decide. TikTok says 90% of recall impact comes in the first 6 s
  and tells advertisers to state value in 3 s. People, creators and native-looking content outperform polished ads
  (TikTok, Meta, Google Shorts ABCD). Sound matters, whether voice, music or effects. A CTA that is both spoken and on
  screen helps.
- **Academic:** only the curiosity gap (Loewenstein). It explains open loops but has not been tested on short video.
- **Retention data:** no credible public retention-curve study was found. "X% drop at 3 s" figures are vendor or
  aggregator claims with no traceable source. What can be defended: the steepest drop is at the start, and each
  promise must be kept. Teams should use their own analytics.
- **Craft (expert opinion, long established):** write for the ear, but/therefore, show don't tell, and one idea per line.
- **Vietnamese clichés:** no fetched source names «uy tín – chất lượng – chuyên nghiệp» as a cliché; the relevant
  articles returned 403. Treating them as clichés rests on three things: the craft rule "one concrete, checkable detail
  beats adjectives" (UBC, TikTok's specific-testimonial advice), the observation that every competitor uses them, and
  Vietnamese advertising law's limits on absolute claims ("hàng đầu", "số 1"). This is opinion, and it is labelled so
  in the CSV (`confidence=medium`).
- **When to drop voice-over:** official sources lean towards voice helping (Meta +13% with music or VO; TikTok "pair
  music with a clear voice-over"). The case for **no** voice-over is craft opinion, plus TikTok's point that sound
  effects carry story beats: in sensory content the natural sound is the message. Cutkit therefore makes text-only a
  choice per format (SCR-04, Khuyến nghị), not a default.

## 3. Narration modes: when each fits

Encoded in `data/script-styles.csv` (18 rows). Voice-over is "vo".

| Mode | Voice | Fits | Drop or avoid when |
|---|---|---|---|
| POV, you are there | vo (2nd person) or text | home/hotel tour, walking into a shop, first day | specs are the point (comparison) |
| Talking to one friend | vo (1st person, mình–bạn) | a find, a tip, a shop or product recommendation | a formal B2B announcement |
| Customer voice | real speech on camera | testimonial, case study, education, clinic | no real customer footage (never fake it: DAT-01) |
| Mini skit / dialogue | dialogue | relatable problem → product as twist | no actors (AI voices on faces: VO-03) |
| Story with a turn | vo | brand, milestone, people, long films | the facts are not confirmed |
| Sensory / ASMR | **text only**, natural sound | food, drink, texture, spa, product macro | the sound is bad or missing |
| Text + music | **text only** | showroom, timelapse, teaser, greeting, beautiful space | the message needs explanation |
| Person in the know | on camera or vo | experts, education, construction, health | there is no real expert |
| Behind the scenes | vo (tụi mình) | factory, kitchen, event set-up, site | it turns into a company ad |
| Listicle | vo | tips, mistakes, checks | more than 5 items in a short |
| Before / after | text only, minimal | renovation, interior, beauty, repair | the angles don't match (dishonest) |
| Myth vs fact | vo/expert | experts, health, education | the myth is invented |
| Test / challenge | vo | review, manufacturing | the result is staged |
| Honest review | vo (1st person) | review, F&B, hospitality | sponsorship is undisclosed |
| Tour with a host | on camera | long tours | no host available (use POV) |
| Offer, said like a person | vo | paid promo where the offer is the message | the offer or deadline is invented |
| Day in the life | real speech + vo | recruitment, employer brand | HR slogans instead of a real day |
| News first | vo | openings, signings, milestones | ceremony language |

**Rule of thumb (SCR-04):** keep a voice only if it says something the picture cannot, such as why, when, for whom,
or what you would never notice. A voice that names what is on screen ("phòng khách, bàn ăn, phòng ngủ") should go.

## 4. Hooks (first 1–3 s, verbal + visual + text)

Platform guidance agrees on three things: the hook is **picture + sound + text together** (Meta), the value or product
appears in **≤ 3 s** (TikTok), and there are **no long intros or logo animations** (TikTok). Types that work: product
in action, a relatable situation/POV, a specific question, a bold but defensible statement, a transformation, a value
promise, a statement of intent, and natural sound first.

`data/hooks.csv` now carries **42 industry-tagged hooks**, at least 3 per industry. Each has a VI and EN example, the
frame 0–2 s and the on-screen text. Samples:

| Industry | VI | EN | On screen |
|---|---|---|---|
| sales | POV: bạn là người đầu tiên thấy khay cupcake anh đào ra tủ. | POV: first one through the door when the cherry cupcakes come out. | VỪA RA TỦ |
| ads | Mua hai tặng một – đúng hộp này. | Third box free – this one. | MUA 2 TẶNG 1 |
| real-estate | 7 giờ sáng. Bạn mở cửa – nắng chạy tới tận bàn ăn. | 7 a.m. You open the door – light all the way to the table. | 7:00 SÁNG |
| review | Ly 45 nghìn – có đáng không? | A 45k drink – worth it? | CÓ ĐÁNG KHÔNG? |
| construction | Lát gạch xong là không ai thấy lớp chống thấm này nữa. | Once the tiles go on, nobody will see this waterproofing again. | SẮP BỊ CHE |
| manufacturing | Cái này bị loại. Bạn nhìn ra lỗi không? | This one didn't make it. Can you spot why? | BỊ LOẠI – VÌ SAO? |
| corporate | Đây là người kiểm từng mối hàn trước 7 giờ sáng. | This is the person who checks every weld before 7 a.m. | — |
| recruitment | POV: ngày đầu làm kỹ sư công trường – bàn làm việc của bạn đây. | POV: first day as a site engineer – this is your desk. | NGÀY ĐẦU |
| events | Lỡ tối thứ bảy? Đây là 15 giây đáng xem nhất. | Missed Saturday? Here are the 15 seconds that mattered. | LỠ TỐI QUA? |
| fnb | (xèo) Bữa sáng ở đây nghe thế này. | (sizzle) That's the sound of breakfast here. | — |
| hospitality | POV: bạn thức dậy bằng tiếng sóng thay cho báo thức. | POV: you wake up to waves instead of an alarm. | THỨC DẬY Ở ĐÂY |
| education | Đa số học từ vựng bằng cách chép danh sách. Đó là cách chậm. | Most people memorise vocabulary in lists. That's the slow way. | CÁCH CHẬM |
| health-beauty | Bạn nghĩ rửa mặt một lần là sạch? Nghĩ lại nha. | You think your skin's clean after one wash? Think again. | NGHĨ LẠI NHA |
| experts | Vết nứt chân chim có nguy hiểm không? Thường là không. | Is a hairline crack dangerous? Usually not. | CÓ NGUY HIỂM? |

Numbers in the examples are illustrations. Real videos use only figures the client supplied (DAT-01).

**Anti-patterns** (`anti_pattern=yes`, never offered by brainstorm): greeting opener («Xin chào cả nhà…»), brand name
first («Tiệm X có hàng mới về!»), «Chúng tôi xin trân trọng giới thiệu…», logo animation intro, feature-list opener,
vague yes/no question («Bạn đang tìm căn hộ?»), company history first («Thành lập từ năm…»). ABCD does ask for early
branding, but **woven into the content** (product in use, a sign in shot, a spoken mention after the hook), not as the
first words.

## 5. Retention

- **Open loop → payoff:** the hook raises a question the video answers before the end card (Loewenstein). Never answer
  in the same second, and never leave it unanswered.
- **Re-hook:** shorts of 25 s or more need a mid-video turn: "but…", a question, a surprise, or the second find. TikTok
  recommends listicle points under 4 s; this is consistent with a new visual every 2–3 s.
- **Causation:** link beats with *but / so* (*nhưng / nên*), never *and then* (Parker & Stone).
- **Sentences for the ear:** one idea per sentence, one breath (UBC). Cutkit's limits: ≤ 12 syllables (VI), hard limit
  16; ≤ 10 words (EN), hard limit 14. Pace is about 4 syllables/s (VI, VO-04) or about 2.5–3 words/s (EN). A 15 s short
  holds about 40–50 VI syllables or 30–36 EN words, including the CTA.
- **Beat sheets per length (STO-04):** a 15 s short keeps 3–4 beats; 30 s adds a re-hook; 60 s can carry two
  movements. TikTok's 60 s real-estate tour is the model for `pov-walk`/`walkthrough-tour`.

## 6. CTAs

| Goal / placement | CTA style | VI | EN |
|---|---|---|---|
| Paid ad, sales goal | Direct: what + where + when; spoken and on screen (TikTok, ABCD "Direct") | Ghé số 8 đường Lollo – tuần nào cũng có mẻ mới. | Pop into 8 Lollo Street – new batches every week. |
| Organic post | Native: save / comment / follow / DM; one ask only (TikTok soft CTA) | Lưu lại để lần sau kiểm tra nha. | Save this for your next check. |
| Real estate / booking | Invitation that calls back the hook | Muốn tự mở cánh cửa này? Đặt lịch xem nhà. | Want to open this door yourself? Book a viewing. |
| Recruitment | Only real openings | Team đang tuyển 2 bạn – link ở bio. | We're hiring two – link in bio. |

Generic orders are flagged when they appear without a where or when: «liên hệ ngay», «đừng bỏ lỡ», «ghé ngay hôm nay»,
"contact us today", "don't miss out". For action goals, ask after the context is set (ABCD).

## 7. Language: spoken vs written Vietnamese

- **Xưng hô:** pick one pair and keep it. Common pairs are creator voice **mình–bạn**, shop voice **em–anh/chị (+ạ)**
  (suggest, don't command), team voice **tụi mình / bọn mình**, and brand-formal **chúng tôi–quý khách**. Use the formal
  pair only for formal B2B, and even then sparingly (SCR-03 warns on 2 or more «chúng tôi»).
- **Spoken markers** where natural: nè, nha, á, đó, luôn, thôi. Use them sparingly, at most one per sentence.
- **Written/press-release Vietnamese to avoid:** «mang đến trải nghiệm», «giải pháp tối ưu/toàn diện», «uy tín – chất
  lượng – chuyên nghiệp», «hàng đầu / số 1», «tận tâm», «đẳng cấp», «kiến tạo / nâng tầm / tiên phong», «giữa lòng thành
  phố / vị trí đắc địa», «đa dạng / phong phú», «bên cạnh đó / ngoài ra / hơn thế nữa», and specs read aloud («diện tích
  75 mét vuông»).
- **English equivalents:** world-class, leading provider, one-stop, cutting-edge, state-of-the-art, unparalleled,
  elevate your, seamless experience, in the heart of the city, wide range, furthermore/moreover, "we are proud to present".
- **Replacement rule:** replace each one with one concrete, checkable detail the footage shows. For example, instead
  of «Không gian sống đẳng cấp», write «Sàn gỗ sồi, đi chân trần vẫn ấm».

Full list with better alternatives: `data/script-cliches.csv`.

## 8. Best approaches per industry (`catalog/industries.json`)

The first style is each recipe's `script_style`.

| Industry | Short (9:16) | Long (16:9) |
|---|---|---|
| sales | talk-to-one-friend (one find, one reason); pov-first-person; offer-straight for paid ads | honest-review; guided-tour-host |
| ads | offer-straight (real offer on the product); mini-skit; text-only-music for seasonal | story-with-turn (ABCD order) |
| real-estate | pov-first-person (lifestyle, not specs); text-only-music | guided-tour-host following TikTok's timed tour; listicle "3 things to check" |
| review | honest-review (pros + one con + verdict); challenge-test | honest-review long; comparison |
| construction | story-with-turn (milestone, obstacle); before-after; text-only-music timelapse | story-with-turn report; expert-explainer |
| manufacturing | sensory-asmr (machine sound); behind-the-scenes; challenge-test (QC) | guided-tour-host factory tour |
| corporate | story-with-turn with one face, not a logo; news-first | story-with-turn three-act; customer-voice case study |
| recruitment | day-in-the-life (real employee); pov-first-person first day; mini-skit | customer-voice (employees); day-in-the-life |
| events | text-only-music highlights (peak first); behind-the-scenes; news-first for ceremonies | story-with-turn recap with guests' words |
| fnb | sensory-asmr (sound first); talk-to-one-friend; honest-review | behind-the-scenes (prep, founder); story-with-turn |
| hospitality | pov-first-person (wake up here); sensory-asmr | guided-tour-host; honest-review |
| education | customer-voice (student before/after); myth-bust; expert-explainer | expert-explainer lesson; listicle |
| health-beauty | myth-bust; expert-explainer; customer-voice (with consent) | expert-explainer; customer-voice |
| experts | expert-explainer (answer first); listicle; myth-bust | listicle; expert-explainer |
