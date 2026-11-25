import React from 'react';
import { Composition } from 'remotion';
import { DocFilm } from './Main';
import type { FilmProps } from './types';

// Placeholder props so Studio opens without a plan; real renders pass --props (render.mjs).
const DEFAULT: FilmProps = {
  bgm: true,
  plan: { version: 1, format: { w: 1080, h: 1920, fps: 30 }, duration: 2, shots: [], captionGroups: [], overlays: [] },
  brand: { name: 'placeholder', colors: { primary: '#f05c24' }, fonts: { display: 'brand/display.ttf' } },
};

export const Root: React.FC = () => (
  <Composition
    id="DocConcrete"
    component={DocFilm as unknown as React.FC<Record<string, unknown>>}
    defaultProps={DEFAULT as unknown as Record<string, unknown>}
    durationInFrames={60}
    fps={30}
    width={1080}
    height={1920}
    calculateMetadata={({ props }) => {
      const p = (props as unknown as FilmProps).plan;
      const fps = p.format.fps || 30;
      return { durationInFrames: Math.max(1, Math.round(p.duration * fps)), fps, width: p.format.w, height: p.format.h };
    }}
  />
);
