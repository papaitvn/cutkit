// Type layer of brand-film-wide: premium editorial documentary. Text sits on the picture with soft local
// shade pools — no boxes, glass cards, pills, icons, leader lines or short bars above labels (cutkit
// RULES 3–5), no fade-and-rise "web" entrances. Entrances are horizontal soft-mask wipes (a line being
// "printed" left→right), tracking settles and digit slots; exits are short fades. Brand fonts/colours only.
import React, { useMemo } from 'react';
import { AbsoluteFill, Img, useCurrentFrame } from 'remotion';
import { EASE, Grain, SpeedBlur, Vignette, bezier, mix, ramp } from '../lib/fx';
import { FONT, fitSize, measure, mixHex, rgba, useFilm } from '../brand';
import { CH, type BrandF, type CapF, type ChapterF, type InterviewF, type PlaceF, type QuoteF, type StatF } from '../model';

const PRO = bezier(0, 0, 0.2, 1); // soft ease-out for text entrances (~21f)
const SHADOW = '0 2px 3px rgba(0,0,0,0.45), 0 6px 28px rgba(0,0,0,0.45)';

/** soft-edged left→right reveal mask (p 0→1). Horizontal only, so diacritics are never clipped. */
const wipe = (p: number, edge = 0.22, dir: 'right' | 'up' = 'right'): React.CSSProperties => {
  if (p >= 1) return {};
  const a = mix(-edge, 1, p) * 100;
  const m = `linear-gradient(${dir === 'right' ? '90deg' : '0deg'}, #000 ${a.toFixed(2)}%, transparent ${(a + edge * 100).toFixed(2)}%)`;
  return { WebkitMaskImage: m, maskImage: m };
};
const out = (f: number, to: number, len = 8) => 1 - ramp(f, to - len, len, EASE.linear);

/** greedy word wrap at a fixed size */
const wrap = (text: string, weight: number, size: number, maxW: number) => {
  const words = text.split(/\s+/).filter(Boolean);
  const lines: string[] = [];
  let cur = '';
  for (const w of words) {
    const t = cur ? `${cur} ${w}` : w;
    if (cur && measure(t, weight, size) > maxW) {
      lines.push(cur);
      cur = w;
    } else cur = t;
  }
  if (cur) lines.push(cur);
  return lines;
};

// ── Subtitles: film-style, centred, phrase groups from the plan ('|' = forced break). ──
export const CaptionLine: React.FC<{ cap: CapF }> = ({ cap }) => {
  const f = useCurrentFrame(); // local to its Sequence
  const { L, T, M } = useFilm();
  const { size, bottom, maxWidth } = L.caption;
  const dur = cap.to - cap.from;
  const o = Math.min(ramp(f, 0, 4, EASE.out), 1 - ramp(f, dur - 4, 4, EASE.linear));
  const lines = useMemo(() => cap.text.split(/[|\n]/).flatMap((l) => wrap(l.trim(), 800, size, maxWidth)), [cap.text, size, maxWidth]);
  return (
    <AbsoluteFill style={{ pointerEvents: 'none' }}>
      <div style={{ position: 'absolute', left: (M.W - maxWidth) / 2, width: maxWidth, top: 0, height: bottom, display: 'flex', alignItems: 'flex-end', justifyContent: 'center' }}>
        <div style={{ opacity: o, fontFamily: FONT, fontWeight: 800, fontSize: size, lineHeight: 1.28, textAlign: 'center', color: cap.emph ? T.primary : T.ink, textShadow: '0 2px 3px rgba(0,0,0,0.6), 0 4px 22px rgba(0,0,0,0.5)', whiteSpace: 'nowrap' }}>
          {lines.map((l, i) => (
            <div key={i}>{l}</div>
          ))}
        </div>
      </div>
    </AbsoluteFill>
  );
};

