# AGENTS.md – Cutkit agent contract

Cutkit turns a folder of footage plus one sentence into a finished video (9:16 short or 16:9 long film) with
voice-over, captions, motion, transitions and music, styled by a brand and a template. Vietnamese-first; English works.
Works in Claude Code, Codex and Antigravity (any agent that can run shell commands and read files).

## Before any video
1. Read `SKILL.md` (workflow, Vietnamese) then `RULES.md` (mandatory rules). Violating a rule = redo.
2. Priority: user > `RULES.md` > search/brainstorm suggestions. Never invent numbers, names, titles (DAT-01).
3. The user is non-technical: ask once, as multiple-choice options; report results in plain words.
4. Every user complaint becomes a rule in `RULES.md` + a line in `RULES-CHANGELOG.md`.
5. **Ask in the chat.** Anything the user must hear, see, choose or approve: give the file path or image in the chat and wait for the answer (Cutkit Studio, the visual front door, is part of Cutkit Pro).

## Paths
- `DV` = this folder (skill/plugin root). `PY` = `DV/.venv/bin/python -I`.
- First run on a machine: if `DV/.venv` or `DV/node_modules` is missing, run `bash DV/scripts/setup.sh`.
- Workspace: `$CUTKIT_HOME` (default `~/Cutkit`) holds `work/<slug>/` (one folder per video), `brands/<slug>/` and
  `projects/<slug>/` (videos of a project live in `projects/<slug>/videos/<video>/`).
  Scripts resolve `work/…`, `brands/…` and plan paths against `$CUTKIT_HOME` first, then `DV` (sample brand `brands/_demo`).
- Third-party references (read-only): `DV/vendor/` (`$CUTKIT_VENDOR`), cloned by setup.sh.

