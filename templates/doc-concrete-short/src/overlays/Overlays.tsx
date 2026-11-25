// Type layer in the "documentary concrete" style: no boxes, pills, icons, rules above labels or leader
// lines (cutkit RULES 3–5). Text enters by opacity + tracking settle only (a soft ease-out of ~21f),
// with a soft shadow; brand colours from brand.json.
import React, { useMemo } from 'react';
import { AbsoluteFill, useCurrentFrame } from 'remotion';
import { EASE, Grain, SpeedBlur, Vignette, bezier, mix, ramp, velocity } from '../lib/fx';
import { FONT, balance, fitSize, measure, useFilm } from '../brand';
import type { CalloutF, CapF, ChapterF, LowerF, StatF, TagsF, TermF, WordF } from '../model';

const PRO = bezier(0, 0, 0.2, 1);
const SHADOW = '0 2px 3px rgba(0,0,0,0.5), 0 6px 30px rgba(0,0,0,0.5)';

// ── Captions: film-style subtitles, a short opacity fade on the phrase boundary; dark ink on the
// light hook stage. '|' in the text = forced line break; too-wide groups are balanced on two lines. ──
export const CaptionLine: React.FC<{ cap: CapF }> = ({ cap }) => {
  const f = useCurrentFrame(); // local to the caption's Sequence
  const { L, T, M } = useFilm();
  const { size, bottom, maxWidth } = L.caption;
  const dur = cap.to - cap.from;
  const o = Math.min(ramp(f, 0, 5, EASE.out), 1 - ramp(f, dur - 4, 4, EASE.linear));
  const light = cap.tone === 'light';
  const lines = useMemo(() => {
    const ls = cap.text.split(/[|\n]/).map((l) => l.trim());
    return ls.flatMap((l) => (measure(l, 800, size, -0.005) > maxWidth ? balance(l) : [l]));
  }, [cap.text, size, maxWidth]);
  const fs = Math.min(size, fitSize(lines, 800, size, maxWidth, -0.005));
  return (
    <AbsoluteFill style={{ pointerEvents: 'none' }}>
      <div style={{ position: 'absolute', left: (M.W - maxWidth) / 2, width: maxWidth, top: 0, height: bottom, display: 'flex', alignItems: 'flex-end', justifyContent: 'center' }}>
        <div
          style={{
            opacity: o,
            fontFamily: FONT,
            fontWeight: 800,
            fontSize: fs,
            lineHeight: 1.24,
            letterSpacing: '-0.005em',
            textAlign: 'center',
            color: light ? (cap.emph ? T.primary : T.ink) : T.textDark,
            textShadow: light ? '0 2px 3px rgba(0,0,0,0.55), 0 4px 24px rgba(0,0,0,0.5)' : 'none',
            whiteSpace: 'nowrap',
          }}
        >
          {lines.map((line, i) => (
            <div key={i}>{line}</div>
          ))}
        </div>
      </div>
    </AbsoluteFill>
  );
};

// ── Section label (Cutkit): the section title appears large in the middle of the frame with its small
// eyebrow above, stands a moment, then shrinks and flies to the top-left corner where it stays as a
// small label «Phần 1  TITLE» (the number in brand colour) until the section ends. ──
const CH_IN = 16; // reveal
const CH_STAND = 22; // hero hold
const CH_FLY = 26; // flight to the corner
const FLY_EASE = bezier(0.55, 0, 0.25, 1);

