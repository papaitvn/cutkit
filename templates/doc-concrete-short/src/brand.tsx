// Brand tokens + film context. Colours, fonts and logo come from brand.json only; the neutral
// "documentary concrete" look values (concrete stage, warm black, tungsten light) are template
// constants, lightly tinted toward the brand paper colour.
import React, { createContext, useContext, useEffect, useState } from 'react';
import { continueRender, delayRender, staticFile } from 'remotion';
import type { Brand, Plan } from './types';
import { layoutFor, type Layout } from './layout';
import { derive, type Model } from './model';

export const FAMILY = 'DCBrand';
export const FONT = `${FAMILY}, system-ui, sans-serif`;

const hex = (h: string) => {
  const s = h.replace('#', '');
  const f = s.length === 3 ? s.split('').map((c) => c + c).join('') : s.slice(0, 6);
  const n = parseInt(f, 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
};
export const mixHex = (a: string, b: string, t: number) => {
  const A = hex(a);
  const B = hex(b);
  return '#' + A.map((v, i) => Math.round(v + (B[i] - v) * t).toString(16).padStart(2, '0')).join('');
};
export const rgba = (h: string, a: number) => {
  const [r, g, b] = hex(h);
  return `rgba(${r},${g},${b},${a})`;
};

export const tokensFor = (brand: Brand) => {
  const c = brand.colors ?? ({} as Brand['colors']);
  const paper = c.paper ?? '#ffffff';
  const stage = c.stage ?? mixHex('#ebe7e0', paper, 0.12); // light poured-concrete stage
  const textDark = c.textDark ?? '#1c1814';
  return {
    primary: c.primary ?? '#f05c24',
    ink: c.ink ?? '#ffffff',
    textDark,
    paper,
    stage0: stage,
    stage1: mixHex(stage, '#8a8072', 0.16),
    stageHi: mixHex(stage, '#ffffff', 0.45),
    stageMid: mixHex(stage, '#8a8072', 0.08),
    warmBlack: '#0c0a09', // look constant: unlit end-card wall / vignettes
    ink2: mixHex(textDark, paper, 0.12),
    ink3: mixHex(textDark, paper, 0.3),
  };
};
export type Tokens = ReturnType<typeof tokensFor>;

// ── assets: fonts + logo-mark analysis, loaded once per tab before anything renders ──
export type Assets = { mark: { src: string; x: number; y: number; w: number; h: number; natW: number; natH: number } | null; logo: { src: string; natW: number; natH: number } | null };

const loadImage = (src: string) =>
  new Promise<HTMLImageElement>((res, rej) => {
    const im = new Image();
    im.onload = () => res(im);
    im.onerror = () => rej(new Error(`image failed: ${src}`));
    im.src = src;
  });

/** Stacked logo (symbol above a wordmark) → the symbol's box, found from the widest empty row band. */
const analyseMark = (im: HTMLImageElement) => {
  const w = im.naturalWidth;
  const h = im.naturalHeight;
  const cv = document.createElement('canvas');
  cv.width = w;
  cv.height = h;
  const ctx = cv.getContext('2d')!;
  ctx.drawImage(im, 0, 0);
  const d = ctx.getImageData(0, 0, w, h).data;
  const rowOn = (y: number) => {
    for (let x = 0; x < w; x++) if (d[(y * w + x) * 4 + 3] > 24) return true;
    return false;
  };
  const rows = Array.from({ length: h }, (_, y) => rowOn(y));
  const top = rows.indexOf(true);
  const bot = rows.lastIndexOf(true);
  if (top < 0) return { x: 0, y: 0, w, h };
  let best = { a: -1, b: -1 };
  let y = top;
  while (y <= bot) {
    if (!rows[y]) {
      const a = y;
      while (y <= bot && !rows[y]) y++;
      if (y - a > best.b - best.a) best = { a, b: y };
    } else y++;
  }
  const content = bot - top + 1;
  const markBottom = best.a > 0 && best.b - best.a >= Math.max(3, h * 0.02) && best.a - top >= content * 0.35 ? best.a : bot + 1;
  let x0 = w;
  let x1 = 0;
  for (let yy = top; yy < markBottom; yy++)
    for (let x = 0; x < w; x++)
      if (d[(yy * w + x) * 4 + 3] > 24) {
        if (x < x0) x0 = x;
        if (x > x1) x1 = x;
      }
  return { x: x0, y: top, w: Math.max(1, x1 - x0 + 1), h: markBottom - top };
};

const cache = new Map<string, Assets>();
const loadAssets = async (brand: Brand): Promise<Assets> => {
  const f = brand.fonts;
  const faces = [
    new FontFace(FAMILY, `url(${staticFile(f.display)})`, { weight: '900' }),
    new FontFace(FAMILY, `url(${staticFile(f.displayBold ?? f.display)})`, { weight: '800' }),
    new FontFace(FAMILY, `url(${staticFile(f.body ?? f.displayBold ?? f.display)})`, { weight: '500' }),
  ];
  const loaded = await Promise.all(faces.map((x) => x.load()));
  loaded.forEach((x) => document.fonts.add(x));
  await document.fonts.ready;
  let logo: Assets['logo'] = null;
  let mark: Assets['mark'] = null;
  if (brand.logo) {
    const src = staticFile(brand.logo);
    const im = await loadImage(src);
    logo = { src, natW: im.naturalWidth, natH: im.naturalHeight };
    if (!brand.logoMark) mark = { src, natW: im.naturalWidth, natH: im.naturalHeight, ...analyseMark(im) };
  }
  if (brand.logoMark) {
    const src = staticFile(brand.logoMark);
    const im = await loadImage(src);
    mark = { src, x: 0, y: 0, w: im.naturalWidth, h: im.naturalHeight, natW: im.naturalWidth, natH: im.naturalHeight };
  }
  return { logo, mark };
};

// ── text measurement (canvas, same font) ──
let mctx: CanvasRenderingContext2D | null = null;
export const measure = (text: string, weight: number, size: number, letterSpacingEm = 0) => {
  if (typeof document === 'undefined') return text.length * size * 0.62;
  if (!mctx) mctx = document.createElement('canvas').getContext('2d');
  const c = mctx!;
  c.font = `${weight} ${size}px ${FAMILY}`;
  (c as any).letterSpacing = `${letterSpacingEm * size}px`;
  return c.measureText(text).width;
};
/** largest size ≤ max at which every line fits maxWidth */
export const fitSize = (lines: string[], weight: number, max: number, maxWidth: number, ls = 0) => {
  const w = Math.max(...lines.map((l) => measure(l, weight, 100, ls)));
  return Math.max(10, Math.min(max, Math.floor((maxWidth / Math.max(1, w)) * 100)));
};
/** split a line into two balanced lines at a word boundary */
export const balance = (text: string) => {
  const ws = text.split(/\s+/);
  if (ws.length < 2) return [text];
  let best = 1;
  let bestD = Infinity;
  for (let i = 1; i < ws.length; i++) {
    const d = Math.abs(ws.slice(0, i).join(' ').length - ws.slice(i).join(' ').length);
    if (d < bestD) {
      bestD = d;
      best = i;
    }
  }
  return [ws.slice(0, best).join(' '), ws.slice(best).join(' ')];
};

// ── context ──
type Film = { plan: Plan; brand: Brand; T: Tokens; L: Layout; M: Model; A: Assets };
const Ctx = createContext<Film | null>(null);
export const useFilm = () => useContext(Ctx)!;

export const FilmProvider: React.FC<{ plan: Plan; brand: Brand; children: React.ReactNode }> = ({ plan, brand, children }) => {
  const key = JSON.stringify(brand.fonts) + brand.logo + brand.logoMark;
  const [assets, setAssets] = useState<Assets | null>(() => cache.get(key) ?? null);
  const [handle] = useState(() => (cache.get(key) ? null : delayRender('brand fonts + logo', { timeoutInMilliseconds: 120000 })));
  useEffect(() => {
    if (assets) return;
    loadAssets(brand)
      .then((a) => {
        cache.set(key, a);
        setAssets(a);
      })
      .catch((e) => {
        console.error(e);
        setAssets({ logo: null, mark: null });
      });
  }, []); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => {
    if (assets && handle !== null) continueRender(handle);
  }, [assets, handle]);
  const value = React.useMemo(() => {
    if (!assets) return null;
    return { plan, brand, T: tokensFor(brand), L: layoutFor(plan.format.w, plan.format.h), M: derive(plan), A: assets };
  }, [assets, plan, brand]);
  if (!value) return null;
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
};
