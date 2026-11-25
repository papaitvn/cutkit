# Third-party notices

Cutkit builds on the open-source projects below. Each keeps its own licence; copies are in `licenses/`.
Full per-row source credits for the knowledge base are in `data/SOURCES.md`.

## Code and templates

| Project | Licence | How Cutkit uses it | Licence file |
|---|---|---|---|
| [gl-transitions](https://github.com/gl-transitions/gl-transitions) | MIT (two shaders BSD) | Reference for transition data (`data/transitions.csv`); ideas only, no code copied. Cloned to `vendor/gl-transitions` by `scripts/setup.sh`. | `licenses/gl-transitions-LICENSE.txt` |
| [HyperFrames](https://github.com/heygen-com/hyperframes) (npm `hyperframes`) | Apache-2.0 | Render engine for the style template `look-hf`. | `licenses/hyperframes-LICENSE.txt` |
| [GSAP](https://gsap.com) | GSAP standard no-charge licence | Animation runtime used by HyperFrames compositions. | https://gsap.com/standard-license |
| [Remotion](https://www.remotion.dev) | Remotion License | Render engine for `doc-concrete-short` and `brand-film-wide`. **Free for individuals and companies of up to 3 people; larger companies need a Remotion company licence** (https://www.remotion.dev/license). | https://github.com/remotion-dev/remotion/blob/main/LICENSE.md |

## Fonts

| Font | Licence | Where |
|---|---|---|
| Be Vietnam Pro | SIL OFL 1.1 | `brands/_demo/fonts/`, `templates/doc-concrete-short/fixtures/` |

## Media (GitHub Release assets, not in git)

- `demo-assets/stock/*.mp4`: Wikimedia Commons clips under CC0 and CC BY 4.0; authors, sources and changes are listed in
  `demo-assets/stock/LICENSES.md`.
- `catalog/demos`, `catalog/hero`, `demo-assets/*.mp4`: rendered by Cutkit with the fictional sample brand `brands/_demo`
  and the stock clips above. They contain no client material.