export const ChapterLabel: React.FC<{ c: ChapterF }> = ({ c }) => {
  const frame = useCurrentFrame();
  const { L, M, T } = useFilm();
  const g = L.chapter;
  const k = M.kf;
  const f = frame - c.at;
  if (frame < c.at || frame >= c.until) return null;
  const heroSize = Math.min(g.heroMax, fitSize([c.title], 900, g.heroMax, g.heroWidth, 0.01));
  const heroW = measure(c.title, 900, heroSize, 0.01);
  const numSize = g.label * 0.82;
  const numW = measure(c.num, 800, numSize, 0.04);
  const scale = g.label / heroSize;
  const fly0 = k(CH_IN + CH_STAND);
  const pos = (fr: number) => ramp(fr, fly0, k(CH_FLY), FLY_EASE);
  const t = pos(f);
  // title box: top-left corner, hero (centred on hero point) → label (after the number in the slot)
  const x = mix(g.hero.x - heroW / 2, g.slot.x + numW + g.label * 0.5, t);
  const y = mix(g.hero.y - heroSize * 0.6, g.slot.y - g.label * 0.6, t);
  const s = mix(1, scale, t);
  const reveal = ramp(f, 0, k(CH_IN), EASE.out);
  const out = 1 - ramp(frame, c.until - k(8), k(8), EASE.linear);
  const v = Math.abs(velocity(pos, f)) * 40;
  const eyebrowO = reveal * (1 - ramp(f, fly0, k(10), EASE.linear)) * out;
  const numO = ramp(f, fly0 + k(CH_FLY) - k(6), k(10), EASE.out) * out;
  const shadow = '0 2px 4px rgba(0,0,0,0.45), 0 8px 34px rgba(0,0,0,0.45)';
  return (
    <AbsoluteFill style={{ pointerEvents: 'none' }}>
      {eyebrowO > 0.01 && (
        <div
          style={{
            position: 'absolute',
            left: 0,
            width: M.W,
            top: g.hero.y - heroSize * 0.6 - 48,
            textAlign: 'center',
            fontFamily: FONT,
            fontWeight: 800,
            fontSize: 28,
            letterSpacing: '0.24em',
            color: T.primary,
            opacity: eyebrowO,
            textShadow: shadow,
          }}
        >
          {c.eyebrow}
        </div>
      )}
      {numO > 0.01 && (
        <div style={{ position: 'absolute', left: g.slot.x, top: g.slot.y - numSize * 0.62, fontFamily: FONT, fontWeight: 800, fontSize: numSize, letterSpacing: '0.04em', color: T.primary, opacity: numO, textShadow: shadow, whiteSpace: 'nowrap' }}>
          {c.num}
        </div>
      )}
      <SpeedBlur vx={v} amount={0.15} max={8}>
        <div
          style={{
            position: 'absolute',
            left: x,
            top: y,
            transform: `scale(${s.toFixed(4)})`,
            transformOrigin: '0 0',
            fontFamily: FONT,
            fontWeight: 900,
            fontSize: heroSize,
            lineHeight: 1.2,
            letterSpacing: `${mix(0.08, 0.01, reveal).toFixed(3)}em`,
            color: T.ink,
            whiteSpace: 'nowrap',
            opacity: reveal * out,
            textShadow: shadow,
          }}
        >
          {c.title}
        </div>
      </SpeedBlur>
    </AbsoluteFill>
  );
};

const useEntry = (from: number, to: number) => {
  const f = useCurrentFrame();
  const inT = ramp(f, from, 21, PRO);
  const outT = 1 - ramp(f, to - 6, 6, EASE.linear);
  return { f, inT, o: Math.min(1, inT * 1.4) * outT, track: (a: number, b: number) => `${mix(a, b, inT).toFixed(3)}em` };
};

// ── Checklist term: what the inspection is, set like a documentary lower third, on its word. No box,
// no icon, no rule above (user feedback v5). ──
export const CheckTerm: React.FC<{ t: TermF }> = ({ t }) => {
  const { L, T, M } = useFilm();
  const { f, inT, o } = useEntry(t.from, t.to);
  const size = useMemo(() => Math.min(L.term.size, fitSize([t.text], 900, L.term.size, M.W - 2 * L.safe.side, 0.1)), [t.text, L, M.W]);
  if (f < t.from || f >= t.to) return null;
  return (
    <div style={{ position: 'absolute', left: L.term.x, top: L.term.top, opacity: o, fontFamily: FONT, pointerEvents: 'none' }}>
      <div style={{ fontWeight: 900, fontSize: size, lineHeight: 1, letterSpacing: `${mix(0.1, 0.005, inT).toFixed(3)}em`, color: T.ink, textShadow: SHADOW, whiteSpace: 'nowrap' }}>{t.text}</div>
    </div>
  );
};

