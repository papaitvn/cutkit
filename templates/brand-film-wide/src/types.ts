// Types of cutkit/PLAN_SCHEMA.md (version 1 + "Bổ sung bf-*") as brand-film-wide reads them.
// Every time is in seconds, absolute from the start of the video. Media paths have already been
// rewritten by render.mjs to paths under the per-render public/ staging dir.

export type Move = 'in' | 'out' | 'still' | 'drift' | 'rise' | 'auto';
export type Transition = 'cut' | 'dissolve' | 'dip' | 'occlude';

export type PlanShot = {
  id: string;
  src: string;
  start: number;
  dur: number;
  move?: string;
  transitionIn?: string;
  keepAudio?: boolean;
  note?: string;
  clip?: string; // original clip for cut.py — ignored here
  in?: number;
  srcIn?: number; // seconds into src where the shot starts (default 0)
  rate?: number; // playback rate (default 1; 0.5–0.8 = documentary slow motion)
  focus?: [number, number]; // frame px the camera moves toward (default centre)
  zoom?: number; // base scale (default 1)
  moveAmount?: number; // in/out: scale delta (default 0.04); drift: fraction of width (0.025); rise: fraction of height (0.03)
  driftDir?: 'left' | 'right'; // move "drift": direction the camera travels (default alternates per shot)
  crop?: [number, number]; // object-position % when the source aspect differs from the frame
  grade?: 'warm' | 'cool' | 'neutral'; // per-shot grade nudge (default neutral)
};

export type Overlay = { type: string; start: number; dur: number; props?: Record<string, any> };

export type Plan = {
  version: number;
  slug?: string;
  engine?: string;
  template?: string;
  format: { w: number; h: number; fps: number };
  duration: number;
  brand?: string;
  audio?: {
    voice?: { src: string; start: number; in?: number; dur?: number; volume?: number }[];
    music?: {
      src: string;
      offset?: number;
      volume?: number;
      duckUnderVoice?: boolean;
      start?: number;
      duckVolume?: number;
      fadeOut?: number;
    } | null;
    sfx?: { src: string; start: number; volume?: number; in?: number; dur?: number; fadeIn?: number; fadeOut?: number }[];
  };
  words?: { w: string; s: number; e: number }[];
  captionGroups?: { text: string; s: number; e: number; emph?: boolean }[];
  sections?: { id?: string; num?: string; title: string; sub?: string; start: number; end: number }[];
  shots: PlanShot[];
  overlays?: Overlay[];
};

export type Brand = {
  name: string;
  colors: { primary: string; secondary?: string; ink?: string; paper?: string; dark?: string; textDark?: string };
  fonts: { display: string; displayBold?: string; body?: string };
  logo?: string;
  logoMark?: string;
  contact?: { company?: string; address?: string; phone?: string; email?: string; web?: string };
  contactLabels?: string[];
  cta?: string;
  tagline?: string;
};

export type FilmProps = { plan: Plan; brand: Brand; bgm: boolean };
