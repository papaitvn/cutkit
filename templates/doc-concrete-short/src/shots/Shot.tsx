// One plan shot: its move, freeze remap, entry transition (wipe / blur) and the whip-pan landing.
import React from 'react';
import { AbsoluteFill, Freeze, useCurrentFrame } from 'remotion';
import { EASE, Vignette, bezier, mix, ramp } from '../lib/fx';
import { useFilm } from '../brand';
import { ENTRY_OVERLAP, PUNCH_LEN, type FreezeF, type ShotF } from '../model';
import { Footage, moveCam } from './common';
import { WhipShot } from './Whip';

// ── freeze frame: playback stops dead in one frame, a 3f white flash, a hold of ≥45f, then a quick
// smootherstep thaw that catches up on the skipped source frames. A 4 % push and a tighter vignette
// mark the held moment (no drawn annotations — a checklist term carries the words). ──
const THAW_LEN = 22;
const THAW_SRC = 33;
const freezeSrc = (f: number, FZ: number, TH: number) => {
  if (f <= FZ) return Math.max(0, f);
  if (f <= TH) return FZ;
  const t = Math.min(1, (f - TH) / THAW_LEN);
  const sm = t * t * t * (t * (6 * t - 15) + 10);
  return f >= TH + THAW_LEN ? FZ + THAW_SRC + (f - TH - THAW_LEN) : FZ + THAW_SRC * sm;
};

// ── jump-cut punch-in: two hard jumps toward the same focus point (1 → 1.5 → 2.25), a 2f dim tick
// on each jump, a slight drift inside each hold; the last step settles in 16f. ──
const STEPS = [1.0, 1.5, 2.25];

const PlainShot: React.FC<{ s: ShotF; freeze?: FreezeF }> = ({ s, freeze }) => {
  const f = useCurrentFrame() - s.lead; // 0 = the shot's `start` (a wipe renders `lead` frames earlier)
  const { M } = useFilm();
  const { W, H } = M;
  const dur = s.to - s.from;
  const [ox, oy] = s.focus ?? [W / 2, H / 2];
  const common = { src: s.src, start: s.srcIn ?? 0, rate: s.rate ?? 1, dur: s.end - s.from + s.lead, crop: s.crop, muted: !s.keepAudio };

  if (s.mv === 'punch') {
    const pa = s.punchAt && s.punchAt.length >= 2 ? s.punchAt.map((t) => M.F(t) - s.from) : [Math.round(dur / 3), Math.round((2 * dur) / 3)];
    const [J1, J2] = pa;
    const st = f < J1 ? 0 : f < J2 ? 1 : 2;
    const drift =
      st === 0 ? mix(1, 1.008, ramp(f, 0, J1, EASE.smooth)) : st === 1 ? mix(1, 1.008, ramp(f, J1, J2 - J1, EASE.smooth)) : mix(1, 1.008, ramp(f, J2, 16, EASE.out));
    const tick = (f >= J1 && f <= J1 + 1) || (f >= J2 && f <= J2 + 1) ? 0.92 : 1;
    return (
      <AbsoluteFill style={{ filter: tick < 1 ? `brightness(${tick})` : undefined }}>
        <Footage {...common} cam={{ s: (s.zoom ?? 1) * STEPS[st] * drift, ox, oy }} />
        <Vignette strength={[0.1, 0.16, 0.22][st]} inner={0.5} color="#0c0a09" cx={ox / W} cy={oy / H} />
      </AbsoluteFill>
    );
  }

  const cam = moveCam(s, f, dur, W, H);
  if (!freeze) return <Footage {...common} cam={cam} />;

  const FZ = freeze.at - s.from;
  const TH = FZ + freeze.hold;
  const focus = ramp(f, FZ, 10, EASE.snappy) * (1 - ramp(f, TH - 8, 12, EASE.swift));
  const flash = freeze.flash && f >= FZ ? 1 - ramp(f, FZ, 4, EASE.out) : 0;
  return (
    <AbsoluteFill>
      <Freeze frame={Math.round(freezeSrc(f, FZ, TH))}>
        <Footage {...common} cam={{ ...cam, s: (cam.s ?? 1) * mix(1, 1.04, focus) }} />
      </Freeze>
      <Vignette strength={0.12 + 0.2 * focus} inner={0.5} color="#0c0a09" cx={ox / W} cy={oy / H} />
      {flash > 0.001 && <AbsoluteFill style={{ background: '#fff', opacity: 0.7 * flash }} />}
    </AbsoluteFill>
  );
};

/** Entry wipe (v1.1): soft-edged left→right reveal over the `lead` frames, done exactly at `start`.
 *  Entry punch: a hard cut that lands 8 % in and settles in 8f (snappy, no overshoot).
 *  Entry blur: 10f dissolve through a blur. */
const Entry: React.FC<{ s: ShotF; children: React.ReactNode }> = ({ s, children }) => {
  const f = useCurrentFrame();
  const { M } = useFilm();
  if (s.tIn === 'punch') {
    const len = M.kf(PUNCH_LEN);
    if (f >= len) return <>{children}</>;
    const sc = mix(1.08, 1, ramp(f, 0, len, EASE.snappy));
    return <AbsoluteFill style={{ transform: `scale(${sc.toFixed(4)})` }}>{children}</AbsoluteFill>;
  }
  if (s.tIn === 'wipe') {
    const len = s.lead;
    if (!len || f >= len) return <>{children}</>;
    const t = ramp(f, 0, len, bezier(0.4, 0, 0.2, 1));
    const edge = 0.16;
    const p = mix(-edge, 1, t) * 100;
    const m = `linear-gradient(90deg, #000 ${p.toFixed(2)}%, transparent ${(p + edge * 100).toFixed(2)}%)`;
    return <AbsoluteFill style={{ WebkitMaskImage: m, maskImage: m }}>{children}</AbsoluteFill>;
  }
  const len = M.kf(ENTRY_OVERLAP[s.tIn] ?? 0);
  if (!len || f >= len) return <>{children}</>;
  const t = ramp(f, 0, len, EASE.smooth);
  return <AbsoluteFill style={{ opacity: t, filter: `blur(${((1 - t) * 18).toFixed(2)}px)` }}>{children}</AbsoluteFill>;
};

/** Outgoing side of a blur dissolve: the previous shot blurs while the next fades in over it. */
const Exit: React.FC<{ s: ShotF; children: React.ReactNode }> = ({ s, children }) => {
  const f = useCurrentFrame();
  const { M } = useFilm();
  const next = M.shots[s.i + 1];
  if (!next || next.prev !== s.i || next.tIn !== 'blur') return <>{children}</>;
  const rel = f - s.lead - (s.to - s.from);
  if (rel < 0) return <>{children}</>;
  const t = ramp(rel, 0, M.kf(ENTRY_OVERLAP.blur ?? 10), EASE.smooth);
  return <AbsoluteFill style={{ filter: `blur(${(t * 18).toFixed(2)}px)` }}>{children}</AbsoluteFill>;
};

export const Shot: React.FC<{ s: ShotF }> = ({ s }) => {
  const { M } = useFilm();
  const freeze = M.freezes.find((z) => z.shot === s.i);
  const body = s.tIn === 'whip' && s.prev !== null ? <WhipShot s={s} /> : <PlainShot s={s} freeze={freeze} />;
  return (
    <Exit s={s}>
      <Entry s={s}>{body}</Entry>
    </Exit>
  );
};
