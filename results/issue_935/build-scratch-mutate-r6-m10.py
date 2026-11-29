"""Round-6 probe M10 for #935: the sign-off's wording read literally — a link target that is
`/` or holds a home OR A CONFIG DIR is left out. Applied to leaves.py in place.

Usage: python3 build-scratch-mutate-r6-m10.py <leaves.py>
Each of the three `_linked_out` call sites in `_deny_credentials` gets the config dirs beside
the homes. The caller runs the tests and restores leaves.py from build-scratch-leaves-round6.py.
"""
import sys
from pathlib import Path

CALLS = ("_linked_out(path, kept.homes)", "_linked_out(config, kept.homes)",
         "_linked_out(config / _CLAUDE_PROJECTS, kept.homes)")

path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
for call in CALLS:
    if text.count(call) != 1:
        sys.exit(f"M10: expected exactly one {call!r}, found {text.count(call)}")
    text = text.replace(call, call.replace("kept.homes)", "[*kept.homes, *kept.configs])"))
path.write_text(text, encoding="utf-8")
print("M10: applied")
