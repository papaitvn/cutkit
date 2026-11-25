"""search – tra cứu kho kiến thức cutkit (BM25, gập dấu tiếng Việt, song ngữ, tự đoán miền).

Usage:
  .venv/bin/python -I scripts/search.py "<query>" [--domain D] [-n 5] [--json] [--full]
  .venv/bin/python -I scripts/search.py --list            # domains + row counts

Domains: style | template | typography | video-types | platforms | story | script | cliches | hooks | transitions | camera |
         captions | music | components | rules   (aliases: styles, templates, fonts, story-structures, camera-moves,
         script-styles, narration, cliche, script-cliches). Omit --domain to auto-detect it from the query (keyword phrases,
  then best BM25 coverage) – the detected domain and runner-up are printed.

Examples:
  search.py "dong be tong"                       # accents optional: matches "đổ bê tông"
  search.py "câu mở cho video tuyển dụng" -n 3   # → hooks
  search.py "whip pan energy" --domain transitions
  search.py "phụ đề" --domain rules              # RULES.md parsed into rows
  search.py "phong cách điện ảnh"                # → style (styles.csv)
  search.py "kiểu kịch bản không lời dẫn"        # → script (script-styles.csv)
  search.py "sáo ngữ giải pháp tối ưu"           # → cliches (script-cliches.csv)

Pure Python stdlib. BM25 over every text column (keywords + keywords_vi weighted higher; sources not indexed).
Cutkit knowledge engine – see scripts/kbcore.py.
Results are recommendations: they never override the user or RULES.md.
"""
import argparse
import io
import json
import os
import sys

from cutkit.kb import kbcore as K  # noqa: E402

if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

TRUNC = 220
SKIP_TEXT = {"id", "name", "name_vi", "keywords", "keywords_vi", "sources", "confidence"}


def _cut(v, full):
    v = " ".join(str(v).split())
    return v if full or len(v) <= TRUNC else v[:TRUNC - 1].rstrip() + "…"


def format_text(res, full=False):
    out = []
    dom = res["domain"]
    if res.get("auto_detected"):
        dom += f" (auto-detected via {res.get('method')}"
        dom += f", runner-up: {res['runner_up']})" if res.get("runner_up") else ")"
    out.append(f"## Cutkit search · {dom}")
    out.append(f"Query: {res['query']} · source: {res.get('file')} · {res.get('count', 0)} result(s) "
               f"of {res.get('rows_in_domain', 0)} rows")
    if res.get("error"):
        out.append(f"\n{res['error']}. Retry with --domain <other> or check data/; do not invent a match.")
        return "\n".join(out)
    if not res["results"]:
        out.append("\nNo match in the knowledge base. Retry once with broader or different words (or another "
                   "--domain); if that fails, say no verified match was found and label any advice as general.")
        if res.get("suggestions"):
            out.append("Closest known terms: " + ", ".join(res["suggestions"]))
        return "\n".join(out)
    show = K.DOMAINS[res["domain"]]["show"]
    for i, hit in enumerate(res["results"], 1):
        r = hit["row"]
        title = r.get("name") or r.get("id")
        if r.get("name_vi") and r.get("name_vi") != title:
            title += f" · {r['name_vi']}"
        conf = f" · {r['confidence']}" if r.get("confidence") else ""
        out.append(f"\n### {i}. {title}")
        out.append(f"id `{r.get('id')}` · score {hit['score']}{conf} · matched: {', '.join(hit['matched'][:8])}")
        keys = [k for k in show if r.get(k)]
        if full:
            keys += [k for k in r if k not in keys and k not in SKIP_TEXT and r.get(k)]
        for k in keys:
            out.append(f"- **{k}:** {_cut(r[k], full)}")
        if full:
            for k in ("keywords", "keywords_vi", "sources"):
                if r.get(k):
                    out.append(f"- **{k}:** {r[k]}")
        elif r.get("sources"):
            out.append(f"- **sources:** {_cut(r['sources'], False)}")
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description="Tra cứu kho kiến thức cutkit (BM25, gập dấu, song ngữ)")
    ap.add_argument("query", nargs="?", default="", help="câu tra cứu (có dấu hay không dấu đều được)")
    ap.add_argument("--domain", "-d", help="miền: " + " | ".join(K.DOMAINS) + " (bỏ trống = tự đoán)")
    ap.add_argument("-n", "--max-results", type=int, default=5, help="số kết quả (1–30, mặc định 5)")
    ap.add_argument("--json", action="store_true", help="in JSON")
    ap.add_argument("--full", action="store_true", help="in đủ mọi cột, không cắt ngắn")
    ap.add_argument("--list", action="store_true", help="liệt kê miền và số dòng")
    ap.add_argument("--data", help="thư mục data khác (mặc định cutkit/data; dùng cho test)")
    ap.add_argument("--rules", help="file RULES.md khác (dùng cho test)")
    a = ap.parse_args()
    kb = K.KB(a.data, a.rules)
    if a.list:
        info = {d: {"file": K.DOMAINS[d]["file"] or "RULES.md", "rows": len(kb.rows(d))} for d in K.DOMAINS}
        if a.json:
            print(json.dumps(info, ensure_ascii=False, indent=2))
        else:
            for d, x in info.items():
                print(f"{d:12} {x['rows']:5} rows  {x['file']}")
        return
    if not a.query.strip():
        ap.error("cần câu tra cứu (hoặc --list)")
    if not 1 <= a.max_results <= 30:
        ap.error("-n phải trong 1–30")
    try:
        res = kb.search(a.query, a.domain, a.max_results)
    except ValueError as e:
        ap.error(str(e))
    if a.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(format_text(res, a.full))
    sys.exit(2 if res.get("error") else 0)


if __name__ == "__main__":
    main()
