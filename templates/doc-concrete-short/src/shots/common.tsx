import React from 'react';
import { AbsoluteFill } from 'remotion';
import { Clip } from '../lib/Clip';
import { EASE, mix, ramp } from '../lib/fx';
import { useFilm } from '../brand';
import type { ShotF } from '../model';

// One shared "film look" for every piece of footage so handheld phone clips read as one camera:
// slightly lifted contrast, pulled saturation (sun-bleached site, not Instagram).
export const GRADE = 'contrast(1.07) saturate(0.88) brightness(0.98)';

export type Cam = { s?: number; x?: number; y?: number; ox?: number; oy?: number };

/** Full-bleed footage via Clip, driven by a 2D camera. `start` = seconds into src. */
export const Footage: React.FC<{
  src: string;
  start?: number;
  rate?: number;
  dur: number;
  cam?: Cam;
  grade?: boolean;
  style?: React.CSSProperties;
  crop?: [number, number];
  muted?: boolean;
}> = ({ src, start = 0, rate = 1, dur, cam = {}, grade = true, style, crop, muted = true }) => {
  const { M } = useFilm();
  const { W, H, fps } = M;
  const { s = 1, x = 0, y = 0, ox = W / 2, oy = H / 2 } = cam;
  return (
    <AbsoluteFill style={{ overflow: 'hidden', background: '#000', ...style }}>
      <div
        style={{
          position: 'absolute',
          inset: 0,
          transform: `translate(${x.toFixed(2)}px, ${y.toFixed(2)}px) scale(${s.toFixed(5)})`,
          transformOrigin: `${ox}px ${oy}px`,
          filter: grade ? GRADE : undefined,
        }}
      >
        <Clip
          src={src}
          width={W}
          height={H}
          muted={muted}
          startFrom={Math.round(start * fps)}
          playbackRate={rate}
          objectPosition={crop ? `${crop[0]}% ${crop[1]}%` : undefined}
        />
      </div>
    </AbsoluteFill>
  );
};

/** The shot's single camera idea: slow linear push in / out, or still (no shake, Q3). */
export const moveCam = (s: ShotF, f: number, dur: number, W: number, H: number): Cam => {
  const base = s.zoom ?? 1;
  const a = s.moveAmount ?? 0.05;
  const [ox, oy] = s.focus ?? [W / 2, H / 2];
  const t = ramp(f, 0, dur, EASE.linear);
  const sc = s.mv === 'in' ? mix(1, 1 + a, t) : s.mv === 'out' ? mix(1 + a, 1, t) : 1;
  return { s: base * sc, ox, oy };
};

/** media time (s) of shot `s` at absolute frame `abs` */
export const mediaTime = (s: ShotF, abs: number, fps: number) => (s.srcIn ?? 0) + ((abs - s.from + s.lead) / fps) * (s.rate ?? 1);
