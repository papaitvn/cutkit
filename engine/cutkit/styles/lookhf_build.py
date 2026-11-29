"""look-hf/build – dựng phim theo PHONG CÁCH (looks/<id>/) từ bảng phim `film.json` do trợ lý viết.

Phim không phải «ảnh nền + thẻ chữ đặt lên»: phim là một chuỗi CẢNH, mỗi cảnh phủ kín khung dọc và tự
bố cục cả khung (ảnh trong khung vòm, trang tạp chí, ghép hai ảnh, chữ lớn chiếm khung, hình vẽ…). Phong cách (theo ngành)
quyết màu, phông, chất liệu, cách chuyển động, chuyển cảnh và kiểu phụ đề; trợ lý chọn cảnh cho từng câu, hoặc tự viết
cảnh riêng bằng bộ dụng cụ looks/_kit (scene: "custom").

plan.json: template "look-hf", engine "hyperframes", slug, format, duration, audio (voice / music), words, "film": "film.json"
film.json: xem looks/README.md

Chạy: render.py <video>/plan.json (tự gọi build) · hoặc .venv/bin/python -I templates/look-hf/build.py <plan.json> [--out dir]
"""
import hashlib
import html
import json
import os
import re
import shutil
import subprocess
import sys
import unicodedata

from cutkit.core import dvcommon as C  # noqa: E402

ROOT = C.ROOT
HERE = os.path.join(ROOT, "templates", "look-hf")         # the template folder (this module moved into the engine)

from cutkit.styles import lookpath as LP  # noqa: E402

KIT = LP.KIT
# GSAP: the copy inside the HyperFrames npm package on this machine (plan § 7) – renders never fetch it from a CDN.
GSAP_CDN = "https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"
GSAP_LOCAL = os.path.join(ROOT, "node_modules", "hyperframes", "dist", "vendor", "npm", "gsap@3.15.0", "dist", "gsap.min.js")
STILL = (".jpg", ".jpeg", ".png", ".webp")
CAP_Y = {"low": 1196, "mid": 900, "high": 300}
SLOT_RE = re.compile(r'<div\b([^>]*\bclass="[^"]*\bck-photo\b[^"]*"[^>]*\bdata-slot="(\d+)"[^>]*)>\s*</div>')
VARS_RE = re.compile(r"data-composition-variables='(.*?)'", re.S)


def hf_dir_for(plan, work):
    slug = plan.get("slug") or os.path.basename(work)
    return os.path.join(work, "hf" if slug == os.path.basename(os.path.normpath(work)) else f"hf-{slug}")


def load_look(look_id, variant=None):
    lid, v2 = LP.split_id(look_id)
    variant = variant or v2
    if not LP.look_dir(lid):
        C.die(LP.missing_note(lid))
    look = LP.load(lid, variant)
    if look is None:
        C.die(LP.variant_note(lid, variant))
    return look


def norm(s):
    s = unicodedata.normalize("NFC", str(s)).lower().replace("*", "")
    return re.sub(r"[^\w]+", "", s, flags=re.UNICODE)


def match_phrases(phrases, words):
    """Cụm phụ đề ↔ mốc từng chữ, theo THỨ TỰ (không theo chữ – chữ lặp không lấy nhầm giờ). Cụm không khớp bị bỏ + cảnh báo."""
    out, warn, i = [], [], 0
    wn = [norm(w.get("w") or w.get("text") or "") for w in words]
    for ph in phrases:
        text = ph["text"] if isinstance(ph, dict) else str(ph)
        toks = [norm(t) for t in text.split() if norm(t)]
        if not toks:
            continue
        def run(j):
            """số chữ của cụm khớp liên tiếp từ vị trí j, và vị trí sau chữ cuối"""
            k, n = j, 0
            while k < len(wn) and n < len(toks) and (wn[k] == toks[n] or not wn[k]):
                n += 1 if wn[k] else 0
                k += 1
            return n, k
        j, best = i, (0, i)
        while j < len(wn):                               # vị trí đầu tiên (từ i) mà CẢ cụm khớp – chữ đầu trùng ở chỗ khác không tính
            if wn[j] == toks[0]:
                n, k = run(j)
                best = max(best, (n, k))
                if n == len(toks):
                    break
            j += 1
        if j >= len(wn):
            warn.append(f"phụ đề «{text}» chỉ khớp {best[0]}/{len(toks)} chữ liên tiếp với lời đọc – bỏ")
            continue
        n, k = run(j)
        ws = [w for w in words[j:k] if norm(w.get("w") or w.get("text") or "")]
        t = text if "*" in text or not (isinstance(ph, dict) and ph.get("key")) else f"*{text}*"
        out.append({"t": t, "s": round(float(ws[0]["s"]), 3), "e": round(float(ws[-1]["e"]), 3),
                    "w": [[round(float(w["s"]), 3), round(float(w["e"]), 3)] for w in ws]})
        i = k
    LEAD = 0.066                                         # captions.html hiện cụm sớm ~2 khung (CAP-02)
    for g in out:
        g["e"] = round(max(g["e"], g["s"] + 0.5), 3)
    for a, b in zip(out, out[1:]):                       # giữ cụm tới sát cụm sau khi khoảng hở ngắn (không nhấp nháy)…
        if 0 <= b["s"] - a["e"] < 0.45:
            a["e"] = b["s"]
        a["e"] = round(max(a["s"] + 0.1, min(a["e"], b["s"] - LEAD - 0.004)), 3)   # …nhưng luôn tắt trước khi cụm sau hiện: không bao giờ hai cụm cùng lúc
    return out, warn


