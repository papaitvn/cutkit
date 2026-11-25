// plan.json (seconds) → one frame-based timeline. This is the single source of truth for Main.tsx,
// the overlays and render.mjs (which imports this file to print warnings before
// rendering). Pure and deterministic; no React, no DOM.
import type { Move, Plan, PlanShot, Transition } from './types.ts';

export const TRANSITIONS: Transition[] = ['cut', 'wipe', 'dip', 'whip', 'leak', 'flash', 'blur', 'punch'];
export const OVERLAY_TYPES = ['hook', 'title', 'callout', 'checklist', 'tags', 'freeze', 'word', 'lower', 'endcard', 'stat'];
const MOVES: string[] = ['in', 'out', 'punch', 'still', 'auto'];

// effect timings (frames @30 fps; scaled for other fps)
export const LEAK_IN = 28; // light leak: slow build to the cut
export const LEAK_OUT = 43; // drain after the cut
export const WHIP_WIN = 40; // whip pan: frames from the cut until the camera has braked
export const ENTRY_OVERLAP: Partial<Record<Transition, number>> = { blur: 10 }; // previous shot extended after the cut
export const WIPE_LEAD = 15; // PLAN_SCHEMA v1.1: a wipe starts 0.5 s early and finishes exactly at `start`
export const PUNCH_LEN = 8; // entry punch: 1.08 → 1 on the snappy curve
export const FLASH_LEN = 10; // FlashCut, from = cut − 5
export const DIP = { out: 6, in: 8 };

export type ShotF = PlanShot & {
  i: number;
  from: number;
  to: number;
  end: number; // last rendered frame + 1 (to + overlap when the next shot blurs in)
  lead: number; // frames rendered before `from` (wipe: src carries 0.5 s of lead-in)
  mv: Move;
  tIn: Transition;
  prev: number | null; // index of the adjacent previous shot (cut point == from), for whip / leak / wipe
};
export type HookF = { from: number; to: number; takeover: number; shot: number; lines: string[]; sub?: string; origin?: [number, number] };
export type FreezeF = { shot: number; at: number; hold: number; flash: boolean };
export type CapF = { text: string; from: number; to: number; tone: 'light' | 'dark'; emph: boolean };
export type ChapterF = { num: string; title: string; eyebrow: string; at: number; until: number };
export type TermF = { text: string; from: number; to: number };
export type CalloutF = { text: string; sub?: string; idx?: string; from: number; to: number; target: [number, number]; anchor?: [number, number]; side?: 'left' | 'right' };
export type TagsF = { from: number; to: number; top?: number; items: { text: string; at: number }[] };
export type WordF = { from: number; to: number; lines: { text: string; sub?: string; at: number }[] };
export type LowerF = { name: string; role?: string; from: number; to: number };
export type StatF = { value: string; unit?: string; label?: string; from: number; to: number };
export type EndF = { from: number; to: number; cta?: string; tIn: 'dip' | 'cut' | 'flash' };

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

