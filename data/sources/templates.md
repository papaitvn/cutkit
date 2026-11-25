# Sources – templates and scene systems (templates.csv)

Compiled 2026-11-16 by reading the local code and docs listed below. Nothing was guessed from upstream READMEs alone.
Readiness is `ready` only when a full plan render in `cutkit/work/*` or a component demo in `catalog/demos/index.json`
shows the template rendering through Cutkit's own pipeline. `adaptable` means the code is on this machine and can be
ported or wrapped, but it does not read `plan.json` today. `reference-only` means: learn from it, but do not render with it,
because of a RULES.md conflict, brand or client assets, or because it is not a template.

## Cutkit's own templates

| Template | Path | Read | Evidence of rendering | Licence |
|---|---|---|---|---|
| doc-concrete-short | `templates/doc-concrete-short` | TEMPLATE.md, render.mjs, src/ | `work/sample-remotion` (9:16), `work/sample-remotion-2` (16:9), `work/sample-remotion-3`, 44 demos `*__remotion__*` | Internal (Apache-2.0 parts, see THIRD_PARTY_NOTICES.md); Remotion License |
| brand-film-wide | `templates/brand-film-wide` | TEMPLATE.md, render.mjs, src/ | component demos `bf-*` in `catalog/demos` (16:9) | Internal; Remotion License |
| look-hf | `templates/look-hf` | build.py, `looks/_kit/`, `looks/README.md` | poster sheets `looks/<id>/posters/` and `look.py check` for every shipped look (9:16) | Internal; HyperFrames Apache-2.0; GSAP standard licence |

## HyperFrames registry – Apache-2.0

- Engine: https://github.com/heygen-com/hyperframes, docs at https://hyperframes.heygen.com. Registry at https://github.com/heygen-com/hyperframes/tree/main/registry.
  The local CLI is `cutkit/node_modules/hyperframes` v0.9.6 (package.json licence Apache-2.0).

## Engines

- Remotion: https://www.remotion.dev/docs/. Licence: https://www.remotion.dev/license (free for individuals and companies of up to 3 people;
  larger companies need a company licence).
- GSAP (used by every HyperFrames block): https://gsap.com/community/standard-license/
