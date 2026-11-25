# Sources – editing grammar (transitions.csv, camera-moves.csv)

Compiled 2026-11-16. All guidance in the CSVs is paraphrased; no prose is copied. Numbers taken from
official docs or open-source repos are stated as facts. Numbers marked "typical" in the CSVs are
practitioner judgement and those rows carry `confidence: medium` or `low`.

Frame counts assume 30 fps (1 s = 30 f). Where a source used 24 fps, the CSV converts the value or says so.

The `cutkit` column references only keys in `catalog/components.json` (`components[].key`). It may hold several references, separated by `;`. `none` means
Cutkit has no component for it, so it is an editing decision made while planning shots.

## 1. Editing theory (recognised texts, paraphrased)

| Source | Used for |
|---|---|
| Walter Murch, *In the Blink of an Eye* (Rule of Six; emotion > story > rhythm > eye-trace > 2D plane > 3D space, roughly 51/23/10/7/5/4 %; the blink as a marker of a new thought). Summaries: https://nofilmschool.com/2016/11/6-rules-good-cutting-according-oscar-winning-editor-walter-murch · https://www.premiumbeat.com/blog/when-and-where-to-make-the-cut-inspired-by-walter-murchs-in-the-blink-of-an-eye/ · https://en.wikipedia.org/wiki/In_the_Blink_of_an_Eye_(Murch_book) | hard-cut, match-cut (eye-trace), l-cut (selective cutting, reaction shots) |
| Karel Reisz & Gavin Millar, *The Technique of Film Editing* (Routledge reissue of the 2nd edition) on smooth continuity and match on action. https://www.routledge.com/The-Technique-of-Film-Editing/Reisz-Millar/p/book/9780240521855 | cut-on-action |
| T. J. Smith & J. Martin-Portugues Santacreu, a perception study of match-action editing that cites Reisz & Millar. It found that motion *after* the cut matters most for hiding the edit. https://ualresearchonline.arts.ac.uk/id/eprint/21152/2/4592cb6f-bad6-4ef9-a488-be3cb33fee43.pdf | cut-on-action |
| Continuity editing overview: https://en.wikipedia.org/wiki/Continuity_editing | cut-on-action, invisible-cut |

## 2. Film-school / industry resources

| Source | Used for |
|---|---|
| StudioBinder, types of editing transitions: https://www.studiobinder.com/blog/types-of-editing-transitions-in-film/ (cut, cutaway, cut-in, crosscut, J/L cut, dissolve at 24–48 f at 24 fps, fade, iris, invisible cut, match cut, jump cut, whip pan, wipe, morph, defocus) | most transition rows |
| StudioBinder, camera movements: https://www.studiobinder.com/blog/different-types-of-camera-movements-in-film/ (pan, tilt, push in, pull out, zoom, dolly zoom, arc, boom, handheld, whip pan) | camera-moves rows, whip-pan |
| StudioBinder, match cut: https://www.studiobinder.com/blog/match-cut/ · smash cut: https://www.studiobinder.com/blog/what-is-a-smash-cut-definition/ · freeze frame: https://www.studiobinder.com/blog/what-is-a-freeze-frame/ | match-cut, smash-cut, freeze-frame |
| No Film School, eight essential cuts: https://nofilmschool.com/essential-cuts-every-video-editor-needs-know · J and L cuts: https://nofilmschool.com/2017/10/editing-101-what-are-j-and-l-cuts-and-why-should-you-be-using-them · smash cut: https://nofilmschool.com/what-is-smash-cut-in-movies · match on action: https://nofilmschool.com/match-on-action-cut · camera movement guide: https://nofilmschool.com/2017/09/camera-movement-guide | cuts, J/L, smash, cut-on-action, push-in, crane |
| PremiumBeat, DaVinci Resolve Smooth Cut (shorten from the 1 s default to about 2–4 frames; not for every case): https://www.premiumbeat.com/blog/easier-interview-editing-with-davinci-resolves-smooth-cut-transition | smooth-cut |
| RED, camera panning speed (about 7 s edge-to-edge rule of thumb, based on 24 fps with a 180° shutter): https://www.red.com/red-101/camera-panning-speed · high-frame-rate video: https://www.red.com/red-101/high-frame-rate-video | pan, tilt, slow-motion, vertical-reframe |
| W3C WCAG 2.2, Understanding "Three Flashes or Below Threshold": https://www.w3.org/WAI/WCAG22/Understanding/three-flashes-or-below-threshold.html | flash-white |
| Wikipedia (secondary, definitions only): https://en.wikipedia.org/wiki/Match_cut · https://en.wikipedia.org/wiki/Jump_cut · https://en.wikipedia.org/wiki/Smash_cut · https://en.wikipedia.org/wiki/Split_edit · https://en.wikipedia.org/wiki/Cutaway_(filmmaking) · https://en.wikipedia.org/wiki/Dissolve_(filmmaking) · https://en.wikipedia.org/wiki/Wipe_(transition) · https://en.wikipedia.org/wiki/Iris_shot · https://en.wikipedia.org/wiki/Whip_pan · https://en.wikipedia.org/wiki/Ken_Burns_effect · https://en.wikipedia.org/wiki/Dolly_zoom · https://en.wikipedia.org/wiki/Freeze_frame_shot · https://en.wikipedia.org/wiki/Parallax_scrolling | definitions |

