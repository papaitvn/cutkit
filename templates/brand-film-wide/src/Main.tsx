// brand-film-wide — long-form 16:9 editorial documentary (company profile, project film, year in review).
// Picture (shots + camera + dissolves), cut-point transitions (dip, occlusion hidden cut), film look,
// type (chapter cards, interview lower thirds, pull quotes, stat moments, place callouts, subtitles),
// closing brand card, sound (voice / music ducked under voice / sfx — same mix as doc-concrete-short).
import React from 'react';
import { AbsoluteFill, Audio, Sequence, interpolate, staticFile, useCurrentFrame } from 'remotion';
import { FilmProvider, useFilm } from './brand';
import type { FilmProps } from './types';
import { DIP, OCC } from './model';
import { Shot } from './shots/Shot';
import { Dip, Occluder } from './shots/Transitions';
import { BrandCard, CaptionLine, ChapterCard, FilmLook, Interview, Place, Quote, StatMoment } from './overlays/Overlays';
import { EASE, ramp } from './lib/fx';

/** how far the picture steps back at frame f: pull quotes dim + soften it, stat moments dim it */
const stepBack = (f: number, M: ReturnType<typeof useFilm>['M']) => {
  let q = 0;
  let s = 0;
  for (const x of M.quotes) q = Math.max(q, ramp(f, x.from, M.kf(16), EASE.smooth) * (1 - ramp(f, x.to - M.kf(14), M.kf(14), EASE.smooth)));
  for (const x of M.stats) s = Math.max(s, ramp(f, x.from, M.kf(14), EASE.smooth) * (1 - ramp(f, x.to - M.kf(12), M.kf(12), EASE.smooth)));
  return { q, s };
};

const Picture: React.FC = () => {
  const f = useCurrentFrame();
  const { M } = useFilm();
  const { q, s } = stepBack(f, M);
  const bright = 1 - 0.5 * q - 0.32 * s * (1 - q);
  const filter = q > 0.001 || s > 0.001 ? `brightness(${bright.toFixed(3)})${q > 0.001 ? ` blur(${(5 * q).toFixed(2)}px)` : ''}` : undefined;
  return (
    <AbsoluteFill style={{ filter, transform: q > 0.001 ? `scale(${(1 + 0.015 * q).toFixed(4)})` : undefined }}>
      {M.shots.map((sh) => (
        <Sequence key={sh.i} from={sh.from} durationInFrames={Math.max(1, sh.end - sh.from)}>
          <Shot s={sh} />
        </Sequence>
      ))}
    </AbsoluteFill>
  );
};

