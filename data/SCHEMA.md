# Cutkit knowledge base – CSV schema

Searchable by `scripts/search.py` (BM25 over all text columns) and combined by `scripts/brainstorm.py`.
One CSV per domain, one row = one reusable decision.

## Shared rules (every file)
- UTF-8, comma-separated, header row, quote fields containing commas/newlines.
- Every file has these columns (in addition to its own):
  - `id` – kebab-case, unique within the file.
  - `name` – English display name. `name_vi` – Vietnamese display name.
  - `keywords` – English search terms, `;`-separated. `keywords_vi` – Vietnamese terms WITH diacritics, `;`-separated (search folds accents, so "dong be tong" matches "đổ bê tông").
  - `sources` – `;`-separated URLs backing the row (official docs, standards, reputable studios/schools, or open-source repos). At least one per row. No made-up URLs.
  - `confidence` – `high` (official spec/standard or measured), `medium` (widely-cited practitioner guidance), `low` (single-source opinion).
- Write guidance in your own words. Facts/numbers from specs are fine; never paste copyrighted prose. Rows derived from open-source repos must also be listed in `data/SOURCES.md` with the repo license.
- Numbers carry units (s, frames@30fps, px on 1080×1920, LUFS, dB, wpm, cps).
- Cutkit context: Vietnamese narrated videos from real footage (construction, enterprise, products, talking heads), vertical shorts and horizontal long-form. Templates: `look-hf` (HyperFrames, vertical films built from an industry look in `looks/<id>/`), `doc-concrete-short` (Remotion, cinematic documentary) and `brand-film-wide` (Remotion, 16:9 brand film).

## Files and their extra columns

### video-types.csv  (≈40–60 rows)
`category; goal; audience; platforms; aspect; duration_s (e.g. 30-60); shot_len_s; pace (slow|medium|fast); template; mode; script_style (ids in script-styles.csv, ;-sep, first = default); story_structure (id in story-structures.csv); hook_types (ids; ;-sep); caption_style (id); music_mood (id); voice (ai_narration|own_speech|none|mixed); do; avoid`

### story-structures.csv  (≈40 – one per format, never one spine for all: STO-04)
`goal; format (short|long|both); beats` – `;`-separated beats as `beat_id:pct_of_runtime:purpose` (e.g. `hook:5:stop the scroll;proof:20:...`).
`beats_15; beats_30; beats_60` – timed beat sheets `beat_id@start-end:purpose` in seconds, contiguous from 0 to 15/30/60, first beat ≤ 5 s
(a longer opening gets a `hook@0-3` carved out). A 15 s sheet keeps 3–4 beats; `rehook`/`turn` beat ids mark retention beats.
brainstorm.py uses the sheet nearest to the target length and scales it. `best_for (video-type categories); notes`

### script-styles.csv  (≈15–25 – how the video talks: SCR-01)
`when_to_use; voice (vo|text-only|dialogue|on-camera|mixed); pov (first-person|second-person|customer|character|expert|third-person|none);
tone; sentence_rules_vi; sentence_rules_en; structures (story-structures ids, first = default); hook_types (hooks.csv types or ids);
cta_style; example_vi; example_en; avoid; best_for (industry ids from catalog/industries.json and video-type categories)`.
Linked from `video-types.csv` (`script_style`) and from each recipe in `catalog/industries.json` (`script_style`). Domain `script`.

### genres.csv  (≈10 – the default WRITING voice per video genre: SCR-09)
`when` (brief cues vi+en, `;`-sep, matched accent-folded and word-bounded; a cue right after «không/no» is ignored, the longer
cue wins); `video_types` (video-types.csv ids that default to this genre); `beats` (timed structure for 15/30/45 s);
`sentence_rules_vi`; `hook_rule`; `hook_check` (service|subject|verdict|fact|offer|steps|proof|problem|wish|none – the
heuristic `script_check.py --genre` runs on the first sentences); `hook_cues` (words that satisfy it); `must_have`; `banned`
(prose) and `banned_match` (`;`-sep phrases → ✗ error); `cta_rule`; `delivery` (voice.py DELIVERY key); `script_style`
(id in script-styles.csv); `rehook` (yes|no – SCR-05 check); `allow_specs` (yes = spoken numbers/areas are wanted);
`example_vi_30s` (a full 30 s script, one line per scene); `example_en`. Read by `engine/cutkit/kb/genres.py`
(brainstorm → `plan.script.genre/style/delivery`; script_check). Each `looks/<id>/look.json › voice.genre` names one row.

### script-cliches.csv  (≈30 – phrases that make a script sound like a presentation: SCR-02/03/06)
`lang (vi|en); kind (greeting|presentation|cliche|hype|spec-dump|filler|generic-cta); level (error|warn); match (;-separated phrases,
matched accent-folded and word-bounded); why; better_vi; better_en`. Read by `scripts/script_check.py` (and validate.py). A greeting
is an error only in the first sentence; a generic CTA is flagged only in the last sentence when it has no where/when. Domain `cliches`.

