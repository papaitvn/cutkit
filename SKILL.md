---
name: cutkit
description: Bộ công cụ nội bộ dựng video tiếng Việt từ một thư mục cảnh quay – short dọc hoặc video dài ngang – có lời dẫn (AI viết, kịch bản dán sẵn, hoặc giọng có sẵn trong clip), phụ đề, motion, hiệu ứng, nhạc; theo mẫu nếu có. Dùng khi người dùng đưa video/thư mục/link Drive và muốn ra video hoàn chỉnh, hoặc nhắc "cutkit", "dựng video", "làm short", "làm video từ thư mục này", "cài đặt cutkit", "set up cutkit".
---

# cutkit

Gốc: thư mục chứa file này (gọi là `DV`; plugin Claude Code: `DV` = `${CLAUDE_PLUGIN_ROOT}`; Codex/Antigravity: thường `~/.agents/skills/cutkit`).
Không gian làm việc (video, thương hiệu, dự án của người dùng): `$CUTKIT_HOME`, mặc định `~/Cutkit`. Không bao giờ chép thứ của khách vào `DV`.

## Cách làm – chỉ gọi lệnh, đừng tự đoán quy trình
Dùng các công cụ MCP của máy chủ `cutkit` (plugin Claude Code tự bật; Codex/Antigravity: thêm `DV/bin/cutkit mcp` vào cấu hình MCP).
Không có MCP thì chạy đúng động từ đó bằng `DV/bin/cutkit <lệnh> … --json` và đọc JSON.

1. Lần đầu trên máy: `cutkit_status` (`cutkit status`). Thiếu gì thì nói bằng lời thường; người dùng đồng ý mới chạy `DV/bin/cutkit setup --run`.
2. Video mới: `cutkit_start` (tên ngắn, đề bài, thư mục cảnh quay) → trả về thư mục video.
3. Rồi lặp: **`cutkit_next` với thư mục video, làm đúng bước nó trả về.**
   - `do`: công cụ (hoặc lệnh) cần chạy · `ask`: câu hỏi đưa cho người dùng dưới dạng lựa chọn đánh số · `images`: ảnh TỰ MỞ ra nhìn
   - `rules`: mã luật trong `DV/RULES.md` áp cho bước này · `guide`: tệp cần đọc cho bước này · `who`: đến lượt ai (user / agent / machine)
   - Việc lâu (quét, giọng, mẫu, dựng, duyệt hình) chạy nền: hỏi `job_status` đến khi xong rồi gọi lại `cutkit_next`.
4. Công cụ: `cutkit_status` · `cutkit_start` · `cutkit_next` · `brief_set` · `footage_scan` · `style_pick` / `style_show` / `style_choose` ·
   `script_approve` · `voice_audition` · `sample_make` · `film_check` · `render_start` · `job_status` · `review_run` · `revise_note`.
   Một bước riêng chưa có công cụ: `DV/bin/cutkit step <bước> …` (`cutkit step --list`; bước nào cũng có `--help`).
5. Lệnh gõ tắt cho người dùng: `/cutkit:setup`, `/cutkit:make-video`, `/cutkit:styles`, `/cutkit:revise`, `/cutkit:check`.

## Luật cứng
- Đọc hết `DV/RULES.md` một lần mỗi phiên. Thứ bậc: người dùng > RULES.md > gợi ý của Cutkit. Vi phạm luật = làm lại.
- Người dùng không phải dân kỹ thuật: hỏi một lần bằng lựa chọn trắc nghiệm, không thuật ngữ, nói kết quả bằng lời thường. Luôn trả lời bằng tiếng Việt.
- Mẫu trước (STO-05): người dùng chọn phong cách bằng tờ ảnh mẫu và giọng bằng tai trước khi dựng bản đầy đủ. Không chọn thay.
- Viết kịch bản theo THỂ LOẠI (SCR-09, `DV/data/genres.csv`): quảng cáo dịch vụ, giới thiệu, review, bản tin, khuyến mãi, hướng dẫn, doanh nghiệp, vấn đề – giải pháp, lời chúc; chỉ kể chuyện khi đề bài yêu cầu. Làm đúng câu mở / phải có / cấm của thể loại, rồi `script_check --genre <id>`.
- Không bịa số liệu, tên, chức danh (DAT-01). Không đăng tải gì lên mạng, không gửi gì lên HeyGen. Cảnh quay, giọng, logo, thương hiệu không rời máy.
- Khóa ElevenLabs: người dùng tự dán vào `$CUTKIT_HOME/.env.local` (hoặc trang Cài đặt của Studio) – không bao giờ hỏi khóa trong khung chat.
- Mỗi lúc chỉ một bản dựng trên máy (SYS-01) – `render_start` và `sample_make` tự xếp hàng.
- Người dựng tự NHÌN khung hình trước khi đưa người dùng xem (QA-02); ảnh luôn là đường dẫn tệp – mở ra xem.

## Hỏi ngay trong cuộc trò chuyện
Mọi thứ người dùng cần nghe, xem, chọn, duyệt: đưa đường dẫn tệp / ảnh trong khung chat rồi chờ trả lời (giao diện Cutkit Studio có ở bản Cutkit Studio).

## Khi người dùng chê
Sửa đúng chỗ họ nói (`revise_note` ghi lại góp ý) → chuẩn hóa góp ý thành một luật trong `DV/RULES.md` (đúng nhóm, có mã, viết thành quy định) + một dòng `RULES-CHANGELOG.md`; kiểm được bằng máy thì thêm vào bước kiểm. Không để người dùng phải nhắc một điều hai lần.

## Tra cứu thêm
Quy trình đầy đủ từng bước (lệnh, tham số, ghi chú cũ): `DV/docs/workflow-reference.md`. Hợp đồng dữ liệu: `DV/PLAN_SCHEMA.md`. Phong cách: `DV/looks/README.md`.
