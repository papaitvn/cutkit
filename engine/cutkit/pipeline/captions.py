"""captions – ngắt phụ đề theo cụm nghĩa → captionGroups trong work/<slug>/timeline.json.

--phrases phrases.txt : mỗi dòng một cụm phụ đề, theo đúng thứ tự lời đọc. Ghép lại phải TRÙNG các chữ trong
                        timeline.json (so khớp không phân biệt hoa thường/dấu câu hai đầu); sai thì báo vị trí lệch.
    Dòng bắt đầu bằng "*"  → cụm nhấn (emph).
    Dòng bắt đầu bằng "~"  → các chữ này KHÔNG có phụ đề (vd câu chốt đã có chữ lớn trên hình).
    Dòng trống / bắt đầu bằng "#" bị bỏ qua.
--auto                : ngắt tự động (dấu câu, 2–4 chữ, ≤22 ký tự) – CHỈ để làm nháp.
--emph "kỹ lưỡng|chính xác" : đánh dấu nhấn các cụm có nội dung trùng (không phân biệt hoa thường).

Ví dụ:
  .venv/bin/python -I scripts/captions.py --work work/dc --phrases work/dc/phrases.txt --emph "kỹ lưỡng|chính xác"
  .venv/bin/python -I scripts/captions.py --work work/dc --auto --write-phrases work/dc/phrases.txt
"""
import argparse
import os
import sys

from cutkit.core import dvcommon as C  # noqa: E402

BREAK_AFTER = (",", ".", ";", ":", "!", "?", "…", "–")


def parse_phrases(path):
    out = []
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            s = C.nfc(line.strip())
            if not s or s.startswith("#"):
                continue
            kind = "cap"
            if s.startswith("~"):
                kind, s = "skip", s[1:].strip()
            elif s.startswith("*"):
                kind, s = "emph", s[1:].strip()
            toks = [t for t in s.split() if t not in C.DASHES]
            if toks:
                out.append({"line": n, "kind": kind, "toks": toks})
    return out


def match(phrases, words):
    groups, i = [], 0
    for p in phrases:
        n = len(p["toks"])
        got = words[i:i + n]
        exp = [C.norm_word(t) for t in p["toks"]]
        have = [C.norm_word(w["w"]) for w in got]
        if exp != have:
            k = next((j for j in range(n) if j >= len(have) or exp[j] != have[j]), n)
            ctx = " ".join(w["w"] for w in words[max(0, i + k - 3):i + k + 5])
            C.die(f"phrases dòng {p['line']}: chữ thứ {k + 1} của dòng lệch với lời đọc.\n"
                  f"  dòng  : {' '.join(p['toks'])}\n"
                  f"  mong  : «{p['toks'][k] if k < n else '∅'}»\n"
                  f"  lời đọc (chữ #{i + k + 1}): «{words[i + k]['w'] if i + k < len(words) else 'HẾT CHỮ'}»\n"
                  f"  ngữ cảnh lời đọc: …{ctx}…")
        if p["kind"] != "skip":
            groups.append({"text": " ".join(w["w"] for w in got), "s": got[0]["s"], "e": got[-1]["e"],
                           "emph": p["kind"] == "emph", "i": [i, i + n]})
        i += n
    if i < len(words):
        rest = " ".join(w["w"] for w in words[i:i + 8])
        C.info(f"  CẢNH BÁO: còn {len(words) - i} chữ cuối không có trong phrases (không có phụ đề): «{rest}…»"
               f" – thêm dòng '~ …' nếu cố ý.")
    return groups


# chữ hay mở đầu một cụm nghĩa (ngắt TRƯỚC chữ này thì tự nhiên)
LEADS = {"và", "của", "cho", "bằng", "với", "trong", "từ", "tại", "để", "những", "các", "được", "đều", "dưới", "cùng",
         "ngay", "mà", "nhưng", "khi", "thì", "là", "từng", "đảm", "đối", "kiểm", "lấy", "hoặc", "nên", "vì", "do", "trên",
         "theo", "sau", "trước", "rồi", "đã", "đang", "sẽ", "không", "chỉ", "luôn", "giúp", "tạo", "mỗi"}


