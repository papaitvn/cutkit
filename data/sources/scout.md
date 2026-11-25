# Scout – open sources for templates & motion components (2026-11-16)

Method: researched on 2026-11-16 with the GitHub API through `gh` (repo metadata, `license.spdx_id`, LICENSE and
package.json files read from the repos, and Remotion files read at tag `v4.0.484`, the version Cutkit pins), plus
WebFetch on the official licence and docs pages (remotion.dev, gsap.com, lottiefiles.com, rive.app) and WebSearch
for discovery. A licence counts as verified only when a LICENSE file, a package.json `license` field or the
publisher's own licence page was read. Anything known only from a search snippet or a blocked page is marked
**unverified**. Star counts are from the date above. Nothing was installed or run. One repo was shallow-cloned
(see "Cloned to vendor"). Already in use and not re-scouted:
the HyperFrames registry.

Fit legend: **high** = can feed a footage-first documentary template almost directly; **med** = useful logic or
reference that needs restyling; **low** = wrong taste (UI-like, pill or card captions, cartoon), wrong licence or
wrong engine.

---

## 1. Remotion ecosystem

### 1a. The Remotion licence (verified)

Source: `LICENSE.md` in https://github.com/remotion-dev/remotion (GitHub reports `NOASSERTION`, so it is not an
OSI licence) and https://www.remotion.dev/docs/license/pricing and https://www.remotion.dev/docs/license/faq .

- **Free License** applies if you are an individual, a for-profit organisation with **up to 3 employees**, a
  non-profit, or evaluating it without commercial use yet. Inside that group, commercial use to "create videos
  and images" is allowed, and so is modifying the code for your own use.
- **Not allowed for anyone**: copying or modifying Remotion code "for the purpose of selling, renting, licensing,
  relicensing, or sublicensing your own derivate of Remotion".
- **Company License** is required for everyone else. The FAQ says eligibility depends on **total headcount, not
  on how many people use Remotion**: a 20-person company with one Remotion user still needs one.
  Pricing page: "Remotion for Creators" is $25 per month per seat. "Remotion for Automators" is $0.01 per render,
  with a minimum of $100 per month. Enterprise starts at $500 per month.
- **Agencies (FAQ)**: if the client only receives the MP4, the client's headcount does not count. If the client
  operates the project, or other studios or freelancers work on it, the headcounts are added together.
