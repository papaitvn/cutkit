// Full-bleed footage: one video file covering a W×H box (Cutkit).
import React from 'react';
import { OffthreadVideo, staticFile } from 'remotion';

export const Clip: React.FC<{
  src: string; // path under public/
  width: number;
  height: number;
  startFrom?: number; // frames into the file
  playbackRate?: number;
  muted?: boolean;
  objectPosition?: string; // crop when the source aspect differs from the frame
}> = ({ src, width, height, startFrom = 0, playbackRate = 1, muted = true, objectPosition }) => (
  <div style={{ width, height, overflow: 'hidden', background: '#000' }}>
    <OffthreadVideo
      src={staticFile(src)}
      muted={muted}
      startFrom={startFrom}
      playbackRate={playbackRate}
      style={{ width, height, objectFit: 'cover', objectPosition, display: 'block' }}
    />
  </div>
);
