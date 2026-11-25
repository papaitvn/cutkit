"""Extension points (plan § 3.2): the engine has no licence check and no `if edition` branch – an add-on registers itself.

An add-on is any installed package that declares an entry point in the group `cutkit.ext`; its function receives this
module and calls the `register_*` functions. The engine never names the add-on, so the Free source says nothing about it.

  register_edition(name, licence_state)   e.g. "studio", a function → {"state": "active"|"grace"|"missing", …}
  register_knowledge(provider)            provider.guide(step, facts) → text|None (Free: none – guides in the step answers)
  register_style_root(path)               an extra folder of styles (licensed packs)
  register_cli(name, help, handler)       an extra `cutkit <name>` command: handler(argv) → result dict
  register_mcp_tool(name, description, schema, handler)
  register_style_unlock(fn)               fn(style_dir) → a readable folder (sealed packs) | None (locked); fn.note(id) → text

Besides entry points, `CUTKIT_EXT_MODULES="pkg.mod:func,…"` names add-ons to load (a compiled bundle has no package
metadata, and its child steps inherit the variable).
"""
EDITION = {"name": "free", "licence": None}
KNOWLEDGE = []
STYLE_ROOTS = []
CLI = {}
MCP_TOOLS = []
UNLOCK = []
_loaded = False


def register_edition(name, licence_state=None):
    EDITION.update(name=name, licence=licence_state)


def register_knowledge(provider):
    KNOWLEDGE.append(provider)


def register_style_root(path):
    if path not in STYLE_ROOTS:
        STYLE_ROOTS.append(path)


def register_cli(name, help_, handler):
    CLI[name] = (help_, handler)


def register_mcp_tool(name, description, schema, handler):
    MCP_TOOLS.append((name, description, schema, handler))


def register_style_unlock(fn):
    UNLOCK.append(fn)


def unlock_style(style_dir):
    """A style folder whose scenes are sealed (an encrypted pack) → a folder that can be read, or None when locked."""
    load()
    for fn in UNLOCK:
        try:
            d = fn(style_dir)
        except Exception as e:  # noqa: BLE001
            import sys
            print(f"cutkit: không mở được phong cách {style_dir}: {e or type(e).__name__}", file=sys.stderr)
            d = None
        if d:
            return d
    return None


def locked_note(style_id):
    load()
    for fn in UNLOCK:
        note = getattr(fn, "note", None)
        if note:
            try:
                return note(style_id)
            except Exception:  # noqa: BLE001
                pass
    return None


def load():
    """Run every installed add-on once. A broken add-on never stops the Free engine."""
    global _loaded
    if _loaded:
        return
    _loaded = True
    import os
    if os.environ.get("CUTKIT_EXT") == "none":
        return
    import sys
    for spec in filter(None, (x.strip() for x in os.environ.get("CUTKIT_EXT_MODULES", "").split(","))):
        try:
            import importlib
            mod, _, fn = spec.partition(":")
            getattr(importlib.import_module(mod), fn or "register")(sys.modules[__name__])
        except Exception as e:  # noqa: BLE001
            print(f"cutkit: bỏ qua phần mở rộng {spec}: {e}", file=sys.stderr)
    try:
        from importlib.metadata import entry_points
        eps = entry_points(group="cutkit.ext")
    except Exception:  # noqa: BLE001
        return
    for ep in eps:
        try:
            ep.load()(sys.modules[__name__])
        except Exception as e:  # noqa: BLE001
            print(f"cutkit: bỏ qua phần mở rộng {ep.name}: {e}", file=sys.stderr)


def edition():
    load()
    return EDITION["name"]


def licence_state():
    load()
    f = EDITION.get("licence")
    try:
        return f() if f else None
    except Exception:  # noqa: BLE001
        return {"state": "unknown"}


def guide(step, facts):
    load()
    for p in KNOWLEDGE:
        try:
            g = p.guide(step, facts)
        except Exception:  # noqa: BLE001
            g = None
        if g:
            return g
    return None
