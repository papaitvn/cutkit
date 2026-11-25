// Format-dependent geometry. Landscape is recomposed (not scaled) from portrait, following the
// PLAN_SCHEMA safe areas:
// portrait text in y 168–1330; landscape text inside the central 90 %, captions 80–120 px off the bottom.

export type Layout = ReturnType<typeof layoutFor>;

export const layoutFor = (W: number, H: number) => {
  const landscape = W > H;
  if (!landscape) {
    return {
      W,
      H,
      landscape,
      safe: { top: 168, bottom: 1330, side: 64 },
      caption: { bottom: 1300, size: 56, maxWidth: 940 },
      chapter: { hero: { x: W / 2, y: 820 }, slot: { x: 64 + 64, y: 236 }, heroMax: 112, heroWidth: 900, label: 38 },
      term: { x: 64, top: 1031, size: 76 },
      lower: { x: 64, top: 1010 },
      word: { cy: 0.4 * H, size: 104, maxWidth: 940 },
      stat: { x: 64, cy: 0.42 * H },
      hook: { cy: 0.439 * H, maxFS: 262, maxWidth: W - 80, maxBlockH: 0.42 * H, eyebrowH: 132, eyebrowGap: 110, subSize: 38 },
      // scrim: dark at the bottom (captions) and a light one at the top (chapter label)
      scrim:
        'linear-gradient(180deg, rgba(0,0,0,0.38) 0%, rgba(0,0,0,0) 22%, rgba(0,0,0,0) 46%, rgba(0,0,0,0.28) 62%, rgba(0,0,0,0.62) 78%, rgba(0,0,0,0.5) 100%)',
      end: {
        mode: 'stack' as const,
        cx: W / 2,
        cy: 590,
        logoW: 560,
        logoH: 350,
        amp: 330,
        r0: 300,
        textTop: 880,
        textX: 0,
        textW: W,
        hotline: 112,
      },
    };
  }
  const side = Math.round(W * 0.05);
  const top = Math.round(H * 0.05);
  return {
    W,
    H,
    landscape,
    safe: { top, bottom: H - top, side },
    caption: { bottom: H - 100, size: 54, maxWidth: Math.round(W * 0.78) },
    chapter: { hero: { x: W / 2, y: 0.5 * H }, slot: { x: side + 64, y: top + 120 }, heroMax: 132, heroWidth: Math.round(W * 0.72), label: 38 },
    term: { x: side, top: H - 100 - 150 - 110, size: 72 },
    lower: { x: side, top: H - 100 - 150 - 130 },
    word: { cy: 0.42 * H, size: 112, maxWidth: Math.round(W * 0.8) },
    stat: { x: side, cy: 0.45 * H },
    hook: { cy: 0.47 * H, maxFS: 230, maxWidth: 0.8 * W, maxBlockH: 0.56 * H, eyebrowH: 96, eyebrowGap: 56, subSize: 34 },
    scrim:
      'linear-gradient(180deg, rgba(0,0,0,0.36) 0%, rgba(0,0,0,0) 26%, rgba(0,0,0,0) 50%, rgba(0,0,0,0.3) 66%, rgba(0,0,0,0.62) 86%, rgba(0,0,0,0.55) 100%)',
    end: {
      mode: 'columns' as const,
      cx: Math.round(W * 0.3),
      cy: Math.round(H * 0.47),
      logoW: 600,
      logoH: 380,
      amp: 600,
      r0: 330,
      textTop: 0,
      textX: Math.round(W * 0.53),
      textW: Math.round(W * 0.47) - side,
      hotline: 104,
    },
  };
};
