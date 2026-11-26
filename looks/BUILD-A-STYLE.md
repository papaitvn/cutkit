# Build your own style

_Tiếng Việt: [`XAY-PHONG-CACH.md`](XAY-PHONG-CACH.md) (same content – keep the two in step)._

A style («phong cách», a `looks/<id>/` folder) is a complete art direction for one family of industries: colours, fonts,
how text and photos move, and about twelve scene kinds that each design the whole frame. Cutkit ships with a few ready-made
styles; this page shows how to build your own – for your industry, your shop, your channel – with the same tools that built
the ones that ship.

You do not need to write code. Your job is to BRIEF clearly and to LOOK carefully; the agent writes, captures and fixes.
The technical contract (film.json, how a scene is written, `CK.*`) is in `looks/README.md` – the agent reads that part.

## 1. The brief: five lines before anything else

A good brief names OBJECTS, not adjectives. "Premium, modern, youthful" helps nobody; "block-printed labels on a wooden
crate, a tag tied with string, a market scale ticket" does.

1. **A world of objects** – what do people in this trade hold, hang, stick, print? Pick 5–7 real things (shop sign, receipt,
   name tag, chalkboard, stamp, ticket, price label, notebook…). Each becomes a scene kind or a detail.
2. **One accent colour** – ground + ink + EXACTLY ONE accent that you fix as a hex code. Add a second colour only when it has
   its own job (e.g. red for money, blue for place).
3. **Two named fonts** – a display face with character and a reading face. Both must cover Vietnamese FULLY, including stacked
   accents on capitals (Ễ, Ộ, Ữ, Ề). `look.py check` verifies that the font HAS those letters (many attractive fonts fail);
   whether an accent is clipped at the top edge is something only the posters show – test an all-caps title with «Ễ», «Ộ» on
   the first line.
4. **One signature moment** – the move that makes this style recognisable at a glance (a stamp landing, a card flipping, a
   chalk line drawing itself). Use it sparingly: once or twice per film.
5. **What it must not resemble** – open the poster sheets of the styles that exist (`look.py list`, then
   `looks/<id>/posters/_sheet.jpg`) and write down where the new one must differ. Without this line everything drifts toward
   the same look.

## 2. Create the scaffold

```
PY scripts/look.py new <id> --name "Style name" [--from <style to copy the scaffold from>]
```

This creates `$CUTKIT_HOME/looks/<id>/` (outside the toolkit – updating Cutkit never touches it) with `look.json`, `look.css`,
`look.js`, fonts and three sample scenes (an opening, a photo with a label, an end card) copied from an existing style so that
something runs straight away. **That is a scaffold, not your style** – change the colours and stop, and you have a pale copy.
Keep: the file structure; replace: the palette, the fonts, and the layout and motion of all three scenes. The fields of `look.json` are described in
`looks/README.md` › «Hợp đồng của một phong cách»; for a style you build yourself `industries` may stay empty – `keywords`
(the words people use when they talk about your trade) are what `look.py pick` matches on.

**These helpers are in the kit – do not paste your own.** Fitting text to a box (with wrapping), fitting one line, waiting for
fonts, reading and counting numbers in Vietnamese format («1.250», «4,8», «2,1 triệu»), splitting lists and cue times, seeded
random, accent tones, building DOM / SVG nodes: `CK.ready`, `CK.fitBox`, `CK.fitLine`, `CK.parseNum`, `CK.countTo`, `CK.list`,
`CK.times`, `CK.rng`, `CK.tones`, `CK.el`, `CK.svg` (`looks/README.md` › `CK.*`). The scaffold's `look.js` keeps the copied
style's transitions and motions; its old helper names (e.g. `VC.wrap`) are one-line aliases to the kit so the three sample
scenes still run – new scenes call `CK.*` directly. Your `look.js` holds only what is yours: transitions and signature moves.

## 3. Scenes you must have

`look.py check <id>` tells you what is missing. **Passing (ĐẠT) at this step only means the structure is complete** (roles
covered, files present, fonts have the accents) – it cannot see beauty, contrast or overflowing text; that is the
capture – look – fix loop in section 4. The minimum:

| Sentence role | Scenes | Notes |
|---|---|---|
| Opening (`hook`) | 2 kinds | one led by type, one led by a photo |
| Photo / clip | 3 clearly different layouts | full-bleed · framed or masked · several photos; **one must show a landscape photo WHOLE** |
| Text takeover (`turn` / `quote` / `payoff`) | 1 | the whole frame is text |
| Number (`stat`) | 1 | a real number counting up – numbers come only from the brief |
| List (`list`) | 1 | write «Bước 1», «Lý do 2» – never «01», «1/3» |
| Comparison (`compare`) | 1 | two photos or two options |
| End card (`cta`) | 1 | the call to action; phone numbers and addresses only from the brand |

