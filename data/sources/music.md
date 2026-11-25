# Sources for `music.csv`

Researched on 2026-11-16. Every URL below was either fetched or returned by a web search during that research. None was made up. Where a site blocked automated fetching (HTTP 403), the note says so and names where the figures came from. Licence terms change, so re-check the official page before a commercial delivery.

## Standards (confidence: high)

| Source | What we took from it |
|---|---|
| EBU R 128 v5.0 (Nov 2023): https://tech.ebu.ch/publications/r128 · PDF https://tech.ebu.ch/docs/r/r128.pdf | The programme loudness target is −23.0 LUFS. A ±1.0 LU tolerance applies only where the target is not practically achievable (for example, live). A ±0.2 LU tolerance covers measurement error in QC. Maximum true peak is −1 dBTP in production. Measure with a BS.1770 / Tech 3341 meter and measure the whole programme, not only the speech. LRA is not recommended for items under 1 min. |
| EBU R 128 s1 v3.0 (Aug 2020), short-form content: https://tech.ebu.ch/docs/r/r128s1.pdf | For adverts and promos the target is −23 LUFS, with maximum short-term loudness of +5 LU (−18 LUFS) and true peak −1 dBTP. LRA is not applicable. |
| EBU R 128 s2 v3.0 (Nov 2023), streaming: https://tech.ebu.ch/docs/r/r128s2.pdf · page https://tech.ebu.ch/publications/r128s2 | The default is to stream at −23 LUFS unchanged, with loudness metadata. A higher interim distribution level is allowed when the broadcaster controls the dynamic processing; the document's figure shows −18 LUFS. The exact bounds of the interim range could not be extracted from the PDF text, so the CSV does not state them. |
| EBU Tech 3341, loudness metering ("EBU Mode"), v4.0: https://tech.ebu.ch/publications/tech3341 | Meter behaviour used in the measurement rule. |
| ITU-R BS.1770-5 (11/2023, in force), *Algorithms to measure audio programme loudness and true-peak audio level*: https://www.itu.int/rec/R-REC-BS.1770 | The measurement standard behind LUFS/LKFS and true peak. |
| AES TD1008 (2021, supersedes TD1004), streaming loudness: https://www.aes.org/technical/documentDownloads.cfm?docID=731 (403 to automated fetch). The figures come from Ian Shepherd's summary at https://productionadvice.co.uk/td1008/ | Distribution loudness of −18 LUFS for speech and "assorted" content and −16 LUFS for music, with the loudest album track around −14 LUFS. These are recommendations, not enforced. |

## Platform loudness

| Source | Status | What we took from it |
|---|---|---|
| Spotify for Artists, loudness normalisation: https://support.spotify.com/us/artists/article/loudness-normalization/ | **Official** | Spotify normalises to −14 LUFS (ITU 1770), with listener options of loud −11 and quiet −19. It recommends true peak below −1 dBTP, or below −2 dBTP if the master is louder than −14 LUFS. |
| Apple Podcasts, audio requirements: https://podcasters.apple.com/support/893-audio-requirements | **Official** | About −16 LKFS ±1 dB, true peak −1 dBFS, measured per BS.1770-5. |
| YouTube Help, "stable volume": https://support.google.com/youtube/answer/14106294 | **Official, no number** | Stable volume is on by default, evens out loud and quiet parts, and is off for YouTube Music and official music videos. YouTube publishes **no** LUFS target. |
| Production Advice (Ian Shepherd, Oct 2023): https://productionadvice.co.uk/youtube-music/ | **Measured / reported** | YouTube video turns loud material down to about −14 LUFS. YouTube Music only reduces material above about −7 LUFS (the author's observation). |
| MeterPlugs (Sep 2019): https://www.meterplugs.com/blog/2019/09/18/youtube-changes-loudness-reference-to-14-lufs.html | **Reported** (vendor blog) | YouTube's reference moved to −14 LUFS. Quiet content is not turned up. "Stats for nerds" readings can differ from LUFS by up to 3 dB. |
| TikTok, Instagram Reels, Facebook | **None found** | No official loudness target was found during research. The CSV treats −14 LUFS on these platforms as a working convention, not a spec. |

## Dialogue and mixing research (AES and audio post)

