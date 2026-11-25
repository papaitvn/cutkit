---
name: setup
description: Kiểm tra máy, cài những gì còn thiếu và cất khóa giọng đọc ElevenLabs để Cutkit chạy được.
argument-hint:
edition: free
---
Luôn trả lời bằng tiếng Việt – lời thường, không thuật ngữ.
Set up Cutkit on this machine. Cutkit tools: use the MCP tools of the `cutkit` server when this app has them; otherwise run the same verb as `DV/bin/cutkit <verb> … --json` and read the JSON.
1. `cutkit_status` (CLI: `cutkit status`) – it lists every check (Python, Node ≥ 22, ffmpeg, Chrome, HyperFrames, voice key) with a fix for each ✗.
2. Something required is missing: tell the user in plain words what and how it gets installed; only after they agree run `DV/bin/cutkit setup --run` (creates `DV/.venv`, runs `npm ci`), then check again until it passes.
3. Voice key: tell the user to put `ELEVENLABS_API_KEY=…` into `$CUTKIT_HOME/.env.local` themselves (see `DV/.env.example`). Never ask for the key in the chat.
4. Finish with one line on what to do next: {cmd:make-video} with a footage folder, or {cmd:styles} to look at styles first.