// ── Chapter card (Cutkit): the chapter number set very large (body weight) with the kicker (brand colour)
// and the chapter name beside it, printed in left→right over a soft local shade. At `demote` the block
// shrinks toward the top-left corner and dissolves into a small corner label «Phần 1  NAME» (number in
// brand colour) that stays until the chapter ends. ──
export const ChapterCard: React.FC<{ c: ChapterF }> = ({ c }) => {
  const frame = useCurrentFrame();
  const { L, T, M } = useFilm();
  const g = L.chapter;
  const kf = M.kf;
  if (frame < c.at || frame >= c.until) return null;
  const f = frame - c.at;
  const numSize = Math.min(g.num, fitSize([c.num], 500, g.num, g.titleMax * 0.75));
  const numW = measure(c.num, 500, numSize);
  const nameSize = Math.min(g.title, Math.round(numSize * 0.34));
  const nameX = g.x + numW + numSize * 0.22;
  const nameW = M.W * 0.94 - nameX;
  const nameFit = Math.min(nameSize, fitSize([c.title], 900, nameSize, Math.max(100, nameW)));
  const base = g.cy; // baseline of the number

  const print = ramp(f, 0, kf(CH.reveal), EASE.swift);
  const nameIn = ramp(f, kf(6), kf(20), PRO);
  const d = frame - c.demote;
  const fly = ramp(d, 0, kf(CH.demote), EASE.smooth);
  const heroO = 1 - ramp(d, kf(CH.demote) * 0.45, kf(CH.demote) * 0.55, EASE.linear);
  const labelIn = ramp(d, kf(CH.demote) * 0.6, kf(16), PRO);
  const o = out(frame, c.until);
  // flight: scale about the block's top-left toward the corner slot
  const s = mix(1, 0.4, fly);
  const tx = mix(0, g.slot.x - g.x, fly);
  const ty = mix(0, g.slot.y - (base - numSize * 0.8), fly);
  return (
    <AbsoluteFill style={{ pointerEvents: 'none', fontFamily: FONT }}>
      {heroO > 0.01 && (
        <AbsoluteFill style={{ opacity: heroO * o }}>
          <AbsoluteFill
            style={{
              opacity: (1 - fly) * print,
              background: `radial-gradient(ellipse 48% 42% at ${(((g.x + g.titleMax * 0.4) / M.W) * 100).toFixed(1)}% ${((base / M.H) * 100).toFixed(1)}%, ${rgba(T.shade, 0.5)} 0%, ${rgba(T.shade, 0)} 100%)`,
            }}
          />
          <div style={{ position: 'absolute', left: 0, top: 0, width: M.W, height: M.H, transform: `translate(${tx.toFixed(2)}px, ${ty.toFixed(2)}px) scale(${s.toFixed(4)})`, transformOrigin: `${g.x}px ${base - numSize * 0.8}px` }}>
            <div style={{ position: 'absolute', left: g.x, top: base - numSize * 0.95, fontWeight: 500, fontSize: numSize, lineHeight: 1.1, color: T.ink, textShadow: SHADOW, whiteSpace: 'nowrap', ...wipe(print) }}>
              {c.num}
            </div>
            {c.kicker && (
              <div style={{ position: 'absolute', left: nameX, top: base - nameFit * 1.05 - g.kicker * 1.3, fontWeight: 800, fontSize: g.kicker * 0.8, letterSpacing: '0.2em', color: T.primary, opacity: nameIn, textShadow: SHADOW, whiteSpace: 'nowrap' }}>
                {c.kicker}
              </div>
            )}
            <div style={{ position: 'absolute', left: nameX, top: base - nameFit * 1.02, fontWeight: 900, fontSize: nameFit, lineHeight: 1.1, letterSpacing: `${mix(0.12, 0.02, nameIn).toFixed(3)}em`, color: T.ink, opacity: nameIn, textShadow: SHADOW, whiteSpace: 'nowrap' }}>
              {c.title}
            </div>
          </div>
        </AbsoluteFill>
      )}
      {labelIn > 0 && (
        <div style={{ position: 'absolute', left: g.slot.x, top: g.slot.y, fontSize: g.label, lineHeight: 1.2, whiteSpace: 'nowrap', textShadow: SHADOW, opacity: o, ...wipe(labelIn) }}>
          <span style={{ fontWeight: 500, color: T.primary }}>{c.num}</span>
          <span style={{ fontWeight: 800, color: T.ink, marginLeft: '0.6em', letterSpacing: '0.04em' }}>{c.title}</span>
        </div>
      )}
    </AbsoluteFill>
  );
};

