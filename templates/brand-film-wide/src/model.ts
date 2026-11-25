// plan.json (seconds) → one frame-based timeline for brand-film-wide. Single source of truth for
// Main.tsx, the overlays and render.mjs (which imports this file to print warnings before rendering).
// Pure and deterministic; no React, no DOM.
import type { Move, Plan, PlanShot, Transition } from './types.ts';

export const TRANSITIONS: Transition[] = ['cut', 'dissolve', 'dip', 'occlude'];
// transitions of other templates → the nearest editorial equivalent here
const T_MAP: Record<string, Transition> = { wipe: 'dissolve', blur: 'dissolve', leak: 'dissolve', flash: 'dip', whip: 'occlude', punch: 'cut', block: 'cut' };
export const MOVES: Move[] = ['in', 'out', 'still', 'drift', 'rise', 'auto'];
export const OVERLAY_TYPES = ['chapter', 'title', 'interview', 'lower', 'quote', 'stat', 'place', 'brandcard', 'endcard'];

// timings in frames @30 fps (scaled for other fps)
export const DISSOLVE = 20; // cross-dissolve: the previous shot runs 20f past the cut, the next fades in over it
export const DIP = { out: 10, hold: 2, in: 14 }; // slow dip to black (documentary chapter breath)
export const OCC = { sweep: 14, cutAt: 7, shove: 28 }; // hidden cut: 14f sweep, the cut at full cover (middle frame)
export const CH = { reveal: 18, stand: 66, demote: 26 }; // chapter card: reveal, hero stand (2.2 s), demote flight

export type ShotF = PlanShot & {
  i: number;
  from: number;
  to: number;
  end: number; // last rendered frame + 1 (to + dissolve overlap when the next shot dissolves in)
  mv: Exclude<Move, 'auto'>;
  dir: 1 | -1; // drift direction (+1 = camera travels right, the image slides left)
  tIn: Transition;
  prev: number | null; // index of the adjacent previous shot
  next: number | null;
};
export type ChapterF = { num: string; title: string; kicker: string; at: number; demote: number; until: number };
export type CapF = { text: string; from: number; to: number; emph: boolean };
export type InterviewF = { name: string; role?: string; org?: string; from: number; to: number };
export type QuoteF = { lines: string[]; by?: string; role?: string; from: number; to: number };
export type StatF = { value: string; unit?: string; label?: string; context?: string; source?: string; side: 'left' | 'right'; from: number; to: number };
export type PlaceF = { name: string; region?: string; coords?: string; note?: string; pos: 'bl' | 'tl' | 'tr' | 'br'; from: number; to: number };
export type BrandF = { from: number; to: number; tagline?: string; cta?: string; contact: boolean };

export type Model = ReturnType<typeof derive>;

