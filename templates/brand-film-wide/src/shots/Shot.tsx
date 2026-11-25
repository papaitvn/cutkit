// One plan shot: full-bleed footage, one slow camera idea, and its entry/exit side of the cut.
import React from 'react';
import { AbsoluteFill, useCurrentFrame } from 'remotion';
import { Clip } from '../lib/Clip';
import { EASE, mix, ramp } from '../lib/fx';
import { useFilm } from '../brand';
import { DISSOLVE, OCC, type ShotF } from '../model';

// One shared grade so mixed cameras read as one film: gentle contrast, pulled saturation, a hair under
// unity brightness (editorial documentary, not Instagram). Per-shot nudges for warm/cool sources.
const GRADE = {
  neutral: 'contrast(1.05) saturate(0.86) brightness(0.98)',
  warm: 'contrast(1.05) saturate(0.84) brightness(0.98) sepia(0.07)',
  cool: 'contrast(1.06) saturate(0.8) brightness(0.97) hue-rotate(-5deg)',
};

// rise: a slow crane-like lift (≈3 % of frame height) that starts with some momentum and lands softly.
const CRANE = (t: number) => 1 - Math.pow(1 - Math.min(1, Math.max(0, t)), 2.6);

type Cam = { s: number; x: number; y: number; ox: number; oy: number };

/** The shot's single slow camera idea (no shake, no punch). f = frames since the shot's start. */
const camAt = (s: ShotF, f: number, W: number, H: number, margin: number): Cam => {
  const base = (s.zoom ?? 1) * margin;
  const [ox, oy] = s.focus ?? [W / 2, H / 2];
  const span = Math.max(1, s.end - s.from);
  const t = ramp(f, 0, span, EASE.linear);
  switch (s.mv) {
    case 'in': {
      const a = s.moveAmount ?? 0.04;
      return { s: base * mix(1, 1 + a, t), x: 0, y: 0, ox, oy };
    }
    case 'out': {
      const a = s.moveAmount ?? 0.04;
      return { s: base * mix(1 + a, 1, t), x: 0, y: 0, ox, oy };
    }
    case 'drift': {
      // lateral dolly: the camera travels `dir`, so the image slides the other way; scale leaves margin
      const a = s.moveAmount ?? 0.025;
      const travel = a * W;
      return { s: base * (1 + a + 0.012), x: -s.dir * mix(-travel / 2, travel / 2, t), y: 0, ox, oy };
    }
    case 'rise': {
      const a = s.moveAmount ?? 0.03;
      const travel = a * H;
      const c = ramp(f, 0, span, CRANE);
      return { s: base * mix(1 + a + 0.03, 1 + a + 0.012, c), x: 0, y: mix(-travel / 2, travel / 2, c), ox, oy };
    }
    default:
      return { s: base, x: 0, y: 0, ox, oy };
  }
};

const Footage: React.FC<{ s: ShotF; cam: Cam }> = ({ s, cam }) => {
  const { M } = useFilm();
  const { W, H, fps } = M;
  return (
    <AbsoluteFill style={{ overflow: 'hidden', background: '#000' }}>
      <div
        style={{
          position: 'absolute',
          inset: 0,
          transform: `translate(${cam.x.toFixed(2)}px, ${cam.y.toFixed(2)}px) scale(${cam.s.toFixed(5)})`,
          transformOrigin: `${cam.ox}px ${cam.oy}px`,
          filter: GRADE[s.grade ?? 'neutral'] ?? GRADE.neutral,
        }}
      >
        <Clip
          src={s.src}
          width={W}
          height={H}
          muted={!s.keepAudio}
          startFrom={Math.round((s.srcIn ?? 0) * fps)}
          playbackRate={s.rate ?? 1}
          objectPosition={s.crop ? `${s.crop[0]}% ${s.crop[1]}%` : undefined}
        />
      </div>
    </AbsoluteFill>
  );
};

/** footage + the shot's slow camera only */
export const ShotBody: React.FC<{ s: ShotF }> = ({ s }) => {
  const f = useCurrentFrame();
  const { M } = useFilm();
  return <Footage s={s} cam={camAt(s, f, M.W, M.H, 1)} />;
};

export const Shot: React.FC<{ s: ShotF }> = ({ s }) => {
  const f = useCurrentFrame(); // 0 = shot start
  const { M } = useFilm();
  const { W, H, kf } = M;
  const next = s.next != null ? M.shots[s.next] : undefined;
  const occIn = s.tIn === 'occlude';
  const occOut = next?.tIn === 'occlude';
  // a shot that is shoved at an occlusion cut keeps a 3.5 % margin for the whole shot (no visible zoom change)
  const margin = occIn || occOut ? 1.035 : 1;
  const cam = camAt(s, f, W, H, margin);

  // hidden cut "one take" shove: before the cut the outgoing shot is dragged
  // −28 px on an ease-in, after it the incoming shot settles from +28 px on an ease-out over 14f.
  let shove = 0;
  const dur = s.to - s.from;
  if (occOut) shove += -kf(OCC.shove) * ramp(f, dur - kf(OCC.cutAt) - 2, kf(OCC.cutAt) + 2, EASE.exit);
  if (occIn) shove += kf(OCC.shove) * (1 - ramp(f, 0, kf(OCC.sweep), EASE.out));

  // cross-dissolve: the incoming shot fades in over the outgoing one (which runs DISSOLVE frames past its cut)
  const fade = s.tIn === 'dissolve' ? ramp(f, 0, kf(DISSOLVE), EASE.smooth) : 1;
  return (
    <AbsoluteFill style={{ opacity: fade, transform: shove ? `translateX(${shove.toFixed(2)}px)` : undefined }}>
      <Footage s={s} cam={cam} />
    </AbsoluteFill>
  );
};
