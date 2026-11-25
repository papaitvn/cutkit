// Opening hook (Cutkit): the hook lines, set big in the brand display font on a light concrete stage,
// are cut-outs that look through to the running footage (the letters stay put, the world inside them
// drifts). The brand mark sits above as an eyebrow, `sub` below. Just before `takeover` the letter
// window breathes in slightly, then rushes toward a point inside the thickest stroke of line 1 until
// the footage fills the whole frame exactly on the takeover frame; the footage then simply plays on.
import React, { useMemo } from 'react';
import { AbsoluteFill, Img, useCurrentFrame } from 'remotion';
import { EASE, Grain, Vignette, mix, ramp } from '../lib/fx';
import { FAMILY, FONT, fitSize, useFilm } from '../brand';
import type { HookF } from '../model';
import { Footage, mediaTime } from './common';

const LINE = 1.02; // line pitch in font sizes
const RUSH = 24; // frames of the rush (30 fps frames)
const BREATH = 8; // frames of the breath before it

/** a point well inside the letters of `text` (the pixel whose shortest run to an edge — across or
 *  down — is longest) and that run length (≈ half the stroke width) in frame px */
const solidPoint = (text: string, size: number, cx: number, base: number, W: number, H: number) => {
  if (typeof document === 'undefined') return null;
  const q = 4; // work at 1/4 resolution
  const w = Math.ceil(W / q);
  const h = Math.ceil(H / q);
  const cv = document.createElement('canvas');
  cv.width = w;
  cv.height = h;
  const c = cv.getContext('2d');
  if (!c) return null;
  c.font = `900 ${size / q}px ${FAMILY}`;
  c.textAlign = 'center';
  c.textBaseline = 'alphabetic';
  c.fillStyle = '#000';
  c.fillText(text, cx / q, base / q);
  const a = c.getImageData(0, 0, w, h).data;
  const on = (x: number, y: number) => x >= 0 && y >= 0 && x < w && y < h && a[(y * w + x) * 4 + 3] > 128;
  let best = { x: cx, y: base - size * 0.35, r: 0 };
  for (let y = 0; y < h; y += 1)
    for (let x = 0; x < w; x += 1) {
      if (!on(x, y)) continue;
      let l = 0, r = 0, u = 0, d = 0;
      while (on(x - l - 1, y)) l++;
      while (on(x + r + 1, y)) r++;
      while (on(x, y - u - 1)) u++;
      while (on(x, y + d + 1)) d++;
      const run = Math.min(l, r, u, d);
      if (run > best.r) best = { x: x * q, y: y * q, r: run * q };
    }
  return best.r > 0 ? best : null;
};

