<div align="center">

# Cutkit

**English** · [Tiếng Việt](README.vi.md)

<!-- gen:badges -->
<img src="https://img.shields.io/badge/styles-86+%20%C2%B7%2020%20free-c8411b?style=for-the-badge" alt="styles: 86+ · 20 free"> <img src="https://img.shields.io/badge/named%20effects-59-2b6cb0?style=for-the-badge" alt="named effects: 59"> <img src="https://img.shields.io/badge/rules-75-1f7a4d?style=for-the-badge" alt="rules: 75"> <img src="https://img.shields.io/badge/python-3.10+-3776ab?style=for-the-badge" alt="python: 3.10+"> <img src="https://img.shields.io/badge/node-22+-3c873a?style=for-the-badge" alt="node: 22+">
<img src="https://img.shields.io/badge/licence-Apache%202.0-555?style=for-the-badge" alt="licence: Apache 2.0">
<!-- /gen:badges -->

**From a folder of footage to a finished film – inside your AI agent.**<br>
Vietnamese-first video production for Claude Code, Codex and Antigravity: voice-over, captions, motion and music,
designed in a style made for your industry.

<a href="https://cutkit.papait.net"><img src="docs/readme/hero-en.jpg" alt="Cutkit" width="860"></a>

<!-- gen:stats -->
| <b>86+</b><br><sub>styles and counting</sub> | <b>174</b><br><sub>variants</sub> | <b>1030</b><br><sub>designed scenes</sub> | <b>59</b><br><sub>named effects</sub> | <b>339</b><br><sub>signature effects</sub> | <b>75</b><br><sub>rules</sub> | <b>16</b><br><sub>knowledge files</sub> |
|---|---|---|---|---|---|---|
<!-- /gen:stats -->