export const derive = (plan: Plan) => {
  const fps = plan.format.fps || 30;
  const W = plan.format.w;
  const H = plan.format.h;
  const k = fps / 30; // effect timings are written for 30 fps
  const F = (t: number) => Math.round(t * fps + 1e-6);
  const kf = (n: number) => Math.round(n * k);
  const total = Math.max(1, F(plan.duration));
  const warnings: string[] = [];
  const warn = (s: string) => warnings.push(s);

  // ── shots ──
  const sorted = [...(plan.shots ?? [])].sort((a, b) => a.start - b.start);
  const shots: ShotF[] = sorted.map((s, i) => {
    let tIn = (s.transitionIn ?? 'cut') as Transition;
    if (!TRANSITIONS.includes(tIn)) {
      warn(`shot ${s.id}: transitionIn "${tIn}" is not drawn by doc-concrete-short → cut`);
      tIn = 'cut';
    }
    let mv = (s.move ?? 'auto') as Move;
    if (!MOVES.includes(mv)) {
      warn(`shot ${s.id}: move "${mv}" unknown → auto`);
      mv = 'auto';
    }
    return { ...s, i, from: F(s.start), to: F(s.start + s.dur), end: F(s.start + s.dur), lead: 0, mv: mv === 'auto' ? 'in' : mv, tIn, prev: null };
  });
  shots.forEach((s, i) => {
    const p = shots[i - 1];
    if (p && Math.abs(p.to - s.from) <= 1) {
      s.prev = p.i;
      const ov = ENTRY_OVERLAP[s.tIn];
      if (ov) p.end = Math.max(p.end, s.from + kf(ov));
      if (s.tIn === 'wipe') s.lead = Math.min(kf(WIPE_LEAD), p.to - p.from);
    } else if (!['cut', 'flash', 'dip', 'punch'].includes(s.tIn)) {
      warn(`shot ${s.id}: transitionIn "${s.tIn}" needs an adjacent previous shot → cut`);
      s.tIn = 'cut';
    }
    if (p && s.from > p.to + 1) warn(`gap ${((s.from - p.to) / fps).toFixed(2)} s before shot ${s.id} renders black`);
    if (s.tIn === 'whip' && p && p.to - p.from < kf(20)) warn(`shot ${p.id}: whip origin should hold ≥20f (has ${p.to - p.from}f)`);
    if (s.tIn === 'whip' && s.to - s.from < kf(WHIP_WIN)) warn(`shot ${s.id}: whip landing shot shorter than the ${WHIP_WIN}f brake`);
  });
  const shotAt = (f: number) => {
    for (let i = shots.length - 1; i >= 0; i--) if (f >= shots[i].from && f < shots[i].to) return shots[i];
    return undefined;
  };
  const byId = (id: unknown) => shots.find((s) => s.id === id);

  // ── overlays ──
  const hooks: HookF[] = [];
  const freezes: FreezeF[] = [];
  const titles: { o: { start: number; dur: number; props: Record<string, any> } }[] = [];
  const terms: TermF[] = [];
  const callouts: CalloutF[] = [];
  const tags: TagsF[] = [];
  const words: WordF[] = [];
  const lowers: LowerF[] = [];
  const stats: StatF[] = [];
  const endcards: EndF[] = [];
  for (const o of plan.overlays ?? []) {
    const p = o.props ?? {};
    const from = F(o.start);
    const to = F(o.start + o.dur);
    switch (o.type) {
      case 'hook': {
        const sh = byId(p.shot) ?? shotAt(from) ?? shots.find((s) => s.to > from && s.from < to);
        if (!sh) {
          warn(`hook at ${o.start}s: no shot under it to show through the letters → skipped`);
          break;
        }
        let takeover = p.takeoverAt != null ? F(p.takeoverAt) : to - Math.max(kf(30), Math.round(fps));
        if (takeover - from < kf(56)) {
          warn(`hook at ${o.start}s: needs ≥${kf(56)}f before the takeover (drift + breath + rush) → moved`);
          takeover = from + kf(56);
        }
        if (Math.max(to, sh.to) - takeover < kf(30)) warn(`hook at ${o.start}s: hold after takeover < 30f`);
        const lines = (p.lines ?? [p.text ?? '']).map((l: string) => String(l).replace(/\*/g, '')).filter(Boolean);
        hooks.push({ from, to, takeover, shot: sh.i, lines, sub: p.sub ? String(p.sub).replace(/\*/g, '') : undefined, origin: p.origin });
        break;
      }
      case 'freeze': {
        const sh = byId(p.shot) ?? shotAt(from);
        if (!sh) {
          warn(`freeze at ${o.start}s: shot ${p.shot ?? '?'} not found → skipped`);
          break;
        }
        const hold = to - from;
        if (hold < kf(45)) warn(`freeze at ${o.start}s: hold ${hold}f < 45f`);
        freezes.push({ shot: sh.i, at: from, hold, flash: p.flash !== false });
        break;
      }
      case 'title':
        titles.push({ o: { start: o.start, dur: o.dur, props: p } });
        break;
      case 'checklist': {
        const items = [...(p.items ?? [])].sort((a: any, b: any) => a.at - b.at);
        if (p.title) warn(`checklist at ${o.start}s: "title" is not drawn in this style (terms only)`);
        items.forEach((it: any, j: number) => {
          const f0 = F(it.at);
          const nxt = items[j + 1];
          const sh = shotAt(f0);
          let t1 = it.until != null ? F(it.until) : Math.min(nxt ? F(nxt.at) : Infinity, sh ? sh.to : Infinity, to);
          if (!isFinite(t1)) t1 = to;
          if (t1 - f0 < kf(20)) warn(`checklist item "${it.text}" visible only ${t1 - f0}f`);
          terms.push({ text: String(it.text).toUpperCase(), from: f0, to: t1 });
        });
        break;
      }
      case 'callout':
        callouts.push({ text: p.text, sub: p.sub, idx: p.idx, from, to, target: p.target ?? p.anchor ?? [W / 2, H / 2], anchor: p.anchor, side: p.side });
        break;
      case 'tags':
        tags.push({ from, to, top: p.top, items: (p.items ?? []).map((it: any) => ({ text: String(it.text).toUpperCase(), at: F(it.at ?? o.start) })) });
        break;
      case 'word':
        words.push({
          from,
          to,
          lines: (p.lines ?? [{ text: p.text, sub: p.sub, at: o.start }]).map((l: any) => ({ text: l.text, sub: l.sub, at: F(l.at ?? o.start) })),
        });
        break;
      case 'lower':
        lowers.push({ name: p.name, role: p.role, from, to });
        break;
      case 'stat':
        stats.push({ value: String(p.value), unit: p.unit, label: p.label, from, to });
        break;
      case 'endcard': {
        let tIn = p.transitionIn ?? 'dip';
        if (!['dip', 'cut', 'flash'].includes(tIn)) {
          warn(`endcard transitionIn "${tIn}" → dip`);
          tIn = 'dip';
        }
        endcards.push({ from, to, cta: p.cta, tIn });
        break;
      }
      default:
        warn(`overlay type "${o.type}" at ${o.start}s is not supported by doc-concrete-short → skipped`);
    }
  }

  // ── section labels (big title → corner label). PLAN_SCHEMA v1.1: section titles are shown through
  // `title` overlays when the plan has them (sections then only give each label its end); a plan
  // without title overlays shows its `sections` directly. ──
  const secs = [...(plan.sections ?? [])].sort((a, b) => a.start - b.start);
  const eyebrowOf = (sub: unknown, num: string) => (sub ? String(sub).toUpperCase() : num ? `PHẦN ${num}` : '');
  const chapters: ChapterF[] = titles.length
    ? titles.map((t, i) => {
        const p = t.o.props;
        const sec = secs.find((x) => t.o.start >= x.start - 0.5 && t.o.start < x.end);
        const num = ordinal(p.num ?? sec?.num, i, (plan as any).locale);
        const end = sec ? Math.max(sec.end, t.o.start + t.o.dur) : t.o.start + t.o.dur;
        return { num, title: String(p.text ?? sec?.title ?? '').toUpperCase(), eyebrow: eyebrowOf(p.sub ?? sec?.sub, num), at: F(t.o.start), until: F(end) };
      })
    : secs.map((x, i) => {
        const num = ordinal(x.num, i, (plan as any).locale);
        return { num, title: x.title.toUpperCase(), eyebrow: eyebrowOf(x.sub, num), at: F(x.start), until: F(x.end) };
      });
  chapters.sort((a, b) => a.at - b.at);
  chapters.forEach((c, i) => {
    const n = chapters[i + 1];
    if (n && c.until > n.at) c.until = n.at; // labels never stack
    if (c.until - c.at < kf(70)) warn(`section "${c.title}": ${c.until - c.at}f is short for reveal 16f + stand 22f + demote 26f`);
    if (c.title.split(/\s+/).length > 4) warn(`section "${c.title}": section titles want ≤3 words (>4 Vietnamese syllables)`);
  });

  // ── captions: shown 2f before the phrase; held through pauses inside a sentence, +14f after a
  // sentence end; dark ink on the light hook stage, leaving 24f before the burst; never starting
  // inside a light-leak peak; never two on screen ──
  const leaks = shots.filter((s) => s.tIn === 'leak').map((s) => s.from);
  const groups = [...(plan.captionGroups ?? [])].sort((a, b) => a.s - b.s);
  const caps: CapF[] = groups.map((g, i) => {
    const from = F(g.s) - 2;
    const endF = F(g.e);
    const nxt = groups[i + 1];
    const nf = nxt ? F(nxt.s) - 2 : Infinity;
    const hold = !SENTENCE_END.test(g.text) && nf - endF <= Math.round(2.5 * fps);
    return { text: g.text, from, to: hold ? nf : endF + 14, tone: 'light', emph: !!g.emph };
  });
  for (const c of caps) {
    const h = hooks.find((x) => c.from >= x.from - 2 && c.from < x.takeover);
    if (h) {
      c.tone = 'dark';
      c.to = Math.min(c.to, h.takeover - 24);
    }
    for (const L of leaks) if (c.from >= L - 4 && c.from < L + 6) c.from = L + 6;
  }
  caps.sort((a, b) => a.from - b.from);
  caps.forEach((c, i) => {
    if (caps[i + 1]) c.to = Math.min(c.to, caps[i + 1].from);
  });
  const captions = caps.filter((c) => c.to - c.from >= 3);

  // ── light / full-frame budget (≤2 light effects, ≤3 full-frame hits) ──
  const lightFx = shots.filter((s) => s.tIn === 'leak' || s.tIn === 'flash').length;
  if (lightFx > 2) warn(`${lightFx} light effects (leak/flash) — at most 2 per film`);
  const hits = hooks.length + freezes.filter((f) => f.flash).length + shots.filter((s) => s.tIn === 'flash').length;
  if (hits > 3) warn(`${hits} full-frame hits (hook burst, freeze flash, flash cut) — at most 3 per film`);

  return { fps, W, H, k, kf, F, total, shots, hooks, freezes, chapters, terms, callouts, tags, words, lowers, stats, endcards, captions, leaks, warnings };
};