// ── Interview lower third: name (black weight) and "ROLE · ORG" (org in brand colour), lower left,
// printed in by soft wipes over a local shade; no plate, no bar. ──
export const Interview: React.FC<{ l: InterviewF }> = ({ l }) => {
  const f = useCurrentFrame();
  const { L, T, M } = useFilm();
  const g = L.lower;
  const size = useMemo(() => Math.min(g.name, fitSize([l.name], 900, g.name, M.W * 0.5, 0)), [l.name, g, M.W]);
  if (f < l.from || f >= l.to) return null;
  const nIn = ramp(f, l.from, M.kf(20), PRO);
  const rIn = ramp(f, l.from + M.kf(8), M.kf(22), PRO);
  const o = out(f, l.to, M.kf(8));
  const shade = ramp(f, l.from, M.kf(12), EASE.out) * o;
  return (
    <AbsoluteFill style={{ pointerEvents: 'none', fontFamily: FONT }}>
      <div style={{ position: 'absolute', inset: 0, opacity: shade, background: `radial-gradient(ellipse ${L.r(760)}px ${L.r(230)}px at ${g.x + L.r(220)}px ${g.bottom - L.r(40)}px, rgba(12,10,9,0.5) 0%, rgba(12,10,9,0) 100%)` }} />
      <div style={{ position: 'absolute', left: g.x, bottom: M.H - g.bottom, opacity: o, whiteSpace: 'nowrap' }}>
        <div style={{ ...wipe(nIn), fontWeight: 900, fontSize: size, lineHeight: 1.18, letterSpacing: `${mix(0.03, 0, nIn).toFixed(3)}em`, color: T.ink, textShadow: SHADOW }}>{l.name}</div>
        {(l.role || l.org) && (
          <div style={{ ...wipe(rIn), marginTop: L.r(10), fontWeight: 800, fontSize: g.role, letterSpacing: `${mix(0.26, 0.16, rIn).toFixed(3)}em`, color: T.ink, textShadow: SHADOW }}>
            {l.role && <span style={{ opacity: 0.88 }}>{l.role.toUpperCase()}</span>}
            {l.role && l.org && <span style={{ opacity: 0.55, margin: `0 ${L.r(14)}px` }}>·</span>}
            {l.org && <span style={{ color: T.primary }}>{l.org.toUpperCase()}</span>}
          </div>
        )}
      </div>
    </AbsoluteFill>
  );
};

// ── Pull quote: the picture steps back (dim + soft blur, drawn by Main), a large brand-colour opening
// quote mark, the words printed line by line, attribution last. ──
export const Quote: React.FC<{ q: QuoteF }> = ({ q }) => {
  const f = useCurrentFrame();
  const { L, T, M } = useFilm();
  const g = L.quote;
  const geo = useMemo(() => {
    let size = g.size;
    let lines: string[] = [];
    for (let i = 0; i < 6; i++) {
      lines = q.lines.flatMap((l) => wrap(l, 800, size, g.maxWidth));
      if (lines.length <= 4 && lines.every((l) => measure(l, 800, size) <= g.maxWidth)) break;
      size = Math.round(size * 0.9);
    }
    const lh = size * 1.26;
    const top = g.cy - (lines.length * lh) / 2;
    return { size, lines, lh, top };
  }, [q.lines, g]);
  if (f < q.from || f >= q.to) return null;
  const kf = M.kf;
  const o = out(f, q.to, kf(10));
  const markIn = ramp(f, q.from + kf(4), kf(14), EASE.out);
  const step = kf(12);
  const lineAt = (i: number) => q.from + kf(10) + i * step;
  const byAt = lineAt(geo.lines.length) + kf(6);
  const byIn = ramp(f, byAt, kf(21), PRO);
  return (
    <AbsoluteFill style={{ pointerEvents: 'none', fontFamily: FONT, opacity: o }}>
      <div style={{ position: 'absolute', left: g.x - g.mark * 0.55, top: geo.top - g.mark * 0.42, opacity: markIn * 0.95, fontWeight: 900, fontSize: g.mark, lineHeight: 1, color: T.primary }}>“</div>
      {geo.lines.map((l, i) => {
        const p = ramp(f, lineAt(i), kf(20), PRO);
        return (
          <div key={i} style={{ ...wipe(p), position: 'absolute', left: g.x, top: geo.top + i * geo.lh, fontWeight: 800, fontSize: geo.size, lineHeight: 1.26, color: T.ink, textShadow: SHADOW, whiteSpace: 'nowrap' }}>
            {l}
          </div>
        );
      })}
      {(q.by || q.role) && (
        <div style={{ position: 'absolute', left: g.x, top: geo.top + geo.lines.length * geo.lh + L.r(34), opacity: Math.min(1, byIn * 1.4), whiteSpace: 'nowrap', fontSize: L.r(28), letterSpacing: `${mix(0.32, 0.2, byIn).toFixed(3)}em`, textShadow: SHADOW }}>
          {q.by && <span style={{ fontWeight: 900, color: T.ink }}>{q.by.toUpperCase()}</span>}
          {q.by && q.role && <span style={{ fontWeight: 500, color: T.ink, opacity: 0.6, margin: `0 ${L.r(12)}px` }}>·</span>}
          {q.role && <span style={{ fontWeight: 800, color: T.primary }}>{q.role.toUpperCase()}</span>}
        </div>
      )}
    </AbsoluteFill>
  );
};

