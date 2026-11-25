## Styles (`styles.csv`) and typography (`typography.csv`)

Researched 2026-11-16. Rows are in our own words. Grade, timing and pace numbers are Cutkit working values. They come from three places: the code of Cutkit's own templates (measured), the cited specs and docs (motion durations and easings, flash limits, contrast), and common grading practice. They are starting points to tune by eye, not standards. Any channel, film or brand named in `references` is a style descriptor only. Nothing from them is copied, and no client or brand assets are used.

Every URL below either returned HTTP 200 to a direct request on 2026-11-16 or is marked otherwise. None was made up.

### How the fonts were verified

For each family we downloaded `METADATA.pb` from the google/fonts repository (`https://raw.githubusercontent.com/google/fonts/main/<ofl|apache|ufl>/<family>/METADATA.pb`) and read its `subsets:` lines and its `license:` field. A family went into `typography.csv` only if it lists `subsets: "vietnamese"`. Each row's `sources` links to the METADATA.pb of every family in the row. We also requested each row's `source` URL (a Google Fonts CSS2 API URL) and checked that it returns CSS with a `/* vietnamese */` block. All 29 do.

Checked and **has** the Vietnamese subset (about 100 families). The ones used in the CSV are Be Vietnam Pro, Inter, JetBrains Mono, Plus Jakarta Sans, Space Mono, Fraunces, Archivo, Archivo Narrow, Patrick Hand, Playfair Display, Source Sans 3, Source Serif 4, Cormorant Garamond, Montserrat, Barlow, Barlow Condensed, IBM Plex Sans, IBM Plex Mono, Oswald, Roboto, Roboto Mono, Roboto Slab, Anton, Big Shoulders Display, Lora, Nunito, Open Sans, Space Grotesk, Chakra Petch, Exo 2, Old Standard TT, Cousine, Prata, Lato, Yeseva One, Josefin Sans, Unbounded, Manrope, Bricolage Grotesque, Lexend, Noto Serif Display, Noto Sans, Newsreader, Alfa Slab One, Fira Sans, Baloo 2, Quicksand, Dancing Script, Kanit, Saira and Saira Condensed.

Checked and has **no** Vietnamese subset, so never use these for Vietnamese text: **Poppins, Bebas Neue, DM Sans, DM Serif Display, Instrument Serif, Bodoni Moda, Sora, Archivo Black, Caveat, Courier Prime, Special Elite, Orbitron, Rajdhani, Fira Code, Libre Baskerville, Sofia Sans** (all three widths). Two of these matter in practice:
- `fraunces-archivo-explainer` uses Patrick Hand instead of **Caveat**.
- Common web pairings rely heavily on **Poppins** and DM Sans, so they cannot be reused for Vietnamese as they are.

Licences come from `license:` in METADATA.pb. Every family is OFL-1.1 except Roboto Slab, which is Apache-2.0.

| Source | URL | Used for |
|---|---|---|
| google/fonts repository (METADATA.pb per family) | https://github.com/google/fonts | Vietnamese subset, licence, weights and variable axes for every typography row |
| Google Fonts, filtered to the Vietnamese subset | https://fonts.google.com/?subset=vietnamese | Cross-check of which families serve Vietnamese |
| Google Fonts CSS2 API | https://developers.google.com/fonts/docs/css2 | Format of the `source` URLs (`family=…:wght@…&display=swap`) |
| Google Fonts guide (onboarding, glyph sets) | https://googlefonts.github.io/gf-guide/ | What a subset declaration in METADATA.pb means |
| SIL Open Font License | https://openfontlicense.org/ | OFL terms: free to embed in video and to bundle, but a font may not be sold on its own |
| Apache License 2.0 | https://www.apache.org/licenses/LICENSE-2.0 | Roboto Slab |
| Cutkit `captions.csv` (rows `font-size`, `vietnamese-diacritics-room`) | local | Caption minimums: 52-60 px documentary and 64-76 px punchy caps on 1080x1920; marks blur below about 44 px; line-height 1.25-1.35 |
| Cutkit brands (`brands/_demo`) | local | Be Vietnam Pro Black, ExtraBold and Medium as the current default |