## 3. Official editor documentation (Adobe, Apple, Blackmagic)

| Source | Used for |
|---|---|
| Adobe, types of film transitions: https://www.adobe.com/sa_en/creativecloud/video/discover/types-of-film-transitions.html (cut, cross/additive dissolve, fades, wipes, J/L cuts; "don't overuse transitions") | hard-cut, dissolve, dips, wipe, J/L |
| Adobe Premiere Pro Timeline preferences (default video/audio transition duration in frames or seconds): https://helpx.adobe.com/premiere/desktop/get-started/preferences-and-settings/timeline-preferences.html | cross-dissolve (default duration) |
| Adobe blog, Morph Cut tips (single talking head, static background, natural pause; fails with heavy motion, tight or profile framing): https://blog.adobe.com/en/publish/2015/06/18/morph-cut-tips-tricks-for-best-results | smooth-cut |
| Apple Final Cut Pro User Guide: quickly add a transition (Cross Dissolve is the default; audio crossfades with it): https://support.apple.com/guide/final-cut-pro/ver2da68cd23/mac · Ken Burns pan and zoom (start/end crop, ease in and out by default, small zoom to centre): https://support.apple.com/guide/final-cut-pro/verb8e5de9c/mac · variable speed / speed ramps to and from 0%: https://support.apple.com/guide/final-cut-pro/ver95783cbbc/mac | cross-dissolve, ken-burns, speed-ramp, slow-motion, fast-forward |
| Blackmagic Design, DaVinci Resolve 21 Reference Manual (transitions: cross dissolve, dip to colour, Smooth Cut, handles): https://documents.blackmagicdesign.com/UserManuals/DaVinci_Resolve_21_Reference_Manual.pdf | cross-dissolve, dip-to-black, smooth-cut |

## 4. Open-source repos (cloned under `vendor/`, licences respected)

| Repo | Licence | Files read | Used for |
|---|---|---|---|
| HyperFrames motion reference – https://github.com/heygen-com/hyperframes/blob/main/skills/hyperframes/references/motion.md (local copy read: `~/.claude/skills/hyperframes/references/motion.md`) | Apache-2.0 (repo) | "Transitions with a cause" table (zoom-through, object-becomes-world, morph, carry, colour flood, whip 0.13–0.3 s, iris 0.15 s, dip cut 3 f, blur swap), beat grid formula, cut at the fastest frame, holds (0.5 s + 0.3 s/word), defaults that look generated, mechanisms (scale on a wrapper, playback-rate 0.1–10, rate automation) | many rows. Measured on official HyperFrames films, so it is treated as `medium`. |
| Remotion `@remotion/transitions` docs: https://www.remotion.dev/docs/transitions/presentations/fade · https://www.remotion.dev/docs/transitions/presentations/slide · https://www.remotion.dev/docs/transitions/presentations/wipe · https://www.remotion.dev/docs/transitions/presentations/iris | Remotion licence (see repo) | presentation names available to the Remotion engine | cross-dissolve, block-push, linear-wipe, iris |
| gl-transitions – https://github.com/gl-transitions/gl-transitions | MIT | GLSL transition collection (reference for glitch/distortion families) | glitch-tear |

## 5. Cutkit-internal facts (no URL; read from the repo)

Durations quoted as "Cutkit …" come from `catalog/components.json` notes: whip (≥20 f before, ≥40 f landing),
flash (10 f warm white, counts toward the 3 full-frame hits), blur (10 f), dip (6 + 8 f), wipe (starts 0.5 s early),
leak (≤2 light effects per film), punchcut (1.08 → 1 in 8 f), punch (1 → 1.5 → 2.25), freeze (Remotion only, ≥45 f),
in/out (HyperFrames chac-chan 1 → 1.06, nang-luong 1.02 → 1.12, sang-trong 1 → 1.04), block (HyperFrames only).
House rules come from `RULES.md` (#6 calm cinematic default; no whoosh on every cut; never fade the last word).

## Not verified / caveats

- I could not extract the text of the Smith & Martin-Portugues Santacreu PDF locally. Its finding is quoted from
  the search abstract, so the cut-on-action row is `medium`.
- Adobe's helpx and adobe.com pages block scripted fetches with a 403. Their content was checked through search
  results and a successful fetch of the regional (`sa_en`) transitions page.
- J/L-cut overlap lengths, smash-cut silence and fast-forward stretch lengths are practitioner ranges, not taken
  from a spec.
