"""Moved to engine/cutkit/legacy/learn_ref.py (plan § 3.2) – run it as `cutkit step learn_ref …`.

Thin compatibility shim: `import learn_ref` (Studio's ui.py, tests) and `python scripts/learn_ref.py …` keep working.
"""
import os
import sys

_ENGINE = os.path.join(os.environ.get("CUTKIT_APP") or os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "engine")
if _ENGINE not in sys.path:
    sys.path.insert(0, _ENGINE)

if __name__ == "__main__":
    from cutkit.app import run_step
    sys.exit(run_step("learn_ref", sys.argv[1:]))

from cutkit.legacy import learn_ref as _m  # noqa: E402

globals().update({k: v for k, v in vars(_m).items() if not k.startswith("__")})   # loaded by file path (spec_from_file_location)
sys.modules[__name__] = _m                                                         # loaded by `import`: the real module itself