// ── Tags (v1.1): a stack of emphasis labels, each landing on its word, all leaving together. ──
export const Tags: React.FC<{ t: TagsF }> = ({ t }) => {
  const f = useCurrentFrame();
  const { L, T, M } = useFilm();
  const size = useMemo(() => Math.min(64, fitSize(t.items.map((i) => i.text), 900, 64, M.W - 2 * L.safe.side, 0.1)), [t, L, M.W]);
  if (f < t.from || f >= t.to) return null;
  const top = Math.max(L.safe.top, t.top ?? L.term.top - (t.items.length - 1) * size * 1.2);
  const outT = 1 - ramp(f, t.to - 6, 6, EASE.linear);
  const stackH = t.items.length * size * 1.2;
  const stackW = Math.max(...t.items.map((i) => measure(i.text, 900, size, 0.1)));
  const firstIn = ramp(f, t.items[0]?.at ?? t.from, 21, PRO);
  return (
    <div style={{ position: 'absolute', left: L.term.x, top, fontFamily: FONT, pointerEvents: 'none', whiteSpace: 'nowrap' }}>
      {/* VIS-07: soft local scrim behind the stack (shadow alone failed on bright sky) */}
      <div style={{ position: 'absolute', left: -90, top: -70, width: stackW + 180, height: stackH + 140, opacity: Math.min(1, firstIn * 1.4) * outT,
        background: 'radial-gradient(ellipse 50% 50% at 50% 50%, rgba(0,0,0,0.62) 0%, rgba(0,0,0,0.5) 55%, rgba(0,0,0,0) 100%)' }} />
      {t.items.map((it, i) => {
        if (f < it.at) return null;
        const inT = ramp(f, it.at, 21, PRO);
        return (
          <div key={i} style={{ position: 'absolute', top: i * size * 1.2, opacity: Math.min(1, inT * 1.4) * outT, fontWeight: 900, fontSize: size, lineHeight: 1, letterSpacing: `${mix(0.1, 0.005, inT).toFixed(3)}em`, color: T.ink, textShadow: SHADOW }}>
            {it.text}
          </div>
        );
      })}
    </div>
  );
};

// ── Callout: a label set beside its target point (right of it, or left when it would overflow),
// clamped into the safe area. No leader line, no marker. ──
export const Callout: React.FC<{ c: CalloutF }> = ({ c }) => {
  const { L, T, M } = useFilm();
  const { f, o, track } = useEntry(c.from, c.to);
  const geo = useMemo(() => {
    const maxW = M.W - 2 * L.safe.side;
    const size = Math.min(64, fitSize([c.text], 900, 64, maxW * 0.7, 0.08));
    const w = Math.max(measure(c.text, 900, size, 0.08), c.sub ? measure(c.sub, 800, 28, 0.2) : 0);
    const gapX = 48;
    const [ax, ay] = c.anchor ?? c.target;
    let align: 'left' | 'right' = c.side === 'left' ? 'right' : 'left'; // side = which side of the point the text sits
    let x = c.anchor ? (align === 'left' ? ax : ax - w) : align === 'left' ? ax + gapX : ax - gapX - w;
    if (!c.side && x + w > M.W - L.safe.side) {
      x = ax - gapX - w;
      align = 'right';
    }
    x = Math.max(L.safe.side, Math.min(M.W - L.safe.side - w, x));
    const h = size + (c.sub ? 44 : 0);
    const maxY = L.caption.bottom - 2 * L.caption.size * 1.24 - 30 - h; // stay above a two-line caption
    const y = Math.max(L.safe.top, Math.min(maxY, ay - h / 2));
    return { size, x, y, w, align };
  }, [c, L, M.W, M.H]);
  if (f < c.from || f >= c.to) return null;
  return (
    <div style={{ position: 'absolute', left: geo.x, top: geo.y, width: geo.w + 4, textAlign: geo.align, opacity: o, fontFamily: FONT, pointerEvents: 'none', whiteSpace: 'nowrap' }}>
      <div style={{ fontWeight: 900, fontSize: geo.size, lineHeight: 1, letterSpacing: track(0.08, 0.005), color: T.ink, textShadow: SHADOW }}>{c.text}</div>
      {(c.sub || c.idx) && (
        <div style={{ marginTop: 14, fontWeight: 800, fontSize: 28, letterSpacing: track(0.3, 0.2), color: T.primary, textShadow: SHADOW }}>
          {c.idx && <span style={{ fontWeight: 500, color: T.ink, opacity: 0.75, marginRight: 14 }}>{c.idx}</span>}
          {c.sub}
        </div>
      )}
    </div>
  );
};

