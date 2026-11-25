---
name: styles
description: Xem ba phong cách hợp với ngành của bạn, mỗi phong cách một tờ ảnh mẫu để chọn bằng mắt.
argument-hint: <ngành, hoặc một câu về phim>
edition: free
---
Luôn trả lời bằng tiếng Việt – lời thường, không thuật ngữ.
Show the user three styles for their film and let them pick by eye (LOOK-01, STO-05). Cutkit tools: use the MCP tools of the `cutkit` server when this app has them; otherwise run the same verb as `DV/bin/cutkit <verb> … --json` and read the JSON.
1. Take the industry or the sentence the user wrote. Missing → ask once what the film is about (one line is enough).
2. `style_pick` with that sentence as `brief` (CLI: `cutkit styles pick "<câu>"`).
3. Open all three `sheet` images it returns so the user sees them (the app cannot show images → give each sheet's full path), with the style's name and its one-line reason, in plain words.
4. Ask which one, as numbered options, plus «xem thêm phong cách khác» (`style_pick` without a brief lists them all). Never choose for the user when the brief does not clearly match one industry.
5. When they pick: a video already in progress → `style_choose` with its folder and the style id; otherwise say the next step is a 10-second opening in that style on their own footage ({cmd:make-video}).
