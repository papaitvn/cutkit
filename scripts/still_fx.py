"""Moved to engine/cutkit/pipeline/still_fx.py (plan § 3.2) – run it as `cutkit step still_fx …`.

Thin compatibility shim: `import still_fx` (Studio's ui.py, tests) and `python scripts/still_fx.py …` keep working.
"""
import os
import sys

_ENGINE = os.path.join(os.environ.get("CUTKIT_APP") or os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "engine")
if _ENGINE not in sys.path:
    sys.path.insert(0, _ENGINE)

if __name__ == "__main__":
    from cutkit.app import run_step
    sys.exit(run_step("still_fx", sys.argv[1:]))

from cutkit.pipeline import still_fx as _m  # noqa: E402

globals().update({k: v for k, v in vars(_m).items() if not k.startswith("__")})   # loaded by file path (spec_from_file_location)
sys.modules[__name__] = _m                                                         # loaded by `import`: the real module itself
