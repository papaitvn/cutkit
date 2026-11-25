// End card (Cutkit): the film cuts to a dark concrete wall. A warm lamp flickers on, its pool of light
// drifts in from the side and settles on the logo; then the whole wall comes up to a light, evenly lit
// stage and the contact block reads in: CTA (brand colour), hotline, company, address, email.
// Portrait: logo above, contact stacked under it. Landscape: logo left, contact right.
import React from 'react';
import { AbsoluteFill, Img, useCurrentFrame } from 'remotion';
import { EASE, Grain, Vignette, mix, ramp } from '../lib/fx';
import { FONT, balance, fitSize, rgba, useFilm } from '../brand';
import type { EndF } from '../model';

// timings in 30 fps frames
const LAMP_ON = 4; // first flicker
const SETTLE = 40; // the light pool reaches the logo
const WALL = 46; // wall starts to come up
const WALL_LEN = 22;
const TEXT0 = 52; // first contact line
const TEXT_GAP = 5;
const FLICKER = [0, 0.6, 0.1, 0.85, 0.5, 1]; // lamp warm-up, one value per frame from LAMP_ON

const Line: React.FC<{ at: number; f: number; style: React.CSSProperties; children: React.ReactNode }> = ({ at, f, style, children }) => {
  const t = ramp(f, at, 14, EASE.out);
  if (t <= 0) return null;
  return (
    <div style={{ ...style, opacity: t, filter: t < 1 ? `blur(${((1 - t) * 8).toFixed(2)}px)` : undefined, letterSpacing: `${mix(0.08, 0, t).toFixed(3)}em` }}>
      {children}
    </div>
  );
};

export const EndCard: React.FC<{ e: EndF }> = ({ e }) => {
  const fAbs = useCurrentFrame();
  const { M, L, T, A, brand } = useFilm();
  const { W, H } = M;
  const g = L.end;
  const f = fAbs / M.k; // 30 fps frames
  const lamp = f < LAMP_ON ? 0 : f >= LAMP_ON + FLICKER.length ? 1 : FLICKER[Math.floor(f - LAMP_ON)];
  const travel = ramp(f, LAMP_ON, SETTLE - LAMP_ON, EASE.swift);
  const wall = ramp(f, WALL, WALL_LEN, EASE.smooth);
  const breathe = 1 + 0.015 * Math.sin(f / 22);

  // light pool: starts off to one side and slides onto the logo
  const px = mix(g.cx + (g.mode === 'stack' ? -g.amp : g.amp * 0.8), g.cx, travel);
  const py = mix(g.cy - g.amp * 0.25, g.cy, travel);
  const pr = g.r0 * breathe * mix(1, 4, wall);

  // logo fitted into its box
  const logo = A.logo;
  const ls = logo ? Math.min(g.logoW / logo.natW, g.logoH / logo.natH) : 0;
  const c = brand.contact ?? {};
  const cta = e.cta ?? brand.cta;
  const company = c.company ? (c.company.includes('|') ? c.company.split('|') : c.company.length > 26 ? balance(c.company) : [c.company]) : [];
  const stack = g.mode === 'stack';
  const textW = stack ? Math.min(W - 128, 900) : g.textW;
  const hotSize = c.phone ? Math.min(g.hotline, fitSize([c.phone], 900, g.hotline, textW)) : 0;
  const coSize = company.length ? Math.min(44, fitSize(company, 800, 44, textW)) : 0;
  const align: React.CSSProperties = stack ? { textAlign: 'center', width: W, left: 0 } : { textAlign: 'left', width: textW, left: g.textX };

  const blockH = (cta ? 46 : 0) + (c.phone ? hotSize * 1.1 + 18 : 0) + company.length * coSize * 1.2 + (c.address ? 40 : 0) + (c.email ? 40 : 0);
  const top0 = stack ? g.textTop : g.cy - blockH / 2;

  const items: React.ReactNode[] = [];
  let i = 0;
  const at = () => TEXT0 + i++ * TEXT_GAP;
  const base = { position: 'absolute' as const, ...align, fontFamily: FONT, whiteSpace: 'nowrap' as const };
  let y = top0;
  if (cta) {
    items.push(<Line key="cta" at={at()} f={f} style={{ ...base, top: y, fontWeight: 800, fontSize: 30, letterSpacing: '0.16em', color: T.primary }}>{cta.toUpperCase()}</Line>);
    y += 46;
  }
  if (c.phone) {
    items.push(<Line key="ph" at={at()} f={f} style={{ ...base, top: y, fontWeight: 900, fontSize: hotSize, lineHeight: 1.05, color: T.textDark, fontVariantNumeric: 'tabular-nums' }}>{c.phone}</Line>);
    y += hotSize * 1.1 + 18;
  }
  company.forEach((line, j) => {
    items.push(<Line key={`co${j}`} at={at()} f={f} style={{ ...base, top: y, fontWeight: 800, fontSize: coSize, color: T.ink2 }}>{line.toUpperCase()}</Line>);
    y += coSize * 1.2;
  });
  if (c.address) {
    items.push(<Line key="ad" at={at()} f={f} style={{ ...base, top: y + 8, fontWeight: 500, fontSize: 30, color: T.ink3 }}>{c.address}</Line>);
    y += 40;
  }
  if (c.email) {
    items.push(<Line key="em" at={at()} f={f} style={{ ...base, top: y + 8, fontWeight: 500, fontSize: 30, color: T.ink3 }}>{c.email}</Line>);
    y += 40;
  }

  const lit = `radial-gradient(circle ${pr.toFixed(1)}px at ${px.toFixed(1)}px ${py.toFixed(1)}px, rgba(255,236,205,${(0.95 * lamp).toFixed(3)}) 0%, rgba(255,220,180,${(0.55 * lamp).toFixed(3)}) 55%, rgba(255,210,160,0) 100%)`;
  return (
    <AbsoluteFill style={{ background: T.warmBlack, overflow: 'hidden' }}>
      {/* lit wall: light stage revealed through the lamp pool, then everywhere */}
      <AbsoluteFill style={{ background: `linear-gradient(165deg, ${T.stageHi} 0%, ${T.stage0} 50%, ${T.stage1} 100%)`, opacity: wall }} />
      <AbsoluteFill style={{ background: lit, mixBlendMode: 'screen', opacity: 1 - 0.85 * wall }} />
      {logo && (
        <Img
          src={logo.src}
          style={{
            position: 'absolute',
            left: g.cx - (logo.natW * ls) / 2,
            top: g.cy - (logo.natH * ls) / 2,
            width: logo.natW * ls,
            height: logo.natH * ls,
            opacity: Math.max(0.07, Math.min(1, lamp * travel * 1.2 + wall)),
            filter: wall < 1 ? `brightness(${mix(0.9, 1, wall).toFixed(3)}) drop-shadow(0 0 ${(30 * (1 - wall)).toFixed(1)}px ${rgba('#ffd9a8', 0.25 * lamp)})` : undefined,
          }}
        />
      )}
      {items}
      <Vignette strength={mix(0.55, 0.22, wall)} inner={0.45} color="#0c0806" />
      <Grain opacity={0.06} blend="soft-light" />
    </AbsoluteFill>
  );
};