// ── Stat moment: ONE real number (never counted up — only the true value is ever on screen). Each
// character slides into its own slot (masked, no fade), unit in brand colour, label + context + source.
// The picture is dimmed by Main. ──
export const StatMoment: React.FC<{ s: StatF }> = ({ s }) => {
  const f = useCurrentFrame();
  const { L, T, M } = useFilm();
  const g = L.stat;
  if (f < s.from || f >= s.to) return null;
  const kf = M.kf;
  const o = out(f, s.to, kf(10));
  const chars = Array.from(s.value);
  const right = s.side === 'right';
  const labIn = ramp(f, s.from + kf(10) + chars.length * kf(2), kf(21), PRO);
  const ctxIn = ramp(f, s.from + kf(18) + chars.length * kf(2), kf(21), PRO);
  const slot = (ch: string, i: number, size: number, color: string, weight: number, delay: number) => {
    const p = ramp(f, s.from + delay + i * kf(2), kf(16), EASE.snappy);
    return (
      <span key={i} style={{ display: 'inline-block', overflow: 'hidden', verticalAlign: 'bottom', lineHeight: 1.08, paddingTop: size * 0.12 }}>
        <span style={{ display: 'inline-block', transform: `translateY(${((1 - p) * 105).toFixed(2)}%)`, fontWeight: weight, fontSize: size, color }}>{ch === ' ' ? ' ' : ch}</span>
      </span>
    );
  };
  return (
    <AbsoluteFill style={{ pointerEvents: 'none', fontFamily: FONT, opacity: o }}>
      <div
        style={{
          position: 'absolute',
          ...(right ? { right: M.W - g.xr } : { left: g.x }),
          top: g.cy,
          transform: 'translateY(-58%)',
          textAlign: right ? 'right' : 'left',
          whiteSpace: 'nowrap',
          textShadow: SHADOW,
        }}
      >
        <div style={{ letterSpacing: '-0.03em', fontVariantNumeric: 'tabular-nums', color: T.ink }}>
          {chars.map((ch, i) => slot(ch, i, g.value, T.ink, 500, 0))}
          {s.unit && <span style={{ display: 'inline-block', width: L.r(18) }} />}
          {s.unit && Array.from(s.unit).map((ch, i) => slot(ch, i, g.unit, T.primary, 800, kf(4) + chars.length * kf(2)))}
        </div>
        {s.label && <div style={{ marginTop: L.r(6), opacity: Math.min(1, labIn * 1.4), fontWeight: 900, fontSize: g.label, letterSpacing: `${mix(0.16, 0.05, labIn).toFixed(3)}em`, color: T.ink }}>{s.label.toUpperCase()}</div>}
        {s.context && <div style={{ ...wipe(ctxIn), marginTop: L.r(14), fontWeight: 500, fontSize: g.context, color: T.ink, opacity: 0.86 }}>{s.context}</div>}
        {s.source && <div style={{ marginTop: L.r(22), opacity: 0.6 * ctxIn, fontWeight: 500, fontSize: L.r(20), letterSpacing: '0.04em', color: T.ink }}>{s.source}</div>}
      </div>
    </AbsoluteFill>
  );
};

