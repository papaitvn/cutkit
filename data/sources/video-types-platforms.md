## Video types and platforms (`video-types.csv`, `platforms.csv`)

Researched 2026-11-16. Every row is written in our own words; only spec numbers and short rule names come from the sources.
"Fetched" means the page was read directly. "Search" means the site blocked automated reading (LinkedIn), so the figures
come from the search engine's view of the official page and agreeing secondary guides.

Confidence: `high` means the core numbers come from an official spec page. `medium` means widely cited practitioner guidance, or an
official spec plus a practitioner safe zone. `low` means a single source or our own judgement for a Vietnamese SME use case. 20 of
the 60 video types are `low`: they are reasonable starting points, not measured results.

### Column conventions (video-types.csv)

- `template` is the preferred Cutkit template for 16:9 films (`doc-concrete-short`); vertical films are built with `look-hf`
  from the industry look (LOOK-01). `mode` is the motion energy the effect director reads (chac-chan, nang-luong or
  sang-trong; never ban-ve, per VIS-03).
- `platforms` uses ids from `platforms.csv`.
- `caption_style` and `music_mood` use ids from `captions.csv` and `music.csv`, checked when this file was written.
- `story_structure` and `hook_types` are provisional ids, because `story-structures.csv` and `hooks.csv` did not exist yet.
  - Structures: hook-proof-points-payoff-cta, progress-timeline, handover-reveal, process-steps, problem-solution-result,
    before-after-reveal, feature-climb, brand-manifesto, walkthrough-tour, highlights-montage, testimonial-arc, case-study-star,
    listicle-tips, how-to-steps, faq-answer, explainer-what-why-how, day-in-the-life, offer-urgency-cta, teaser-reveal,
    people-mission, year-in-review, interview-highlight, greeting-message.
  - Hook types: question, bold-claim, contrast, number, problem, result-first, behind-the-scenes, before-after, reveal, pov,
    curiosity-gap, direct-address, timelapse, myth-bust, offer, sensory.
  - Reconcile these ids when those files are written.
- `shot_len_s`:
  - 1.5–2.5 s for AI-narrated shorts and 2–4 s for long-form follow Cutkit SKILL.md and RULES.
  - 1.1–1.4 s for talking-head shorts comes from measured creator reels.

### Official platform specs

| Source | URL | Status | Used for |
|---|---|---|---|
| TikTok Ads, Auction In-Feed Ads (video specs) | https://ads.tiktok.com/help/article/video-ads-specifications?lang=en | fetched | 9:16 recommended; min 540x960 / 960x540 / 640x640; up to 10 min; 500 MB; bitrate >=516 kbps; safe-zone templates by ratio, caption and anchor |
| TikTok Ads, Reservation In-Feed Ads specs | https://ads.tiktok.com/help/article?aid=10002745 | fetched | 5–60 s, 9–15 s recommended; bitrate >=2500 kbps; caption ~100 characters before truncation; safe zone shrinks with longer captions |
| TikTok Ads, Creative best practices for performance ads | https://ads.tiktok.com/help/article/creative-best-practices?lang=en | fetched | >=720p, 9:16, sound on, hook in the first 6 s, core message in the first 3 s, ~5–10 words/s of on-screen text, 3–5 creatives per ad group |
| Meta Ads Guide, Instagram Reels video | https://www.facebook.com/business/ads-guide/update/video/instagram-reels | fetched | 9:16, 1440x2560, 0 s–15 min, 4 GB; H.264, AAC >=128 kb/s; safe zone 14% top / 35% bottom / 6% sides; no copyrighted music |
| Meta Ads Guide, Facebook Feed video | https://www.facebook.com/business/ads-guide/update/video/facebook-feed | fetched | 4:5, 1440x1800, 1 s–241 min, 4 GB; primary text 50–150, headline 27 characters; captions recommended |
| Meta Ads Guide, video placements index | https://www.facebook.com/business/ads-guide/update/video | fetched | list of Meta video placements |
| YouTube Help, Recommended upload encoding settings | https://support.google.com/youtube/answer/1722171 | fetched | MP4 fast start; H.264 High, closed GOP of half the frame rate, 4:2:0; 1080p 8/12 Mbps, 4K 35–45 Mbps; AAC-LC 48 kHz; BT.709 |
| YouTube Help, Video resolution & aspect ratios | https://support.google.com/youtube/answer/6375112 | fetched | 16:9 resolution ladder; don't add your own padding; the player pads vertical video on desktop |
| YouTube Help, Understand three-minute YouTube Shorts | https://support.google.com/youtube/answer/15424877 | fetched | square or vertical up to 3 min = Short; Shorts over 1 min with a Content ID claim are blocked worldwide |
| YouTube Help, Video chapters | https://support.google.com/youtube/answer/9884579 | fetched | first chapter at 00:00, at least 3, each >=10 s |
| YouTube Help, Add end screens | https://support.google.com/youtube/answer/6388789 | search | end screens sit in the last 5–20 s |
| LinkedIn, Video ads specs | https://business.linkedin.com/advertise/ads/sponsored-content/video-ads/specs | search (LinkedIn resets automated connections) | 16:9 640x360–1920x1080; 1:1 up to 1920x1920; 3 s–30 min; 75 KB–500 MB; 15–30 s recommended |
| EBU R 95, Safe areas for 16:9 television production, v1.1 (2017) | https://tech.ebu.ch/docs/r/r095.pdf | fetched (PDF text extracted) | action-safe 3.5%, graphics-safe 5% at each edge, used for the 16:9 and signage safe zones |
| Google Ads Help, About the ABCDs of effective video ads | https://support.google.com/google-ads/answer/14783551 | fetched | attention, branding early and in audio, connection, a clear CTA; Shorts guidance; used in the do/avoid columns of promo, brand and product rows |
| YouTube Official Blog, Creator Playbook tips: the first 15 seconds | https://blog.youtube/creator-and-artist-stories/youtube-creator-playbook-tips-first-15 | search (older, 2011) | set up the video within the first 15 s, used for long-form talking-head and lesson rows |
| MDN, Multimedia: video (web performance) | https://developer.mozilla.org/docs/Learn_web_development/Extensions/Performance/video | fetched | hero video: strip audio, compress, WebM + MP4 smallest first, autoplay/loop/muted/playsinline |

