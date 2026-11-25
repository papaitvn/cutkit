"""merge_catalog – gộp danh mục thành phần từ nhiều file nhỏ (để nhiều agent cùng thêm thành phần không đè nhau).

Nguồn:  catalog/components.d/*.json   – mỗi file: {"group": "...", "source": "...", "components": [ ... ], "notDemoed": {...}?}
                                         00-core.json là danh mục gốc (giữ nguyên _doc, _fragment, hfStyles, samples).
        catalog/demo-text.d/*.json    – mỗi file: {"vi": {khóa: chuỗi}, "en": {khóa: chuỗi}}; 00-core.json là bảng gốc.
Ra:     catalog/components.json, catalog/demo-text.json  (SINH TỰ ĐỘNG – đừng sửa tay; sửa file trong *.d/)

Kiểm: trùng key thành phần → lỗi; trùng khóa chuỗi khác nội dung → lỗi; khóa "$x" được tham chiếu mà thiếu ở vi/en → cảnh báo.
Chạy: .venv/bin/python -I scripts/merge_catalog.py   (an toàn chạy nhiều lần; demo.py và site đọc kết quả)
"""
import glob, json, os, re, sys

from cutkit import app as _app  # noqa: E402

CAT = os.path.join(_app.ROOT, "catalog")


def load(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def main():
    cdir, tdir = os.path.join(CAT, "components.d"), os.path.join(CAT, "demo-text.d")
    base = load(os.path.join(cdir, "00-core.json"))
    comps, seen, not_demoed = [], {}, []
    def add_nd(v):
        # notDemoed: danh sách {key, why}; chấp nhận cả dạng {key: why}
        if isinstance(v, dict):
            v = [{"key": k, "why": w} for k, w in v.items()]
        for n in v or []:
            if n.get("key") not in {x["key"] for x in not_demoed}:
                not_demoed.append(n)
    for p in sorted(glob.glob(os.path.join(cdir, "*.json"))):
        d = load(p)
        for c in d.get("components", []):
            k = c["key"]
            if k in seen:
                sys.exit(f"✗ Trùng key thành phần «{k}»: {seen[k]} và {os.path.basename(p)}")
            seen[k] = os.path.basename(p)
            c.setdefault("origin", d.get("source", "core"))
            comps.append(c)
        add_nd(d.get("notDemoed"))
    out = {k: v for k, v in base.items() if k not in ("components", "notDemoed")}
    out["_generated"] = "SINH bởi scripts/merge_catalog.py từ catalog/components.d/*.json – đừng sửa tay"
    out["components"] = comps
    out["notDemoed"] = not_demoed

    text = load(os.path.join(tdir, "00-core.json"))
    for p in sorted(glob.glob(os.path.join(tdir, "*.json"))):
        if p.endswith("00-core.json"):
            continue
        d = load(p)
        for lang in ("vi", "en"):
            for k, v in (d.get(lang) or {}).items():
                old = text.setdefault(lang, {}).get(k)
                if old is not None and old != v:
                    sys.exit(f"✗ Khóa chuỗi «{k}» ({lang}) khác nội dung giữa các file – đổi tên khóa trong {os.path.basename(p)}")
                text[lang][k] = v
    text["_generated"] = "SINH bởi scripts/merge_catalog.py từ catalog/demo-text.d/*.json – đừng sửa tay"

    refs = set(re.findall(r'"\$([A-Za-z0-9_.\-]+)"', json.dumps(comps, ensure_ascii=False)))
    for lang in ("vi", "en"):
        miss = sorted(r for r in refs if r not in text.get(lang, {}))
        if miss:
            print(f"! Thiếu chuỗi {lang}: {', '.join(miss[:20])}{' …' if len(miss) > 20 else ''}")

    for name, data in (("components.json", out), ("demo-text.json", text)):
        tmp = os.path.join(CAT, name + ".tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(tmp, os.path.join(CAT, name))
    print(f"✓ {len(comps)} thành phần từ {len(glob.glob(os.path.join(cdir, '*.json')))} file; chuỗi vi={len(text.get('vi', {}))} en={len(text.get('en', {}))}")


if __name__ == "__main__":
    main()