### Cutkit's own templates (measured from code)

| Source | Used for |
|---|---|
| `templates/doc-concrete-short` (TEMPLATE.md, `src/overlays/Overlays.tsx`, `src/overlays/EndCard.tsx`) | `cinematic-documentary`: contrast 1.07 and saturation 0.88; grain 0.05 refreshed every 2 frames; vignette 0.30 from 0.5; text entrance on bezier(0,0,0.2,1) over about 21 frames; title demote of 22 frames hold plus 26 frames on bezier(0.6,0,0.18,1); limits of 3 full-frame hits and 2 light effects; the transitions it supports |

**Overshoot percentages** for GSAP `back.out(s)` were computed from the standard back-ease formula f(t) = 1 + (s+1)(t−1)³ + s(t−1)². Its peak overshoot is 4s³ / (27(s+1)²):
- s = 1.0 gives 3.7%
- s = 1.2 gives 5.3% (chac-chan)
- s = 1.5 gives 8.0%
- s = 1.70158 (the classic default) gives 10.0%
- s = 2.2 gives 15.4% (nang-luong). The comment in ml.js says "~20%", which overstates it.

### Motion design references

| Source | URL | Status | Used for |
|---|---|---|---|
| IBM Carbon Design System, motion overview | https://carbondesignsystem.com/elements/motion/overview/ | fetched | Productive vs expressive motion. Durations of 70, 110, 150, 240, 400 and 700 ms. Curves: standard productive cubic-bezier(0.2,0,0.38,0.9), expressive (0.4,0.14,0.3,1), entrance (0,0,0.38,0.9) and (0,0,0.3,1). Used for the corporate, tutorial, annual-report and data rows |
| Carbon, choreography | https://carbondesignsystem.com/elements/motion/choreography/ | 200 | Stagger and sequencing idea (the first element in is the most important) |
| GSAP eases | https://gsap.com/docs/v3/Eases/ | fetched | Names of the eases used (power1-4, expo, back, sine, steps) |
| GSAP SplitText | https://gsap.com/docs/v3/Plugins/SplitText/ | 200 | Per-word and per-character staggers in the kinetic type row |
| Remotion `spring()` | https://www.remotion.dev/docs/spring | fetched | Defaults are mass 1, damping 10, stiffness 100. Raise damping to remove bounce (warm-lifestyle) |
| School of Motion: Intro to the Graph Editor in After Effects | https://www.schoolofmotion.com/tutorials/intro-to-the-graph-editor-in-after-effects/ | 200 | Easing and speed-graph practice behind the "no symmetric linear moves" guidance |
| School of Motion: Kinetic Typography in After Effects, part 1 | https://www.schoolofmotion.com/tutorials/kinetic-typography-after-effects-part-1 | 200 | Kinetic-typography row (type as the picture, beat-synced word changes) |
| Wikipedia: Twelve basic principles of animation; Motion graphics; Kinetic typography | https://en.wikipedia.org/wiki/Twelve_basic_principles_of_animation · https://en.wikipedia.org/wiki/Motion_graphics · https://en.wikipedia.org/wiki/Kinetic_typography | 200 | Background terms (slow in/out, overshoot, follow-through) |
| W3C WCAG 2.1, 1.4.3 Contrast (Minimum) | https://www.w3.org/TR/WCAG21/#contrast-minimum | 200 | 4.5:1 for text and 3:1 for large text, applied to captions and charts |
| W3C WCAG 2.1, Understanding 2.3.1 Three Flashes or Below Threshold | https://www.w3.org/WAI/WCAG21/Understanding/three-flashes-or-below-threshold.html | fetched | No more than 3 flashes per second, plus the general and red flash thresholds. Applied to trailer, event, bold-social and HUD |

