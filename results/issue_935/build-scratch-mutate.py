"""Round-5 mutation checks for #935: apply one mutation to leaves.py in place.

Usage: python3 build-scratch-mutate.py <leaves.py> <M1|M2|M3|M4>
Each mutation removes one piece of the round-5 fix; the caller runs the tests and restores
leaves.py from build-scratch-leaves-round5.py afterwards.
"""
import sys
from pathlib import Path

MUTATIONS = {
    # M1: no physical (resolved) config-dir check — only the lexical one and `seen`.
    "M1": ("    if path in kept.configs or physical in kept.configs or physical in seen:",
           "    if path in kept.configs or physical in seen:"),
    # M2: no `seen` — a link back to a directory being opened up is walked again.
    "M2": ("    if path in kept.configs or physical in kept.configs or physical in seen:",
           "    if path in kept.configs or physical in kept.configs:"),
    # M3: `_reaches` counts Python code points, not UTF-16 units.
    "M3": ("        for r, p in ((_utf16(r), _utf16(p)) for r, p in zip(rule, parts)))",
           "        for r, p in zip(rule, parts))"),
    # M4: `_rule_name` writes one `?` per code point.
    "M4": ('    return _NAME_UNSAFE.sub(lambda unsafe: "?" * len(_utf16(unsafe.group())), name)',
           '    return _NAME_UNSAFE.sub("?", name)'),
}

path, name = Path(sys.argv[1]), sys.argv[2]
old, new = MUTATIONS[name]
text = path.read_text(encoding="utf-8")
if text.count(old) != 1:
    sys.exit(f"{name}: expected exactly one match, found {text.count(old)}")
path.write_text(text.replace(old, new), encoding="utf-8")
print(f"{name}: applied")