class Builder:
    def __init__(self, plan, work, out):
        self.plan, self.work, self.out = plan, work, out
        f = plan.get("format") or {}
        self.W, self.H, self.fps = int(f.get("w", 1080)), int(f.get("h", 1920)), int(round(f.get("fps", 30)))
        if self.W > self.H:
            C.die("look-hf chỉ dựng khung dọc 1080x1920 (video ngang dùng mẫu brand-film-wide)")
        self.dur = float(plan["duration"])
        fp = plan.get("film") or "film.json"
        fp = fp if os.path.isabs(fp) else os.path.join(work, fp)
        if not os.path.exists(fp):
            C.die(f"look-hf: chưa có bảng phim {fp} – trợ lý viết film.json (xem looks/README.md)")
        self.film = C.load_json(fp)
        self.look = load_look(self.film.get("look") or plan.get("lookId"), self.film.get("variant") or plan.get("lookVariant"))
        self.meta = LP.scene_meta(self.look)
        self.warn, self.hosts, self.audio_tags, self.audio_lanes, self.assets = [], [], [], [], {}
        fxp = os.path.join(KIT, "fx.json")
        self.fx = C.load_json(fxp) if os.path.exists(fxp) else {"text": [], "transition": []}
        self.kit_pre = {x["id"]: float(x.get("pre", 0.5)) for x in self.fx.get("transition", [])}

    # ---------- tệp ----------
    def clean(self):
        if os.path.isdir(self.out):
            for name in os.listdir(self.out):
                if name in (".hyperframes", "renders"):
                    continue
                p = os.path.join(self.out, name)
                shutil.rmtree(p) if os.path.isdir(p) and not os.path.islink(p) else os.remove(p)
        for d in ("compositions", "kit", "look", "assets/media", "assets/fonts", "assets/audio", "assets/brand"):
            os.makedirs(os.path.join(self.out, d), exist_ok=True)
        C.save_json(os.path.join(self.out, "hyperframes.json"), {
            "$schema": "https://hyperframes.heygen.com/schema/hyperframes.json",
            "paths": {"blocks": "compositions", "components": "compositions/components", "assets": "assets"},
            "media": {"autoProxy": True}})
        C.save_json(os.path.join(self.out, "meta.json"), {"id": self.plan.get("slug", "cutkit"), "name": self.plan.get("slug", "cutkit")})
        for f in ("kit.css", "kit.js"):
            shutil.copy2(os.path.join(KIT, f), os.path.join(self.out, "kit", f))
        if os.path.exists(GSAP_LOCAL):          # + its licence header stays inside the file (GSAP standard licence)
            shutil.copy2(GSAP_LOCAL, os.path.join(self.out, "kit", "gsap.min.js"))
        # thư viện hiệu ứng theo nhóm (looks/_kit/fx/*.js, *.css) – nạp sau kit.js, trước look.js, thứ tự cố định (LP.FX_ORDER)
        self.fx_js, self.fx_css = LP.fx_files(".js"), LP.fx_files(".css")
        if self.fx_js or self.fx_css:
            os.makedirs(os.path.join(self.out, "kit", "fx"), exist_ok=True)
        for f in self.fx_js + self.fx_css:
            shutil.copy2(os.path.join(LP.FX_DIR, f), os.path.join(self.out, "kit", "fx", f))
        ld = self.look["_dir"]
        if os.path.isdir(os.path.join(ld, "fonts")):
            shutil.copytree(os.path.join(ld, "fonts"), os.path.join(self.out, "assets", "fonts"), dirs_exist_ok=True,
                            ignore=shutil.ignore_patterns("*.md", "*.txt"))
        if os.path.isdir(os.path.join(ld, "img")):
            shutil.copytree(os.path.join(ld, "img"), os.path.join(self.out, "assets", "look"), dirs_exist_ok=True)
        css = open(os.path.join(ld, "look.css"), encoding="utf-8").read()
        css = css.replace('url("fonts/', 'url("../assets/fonts/').replace("url('fonts/", "url('../assets/fonts/")
        css = css.replace('url("img/', 'url("../assets/look/').replace("url('img/", "url('../assets/look/")
        vd = self.look.get("_vdir")
        if not vd:
            open(os.path.join(self.out, "look", "look.css"), "w", encoding="utf-8").write(css + self.brand_css())
        else:                                    # biến thể: look.css của bản gốc, rồi variant.css (chỉ ghi đè), thương hiệu khách sau cùng
            open(os.path.join(self.out, "look", "look.css"), "w", encoding="utf-8").write(css)
            if os.path.isdir(os.path.join(vd, "fonts")):
                shutil.copytree(os.path.join(vd, "fonts"), os.path.join(self.out, "assets", "fonts"), dirs_exist_ok=True,
                                ignore=shutil.ignore_patterns("*.md", "*.txt"))
            if os.path.isdir(os.path.join(vd, "img")):
                shutil.copytree(os.path.join(vd, "img"), os.path.join(self.out, "assets", "look-v"), dirs_exist_ok=True)
            vp = os.path.join(vd, "variant.css")
            vcss = open(vp, encoding="utf-8").read() if os.path.exists(vp) else ""
            vcss = vcss.replace('url("fonts/', 'url("../assets/fonts/').replace("url('fonts/", "url('../assets/fonts/")
            vcss = vcss.replace('url("img/', 'url("../assets/look-v/').replace("url('img/", "url('../assets/look-v/")
            vpal = "".join(f"  --ck-{k}: {v};\n" for k, v in (C.load_json(os.path.join(vd, "variant.json")).get("palette") or {}).items()
                           if re.fullmatch(r"#[0-9a-fA-F]{3,8}", str(v)) and re.fullmatch(r"[a-z0-9-]+", k))
            head = f"/* biến thể «{self.look.get('variant_name_vi')}» của «{self.look.get('_base_name_vi')}» */\n"
            if vpal:                             # bảng màu trong variant.json = token --ck-* (variant.css có thể ghi đè tiếp)
                head += ":root {\n" + vpal + "}\n"
            open(os.path.join(self.out, "look", "variant.css"), "w", encoding="utf-8").write(head + vcss + self.brand_css())
            if os.path.exists(os.path.join(vd, "variant.js")):     # chuyển động riêng của bộ áo – nạp SAU look.js, chỉ thêm / bọc hàm
                shutil.copy2(os.path.join(vd, "variant.js"), os.path.join(self.out, "look", "variant.js"))
        if os.path.exists(os.path.join(ld, "look.js")):
            shutil.copy2(os.path.join(ld, "look.js"), os.path.join(self.out, "look", "look.js"))

    def brand_css(self):
        """Thương hiệu khách chỉ đổi những gì phong cách cho phép: màu nhấn (film.palette hoặc brand.colors.primary khi
        film.brandAccent = true) và logo. Liên hệ / khẩu hiệu chỉ lấy từ brand.json (DAT-01)."""
        self.brandj, extra = {}, []
        bpath = C.brand_path(self.plan.get("brand", ""), self.work) if self.plan.get("brand") else None
        if bpath and os.path.exists(bpath) and not os.path.basename(os.path.dirname(bpath)).startswith("_demo"):
            # thương hiệu mẫu của kit (_demo*) là hư cấu: không lấy logo / liên hệ của nó vào phim (DAT-04)
            self.brandj = C.load_json(bpath)
            bdir = os.path.dirname(bpath)
            lp = self.brandj.get("logo")
            if lp and os.path.exists(os.path.join(bdir, lp)):
                ext = os.path.splitext(lp)[1].lower() or ".png"
                shutil.copy2(os.path.join(bdir, lp), os.path.join(self.out, "assets", "brand", "logo" + ext))
                self.logo = "assets/brand/logo" + ext
        pal = dict(self.film.get("palette") or {})
        if self.film.get("brandAccent") and (self.brandj.get("colors") or {}).get("primary"):
            pal.setdefault("accent", self.brandj["colors"]["primary"])
        for k, v in pal.items():
            if re.fullmatch(r"#[0-9a-fA-F]{3,8}", str(v)) and re.fullmatch(r"[a-z0-9-]+", k):
                extra.append(f"  --ck-{k}: {v};")
        return ("\n/* thương hiệu / bảng màu riêng của phim */\n:root {\n" + "\n".join(extra) + "\n}\n") if extra else ""

    def media_file(self, m, need):
        """Ảnh: thu về cạnh dài ≤ 2880 (đủ nét khi máy đẩy). Clip: cắt đúng đoạn dùng, bỏ tiếng. → đường dẫn trong dự án."""
        src = C.resolve(self.work, m["src"])
        if not os.path.exists(src):
            C.die(f"thiếu tệp {m['src']} (tìm ở {src})")
        ext = os.path.splitext(src)[1].lower()
        st = os.stat(src)
        if ext in STILL:
            key = hashlib.sha1(f"{src}|{st.st_mtime_ns}|{st.st_size}".encode()).hexdigest()[:10]
            name = f"{re.sub(r'[^a-z0-9]+', '-', os.path.splitext(os.path.basename(src))[0].lower()).strip('-')[:40]}-{key}.jpg"
            dst = os.path.join(self.out, "assets", "media", name)
            if not os.path.exists(dst):
                C.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", src, "-vf",
                       "scale='if(gt(iw,ih),min(2880,iw),-2)':'if(gt(iw,ih),-2,min(2880,ih))'", "-q:v", "2", dst])
            return f"assets/media/{name}", "img"
        t0 = float(m.get("from") or 0)
        have = C.media_duration(src)
        if have - t0 + 0.05 < need:
            self.warn.append(f"clip {m['src']} từ {t0:.2f}s chỉ còn {have - t0:.2f}s, cảnh cần {need:.2f}s – khung cuối sẽ đứng (FTG-01)")
        key = hashlib.sha1(f"{src}|{st.st_mtime_ns}|{t0:.3f}|{need:.3f}".encode()).hexdigest()[:10]
        name = f"{re.sub(r'[^a-z0-9]+', '-', os.path.splitext(os.path.basename(src))[0].lower()).strip('-')[:40]}-{key}.mp4"
        dst = os.path.join(self.out, "assets", "media", name)
        if not os.path.exists(dst):
            C.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{t0:.3f}", "-i", src, "-t", f"{need + 0.2:.3f}", "-an",
                   "-vf", "scale='if(gt(iw,ih),-2,min(1080,iw))':'if(gt(iw,ih),min(1920,ih),-2)',fps=30", "-c:v", "libx264", "-crf", "17",
                   "-preset", "fast", "-g", "15", "-pix_fmt", "yuv420p", "-movflags", "+faststart", dst])
        return f"assets/media/{name}", "video"

    # ---------- cảnh ----------
    def scene_src(self, sc):
        name = sc.get("scene")
        if name == "custom":
            p = C.resolve(self.work, sc.get("src") or "")
            if not os.path.exists(p):
                C.die(f"cảnh riêng {sc.get('src')} không có (đặt trong thư mục video, vd scenes/ten.html)")
            return p, {"id": "custom", "cap": sc.get("cap", "low"), "capTone": sc.get("capTone", "light")}
        p = LP.scene_file(self.look, name)
        if not p:
            C.die(f"phong cách «{self.look['id']}» không có cảnh «{name}» – đang có: {', '.join(sorted(self.meta))}")
        return p, self.meta.get(name, {"id": name})

    def scenes(self):
        scs = sorted(self.film.get("scenes") or [], key=lambda s: float(s["start"]))
        if not scs:
            C.die("film.json chưa có cảnh nào (scenes)")
        tr = self.look.get("transitions") or {}
        kinds = tr.get("kinds") or {}
        self.spans = []
        for k, sc in enumerate(scs):
            st, d = float(sc["start"]), float(sc["dur"])
            tpl, meta = self.scene_src(sc)
            kind = sc.get("in") or ("cut" if k == 0 else tr.get("default", "cut"))
            pre = 0.0 if kind == "cut" or k == 0 else float(sc.get("pre", (kinds.get(kind) or {}).get("pre", self.kit_pre.get(kind, 0.5))))
            pre = min(pre, st, float(scs[k - 1]["dur"]) * 0.6) if k else 0.0
            hs, hd = st - pre, d + pre
            iid = f"s{k + 1:02d}-{re.sub(r'[^a-z0-9]+', '-', str(sc.get('scene', 'x')).lower())}"
            txt = open(tpl, encoding="utf-8").read().replace("{{ID}}", iid)
            media = list(sc.get("media") or [])
            used = set()
            seen = {}                                    # a slot drawn twice (photo + its copy in a strip / reflection) needs unique video ids

            def fill(mo, iid=iid, media=media, hd=hd, used=used, seen=seen):
                attrs, n = mo.group(1), int(mo.group(2))
                seen[n] = seen.get(n, 0) + 1
                vid = f"{iid}-v{n}" if seen[n] == 1 else f"{iid}-v{n}-{seen[n]}"
                if n >= len(media):
                    C.die(f"cảnh {iid}: cần ít nhất {n + 1} ảnh / clip (media), mới có {len(media)}")
                m = media[n] if isinstance(media[n], dict) else {"src": media[n]}
                used.add(n)
                rel, typ = self.media_file(m, hd)
                fx, fy = (m.get("focus") or [50, 50])[:2]
                a = f' data-fx="{float(fx):g}" data-fy="{float(fy):g}" data-move="{html.escape(str(m.get("move") or "in"))}" data-amt="{float(m.get("amt", 1)):g}"'
                if typ == "img":
                    inner = f'<div class="ck-cam"><img class="ck-img" alt="" src="{rel}" /></div>'
                else:
                    inner = (f'<div class="ck-cam"><video id="{vid}" class="ck-vid clip" data-start="0" data-duration="{round(hd, 3)}" '
                             f'data-track-index="0" muted playsinline src="{rel}"></video></div>')
                return f"<div{attrs}{a} data-layout-allow-overflow>{inner}</div>"
            txt = SLOT_RE.sub(fill, txt)
            if len(media) > len(used):
                self.warn.append(f"cảnh {iid}: có {len(media)} ảnh nhưng cảnh «{sc.get('scene')}» chỉ dùng {len(used)}")
            vars_ = dict(sc.get("vars") or {})
            mv = VARS_RE.search(txt)
            declared = {}
            if mv:
                try:
                    declared = {v["id"]: v for v in json.loads(mv.group(1))}
                except ValueError:
                    C.die(f"cảnh {tpl}: data-composition-variables không phải JSON")
                for key in list(vars_):
                    if key not in declared:
                        self.warn.append(f"cảnh {iid}: biến «{key}» không có trong cảnh «{sc.get('scene')}» (có: {', '.join(sorted(declared))})")
                fxd, auto = self.fx_request(sc)
                fx_text = str(fxd.get("text") or "")
                tok, twhy = LP.text_support(self.look, sc.get("scene"), txt) if fx_text else (True, "")
                if fx_text and not tok:                  # mặc định của biến thể: im lặng bỏ qua; yêu cầu thật: báo
                    if "text" not in auto:
                        self.warn.append(f"cảnh {iid}: bỏ qua hiệu ứng chữ «{fx_text}» – {twhy}")
                    fx_text = ""
                if fx_text:                              # hiệu ứng chữ theo yêu cầu (looks/_kit/fx.json) – CK.scene áp sau khi cảnh dựng xong
                    declared.setdefault("fxText", {"id": "fxText", "type": "string", "label": "Hiệu ứng chữ (thư viện)", "default": ""})
                    vars_["fxText"] = fx_text
                    alt = LP.fx_alt(fxd.get("alt")) if fx_text in LP.FX_NEEDS_ALT else ""
                    if alt:                              # cuon-tu / go-sua: từ thay thế "fx": {"alt": "a|b"} → biến fxAlt (CK.fxVar đọc)
                        declared.setdefault("fxAlt", {"id": "fxAlt", "type": "string", "label": "Từ thay thế (hiệu ứng chữ)", "default": ""})
                        vars_["fxAlt"] = alt
                fx_acc = str(fxd.get("accent") or "")
                if fx_acc:                               # dấu nhấn trên từ *nhấn* (fx.json › accent) – cảnh tự vẽ dấu riêng thì cảnh thắng
                    ok, why = LP.accent_support(self.look, sc.get("scene"), txt if sc.get("scene") == "custom" else None)
                    if not ok:
                        if "accent" not in auto:
                            self.warn.append(f"cảnh {iid}: bỏ qua dấu nhấn «{fx_acc}» – {why}")
                    else:
                        declared.setdefault("fxAccent", {"id": "fxAccent", "type": "string", "label": "Dấu nhấn (thư viện)", "default": ""})
                        declared.setdefault("fxWords", {"id": "fxWords", "type": "string", "label": "Mốc lời đọc trong cảnh", "default": ""})
                        declared.setdefault("fxEnergy", {"id": "fxEnergy", "type": "string", "label": "Năng lượng phong cách", "default": ""})
                        vars_["fxAccent"] = fx_acc
                        vars_["fxEnergy"] = str(int(self.look.get("energy", 2)))   # năng lượng 1 vẽ chậm hơn, 3 dứt khoát hơn
                        ws = [f"{str(w.get('w') or w.get('text') or '').replace(';', ' ').replace('@', ' ').strip()}@{float(w['s']) - hs:.3f}"
                              for w in (self.plan.get("words") or []) if "s" in w and hs - 0.05 <= float(w["s"]) <= hs + hd]
                        vars_["fxWords"] = ";".join(x for x in ws if not x.startswith("@"))
                for kind_, var_, label_, check_ in (("photo", "fxPhoto", "Hiệu ứng ảnh (thư viện)", lambda i: LP.photo_support(self.look, sc.get("scene"), txt if sc.get("scene") == "custom" else None)),
                                                    ("land", "fxLand", "Hiệu ứng đặt xuống (thư viện)", lambda i: LP.land_support(self.look, sc.get("scene"), i, txt if sc.get("scene") == "custom" else None))):
                    fid, fopts = LP.fx_req(fxd.get(kind_))
                    if not fid:
                        continue                         # ảnh vào / đặt xuống theo tên (fx.json › photo, land) – cảnh tự diễn hoạt ảnh thì cảnh thắng
                    if fid not in {x["id"] for x in self.fx.get(kind_, [])}:
                        self.warn.append(f"cảnh {iid}: không có hiệu ứng {kind_} «{fid}» trong thư viện (look.py fx) – bỏ qua")
                        continue
                    ok, why = check_(fid)
                    if not ok:
                        if kind_ not in auto:            # mặc định của biến thể chỉ đi lên cảnh nhận được – không báo
                            self.warn.append(f"cảnh {iid}: bỏ qua hiệu ứng {kind_} «{fid}» – {why}")
                        continue
                    declared.setdefault(var_, {"id": var_, "type": "string", "label": label_, "default": ""})
                    vars_[var_] = fid
                    if fopts:
                        declared.setdefault(var_ + "Opts", {"id": var_ + "Opts", "type": "string", "label": label_ + " – tuỳ chọn", "default": ""})
                        vars_[var_ + "Opts"] = json.dumps(fopts, ensure_ascii=False)
                for key, val in vars_.items():           # giá trị thật làm mặc định → mở riêng cảnh trong Studio vẫn thấy đúng chữ
                    if key in declared:
                        declared[key]["default"] = val
                js = json.dumps(list(declared.values()), ensure_ascii=False).replace("'", "’")
                txt = txt[:mv.start(1)] + js + txt[mv.end(1):]
            if getattr(self, "logo", None) and "logo" in declared:
                vars_.setdefault("logo", self.logo)
            vars_.update({"dur": round(hd, 3), "pre": round(pre, 3), "in": kind})
            open(os.path.join(self.out, "compositions", f"{iid}.html"), "w", encoding="utf-8").write(txt)
            val = html.escape(json.dumps(vars_, ensure_ascii=False), quote=False).replace("'", "&#39;")
            self.hosts.append(f'<div id="{iid}" data-composition-id="{iid}" data-composition-src="compositions/{iid}.html" '
                              f'data-start="{round(hs, 3)}" data-duration="{round(hd, 3)}" data-track-index="{1 + k % 2}" '
                              f'data-track-kind="graphics" style="z-index: {10 + k}" data-variable-values=\'{val}\'></div>')
            cap = sc.get("cap", meta.get("cap", "low"))
            self.spans.append({"s": st, "e": st + d, "cap": cap, "tone": sc.get("capTone", meta.get("capTone", "light")), "id": iid, "pre": pre})
        end = max(s["e"] for s in self.spans)
        if abs(end - self.dur) > 0.06:
            self.warn.append(f"cảnh cuối kết thúc ở {end:.2f}s, phim dài {self.dur:.2f}s")

    def fx_request(self, sc):
        """→ (hiệu ứng của cảnh, {loại lấy từ mặc định của biến thể}). Cảnh ghi loại nào (kể cả "") thì cảnh thắng;
        film.json "fxDefaults": false tắt mặc định của biến thể cho cả phim."""
        fxd = dict(sc.get("fx") or {})
        auto = set()
        if self.film.get("fxDefaults") is not False and sc.get("scene") != "custom":
            for k, val in (self.look.get("fx_defaults") or {}).items():
                if k in ("text", "accent", "photo", "land", "alt") and k not in fxd and val:
                    fxd[k] = val
                    auto.add(k)
        return fxd, auto

    # ---------- phụ đề ----------
    def captions(self):
        cap = self.film.get("captions")
        if cap is False or cap is None:
            return
        phrases = cap.get("phrases") or []
        groups, warn = match_phrases(phrases, self.plan.get("words") or [])
        self.warn += warn
        style = self.look.get("captions") or {}
        data = []
        for g in groups:
            mid = (g["s"] + g["e"]) / 2
            sp = next((x for x in self.spans if x["s"] <= mid < x["e"]), self.spans[-1])
            if sp["cap"] in ("off", False):
                continue
            g["y"] = int(sp["cap"]) if isinstance(sp["cap"], (int, float)) else CAP_Y.get(sp["cap"], CAP_Y["low"])
            g["tone"] = sp["tone"]
            # cụm vắt qua chỗ đổi cảnh: màu chữ đi theo cảnh đang ở trên màn hình (đổi ở giữa đoạn chuyển cảnh) – chữ trắng
            # không nằm trên nền giấy sáng của cảnh kế, và ngược lại
            i = self.spans.index(sp)
            prv = self.spans[i - 1] if i > 0 else None
            nxt = self.spans[i + 1] if i + 1 < len(self.spans) else None
            # cảnh kế tắt phụ đề: cụm phải tắt trước khi cảnh kế bắt đầu vào (lời đọc thường kéo đuôi qua khoảng lặng)
            if nxt and nxt["cap"] in ("off", False) and g["e"] > nxt["s"] - nxt["pre"]:
                g["e"] = round(max(g["s"] + 0.3, nxt["s"] - nxt["pre"]), 3)
            if prv and prv["cap"] in ("off", False) and g["s"] < sp["s"]:
                g["s"] = round(min(g["e"] - 0.3, sp["s"]), 3)
            if prv and prv["tone"] != sp["tone"] and g["s"] < sp["s"] - sp["pre"] / 2 - 0.04:
                g["tone"], g["t2"], g["tone2"] = prv["tone"], round(sp["s"] - sp["pre"] / 2, 3), sp["tone"]
            elif nxt and nxt["tone"] != sp["tone"] and g["e"] > nxt["s"] - nxt["pre"] / 2 + 0.04:
                g["t2"], g["tone2"] = round(nxt["s"] - nxt["pre"] / 2, 3), nxt["tone"]
            data.append(g)
        if not data:
            return
        shutil.copy2(os.path.join(KIT, "captions.html"), os.path.join(self.out, "compositions", "captions.html"))
        end = min(self.dur, max(g["e"] for g in data) + 0.4)
        vars_ = {"cg": json.dumps(data, ensure_ascii=False), "mode": cap.get("mode") or style.get("mode", "phrase"),
                 "anim": cap.get("anim") or style.get("anim", "none"), "dur": round(end, 3)}
        val = html.escape(json.dumps(vars_, ensure_ascii=False), quote=False).replace("'", "&#39;")
        self.hosts.append(f'<div id="captions" data-composition-id="captions" data-composition-src="compositions/captions.html" data-start="0" '
                          f'data-duration="{round(end, 3)}" data-track-index="5" data-track-kind="captions" style="z-index: 900" '
                          f"data-variable-values='{val}'></div>")

    # ---------- tiếng ----------
    def audio(self, aid, rel, start, vol):
        src = C.resolve(self.work, rel)
        if not os.path.exists(src):
            C.die(f"thiếu tệp tiếng {rel}")
        name = f"{aid}{os.path.splitext(src)[1].lower()}"
        dst = os.path.join(self.out, "assets", "audio", name)
        if os.path.abspath(src) != os.path.abspath(dst):
            shutil.copy2(src, dst)
        d = round(min(C.media_duration(src), self.dur - start), 3)
        if d <= 0:
            return
        lane = next((i for i, e in enumerate(self.audio_lanes) if e <= start + 1e-3), None)
        if lane is None:
            self.audio_lanes.append(0)
            lane = len(self.audio_lanes) - 1
        self.audio_lanes[lane] = start + d
        self.audio_tags.append(f'<audio id="{aid}" class="clip" src="assets/audio/{name}" data-start="{round(start, 3)}" data-duration="{d}" '
                               f'data-track-index="{40 + lane}" data-volume="{vol}"></audio>')

    def clip_voice(self):
        """film.json › voice: tiếng GỐC của clip (người nói trước camera) – từng đoạn {src, from, start, dur, volume} được cắt ra
        thành tệp tiếng riêng và đặt đúng giây trên phim; hình của clip trong cảnh luôn tắt tiếng (J / L cut tự do)."""
        for k, v in enumerate(self.film.get("voice") or []):
            src = C.resolve(self.work, v["src"])
            if not os.path.exists(src):
                C.die(f"film.json › voice: thiếu tệp {v['src']}")
            t0, d = float(v.get("from", 0)), float(v["dur"])
            st = os.stat(src)
            key = hashlib.sha1(f"{src}|{st.st_mtime_ns}|{t0:.3f}|{d:.3f}".encode()).hexdigest()[:10]
            dst = os.path.join(self.out, "assets", "audio", f"clipvoice-{k + 1}-{key}.m4a")
            if not os.path.exists(dst):
                C.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{t0:.3f}", "-i", src, "-t", f"{d:.3f}", "-vn",
                       "-af", f"afade=t=in:st=0:d=0.02,afade=t=out:st={max(0, d - 0.03):.3f}:d=0.03", "-c:a", "aac", "-b:a", "192k", dst])
            self.audio(f"cv{k + 1}", dst, float(v.get("start", 0)), v.get("volume", 1.0))

    def audios(self):
        self.clip_voice()
        au = self.plan.get("audio") or {}
        for k, v in enumerate(au.get("voice") or []):
            self.audio(f"vo{k + 1}", v["src"], float(v.get("start", 0)), v.get("volume", 1.0))
        for k, v in enumerate(list(au.get("sfx") or []) + list(self.film.get("sfx") or [])):
            self.audio(f"sfx{k + 1}", v["src"], float(v.get("start", 0)), v.get("volume", 0.5))

    def index(self):
        body = "\n".join("      " + h for h in self.hosts + self.audio_tags)
        lookjs = '\n    <script src="look/look.js"></script>' if os.path.exists(os.path.join(self.out, "look", "look.js")) else ""
        if os.path.exists(os.path.join(self.out, "look", "variant.js")):
            lookjs += '\n    <script src="look/variant.js"></script>'
        fxjs = "".join(f'\n    <script src="kit/fx/{f}"></script>' for f in getattr(self, "fx_js", []))
        fxcss = "".join(f'\n    <link rel="stylesheet" href="kit/fx/{f}" />' for f in getattr(self, "fx_css", []))
        b = self.brandj or {}
        gsap = "kit/gsap.min.js" if os.path.exists(os.path.join(self.out, "kit", "gsap.min.js")) else GSAP_CDN
        vcss = os.path.exists(os.path.join(self.out, "look", "variant.css"))
        variantcss = '\n    <link rel="stylesheet" href="look/variant.css" />' if vcss else ""
        variantattr = f' data-ck-variant="{html.escape(str(self.look["variant"]))}"' if self.look.get("variant") else ""
        brand = {"name": b.get("name") or "", "logo": getattr(self, "logo", None) or "", "contact": b.get("contact") or {}, "cta": b.get("cta") or ""}
        page = f"""<!doctype html>
<!-- Sinh tự động bởi cutkit/templates/look-hf/build.py từ «{html.escape(self.plan.get('slug', ''))}» (phong cách {self.look['id']}) – sửa film.json rồi build lại. -->
<html lang="{(self.plan.get('locale') or 'vi')[:2]}" data-resolution="portrait" data-ck-look="{self.look['id']}"{variantattr}>
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width={self.W}, height={self.H}" />
    <script src="{gsap}"></script>
    <link rel="stylesheet" href="kit/kit.css" />{fxcss}
    <link rel="stylesheet" href="look/look.css" />{variantcss}
    <script>window.CK_BRAND = {json.dumps(brand, ensure_ascii=False)};</script>
    <script src="kit/kit.js"></script>{fxjs}{lookjs}
    <style>
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{ margin: 0; width: {self.W}px; height: {self.H}px; overflow: hidden; background: #000; }}
      #root {{ position: relative; width: 100%; height: 100%; overflow: hidden; }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{self.dur}" data-width="{self.W}" data-height="{self.H}">
{body}
    </div>
    <script>
      const tl = gsap.timeline({{ paused: true }});
      window.__timelines["main"] = tl;
    </script>
  </body>
</html>
"""
        open(os.path.join(self.out, "index.html"), "w", encoding="utf-8").write(page)

    def run(self):
        self.clean()
        self.scenes()
        self.captions()
        self.audios()
        self.index()
        return self.out, self.warn


def build(plan_path, out=None, style=None):
    plan, work = C.plan_paths(plan_path)
    b = Builder(plan, work, os.path.abspath(out) if out else hf_dir_for(plan, work))
    if not out and LP.is_unlocked(b.look["_dir"]):
        # Studio style from an encrypted pack: the page (scenes, look.css/js) is built in a private temp folder that goes
        # away with this process – the video folder keeps only the film. An older page of this video is moved there too.
        tmp = LP.private_dir("page")
        if os.path.isdir(b.out):
            shutil.move(b.out, os.path.join(tmp, "old-" + os.path.basename(b.out)))
        b.out = os.path.join(tmp, os.path.basename(b.out))
    return b.run()


def main():
    import argparse
    ap = argparse.ArgumentParser(description="Dựng phim theo phong cách (looks/) từ film.json")
    ap.add_argument("plan", help="plan.json")
    ap.add_argument("--out", help="thư mục ra (mặc định <video>/hf)")
    a = ap.parse_args()
    o, w = build(a.plan, a.out)
    for x in w:
        C.info(f"  CẢNH BÁO: {x}")
    C.info(f"xong: {os.path.join(o, 'index.html')}")


if __name__ == "__main__":
    main()
