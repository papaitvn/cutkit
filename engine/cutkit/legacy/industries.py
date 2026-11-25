"""industries – industry presets (catalog/industries.json) resolved against the knowledge base.

A recipe = video type (data/video-types.csv) + template (+ mode) + story structure + hooks + components.
Fields a recipe leaves out fall back to its video-types.csv row.

Usage:
  .venv/bin/python -I scripts/industries.py --list                 # industries + recipe ids
  .venv/bin/python -I scripts/industries.py real-estate            # recipes for one industry (Markdown)
  .venv/bin/python -I scripts/industries.py real-estate --format short --json
  .venv/bin/python -I scripts/industries.py --all --json           # everything (used by the docs site)

Then pass the chosen recipe's template/mode to brainstorm.py (STO-01) – presets never skip storyboard review.
"""
import argparse, csv, json, os, sys

from cutkit import app as _app  # noqa: E402

ROOT = _app.ROOT


def rows(name):
    p = os.path.join(ROOT, "data", name)
    if not os.path.exists(p):
        return {}
    with open(p, encoding="utf-8") as f:
        return {r["id"]: r for r in csv.DictReader(f)}


def split(v):
    return [x.strip() for x in (v or "").split(";") if x.strip()]


def resolve():
    with open(os.path.join(ROOT, "catalog", "industries.json"), encoding="utf-8") as f:
        src = json.load(f)
    vt, hooks, stories = rows("video-types.csv"), rows("hooks.csv"), rows("story-structures.csv")
    named = lambda table, i: {"id": i, "en": table.get(i, {}).get("name", i), "vi": table.get(i, {}).get("name_vi", i)}
    by_type = {}
    for h in hooks.values():
        by_type.setdefault(h.get("type", ""), h["id"])

    def hook_list(ids):
        # video-types.csv lists hook *types*; map each to the first concrete hook of that type
        out, seen = [], set()
        for i in ids:
            i = i if i in hooks else by_type.get(i, i)
            if i not in seen:
                seen.add(i)
                out.append(named(hooks, i))
        return out[:3]

    out = []
    for ind in src["industries"]:
        recs = []
        for r in ind["recipes"]:
            t = vt.get(r["type"])
            if not t:
                sys.exit(f"✗ {ind['id']}: video type «{r['type']}» not in data/video-types.csv")
            aspect = t["aspect"].split()[0]
            recs.append({
                "id": f"{ind['id']}/{r['type']}",
                "type": r["type"],
                "name": {"en": t["name"], "vi": t["name_vi"]},
                "goal": t.get("goal", ""),
                "format": "long" if aspect.startswith("16:9") else "short",
                "aspect": aspect,
                "duration_s": t["duration_s"],
                "template": r.get("template") or t["template"],
                # a recipe that picks its own template also picks its own mode (or none)
                "mode": r.get("mode") if "template" in r else (r.get("mode") or t.get("mode") or None),
                "style": r.get("style", ""),          # VIS-08: look from data/styles.csv (brainstorm.py applies it as plan.look)
                "brand": r.get("brand", ""),          # sample brand for this industry (brands/_demo-<industry>)
                # SCR-01: how the video talks (data/script-styles.csv) – recipe first, else the video type's default
                "script_style": r.get("script_style") or (split(t.get("script_style", "")) or [""])[0],
                "story": named(stories, r.get("story") or t["story_structure"]),
                "hooks": hook_list(r.get("hooks") or split(t["hook_types"])),
                "components": r["components"],
                "voice": t.get("voice", ""),
                "preview": r.get("preview", {}),
            })
        out.append({"id": ind["id"], "name": ind["name"], "blurb": ind["blurb"], "recipes": recs})
    return out


def main():
    ap = argparse.ArgumentParser(description="Industry presets: which template/story/hooks/components per industry")
    ap.add_argument("industry", nargs="?", help="industry id (see --list)")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--format", choices=["short", "long"])
    ap.add_argument("--lang", choices=["en", "vi"], default="vi")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    data = resolve()
    if a.format:
        for ind in data:
            ind["recipes"] = [r for r in ind["recipes"] if r["format"] == a.format]
    if a.list:
        for ind in data:
            print(f"{ind['id']:<15} {ind['name'][a.lang]:<34} " + ", ".join(r["type"] for r in ind["recipes"]))
        return
    if not a.all:
        if not a.industry:
            ap.error("give an industry id, --list or --all")
        data = [i for i in data if i["id"] == a.industry]
        if not data:
            sys.exit(f"✗ unknown industry «{a.industry}» – see --list")
    if a.json:
        print(json.dumps(data if a.all else data[0], ensure_ascii=False, indent=1))
        return
    L = a.lang
    for ind in data:
        print(f"# {ind['name'][L]} ({ind['id']})\n\n{ind['blurb'][L]}\n")
        for r in ind["recipes"]:
            tpl = r["template"] + (f" · {r['mode']}" if r["mode"] else "")
            if r.get("style"):
                tpl += f" · style {r['style']}" + (f" · brand {r['brand']}" if r.get("brand") else "")
            print(f"## {r['name'][L]}  `{r['type']}`")
            print(f"- {r['aspect']} · {r['duration_s']} s · {tpl}")
            print(f"- story: {r['story'][L]} (`{r['story']['id']}`)")
            if r.get("script_style"):
                print(f"- script style: `{r['script_style']}`")
            print(f"- hooks: " + "; ".join(f"{h[L]} (`{h['id']}`)" for h in r["hooks"]))
            print(f"- components: " + ", ".join(f"`{c}`" for c in r["components"]) + "\n")


if __name__ == "__main__":
    main()
