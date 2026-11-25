## Story structures and hooks (`story-structures.csv`, `hooks.csv`)

Researched 2026-11-16. Every row is written in our own words. Only short framework names (AIDA, PAS, hook–body–close)
and cited figures come from the sources. Beat percentages are Cutkit's starting allocations, not measurements.
"Fetched" means the page was read directly during research. Every URL below returned HTTP 200 on 2026-11-16.

Confidence policy: `high` means the structure or hook type is named in official platform guidance (TikTok, Meta,
Google/YouTube). `medium` means widely-cited practitioner or copywriting guidance, or agreement between two or more
independent repos. `low` means a single repo or a Cutkit synthesis.

Retention and recall figures are quoted only in `notes` and always with their origin. All of them are
vendor-reported and none is independently verified:
- TikTok says 90% of ad recall impact is captured in the first 6 s (TikTok "Value of View" analysis, 2020).
- Google/Kantar (2021) report that ads following ABCD averaged +30% short-term sales likelihood and +17% long-term brand contribution.
- Meta (2016) reports people spend 1.7 s on a mobile feed item versus 2.5 s on desktop, and can recall content after 0.25 s of exposure.

### Official platform guidance

| Source | URL | Status | Used for |
|---|---|---|---|
| TikTok for Business, Creative Codes | https://ads.tiktok.com/business/en/creative-codes | fetched | six codes; "stick to a structure" (hook, body, close); hook via suspense, surprise or emotion; 9:16, 720p+, UI safe space; sound |
| TikTok for Business blog, creative best practices for top-performing ads | https://ads.tiktok.com/business/en/blog/creative-best-practices-top-performing-ads | fetched | hook/body/close detail; product on screen; CTA cards; vendor stats (90% recall in 6 s, Value of View 2020) |
| TikTok Ads help, Creative best practices for performance ads | https://ads.tiktok.com/help/article/creative-best-practices | fetched | proposition in the first 3 s, hook in the first 6 s; feature creators, employees, customers; clear CTA; safe zone |
| TikTok for Business, Video advertising guide | https://ads.tiktok.com/business/en/guides/video-advertising-guide | fetched | hook in 3 s (product in action, relatable question, bold statement, transformation); story types: problem-solution-benefit, tease-reveal-CTA, first-person, listicle (points under ~4 s), quick demo (product in use within 2 s), testimonial, day-in-the-life; 21–34 s typical ad length; CTA visual + voice |
| TikTok Creative Center, Top Ads | https://ads.tiktok.com/business/creativecenter/inspiration/topads/pc/en | link checked | where to browse current high-performing ads (reference only, no row depends on it alone) |
| Meta for Business, The science of the hook (Reels) | https://www.facebook.com/business/news/the-science-of-the-hook-how-to-supercharge-your-reels-performance | fetched | three hook types: value promise, statement of intent, question or invitation; text hooks; A/B test hooks; audio |
| Meta for Business (Facebook IQ, 2016), Capturing attention in feed | https://www.facebook.com/business/news/insights/capturing-attention-feed-video-creative | fetched | design for sound off; show the brand early; 1.7 s vs 2.5 s per feed item; recall after 0.25 s |
| Think with Google, YouTube video ad creative (ABCD) | https://business.google.com/us/think/future-of-marketing/youtube-video-ad-creative/ | fetched | Attention: open mid-action or on a close-up, bold contrast, rich audio; Branding early and often; Connection; Direction |
| Think with Google, Creative best practices for YouTube ads | https://business.google.com/us/think/future-of-marketing/creative-best-practices-youtube-ads/ | fetched | ABCD definitions; tighter framing and large text for small screens; Google/Kantar 2021 figures |
| YouTube Help, Measure key moments for audience retention | https://support.google.com/youtube/answer/9314415 | fetched | the intro metric (share still watching at 30 s); align thumbnail and title with the opening (background, not cited in rows) |
| YouTube Help, Content tab analytics tips | https://support.google.com/youtube/answer/12942217 | fetched | typical intro ≈30 s; top moments, spikes and dips (background) |
| YouTube Help, Understand your content performance | https://support.google.com/youtube/answer/12220281 | link checked | Shorts "viewed vs swiped away" metric exists; YouTube publishes no benchmark (background) |