### reference-patterns.csv  (grows with every reference the user sends – SCR-07; written ONLY by `scripts/learn_ref.py save`)
One row = the abstract pattern of one reference video the user liked. Paraphrased; no run of ≥ 9 words from the transcript, no quote
> 8 words, no phone/email, no third-party brand/developer names (the media and transcript stay in `$CUTKIT_HOME/refs/<id>/`).
`industry (catalog/industries.json id); format (short|long); platform; source_url (URL, or local:<id> for a file); channel; views;
duration_s; strength (strong|medium|weak – weak ones rank lower); script_style (script-styles ids, ;-sep); narration_mode
(vo|on-camera|mixed|text-only|dialogue); speaker; register_vi (xưng hô + register); hook_type; hook_pattern; beats (`id@start-end: purpose`,
;-sep); turn; facts_density (low|medium|high + kinds); reason_to_act; cta_style; pace (cuts/min, median shot, syl/s, speech share);
shot_len; edit_rhythm; captions; text_callouts; effects; sound; end_card; why_it_works; why_it_works_vi; avoid; user_note`.
Domain `refs`; brainstorm.py shows the 1–3 best matches (industry → format → script style → brief words) in the script brief.

### hooks.csv  (≈100)
`type (question|bold-claim|contrast|number|problem|result-first|behind-the-scenes|pov|…|anti-pattern); formula_en; formula_vi; example_en; example_vi (neutral, no client names); visual (what is on screen in frame 0–2 s); on_screen_vi; on_screen_en (≤ 5 words, never ending on a function word); best_for; industries (catalog/industries.json ids – brainstorm boosts hooks written for the industry); anti_pattern (`yes` = never offered, kept so search can say what not to do); avoid`

### platforms.csv  (≈10–15: TikTok, Reels, Shorts, YouTube long, Facebook feed, LinkedIn, Zalo video, website hero, trade-show screen…)
`aspect; resolution; max_duration_s; ideal_duration_s; safe_zone (px boxes on 1080×1920 or %); caption_notes; loudness_target; notes`

### transitions.csv  (≈30–40, editing grammar: cuts + transitions)
`type (cut|transition|camera); motivation (why it works); duration (frames@30); when; avoid; cutkit (component key in catalog/components.json, or 'none'); engines (remotion;hyperframes)`

### camera-moves.csv  (≈15–25)
`type; effect; speed (e.g. scale 1.00→1.06 over shot); when; avoid; cutkit`

### captions.csv  (≈15–25 caption/text styles and rules)
`kind (style|rule); words_per_group; max_chars_per_line; lines; reading_speed (cps or wpm); timing (lead/lag frames, min/max on-screen s); position; contrast; emphasis; vietnamese_notes; best_for`

### music.csv  (≈25–40 moods/genres for video beds + SFX palette rules)
`kind (mood|sfx-rule|mix-rule); bpm_range; energy (1-5); instruments; best_for; mix (e.g. bed −11 dB under voice); free_sources (licensed libraries where to find it, with license names); avoid`

### styles.csv  (≈30–40 visual styles – the core "look" decision)
`category (cinematic|corporate|social|editorial|luxury|technical|lifestyle|retro|…); mood; color_grade (contrast/saturation/temperature/grain/vignette with numbers or LUT-like description); palette_logic (how brand colours are used); typography (pairing id from typography.csv); text_treatment; motion_personality (enter/exit timing, ease, overshoot %, stagger); transitions (ids from transitions.csv); camera (ids from camera-moves.csv); caption_style (id); music_mood (id); pace; best_for (video-type categories); avoid; implemented_by (template id[/mode] from templates.csv, component ids, or 'not yet'); references (well-known films/brands/channels as descriptive reference only); rule_conflicts (RULES.md rule numbers this style risks)`

### templates.csv  (≈15–30 – every template/scene system usable or adaptable locally)
`engine (remotion|hyperframes); location (path); readiness (ready|adaptable|reference-only); formats (9:16;16:9;1:1); styles (ids); best_for (video-type categories); supports (overlay types / features); missing; inputs_needed (footage|screenshots|voice|logo…); license; setup (how the agent uses it); notes`

### typography.csv  (≈20–30 font pairings that render Vietnamese diacritics fully)
`display_font; body_font; mono_font; source (Google Fonts URL); vietnamese_support (full|partial – verified subset); weights; mood; best_for_styles; caption_ok (yes|no + min size px on 1080×1920); license; notes`

### components.csv  (generated – do not hand-write)
Built by `scripts/build_data.py` from `catalog/components.json` (+ fit levels).

### rules  (read live from `RULES.md`, not a CSV)
