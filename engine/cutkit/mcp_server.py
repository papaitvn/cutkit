"""`cutkit mcp` – stdio MCP server exposing the same verbs as the `cutkit` command (plan § 3.4).

Uses the official `mcp` Python SDK when it is installed in the kit's .venv; otherwise a small built-in JSON-RPC server
that speaks the same subset (initialize, ping, tools/list, tools/call). CUTKIT_MCP_IMPL=builtin forces the built-in one.
Long steps (ingest, render, picture review) start background jobs and return at once; poll with `job_status`.
Images are returned as absolute file paths in the JSON (`images`, `sheet`, …) – the agent opens them itself.
"""
import json
import os
import sys

from . import __version__, commands as K

INSTRUCTIONS = ("Cutkit dựng video tiếng Việt từ một thư mục cảnh quay. Gọi cutkit_next với thư mục video và làm đúng bước nó "
                "trả về; người dùng không phải dân kỹ thuật – hỏi bằng các lựa chọn trong «ask». Ảnh luôn là đường dẫn tệp: tự mở "
                "để nhìn. Việc lâu (quét, dựng, duyệt hình) chạy nền – hỏi tiến độ bằng job_status.")

S = {"type": "string"}
WORK = {"type": "string", "description": "thư mục video: đường dẫn tuyệt đối, work/<slug>, projects/<p>/videos/<v> hoặc slug"}


def _obj(props, required=()):
    return {"type": "object", "properties": props, "required": list(required), "additionalProperties": False}


# Names follow plan § 3.4. Studio-only tools (ask_user, show_user, licence) come from the add-on through ext.py.
TOOLS = [
    ("cutkit_status", "Kiểm máy (Python, Node, ffmpeg, Chrome, HyperFrames, khóa ElevenLabs – không bao giờ đọc khóa ra), bản Cutkit, "
     "và các video đang có cùng bước của từng video.", _obj({}), lambda a: K.status()),
    ("cutkit_start", "Tạo video mới trong $CUTKIT_HOME từ một câu đề bài (và thư mục cảnh quay, thương hiệu, dự án nếu có). Trả về bước tiếp.",
     _obj({"name": S, "brief": S, "footage": S, "brand": S, "project": S, "platform": S, "duration": {"type": "integer"}, "lang": S},
          ["name"]),
     lambda a: K.new(a.get("name"), brief=a.get("brief"), footage=a.get("footage"), brand=a.get("brand"), project=a.get("project"),
                     platform=a.get("platform"), duration=a.get("duration"), lang=a.get("lang"))),
    ("cutkit_next", "Bước tiếp theo của một video: đang ở đâu, việc cần làm (công cụ + lệnh), câu hỏi cho người dùng, luật áp dụng, ảnh cần xem.",
     _obj({"work": WORK}, ["work"]), lambda a: K.next_(a.get("work"))),
    ("brief_set", "Ghi (hoặc xem, khi không đưa gì) đề bài của một video: nội dung, nền tảng, thời lượng, ngôn ngữ.",
     _obj({"work": WORK, "text": S, "platform": S, "duration": {"type": "integer"}, "lang": S}, ["work"]),
     lambda a: K.brief(a.get("work"), a.get("text"), platform=a.get("platform"), duration=a.get("duration"), lang=a.get("lang"))),
    ("footage_scan", "Quét cảnh quay của một video (chạy nền): tờ ảnh xem nhanh, lời nói trong clip. Hỏi tiến độ bằng job_status.",
     _obj({"work": WORK, "footage": S, "stills": {"type": "boolean"}, "grid": {"type": "boolean"}}, ["work"]),
     lambda a: K.ingest(a.get("work"), footage=a.get("footage"), stills=bool(a.get("stills")), grid=bool(a.get("grid")))),
    ("style_pick", "Ba phong cách cho một đề bài, mỗi cái một tờ ảnh mẫu (đường dẫn ảnh) để người dùng tự chọn. Không đưa đề bài: mọi phong cách.",
     _obj({"brief": S, "industry": S}),
     lambda a: K.styles("pick", brief=a.get("brief"), industry=a.get("industry")) if a.get("brief") else K.styles("list")),
    ("style_show", "Bảng cảnh của một phong cách (cảnh, vai câu, ô ảnh, phụ đề) và ảnh mẫu từng cảnh.",
     _obj({"id": S}, ["id"]), lambda a: K.styles("show", id=a.get("id"))),
    ("style_choose", "Ghi phong cách người dùng đã chọn cho một video.",
     _obj({"work": WORK, "id": S}, ["work", "id"]), lambda a: K.styles("choose", work=a.get("work"), id=a.get("id"))),
    ("script_approve", "Ghi lần duyệt kịch bản của người dùng. Chỉ gọi khi người dùng đã nói đồng ý.",
     _obj({"work": WORK}, ["work"]), lambda a: K.approve(a.get("work"), "script")),
    ("voice_audition", "Đọc thử cùng một câu bằng vài giọng (chạy nền) để người dùng nghe rồi chọn. Trả về thư mục tệp tiếng.",
     _obj({"work": WORK, "gender": {"type": "string", "enum": ["female", "male"]}, "voices": S}, ["work"]),
     lambda a: K.voices(a.get("work"), gender=a.get("gender"), voice_ids=a.get("voices"))),
    ("sample_make", "Đoạn mẫu 5–10 giây theo phong cách đã chọn (chạy nền; mỗi lúc một bản dựng trên máy). Trả về mã việc.",
     _obj({"work": WORK, "id": S, "label": S, "seconds": {"type": "number"}}, ["work"]),
     lambda a: K.sample(a.get("work"), id=a.get("id") or "A", label=a.get("label"), seconds=float(a.get("seconds") or 9))),
    ("film_check", "Kiểm plan.json và film.json của một video: lỗi, cảnh báo, giá trị lấy từ tầng nào.",
     _obj({"work": WORK}, ["work"]), lambda a: K.check(a.get("work"))),
    ("render_start", "Dựng bản đầy đủ (chạy nền; mỗi lúc chỉ một bản dựng trên máy). Hỏi tiến độ bằng job_status.",
     _obj({"work": WORK, "quality": {"type": "string", "enum": ["draft", "looks", "delivery"]}, "check_only": {"type": "boolean"}},
          ["work"]),
     lambda a: K.render(a.get("work"), quality=a.get("quality"), check_only=bool(a.get("check_only")))),
    ("job_status", "Tiến độ việc chạy nền gần nhất của một video (quét, giọng, mẫu, dựng, duyệt hình): trạng thái, phần trăm, tệp ra.",
     _obj({"work": WORK}, ["work"]), lambda a: K.job(a.get("work"))),
    ("review_run", "Cổng duyệt hình bản dựng mới nhất (QA-02, chạy nền): số đo và tờ khung hình (đường dẫn ảnh) để tự nhìn trước khi đưa người dùng.",
     _obj({"work": WORK}, ["work"]), lambda a: K.check(a.get("work"), review=True)),
    ("revise_note", "Thêm một ghi chú sửa của người dùng (note, mốc giây at) hoặc xem các ghi chú chưa xử lý.",
     _obj({"work": WORK, "note": S, "at": {"type": "number"}, "version": S}, ["work"]),
     lambda a: K.revise(a.get("work"), note=a.get("note"), at=a.get("at"), version=a.get("version"))),
    ("rule_add", "Biến một góp ý của người dùng thành bản nháp luật (chưa làm – trả lời «chưa làm được»).",
     _obj({"note": S}, ["note"]), lambda a: K.rule_add(a.get("note"))),
]


