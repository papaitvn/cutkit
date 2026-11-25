// Whip pan (Cutkit): at the cut the camera swings hard to the side along a strip of footage panels —
// the previous shot, any `via` panels, then this shot — and brakes onto this shot within WHIP_WIN
// frames (most of the travel happens early, one deceleration, no second push). Motion blur follows the
// speed, so the in-between panels read as a smear. After the brake the shot plays with its normal move.
import React from 'react';
import { AbsoluteFill, useCurrentFrame } from 'remotion';
import { SpeedBlur, velocity } from '../lib/fx';
import { useFilm } from '../brand';
import { WHIP_WIN, type ShotF } from '../model';
import { Footage, mediaTime, moveCam } from './common';

/** travel 0..1 over the window: quartic ease-out, so ~2/3 of the distance is covered in the first quarter */
const travel = (f: number, win: number) => {
  const t = Math.min(1, Math.max(0, f / win));
  return 1 - Math.pow(1 - t, 4);
};

export const WhipShot: React.FC<{ s: ShotF }> = ({ s }) => {
  const f = useCurrentFrame() - s.lead;
  const { M } = useFilm();
  const { W, H, fps } = M;
  const dur = s.to - s.from;
  const win = M.kf(WHIP_WIN);
  const own = { src: s.src, start: s.srcIn ?? 0, rate: s.rate ?? 1, dur: s.end - s.from + s.lead, crop: s.crop, muted: !s.keepAudio };
  const cam = moveCam(s, f, dur, W, H);
  if (f >= win) return <Footage {...own} cam={cam} />;

  const prev = s.prev !== null ? M.shots[s.prev] : null;
  type Panel = { src: string; start: number; rate: number; crop?: [number, number]; land?: boolean };
  const panels: Panel[] = [];
  if (prev) panels.push({ src: prev.src, start: mediaTime(prev, s.from, fps), rate: prev.rate ?? 1, crop: prev.crop });
  const via = s.via && s.via.length ? s.via.map((v) => ({ src: v.src, start: v.srcIn ?? 0, rate: 1 })) : prev ? [panels[0], { src: s.src, start: s.srcIn ?? 0, rate: s.rate ?? 1, crop: s.crop }] : [];
  panels.push(...via);
  panels.push({ src: s.src, start: s.srcIn ?? 0, rate: s.rate ?? 1, crop: s.crop, land: true });

  const distance = (panels.length - 1) * W;
  const pos = (fr: number) => distance * travel(fr, win);
  const x = pos(f);
  const v = velocity(pos, f);
  return (
    <AbsoluteFill style={{ overflow: 'hidden', background: '#000' }}>
      <SpeedBlur vx={v} amount={0.09} max={60}>
        {panels.map((p, i) => {
          const left = i * W - x;
          if (left > W || left < -W) return null; // off screen
          return (
            <div key={i} style={{ position: 'absolute', left, top: 0, width: W, height: H, overflow: 'hidden' }}>
              <Footage
                src={p.src}
                start={p.start}
                rate={p.rate}
                dur={win + 1}
                crop={p.crop}
                muted={p.land ? !s.keepAudio : true}
                cam={p.land ? cam : undefined}
              />
            </div>
          );
        })}
      </SpeedBlur>
    </AbsoluteFill>
  );
};