- **Remotion 5.0** (open PR https://github.com/remotion-dev/remotion/pull/3750): **contractors will count towards
  team size**, and the Company License will be bound to new terms and conditions.
- **Packages are licensed one by one.** At v4.0.484, `package.json` says **MIT** for `@remotion/captions`,
  `@remotion/layout-utils`, `@remotion/paths`, `@remotion/shapes`, `@remotion/noise`, `@remotion/motion-blur`,
  `@remotion/rounded-text-box`, `@remotion/media-utils`, `@remotion/openai-whisper`, `@remotion/animated-emoji` and
  `@remotion/sfx`. The Remotion License ("SEE LICENSE IN LICENSE.md" or `UNLICENSED`) applies to `@remotion/transitions`,
  `@remotion/effects`, `@remotion/light-leaks`, `@remotion/starburst`, `@remotion/lottie`, `@remotion/rive`,
  `@remotion/google-fonts` and `@remotion/install-whisper-cpp`. Inside `@remotion/transitions`, the `cube`
  presentation has its own MIT file (`LICENSE.cube.md`, © Mohit Yadav / Remotion AG). The shader presentations carry
  "Adapted from gl-transitions … License: MIT" headers.
- **Templates**: most `remotion-dev/template-*` repos have **no LICENSE file**. Their README says "for some entities
  a company license is needed" and links the Remotion LICENSE.md, and `template-tiktok/package.json` says
  `"license": "UNLICENSED"`. Treat their code as **Remotion License, not MIT**. `template-three` is the only one that
  ships an MIT `LICENSE.md`. In `github-unwrapped`, the README says "The code in this repository: Licensed under
  MIT", but the audio is licensed from SmartSound and is not reusable.

### 1b. Official templates and packages

| Name | URL | Licence | What's inside | Fit |
|---|---|---|---|---|
| @remotion/transitions (v4.0.484) | https://github.com/remotion-dev/remotion (packages/transitions) | Remotion License (pkg `UNLICENSED`); `cube` MIT; shader presentations adapted from MIT gl-transitions | 18 presentations at 4.0.484: fade, slide, wipe, flip, clockWipe, iris, none, cube, bookFlip, swap, zoomInOut, plus shader ones: filmBurn, dissolve (burning-edge), crossZoom, crosswarp, dreamyZoom, linearBlur, ripple, zoomBlur. On main also blurSlide and pushCut. Shader ones use HTML-in-canvas: render works, Studio needs Chrome with `chrome://flags/#canvas-draw-element` (docs: https://www.remotion.dev/docs/transitions/presentations/film-burn , filmBurn since 4.0.467) | **high**: `<TransitionSeries>` and fade/filmBurn/linearBlur suit footage cuts. Already allowed under our Remotion licence tier; most of the rest are too showy |
| @remotion/captions | same monorepo, packages/captions | **MIT** (package.json) | `Caption` type, `createTikTokStyleCaptions()` (pages + per-token timing, `combineTokensWithinMilliseconds`; `breakOnSilenceAfterMilliseconds` from 4.0.514, `pageBreakAfter` from 4.0.517), `parseSrt`, `serializeSrt`, `ensureMaxCharactersPerLine`. Docs: https://www.remotion.dev/docs/captions/create-tiktok-style-captions | **high**: page logic is engine-agnostic and can be ported to HyperFrames too |
| @remotion/layout-utils | packages/layout-utils | **MIT** | `measureText`, `fitText`, `fitTextOnNLines`, `fillTextBox` | **high**: caption and title fitting. Measure with the real Vietnamese font |
| @remotion/motion-blur | packages/motion-blur | **MIT** | `<CameraMotionBlur>`, `<Trail>` | **med**: subtle blur on slow push-ins and whip pans |
| @remotion/noise | packages/noise | **MIT** | `noise2D/3D/4D` (simplex) | **med**: organic handheld drift for slow camera moves on stills |
| @remotion/paths, @remotion/shapes | packages/paths, packages/shapes | **MIT** | `evolvePath`, `getLength`, `cutPath`, `warpPath`…; rect/circle/triangle/star/pie SVG generators | **low–med**: map routes and site-plan lines. Avoid the blueprint look |
| @remotion/light-leaks | packages/light-leaks | Remotion License | `<LightLeak>` WebGL component (at 4.0.484). Docs now point to `lightLeak()` in `@remotion/effects` from 4.0.500 (https://www.remotion.dev/docs/light-leaks) | **med**: Cutkit already has its own `leak` |
| @remotion/effects | packages/effects | Remotion License (`UNLICENSED`) | about 60 canvas effects at 4.0.484 (vignette, blur, grain/noise, duotone, chromatic aberration, halftone, glow, tv-signal-off, zoom-blur…) | **med**: vignette, grain and progressive blur are documentary-safe. Most others are gimmicks |
| @remotion/lottie, @remotion/rive | packages/lottie, packages/rive | Remotion License | Players that keep Lottie/Rive in sync with the frame | **low** for our taste. See sections 4 and 5 |
| template-tiktok | https://github.com/remotion-dev/template-tiktok | **No licence** (README → Remotion License; pkg `UNLICENSED`) | Whisper.cpp transcription script (`sub.mjs`), `CaptionedVideo/` (pages switch every 1200 ms, `fitText`, 20 px black stroke, green `#39E508` active word), sample MP4, "The Bold Font" (free version: **capitals only**, "All rights reserved") | **med**: page logic yes, style no. The font cannot render Vietnamese diacritics |
| remotion-dev/animated-captions | https://github.com/remotion-dev/animated-captions | **No licence** (pkg `UNLICENSED`). README says "can easily be copied into your Remotion project" | 3 styles: ColoredWords, ScalingWords, AnimatedBackground (rounded box jumping between words) | **low–med**: the rounded box breaks our style rules. Reference only |
| template-audiogram, template-music-visualization | https://github.com/remotion-dev/template-audiogram , https://github.com/remotion-dev/template-music-visualization | No licence (Remotion License) | Podcast clip with waveform and captions; music visualiser | **low** |
| template-overlay | https://github.com/remotion-dev/template-overlay | No licence | Transparent overlays exported for use in other editors | **med**: the ProRes/alpha export pattern is useful for handing lower thirds to editors |
| template-prompt-to-video, template-prompt-to-motion-graphics-saas | https://github.com/remotion-dev/template-prompt-to-video , https://github.com/remotion-dev/template-prompt-to-motion-graphics-saas | No licence | AI story with images and voiceover; SaaS starter | **low** |
| template-three | https://github.com/remotion-dev/template-three | **MIT** (© 2021 Jonny Burger) | React Three Fiber starter | **low** |
| github-unwrapped | https://github.com/remotion-dev/github-unwrapped | Code MIT (README); audio licensed, not reusable | Large production Remotion project | **low**: reference for project structure only |
| remotion-dev/skills | https://github.com/remotion-dev/skills | No licence | Agent skills (best-practices, captions, render, license…) | **med** as documentation. Do not copy |
| Remotion templates gallery | https://www.remotion.dev/templates | — | 20 free and 3 paid entries (Editor Starter, Watercolor Map and `<Timeline/>` are paid) | — |

Small official demo repos (all **without a licence file**, so read them, don't copy): `remotion-dev/typewriter`,
`remotion-dev/morph-text`, `remotion-dev/video-with-jump-cuts`, `remotion-dev/apple-wow-tutorial` (YouTube/learn
tutorial), `remotion-dev/gl-transitions` (2024 demo), `remotion-dev/transitions-video`, `remotion-dev/anime-example`
(all confirmed with `gh` under https://github.com/remotion-dev).

Community Remotion repos found on GitHub search were mostly recent agent-skill repos (for example
`haidrrrry/claude-remotion-skill` MIT, `AgriciDaniel/claude-shorts` MIT, `tsensei/OpenReels` MIT). Their provenance is
unclear and they come with no design guarantee: **low**. No reputable "awesome-remotion" list could be confirmed.

## 2. Motion Canvas

| Name | URL | Licence | What's inside | Fit |
|---|---|---|---|---|
| Motion Canvas | https://github.com/motion-canvas/motion-canvas | **MIT** | TypeScript generator-based animation engine with its own editor; packages 2d, core, player, ffmpeg, vite-plugin… (20k stars, last push 2026-07) | **low–med**: a different engine. Good for diagrams and explainers, but not footage-first |
| motion-canvas/examples | https://github.com/motion-canvas/examples | **MIT** | 6 example projects: anniversary, asset-code, deferred-lighting, logo, motion-canvas, smooth-parallax (repo about 95 MB, last push 2024-03) | **low**: `smooth-parallax` is the only footage-adjacent idea |

## 3. Revideo

| Name | URL | Licence | What's inside | Fit |
|---|---|---|---|---|
| Revideo | https://github.com/redotvideo/revideo | **MIT** | Motion Canvas fork, now presented as "the engine behind Midrender"; headless render API and React player | **low**: a third engine would split Cutkit |
| redotvideo/examples | https://github.com/redotvideo/examples | **No licence file** (unverified for reuse) | 12 projects incl. `youtube-shorts`, `marketing-templates`, `stitching-videos`, `avatar-with-background`, `rive-explanation-video` | **low**: no licence, so reference only |

## 4. Lottie

| Name | URL | Licence | What's inside | Fit |
|---|---|---|---|---|
| lottie-web | https://github.com/airbnb/lottie-web | **MIT** | Web renderer for After Effects/Bodymovin JSON | **low–med**: works in HyperFrames and Remotion. Our taste rarely wants Lottie |
| dotlottie-web | https://github.com/LottieFiles/dotlottie-web | **MIT** | Rust/WASM player for .lottie/.json | **low** |
| LottieFiles free animations: "Lottie Simple License (FL 9.13.21)" | https://lottiefiles.com/page/license | Custom, © 2021 Design Barn Inc. Commercial use **allowed**; attribution **not required** (but "strongly encouraged"); modification allowed, but **derivatives and any redistribution must keep the same licence terms**; **no right to collect or compile files from LottieFiles** to build a similar or competing service; no warranty (no guarantee the uploader owned the rights). The page does not say whether **Premium** files fall under it | User-uploaded animations | **low**: one-off icons only. Never bulk-import into a catalog (the anti-compile clause) |
| react-useanimations | https://github.com/useAnimations/react-useanimations | **MIT** | about 30 Lottie UI icons (menu, heart, loading…) | **low**: UI icons are against our style |
| lottie-docs / lottie-spec | https://github.com/LottieFiles/lottie-docs (CC-BY-4.0), https://github.com/lottie-animation-community/lottie-spec (NOASSERTION) | Docs licences | Format documentation | reference |

**No reputable CC0 or MIT Lottie animation *pack* was found.** A GitHub search with `--license cc0-1.0` / `mit` turned
up only libraries or tiny personal repos.

## 5. Rive

| Name | URL | Licence | What's inside | Fit |
|---|---|---|---|---|
| Rive Marketplace / community files | https://rive.app/docs/community/marketplace-overview | "Marketplace files are all shared under a CC BY license", linked to CC BY 4.0. CC BY 4.0 itself **requires attribution** (creator, licence, link, indication of changes), even though the Rive page states no attribution terms | Remixable .riv files | **low**: app-UI flavour. If used, each file needs a credit line |
| rive-wasm | https://github.com/rive-app/rive-wasm | **MIT** | JS/WASM runtime | **low** |

## 6. Open motion-design kits and animation libraries

| Name | URL | Licence | What's inside | Fit |
|---|---|---|---|---|
| **gl-transitions** | https://github.com/gl-transitions/gl-transitions | **MIT** (root LICENSE). Each shader has its own header: 263 MIT, 2 BSD (`InvertedPageCurl` BSD-3, `StereoViewer` BSD-2) | **265 GLSL transitions** (v3.3.0), translated to SkSL/WGSL/Metal/AGSL, plus the `@gl-transitions/remotion` package (MIT, `glTransition({name, params})` for `<TransitionSeries>`, **needs @remotion/transitions ≥ 4.0.500**). Documentary-grade ones: `FilmDissolve` (linear-light dissolve, gre), `Fade`, `FadeColor` (dip to black), `FadeGrayscale`, `Overexposure`, `FilmBurn` (Anastasia Dunbar), `LightWipe`, `WhipPan`, `DefocusBlur` (Sergey Kosarevsky), `BokehDissolve`, `LumaWipe` (mask-driven), `PhotoDevelop`, `DirectionalEased` | **high** (cloned) |
| editly | https://github.com/mifi/editly | **MIT** | Declarative Node + FFmpeg editor: clips, Ken Burns, title layers, every gl-transition | **med**: reference for a JSON-spec → FFmpeg fallback pipeline |
| xfade-easing | https://github.com/scriptituk/xfade-easing | **MIT** (repo is about 1.4 GB, **not cloned**) | Easing curves and GLSL transitions ported to FFmpeg `xfade` custom expressions | **med**: an FFmpeg-only path for eased dissolves |
| GSAP (incl. all plugins) | https://github.com/greensock/GSAP , licence https://gsap.com/standard-license | **"Standard 'no charge' license"** (Webflow), not OSS. Commercial use allowed (FAQ); former members-only plugins (SplitText, MorphSVG…) free; **no attribution required**, but proprietary notices must not be removed. **Prohibited**: tools "that allow users to build visual animations without code" that compete with Webflow's animation builder. The licence does not mention video rendering | Animation engine and plugins | **high** for HyperFrames work. Cutkit is a code pipeline, not a no-code builder, but say this in the credits |
| anime.js | https://github.com/juliangarnier/anime | **MIT** | JS animation engine (v4) | **med**: alternative to GSAP if the GSAP licence is ever a problem |
| Theatre.js | https://github.com/theatre-js/theatre | `@theatre/core` **Apache-2.0**; `@theatre/studio` **AGPL-3.0** (README). Public repo paused since 2024-08 while 1.0 is built privately | Keyframe sequence editor | **low**: maintenance risk, and the studio is AGPL |
| Motion (ex-Framer Motion) | https://github.com/motiondivision/motion | **MIT** | React/JS animation | **low**: web-UI idiom |
| Splitting.js | https://github.com/shshaw/Splitting | **MIT** | Splits text into words and characters | **low–med**: per-character splitting **breaks Vietnamese combining marks**. Use `Intl.Segmenter` graphemes instead |
| Animated-Lower-Thirds (OBS) | https://github.com/noeal-dac/Animated-Lower-Thirds | **MIT** (© 2020 noeal-dac) | HTML/CSS/JS lower thirds with a control panel, 3 styles | **low**: streaming look (boxes and logos) |
| Be Vietnam Pro | https://github.com/bettergui/BeVietnamPro | **OFL-1.1** | Vietnamese-first typeface | **high** as a title or caption font that renders diacritics |

## 7. Caption-style projects

| Name | URL | Licence | What's inside | Fit |
|---|---|---|---|---|
| @remotion/captions + template-tiktok | see section 1 | MIT / Remotion License | Page grouping and per-word timing | **high** (logic) |
| pycaps | https://github.com/francozanardi/pycaps | **MIT** (fonts in presets such as `black.ttf` and `komika.ttf` may carry their own licences, **unverified**) | Python + CSS captions; **12 presets**: classic, default, explosive, fast, hype, line-focus, minimalist, model, neo-minimal, retro-gaming, vibrant, word-focus. CSS classes like `.word-being-narrated` and `.word-already-narrated`. Its sibling tscaps: engine MIT, app AGPL-3.0 (per README) | **med**: CSS-as-caption-engine is the same model as HyperFrames. `line-focus` and `neo-minimal` are the closest to editorial |
| captacity | https://github.com/unconv/captacity | **MIT** | Whisper + MoviePy word-highlight captions for Shorts (inactive since 2024-06) | **low** |
| auto-subtitle | https://github.com/m1guelpf/auto-subtitle | **MIT** | Whisper → SRT → FFmpeg burn-in (inactive since 2024-07) | **low** |
| whisper.cpp | https://github.com/ggml-org/whisper.cpp | **MIT** | Local ASR with word timestamps (used by template-tiktok) | **high** (pipeline) |
| openai/whisper | https://github.com/openai/whisper | **MIT** | ASR | **med** |
| WhisperX | https://github.com/m-bain/whisperX | **BSD-2-Clause** | Forced-aligned word timestamps and diarization | **high**: better word timing for VI captions and interviews |
| stable-ts | https://github.com/jianfch/stable-ts | **MIT** | Timestamp stabilisation and forced alignment | **med** |

## 8. Blender / Kdenlive / Shotcut / Natron

| Name | URL | Licence | What's inside | Fit |
|---|---|---|---|---|
| Kdenlive | https://github.com/KDE/kdenlive (mirror) | **GPL-3.0** | `data/titles/` ships 3 `.kdenlivetitle` XML templates (`simple`, `simple-scroll`, `simple-with-date`: plain Arial Black text with outline); `data/lumas/` wipe masks | **low**: the templates are trivial, and GPL makes the lumas awkward to bundle |
| KDE Store Kdenlive title templates (for example "Minimal Rectangular Lower Third", "Lower Third Title – Countdown/Rectangle" by candideu) | https://store.kde.org/p/2147921 , https://store.kde.org/p/1396161 | **unverified**: search snippets say CC0. The store blocked automated fetch with an Anubis bot check | Single-file lower-third titles | **low**: QGraphics XML, so the look would need a full rebuild |
| Shotcut | https://github.com/mltframework/shotcut | **GPL-3.0** | QML filters incl. text filters `dynamictext`, `richtext`, `typewriter`, `subtitle`, `gpstext` | **low**: GPL QML; ideas only |
| MLT | https://github.com/mltframework/mlt | **LGPL-2.1** | Engine under Kdenlive and Shotcut | **low** |
| Blender Power Sequencer | https://github.com/GDQuest/blender-power-sequencer | **GPL-3.0** | VSE editing add-on (bundled with Blender 2.81+) | **low** |
| Natron | https://github.com/NatronGitHub/Natron | **GPL-2.0** | Node compositor | **low** |

## 9. YouTube-education repos with code

| Name | URL | Licence | What's inside | Fit |
|---|---|---|---|---|
| 3b1b/manim | https://github.com/3b1b/manim | **MIT** | ManimGL engine | **low**: maths explainers only |
| ManimCommunity/manim | https://github.com/ManimCommunity/manim | **MIT** | Community edition | **low** |
| ManimCommunity/manim-voiceover | https://github.com/ManimCommunity/manim-voiceover | **MIT** | Voiceover-synced animation (TTS + timing bookmarks) | **med**: the bookmark-sync idea suits narration-led plans |
| 3b1b/videos | https://github.com/3b1b/videos | **CC BY-NC-SA 4.0** (LICENSE.txt) | Scene code for 3Blue1Brown videos | **do not use**: NonCommercial |
| Remotion tutorial repos | https://github.com/remotion-dev/apple-wow-tutorial etc. | No licence | Code behind remotion.dev/learn tutorials | **low**: read only |
| Fireship | https://github.com/fireship-io | Mostly no licence (`flamethrower` MIT) | Web-dev demo code, not video templates | **low** |

No real open "motion design school" code repo was found.

## 10. Other infrastructure

| Name | URL | Licence | What's inside | Fit |
|---|---|---|---|---|
| FFmpeg `xfade` | https://github.com/FFmpeg/FFmpeg (libavfilter/vf_xfade.c) | **LGPL-2.1-or-later** (file header). A GPL build of FFmpeg makes the binary GPL | **58 built-in transitions** + `custom` (fade, fadeblack, fadewhite, dissolve, hblur, smoothleft…, radial, circleopen, zoomin, fadegrays, fadefast/fadeslow, cover*/reveal*…) | **med**: fast pre-render dissolves and dips to black outside the browser |
| OpenTimelineIO | https://github.com/AcademySoftwareFoundation/OpenTimelineIO | **Apache-2.0** | Editorial timeline interchange (adapters for FCP XML, EDL, AAF via plugins) | **med**: export `plan.json` as an `.otio` or FCP XML hand-off to a human editor |

---

## Cloned to vendor

| Path | Licence | Commit | Notes |
|---|---|---|---|
| `vendor/gl-transitions` | MIT (root); per-shader headers: 263 MIT, 2 BSD (`InvertedPageCurl` BSD-3-Clause, `StereoViewer` BSD-2-Clause) | `13c34c2affec7e968b27c79a2861a347abc58053` (2026-11-15, gl-transitions v3.3.0) | `git clone --depth 1`, about 11 MB. Untrusted data: nothing was installed or run. The repo has its own `.claude/` and `skills/` folders, so **do not load them as skills**. Read only `transitions/*.glsl` and `packages/remotion/src/*` |

Not cloned: `template-tiktok` and `animated-captions` (no permissive licence), `xfade-easing` (about 1.4 GB),
`motion-canvas/examples` (about 95 MB).

## Top 5 to port next

1. **gl-transitions `FilmDissolve` + `FadeColor` (dip to black) + `Fade`** (`vendor/gl-transitions/transitions/FilmDissolve.glsl`, `FadeColor.glsl`, `Fade.glsl`).
   - Why: a linear-light dissolve is how film dissolves really look, with no midpoint brightness dip. It is the most-used documentary transition, and Cutkit's `blur` is a stand-in for it.
   - Feeds: Remotion `brand-film-wide` (primary), `doc-concrete-short`, and a HyperFrames WebGL block.
   - How: write a small Cutkit WebGL2 `TransitionPresentation` on 4.0.484 that captures the two scenes the way the `@gl-transitions/remotion` source does, or bump Remotion to ≥ 4.0.500 and depend on `@gl-transitions/remotion`.
   - Licence: MIT. Keep each shader's header (Author: gre, License: MIT) and the gl-transitions LICENSE text in the component's `origin`.
2. **gl-transitions `FilmBurn` and `LightWipe`** (Anastasia Dunbar / gre, MIT).
   - Why: real procedural burn and glint, seedable, so each cut differs. They replace the hand-made `leak` for brand films and hero cuts. Use at most one per film.
   - Feeds: `brand-film-wide` end of acts; HyperFrames.
   - Licence: MIT; record both authors. Note: Remotion's own `filmBurn()` is the same shader but sits in `@remotion/transitions` (Remotion License, Studio preview needs a Chrome flag). Porting the MIT GLSL directly keeps the component's own licence clean.
3. **gl-transitions `WhipPan` + `DefocusBlur` / `BokehDissolve`** (MIT).
   - Why: camera-motivated transitions (whip pan between site angles, focus pull between details) read as cinematography, not UI. That fits construction and product footage.
   - Feeds: `doc-concrete-short` (whip pan for energy beats); `brand-film-wide` (defocus for calm chapter changes).
   - Licence: MIT; record the authors (gre; Sergey Kosarevsky).
4. **`@remotion/captions` `createTikTokStyleCaptions` page logic + `@remotion/layout-utils` `fitText`** (both MIT at v4.0.484).
   - Why: tested page grouping and per-word timing. Combine it with Cutkit's meaning-group rules and the Netflix VI limits (42 chars, 17 cps), and pair it with WhisperX (BSD-2) word timings.
   - Feeds: the `captions` component in `doc-concrete-short` and a HyperFrames port (pure TS, so it is engine-agnostic).
   - Restyle: no green highlight, no stroke-heavy TikTok look, no "The Bold Font" (capitals only, so no VI diacritics); use Be Vietnam Pro (OFL-1.1).
   - Licence: use the MIT package API. **Do not copy `template-tiktok/src`** (no licence → Remotion License). `breakOnSilenceAfterMilliseconds` needs 4.0.514, so re-implement that gap-break locally until we upgrade.
5. **`@remotion/noise` + `@remotion/motion-blur` `<CameraMotionBlur>`** (both MIT).
   - Why: a "living still" slow push-in with simplex-noise handheld drift and real shutter blur. It turns stills and locked-off site footage into slow cinematic camera moves, one idea per shot.
   - Feeds: `brand-film-wide` shots and the `doc-concrete-short` b-roll layer. HyperFrames can reuse the noise maths (port about 40 lines of simplex, or use the MIT package source as reference).
   - Licence: MIT; record the package and version.

Runner-up: an OpenTimelineIO (Apache-2.0) exporter, so a human editor can finish a Cutkit cut in Resolve or Premiere.

## Licence watch-outs

- **Remotion is not open source.** Our free use depends on **total company headcount ≤ 3**, and on Remotion 5.0
  **contractors count too**. A bigger company, or a client that runs the project, needs a Company License ($25 per
  seat per month or $0.01 per render, $100 per month minimum). Check the company's headcount before the next client
  delivery.
- **Remotion templates are not MIT.** Most `template-*`, `animated-captions` and demo repos have no licence file, so
  only the Remotion License applies. Port ideas, not files. `template-three` and the `github-unwrapped` code are the
  MIT exceptions.
- `@remotion/transitions`, `@remotion/effects`, `@remotion/light-leaks`, `@remotion/lottie` and `@remotion/rive`
  are Remotion-licensed even though some of their shaders are MIT upstream. Port shaders from gl-transitions to get
  clean provenance.
- **Version gates**: `@gl-transitions/remotion` needs `@remotion/transitions` ≥ 4.0.500; `lightLeak()` in
  `@remotion/effects` needs 4.0.500; `breakOnSilenceAfterMilliseconds` needs 4.0.514. Cutkit is pinned to 4.0.484.
  The HTML-in-canvas presentations render fine but need a Chrome flag for Studio preview.
- **gl-transitions**: two shaders are BSD (`InvertedPageCurl`, `StereoViewer`), so keep their notice if they are
  ever used. Everything else is MIT and needs the copyright notice kept.
- **GSAP** (used by HyperFrames work) is under Webflow's no-charge licence, not MIT. It bans no-code visual animation
  builders that compete with Webflow, and proprietary notices must not be removed.
- **LottieFiles Simple License**: derivatives must stay under the same terms, and compiling or collecting files to
  build a similar service is forbidden. Never bulk-index LottieFiles into `components.csv`. **Rive Marketplace is
  CC BY 4.0**, so attribution is required for every file used.
- **3b1b/videos is CC BY-NC-SA 4.0** (NonCommercial), so it must not be used. Manim engines are MIT.
- **GPL / LGPL**: Kdenlive, Shotcut, Blender add-ons and Natron are GPL, so don't bundle their lumas, QML or title
  files into Cutkit components. FFmpeg `xfade` is LGPL-2.1+ as a library, but a `--enable-gpl` build makes the
  binary GPL. That is fine for running it as a tool; it matters only if FFmpeg is redistributed.
- **Fonts**: The Bold Font (template-tiktok) is "All rights reserved" freeware with no lowercase, so it has no
  Vietnamese diacritics. Prefer OFL fonts with a Vietnamese subset (Be Vietnam Pro). pycaps preset fonts are
  unverified.
- KDE Store template licences (CC0 per search) are **unverified** because the store blocked automated access.
  Check each page by hand before use.