Every scene **designs the whole 1080×1920 frame**: not "a background photo plus a small label". The bottom third is never
left empty.

## 4. The capture – look – fix loop (this is the real work)

```
PY scripts/look.py posters <id> --mid          # one poster per scene + a mid-motion frame → posters/_sheet.jpg
PY scripts/look.py posters <id> --only a,b     # re-shoot only the scenes you just changed
PY scripts/look.py posters <id> --reel         # the scenes in a row – judge motion and transitions
PY scripts/look.py posters <id> --fx           # the 13 named text effects running on your style
PY scripts/look.py check <id>                  # must end with ĐẠT
```

Open `posters/_sheet.jpg` and LOOK – you and the agent both. Three or four rounds are normal. The ten most common faults:

1. Text overflows the frame, or accents are clipped on the top line.
2. Text too small: scene titles under 72 px, reading text under 28 px.
3. Text sinks into the photo – no backing; contrast must be at least 4.5 : 1.
4. The lower half of the frame is empty.
5. Two scenes look alike (the same "text on top, photo below" skeleton).
6. The hero element – the thing that makes the style – is the smallest thing on screen. Let it fill the frame.
7. A landscape photo is cropped to a centre strip.
8. It looks like a web page: rounded frosted cards, pill-shaped labels, a tick inside a circle.
9. Text that "fades, then rises". Reveal text with a mask, a wipe, typing, a slam – or fade it in place.
10. Shake, bounce and flash everywhere. Only high-energy styles use them, and only on the one moment that matters.

The mid-motion frame (`--mid`) is shot at 0.7 s – many text effects have finished by then. To see real motion, pull frames
from the reel: `ffmpeg -i posters/_reel.mp4 -vf "fps=4,scale=216:384,tile=12x6" -frames:v 1 frames.jpg`, then open `frames.jpg`.

Also judge at a real film length: posters hold each scene for 3.6 s; build a 30–40 s test film (section 6) before you trust it.

## 5. What you must not do

- **Do not invent.** Sample text (people's names, prices, phone numbers, project names) lives only in
  `look.json › scenes[].vars`, for the posters. In the scene files the defaults of those variables stay EMPTY – `film_check`
  rejects any film that would let sample text reach the screen.
- **No real names** of companies, projects or people in samples.
- **Photos and fonts must be licensed**: your own photos, or free-licence ones (Wikimedia Commons CC0 / CC BY / CC BY-SA) with
  the source recorded in `sample/SOURCES.txt`; fonts under OFL / Apache. Crop out brand names, number plates and phone numbers.
- **No technical-drawing look** (blue grid, thin dimension lines, rulers) and no short coloured dash above a label.
- **Captions must be readable in every scene**: whatever sits under the caption zone (a photo, a dark panel) is on screen
  from the scene's first frame; the caption zone never touches the scene's own title.
- **Render only through `look.py` / `render.py`** – the machine renders one thing at a time.
- **A style's own images** (patterns, paper grain) go in `img/` and are referenced from `look.css`; do not put `url(…)` in a
  scene's own `<style>` – paths there are not rewritten at build time.

**Finding free-licence photos:** Wikimedia Commons is the easiest source. Search with English keywords, open the file page to
read the licence and the author, download with `https://commons.wikimedia.org/wiki/Special:FilePath/<file name>?width=1920`.
Download one at a time, a few seconds apart – bursts are refused (error 429). Resize to at most 1920 px on the long side.

## 6. Test it with a real film

The poster sheet does not show captions, voice or the talking-to-camera scene. Before using a style for real work: make a
30–40 s film with it (ask the agent as for any video, adding "use the style <id>"), watch the whole film, and fix what only
shows when it runs – captions over text, a long scene that freezes, two neighbouring scenes that look the same.

## 7. What to say to the agent

> Build me a Cutkit style called «Quán tôi» for a small coffee shop. Read `looks/BUILD-A-STYLE.md` and `looks/README.md` and
> follow them. Brief: the world of objects is a printed menu board, a paper receipt printing line by line, a stamped loyalty
> card, a paper cup; ivory ground, coffee-brown ink, one olive accent `#6b7a3a`; display font «…», reading font «…»; the
> signature moment is the receipt running out line by line; it must not resemble the existing styles – open their poster
> sheets first. After every capture round open the images, look, and fix; when it is done show me the poster sheet and the reel.

Each time you finish a style, write down what you learned (which fault kept coming back, which trick worked) at the end of
your copy of this file – the next style will be faster and better.
