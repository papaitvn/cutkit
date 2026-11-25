"""Shared helpers for the knowledge-base tests: a temp data dir = tests/fixtures/data + a small components.csv."""
import csv
import io
import json
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SCRIPTS = os.path.join(ROOT, "scripts")
FIX = os.path.join(HERE, "fixtures")
PY = sys.executable
sys.path.insert(0, SCRIPTS)

import build_data  # noqa: E402


def make_data_dir(skip=()):
    """Copy fixture CSVs (minus `skip` file names) and add a components.csv built from the real catalogs."""
    d = tempfile.mkdtemp(prefix="cutkit-kb-")
    for f in os.listdir(os.path.join(FIX, "data")):
        if f.endswith(".csv") and f not in skip:
            shutil.copy(os.path.join(FIX, "data", f), d)
    if "components.csv" not in skip:
        with open(os.path.join(ROOT, "catalog", "components.json"), encoding="utf-8") as f:
            rows = build_data.comp_rows(json.load(f))
        ext_path = os.path.join(ROOT, "catalog", "ext", "catalog.json")
        if os.path.exists(ext_path):
            with open(ext_path, encoding="utf-8") as f:
                ext = json.load(f)
            items = [i for i in ext.get("items", []) if i.get("fit") == "high"][:40]
            rows += build_data.ext_rows({"items": items, "sources": ext.get("sources", {})})
        buf = io.StringIO()
        w = csv.DictWriter(buf, fieldnames=build_data.COLUMNS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
        with open(os.path.join(d, "components.csv"), "w", encoding="utf-8") as f:
            f.write(buf.getvalue())
    return d


def make_work(clips=None):
    """Temp work dir with ingest/clips.json (fixture clips unless `clips` given)."""
    w = os.path.join(tempfile.mkdtemp(prefix="cutkit-work-"), "fx-site")
    os.makedirs(os.path.join(w, "ingest"))
    src = os.path.join(FIX, "work", "fx-site", "ingest", "clips.json")
    with open(src, encoding="utf-8") as f:
        data = json.load(f)
    if clips is not None:
        data["clips"] = [c for c in data["clips"] if c["id"] in clips]
    with open(os.path.join(w, "ingest", "clips.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)
    return w
