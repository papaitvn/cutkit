// Cutkit motion helpers: easing curves, timeline ramps and three finishing layers (film grain,
// vignette, motion blur). Written for Cutkit; pure functions of props + frame (deterministic render).
import React from 'react';
import { Easing, useCurrentFrame } from 'remotion';

const clamp01 = (x: number) => Math.min(1, Math.max(0, x));
type Curve = (t: number) => number;

/** wraps a curve so t is clamped and the ends land exactly on 0 and 1 */
const ends = (c: Curve): Curve => (t) => (t <= 0 ? 0 : t >= 1 ? 1 : c(t));

/** CSS-style cubic-bezier(x1, y1, x2, y2) on [0, 1] (Remotion's solver), exact ends */
export const bezier = (x1: number, y1: number, x2: number, y2: number): Curve => ends(Easing.bezier(x1, y1, x2, y2));

/** named curves used across the template */
export const EASE = {
  snappy: ends(Easing.out(Easing.exp)), // arrivals: fast start, long settle
  out: ends(Easing.out(Easing.poly(5))), // secondary arrivals
  smooth: ends(Easing.inOut(Easing.cubic)), // symmetric moves
  swift: bezier(0.4, 0, 0.2, 1), // general moves, soft landing
  exit: ends(Easing.in(Easing.poly(4))), // departures
  linear: (t: number) => clamp01(t),
};

/** progress of `frame` through [start, start + dur], clamped, then eased */
export const ramp = (frame: number, start: number, dur: number, ease: Curve = EASE.snappy) =>
  ease(clamp01((frame - start) / (dur > 0 ? dur : 1e-6)));

/** a → b at t (t not clamped) */
export const mix = (a: number, b: number, t: number) => a * (1 - t) + b * t;

/** per-frame speed of a position function, sampled half a frame either side */
export const velocity = (pos: (frame: number) => number, frame: number) => pos(frame + 0.5) - pos(frame - 0.5);

const rgbOf = (hex: string) => {
  let h = hex.replace('#', '');
  if (h.length === 3) h = [...h].map((c) => c + c).join('');
  const n = parseInt(h.slice(0, 6), 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255].join(',');
};

// ── film grain: a small noise tile (one of four seeds) repositioned every `step` frames ──
const tiles: Record<string, string> = {};
const noiseTile = (seed: number, size: number) => {
  const key = `${seed}:${size}`;
  if (!tiles[key]) {
    const svg =
      `<svg xmlns="http://www.w3.org/2000/svg" width="${size}" height="${size}">` +
      `<filter id="n"><feTurbulence type="fractalNoise" baseFrequency="0.8" numOctaves="2" seed="${seed * 31 + 5}" stitchTiles="stitch"/>` +
      `<feColorMatrix type="saturate" values="0"/><feComponentTransfer><feFuncA type="table" tableValues="1 1"/></feComponentTransfer></filter>` +
      `<rect width="100%" height="100%" filter="url(#n)"/></svg>`;
    tiles[key] = `url("data:image/svg+xml;utf8,${encodeURIComponent(svg)}")`;
  }
  return tiles[key];
};
const pseudo = (n: number) => {
  const x = Math.sin(n * 12.9898) * 43758.5453;
  return x - Math.floor(x);
};

export const Grain: React.FC<{ opacity?: number; step?: number; blend?: React.CSSProperties['mixBlendMode'] }> = ({
  opacity = 0.06,
  step = 2,
  blend = 'overlay',
}) => {
  const frame = useCurrentFrame();
  const k = Math.floor(frame / Math.max(1, step));
  const size = 240;
  return (
    <div
      style={{
        position: 'absolute',
        inset: 0,
        pointerEvents: 'none',
        opacity,
        mixBlendMode: blend,
        backgroundImage: noiseTile(k % 4, size),
        backgroundSize: `${size}px ${size}px`,
        backgroundPosition: `${Math.floor(pseudo(k + 1) * size)}px ${Math.floor(pseudo(k + 7) * size)}px`,
      }}
    />
  );
};

/** darkened edges: clear inside `inner` (fraction of the half-diagonal), `strength` opacity at the corners */
export const Vignette: React.FC<{ strength?: number; inner?: number; color?: string; cx?: number; cy?: number }> = ({
  strength = 0.35,
  inner = 0.5,
  color = '#0b0c12',
  cx = 0.5,
  cy = 0.5,
}) => {
  const c = rgbOf(color);
  const midStop = inner + (1 - inner) * 0.5;
  return (
    <div
      style={{
        position: 'absolute',
        inset: 0,
        pointerEvents: 'none',
        background:
          `radial-gradient(farthest-corner at ${(cx * 100).toFixed(1)}% ${(cy * 100).toFixed(1)}%, ` +
          `rgba(${c},0) ${(inner * 100).toFixed(1)}%, rgba(${c},${(strength * 0.4).toFixed(3)}) ${(midStop * 100).toFixed(1)}%, ` +
          `rgba(${c},${strength.toFixed(3)}) 100%)`,
      }}
    />
  );
};

/** motion blur along the axes of travel: blur per axis = speed (px/frame) × amount, capped at max */
export const SpeedBlur: React.FC<{ vx: number; vy?: number; amount?: number; max?: number; children: React.ReactNode }> = ({
  vx,
  vy = 0,
  amount = 0.3,
  max = 30,
  children,
}) => {
  const id = 'mb' + React.useId().replace(/[^a-zA-Z0-9]/g, '');
  const bx = Math.min(max, Math.abs(vx) * amount);
  const by = Math.min(max, Math.abs(vy) * amount);
  const box: React.CSSProperties = { position: 'absolute', inset: 0 };
  if (bx < 0.3 && by < 0.3) return <div style={box}>{children}</div>;
  return (
    <div style={{ ...box, filter: `url(#${id})` }}>
      <svg width={0} height={0} style={{ position: 'absolute' }} aria-hidden>
        <filter id={id} x="-20%" y="-20%" width="140%" height="140%" colorInterpolationFilters="sRGB">
          <feGaussianBlur stdDeviation={`${bx.toFixed(2)} ${by.toFixed(2)}`} />
        </filter>
      </svg>
      {children}
    </div>
  );
};