### Market data and industry guides

| Source | URL | Status | Used for |
|---|---|---|---|
| DataReportal, Digital 2026: Vietnam | https://datareportal.com/reports/digital-2026-vietnam | fetched | Vietnamese reach: Facebook 79.0M, Zalo 78.3M MAU (VNG), TikTok 76.1M adults, YouTube 62.1M, Instagram 11.7M, LinkedIn 10.0M members; used to rank platforms for SMEs |
| Wistia, How to choose the right marketing video length (2026 State of Video data) | https://wistia.com/blog/optimal-video-length | fetched | under 1 min for social and promo; 1–5 min for demos, explainers and tutorials; 5–30 min for case studies and webinars |
| Buffer, Instagram Reels length analysis (2.7M Reels) | https://buffer.com/resources/instagram-reels-length | fetched | max 20 min, only <=3 min recommended to non-followers; 90–179 s gave the best reach lift |
| Jon Loomer, Meta video ad length requirements | https://www.jonloomer.com/meta-video-ad-length-requirements/ | fetched | per-placement min/max from Meta's guide; ads on Facebook Reels 4–15 s; one 5–15 s cut fits every placement |
| Tubefilter, Meta turns all Facebook videos into Reels (June 2025) | https://www.tubefilter.com/2025/06/17/meta-facebook-reels-all-videos-update/ | fetched | Facebook videos published as Reels with no length or format limit |
| ManyPixels, TikTok ad specs with measured safe zones | https://www.manypixels.co/blog/social-media-design/tiktok-ad-specs | fetched | TikTok's official In-Feed template measured and scaled to 1080x1920: 240 top / 660 bottom / 120 sides, 180 px right column; anchor and caption variants |
| PlayPlay, LinkedIn video specs | https://playplay.com/blog/linkedin-video-specs/ | fetched | organic 3 s–10 min, 30 s–3 min recommended, square for the feed, subtitles |
| Penn State Digital Signage, Content design best practices | https://digitalsignage.psu.edu/?p=201 | fetched | signage 1920x1080 / 1080x1920; motion graphics <=30 s, video <=3 min; muted with captions always on; ~40–50 words |
| Signal Inc., Best practices for trade-show videos | https://signalinc.com/5-best-practices-for-your-next-tradeshow-conference-video/ | search | booth videos without audio; visuals carry the message |
| Vimeo, Real estate video marketing tips | https://vimeo.com/blog/post/real-estate-video-marketing | search | short scenes of detailed rooms and drone exteriors performed better |
| HomeJab, How long should a real estate walkthrough video be? | https://homejab.com/how-long-real-estate-walkthrough-video/ | search | walkthroughs of about 1–2 min |
| Enlaps, Construction timelapse with a drone (dronelapse) | https://enlaps.io/blog/post/timelapse-construction-drone-dronelapse | search | repeat the same flight path for comparable progress shots; fixed cameras for monitoring, drone for milestones |
| Birdi, Construction progress reports from drone surveys | https://www.birdi.io/blog-post/how-to-create-construction-progress-reports-using-drone-surveys | search | capture cadence by phase; side-by-side dated comparisons for client reports |
| Báo Hà Tĩnh, Zalo supports sending 1 GB files | https://baohatinh.vn/zalo-ho-tro-gui-truc-tiep-tai-lieu-clip-dung-luong-1-gb-post163404.html | search | Zalo file-size context (no official OA video spec found; `low`) |
| CellphoneS Sforum, What is Zalo Video | https://cellphones.com.vn/sforum/zalo-video | search | describes the Zalo Video short feed (no official spec; `low`) |

### Open-source repos

| Source | URL | License | Used for |
|---|---|---|---|
