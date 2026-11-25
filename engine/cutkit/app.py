"""Where Cutkit lives and how one step starts another (plan § 3.2–3.3; the M2 Nuitka test asked for both).

ROOT – the app folder (looks/, templates/, data/, node_modules/ …) – comes from the CUTKIT_APP variable. Only when
that is unset does it fall back: a compiled build uses the folder of its binary, a source checkout the folder above
engine/. This is the single place that looks at a file location; every other module reads `app.ROOT`.

Child steps never run as `python scripts/x.py`: `step_cmd("render", plan)` gives the argv for
`cutkit step render <plan>` – the compiled binary itself, or the kit's Python on this source tree.
"""
import os
import sys

COMPILED = "__compiled__" in globals()          # set by Nuitka in every compiled module


def _root():
    env = os.environ.get("CUTKIT_APP")
    if env:
        return os.path.abspath(os.path.expanduser(env))
    if COMPILED:                                # bundle layout: <app>/runtime/cutkit (Nuitka folder) + <app>/bin/cutkit
        d = os.path.dirname(os.path.abspath(sys.executable))
        return os.path.dirname(d) if os.path.basename(d) == "runtime" else d
    return os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # source tree: <app>/engine/cutkit/app.py


ROOT = _root()
os.environ["CUTKIT_APP"] = ROOT                 # children (steps, jobs, node helpers) see the same app
ENGINE = os.path.join(ROOT, "engine")
SCRIPTS = os.path.join(ROOT, "scripts")         # compatibility shims only (Studio's ui.py, old docs, tests)

# step name → module. A step is what used to be scripts/<name>.py; `cutkit step <name> …` runs its main().
STEPS = {
    "core": ["dvcommon", "versions", "project", "brand", "buildplan", "demo_assets"],
    "kb": ["kbcore", "search"],
    "pipeline": ["ingest", "cut", "still_fx", "voice", "words", "captions", "beats", "music", "contrast", "talk", "render",
                 "preview"],
    "styles": ["look", "lookpath", "filmplan", "film_check", "lookhf_build"],
    "checks": ["validate", "qa", "review", "script_check"],
    # retired or rebuilt by the plan (§ 2.2–2.3); kept runnable until their replacement lands
    "legacy": ["brainstorm", "director", "choices_apply", "industries", "demo", "merge_catalog", "build_data", "hero_compare",
               "learn_ref", "critic"],
}
MODULE = {name: f"cutkit.{pkg}.{name}" for pkg, names in STEPS.items() for name in names}


def python():
    for p in (os.path.join(ROOT, ".venv", "bin", "python"), os.path.join(ROOT, ".venv", "Scripts", "python.exe")):
        if os.path.exists(p):
            return p
    return sys.executable


BOOT = "import sys; sys.path.insert(0, sys.argv.pop(1)); from cutkit.cli import main; sys.exit(main(sys.argv[1:]))"


def cutkit_cmd(*args):
    """argv for `cutkit <args>` – the same program whether compiled or from source."""
    args = [str(a) for a in args]
    if os.environ.get("CUTKIT_BIN"):
        return [os.environ["CUTKIT_BIN"], *args]
    if COMPILED:
        return [sys.executable, *args]          # the compiled binary itself (absolute, unlike argv[0])
    return [python(), "-I", "-c", BOOT, ENGINE, *args]


def step_cmd(name, *args):
    if name not in MODULE:
        raise KeyError(f"no Cutkit step {name!r}")
    return cutkit_cmd("step", name, *args)


def run_step(name, argv):
    """Body of `cutkit step <name> …`: import the step and run its entry point with argv as if it were the script."""
    import importlib
    if name not in MODULE:
        print(f"LỖI: không có bước «{name}». Có: {', '.join(sorted(MODULE))}", file=sys.stderr)
        return 2
    mod = importlib.import_module(MODULE[name])
    entry = getattr(mod, "cli", None) or getattr(mod, "main", None)
    if entry is None:
        print(f"LỖI: bước «{name}» là thư viện, không chạy riêng được.", file=sys.stderr)
        return 2
    old = sys.argv
    sys.argv = [f"{name}.py", *argv]
    try:
        rc = entry()
    finally:
        sys.argv = old
    return rc if isinstance(rc, int) else 0
