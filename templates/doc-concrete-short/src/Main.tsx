import React from 'react';
import { AbsoluteFill, Audio, Sequence, interpolate, staticFile, useCurrentFrame } from 'remotion';
import { FilmProvider, useFilm } from './brand';
import type { FilmProps } from './types';
import { DIP, FLASH_LEN, LEAK_IN, LEAK_OUT } from './model';
import { Shot } from './shots/Shot';
import { Hook } from './shots/Hook';
import { Dip, FlashCut, LightLeak, burnFilter } from './shots/Transitions';
import { EndCard } from './overlays/EndCard';
import { Callout, CaptionLine, ChapterLabel, CheckTerm, FilmLook, Lower, Stat, Tags, WordLines } from './overlays/Overlays';
import { ramp } from './lib/fx';

/** film look gating: off on the hook's light stage and the end card, fading in 10f from takeover − 4 */
const lookAt = (f: number, M: ReturnType<typeof useFilm>['M']) => {
  if (M.endcards.some((e) => f >= e.from && f < e.to)) return { vg: 0, scrim: 0 };
  for (const h of M.hooks) {
    if (f >= h.from && f < h.takeover - 4) return { vg: 0, scrim: 0 };
    if (f >= h.takeover - 4 && f < h.takeover + 6) {
      const t = ramp(f, h.takeover - 4, 10, (x) => x);
      return { vg: t, scrim: t };
    }
  }
  const first = M.hooks[0];
  if (first && f < first.from) return { vg: 1, scrim: 0 }; // cold open before the hook: no subtitle scrim
  return { vg: 1, scrim: 1 };
};

const Picture: React.FC = () => {
  const f = useCurrentFrame();
  const { M } = useFilm();
  let burn: string | undefined;
  for (const L of M.leaks) {
    const rel = f - L;
    if (rel >= -M.kf(LEAK_IN) && rel <= M.kf(LEAK_OUT)) burn = burnFilter(rel, M.k);
  }
  return (
    <AbsoluteFill style={{ filter: burn }}>
      {M.shots.map((s) => {
        const hook = M.hooks.find((h) => h.shot === s.i);
        const end = hook ? Math.min(s.end, hook.from) : s.end;
        if (end <= s.from) return null;
        return (
          <Sequence key={s.i} from={s.from - s.lead} durationInFrames={end - s.from + s.lead}>
            <Shot s={s} />
          </Sequence>
        );
      })}
      {M.hooks.map((h, i) => {
        const s = M.shots[h.shot];
        return (
          <Sequence key={`h${i}`} from={h.from} durationInFrames={Math.max(1, Math.max(s.end, h.to) - h.from)}>
            <Hook hook={h} />
          </Sequence>
        );
      })}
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
  const f = useCurrentFrame();
  const { M } = useFilm();
  const look = lookAt(f, M);
  const k = M.kf;
  return (
    <AbsoluteFill style={{ background: '#000' }}>
      <Picture />
      {/* film look + cut-point transitions */}
      {(look.vg > 0 || look.scrim > 0) && <FilmLook vg={look.vg} scrim={look.scrim} />}
      {M.shots.map((s) =>
        s.tIn === 'leak' ? (
          <Sequence key={`l${s.i}`} from={s.from - k(LEAK_IN)} durationInFrames={k(LEAK_IN) + k(LEAK_OUT) + 1}>
            <LightLeak />
          </Sequence>
        ) : s.tIn === 'flash' ? (
          <Sequence key={`f${s.i}`} from={s.from - k(FLASH_LEN / 2)} durationInFrames={k(FLASH_LEN)}>
            <FlashCut duration={k(FLASH_LEN)} />
          </Sequence>
        ) : s.tIn === 'dip' ? (
          <Sequence key={`d${s.i}`} from={s.from - k(DIP.out)} durationInFrames={k(DIP.out) + k(DIP.in)}>
            <Dip outF={k(DIP.out)} inF={k(DIP.in)} />
          </Sequence>
        ) : null,
      )}
      {M.endcards.map((e, i) => (
        <React.Fragment key={`e${i}`}>
          {e.tIn === 'dip' && (
            <Sequence from={e.from - k(DIP.out)} durationInFrames={k(DIP.out)}>
              <Dip outF={k(DIP.out)} inF={0} />
            </Sequence>
          )}
          <Sequence from={e.from} durationInFrames={e.to - e.from}>
            <EndCard e={e} />
          </Sequence>
          {e.tIn === 'flash' && (
            <Sequence from={e.from - k(FLASH_LEN / 2)} durationInFrames={k(FLASH_LEN)}>
              <FlashCut duration={k(FLASH_LEN)} />
            </Sequence>
          )}
        </React.Fragment>
      ))}

      {/* type */}
      {M.chapters.map((c, i) => (
        <ChapterLabel key={`c${i}`} c={c} />
      ))}
      {M.terms.map((t, i) => (
        <CheckTerm key={`t${i}`} t={t} />
      ))}
      {M.tags.map((t, i) => (
        <Tags key={`tg${i}`} t={t} />
      ))}
      {M.callouts.map((c, i) => (
        <Callout key={`co${i}`} c={c} />
      ))}
      {M.words.map((w, i) => (
        <WordLines key={`w${i}`} w={w} />
      ))}
      {M.lowers.map((l, i) => (
        <Lower key={`lo${i}`} l={l} />
      ))}
      {M.stats.map((s, i) => (
        <Stat key={`st${i}`} s={s} />
      ))}
      {M.captions.map((c, i) => (
        <Sequence key={`cap${i}`} from={c.from} durationInFrames={c.to - c.from}>
          <CaptionLine cap={c} />
        </Sequence>
      ))}
      <Sound bgm={bgm} />
    </AbsoluteFill>
  );
};

export const DocFilm: React.FC<FilmProps> = ({ plan, brand, bgm = true }) => (
  <AbsoluteFill style={{ background: '#000' }}>
    <FilmProvider plan={plan} brand={brand}>
      <Film bgm={bgm} />
    </FilmProvider>
  </AbsoluteFill>
);