const Sound: React.FC<{ bgm: boolean }> = ({ bgm }) => {
  const { plan, M } = useFilm();
  const { fps, F, total } = M;
  const a = plan.audio ?? {};
  const voice = a.voice ?? [];
  const music = a.music;
  const voiceWin = voice.map((v) => ({ a: F(v.start), b: F(v.start + (v.dur ?? 9999)) }));
  // BGM gain: ducked under narration, open in holds, 6f fade-in, fade at the end
  const bgmVolume = (fAbs: number) => {
    if (!music) return 0;
    const t = fAbs - F(music.start ?? 0);
    if (t < 0) return 0;
    const open = music.volume ?? 0.3;
    const duck = music.duckVolume ?? open * 0.36;
    let speaking = 0;
    if (music.duckUnderVoice !== false) {
      for (const w of voiceWin) {
        const A = w.a - 6;
        const B = w.b + 6;
        const k = fAbs < A ? Math.max(0, 1 - (A - fAbs) / 10) : fAbs > B ? Math.max(0, 1 - (fAbs - B) / 14) : 1;
        speaking = Math.max(speaking, k);
      }
    }
    let v = open + (duck - open) * speaking;
    v *= Math.min(1, t / 6);
    const fadeF = Math.max(1, Math.round((music.fadeOut ?? 1.5) * fps)); // v1.1 default 1.5 s
    return v * Math.min(1, Math.max(0, (total - fAbs) / fadeF));
  };
  return (
    <>
      {bgm && music && (
        <Sequence from={F(music.start ?? 0)}>
          <Audio src={staticFile(music.src)} startFrom={Math.round((music.offset ?? 0) * fps)} volume={(lf) => bgmVolume(lf + F(music.start ?? 0))} />
        </Sequence>
      )}
      {voice.map((v, i) => {
        const from = F(v.start);
        const inF = Math.round((v.in ?? 0) * fps);
        const durF = v.dur != null ? Math.round(v.dur * fps) : undefined;
        return (
          <Sequence key={`v${i}`} from={from} durationInFrames={durF != null ? durF + 2 : undefined}>
            <Audio src={staticFile(v.src)} startFrom={inF} endAt={durF != null ? inF + durF : undefined} volume={v.volume ?? 1} />
          </Sequence>
        );
      })}
      {(a.sfx ?? []).map((s, i) => {
        const durF = s.dur != null ? Math.round(s.dur * fps) : undefined;
        const fi = Math.round((s.fadeIn ?? 0) * fps);
        const fo = Math.round((s.fadeOut ?? 0) * fps);
        const vol = s.volume ?? 1;
        const volume =
          durF != null && (fi > 0 || fo > 0)
            ? (lf: number) => vol * interpolate(lf, [0, Math.max(1, fi), Math.max(fi + 1, durF - fo), Math.max(fi + 2, durF)], [fi > 0 ? 0 : 1, 1, 1, fo > 0 ? 0 : 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' })
            : vol;
        return (
          <Sequence key={`s${i}`} from={F(s.start)} durationInFrames={durF}>
            <Audio src={staticFile(s.src)} startFrom={Math.round((s.in ?? 0) * fps)} volume={volume} />
          </Sequence>
        );
      })}
    </>
  );
};

const Film: React.FC<{ bgm: boolean }> = ({ bgm }) => {
  const { M } = useFilm();
  const k = M.kf;
  const dip = { out: k(DIP.out), hold: k(DIP.hold), in: k(DIP.in) };
  return (
    <AbsoluteFill style={{ background: '#000' }}>
      <Picture />
      <FilmLook on={1} />
      {M.shots.map((s) =>
        s.tIn === 'dip' ? (
          <Sequence key={`d${s.i}`} from={s.from - dip.out - Math.floor(dip.hold / 2)} durationInFrames={dip.out + dip.hold + dip.in}>
            <Dip outF={dip.out} holdF={dip.hold} inF={dip.in} />
          </Sequence>
        ) : s.tIn === 'occlude' ? (
          <Sequence key={`o${s.i}`} from={s.from - k(OCC.cutAt)} durationInFrames={k(OCC.sweep) + 1}>
            <Occluder />
          </Sequence>
        ) : null,
      )}

      {/* type */}
      {M.places.map((p, i) => (
        <Place key={`p${i}`} p={p} />
      ))}
      {M.interviews.map((l, i) => (
        <Interview key={`iv${i}`} l={l} />
      ))}
      {M.stats.map((s, i) => (
        <StatMoment key={`st${i}`} s={s} />
      ))}
      {M.quotes.map((q, i) => (
        <Quote key={`q${i}`} q={q} />
      ))}
      {M.chapters.map((c, i) => (
        <ChapterCard key={`c${i}`} c={c} />
      ))}
      {M.captions.map((c, i) => (
        <Sequence key={`cap${i}`} from={c.from} durationInFrames={c.to - c.from}>
          <CaptionLine cap={c} />
        </Sequence>
      ))}
      {M.brands.map((b, i) => (
        <BrandCard key={`b${i}`} b={b} />
      ))}
      <Sound bgm={bgm} />
    </AbsoluteFill>
  );
};

export const BrandFilm: React.FC<FilmProps> = ({ plan, brand, bgm = true }) => (
  <AbsoluteFill style={{ background: '#000' }}>
    <FilmProvider plan={plan} brand={brand}>
      <Film bgm={bgm} />
    </FilmProvider>
  </AbsoluteFill>
);