## Commands (all scripts take `--help`)
| Step | Command |
|---|---|
| Brand (client look) | `PY scripts/brand.py new <slug> [--industry …]` (Q&A, no documents) · `import <slug> [--logo f.png] [--url site] [--pdf guide.pdf]` · `check <slug>` · `card <slug> [--video]` · `approve <slug>` · `list` |
| Project (campaign) | `PY scripts/project.py new <slug> --brand <brand> [--platform tiktok] [--goal …] [--footage DIR]` · `add-video <project> <video> [--link work/<x>]` · `show <project>` · `list` |
| Ingest footage | `PY scripts/ingest.py <folder> --work work/<slug> [--grid] [--format 1920x1080] [--no-stt]` |
| Direction + storyboard | `PY scripts/brainstorm.py "<brief>" --work work/<slug> [--platform tiktok] [--duration 45] [--lang vi\|en] [--brand <slug>] [--project <slug>] [--style <id>] [--script-style <id>] [--template doc-concrete-short\|look-hf] --out` – vertical films default to `look-hf` (LOOK-01: the storyboard proposes an industry look + 2 clearly different ones; `plan.lookPick`; card ideas kept in `plan._ideas`) |
| Targeted lookup | `PY scripts/search.py "<2-5 words>" [--domain style\|template\|typography\|video-types\|platforms\|story\|script\|cliches\|hooks\|refs\|transitions\|camera\|captions\|music\|components\|rules] [-n 5] [--json]` |
| Learn from references (SCR-07) | `PY scripts/learn_ref.py add <url-or-file> --industry <id> [--note "…"]` · `analyze <id> [--lang vi\|en\|auto]` · `notes <id>` (look at every `sheet_*.jpg`) · `save <id> --pattern pattern.json` · `list` – media stays in `$CUTKIT_HOME/refs/`; only paraphrased patterns go to `data/reference-patterns.csv` (`docs/scripting/REFERENCES.md`) |
| Re-measure + aggregate references (WP4) | `PY scripts/learn_ref.py measure <id> \| --all` – visible changes the old detector missed (hard cuts, dissolves by mix test, text / overlay changes by block) → `analysis.json measure_v2` + style-card fields · `learn_ref.py aggregate --industry <tiktok slug> [--sub <slug>]` – ≥ 3 agreeing references → proposed changes to that industry's edit-system rows with «n / m» evidence (`$CUTKIT_HOME/refs/_proposals/<industry>.md`); the lead reviews, the owner approves, nothing is applied automatically · `review.py profile <name> <videos…>` adds a reference profile |
| Preference memory (STO-12) | engine appends events (`dvcommon.taste_event`: pick, swap, confirm, approve, reject, note) to `$CUTKIT_HOME/taste/events.jsonl`; `PY scripts/taste.py distill` → scoped rules with review date in `$CUTKIT_HOME/taste/rules.json`; `taste.py show --industry … --brand … --project …`; brainstorm.py prints the rules that apply and any contradiction for the owner |
| Script check | `PY scripts/script_check.py script.txt [--lang vi\|en] [--brand brands/<b>/brand.json] [--duration 15] [--style <id>] [--genre <id>]` – fix every ✗ before voicing (also runs inside validate.py) |
| Voice-over | `PY scripts/voice.py script.txt --work work/<slug> --sample` (user listens; `--audition` = first 2 sentences × 3 voices) then without `--sample` → ONE continuous take in the delivery the script style needs (VO-05); `--only s3` re-reads one bad line and splices it in. Then `words.py`; `plan.audio.voice` = `timeline.audioVoice` |
| Word timing | `PY scripts/words.py --work work/<slug>` (one take: per-line times from the words; `--snap-beats` only for old line-by-line voice) · music beats: `PY scripts/beats.py music.mp3 --work work/<slug>` |
| Captions | `PY scripts/captions.py --work work/<slug> --phrases phrases.txt [--emph "…"]` |
| Cut shots | `PY scripts/cut.py --plan work/<slug>/plan.json` |
| Validate plan | `PY scripts/validate.py work/<slug>/plan.json [--no-files] [--json] [--project <slug>]` – fix every ✗; prints inherited settings + source tier; look-hf plans also run `film_check.py`; a template not in `templates/` is an error |
| Samples first (STO-05) | `PY scripts/preview.py voices script.txt --work work/<slug> [--gender female]` (1 sentence × N voices) · `cut --plan <plan> --seconds 9 --out work/<slug>/previews/A/plan.json` · `make --work … --id A --label "…"` (2–3 opening looks, 5–10 s each – each in a different look) · `show` · `choose --look A --voice <id>` – the user picks from `previews/options.json`; `render.py` refuses a full film without `choices.json` (`skip --reason` only when the user says so) |
| Effect options (STO-06) | `PY scripts/preview.py options --work work/<slug> --render [--only captions,energy,music]` – option groups that fit this video, each option with a preview cut from this video through the same transform the build uses (`scripts/choices_apply.py`); `render.py` applies `choices.json → effects` (→ `plan.applied.json`); `scripts/music.py --mood gentle|cinematic` makes the bed |
| Render | `PY scripts/render.py work/<slug>/plan.json [--check-only] [--workers 2] [--project <slug>]` |
| Self-QA | `PY scripts/qa.py <video.mp4> --plan work/<slug>/plan.json --stt` – look at every `qa/*.jpg` |
| Look review (QA-02) | `PY scripts/review.py check <video.mp4>` – measured against reference videos (`data/quality-profiles.json`): blurred-fill time, motion, change rate, first 3 s; then answer `docs/quality/REVIEW.md` on `review/sheet.jpg` next to the reference. Fix every ✗ before the user sees it; `review.py profile <name> <videos…>` adds references |
| Independent critic (QA-03) | `PY scripts/critic.py pack <video.mp4> --plan <plan.json>` → `render/critic/round-<n>/` (frames: dense first 3 s then one every 3 s, narration, the edit system's avoid list, rubric) · `critic.py run <dir>` (fresh `claude -p`, Read on the pack only; never in tests) · `critic.py show <dir>` – fix must-fix findings and re-render, at most 2 fix rounds |
| Minimum type size (VIS-13) | `qa.py` reads `text_below_floor` from the saved `hyperframes check` (`render/check_<slug>.json`) – reading text ≥ 28 px on a 1080 frame |
| **Looks – the build path for vertical films (LOOK-01…05)** | `PY scripts/look.py list` · `pick "<brief>" [--industry <tiktok slug>] [--json]` → the best look + 2 clearly different ones, each with a poster sheet `looks/<id>/posters/_sheet.jpg` (the user picks by eye) · `show <id>` → the look's scene table (sentence roles, media count, variables, caption zone) · `posters <id> [--only a,b] [--mid] [--reel]` · `check <id>`. **Variants** (same style, another dress): `looks/<id>/variants/<vid>/`, film.json `"variant": "<vid>"`, `look.py show|check <id>/<vid>`, `posters <id> --variant <vid>`, `new-variant <id> <vid>`; `pick` returns `variant` only on the variant's own keywords (looks/README.md «Biến thể»). Read `looks/README.md`, then write `<video>/film.json` (one full-frame scene per sentence; never the same scene kind twice in a row; things appear when their word is spoken; write a custom scene where none fits) with plan `template: look-hf`, `film: film.json` → `PY scripts/film_check.py <video>/plan.json` (validate.py runs it) → `PY templates/look-hf/build.py <video>/plan.json` + `hyperframes snapshot` 10–14 frames and LOOK → `render.py`. `brainstorm.py` proposes the look for vertical films; 16:9 films use `doc-concrete-short` / `brand-film-wide` (Remotion) |
| Build your own style (LOOK-07) | `PY scripts/look.py new <id> --name "…" [--from <style>]` → scaffold in `$CUTKIT_HOME/looks/<id>/` (user styles win over shipped ones with the same id) · `look.py check <id>` · `look.py posters <id> --mid / --only a,b / --reel / --fx`. Read `looks/BUILD-A-STYLE.md` first (Vietnamese: `looks/XAY-PHONG-CACH.md`): five-line art brief (objects, one accent hex, two fonts with full Vietnamese, a signature moment, what it must not resemble) → scaffold → all required scene roles → capture – LOOK – fix loop (3–4 rounds) → one real test film. The user approves the poster sheet before the style is used for real work |
| Component demos | `PY scripts/demo.py [--only <id>] [--engine remotion] [--lang en\|vi\|all] [--list] [--check-only]` |
| Slash commands | Written once in `agent/commands/<name>.md`; `PY scripts/gen_commands.py` writes `skills/<name>/` (Claude Code plugin: `/cutkit:<name>`), `agent/codex/cutkit-<name>/` (`$cutkit-<name>`) and `agent/antigravity/cutkit-<name>/` (`/cutkit-<name>`); `--check` · `list` · `install --agent codex\|antigravity` (setup.sh runs it). Never edit a generated file |
| Rebuild knowledge base | `PY scripts/build_data.py [--check]` |
| Tests | `DV/.venv/bin/python -m unittest discover -s DV/tests` |

## Writing the script (SCR-01..07, STO-04) – read `docs/scripting/GUIDE.md`
Not every video is a presentation. After the storyboard is approved (STO-01):
0. **Learn from references** – follow the 1–3 reference patterns the storyboard lists (pacing, xưng hô, turn, fact density);
   none for this industry → ask the user for links and run `learn_ref.py` (never copy their lines or keep their media in the kit).
   Substance (SCR-07): one concrete fact the viewer will remember, natural Vietnamese (no «POV/chill/vibe»), one reason to act, one turn.
0. **Genre first (SCR-09)** – `plan.script.genre` from `data/genres.csv` (brief cue > the look's `voice.genre` > video type) sets the
   writing voice: hook rule, must-have, banned lines, CTA, delivery. Never default to storytelling for ads, intros, reviews or news.
1. **Pick the style** – keep the script style from the storyboard's "Script brief" (`data/script-styles.csv`: POV, talking to
   one friend, customer voice, mini skit, story with a turn, sensory/ASMR, text-only + music, expert, behind the scenes,
   listicle, before/after, myth vs fact, test, review, tour host, offer, day in the life, news first). `text-only` = no voice-over.
2. **Write 3 hooks** – verbal + visual (frames 0–2 s) + on-screen text; the user picks one. No greeting, no brand name as the
   first words, no "we are proud to present".
3. **Beat sheet** – write to the timed sheet (15/30/60 s) from the storyboard; one idea per beat; link beats with but/so;
   re-hook mid-video in shorts ≥ 25 s; close the hook's loop before the end card.
4. **Write for the ear** – spoken language, one viewer, consistent xưng hô; ≤ 12 syllables (vi) / ≤ 10 words (en) per sentence;
   no clichés (`data/script-cliches.csv`), no spec read-outs, no lists of 3+ nouns; specific CTA (what/where/when) or a native ask.
5. **Read aloud and time it** – ≈ 4 syllables/s (vi), ≈ 2.5 words/s (en); cut until it fits the beat sheet.
6. **Script check** – `script_check.py` (and `validate.py` on plan.json): fix every ✗, judge every ! (incl. SCR-07: no concrete
   detail, trend labels, thin script). Then voice sample (VO-01).

## Brand → Project → Video (optional tiers)
- Client named ("làm cho khách X") → brand first (`brand.py list`; missing → `import` from logo/website/PDF or `new` Q&A),
  user approves the draft (`check`, `card`, `approve`), then `project.py new` + `add-video`; work in the video folder.
  Settings inherit brand → project → video (video wins); brainstorm/validate/render/voice detect the project from the folder.
- No client → quick mode as before (`work/<slug>`, industry sample brand). Imported values are drafts with sources; never
  fill a missing contact/claim yourself (DAT-01, DAT-03). Schemas: `PLAN_SCHEMA.md` § Brand → Project → Video.

## Load limits (SYS-01, mandatory)
One render at a time, machine-wide. HyperFrames `--workers 2`, Remotion `--concurrency=4`, ffmpeg `-threads 2`,
run under `nice -n 15`, pause ~20 s between demo renders. No parallel agents rendering. Stop unused preview servers.

## Privacy (DAT-02, mandatory)
Client footage, logos, names and contact details never go into the kit (templates, defaults, catalog, demos, docs,
tests, git). They live only in `$CUTKIT_HOME`. Demos use `brands/_demo` and neutral stock. Do not upload anything
anywhere (no HeyGen, no publishing) unless the user asks.

## Schemas and references
- `PLAN_SCHEMA.md` – plan.json, brand.json (v2), project.json, timeline.json (the contract every template renders).
- `data/SCHEMA.md` – knowledge-base CSV columns; sources in `data/SOURCES.md`.
- `templates/<name>/TEMPLATE.md` or `README.md` – per-template notes, blocks and options.
- `llms.txt` – index of these files.
