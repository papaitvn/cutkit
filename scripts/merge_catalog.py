"""Moved to engine/cutkit/legacy/merge_catalog.py (plan § 3.2) – run it as `cutkit step merge_catalog …`.

Thin compatibility shim: `import merge_catalog` (Studio's ui.py, tests) and `python scripts/merge_catalog.py …` keep working.
"""
import os
import sys

_ENGINE = os.path.join(os.environ.get("CUTKIT_APP") or os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "engine")
if _ENGINE not in sys.path:
    sys.path.insert(0, _ENGINE)

if __name__ == "__main__":
    from cutkit.app import run_step
    sys.exit(run_step("merge_catalog", sys.argv[1:]))

from cutkit.legacy import merge_catalog as _m  # noqa: E402

globals().update({k: v for k, v in vars(_m).items() if not k.startswith("__")})   # loaded by file path (spec_from_file_location)
sys.modules[__name__] = _m                                                         # loaded by `import`: the real module itself