### Storytelling and copywriting references

| Source | URL | Status | Used for |
|---|---|---|---|
| Buffer, copywriting formulas | https://buffer.com/resources/copywriting-formulas/ | fetched | AIDA, PAS, BAB, 4Ps, SCQA, FAB, scarcity (AICPBSAWN) |
| Copyblogger, Problem-Agitate-Solve | https://copyblogger.com/problem-agitate-solve/ | fetched | PAS steps |
| Nielsen Norman Group, Inverted pyramid | https://www.nngroup.com/articles/inverted-pyramid/ | link + title checked | most important information first (FAQ, news, year in review) |
| NPR, interview with Kenn Adams on the Story Spine | https://www.npr.org/transcripts/nx-s1-5750619 | link + title checked; content via search summary | story-spine beats and origin (people-mission, story-once hook) |
| Duarte, Resonate | https://www.duarte.com/resources/books/resonate/ | fetched | audience as hero; conflict to resolution (brand-manifesto). The "sparkline" detail is not on this page, so the row is `low` |
| Harvard Business Review (2014), Why your brain loves good storytelling | https://hbr.org/2014/10/why-your-brain-loves-good-storytelling | link + title checked | character and tension hold attention (three-act, manifesto); background only |
| Wikipedia: AIDA, Three-act structure, Dramatic structure, In medias res, Cold open, STAR, Case study, Testimonial, Listicle, Tutorial, FAQ, Social proof, Call to action, Product demonstration, Teaser, Countdown, Vlog, Unboxing, Behind-the-scenes, Time-lapse, Montage, Curiosity, Zeigarnik effect, Inverted pyramid | https://en.wikipedia.org/wiki/AIDA_(marketing) (and sibling articles cited per row) | link checked | definitions and history of each named form; no figures taken |

### Open-source repos

| Repo | License | Files used | Used for |
|---|---|---|---|
| coreyhaines31/marketingskills, https://github.com/coreyhaines31/marketingskills | MIT | skills/ad-creative/references/hook-system.md, skills/copywriting/references/copy-frameworks.md | hook = visual + spoken line + caption, no duplication; opening moves (curiosity gap, bold claim, confession, contrast, POV, question, countdown, proof-first, choice, old vs new, us vs them, false assumption); on-ramp rule; testimonial and case-study section patterns |
| rediumvex/viral-hooks-skill, https://github.com/rediumvex/viral-hooks-skill | MIT | hooks-database.md | hook categories (curiosity, contrarian, authority, listicle/value stack, question, story, myth-buster, specificity, confession); used only as a taxonomy cross-check, with our own formulas and examples |
| artemnovitckii/content-skills, https://github.com/artemnovitckii/content-skills | MIT | storytelling/SKILL.md | "but / therefore, never and then" beat linking; write the first and last lines first |

GitHub repos considered and **not** used: cliprise/awesome-ai-tiktok-video-prompts (no licence);
shixinzhang/tiktok-viral-hooks and subkap88-coder/Hook-Brain (GitHub reports a non-standard licence, NOASSERTION);
vyralcontent/content-skills (MIT, but it duplicated the repos above and nothing was taken from it).

### Alignment with `video-types.csv`

`video-types.csv` lists hook *types* in `hook_types` (e.g. `result-first;number`). `kbcore.get` resolves a hook
reference by id first, then by name or `type`. For that reason, each referenced type has a representative row placed
first in `hooks.csv`. Every `story_structure` id in `video-types.csv` exists in `story-structures.csv`.