export const Hook: React.FC<{ hook: HookF }> = ({ hook }) => {
  const f = useCurrentFrame(); // 0 = hook.from
  const { M, L, T, A } = useFilm();
  const { W, H, fps } = M;
  const g = L.hook;
  const shot = M.shots[hook.shot];

  const geo = useMemo(() => {
    const lines = hook.lines.length ? hook.lines : [' '];
    const n = lines.length;
    const size = Math.min(fitSize(lines, 900, g.maxFS, g.maxWidth), Math.floor(g.maxBlockH / (0.9 + (n - 1) * LINE)));
    const blockH = size * (0.74 + (n - 1) * LINE); // cap height of line 1 to baseline of the last line
    const firstBase = Math.round(g.cy - blockH / 2 + size * 0.74);
    const bases = lines.map((_, i) => firstBase + Math.round(i * LINE * size));
    const auto = solidPoint(lines[0], size, W / 2, bases[0], W, H);
    const o = hook.origin ?? (auto ? [auto.x, auto.y] : [W / 2, bases[0] - size * 0.35]);
    const r = auto ? auto.r : size * 0.08;
    const far = Math.max(...[[0, 0], [W, 0], [0, H], [W, H]].map(([x, y]) => Math.hypot(x - o[0], y - o[1])));
    return { lines, size, bases, o, endScale: (1.15 * far) / Math.max(4, r), eyebrowTop: firstBase - size * 0.74 - g.eyebrowGap - g.eyebrowH };
  }, [hook, g, W, H]);
  const mask = useMemo(() => {
    if (typeof document === 'undefined') return '';
    const cv = document.createElement('canvas');
    cv.width = W;
    cv.height = H;
    const c = cv.getContext('2d')!;
    c.font = `900 ${geo.size}px ${FAMILY}`;
    c.textAlign = 'center';
    c.textBaseline = 'alphabetic';
    c.fillStyle = '#000';
    geo.lines.forEach((l, i) => c.fillText(l, W / 2, geo.bases[i]));
    return cv.toDataURL('image/png');
  }, [geo, W, H]);

  const total = Math.max(hook.to, shot.to) - hook.from;
  const take = hook.takeover - hook.from;
  const rush0 = take - M.kf(RUSH);
  const breath0 = rush0 - M.kf(BREATH);
  const footage = (
    <Footage
      src={shot.src}
      start={mediaTime(shot, hook.from, fps)}
      rate={shot.rate ?? 1}
      dur={total}
      crop={shot.crop}
      muted={!shot.keepAudio}
      cam={{ s: mix(1.1, 1.0, ramp(f, 0, total, EASE.linear)), ox: geo.o[0], oy: geo.o[1] }}
    />
  );
  if (f >= take) return <AbsoluteFill>{footage}</AbsoluteFill>;

  // window scale: entry settle 1.04 → 1, breath 1 → 0.97, then an exponential rush to endScale
  const settle = mix(1.04, 1, ramp(f, 0, M.kf(14), EASE.out));
  const breath = mix(1, 0.97, ramp(f, breath0, M.kf(BREATH), EASE.smooth));
  const u = ramp(f, rush0, take - rush0, EASE.linear);
  const sc = u > 0 ? 0.97 * Math.exp(Math.log(geo.endScale / 0.97) * Math.pow(u, 1.8)) : settle * breath;
  const fade = ramp(f, 0, M.kf(10), EASE.out);
  const extras = fade * (1 - ramp(f, rush0, M.kf(8), EASE.smooth));
  const [ox, oy] = geo.o;
  const mark = A.mark;
  const markScale = mark ? g.eyebrowH / mark.h : 0;

  return (
    <AbsoluteFill style={{ background: `linear-gradient(170deg, ${T.stageHi} 0%, ${T.stage0} 45%, ${T.stage1} 100%)` }}>
      <Grain opacity={0.05} step={2} />
      <Vignette strength={0.12} inner={0.55} color="#3a342c" />
      {/* the letters are a mask (drawn once to a canvas) that scales about the origin; the footage stays put */}
      <AbsoluteFill style={{ filter: u < 0.3 ? 'drop-shadow(0 4px 10px rgba(40,30,20,0.28))' : undefined }}>
        <AbsoluteFill
          style={{
            opacity: fade,
            WebkitMaskImage: `url(${mask})`,
            maskImage: `url(${mask})`,
            WebkitMaskRepeat: 'no-repeat',
            maskRepeat: 'no-repeat',
            WebkitMaskSize: `${(W * sc).toFixed(2)}px ${(H * sc).toFixed(2)}px`,
            maskSize: `${(W * sc).toFixed(2)}px ${(H * sc).toFixed(2)}px`,
            WebkitMaskPosition: `${(ox - ox * sc).toFixed(2)}px ${(oy - oy * sc).toFixed(2)}px`,
            maskPosition: `${(ox - ox * sc).toFixed(2)}px ${(oy - oy * sc).toFixed(2)}px`,
          }}
        >
          {footage}
        </AbsoluteFill>
      </AbsoluteFill>
      {/* last frames of the rush: the footage fades over the remaining gaps so the takeover lands clean */}
      {u > 0.8 && <AbsoluteFill style={{ opacity: ramp(u, 0.8, 0.2, EASE.smooth) }}>{footage}</AbsoluteFill>}
      {mark && extras > 0.01 && (
        <div
          style={{
            position: 'absolute',
            left: W / 2 - (mark.w * markScale) / 2,
            top: geo.eyebrowTop,
            width: mark.w * markScale,
            height: g.eyebrowH,
            overflow: 'hidden',
            opacity: extras,
          }}
        >
          <Img
            src={mark.src}
            style={{ position: 'absolute', left: -mark.x * markScale, top: -mark.y * markScale, width: mark.natW * markScale, height: mark.natH * markScale }}
          />
        </div>
      )}
      {hook.sub && extras > 0.01 && (
        <div
          style={{
            position: 'absolute',
            left: 0,
            width: W,
            top: geo.bases[geo.bases.length - 1] + geo.size * 0.3,
            textAlign: 'center',
            font: `800 ${g.subSize}px ${FONT}`,
            letterSpacing: '0.18em',
            color: T.textDark,
            opacity: extras,
          }}
        >
          {hook.sub.toUpperCase()}
        </div>
      )}
    </AbsoluteFill>
  );
};