// ── Place callout: where we are, as type only (no map, no pin). Name printed in, region tracking-settles,
// optional coordinates typed one character per frame (tabular). Corner from `pos`. ──
export const Place: React.FC<{ p: PlaceF }> = ({ p }) => {
  const f = useCurrentFrame();
  const { L, T, M } = useFilm();
  const g = L.place;
  const size = useMemo(() => Math.min(g.name, fitSize([p.name.toUpperCase()], 900, g.name, M.W * 0.5, 0.02)), [p.name, g, M.W]);
  if (f < p.from || f >= p.to) return null;
  const kf = M.kf;
  const o = out(f, p.to, kf(8));
  const right = p.pos === 'tr' || p.pos === 'br';
  const topPos = p.pos === 'tl' || p.pos === 'tr';
  const nIn = ramp(f, p.from, kf(20), PRO);
  const rIn = ramp(f, p.from + kf(8), kf(21), PRO);
  const typed = p.coords ? Math.max(0, Math.min(p.coords.length, Math.floor((f - p.from - kf(16)) / Math.max(1, M.k)))) : 0;
  const shadeX = right ? M.W - g.pad - L.r(260) : g.pad + L.r(260);
  const shadeY = topPos ? g.topY + L.r(70) : g.botY - L.r(60);
  const block: React.CSSProperties = {
    position: 'absolute',
    ...(right ? { right: g.pad } : { left: g.pad }),
    ...(topPos ? { top: g.topY } : { bottom: M.H - g.botY }),
    textAlign: right ? 'right' : 'left',
    whiteSpace: 'nowrap',
    opacity: o,
    textShadow: SHADOW,
  };
  return (
    <AbsoluteFill style={{ pointerEvents: 'none', fontFamily: FONT }}>
      <div style={{ position: 'absolute', inset: 0, opacity: o * ramp(f, p.from, kf(12), EASE.out), background: `radial-gradient(ellipse ${L.r(700)}px ${L.r(220)}px at ${shadeX}px ${shadeY}px, rgba(12,10,9,0.48) 0%, rgba(12,10,9,0) 100%)` }} />
      <div style={block}>
        <div style={{ ...wipe(nIn), fontWeight: 900, fontSize: size, lineHeight: 1.16, letterSpacing: `${mix(0.06, 0.02, nIn).toFixed(3)}em`, color: T.ink }}>{p.name.toUpperCase()}</div>
        {p.region && <div style={{ marginTop: L.r(8), opacity: Math.min(1, rIn * 1.4), fontWeight: 800, fontSize: g.region, letterSpacing: `${mix(0.42, 0.28, rIn).toFixed(3)}em`, color: T.primary }}>{p.region.toUpperCase()}</div>}
        {p.coords && (
          <div style={{ marginTop: L.r(12), fontWeight: 500, fontSize: g.coords, letterSpacing: '0.08em', color: T.ink, opacity: 0.8, fontVariantNumeric: 'tabular-nums' }}>
            {p.coords.slice(0, typed)}
            <span style={{ opacity: 0 }}>{p.coords.slice(typed)}</span>
          </div>
        )}
        {p.note && <div style={{ marginTop: L.r(8), opacity: 0.8 * rIn, fontWeight: 500, fontSize: g.coords, color: T.ink }}>{p.note}</div>}
      </div>
    </AbsoluteFill>
  );
};