| Source | What we took from it |
|---|---|
| Torcoli, Freke-Morin, Paulus, Simon, Shirley, "Preferred levels for background ducking to produce esthetically pleasing audio for TV with clear speech", *J. Audio Eng. Soc.* 67(12):1003–1011, 2019. DOI https://doi.org/10.17743/jaes.2019.0052 (403 to bots) · record https://cris.fau.de/publications/234640600 | During ducking, keep commentary at least 10 LU above music and at least 15 LU above ambience. Non-expert listeners preferred about 4 LU more difference than experts. Preferences vary a lot between individuals. Loudness was measured per BS.1770-4. |
| Auphonic, "Dialog loudness normalization" (Oct 2020): https://auphonic.com/blog/2020/10/08/dialog-loudness-normalization/ | Netflix's dialogue-gated target is −27 LKFS ±2 LU, with dialogue LRA ≤ 7 LU. A full-programme measurement can pass while speech is too quiet. Auphonic recommends a loudness-to-speech ratio (LSR) of ≤ 5 LU. The Netflix spec page itself now redirects to a JavaScript knowledge hub and could not be read directly. |
| University of Salford dataset, *Effect of background music arrangement and tempo on foreground speech intelligibility*: https://salford-repository.worktribe.com/output/3636737/effect-of-background-music-arrangement-and-tempo-on-foreground-speech-intelligibility-listening-experiment-data-and-statistical-analyses-spreadsheets (403 to bots; content seen in search excerpt only) | It cites BBC guidance: turn background music down about 3 dB more when it plays with speech, and avoid lyrics and heavily percussive beats. Confidence is medium because only the excerpt was seen. |
| FFmpeg filters documentation (ebur128, loudnorm): https://ffmpeg.org/ffmpeg-filters.html#ebur128 | The measuring tool for the "measure the final file" rule. |

## Music and SFX library licences (official pages)

| Library | Licence as stated by the library | Source |
|---|---|---|
| YouTube Audio Library | Tracks are "copyright-safe" for YouTube videos and can be monetised in the YouTube Partner Program; downloaded tracks are not claimed by Content ID. Creative Commons tracks need the artist credited in the video description, using the generated text. The page **does not cover** use outside YouTube. | https://support.google.com/youtube/answer/3376882 |
| Pixabay Music | Pixabay Content License covers all content, including audio. Use is free and needs no attribution, and the content may be modified. It may not be sold or distributed *standalone*, meaning substantially unchanged; combining it into a new work is fine. Users must check third-party rights in samples. AI-generated uploads must be labelled. | https://pixabay.com/service/license-summary/ · https://pixabay.com/service/terms/ |
| Mixkit | The "Stock Music Free License" and the "Sound Effects Free License" are listed separately at /license/, and the licence text is in a script-loaded modal. Mixkit's own info page says the free licence covers commercial projects (ads, social, music videos) with no attribution. The User Terms forbid reselling items in their original form or making them available to third parties. Check the label on each item. | https://mixkit.co/license/ · https://mixkit.co/llm-info/ · https://mixkit.co/terms/ |
| Free Music Archive | The licence is set per track. CC BY and CC0 allow commercial video. CC BY-SA allows it, but the derivative must be shared under BY-SA. CC BY-NC forbids commercial use, including promotion. CC BY-ND forbids syncing to video. The retired FMA-Limited licence is personal use only. Credit title, artist, source and licence. | https://freemusicarchive.org/License_Guide · CC licences https://creativecommons.org/licenses/by/4.0/ and https://creativecommons.org/publicdomain/zero/1.0/ |
| ElevenLabs Music | The model terms (last updated 09 Oct 2026) list plan tiers. Free gets 11 min and no downloads, needs attribution ("Eleven Music") and has streaming distribution prohibited. Starter has streaming prohibited. Creator and above may distribute to streaming platforms and must follow platform AI labels. Film, TV, radio and studio games are excluded on every plan except full Enterprise, and music-library resale is excluded. The help centre says free-plan output has **no commercial licence**. Cutkit therefore uses a paid plan only. | https://elevenlabs.io/eleven-music-model-specific-terms · https://elevenlabs.io/docs/help-center/legal/can-i-publish-the-content-i-generate-on-the-platform/llms.txt |
| Freesound (SFX) | Licences are CC0, CC BY and CC BY-NC, plus the older Sampling+ licence, which Freesound reads as roughly BY-NC and also bars advertising. Credit gives the sound title, uploader, link and licence. | https://freesound.org/help/faq/ |

## Open-source repositories (practitioner guidance, confidence: medium)

These must also be listed in `data/SOURCES.md` with their licences.

| Repo | Licence | Files used | What we took from it |
|---|---|---|---|

All row text in `music.csv` is our own wording. Numbers come from the documents above. BPM ranges and instrument lists for the moods are Cutkit house guidance; they carry `medium` or `low` confidence, not `high`.
