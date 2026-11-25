## Captions (`captions.csv`)

Researched 2026-11-16. Rows are written in our own words; only numbers and short rule names come from the sources.
"Fetched" means the page was read directly. "Indirect" means the site blocked automated reading, so the figure
was checked against two or more secondary summaries (and, for the BBC, the BBC's own validator); those rows are
marked `medium` unless an independent source confirms them.

### Subtitle standards

| Source | URL | Status | Used for |
|---|---|---|---|
| Netflix Timed Text Style Guide: General Requirements | https://partnerhelp.netflixstudios.com/hc/en-us/articles/215758617-Timed-Text-Style-Guide-General-Requirements | fetched | min 5/6 s and max 7 s per event, 2 lines max, one line where possible, centred top or bottom, line-break do-not-split list, avoid on-screen text |
| Netflix Vietnamese Timed Text Style Guide | https://partnerhelp.netflixstudios.com/hc/en-us/articles/220447048-Vietnamese-Timed-Text-Style-Guide | fetched | 42 characters per line; 17 cps adult / 13 cps children (20 / 17 cps SDH); bottom-heavy pyramid; number style (1-10 in words, decimal comma, thousands period); ellipsis character; no italics for emphasis; avoid mouths, faces and on-screen text |
| Netflix Timed Text Style Guide: Subtitle Timing Guidelines | https://partnerhelp.netflixstudios.com/hc/en-us/articles/360051554394-Timed-Text-Style-Guide-Subtitle-Timing-Guidelines | fetched | 2-frame minimum gap; in-time on the first audio frame (or 1-2 frames); 0.5 s linger; shot-change snapping; chaining (gaps are 2 frames or >=0.5 s); 20-frame minimum at 24 fps |
| BBC Subtitle Guidelines | https://www.bbc.co.uk/accessibility/forproducts/guides/subtitles/ | indirect (bbc.co.uk blocks automated fetch) | 160-180 wpm; about 0.3 s per word; 37 characters / about 68% of width on 16:9; about 25 characters and up to 3 lines on 9:16; line height 8% (16:9, 1:1) and 4.5% (9:16) of video height |
| BBC ttml-validator discussion: BBC Subtitle Guidelines technical requirements | https://github.com/bbc/ttml-validator/discussions/10 | fetched | font size about 6.67% (landscape) / 3.75% (vertical) of render height; line-height target 120-125%; background on the text span, not the region; regions inside 5-95% of the frame |
| Ofcom, Guidelines on Providing TV and On Demand Access Services | https://www.ofcom.org.uk/__data/assets/pdf_file/0026/282806/Ofcoms-Guidelines-on-Providing-TV-and-On-Demand-Access-Services.pdf | indirect (403 to automated fetch; figure seen in search results) | max 160-180 wpm for pre-recorded programmes; over 200 wpm hard for many viewers |
| FCC caption quality standards, 47 CFR 79.1(j)(2) (Cornell LII copy) | https://www.law.cornell.edu/cfr/text/47/79.1 | fetched | accuracy, synchronicity, completeness, placement (do not block faces, text, graphics) |
| FCC 14-12, Closed Captioning Quality Report and Order | https://docs.fcc.gov/public/attachments/fcc-14-12a1.pdf | from search, not read in full | background for the four quality standards |
| W3C WCAG 2.2 Understanding SC 1.2.2 Captions (Prerecorded) | https://www.w3.org/WAI/WCAG22/Understanding/captions-prerecorded.html | fetched | Level A; open (burned-in) captions are a sufficient technique; captions must not block relevant content |
| W3C WAI, Captions/Subtitles | https://www.w3.org/WAI/media/av/captions/ | fetched | automatic captions need editing; one missing word can reverse meaning |
| W3C WCAG 2.2 Understanding SC 1.4.3 Contrast (Minimum) | https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html | fetched | 4.5:1 normal text, 3:1 large text (applied to burned-in captions as a target; WCAG does not address video captions directly) |
| EBU R 95, Safe areas for 16:9 television production, v1.1 (June 2017) | https://tech.ebu.ch/docs/r/r095.pdf | fetched (PDF text extracted) | action-safe 3.5%, graphics-safe 5% at each edge |
| EBU Tech 3380, EBU-TT-D subtitling distribution format | https://knowledgehub.ebu.ch/publications/tech3380 | from search (403 to fetch) | context only: the format the BBC guidelines and validator target; no row depends on it alone |

### Vietnamese language

| Source | URL | Status | Used for |
|---|---|---|---|
| Coupé, Oh, Dediu, Pellegrino (2019), "Different languages, similar encoding efficiency", Science Advances 5(9) eaaw2594 | https://www.science.org/doi/10.1126/sciadv.aaw2594 | indirect (403); figures via CNRS and phys.org | Vietnamese is about 8 bits per syllable and among the slowest syllable rates of 17 languages; information rate about 39 bits/s |
| CNRS press release on the same study | https://www.cnrs.fr/en/press/similar-information-rates-across-languages-despite-divergent-speech-rates | fetched | Vietnamese grouped with slow, information-dense tonal languages |
| phys.org report on the same study | https://phys.org/news/2019-09-faster-slower-languages-convey-similar.html | fetched | Japanese and Spanish speakers produce about 50% more syllables/s than Vietnamese and Thai |
| Nguyen et al. (2018), "A Fast and Accurate Vietnamese Word Segmenter", LREC 2018 | https://aclanthology.org/L18-1410/ | fetched (PDF text extracted) | whitespace separates syllables, not words; about 85% of word types have 2+ syllables |
| RDRsegmenter (code linked from that paper) | https://github.com/datquocnguyen/RDRsegmenter | linked from the paper | word segmentation before caption grouping |
| Donny Trương, Vietnamese Typography: Diacritical Details | https://vietnamesetypography.com/diacritical-details/ | fetched (all rights reserved, so we only summarise) | stacked marks (circumflex/breve + tone), dot below, and their effect on leading |

### Practitioner source

| Source | URL | License | Used for |
|---|---|---|---|

Cutkit's own `RULES.md` rules 2, 3, 6 and 8 and its baseline rules (safe area y 168-1330, room for diacritics) are applied in the rows that mention them.

### Numbers derived by us (not stated directly by any source)

- **About 4.5 characters per Vietnamese syllable** (including space and punctuation, NFC), measured on about 100 syllables of neutral construction and product narration. At about 5.25 syllables/s, that gives about 23 cps, above Netflix's 17 cps. From this comes the narration target of 3.8-4.4 syllables/s (17-20 cps). Confidence: medium.
- **The exact Vietnamese syllable rate (about 5.2-5.3 syllables/s)** is reported by secondary coverage of Coupé et al. It also matches 39 bits/s ÷ about 8 bits/syllable. We could not open the paper's table, so the figure is `medium`. It was measured on read text, and spontaneous or TTS speech will differ.
- **Frame conversions at 30 fps:** Netflix 20 frames@24 becomes 25 frames@30, and 12 frames@24 (0.5 s) becomes 15 frames@30. These are plain arithmetic.
- **px sizes:** 42 characters at 56 px is about 1250-1300 px, about 68% of 1920. Punchy caps of 16-18 characters at 64-76 px fit in about 900 px. These estimates use typical sans-serif average glyph widths, so check them on screen. Confidence: low to medium.
- **Line-height 1.25-1.35 and mask padding (0.35 em top, 0.2 em bottom) for Vietnamese capitals:** this is our practice, extending the BBC 120-125% target. Confidence: medium.

### Not found

- No Vietnamese broadcast standard (VTV or similar) for subtitle reading speed was found online.
- No study was found that measures Vietnamese speech rate in broadcast news or TTS.
