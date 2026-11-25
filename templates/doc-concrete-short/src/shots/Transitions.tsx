// Cut-point transitions drawn above the picture (Cutkit): light leak, flash cut, dip to black.
//  leak  – warm light floods in from one corner, peaks exactly on the cut (hiding it), then drains away.
//  flash – a short warm-white flash centred on the cut.
//  dip   – down to black and back up.
import React from 'react';
import { AbsoluteFill, useCurrentFrame } from 'remotion';
import { EASE, ramp } from '../lib/fx';
import { useFilm } from '../brand';
import { LEAK_IN, LEAK_OUT } from '../model';

/** leak strength 0..1 at `rel` frames from the cut: slow quadratic build, quick ease-out drain */
const leakLevel = (rel: number, k = 1) => {
  if (rel <= 0) {
    const t = Math.max(0, 1 + rel / (LEAK_IN * k));
    return t * t;
  }
  return 1 - ramp(rel, 0, LEAK_OUT * k, EASE.out);
};

/** the picture under a leak washes out a little (lifted, flatter, less colour) */
export const burnFilter = (rel: number, k = 1) => {
  const v = leakLevel(rel, k);
  if (v < 0.01) return undefined;
  return `brightness(${(1 + 0.7 * v).toFixed(3)}) contrast(${(1 - 0.4 * v).toFixed(3)}) saturate(${(1 - 0.2 * v).toFixed(3)})`;
};

export const LightLeak: React.FC = () => {
  const f = useCurrentFrame();
  const { M } = useFilm();
  const { W, H, k } = M;
  const rel = f - Math.round(LEAK_IN * k);
  const v = leakLevel(rel, k);
  if (v < 0.005) return null;
  const big = Math.max(W, H);
  // the glow slides from the top-right corner toward the centre as it grows
  const cx = W * (1.05 - 0.35 * v);
  const cy = H * (-0.05 + 0.3 * v);
  const r = big * (0.45 + 0.75 * v);
  return (
    <AbsoluteFill style={{ pointerEvents: 'none', mixBlendMode: 'screen' }}>
      <div
        style={{
          position: 'absolute',
          left: cx - r,
          top: cy - r,
          width: 2 * r,
          height: 2 * r,
          borderRadius: '50%',
          opacity: Math.min(1, v * 1.15),
          background:
            'radial-gradient(circle, rgba(255,226,180,1) 0%, rgba(255,170,90,0.85) 30%, rgba(240,110,40,0.45) 55%, rgba(200,70,20,0) 75%)',
        }}
      />
      <div
        style={{
          position: 'absolute',
          inset: 0,
          opacity: 0.5 * v * v,
          background: 'linear-gradient(200deg, rgba(255,190,120,0.9) 0%, rgba(255,140,60,0.35) 45%, rgba(255,120,40,0) 80%)',
        }}
      />
      {v > 0.9 && <AbsoluteFill style={{ background: '#fff3e0', opacity: (v - 0.9) * 6 }} />}
    </AbsoluteFill>
  );
};

export const FlashCut: React.FC<{ duration?: number }> = ({ duration = 10 }) => {
  const f = useCurrentFrame();
  const half = duration / 2;
  const v = f <= half ? ramp(f, 0, half, EASE.linear) : 1 - ramp(f, half, half, EASE.out);
  if (v < 0.005) return null;
  return (
    <AbsoluteFill
      style={{
        pointerEvents: 'none',
        opacity: v,
        background: 'radial-gradient(ellipse at 50% 45%, #fffaf0 0%, rgba(255,246,228,0.7) 55%, rgba(255,240,215,0.25) 100%)',
      }}
    />
  );
};

export const Dip: React.FC<{ outF: number; inF: number }> = ({ outF, inF }) => {
  const f = useCurrentFrame();
  const a = f < outF ? ramp(f, 0, outF, EASE.smooth) : inF > 0 ? 1 - ramp(f, outF, inF, EASE.smooth) : 1;
  return <AbsoluteFill style={{ background: '#000', opacity: a, pointerEvents: 'none' }} />;
};
