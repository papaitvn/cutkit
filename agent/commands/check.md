---
name: check
description: Tự kiểm phim trước khi giao: chữ, độ tương phản, lời đọc, nhịp hình – lỗi nào sửa xong mới đưa bạn xem.
argument-hint: [đường dẫn phim]
edition: free
---
Luôn trả lời bằng tiếng Việt – lời thường, không thuật ngữ.
Check a finished film before the user sees it (QA-01, QA-02, QA-03). Cutkit tools: use the MCP tools of the `cutkit` server when this app has them; otherwise run the same verb as `DV/bin/cutkit <verb> … --json` and read the JSON.
1. Film: the video folder the user gave, else the newest one in `cutkit_status`.
2. `film_check` with that folder – fix every error in `plan.json` / `film.json`.
3. `review_run` with that folder, poll `job_status` until done, then open and look at the review sheet image and every `qa/` strip yourself; answer the questions in `DV/docs/quality/REVIEW.md` (VIS-07 text contrast ≥ 4.5:1, VIS-13 reading text ≥ 28 px).
4. Sound and words: `DV/bin/cutkit step qa <video.mp4> --plan <plan.json> --stt`.
5. Fix, re-render with `render_start` (one render at a time on the machine) and check again. Report in plain words: passed, what you fixed, what still needs the user's call – not the raw tables.
