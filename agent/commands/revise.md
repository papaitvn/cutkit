---
name: revise
description: Sửa phim vừa dựng theo góp ý của bạn; mỗi góp ý được ghi thành luật để lần sau không phải nhắc lại.
argument-hint: <góp ý, vd: giây 12 chữ nhỏ quá>
edition: free
---
Luôn trả lời bằng tiếng Việt – lời thường, không thuật ngữ.
Apply the user's review notes to the last film, so they never have to say the same thing twice (RULES.md). Cutkit tools: use the MCP tools of the `cutkit` server when this app has them; otherwise run the same verb as `DV/bin/cutkit <verb> … --json` and read the JSON.
1. Find the film: the video folder the user names, else the most recent one in `cutkit_status`. Unsure → ask once, as numbered options.
2. None given → ask once what they would change, with the second it happens if they know it.
3. Fix each note at its source (script, `film.json`, `plan.json`, choices) and change only what the note is about; then `film_check`, `render_start` (one render at a time, SYS-01) and everything in {cmd:check}.
4. Turn each note into a rule in `DV/RULES.md` (right group, a code, written as a rule – not the user's words).
5. Show the new version next to the old one and say, note by note, what changed – in plain words.
