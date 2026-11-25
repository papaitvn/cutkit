// Types of cutkit/PLAN_SCHEMA.md (version 1) as this template reads them.
// Every time is in seconds, absolute from the start of the video. Media paths have already been
// rewritten by render.mjs to paths under the per-render public/ staging dir.

export type Move = 'in' | 'out' | 'punch' | 'still' | 'auto';
export type Transition =
  | 'cut' | 'wipe' | 'dip' | 'whip' | 'leak' | 'flash' | 'blur' | 'punch' | 'block';

export type PlanShot = {
  id: string;
  src: string;
  start: number;
  dur: number;
  move?: Move;
  transitionIn?: Transition;
  keepAudio?: boolean;
  note?: string;
  // v1.1: clip/in describe the ORIGINAL clip that cut.py cuts src from — this template ignores them.
  clip?: string;
  in?: number;
  // optional doc-concrete-short extensions (PLAN_SCHEMA.md "Bổ sung doc-concrete-short")
  srcIn?: number; // seconds into src where the shot starts (default 0 = pre-cut shot)
  rate?: number; // playback rate (default 1)
  focus?: [number, number]; // frame px the camera moves toward (default centre)
  zoom?: number; // base scale (default 1)
  moveAmount?: number; // push amount for in/out (default 0.05)
  punchAt?: number[]; // move "punch": absolute times of the two jumps
  crop?: [number, number]; // object-position in % when the source aspect differs from the frame
  via?: { src: string; srcIn?: number }[]; // transitionIn "whip": footage panels passed through in the blur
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
  colors: { primary: string; secondary?: string; ink?: string; paper?: string; dark?: string; textDark?: string; stage?: string };
  fonts: { display: string; displayBold?: string; body?: string };
  logo?: string;
  logoMark?: string;
  contact?: { company?: string; address?: string; phone?: string; email?: string };
  cta?: string;
};

export type FilmProps = { plan: Plan; brand: Brand; bgm: boolean };