def all_tools():
    from . import ext
    ext.load()
    return TOOLS + list(ext.MCP_TOOLS)




def call(name, args):
    """→ (result dict, is_error). Never lets a script's sys.exit or exception kill the server."""
    t = next((x for x in all_tools() if x[0] == name), None)
    if not t:
        return {"ok": False, "say": f"Không có công cụ «{name}»."}, True
    try:
        res = t[3](args or {})
    except SystemExit as e:
        return {"ok": False, "say": f"Bước này dừng lại (mã {e.code})."}, True
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "say": f"Lỗi: {type(e).__name__}: {e}"}, True
    return res, False


def tool_list():
    return [{"name": n, "description": d, "inputSchema": s} for n, d, s, _ in all_tools()]


# ---------------------------------------------------------------- official SDK
def _serve_sdk():
    import anyio
    import mcp_types as types
    from mcp.server.lowlevel import Server
    from mcp.server.stdio import stdio_server

    async def list_tools(ctx, params):
        return types.ListToolsResult(tools=[types.Tool(name=t["name"], description=t["description"], input_schema=t["inputSchema"])
                                            for t in tool_list()])

    async def call_tool(ctx, params):
        res, err = await anyio.to_thread.run_sync(call, params.name, params.arguments or {})
        return types.CallToolResult(content=[types.TextContent(type="text", text=json.dumps(res, ensure_ascii=False, indent=1))],
                                    structured_content=res, is_error=err)

    server = Server("cutkit", version=__version__, instructions=INSTRUCTIONS, on_list_tools=list_tools, on_call_tool=call_tool)

    async def run():
        async with stdio_server() as (r, w):
            await server.run(r, w, server.create_initialization_options())

    anyio.run(run)
    return 0


# ---------------------------------------------------------------- built-in fallback
PROTOCOLS = ("2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05")


def handle(msg):
    """One JSON-RPC message → response dict, or None for notifications."""
    mid, method, params = msg.get("id"), msg.get("method"), msg.get("params") or {}
    if mid is None:
        return None
    if method == "initialize":
        want = params.get("protocolVersion")
        result = {"protocolVersion": want if want in PROTOCOLS else PROTOCOLS[0], "capabilities": {"tools": {"listChanged": False}},
                  "serverInfo": {"name": "cutkit", "version": __version__}, "instructions": INSTRUCTIONS}
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = {"tools": tool_list()}
    elif method == "tools/call":
        res, err = call(params.get("name"), params.get("arguments"))
        result = {"content": [{"type": "text", "text": json.dumps(res, ensure_ascii=False, indent=1)}], "structuredContent": res,
                  "isError": err}
    else:
        return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": f"method not found: {method}"}}
    return {"jsonrpc": "2.0", "id": mid, "result": result}


def _serve_builtin(stdin=None, stdout=None):
    stdin, stdout = stdin or sys.stdin, stdout or sys.stdout
    for line in stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except ValueError:
            resp = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "parse error"}}
        else:
            resp = handle(msg) if isinstance(msg, dict) else None
        if resp is not None:
            stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            stdout.flush()
    return 0


def implementation():
    if os.environ.get("CUTKIT_MCP_IMPL") == "builtin":
        return "builtin"
    try:
        import inspect
        import mcp_types  # noqa: F401 – SDK 2.x (constructor handlers); 1.x has another API → built-in server
        from mcp.server.lowlevel import Server
        return "sdk" if "on_call_tool" in inspect.signature(Server.__init__).parameters else "builtin"
    except Exception:  # noqa: BLE001 – missing or broken SDK → built-in server
        return "builtin"


def main():
    return _serve_sdk() if implementation() == "sdk" else _serve_builtin()
