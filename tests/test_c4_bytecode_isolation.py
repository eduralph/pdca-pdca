"""The instance C4 gate's legs never share compiled bytecode (pdca-pdca#100).

`engine/scripts/run-verify.sh` runs the bundle test twice in one worktree: green with the
patch applied, then red with the production hunks reverted. Python reuses a `.pyc` whose
source matches on size and mtime, so a same-size revert (`a - b` -> `a + b`) written within
the second the patched file was could make the red leg import the FIXED code and report a
false "C4 FAIL — still green without the fix".

The timing race is not reproducible on demand, so this plants the same outcome
deterministically: an unchecked-hash `.pyc` of the fixed module in the worktree's
`__pycache__` — bytecode Python would use without looking at the source. A gate whose legs
read the tree's bytecode imports the fix on the red leg; a gate that gives each leg its own
empty cache (`PYTHONPYCACHEPREFIX`) does not.

Runs the real gate script on a throwaway git repo; no network, no model.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

_GATE = Path(__file__).resolve().parents[1] / "engine" / "scripts" / "run-verify.sh"

_BASE = "def f(a, b):\n    return a + b\n"
_FIXED = "def f(a, b):\n    return a - b\n"  # same size: the revert keeps the file length
# Before importing `mod`, the fixture's test pins mod.py's mtime to one fixed value on
# BOTH legs. With the same size too, the two sources are indistinguishable to Python's
# timestamp-checked .pyc: a gate whose legs shared one cache would have the red leg reuse
# the green leg's bytecode of the FIX and report a false "C4 FAIL — still green". So this
# deterministically checks the legs' caches are SEPARATE, not just apart from the tree's.
_TEST = ("import os\nimport unittest\n\n"
         "os.utime(os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir, "
         "'mod.py'), (1_000_000_000, 1_000_000_000))\n"
         "from mod import f  # noqa: E402\n\n\nclass T(unittest.TestCase):\n"
         "    def test_f(self):\n        self.assertEqual(f(3, 1), 2)\n")


def _git(cwd: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True,
                          text=True).stdout


@unittest.skipUnless(shutil.which("git") and shutil.which("bash"), "needs git and bash")
class C4BytecodeIsolation(unittest.TestCase):
    def setUp(self) -> None:
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        self.wt, self.bundle, self.cwd = tmp / "wt", tmp / "bundle", tmp / "cwd"
        for d in (self.wt, self.bundle, self.cwd):
            d.mkdir()
        _git(self.wt, "init", "-q")
        (self.wt / "mod.py").write_text(_BASE)
        _git(self.wt, "add", "mod.py")
        _git(self.wt, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "base")
        # The tree as the driver leaves it for the gates: base + patch applied.
        (self.wt / "mod.py").write_text(_FIXED)
        (self.wt / "tests").mkdir()
        (self.wt / "tests" / "test_mod.py").write_text(_TEST)
        _git(self.wt, "add", "-A")
        (self.bundle / "patch.diff").write_text(_git(self.wt, "diff", "--cached"))

    def _gate(self, **extra_env: str) -> subprocess.CompletedProcess:
        # The gate runs `python3` from PATH when the cwd has no .venv: put this
        # interpreter's directory first so the bytecode tag below is the one it reads.
        env = {**os.environ, "PDCA_BUNDLE": str(self.bundle), "PDCA_WORKTREE": str(self.wt),
               "PATH": f"{Path(sys.executable).parent}{os.pathsep}{os.environ['PATH']}"}
        env.pop("PYTHONPYCACHEPREFIX", None)
        env.pop("PYTHONDONTWRITEBYTECODE", None)
        env.update(extra_env)
        return subprocess.run(["bash", str(_GATE)], cwd=self.cwd, env=env,
                              capture_output=True, text=True, timeout=120)

    def test_a_planted_pyc_of_the_fix_does_not_turn_the_red_leg_green(self) -> None:
        planted = subprocess.run(
            [sys.executable, "-c",
             "import importlib.util, py_compile, sys; "
             "py_compile.compile('mod.py', importlib.util.cache_from_source('mod.py'), "
             "invalidation_mode=py_compile.PycInvalidationMode.UNCHECKED_HASH); "
             "print(importlib.util.cache_from_source('mod.py'))"],
            cwd=self.wt, check=True, capture_output=True, text=True).stdout.strip()
        self.assertTrue((self.wt / planted).is_file())
        run = self._gate()
        self.assertIn("C4 PASS", run.stdout, run.stdout + run.stderr)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        # …and the gate restored the patch for the gates after it.
        self.assertEqual((self.wt / "mod.py").read_text(), _FIXED)

    def test_the_legs_leave_no_bytecode_in_the_worktree(self) -> None:
        run = self._gate()
        self.assertIn("C4 PASS", run.stdout, run.stdout + run.stderr)
        self.assertEqual(sorted(p.relative_to(self.wt).as_posix()
                                for p in self.wt.rglob("__pycache__")), [])

    def test_the_two_legs_do_not_share_one_cache(self) -> None:
        # Same size and (pinned) mtime on both legs: only separate caches keep the red leg
        # from importing the green leg's compiled fix.
        run = self._gate()
        self.assertNotIn("still green WITHOUT the fix", run.stdout, run.stdout + run.stderr)
        self.assertIn("C4 PASS", run.stdout, run.stdout + run.stderr)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)

    def test_no_cache_means_no_leg_runs_and_no_verdict(self) -> None:
        # mktemp -d cannot allocate under a missing TMPDIR. The gate must not fall back to
        # the worktree's __pycache__ and judge on it: UNVERIFIABLE (77), and no test ran.
        missing = self.cwd / "no-such-tmpdir"
        run = self._gate(TMPDIR=str(missing))
        self.assertEqual(run.returncode, 77, run.stdout + run.stderr)
        self.assertIn("PDCA-UNVERIFIABLE", run.stdout, run.stdout + run.stderr)
        self.assertIn("bytecode cache", run.stdout, run.stdout + run.stderr)
        self.assertNotIn("PDCA-EVIDENCE", run.stdout, run.stdout + run.stderr)
        self.assertNotRegex(run.stdout + run.stderr, r"(?m)^Ran \d+ tests?")
        self.assertEqual((self.wt / "mod.py").read_text(), _FIXED)
        self.assertFalse(missing.exists())


if __name__ == "__main__":
    unittest.main()