def auto_groups(words, max_words=4, max_chars=22):
    """Nháp: chia từng mệnh đề (giữa các dấu câu) bằng quy hoạch động – cụm 2–4 chữ (ưu tiên 3), ≤ max_chars,
    thưởng khi cụm mở đầu bằng chữ nối (LEADS), phạt cụm 1 chữ và cụm kết thúc bằng chữ nối."""
    clauses, cur = [], []
    for k, w in enumerate(words):
        if cur and (w.get("sec") != cur[-1][1].get("sec") or w["s"] - cur[-1][1]["e"] > 0.45):
            clauses.append(cur); cur = []
        cur.append((k, w))
        if w["w"].endswith(BREAK_AFTER):
            clauses.append(cur); cur = []
    if cur:
        clauses.append(cur)

    def cost(chunk, off=0):
        n = len(chunk)
        text = " ".join(w["w"] for _, w in chunk)
        c = {1: 6.0, 2: 0.4, 3: 0.0, 4: 0.3}.get(n, 3.0 * (n - 4) + 2)
        if len(text) > max_chars:
            c += 10.0 + (len(text) - max_chars)
        if C.norm_word(chunk[-1][1]["w"]) in LEADS:
            c += 1.5
        if n and C.norm_word(chunk[0][1]["w"]) in LEADS:
            c -= 0.7
        elif off % 2:          # tiếng Việt hay ghép 2 âm tiết: ngắt ở vị trí lẻ dễ cắt đôi một từ
            c += 0.9
        return c

    groups = []
    for cl in clauses:
        n = len(cl)
        best = [0.0] + [1e9] * n
        back = [0] * (n + 1)
        for j in range(1, n + 1):
            for i in range(max(0, j - max_words - 1), j):
                v = best[i] + cost(cl[i:j], i)
                if v < best[j]:
                    best[j], back[j] = v, i
        cuts, j = [], n
        while j > 0:
            cuts.append((back[j], j)); j = back[j]
        for i, j in reversed(cuts):
            ch = cl[i:j]
            groups.append({"text": " ".join(w["w"] for _, w in ch), "s": ch[0][1]["s"], "e": ch[-1][1]["e"], "emph": False,
                           "i": [ch[0][0], ch[-1][0] + 1]})
    return groups


def main():
    ap = argparse.ArgumentParser(description="Ngắt phụ đề theo cụm nghĩa → captionGroups trong timeline.json")
    ap.add_argument("--work", required=True, help="thư mục làm việc work/<slug>")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--phrases", help="file phrases.txt (mỗi dòng một cụm)")
    g.add_argument("--auto", action="store_true", help="ngắt tự động (chỉ làm nháp)")
    ap.add_argument("--emph", default="", help='cụm nhấn: "kỹ lưỡng|chính xác"')
    ap.add_argument("--write-phrases", help="ghi kết quả ra file phrases (để sửa tay rồi chạy lại với --phrases)")
    a = ap.parse_args()

    work = C.work_dir(a.work)
    tl_path = os.path.join(work, "timeline.json")
    tl = C.load_json(tl_path)
    words = tl["words"]
    groups = auto_groups(words) if a.auto else match(parse_phrases(C.resolve(os.getcwd(), a.phrases)), words)
    keys = {C.norm_word(k) for k in a.emph.split("|") if k.strip()}
    hit = set()
    for gr in groups:
        nk = " ".join(C.norm_word(t) for t in gr["text"].split())
        if nk in keys:
            gr["emph"] = True
            hit.add(nk)
    for k in keys - hit:
        C.info(f"  CẢNH BÁO: --emph «{k}» không trùng cụm nào (cụm nhấn phải là nguyên một cụm phụ đề)")
    long_ = [gr["text"] for gr in groups if len(gr["text"]) > 24]
    if long_:
        C.info(f"  lưu ý: {len(long_)} cụm dài >24 ký tự (có thể xuống 2 dòng): {long_[:3]}")
    tl["captionGroups"] = groups
    C.save_json(tl_path, tl)
    if a.write_phrases:
        with open(a.write_phrases, "w", encoding="utf-8") as f:
            for gr in groups:
                f.write(("*" if gr["emph"] else "") + gr["text"] + "\n")
    C.info(f"xong: {len(groups)} cụm phụ đề ({sum(gr['emph'] for gr in groups)} cụm nhấn) → {tl_path}")


if __name__ == "__main__":
    main()
