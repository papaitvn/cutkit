// Geometry for 16:9 (designed on 1920x1080, scaled by u = W/1920 for other wide sizes).
// PLAN_SCHEMA landscape safe area: text inside the central 90 %, subtitles 80–120 px off the bottom.
// Editorial grid: 12 columns, outer margin 5 % (96 px), text blocks hang off the left margin.
export type Layout = ReturnType<typeof layoutFor>;

export const layoutFor = (W: number, H: number) => {
  const u = Math.min(W / 1920, H / 1080);
  const side = Math.round(W * 0.05);
  const top = Math.round(H * 0.06);
  const r = (n: number) => Math.round(n * u);
  return {
    W,
    H,
    u,
    r,
    safe: { top, bottom: H - top, side },
    caption: { bottom: H - r(96), size: r(46), maxWidth: Math.round(W * 0.7) },
    chapter: {
      x: side + r(24), // hero block left edge
      cy: Math.round(H * 0.58), // hero baseline area (lower-middle: the horizon line of most footage stays clear)
      num: r(300),
      title: r(124),
      titleMax: Math.round(W * 0.62),
      kicker: r(32),
      slot: { x: side, y: top + r(22) }, // corner label (top-left)
      label: r(30),
    },
    lower: { x: side + r(24), bottom: H - r(220), name: r(58), role: r(28) },
    quote: { x: Math.round(W * 0.16), cy: Math.round(H * 0.46), size: r(84), maxWidth: Math.round(W * 0.66), mark: r(240) },
    stat: { x: side + r(24), xr: W - side - r(24), cy: Math.round(H * 0.5), value: r(260), unit: r(96), label: r(42), context: r(30) },
    place: { pad: side + r(24), topY: top + r(96), botY: H - r(230), name: r(84), region: r(26), coords: r(24) },
    brand: { cy: Math.round(H * 0.4), logoH: r(300), logoW: r(640), tagline: r(44), contact: r(26) },
    // film look: soft top (corner label) + bottom (subtitles) shade
    scrim:
      'linear-gradient(180deg, rgba(0,0,0,0.30) 0%, rgba(0,0,0,0) 22%, rgba(0,0,0,0) 58%, rgba(0,0,0,0.22) 74%, rgba(0,0,0,0.55) 100%)',
  };
};
