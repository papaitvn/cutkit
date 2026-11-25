# Learning from reference videos (SCR-07)

The user sends short or long videos they like (TikTok, Reels, Shorts, YouTube, or a file). Cutkit studies **how they talk
and how they are cut**, stores an abstract pattern, and uses that pattern the next time it writes a script for the same
industry or format. It never reproduces the reference itself.

## The copyright and privacy rule
- **Learn patterns, never copy.** Store how the video works (hook type, beats and timing, register, turn, how dense the
  facts are, the reason to act, CTA style, pacing, caption and callout style). Do not store the lines. No line longer
  than about 8 words goes into the kit, and every field is paraphrased. `learn_ref.py save` refuses any run of 9 or more
  words copied from the transcript, any quote longer than 8 words, and any phone number or email.
- **Media stays local.** Videos, transcripts, contact sheets and analysis live in `$CUTKIT_HOME/refs/<id>/`, outside the
  kit. `/refs/` is in `.gitignore` in case `CUTKIT_HOME` points inside the kit. Nothing is uploaded or published.
- **Download only on request.** `add` downloads only when the user gave an explicit URL. Local files are hard-linked, or
  copied if a link is not possible.
- **No third-party names in the kit.** Pattern ids and fields describe the technique, not the developer, agency, broker
  or project. For a local file, `source_url` is `local:<id>`, and the original file name stays in the local `meta.json`.
- New scripts still follow DAT-01: a pattern can say "a price as the payoff", but the price itself must come from the
  client.

## The loop

```
PY scripts/learn_ref.py add <url-or-file> --industry <id> --note "why the user likes it"   # → refs/<id>/video.mp4 + meta.json
PY scripts/learn_ref.py analyze <id> [--lang vi|en|auto]                                   # → analysis.json + sheet_*.jpg
PY scripts/learn_ref.py notes <id>                                                         # → Markdown to read + pattern.template.json
#   open and LOOK at every sheet_*.jpg (first 3 s, one frame per shot, detail, end)
#   fill pattern.json (paraphrase!)
PY scripts/learn_ref.py save <id> --pattern pattern.json                                   # → data/reference-patterns.csv
PY scripts/learn_ref.py list
```

`analyze` produces:
- **Transcript** with word timestamps, using ElevenLabs `scribe_v1` through the same helper as `ingest.py`. The key is
  read from `.env.local` and is never printed.
- **Shot list** from ffmpeg scene detection (`--scene 0.3`). Cuts inside picture-in-picture or framed layouts are
  undercounted, so check the sheets.
- **Contact sheets:** the first 3 s every 0.5 s, one frame per shot (20 per sheet) labelled `#n start (length)`, four
  larger detail frames, and the last 3 s.
- **Audio facts:**
  - speech rate in syllables/s (VI) or words/s (EN), measured while speaking and over the whole runtime
  - pauses of 0.6 s or more
  - share of the runtime with speech
  - whether there is a music bed and how far it sits under the voice (from RMS in the speech gaps; rough)
  - share of cuts with a loud transient (a whoosh or hit)

`notes` prints the numbers, the first-3-s breakdown and a timed transcript by phrase, then the questions to answer:
1. Hook (0–3 s)
2. Who speaks
3. Xưng hô and register
4. Beats with timing
5. The turn
6. Concrete facts
7. Reason to act
8. CTA
9. Pacing
10. Editing and effects: shot rhythm, talking head vs B-roll, captions, callouts, zooms, transitions, SFX, music, logo,
    end card
11. What works and what is weak

## Pattern fields (`data/reference-patterns.csv`, KB domain `refs`)
Required fields:
- `industry`
- `format` (`short` | `long`)
- `narration_mode` (`vo` | `on-camera` | `mixed` | `text-only` | `dialogue`)
- `speaker`
- `register_vi` (xưng hô)
- `hook_type` and `hook_pattern`
- `beats` (`id@start-end: purpose`)
- `turn`
- `facts_density` (`low` | `medium` | `high` + what kind)
- `reason_to_act`
- `cta_style`
- `pace`
- `why_it_works`

Optional fields:
- `strength` (`strong` | `medium` | `weak`)
- `script_style`
- `shot_len` and `edit_rhythm`
- `captions` and `text_callouts`
- `effects`, `sound` and `end_card`
- `why_it_works_vi`
- `avoid`
- `user_note`
- `keywords` and `keywords_vi`

Search the patterns with `search.py "<words>" --domain refs`.

## How the writing flow uses them
- `brainstorm.py` shows the 1–3 best-matching patterns in the storyboard's «Kịch bản» section. Matching is by industry
  first, then format, script style, the brief's words and strength; weak references are ranked down. When the industry
  has its own references, only those are shown.
- The writer follows the patterns' pacing, register, turn and fact density, and writes new lines from the client's
  facts.
- When no pattern exists, the storyboard asks for 1–3 links.
- `script_check.py` warns on the mechanical part of SCR-07:
  - no concrete detail
  - English trend labels in Vietnamese (unless `plan.script.allowTrendWords` is set)
  - too little information per second
- Findings per industry go in `docs/scripting/<industry>-references.md` (example: `real-estate-references.md`). They
  feed new rows in `script-styles.csv`, `story-structures.csv` and `hooks.csv`, and new components when the references
  rely on editing that Cutkit cannot do yet.