### Colour grading and post-production references

| Source | URL | Status | Used for |
|---|---|---|---|
| Blackmagic Design: DaVinci Resolve colour page | https://www.blackmagicdesign.com/products/davinciresolve/color | fetched | Toolset named in grade descriptions: lift/gamma/gain, offset, contrast, saturation, temperature, midtone detail, Hue vs Sat and Lum vs Sat curves, Color Warper, ResolveFX (vignette, grain, glow, deflicker) |
| Blackmagic Design: DaVinci Resolve training | https://www.blackmagicdesign.com/products/davinciresolve/training | 200 | Official manuals and colourist guides for further reading |
| Adobe: Lumetri Color overview (Premiere Pro) | https://www.adobe.com/learn/premiere-pro/web/lumetri-color-overview | 200 | Creative looks, intensity and vignette controls |
| Adobe: film grain explainer | https://www.adobe.com/creativecloud/video/discover/film-grain.html | fetched | Grain as a deliberate texture added in post, matched to an era or reference look |
| Adobe Help (helpx) Premiere and After Effects pages | — | 403 to automated requests, so not cited in rows | — |
| Netflix Partner Help: Color Managed Workflow | https://partnerhelp.netflixstudios.com/hc/en-us/articles/360000591787-Color-Managed-Workflow | 200 | Keep one colour pipeline across sources (long-form documentary) |
| ITU-R BT.709 | https://www.itu.int/rec/R-REC-BT.709 | 200 | HD colour space and D65 white, the "accurate WB" baseline |
| Wikipedia: Color grading; 3D lookup table | https://en.wikipedia.org/wiki/Color_grading · https://en.wikipedia.org/wiki/3D_lookup_table | 200 | Terms |
| Wikipedia: Teal and orange | https://en.wikipedia.org/wiki/Teal_and_orange | fetched | Complementary teal and orange as a Hollywood grading convention (from about 2010) |
| Wikipedia: Bleach bypass | https://en.wikipedia.org/wiki/Bleach_bypass | fetched | Muted colour, deep blacks, higher contrast and grain (industrial, trailer) |
| Wikipedia: Film grain; Vignetting; Halation; Gate weave; Super 8 film; VHS; Glitch art | https://en.wikipedia.org/wiki/Film_grain · https://en.wikipedia.org/wiki/Vignetting · https://en.wikipedia.org/wiki/Halation · https://en.wikipedia.org/wiki/Gate_weave · https://en.wikipedia.org/wiki/Super_8_film · https://en.wikipedia.org/wiki/VHS · https://en.wikipedia.org/wiki/Glitch_art | 200 | Texture descriptions for the cinematic and retro rows |
| Wikipedia: Anamorphic format; Letterboxing; Lens flare | https://en.wikipedia.org/wiki/Anamorphic_format · https://en.wikipedia.org/wiki/Letterboxing_(filming) · https://en.wikipedia.org/wiki/Lens_flare | 200 | 2.39:1 bars on 16:9 (about 138 px each on 1920x1080, calculated) |
| Wikipedia: Low-key lighting; High-key lighting; Chiaroscuro; Color temperature; Golden hour; Blue hour; Monochrome photography; Duotone; Halftone | https://en.wikipedia.org/wiki/Low-key_lighting · https://en.wikipedia.org/wiki/High-key_lighting · https://en.wikipedia.org/wiki/Chiaroscuro · https://en.wikipedia.org/wiki/Color_temperature · https://en.wikipedia.org/wiki/Golden_hour_(photography) · https://en.wikipedia.org/wiki/Blue_hour · https://en.wikipedia.org/wiki/Monochrome_photography · https://en.wikipedia.org/wiki/Duotone · https://en.wikipedia.org/wiki/Halftone | 200 | Lighting and tonal vocabulary |
| Wikipedia: Time-lapse; Hyperlapse; Slow motion; Speed ramping; Macro photography; Shallow focus; Bokeh; Aerial photography; Gimbal; Ken Burns effect | https://en.wikipedia.org/wiki/Time-lapse_photography · https://en.wikipedia.org/wiki/Hyperlapse · https://en.wikipedia.org/wiki/Slow_motion · https://en.wikipedia.org/wiki/Speed_ramping · https://en.wikipedia.org/wiki/Macro_photography · https://en.wikipedia.org/wiki/Shallow_focus · https://en.wikipedia.org/wiki/Bokeh · https://en.wikipedia.org/wiki/Aerial_photography · https://en.wikipedia.org/wiki/Gimbal · https://en.wikipedia.org/wiki/Ken_Burns_effect | 200 | Camera and time vocabulary |
| Wikipedia: Jump cut; Match cut; Montage; Split screen; Lower third; Title sequence | https://en.wikipedia.org/wiki/Jump_cut · https://en.wikipedia.org/wiki/Match_cut · https://en.wikipedia.org/wiki/Montage_(filmmaking) · https://en.wikipedia.org/wiki/Split_screen_(video_production) · https://en.wikipedia.org/wiki/Lower_third · https://en.wikipedia.org/wiki/Title_sequence | 200 | Editing vocabulary |
| Wikipedia: Documentary film; Cinéma vérité; Photojournalism; Corporate video; Explainer video; Infographic; Trailer; Food photography; Real estate photography; Vlog | https://en.wikipedia.org/wiki/Documentary_film · https://en.wikipedia.org/wiki/Cin%C3%A9ma_v%C3%A9rit%C3%A9 · https://en.wikipedia.org/wiki/Photojournalism · https://en.wikipedia.org/wiki/Corporate_video · https://en.wikipedia.org/wiki/Explainer_video · https://en.wikipedia.org/wiki/Infographic · https://en.wikipedia.org/wiki/Trailer_(promotion) · https://en.wikipedia.org/wiki/Food_photography · https://en.wikipedia.org/wiki/Real_estate_photography · https://en.wikipedia.org/wiki/Vlog | 200 | Genre definitions |
| Wikipedia: Editorial design; International Typographic Style; Bauhaus; Collage; Stop motion; Head-up display; Cyberpunk; Neon lighting; Tết | https://en.wikipedia.org/wiki/Editorial_design · https://en.wikipedia.org/wiki/International_Typographic_Style · https://en.wikipedia.org/wiki/Bauhaus · https://en.wikipedia.org/wiki/Collage · https://en.wikipedia.org/wiki/Stop_motion · https://en.wikipedia.org/wiki/Head-up_display · https://en.wikipedia.org/wiki/Cyberpunk · https://en.wikipedia.org/wiki/Neon_lighting · https://en.wikipedia.org/wiki/T%E1%BA%BFt | 200 | Design-movement and cultural descriptors |
| Vox (YouTube channel) | https://www.youtube.com/@Vox | 200 | Style descriptor only, for news-explainer-vox |

### Open-source building blocks referenced in `implemented_by`

| Repo | Licence | Used for |
|---|---|---|

### Cross-references (checked 2026-11-16)

Every id in `styles.csv` resolves against the sibling files:
- `typography` → typography.csv
- `transitions` → transitions.csv
- `camera` → camera-moves.csv
- `caption_style` → captions.csv
- `music_mood` → music.csv
- `best_for` → video-types.csv `category`
- `implemented_by` → templates.csv ids, otherwise the literal "not yet"

Some style ids match the ones templates.csv already uses: `corporate-solid`, `social-energetic`, `luxury-calm`, `paper-collage-explainer`, `dark-glass-creator`, `technical-blueprint`, `editorial-paper-ink`, `dark-tech-grid` and `motion-showreel-hud`. Every template style therefore has a row here. The restricted looks (glass, blueprint, graph paper, HUD reel) have rows too, with their rule conflicts flagged, so that a search finds the restriction. Every `best_for_styles` id in typography.csv resolves to styles.csv.