// ── Word (slogan): heavy centred lines, each on its own word, over a soft local shade. ──
export const WordLines: React.FC<{ w: WordF }> = ({ w }) => {
  const f = useCurrentFrame();
  const { L, T } = useFilm();
  const g = L.word;
  const size = useMemo(() => Math.min(g.size, fitSize(w.lines.map((l) => l.text), 900, g.size, g.maxWidth, 0.06)), [w, g]);
  if (f < w.from || f >= w.to) return null;
  const rowH = size * 1.12 + 52;
  const top0 = g.cy - (w.lines.length * rowH) / 2;
  const outT = 1 - ramp(f, w.to - 10, 10, EASE.linear);
  const shade = ramp(f, w.from, 12, EASE.out) * outT;
  return (
    <AbsoluteFill style={{ pointerEvents: 'none', fontFamily: FONT }}>
      {/* VIS-07: scrim strong enough for white type on bright frames (was 0.42) */}
      <div style={{ position: 'absolute', inset: 0, opacity: shade, background: `radial-gradient(ellipse 72% ${Math.round(w.lines.length * 7 + 5)}% at 50% ${g.cy}px, rgba(0,0,0,0.66) 0%, rgba(0,0,0,0.42) 55%, rgba(0,0,0,0) 100%)` }} />
      {w.lines.map((l, i) => {
        const inT = ramp(f, l.at, 21, PRO);
        return (
          <div key={i} style={{ position: 'absolute', left: 0, right: 0, top: top0 + i * rowH, textAlign: 'center', opacity: Math.min(1, inT * 1.4) * outT, whiteSpace: 'nowrap' }}>
            <div style={{ fontWeight: 900, fontSize: size, lineHeight: 1.12, letterSpacing: `${mix(0.08, 0.01, inT).toFixed(3)}em`, color: T.ink, textShadow: SHADOW }}>{l.text}</div>
            {l.sub && <div style={{ marginTop: 6, fontWeight: 800, fontSize: 30, letterSpacing: `${mix(0.36, 0.22, inT).toFixed(3)}em`, color: T.primary, textShadow: SHADOW }}>{l.sub}</div>}
          </div>
        );
      })}
    </AbsoluteFill>
  );
};

// ── Lower third: name in the display weight, role in brand colour, tracked. ──
export const Lower: React.FC<{ l: LowerF }> = ({ l }) => {
  const { L, T, M } = useFilm();
  const { f, o, track } = useEntry(l.from, l.to);
  const size = useMemo(() => Math.min(60, fitSize([l.name ?? ''], 900, 60, M.W - 2 * L.safe.side, 0.05)), [l.name, L, M.W]);
  if (f < l.from || f >= l.to) return null;
  return (
    <div style={{ position: 'absolute', left: L.lower.x, top: L.lower.top, opacity: o, fontFamily: FONT, pointerEvents: 'none', whiteSpace: 'nowrap' }}>
      <div style={{ fontWeight: 900, fontSize: size, lineHeight: 1.05, letterSpacing: track(0.05, 0), color: T.ink, textShadow: SHADOW }}>{l.name}</div>
      {l.role && <div style={{ marginTop: 12, fontWeight: 800, fontSize: 30, letterSpacing: track(0.28, 0.18), color: T.primary, textShadow: SHADOW }}>{l.role}</div>}
    </div>
  );
};

// ── Stat: one real number, large, with unit and label. No count-up (only the true value is shown). ──
export const Stat: React.FC<{ s: StatF }> = ({ s }) => {
  const { L, T } = useFilm();
  const { f, o, track } = useEntry(s.from, s.to);
  if (f < s.from || f >= s.to) return null;
  return (
    <div style={{ position: 'absolute', left: L.stat.x, top: L.stat.cy, transform: 'translateY(-50%)', opacity: o, fontFamily: FONT, pointerEvents: 'none', whiteSpace: 'nowrap' }}>
      <div style={{ fontWeight: 900, fontSize: 200, lineHeight: 1, letterSpacing: track(0.04, -0.02), color: T.ink, textShadow: SHADOW, fontVariantNumeric: 'tabular-nums' }}>
        {s.value}
        {s.unit && <span style={{ fontSize: 80, marginLeft: 16, color: T.primary }}>{s.unit}</span>}
      </div>
      {s.label && <div style={{ marginTop: 18, fontWeight: 800, fontSize: 34, letterSpacing: track(0.24, 0.14), color: T.ink, textShadow: SHADOW }}>{s.label}</div>}
    </div>
  );
};

// ── Film look over footage: subtitle scrim at the bottom, a lighter one at the top for the chapter
// label, vignette and grain. ──
export const FilmLook: React.FC<{ vg: number; scrim: number }> = ({ vg, scrim }) => {
  const { L } = useFilm();
  return (
    <AbsoluteFill style={{ pointerEvents: 'none' }}>
      {scrim > 0 && <AbsoluteFill style={{ opacity: scrim, background: L.scrim }} />}
      {vg > 0 && (
        <AbsoluteFill style={{ opacity: vg }}>
          <Vignette strength={0.3} inner={0.5} color="#0c0a09" />
          <Grain opacity={0.05} step={2} />
        </AbsoluteFill>
      )}
    </AbsoluteFill>
  );
};
