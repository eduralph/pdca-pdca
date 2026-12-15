"""The publisher's confinement code is a module of its own (issue #1195, #505 §1).

The publisher leaf's no-remote copy, its environment scrub and its git-version refusal are
the trust boundary of publish (#931/#932). They lived inside ``leaves.py``, so they could
not be reviewed or imported without the whole leaf module, and ``sweep.py`` imported all of
``leaves`` to reach three of them. They now live in ``pdca_harness.publisher_confine``,
which ``leaves`` imports from, and which loads neither ``leaves`` nor ``publish``.

This asserts the move itself, not a sample of it: every one of the 18 names is DEFINED in
the new module and in NO top-level statement of ``leaves.py`` (so no second copy can
survive), each ``leaves.<name>`` is the very object the new module defines, and a fresh
interpreter that imports the new module has neither ``leaves`` nor ``publish`` loaded.

The module under test is loaded inside each test (``importlib``), never at the top of this
file, so without the move every test fails an assertion rather than the file failing to
import.
"""

from __future__ import annotations

import ast
import importlib
import importlib.util
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

MODULE = "pdca_harness.publisher_confine"

#: Every top-level name of the cluster: the 17 defined at leaves.py:11147-11621 on the
#: base, plus ``_primary_checkout`` (leaves.py:1627 on the base), which moved with it.
CLUSTER = (
    "_PUBLISHER_DROP_NAMES", "_PUBLISHER_DROP_PREFIXES", "_PUBLISHER_MIN_GIT",
    "_GIT_VERSION_LINE", "_CMD_PATHEXT", "PUBLISH_COPY_INFIX", "PUBLISH_COPY_MARKER",
    "_publisher_drop_keys", "_publisher_scrub_env", "_writable", "_unlink_writable",
    "_rmtree_writable", "_remove_publisher_copy", "_discard_publisher_copy",
    "_publisher_copy", "_publisher_gits", "_publisher_git_refusal",
    "_primary_checkout",
)


def _source(module: str) -> Path | None:
    """The source file of ``module``, found without importing it (only its package)."""
    spec = importlib.util.find_spec(module)
    return Path(spec.origin) if spec is not None and spec.origin else None


def _top_level_definitions(tree: ast.Module) -> set[str]:
    """Names a module's top-level statements DEFINE: a def/class or an assignment target.
    An import binds a name too, but defines nothing, so it is not counted."""
    names: set[str] = set()
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.add(node.name)
        elif isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            for target in targets:
                names |= {n.id for n in ast.walk(target) if isinstance(n, ast.Name)}
    return names


def _imported_modules(nodes: list[ast.stmt] | ast.Module) -> set[str]:
    """Every module name ``nodes`` import, relative or absolute: for ``from . import x``
    that is ``x`` itself, for ``from .m import x`` it is ``m``, for ``import a.b`` ``a.b``."""
    out: set[str] = set()
    walk = nodes if isinstance(nodes, list) else [nodes]
    for root in walk:
        for node in ast.walk(root):
            if isinstance(node, ast.Import):
                out |= {alias.name for alias in node.names}
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    out.add(node.module)
                else:
                    out |= {alias.name for alias in node.names}
    return out


class PublisherConfineBoundary(unittest.TestCase):
    def _module_source(self) -> Path:
        path = _source(MODULE)
        self.assertIsNotNone(path, f"{MODULE} does not exist")
        assert path is not None
        return path

    def test_the_module_defines_every_name_of_the_cluster(self) -> None:
        tree = ast.parse(self._module_source().read_text(encoding="utf-8"))
        missing = [name for name in CLUSTER if name not in _top_level_definitions(tree)]
        self.assertEqual(missing, [], f"{MODULE} does not define these")

    def test_leaves_defines_none_of_them_and_imports_them_from_the_module(self) -> None:
        self._module_source()
        leaves_src = _source("pdca_harness.leaves")
        assert leaves_src is not None
        tree = ast.parse(leaves_src.read_text(encoding="utf-8"))
        defined = sorted(set(CLUSTER) & _top_level_definitions(tree))
        self.assertEqual(defined, [], "leaves.py still defines these (a second copy)")
        imported = {alias.name for node in tree.body if isinstance(node, ast.ImportFrom)
                    and node.level == 1 and node.module == "publisher_confine"
                    for alias in node.names}
        self.assertEqual(sorted(set(CLUSTER) - imported), [],
                         "leaves.py does not import these from publisher_confine")

    def test_each_leaves_name_is_the_modules_own_object(self) -> None:
        self._module_source()
        confine = importlib.import_module(MODULE)
        leaves = importlib.import_module("pdca_harness.leaves")
        for name in CLUSTER:
            with self.subTest(name=name):
                self.assertIs(getattr(leaves, name), getattr(confine, name))
        # sweep.py reads these three through `leaves` (sweep.py:110,120,133,334).
        sweep = importlib.import_module("pdca_harness.sweep")
        self.assertIs(sweep.leaves.PUBLISH_COPY_INFIX, confine.PUBLISH_COPY_INFIX)
        self.assertIs(sweep.leaves.PUBLISH_COPY_MARKER, confine.PUBLISH_COPY_MARKER)
        self.assertIs(sweep.leaves._remove_publisher_copy, confine._remove_publisher_copy)

    def test_its_source_never_imports_leaves_and_publish_only_lazily(self) -> None:
        tree = ast.parse(self._module_source().read_text(encoding="utf-8"))
        everywhere = {m.rsplit(".", 1)[-1] for m in _imported_modules(tree)}
        self.assertNotIn("leaves", everywhere, "publisher_confine imports leaves")
        at_load = [node for node in tree.body
                   if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef,
                                            ast.ClassDef))]
        loaded = {m.rsplit(".", 1)[-1] for m in _imported_modules(at_load)}
        self.assertNotIn("publish", loaded, "publisher_confine imports publish at load")

    def test_a_fresh_import_loads_neither_leaves_nor_publish(self) -> None:
        self._module_source()
        package = importlib.util.find_spec("pdca_harness")
        assert package is not None and package.submodule_search_locations
        parent = str(Path(list(package.submodule_search_locations)[0]).parent)
        probe = ("import importlib, json, sys; importlib.import_module(sys.argv[1]); "
                 "print(json.dumps(sorted(m for m in ('pdca_harness.leaves', "
                 "'pdca_harness.publish') if m in sys.modules)))")
        env = {**os.environ, "PYTHONPATH": parent}
        ran = subprocess.run([sys.executable, "-c", probe, MODULE], cwd=parent, env=env,
                             capture_output=True, text=True, timeout=120)
        self.assertEqual(ran.returncode, 0, ran.stderr)
        self.assertEqual(json.loads(ran.stdout.strip().splitlines()[-1]), [])


if __name__ == "__main__":
    unittest.main()
