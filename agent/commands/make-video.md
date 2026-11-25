---
name: make-video
description: Đưa thư mục cảnh quay và một câu về phim – Cutkit chỉ hỏi điều cần hỏi, làm mẫu ngắn cho bạn chọn rồi mới dựng cả phim.
argument-hint: <thư mục cảnh quay> <phim nói về gì>
edition: free
---
Luôn trả lời bằng tiếng Việt – lời thường, không thuật ngữ.
Make a film with Cutkit from the footage folder and the sentence the user gave. Cutkit tools: use the MCP tools of the `cutkit` server when this app has them; otherwise run the same verb as `DV/bin/cutkit <verb> … --json` and read the JSON.
1. Read `DV/RULES.md` once. Folder or sentence missing: ask once, as numbered options.
2. `cutkit_start` with a short name, the sentence as `brief` and the folder as `footage` (CLI: `cutkit new "<tên>" --brief "…" --footage <thư mục>`).
3. Loop: call `cutkit_next` with the video folder and do exactly the step it returns – its `do` names the tool (or command), `ask` holds the questions to put as numbered options, `images` are files to open and look at yourself, `rules` the RULES.md codes that apply, `guide` the file to read for that step. Long work (scan, voices, sample, render, review) runs in the background: poll `job_status` until it is done, then call `cutkit_next` again.
4. Samples first (STO-05): the user picks the style by its poster sheet and the voice by ear before any full build. Never pick for the user; stop for their approval of the script.
5. Anything the user must see, hear or choose: show the image or file path in the chat and wait for the answer.
6. When `cutkit_next` says `review`: run everything in {cmd:check}, then give the film's path and a plain-words summary.
