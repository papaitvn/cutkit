// Cut-point transitions drawn above the picture: dip to black and the occlusion hidden cut.
import React from 'react';
import { AbsoluteFill, useCurrentFrame } from 'remotion';
import { EASE, mix, ramp } from '../lib/fx';
import { mixHex, rgba, useFilm } from '../brand';
import { OCC } from '../model';

/** Dip to black: out over `outF`, black for `holdF`, back in over `inF`. Mount at cut − outF − holdF/2. */
export const Dip: React.FC<{ outF: number; holdF: number; inF: number }> = ({ outF, holdF, inF }) => {
  const f = useCurrentFrame();
  const o = f <= outF ? ramp(f, 0, outF, EASE.smooth) : f <= outF + holdF ? 1 : 1 - ramp(f, outF + holdF, inF, EASE.smooth);
  return <AbsoluteFill style={{ background: '#000', opacity: o, pointerEvents: 'none' }} />;
};

// ── Hidden cut (Cutkit): a dark, out-of-focus foreground shape (a pillar passing close to the lens)
// sweeps across the frame from right to left; the cut happens on the middle frame, when it covers
// everything. Drawn with gradients only: a solid body wider than the frame with long soft edges.
/** Mount at cut − OCC.cutAt for OCC.sweep frames. */
export const Occluder: React.FC = () => {
  const f = useCurrentFrame();
  const { M, T } = useFilm();
  const { W } = M;
  const body = W * 1.25; // solid part
  const edge = W * 0.22; // soft edge on each side
  const total = body + 2 * edge;
  const t = ramp(f, 0, M.kf(OCC.sweep), EASE.smooth);
  const left = mix(W, -total, t);
  const tone = mixHex(T.dark, '#0c0a09', 0.5);
  const tone2 = mixHex(tone, '#000000', 0.35);
  return (
    <AbsoluteFill style={{ pointerEvents: 'none', overflow: 'hidden' }}>
      <div
        style={{
          position: 'absolute',
          top: 0,
          bottom: 0,
          left,
          width: total,
          background:
            `linear-gradient(90deg, ${rgba(tone, 0)} 0px, ${rgba(tone, 0.9)} ${edge * 0.7}px, ${tone} ${edge}px, ` +
            `${tone2} ${edge + body * 0.5}px, ${tone} ${edge + body}px, ${rgba(tone, 0.9)} ${total - edge * 0.7}px, ${rgba(tone, 0)} ${total}px)`,
        }}
      />
      {/* faint brand-coloured light catching the leading edge */}
      <div
        style={{
          position: 'absolute',
          top: 0,
          bottom: 0,
          left: left + edge * 0.35,
          width: edge * 0.5,
          background: `linear-gradient(90deg, ${rgba(T.primary, 0)}, ${rgba(T.primary, 0.12)}, ${rgba(T.primary, 0)})`,
        }}
      />
    </AbsoluteFill>
  );
};