const pad2 = (n: number) => String(n).padStart(2, '0');
// VIS-09: không số thứ tự trơn ("01", "1/3"): số trơn → danh từ + số («Phần 1» / «Part 1»); chữ khác giữ nguyên.
const ordinal = (raw: unknown, i: number, locale?: string): string => {
  const noun = String(locale ?? '').toLowerCase().startsWith('en') ? 'Part' : 'Phần';
  if (raw == null || String(raw).trim() === '') return `${noun} ${i + 1}`;
  const m = String(raw).match(/^\s*0*(\d+)\s*(?:\/\s*\d+\s*)?$/);
  return m ? `${noun} ${m[1] || '0'}` : String(raw);
};
const SENTENCE_END = /[.!?…]["”']?\s*$/;
const clean = (s: unknown) => (s == null ? undefined : String(s).replace(/\*/g, ''));

export const derive = (plan: Plan) => {
  const fps = plan.format.fps || 30;
  const W = plan.format.w;
  const H = plan.format.h;
  const k = fps / 30;
  const F = (t: number) => Math.round(t * fps + 1e-6);
  const kf = (n: number) => Math.round(n * k);
  const total = Math.max(1, F(plan.duration));
  const warnings: string[] = [];
  const warn = (s: string) => warnings.push(s);
  if (W < H) warn(`format ${W}x${H} is portrait — brand-film-wide is laid out for 16:9 (1920x1080); text will be cramped`);

  // ── shots ──
  const sorted = [...(plan.shots ?? [])].sort((a, b) => a.start - b.start);
  const autoCycle: Exclude<Move, 'auto'>[] = ['in', 'drift', 'out', 'drift', 'rise'];
  let driftN = 0;
  const shots: ShotF[] = sorted.map((s, i) => {
    let raw = String(s.transitionIn ?? 'cut');
    let tIn = raw as Transition;
    if (!TRANSITIONS.includes(tIn)) {
      tIn = T_MAP[raw] ?? 'cut';
      warn(`shot ${s.id}: transitionIn "${raw}" is not part of the brand-film language → ${tIn}`);
    }
    let mv = String(s.move ?? 'auto') as Move;
    if (!MOVES.includes(mv)) {
      warn(`shot ${s.id}: move "${mv}" is not used in brand-film-wide (slow camera only) → in`);
      mv = 'in';
    }
    const m = mv === 'auto' ? autoCycle[i % autoCycle.length] : mv;
    const dir: 1 | -1 = s.driftDir === 'left' ? -1 : s.driftDir === 'right' ? 1 : m === 'drift' ? (driftN++ % 2 === 0 ? 1 : -1) : 1;
    return { ...s, i, from: F(s.start), to: F(s.start + s.dur), end: F(s.start + s.dur), mv: m, dir, tIn, prev: null, next: null };
  });
  shots.forEach((s, i) => {
    const p = shots[i - 1];
    if (p && Math.abs(p.to - s.from) <= 1) {
      s.prev = p.i;
      p.next = s.i;
      if (s.tIn === 'dissolve') p.end = Math.max(p.end, s.from + kf(DISSOLVE));
    } else if (s.tIn === 'dissolve' || s.tIn === 'occlude') {
      warn(`shot ${s.id}: transitionIn "${s.tIn}" needs an adjacent previous shot → ${i === 0 ? 'cut' : 'dip'}`);
      s.tIn = i === 0 ? 'cut' : 'dip';
    }
    if (p && s.from > p.to + 1) warn(`gap ${((s.from - p.to) / fps).toFixed(2)} s before shot ${s.id} renders black`);
    if (s.to - s.from < kf(45)) warn(`shot ${s.id}: ${(s.to - s.from) / fps}s is short for the slow brand-film rhythm (≥1.5 s, ideally 2–4 s)`);
    if (s.tIn === 'dissolve' && p && p.to - p.from < kf(DISSOLVE + 10)) warn(`shot ${p.id}: too short to dissolve out of`);
  });
  const shotAt = (f: number) => {
    for (let i = shots.length - 1; i >= 0; i--) if (f >= shots[i].from && f < shots[i].to) return shots[i];
    return undefined;
  };

  // ── overlays ──
  type ChapterRaw = { at: number; endF: number; props: Record<string, any> };
  const chRaw: ChapterRaw[] = [];
  const interviews: InterviewF[] = [];
  const quotes: QuoteF[] = [];
  const stats: StatF[] = [];
  const places: PlaceF[] = [];
  const brands: BrandF[] = [];
  for (const o of plan.overlays ?? []) {
    const p = o.props ?? {};
    const from = F(o.start);
    const to = F(o.start + o.dur);
    switch (o.type) {
      case 'chapter':
        chRaw.push({ at: from, endF: to, props: p });
        break;
      case 'title': // core v1.1 section title → chapter card (text = title, sub = kicker)
        chRaw.push({ at: from, endF: to, props: { num: p.num, title: p.text, kicker: p.sub, hold: p.hold } });
        break;
      case 'interview':
      case 'lower':
        if (!p.name) warn(`${o.type} at ${o.start}s: no name → skipped (never invent names)`);
        else interviews.push({ name: String(p.name), role: clean(p.role), org: clean(p.org), from, to });
        if (to - from < kf(75)) warn(`${o.type} at ${o.start}s: ${(o.dur).toFixed(1)}s is short to read a name + role (≥2.5 s)`);
        break;
      case 'quote': {
        const text = clean(p.text) ?? '';
        if (!text) {
          warn(`quote at ${o.start}s: no text → skipped`);
          break;
        }
        const lines = text.split(/\|/).map((l) => l.trim()).filter(Boolean);
        const words = text.split(/\s+/).length;
        const need = Math.round((1.2 + words / 2.6) * fps);
        if (to - from < need) warn(`quote at ${o.start}s: ${words} words want ≥${(need / fps).toFixed(1)}s on screen`);
        quotes.push({ lines, by: clean(p.by), role: clean(p.role), from, to });
        break;
      }
      case 'stat':
        if (p.value == null || p.value === '') warn(`stat at ${o.start}s: no value → skipped`);
        else
          stats.push({
            value: String(p.value),
            unit: clean(p.unit),
            label: clean(p.label),
            context: clean(p.context),
            source: clean(p.source),
            side: p.side === 'right' ? 'right' : 'left',
            from,
            to,
          });
        break;
      case 'place':
        if (!p.name) warn(`place at ${o.start}s: no name → skipped`);
        else places.push({ name: String(p.name), region: clean(p.region), coords: clean(p.coords), note: clean(p.note), pos: ['bl', 'tl', 'tr', 'br'].includes(p.pos) ? p.pos : 'bl', from, to });
        break;
      case 'brandcard':
      case 'endcard':
        brands.push({ from, to, tagline: clean(p.tagline), cta: clean(p.cta), contact: p.contact !== false });
        if (to - from < kf(120)) warn(`${o.type} at ${o.start}s: closing card < 4 s`);
        break;
      default:
        warn(`overlay type "${o.type}" at ${o.start}s is not drawn by brand-film-wide → skipped`);
    }
  }

  // ── chapters: card over footage, then demoted to a corner label until the chapter ends ──
  const secs = [...(plan.sections ?? [])].sort((a, b) => a.start - b.start);
  const brandAt = brands.length ? Math.min(...brands.map((b) => b.from)) : Infinity;
  const raw: ChapterRaw[] = chRaw.length
    ? chRaw
    : secs.map((x) => ({ at: F(x.start), endF: F(x.end), props: { num: x.num, title: x.title, kicker: x.sub } }));
  raw.sort((a, b) => a.at - b.at);
  const chapters: ChapterF[] = raw.map((c, i) => {
    const p = c.props;
    const sec = secs.find((x) => c.at >= F(x.start) - fps / 2 && c.at < F(x.end));
    const num = ordinal(p.num ?? sec?.num, i, (plan as any).locale);
    const title = String(clean(p.title ?? p.text) ?? sec?.title ?? '').toUpperCase();
    const kicker = String(clean(p.kicker ?? p.sub) ?? '').toUpperCase();
    const hold = p.hold != null ? F(p.hold) : kf(CH.stand);
    const demote = c.at + kf(CH.reveal) + hold;
    let until = Math.max(c.endF, sec ? F(sec.end) : 0);
    return { num, title, kicker, at: c.at, demote, until };
  });
  chapters.forEach((c, i) => {
    const n = chapters[i + 1];
    if (n && c.until > n.at) c.until = n.at;
    if (c.until > brandAt) c.until = brandAt;
    if (c.demote + kf(CH.demote) + kf(20) > c.until) {
      warn(`chapter "${c.title}": too short for reveal + stand + demote (${((c.until - c.at) / fps).toFixed(1)}s) → no corner label`);
      c.demote = Math.min(c.demote, c.until - kf(12));
    }
    if (c.title.split(/\s+/).length > 5) warn(`chapter "${c.title}": keep chapter titles ≤4 words`);
  });

  // ── captions: shown 2f before the phrase, held through pauses inside a sentence, +14f after a
  // sentence end; never two on screen; hidden under the closing brand card ──
  const groups = [...(plan.captionGroups ?? [])].sort((a, b) => a.s - b.s);
  const caps: CapF[] = groups.map((g, i) => {
    const from = F(g.s) - 2;
    const endF = F(g.e);
    const nxt = groups[i + 1];
    const nf = nxt ? F(nxt.s) - 2 : Infinity;
    const hold = !SENTENCE_END.test(g.text) && nf - endF <= Math.round(2.5 * fps);
    return { text: g.text, from, to: hold ? nf : endF + 14, emph: !!g.emph };
  });
  caps.sort((a, b) => a.from - b.from);
  caps.forEach((c, i) => {
    if (caps[i + 1]) c.to = Math.min(c.to, caps[i + 1].from);
    if (c.from < brandAt && c.to > brandAt) c.to = brandAt;
  });
  const captions = caps.filter((c) => c.to - c.from >= 3 && c.from < brandAt);
  if (caps.some((c) => c.from >= brandAt)) warn('captions under the closing brand card are not shown');

  // quotes + stat moments dim the picture; keep them off the chapter hero
  for (const q of quotes) for (const c of chapters) if (q.from < c.demote && q.to > c.at) warn(`quote at ${(q.from / fps).toFixed(1)}s overlaps the chapter card "${c.title}"`);

  return { fps, W, H, k, kf, F, total, shots, shotAt, chapters, captions, interviews, quotes, stats, places, brands, brandAt, warnings };
};