// ── Closing brand card: the film dips into the brand paper (a lit editorial page, so a full-colour logo
// reads as designed), the logo settles 3 % over 2 s, the tagline is printed in left→right while its wide
// tracking closes, then CTA and contact. Everything from brand.json / plan props. ──
export const BrandCard: React.FC<{ b: BrandF }> = ({ b }) => {
  const fAbs = useCurrentFrame();
  const { L, T, M, A, brand } = useFilm();
  const g = L.brand;
  const f = fAbs - b.from;
  const kf = M.kf;
  const contact = brand.contact ?? {};
  const contactLine = b.contact ? [contact.phone, contact.email, contact.web].filter(Boolean).join('   ·   ') : '';
  const tagline = b.tagline ?? brand.tagline ?? '';
  const cta = b.cta ?? '';
  const company = b.contact && contact.company ? contact.company.split('|')[0] : '';
  const size = useMemo(() => (tagline ? Math.min(g.tagline, fitSize([tagline.toUpperCase()], 800, g.tagline, M.W * 0.8, 0.16)) : g.tagline), [tagline, g, M.W]);
  if (f < 0 || fAbs >= b.to) return null;
  const wallIn = ramp(f, 0, kf(24), EASE.smooth);
  const logoIn = ramp(f, kf(16), kf(26), EASE.out);
  const logoS = mix(1.03, 1, ramp(f, kf(16), kf(66), EASE.smooth));
  const tagIn = ramp(f, kf(34), kf(36), EASE.swift);
  const ctaIn = ramp(f, kf(58), kf(21), PRO);
  const infoIn = ramp(f, kf(66), kf(21), PRO);
  const logo = A.logo;
  const box = logo ? (() => {
    const s = Math.min(g.logoW / logo.natW, g.logoH / logo.natH);
    return { w: logo.natW * s, h: logo.natH * s };
  })() : null;
  const ink = T.textDark;
  return (
    <AbsoluteFill style={{ pointerEvents: 'none', fontFamily: FONT }}>
      <AbsoluteFill style={{ opacity: wallIn, background: `radial-gradient(ellipse 80% 75% at 50% 42%, ${mixHex(T.paper, '#ffffff', 0.5)} 0%, ${T.paper} 55%, ${mixHex(T.paper, T.textDark, 0.07)} 100%)` }}>
        <Vignette strength={0.06} inner={0.55} color="#2a2420" />
        <Grain opacity={0.035} step={2} />
      </AbsoluteFill>
      {logo && box && (
        <Img
          src={logo.src}
          style={{ position: 'absolute', left: (M.W - box.w) / 2, top: g.cy - box.h / 2, width: box.w, height: box.h, opacity: logoIn, transform: `scale(${logoS.toFixed(4)})` }}
        />
      )}
      <div style={{ position: 'absolute', left: 0, right: 0, top: g.cy + (box ? box.h / 2 : 0) + L.r(64), textAlign: 'center', whiteSpace: 'nowrap' }}>
        {tagline && <div style={{ ...wipe(tagIn, 0.3), fontWeight: 800, fontSize: size, letterSpacing: `${mix(0.3, 0.16, tagIn).toFixed(3)}em`, color: ink, marginRight: `-${mix(0.3, 0.16, tagIn).toFixed(3)}em` }}>{tagline.toUpperCase()}</div>}
        {cta && <div style={{ marginTop: L.r(30), opacity: Math.min(1, ctaIn * 1.4), fontWeight: 900, fontSize: L.r(32), letterSpacing: `${mix(0.3, 0.2, ctaIn).toFixed(3)}em`, color: T.primary }}>{cta.toUpperCase()}</div>}
        {(contactLine || company) && (
          <div style={{ ...wipe(infoIn, 0.3), display: 'inline-block', marginTop: L.r(cta ? 18 : 34), fontWeight: 500, fontSize: g.contact, letterSpacing: '0.04em', color: rgba(ink, 0.72) }}>
            {[company, contactLine].filter(Boolean).join('   ·   ')}
          </div>
        )}
      </div>
    </AbsoluteFill>
  );
};

// ── Film look over footage: soft top/bottom shade, vignette, fine grain. ──
export const FilmLook: React.FC<{ on: number }> = ({ on }) => {
  const { L } = useFilm();
  if (on <= 0) return null;
  return (
    <AbsoluteFill style={{ pointerEvents: 'none', opacity: on }}>
      <AbsoluteFill style={{ background: L.scrim }} />
      <Vignette strength={0.32} inner={0.48} color="#0c0a09" />
      <Grain opacity={0.045} step={2} />
    </AbsoluteFill>
  );
};
