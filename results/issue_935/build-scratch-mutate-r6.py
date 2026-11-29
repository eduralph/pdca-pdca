"""Round-6 mutation checks for #935: apply one mutation to leaves.py in place.

Usage: python3 build-scratch-mutate-r6.py <leaves.py> <M1..M9>
Each mutation removes one piece of the round-6 fix; the caller runs the tests and restores
leaves.py from build-scratch-leaves-round6.py afterwards.
"""
import sys
from pathlib import Path

_STOP = "            or seen and _holds(physical, [*seen, *kept.homes])):"
MUTATIONS = {
    # M1 (item 1): a variable's value is not expanded — only the value as written.
    "M1": ("        (Path(value), Path(os.path.expanduser(os.path.expandvars(value))))))",
           "        (Path(value), Path(value))))"),
    # M2 (item 2): `_reaches` without the root special case.
    "M2": ('    rule, parts = written.rstrip("/").split("/"), path.rstrip("/").split("/")',
           '    rule, parts = written.split("/"), path.split("/")'),
    # M3 (item 2): `_physical_twin` without the root special case.
    "M3": ('    return "/".join([_rule_path(head).rstrip("/"), *rule[cut:]]) or "/"',
           '    return "/".join([_rule_path(head), *rule[cut:]])'),
    # M4 (item 2): `_linked_out` denies a link to `/` or to a directory holding a home.
    "M4": ('            if spelling == "/" or _holds(spelling, homes):',
           "            if False:"),
    # M5 (item 2): the walk stops only at a link back to a directory it is inside (round 5).
    "M5": (_STOP, "            or physical in seen):"),
    # M6 (item 2): the walk stops at a link back or above, but not at a home.
    "M6": (_STOP, "            or seen and _holds(physical, [*seen])):"),
    # M7 (item 2): the stop applies to a path named outright too, not only inside a walk.
    "M7": (_STOP, "            or _holds(physical, [*seen, *kept.homes])):"),
    # M8 (item 3): the Check seed catches only OSError again.
    "M8": ("    except Exception as exc:  # noqa: BLE001 — deliberately broad: any failure is a "
           "failed seed\n        # Building the deny walks",
           "    except OSError as exc:\n        # Building the deny walks"),
    # M9 (item 3): the plan seed catches only OSError again.
    "M9": ("    except Exception as exc:  # noqa: BLE001 — deliberately broad: any failure is a "
           "failed seed\n        print(f\"leaves: could not seed the plan-review sandbox",
           "    except OSError as exc:\n        print(f\"leaves: could not seed the plan-review "
           "sandbox"),
}

path, name = Path(sys.argv[1]), sys.argv[2]
old, new = MUTATIONS[name]
text = path.read_text(encoding="utf-8")
if text.count(old) != 1:
    sys.exit(f"{name}: expected exactly one match, found {text.count(old)}")
path.write_text(text.replace(old, new), encoding="utf-8")
print(f"{name}: applied")