[**Website**](https://cutkit.papait.net) · [Styles](#styles) · [Effects](#effects) · [Free vs Studio](#free-vs-studio) ·
[Install](#install) · [Docs for agents](AGENTS.md)

<sub>by **papait** · [@papaitvn](https://github.com/papaitvn) · built with HyperFrames, GSAP and Remotion – [credits](#credits-and-licences)</sub>

</div>

> **Cutkit Free** – the open engine (Apache-2.0), used from your AI agent. Cutkit Studio adds the visual app, the autopilot assistant, industry craft knowledge and 38 more styles, with new ones added regularly – see [Free vs Studio](#free-vs-studio).

## Not another video app

- 🤖 **Nothing new to install.** Cutkit lives inside Claude Code, Codex or Antigravity. Say what film you want and the agent does the editing – it only asks the questions a good editor would: who is watching, which look, which voice.
- 🎨 **A look for every trade.** A restaurant gets a menu card, a salon gets a magazine spread, a tournament gets a game screen. The whole frame is designed – not text slapped on a photo. You see three very different looks and keep the one you like.
- 📏 **Say it once, it sticks.** Every note you give becomes a rule in `RULES.md`, checked before each render. An old mistake does not get a second chance.
- 👀 **It checks its own work.** Before you see anything, the agent opens its own frames and looks for cramped, clipped or hard-to-read text. You get the fixed version.
- 🇻🇳 **Vietnamese done properly.** Accents never get cut off, numbers read the local way («1.250», «4,8 triệu»), the voice sounds like a person and captions break where the thought breaks.
- ✨ **Effects that dress the part.** Text entrances, transitions, keyword marks – each one picks up the colours and type of the look in use and moves with the voice.
- 🔒 **Your files stay home.** Footage, logos and client details are edited on your own machine and never become part of the kit.

## Free vs Studio

<!-- gen:compare -->
| | **Free** | **Studio** |
|---|:---:|:---:|
| Styles | 20 | 86, and growing |
| Designed scenes | 237 | 1030 |
| Signature effects (inside each style) | 74 | 339 |
| Named effects for every style | 59 | 59 |
| Building blocks (charts, logo lock-up…) | 9 | 9 |
| Built-in helpers | ✅ | ✅ |
| Rules | 75 (without the reasons) | 75 with reasons |
| Templates: looks (9:16) + 2 Remotion (16:9) | ✅ | ✅ |
| Industry craft knowledge | — | ✅ |
| Studio app: visual front door, assistant, 15-second trial | — | ✅ |
| Licence | Apache 2.0 | private |

Free is the open engine on GitHub ([papaitvn/cutkit](https://github.com/papaitvn/cutkit)). Asking a Free install for a Studio style explains that it needs an upgrade.
<!-- /gen:compare -->

## How Cutkit works with your agent

Cutkit is not an app you click through. Your coding agent (Claude Code, Codex or Antigravity) reads Cutkit's guides and
rules, runs its scripts, looks at the frames it renders, and only asks you the questions that need a human: which style,
which voice, is the storyboard right.

```mermaid
sequenceDiagram
    actor You
    participant Agent as Agent (Claude Code · Codex · Antigravity)
    participant Cutkit as Cutkit scripts
    participant Engine as Render engine
    You->>Agent: "Make a 45-second short from ~/Videos/site-visit"
    Agent->>Agent: read SKILL.md · AGENTS.md · RULES.md
    Agent->>Cutkit: ingest.py – shots, transcripts, contact sheets
    Agent->>Cutkit: look.py pick – best style + two different ones
    Agent-->>You: storyboard + three style sheets – pick one
    You-->>Agent: choice / notes
    Agent->>Cutkit: script check · voice.py · words.py · captions
    Agent->>Agent: write film.json – one designed scene per sentence
    Agent->>Cutkit: film_check.py – rules, contrast, timing
    Cutkit->>Engine: build.py → HyperFrames (Remotion for 16:9)
    Engine-->>Agent: frames + mp4
    Agent->>Cutkit: qa.py – agent looks at the frames itself
    Agent-->>You: finished video
    You-->>Agent: "too slow at the start"
    Agent->>Agent: fix it and add a rule to RULES.md
```

## Architecture

```mermaid
flowchart TB
    subgraph A["Agent layer"]
        direction LR
        SK["SKILL.md · AGENTS.md · llms.txt<br/>how to work"]
        RU["RULES.md<br/>every review note becomes a rule"]
    end
    subgraph E["Cutkit engine – scripts/"]
        direction LR
        IN["ingest · brainstorm · search"]
        VO["script check · voice · words · captions"]
        LK["look.py · film_check · validate"]
        RD["render · qa"]
    end
    subgraph K["Knowledge"]
        direction LR
        KB["data/*.csv<br/>styles, hooks, music, platforms…"]
    end
    subgraph L["Looks – looks/"]
        direction LR
        ST["styles: look.json · scenes/*.html<br/>fonts · sample media"]
        KT["_kit: kit.js · captions<br/>named effects (fx/)"]
    end
    subgraph T["Templates and engines"]
        direction LR
        HF["look-hf → HyperFrames<br/>(headless Chrome + GSAP) · 9:16"]
        RM["doc-concrete-short · brand-film-wide<br/>→ Remotion · 16:9"]
    end
    subgraph W["Your workspace – ~/Cutkit"]
        direction LR
        WK["work/&lt;video&gt;/ · brands/ · projects/ · .env.local"]
    end
    A --> E
    E --> K
    E --> L
    L --> HF
    E --> RM
    E <--> W
```

- **Looks** are complete art directions (palette, fonts, motion, transitions, captions) with 11–13 designed full-frame
  scenes each. A film is a sequence of those scenes (`film.json`), one per sentence.
- **Named effects** (`looks/_kit/fx`) – text entrances, transitions, keyword marks, photo entrances, landings – take the
  colours and fonts of the look in use and are requested by name per scene.
- **Your footage, brands and videos** stay in your workspace, never inside the kit.

## Styles

A style is a complete art direction – palette, fonts, motion, transitions, captions – with 11–13 designed full-frame
scenes. Each style also has its own signature effects (the moves that make it recognisable).

<!-- gen:looks -->
86 styles and counting – 20 in Cutkit Free, the rest in Cutkit Studio. Every style also comes in 2–3 variants (174 in all). New styles are added regularly.

<table>
<tr>
<td align="center" width="33%"><img src="looks/tap-chi-sang/posters/bia.jpg" alt="Quiet Luxury" width="240"><br><b>Quiet Luxury</b><br><sub>premium real estate, interiors, resorts</sub></td>
<td align="center" width="33%"><img src="looks/xep-hang/posters/mo-man.jpg" alt="Ranking" width="240"><br><b>Ranking</b><br><sub>Top-N lists, rankings, comparing several options</sub></td>
<td align="center" width="33%"><img src="looks/thiep-mung/posters/phong-bi.jpg" alt="Greeting Card" width="240"><br><b>Greeting Card</b><br><sub>Greetings and thanks: openings, anniversaries, Women's Day, Teachers' Day, customer thank-yous</sub></td>
</tr>
<tr>
<td align="center" width="33%"><img src="looks/dap-hop/posters/mo-bang.jpg" alt="Unboxing" width="240"><br><b>Unboxing</b><br><sub>Affiliate: unboxing – what is in the box</sub></td>
<td align="center" width="33%"><img src="looks/tiem-toc/posters/coc-xoay.jpg" alt="Barbershop" width="240"><br><b>Barbershop</b><br><sub>Barbers, hair salons, nail bars, tattoo studios</sub></td>
<td align="center" width="33%"><img src="looks/trung-thu/posters/trang-len.jpg" alt="Mid-Autumn" width="240"><br><b>Mid-Autumn</b><br><sub>Mid-Autumn Festival: mooncakes, lanterns, gifts, kids' events</sub></td>
</tr>
</table>

<p align="center"><a href="https://cutkit.papait.net/en/looks"><b>See all 86 styles →</b></a></p>

<details><summary><b>All styles</b> – 86</summary>

**Any topic**

| Style | id | For | Edition |
|---|---|---|---|
| Clean Cut | `gon` | any industry – when no dedicated look fits | **Free** |
| Paper & Ink | `giay-muc` | idea explainers, work tips, education – needs no footage | Studio |
| Storyteller | `nguoi-ke` | personal channels, experts, coaches, founders talking to camera | Studio |
| News Bulletin | `ban-tin` | Announcements, quick news, internal and industry updates | Studio |
| Q&A | `hoi-dap` | Q&A, FAQ, interviews, myth vs fact | Studio |
| Ranking | `xep-hang` | Top-N lists, rankings, comparing several options | **Free** |
| Data Story | `so-lieu` | Data stories, reports, yearly summaries, did-you-know facts | Studio |
| Recipe | `cong-thuc` | Cooking, baking, drinks and DIY tutorials | Studio |
| Book Page | `trang-sach` | Books, quotes, lessons, authors, podcasts, reading channels | Studio |
| Comic | `truyen-tranh` | Skits, funny situations, customer stories, light reviews | Studio |
| Analog Film | `phim-nhua` | Vlogs, a day in my life, memories, behind the scenes, event recaps | Studio |
| Greeting Card | `thiep-mung` | Greetings and thanks: openings, anniversaries, Women's Day, Teachers' Day, customer thank-yous | **Free** |

**Affiliate**

| Style | id | For | Edition |
|---|---|---|---|
| Unboxing | `dap-hop` | Affiliate: unboxing – what is in the box | **Free** |
| Honest Review | `review-that` | Affiliate: honest reviews – pros and cons, should you buy it | Studio |
| Problem → Solution | `van-de` | Affiliate: problem → solution, everyday product demos | Studio |

**Holidays & sales**

| Style | id | For | Edition |
|---|---|---|---|
| Lunar New Year | `tet` | Lunar New Year greetings and new-year offers, any industry | Studio |
| Mid-Autumn | `trung-thu` | Mid-Autumn Festival: mooncakes, lanterns, gifts, kids' events | **Free** |
| Christmas | `giang-sinh` | Christmas and the year-end season, any industry | Studio |
| Mega Sale | `sale-lon` | 11.11, 12.12, Black Friday and mega-sale days, any shop | Studio |

**Food & drink**

| Style | id | For | Edition |
|---|---|---|---|
| Street Market | `cho-pho` | food and drink, shops, promotions | Studio |
| Little Shop | `tiem-nho` | specialty coffee, bakeries, small shops with taste | **Free** |
| Dinner Table | `ban-tiec` | Restaurants, set menus, buffets, banquet halls, table booking | **Free** |
| Sweet | `ngot` | Milk tea, juice, ice cream, desserts, sweet shops for young customers | Studio |
| Harvest | `nong-san` | regional specialities, farms, clean food | Studio |

**Beauty & lifestyle**

| Style | id | For | Edition |
|---|---|---|---|
| Soft Touch | `diu-nhe` | beauty, spa, wellness, mother and baby | Studio |
| Runway | `san-dien` | fashion, accessories, lifestyle | Studio |
| Barbershop | `tiem-toc` | Barbers, hair salons, nail bars, tattoo studios | **Free** |
| Street Wall | `duong-pho` | Streetwear, sneakers, skate, local brands for young buyers | Studio |
| Training Ground | `san-tap` | gyms, yoga, sports, coaches | **Free** |
| Stitch | `mui-chi` | Handmade goods, sewing, embroidery, pottery, flowers, craft classes | **Free** |
| Little One | `be-yeu` | mother & baby, toys, kindergarten activities, kids' clothes | Studio |
| Pets | `thu-cung` | Pet shops, vets, grooming, pet food, boarding | Studio |

**Home**

| Style | id | For | Edition |
|---|---|---|---|
| Quiet Luxury | `tap-chi-sang` | premium real estate, interiors, resorts | **Free** |
| Apartment | `can-ho` | condominium apartments: a unit type, show flats, amenities, payment schedule | Studio |
| Listings | `nha-pho` | brokers, town houses, land plots, rentals | Studio |
| Sample Board | `bang-mau` | Furniture, paint, flooring, curtains, home decor | **Free** |
| Site Work | `cong-truong` | construction, contractors, materials, renovation | Studio |

**Business**

| Style | id | For | Edition |
|---|---|---|---|
| Steady Ground | `vung-chai` | company profiles, recruitment, corporate events | Studio |
| Digital Line | `net-so` | software, apps, finance | Studio |
| Paperwork | `ho-so` | Law firms, accounting, tax, notary, insurance, licences | **Free** |
| Money Jar | `tui-tien` | Personal finance, saving, budgeting, family insurance tips | **Free** |
| Clinic | `phong-kham` | clinics, dental practices, pharmacies | Studio |
| Classroom | `lop-hoc` | language centres, courses, schools | Studio |
| Factory Floor | `nha-xuong` | factories, manufacturing, OEM, warehouses, logistics, industrial B2B | Studio |
| Showroom | `dien-may` | phones, electronics, home appliances | Studio |
| Motor | `xe-may` | cars, motorbikes, garages, parts | Studio |

**Illustrated**

| Style | id | For | Edition |
|---|---|---|---|
| Watercolour | `mau-nuoc` | nature and science for kids, gentle storytelling | **Free** |
| Crayon | `but-sap` | good habits and stories for children | **Free** |
| One Line | `mot-net` | life lessons, proverbs, journeys | **Free** |
| Whiteboard | `bang-trang` | explainers, lessons, process diagrams | **Free** |
| Pictograms | `bieu-tuong` | picture explainers, safety, environment, simple numbers | **Free** |
| Lacquer | `son-mai` | history, heritage and craft stories | Studio |
| Dong Ho Print | `dong-ho` | folk tales, proverbs and customs | Studio |
| Water Puppets | `roi-nuoc` | fun stories for kids, village festivals, cultural tourism | Studio |
| Urban Sketch | `ky-hoa` | street walks, architecture, travel diaries | Studio |
| Microscope | `hien-vi` | biology, cells, science for students | Studio |
| Pop-up Book | `sach-noi` | children's stories, discovery, new words | Studio |
| Isometric Picture Book | `sach-nghieng` | safety, life skills, stories for kids | Studio |
| Paper Lightbox | `den-giay` | nature, oceans, ecosystems | Studio |
| Red Paper-cut | `cat-giay-do` | customs, legends, craft villages | Studio |
| Paper Collage | `cat-dan` | hometown stories, recycling, milestones | Studio |
| Clay | `dat-nan` | fun science, fables, stories for kids | Studio |
| Silkscreen | `in-lua` | pop art, pop culture, object histories | Studio |
| Riso Print | `riso` | did-you-know, clubs, zines, explainers | Studio |
| Flat Pop | `pop` | fun explainers for students, new concepts | Studio |
| 1950s Cartoon | `hoat-hinh-50` | history of inventions, playful stories, retro science | Studio |
| Quiz Show | `do-vui` | quizzes, riddles, multiple choice | Studio |
| Doodle | `net-run` | study notes, exam tips, fun facts | Studio |
| Tiny Town | `pho-nho` | a day in the city, street life, time-lapse | Studio |
| One Take | `mot-mach` | geography, natural phenomena, places | Studio |
| Archive Light Box | `ban-den` | documentaries, history, old photos | Studio |
| Isometric Infographic | `nhin-nghieng` | production processes, energy, data | Studio |
| White Model | `mo-hinh-trang` | plans, design ideas, processes | Studio |
| Diorama | `sa-ban` | geography, historical events, maps, simulations | Studio |
| Route Map | `tuyen-duong` | itineraries, step-by-step processes, milestones | Studio |
| 3D Desk | `ban-lam-viec` | work tips, app guides, planning | Studio |
| Swiss Type | `chu-lon` | terms, milestones, clear information | Studio |
| Big Type News | `tin-nhanh` | event recaps, breaking items, quick news | Studio |
| Dark Keynote | `trinh-chieu-toi` | talks, founder stories, announcements | Studio |

**Events & fun**

| Style | id | For | Edition |
|---|---|---|---|
| Travel Journal | `nhat-ky` | travel, experiences, homestays, destinations | Studio |
| Happy Day | `ngay-vui` | weddings, engagements, events, photo studios, florists | **Free** |
| Gig Poster | `san-khau` | Concerts, shows, dance, festivals, line-up announcements, ticket sales | Studio |
| Neon Nights | `den-neon` | Bars, live music, karaoke, night food streets, late-night events | Studio |
| Pixel | `pixel` | Games, esports, streamers, tech toys, playful explainers | Studio |
| Old Days | `ngay-xua` | Nostalgia: old-style cafes, vintage shops, long-standing family brands, back-in-the-day stories | Studio |
| Together | `chung-tay` | Charities, community campaigns, school and neighbourhood events, fundraising | Studio |

</details>
<!-- /gen:looks -->

## Effects

<!-- gen:fx -->
59 named effects. Ask for one by name in a scene; it takes the colours and fonts of the style in use.

<details><summary><b>Text entrances</b> – 24</summary>

| Effect | id | What you see | Strength |
|---|---|---|---|
| Rise by line | `troi` | Each line slides up from behind an invisible edge, slow and smooth. | calm |
| Rise by word | `troi-tu` | Words slide up one after another – quicker than by line. | medium |
| Wipe from the left | `quet` | The line is uncovered from left to right, like pulling a cover away. | calm |
| Fade in place | `hien` | Text fades in where it stands, without moving – the quietest one. | calm |
| Spread, then settle | `gian` | Text appears slightly spread and closes to its true width – formal. | calm |
| Typed | `go` | Characters appear one by one, like typing. | medium |
| Drop in steps | `roi` | Each line drops in four jerky steps, stop-motion style. | medium |
| Colour block sweep | `khoi` | A block of the accent colour sweeps across the line and the text is left behind it. | medium |
| Flip by line | `lat` | Each line flips up like an airport split-flap board. | medium |
| Letter wave | `song` | Letters pop up one after another in a wave. | medium |
| Decode | `giai-ma` | Letters scramble, then resolve into the real words – suits tech and data. | medium |
| Bounce by word | `bat` | Each word pops in with a bounce – playful, young. | strong |
| Slam | `dap` | Each line lands from very large to its true size with a small shake – emphasis. | strong |
| Alternating sides | `so-le` | Each line shoots out from behind its mask, alternating left and right, overshoots a touch and settles – no fade. | medium |
| Running band | `chay-ngang` | Each line becomes a band repeating itself; it runs in, brakes and stops with the phrase whole in its place, while the repeats on either side fade to a faint trail – alternate lines run in opposite directions. | medium |
| Press print | `in-xuong` | Each line appears in place as if pressed by a print block: a touch large, then settling to size – no bounce, no slide. | calm |
| Block reveal | `khoi-hop` | An accent-coloured block sweeps across each line, the text is clipped open right behind it, then the block retracts to the far side. | medium |
| Handwriting | `viet-tay` | Each line is uncovered left to right as if a pen were passing, longer lines take longer, one line after another. | calm |
| Centre open | `mo-giua` | Each line opens out from its centre, the text growing with a slight spring; two plain accent bars spring apart to the line's edges, then retract. | medium |
| Lead-word zoom | `tu-dau` | The first word holds huge at the centre for a beat, then shrinks into its place in the line while the remaining words push in from the right – a strong opener. | strong |
| Title to label | `thu-nhan` | The scene's label first shows big like a title mid-frame, holds a beat, then shrinks and flies to its label corner; the main content appears after it lands. | calm |
| Word roll | `cuon-tu` | The sentence stays still while one word slot rolls through a few alternatives and lands on the sentence's emphasised word in the accent colour; the slot resizes to each word. Alternatives come from the scene variable fxAlt ("good|cheap"). | medium |
| Type and correct | `go-sua` | The line is typed out; at the emphasised word a weaker word is typed first, the cursor blinks, it is deleted and the stronger word is typed in fast. The first word comes from the scene variable fxAlt. | medium |
| Odometer | `cuon-so` | Each digit is a 0–9 strip rolling to its target like an odometer, columns staggered; Vietnamese separators ("1.250", "4,8") stay fixed. Every number in the scene's main text rolls, the rest of the text rises in. | medium |

</details>

<details><summary><b>Transitions</b> – 18</summary>

| Effect | id | What you see | Strength |
|---|---|---|---|
| Hard cut | `cut` | The scene changes instantly. | calm |
| Dissolve | `dissolve` | The new scene fades in over the old one. | calm |
| Wipe up | `wipe-up` | The new scene opens from the bottom. | calm |
| Wipe down | `wipe-down` | The new scene opens from the top. | calm |
| Wipe left | `wipe-left` | The new scene opens from right to left. | medium |
| Wipe right | `wipe-right` | The new scene opens from left to right. | medium |
| Curtain | `wipe-center-x` | The new scene opens from the middle to both sides. | calm |
| Horizon | `wipe-center-y` | The new scene opens from the middle up and down. | calm |
| Iris | `iris` | The new scene opens from a circle in the middle of the frame. | medium |
| Slide up | `slide-up` | The new scene slides up over the old one. | medium |
| Slide across | `slide-left` | The new scene slides in from the right. | medium |
| Zoom in | `zoom` | The new scene settles from large to its true size. | strong |
| Flash | `flash` | A white flash on the cut. | strong |
| Colour band sweep | `dai-mau` | An accent-coloured sheet with an ink edge sweeps in from the left and covers the frame; the cut happens under it and the new scene is uncovered behind it as it carries on to the right. | medium |
| Closing doors | `khep-cua` | Two accent-coloured doors with ink rims close on the centre line, the scene changes behind them, and they open out to the sides. | medium |
| Louvre slats | `la-sach` | Eight accent-coloured horizontal slats turn flat one after another from the top, like louvres closing; the scene changes behind them and the slats turn on and vanish. | medium |
| Wipe with a leading bar | `quet-thanh` | The new scene wipes in from the bottom while an accent bar with an ink rule rides just ahead of the opening edge. | calm |
| Through the word | `xuyen-chu` | A giant heavy word is a window onto the next scene; the camera dives into one stroke of a letter until the new scene fills the frame. Long words fall back to their first letter. | strong |

</details>

<details><summary><b>Keyword marks</b> – 5</summary>

| Effect | id | What you see | Strength |
|---|---|---|---|
| Highlighter | `but-da` | An accent-coloured band sweeps left to right behind the *emphasised* word just as it is spoken – the word changes colour to stay readable. | calm |
| Underline | `gach-chan` | A hand-drawn pen line draws itself under the *emphasised* word, flicking up at the end. | calm |
| Circle | `khoanh` | A slightly tilted, more-than-one-turn hand-drawn ring draws itself around the *emphasised* word. | medium |
| Strike through | `gach-sua` | A hand-drawn line strikes through the *emphasised* word, which then fades back – for an old price, an old word, a correction. | calm |
| Arrow | `mui-ten` | A hand-drawn arrow draws itself from the free space nearby and points straight at the *emphasised* word. | medium |

</details>

<details><summary><b>Photo entrances</b> – 7</summary>

| Effect | id | What you see | Strength |
|---|---|---|---|
| Cover reveal | `che-mo` | An accent block sweeps over the photo and pulls away to reveal it; over text it becomes a thick band wiping across. | calm |
| Lights up | `sang-len` | The photo waits dimmed and desaturated, then lights up on its cue with a soft light sweep. | calm |
| Iris open | `mo-tron` | The photo opens in a circle growing from its focus point, an accent rim riding the edge. | calm |
| Parallax slide | `anh-luot` | The photo window opens from one side while the picture glides in slower than the frame, led by a thin accent edge. | calm |
| Before / after | `truoc-sau` | A 'before' version covers the photo; an accent seam with a handle slides in and rests midway. | calm |
| Stack and fan | `xep-chong` | Three to nine photos drop one by one onto a stack that gives a little on each landing, then deal out to their places (or fan out) and one is pulled forward while the rest dim. | medium |
| Three-step punch-in | `nhay-gan` | The photo jumps closer in three hard steps toward its focal point (1 → 1.35 → 1.8), one per beat, with a slow drift in between; optional flash on each step. | strong |

</details>

<details><summary><b>Landings</b> – 5</summary>

| Effect | id | What you see | Strength |
|---|---|---|---|
| Stamp | `dong-dau` | A stamp or seal presses down from above, twists to its resting angle, the ink darkens on contact and it sinks once – no bounce, no shake. | medium |
| Sticker / hang tag | `dan-nhan` | A sticker presses on from one corner and lies flat; or (hang) a tag lowers on its string and swings to rest like a damped pendulum. | calm |
| Pin | `ghim` | A pin in the style's accent colour presses onto a photo or card, its shadow tightening on contact, and the card nudges once. A map-marker form drops onto an exact spot. | medium |
| Photo toss | `nem-anh` | A print flies in from one side, turns and settles at a slight tilt, its shadow closing in as it lands. Several prints are dealt like cards, alternating sides. | medium |
| Slide in | `truot-vao` | A block – card, text strip or photo – slides in from beyond the frame edge and stops dead, no fade. Optional tilt on arrival; the «brake» form overshoots a few pixels and backs up (strong). | calm |

</details>

Building blocks for styles: Count-up · Filling ring · Growing columns · Line that draws · Milestones · Units lighting up · Value bars · Logo lock-up · Through-the-word opener.
<!-- /gen:fx -->

## Built-in helpers

The quiet work every style needs, written once and shared: fit text to a box (wrapping before shrinking), fit one
line, wait for fonts, read and count numbers in Vietnamese format, split lists and cue times, seeded randomness,
colour tones and contrast from one accent, and safe element builders. New styles call them instead of copying code.

## Rules

<!-- gen:rules -->
75 active rules in `RULES.md`. Every review note becomes a rule; `film_check`, `validate` and `qa` check them before and after rendering, so the same note never has to be given twice.

| Area | Rules |
|---|---:|
| Voice & narration | 7 |
| Captions | 4 |
| Visuals & style | 13 |
| Story & pacing | 10 |
| Script | 8 |
| Audio | 4 |
| Content & data | 4 |
| Footage | 1 |
| Library & templates | 4 |
| Styles | 7 |
| Checks before delivery | 3 |
| Machine load | 1 |
| Studio & onboarding | 9 |
<!-- /gen:rules -->

## Prerequisites

| Tool | Version | macOS | Linux |
|---|---|---|---|
| An agent: Claude Code, Codex or Antigravity | latest | – | – |
| Node.js | ≥ 22 | `brew install node@22` | nodejs.org or nvm |
| Python | ≥ 3.10 | `brew install python@3.12` | `apt install python3 python3-venv` |
| ffmpeg + ffprobe | any recent | `brew install ffmpeg` | `apt install ffmpeg` |
| Chrome or Chromium | any recent | google.com/chrome | `apt install chromium` |
| git, GitHub CLI (`gh`) | – | `brew install git gh` | `apt install git gh` |

Optional: an [ElevenLabs](https://elevenlabs.io) API key for voice-over and transcripts.

## Install

This README is the short human guide. **The real documentation is written for agents:** `AGENTS.md` (contract and
commands), `SKILL.md` (workflow), `RULES.md`, and the index `llms.txt`. Cutkit works in **Claude Code**, **Codex** and
**Antigravity**.

```bash
# Claude Code (plugin)
claude plugin marketplace add papaitvn/cutkit
claude plugin install cutkit@cutkit

# Any agent (Claude Code, Codex, Antigravity): clone, set up, link the skill
git clone https://github.com/papaitvn/cutkit.git ~/Workspace/cutkit   # not ~/cutkit: on macOS that is the same folder as the workspace ~/Cutkit
bash ~/Workspace/cutkit/scripts/setup.sh            # --agents claude,codex,agy (default: all detected), --with-media for demo videos

# Or with the skills CLI
npx skills add papaitvn/cutkit
```

`setup.sh` checks the prerequisites, creates `.venv`, runs `npm ci`, clones the pinned reference repos into `vendor/`,
creates your workspace `~/Cutkit` (`work/`, `brands/`, `.env.local`), and links the skill: `~/.claude/skills/cutkit` for
Claude Code, `~/.agents/skills/cutkit` for Codex and Antigravity. It never overwrites a real folder. For the Claude Code
plugin, open Claude Code and say *"set up cutkit"*; run it again after each plugin update. Antigravity can also install
the plugin directly (`agy plugin install`). Videos and client brands live in `$CUTKIT_HOME` (default `~/Cutkit`), never
inside the kit.

### Commands

| You want | Claude Code | Codex | Antigravity |
|---|---|---|---|
| Check the machine, install what is missing | `/cutkit:setup` | `$cutkit-setup` | `/cutkit-setup` |
| Footage folder + one sentence → film | `/cutkit:make-video` | `$cutkit-make-video` | `/cutkit-make-video` |
| Three styles with poster sheets | `/cutkit:styles` | `$cutkit-styles` | `/cutkit-styles` |
| Apply review notes to the last film | `/cutkit:revise` | `$cutkit-revise` | `/cutkit-revise` |
| Check a film before delivery | `/cutkit:check` | `$cutkit-check` | `/cutkit-check` |

Claude Code gets them from the plugin; `setup.sh` installs them for Codex (`~/.agents/skills/`) and Antigravity
(`~/.gemini/config/skills/`). Plain sentences work as well.

## Quick start

Open your agent (Claude Code, Codex or Antigravity) anywhere and say one sentence:

```
Dùng cutkit dựng short 45 giây từ thư mục ~/Videos/cong-trinh, thương hiệu _demo
```

```
Use cutkit to make a 45-second vertical short from ~/Videos/site-visit
```

Claude scans the footage, shows you a storyboard to approve, writes the script, lets you hear one line of the voice,
renders, checks its own output (`qa.py`), and opens the video. Tell it what you don't like; it fixes the video and adds
a rule to `RULES.md`.

## Templates

| Template | Engine | Format | Used for |
|---|---|---|---|
| `look-hf` (default for vertical) | HyperFrames | 9:16 | Vertical films built from a look (`looks/<id>/`) and the named effects |
| `doc-concrete-short` | Remotion | 16:9, 9:16 | Cinematic documentary: full-frame footage, slow camera, one idea per shot |
| `brand-film-wide` | Remotion | 16:9, 2–5 min | Premium editorial brand film: company profile, project film, year in review |

Each template folder has a `TEMPLATE.md` or `README.md`. All templates read the same contract (`PLAN_SCHEMA.md`;
look films also `looks/README.md`) and take colours, fonts, logo and contact details from `brand.json`.

### Remotion licence

The two Remotion templates use [Remotion](https://www.remotion.dev/license). Remotion is free for individuals and for
companies of up to 3 people. **Companies of more than 3 people need a Remotion company licence** before using these
templates commercially. The HyperFrames templates (`*-hf`) have no such requirement.

## Folder layout

```
cutkit/
├── AGENTS.md, llms.txt     agent contract and doc index (GEMINI.md points to AGENTS.md)
├── SKILL.md                 skill entry point (workflow)
├── RULES.md                 mandatory rulebook (every user note becomes a rule) + RULES-CHANGELOG.md
├── PLAN_SCHEMA.md           plan.json / brand.json contract
├── .claude-plugin/          Claude Code plugin.json + marketplace.json
├── .antigravity-plugin/     Antigravity plugin.json
├── scripts/                 Python pipeline: ingest, brainstorm, search, voice, words, beats, captions, cut,
│                            validate, render, qa, demo tools; setup.sh
├── looks/                   styles (one folder each) + _kit: shared kit and named effects
├── templates/               render templates (look-hf on HyperFrames, two on Remotion)
├── brands/_demo/            fictional sample brand (the only brand in the repo)
├── data/                    knowledge base CSVs (styles, hooks, transitions, music, …) + SOURCES.md
├── catalog/                 component catalog and demo media (from the release, --with-media)
├── demo-assets/             neutral stock footage list and licences (videos come from the release)
├── tests/                   unit tests: .venv/bin/python -m unittest discover -s tests
├── licenses/                third-party licence texts
└── vendor/                  third-party reference repos, cloned by setup.sh (not in git)
```

## Credits and licences

Cutkit Free is licensed under the Apache License 2.0 (see `LICENSE` and `NOTICE`). It builds on
[gl-transitions](https://github.com/gl-transitions/gl-transitions) (MIT),
[HyperFrames](https://github.com/heygen-com/hyperframes) (Apache-2.0), GSAP (standard licence),
[Remotion](https://www.remotion.dev) (Remotion License), SIL OFL fonts, and CC0 / CC BY 4.0 stock footage from
Wikimedia Commons. Details: `THIRD_PARTY_NOTICES.md`, `licenses/`, `data/SOURCES.md`, `demo-assets/stock/LICENSES.md`.
