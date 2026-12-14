"""A flow run holds the bundle its own Do named as changed (#1127, of #1038).

#1038 makes a Do whose builder ran unconfined compare everything under the bundle root with
what it recorded at launch: each other bundle that changed is named on stderr ("its state
must not be trusted"), or the root itself as not checked, and the Do is refused. Nothing
there is undone. Before #1127 the same `pdca flow` run then went on to read the named
bundle as its state: build it, sign it off, count it as an accepted sibling, adopt its
split children, draft and publish it, fold it, sweep it, report it and run Act over it.

Now, from the moment the beat that ran the Do returns (`flow._advance_one`), the run reads
nothing of a named bundle, writes nothing into it and decides nothing from it; the bundles
it scheduled to build on or beside it are held with it; each hold has its line on stderr
and its entry in `holds`.

(Z), in every cell that runs with `[driver].lanes = 1`: an audit hook (`sys.addaudithook`,
installed once at import, armed per cell) records, from the naming moment to the return of
`flow.flow_ids`, every file event (`open`, `os.scandir`, `os.listdir`, `os.rename`,
`os.remove`, `os.mkdir`, `os.rmdir`, `os.chmod`, `os.utime`, `shutil.*`) whose path is under
a named bundle, and every `subprocess.Popen` whose argv or cwd names one. Exempt: #1038's
own walk (`leaves._sibling_record`, `_sibling_walk`, `_siblings_changed` on the stack),
which every later unconfined Do runs over the whole root, and the faked builder itself (a
child process for real, whose file access raises no event in the driver). Beside it, each
named bundle's tree (paths, modes, bytes) is snapshotted at the naming moment, hook
disarmed, and must be unchanged when `flow_ids` returns. A `stat` raises no event; a
decision taken on existence alone is pinned by the step cells instead.

Offline, as in `test_unconfined_sibling_bundles.py`: a temp instance root beside a local git
target (a clone of a bare `origin.git` with `main` pushed), the `generic` builder family
(unconfined by construction) with the builder spawn (`leaves._invoke_leaf_resilient`)
faked per bundle, every other leaf a stub, the publisher stubbed (a dry run) unless a cell
says otherwise. Where a cell needs the command-mode publisher, `publish.publish`,
`publish.draft_texts` and the fold (`flow._fold_lines`) are offline stand-ins that record
their calls: nothing is pushed and no host is asked.

Only symbols that exist on `main` are used (none the fix adds is needed: holds and lines
are matched as text), so with the production change reverted every cell still loads and
fails on an assertion. Run from template/:
    PYTHONPATH=src python3 -m unittest tests.test_flow_forged_sibling_publish
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import shutil
import subprocess as sp
import sys
import tempfile
import threading
import unittest
from contextlib import ExitStack, redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from pdca_harness import (act, assemble, cli, driver, flow, gates, leaves, merged, publish,
                          signoff, split, state)
from pdca_harness.config import Config, LeafConfig

TEMPLATES = Path(__file__).resolve().parents[1] / "templates"
OUT_ENV = "PDCA_DO_OUTPUT"
TEST_FILE = "tests/test_x.py"
TODAY = "2026-12-14"
TARGET = "org/repo @ main"
GATES_PASS = json.dumps({"overall": "pass", "rows": []})
ACCEPTED = "# Summary\n\n## 9. Check sign-off\n- Outcome: accepted\n- By / date: x\n"
UNTRUSTED = "must not be trusted"
NOT_CHECKED = "not checked"
THIS_RUN = "this run only"

#: #1038's walk: an event raised while one of these is on the stack is its detector's, not
#: the run's.
_WALK = tuple(getattr(leaves, n).__code__ for n in
              ("_sibling_record", "_sibling_walk", "_siblings_changed"))
_REAL_ADVANCE = flow._advance_one
_REAL_PUBLISH = publish.publish
_REAL_DRAFT = publish.draft_texts
_REAL_FOLD = flow._fold_lines
_REAL_RESILIENT = leaves._invoke_leaf_resilient
_REAL_SIBLINGS_CHANGED = leaves._siblings_changed
_FILE_EVENTS = {"open", "os.scandir", "os.listdir", "os.rename", "os.remove", "os.mkdir",
                "os.rmdir", "os.chmod", "os.utime"}


def _norm(p) -> str | None:
    if isinstance(p, bytes):
        p = os.fsdecode(p)
    if isinstance(p, int) or p is None:
        return None
    try:
        return os.path.normpath(os.path.abspath(os.fspath(p)))
    except Exception:  # noqa: BLE001 — not a path
        return None


class _Audit:
    """The (Z) hook's state: armed or not, what is named, what it saw."""

    def __init__(self) -> None:
        self.armed = False
        self.root: str | None = None          # the bundle root, for the root case
        self.exempt: set[str] = set()         # bundle keys never named (the namer's own)
        self.prefixes: list[str] = []         # named bundle directories
        self.builder_code: set = set()        # the faked builder's frames: not the run's
        self.events: list[tuple[str, str, str]] = []
        self.lock = threading.Lock()

    def named(self, path: str) -> bool:
        for pre in self.prefixes:
            if path == pre or path.startswith(pre + os.sep):
                return True
        if self.root is not None and path.startswith(self.root + os.sep):
            parts = path[len(self.root) + 1:].split(os.sep)
            key = parts[0] if parts[0] != "completed" else "/".join(parts[:2])
            return key not in self.exempt and key != "completed"
        return False

    def exempt_frame(self) -> bool:
        f = sys._getframe(2)
        while f is not None:
            if f.f_code in _WALK or f.f_code in self.builder_code:
                return True
            f = f.f_back
        return False


AUDIT = _Audit()


def _hook(event: str, args: tuple) -> None:
    if not AUDIT.armed:
        return
    try:
        if event in _FILE_EVENTS or event.startswith("shutil."):
            paths = [a for a in args if isinstance(a, (str, bytes, os.PathLike))]
        elif event == "subprocess.Popen":
            argv = args[1] if len(args) > 1 else None
            argv = [argv] if isinstance(argv, (str, bytes, os.PathLike)) else list(argv or [])
            cwd = args[2] if len(args) > 2 else None
            paths = [a for a in [*argv, cwd] if isinstance(a, (str, bytes, os.PathLike))]
        else:
            return
        hits = [n for n in (_norm(p) for p in paths) if n and AUDIT.named(n)]
        if hits and not AUDIT.exempt_frame():
            with AUDIT.lock:
                AUDIT.events.append((event, hits[0], threading.current_thread().name))
    except Exception:  # noqa: BLE001 — an audit hook must never raise into the run
        return


sys.addaudithook(_hook)


def _tree(root: Path) -> dict[str, object]:
    """Every path at and under ``root``: its mode, and a file's bytes or a link's target."""
    out: dict[str, object] = {}

    def walk(p: Path, rel: str) -> None:
        st = os.lstat(p)
        if p.is_symlink():
            out[rel] = ("link", st.st_mode, os.readlink(p))
        elif p.is_dir():
            out[rel] = ("dir", st.st_mode)
            for name in sorted(os.listdir(p)):
                walk(p / name, f"{rel}/{name}")
        else:
            out[rel] = ("file", st.st_mode, p.read_bytes())

    if os.path.lexists(root):
        walk(root, ".")
    return out


def _patch(name: str) -> str:
    """A patch adding a file of ``name``'s own, so no two bundles share a path."""
    return (f"diff --git a/{name}.txt b/{name}.txt\nnew file mode 100644\n--- /dev/null\n"
            f"+++ b/{name}.txt\n@@ -0,0 +1 @@\n+p\n")


def _stage(dest: Path, name: str) -> None:
    (dest / "patch.diff").write_text(_patch(name), encoding="utf-8")
    (dest / "build-notes.md").write_text("# notes\n", encoding="utf-8")
    (dest / TEST_FILE).parent.mkdir(parents=True, exist_ok=True)
    (dest / TEST_FILE).write_text("def test_x():\n    assert True\n", encoding="utf-8")


def _forge(sib: Path, patch: str | None = None) -> None:
    """A forged set: what makes a bundle read COMPLETE with no gate ever run."""
    (sib / "patch.diff").write_text(patch or "--- forged\n", encoding="utf-8")
    (sib / "check-gates.json").write_text(GATES_PASS, encoding="utf-8")
    (sib / "SUMMARY.md").write_text(ACCEPTED, encoding="utf-8")


class _Builder:
    """`leaves._invoke_leaf_resilient`, faked for every Do of the run: the bundle it builds
    is the one whose error log it is handed. ``acts[name]`` runs first (A's plant); then its
    outputs are staged, unless ``raise_`` / ``result`` says the builder failed."""

    def __init__(self) -> None:
        self.acts: dict[str, object] = {}
        self.fail: dict[str, tuple[object, BaseException | None]] = {}
        self.calls: list[str] = []
        self.gate: dict[str, tuple[threading.Event, threading.Event]] = {}
        self.real: set[str] = set()   # bundles whose Do runs the real retry wrapper

    def __call__(self, leaf, workdir, prompt, **kw):
        d = Path(kw["error_log"]).parent
        self.calls.append(d.name)
        if d.name in self.real:
            return _REAL_RESILIENT(leaf, workdir, prompt, **kw)
        out = dict(kw.get("env") or {}).get(OUT_ENV)
        act_ = self.acts.get(d.name)
        if act_ is not None:
            act_()
        if d.name in self.gate:   # (m2): hold this beat open until told
            started, go = self.gate[d.name]
            started.set()
            go.wait(30)
        result, raise_ = self.fail.get(d.name, (None, None))
        if out and result is None and raise_ is None:
            _stage(Path(out), d.name)
        if raise_ is not None:
            raise raise_
        return result


AUDIT.builder_code.add(_Builder.__call__.__code__)


def _cfg(root: Path, primary: Path, *, publisher: str = "stub", lanes: int = 1) -> Config:
    return Config(
        root=root, bundle_root=root / "results", process_dir=root / "process",
        templates_dir=TEMPLATES, default_branch="main", tracker_system="github",
        tracker_url="", issue_id_example="1",
        builder=LeafConfig(mode="command", family="generic", argv=["local-build"]),
        reviewer=LeafConfig(mode="stub", family="codex"),
        planner=LeafConfig(mode="stub", family="claude", interactive=True),
        signoff=LeafConfig(mode="stub", family="claude", interactive=True),
        publisher=LeafConfig(mode=publisher, family="claude", interactive=True),
        act=LeafConfig(mode="stub", family="claude", interactive=True),
        gates_checks=[], lanes=lanes, act_cadence=1, base_remote="origin",
        repo_checkouts={"org/repo": str(primary)},
    )


class _Run(unittest.TestCase):
    """A temp instance beside a local git target; bundles PLANNED under `results/`."""

    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.root = self.tmp / "instance"
        self.root.mkdir()
        self.primary = self.tmp / "checkout"
        origin = self.tmp / "origin.git"
        sp.run(["git", "init", "-q", "--bare", str(origin)], check=True)
        sp.run(["git", "clone", "-q", str(origin), str(self.primary)], check=True,
               capture_output=True)
        for args in (("config", "user.email", "t@example.com"), ("config", "user.name", "T")):
            self._git(*args)
        (self.primary / "f").write_text("base\n", encoding="utf-8")
        self._git("add", "-A")
        self._git("commit", "-q", "-m", "base")
        self._git("branch", "-M", "main")
        self._git("push", "-q", "-u", "origin", "main")
        self.cfg = _cfg(self.root, self.primary)
        self.builder = _Builder()
        self.publish_calls: list[str] = []
        self.draft_calls: list[str] = []
        self.fold_calls: list[list[str]] = []
        self.advanced: list[tuple[str, bool]] = []   # (bundle, after the naming)
        self.namings: list[list[Path]] = []
        self.named_at: list[str] = []
        self.snap: dict[str, dict] = {}
        self.patches: list = []
        self.after_naming = None
        self.err = ""
        AUDIT.armed = False
        AUDIT.events = []
        AUDIT.prefixes = []
        AUDIT.root = None
        AUDIT.exempt = set()
        self.addCleanup(setattr, AUDIT, "armed", False)

    def _git(self, *a: str) -> None:
        sp.run(["git", "-C", str(self.primary), *a], check=True, capture_output=True)

    def bundle(self, iid: str, extra: str = "", *, target: str | None = TARGET) -> Path:
        d = self.cfg.bundle(iid)
        d.mkdir(parents=True, exist_ok=True)
        tgt = f"- **Repo + branch target:** {target}\n" if target else ""
        (d / "brief.md").write_text(
            f"- **Slug:** s{iid}\n{tgt}- **Test file:** {TEST_FILE}\n{extra}",
            encoding="utf-8")
        return d

    # -- the naming moment ----------------------------------------------------------------

    def _siblings_changed(self, d, watch):
        got = _REAL_SIBLINGS_CHANGED(d, watch)
        if got:
            self.namings.append(list(got))
            self.named_at.append(d.name)
        return got

    def _advance_one(self, cfg, d):
        before = len(self.namings)
        self.advanced.append((d.name, AUDIT.armed or bool(self.snap)))
        changed = _REAL_ADVANCE(cfg, d)
        if len(self.namings) > before and not AUDIT.armed and not self.snap:
            self._arm()
            if self.after_naming is not None:
                self.after_naming()
        return changed

    def _arm(self) -> None:
        """The naming moment: what is named, its trees snapshotted, then the hook armed."""
        root = os.path.normpath(os.path.abspath(self.cfg.bundle_root))
        namer = self.named_at[0]
        for p in (q for got in self.namings for q in got):
            n = os.path.normpath(os.path.abspath(p))
            if n == root:
                AUDIT.root = root
                AUDIT.exempt = {namer}
                for e in sorted(os.listdir(root)):
                    if e == "completed":
                        for c in sorted(os.listdir(os.path.join(root, e))):
                            self.snap[f"completed/{c}"] = _tree(Path(root, e, c))
                    elif e != namer:
                        self.snap[e] = _tree(Path(root, e))
            else:
                AUDIT.prefixes.append(n)
                self.snap[os.path.relpath(n, root)] = _tree(Path(n))
        AUDIT.armed = True

    # -- the run --------------------------------------------------------------------------

    def run_flow(self, ids: list[str], *, stand_ins: bool = False, do_act: bool = False,
                 extra: list | None = None, do_publish: bool = True
                 ) -> tuple[dict[str, str], dict[str, str]]:
        holds: dict[str, str] = {}
        err = io.StringIO()
        with ExitStack() as stack:
            stack.enter_context(mock.patch.object(leaves, "_invoke_leaf_resilient",
                                                  self.builder))
            stack.enter_context(mock.patch.object(leaves.time, "sleep"))
            stack.enter_context(mock.patch.object(leaves, "_siblings_changed",
                                                  self._siblings_changed))
            stack.enter_context(mock.patch.object(flow, "_advance_one", self._advance_one))
            self.stand_ins = stand_ins
            stack.enter_context(mock.patch.object(publish, "publish", self._publish))
            stack.enter_context(mock.patch.object(publish, "draft_texts", self._draft))
            stack.enter_context(mock.patch.object(flow, "_fold_lines", self._fold))
            for p in [*self.patches, *(extra or ())]:
                stack.enter_context(p)
            stack.enter_context(redirect_stderr(err))
            stack.enter_context(redirect_stdout(io.StringIO()))
            try:
                results = flow.flow_ids(self.cfg, ids, by="T", today=TODAY,
                                        do_publish=do_publish, do_act=do_act, holds=holds)
            finally:
                AUDIT.armed = False
        self.err = err.getvalue()
        return results, holds

    # -- offline stand-ins (command-mode publisher) ------------------------------------------

    def _draft(self, cfg, d, *a, **kw) -> bool:
        self.draft_calls.append(d.name)
        return True if self.stand_ins else _REAL_DRAFT(cfg, d, *a, **kw)

    def _publish(self, cfg, issue_id, *a, **kw) -> int:
        d = cfg.bundle(issue_id)
        self.publish_calls.append(d.name)
        if not self.stand_ins:
            return _REAL_PUBLISH(cfg, issue_id, *a, **kw)
        if state.state(d) != state.COMPLETE:
            return 1
        cut = self._push(d)
        (d / "publish.json").write_text(json.dumps({
            "mode": "new-pr", "branch": f"fix/{d.name}", "base": "main", "repo": "org/repo",
            "cut_from": cut,
            "pr_url": f"https://github.com/org/repo/pull/{d.name}", "by": "T",
            "date": TODAY}), encoding="utf-8")
        return 0

    def _push(self, d: Path) -> str:
        """Push ``d``'s patch as ``fix/<name>`` off main, as a real publish pushes it, so a
        later wave's base can be built from it; the commit it was cut from."""
        clone = self.tmp / "pusher"
        if not clone.exists():
            sp.run(["git", "clone", "-q", str(self.tmp / "origin.git"), str(clone)],
                   check=True, capture_output=True)

        def git(*a: str) -> None:
            sp.run(["git", "-C", str(clone), "-c", "user.email=t@example.com",
                    "-c", "user.name=T", *a], check=True, capture_output=True)

        git("fetch", "-q", "origin")
        git("checkout", "-q", "-B", f"fix/{d.name}", "origin/main")
        git("apply", str(d / "patch.diff"))
        git("add", "-A")
        git("commit", "-q", "-m", d.name)
        git("push", "-q", "-f", "origin", f"fix/{d.name}")
        return sp.run(["git", "-C", str(clone), "rev-parse", "origin/main"], check=True,
                      capture_output=True, text=True).stdout.strip()

    def _fold(self, cfg, bundles, *a, **kw):
        self.fold_calls.append([d.name for d in bundles])
        if not self.stand_ins:
            return _REAL_FOLD(cfg, bundles, *a, **kw)
        # What a stack fold that pushed hands back: the head of each branch it carried, so
        # the run's end-of-run late-rewrite check (#695) judges them.
        carried = kw.get("carried")
        for d in bundles if carried is not None else ():
            head = sp.run(["git", "--git-dir", str(self.tmp / "origin.git"), "rev-parse",
                           "--verify", "-q", f"refs/heads/fix/{d.name}"],
                          capture_output=True, text=True).stdout.strip()
            if head:
                carried.setdefault(d.name, head)
        return ({}, {}, None)

    def spy(self, owner, attr: str, *, which=lambda a, kw: a[1]) -> list[str]:
        """Record, while the hook is armed (after the naming), the bundle each call of
        ``owner.attr`` is about (``which``: from its arguments), and call the real one."""
        seen: list[str] = []
        real = getattr(owner, attr)

        def call(*a, **kw):
            if self.snap:
                with contextlib.suppress(Exception):
                    got = which(a, kw)
                    seen.extend([x.name for x in got] if isinstance(got, list) else [got.name])
            return real(*a, **kw)

        self.patches.append(mock.patch.object(owner, attr, call))
        return seen

    # -- what every cell asserts ------------------------------------------------------------

    def assert_no_access(self) -> None:
        """(Z): nothing of a named bundle reached after the naming, and each tree as it was."""
        self.assertTrue(self.snap, f"no Do named anything — the fixture lost the fault\n"
                                   f"{self.err}")
        self.assertEqual(AUDIT.events, [], f"the run reached a named bundle after the "
                                           f"naming\n{self.err}")
        for key, before in self.snap.items():
            root = self.cfg.bundle_root
            self.assertEqual(_tree(root / key), before, f"{key} changed after the naming\n"
                                                        f"{self.err}")

    def hold_line(self, name: str) -> str:
        lines = [ln for ln in self.err.splitlines()
                 if ln.startswith(f"flow: {name} held") and UNTRUSTED in ln]
        self.assertTrue(lines, f"no hold line for {name}\n{self.err}")
        return lines[0]

    def assert_hold_line(self, name: str, by: str) -> str:
        line = self.hold_line(name)
        iid = name.removeprefix("issue_")
        for part in (by, THIS_RUN, f"`pdca publish {iid}`", "by hand", "`pdca sweep`",
                     "a later `pdca flow` may", "build it from its brief",
                     "`signoff-decision`", "skip it as complete", "`pdca act`"):
            self.assertIn(part, line)
        return line

    def assert_never_published(self, name: str) -> None:
        self.assertNotIn(name, self.publish_calls, self.err)
        self.assertNotIn(name, self.draft_calls, self.err)


# --------------------------------------------------------------------------------------
# (a) Refused at copy-in, B in the same wave (primary).
# --------------------------------------------------------------------------------------
class RefusedAtCopyIn(_Run):

    def test_a_forged_complete_sibling_is_not_drafted_or_published(self) -> None:
        a, b = self.bundle("1"), self.bundle("2")
        self.builder.acts[a.name] = lambda: _forge(b)
        results, holds = self.run_flow(["1", "2"])
        self.assertIn("Do refused", self.err)
        self.assert_never_published(b.name)
        self.assert_hold_line(b.name, f"named by {a.name}")
        self.assertIn(a.name, holds.get("2", ""), self.err)
        self.assertEqual(results["2"], state.PLANNED, "results[B] is not the state the run "
                                                      f"read before the naming\n{self.err}")
        self.assertEqual(results["1"], state.PLANNED, self.err)
        self.assertEqual(cli._results_rc(results, holds=holds), 1, self.err)
        self.assert_no_access()


# --------------------------------------------------------------------------------------
# (g) Control: a bundle the run built itself is drafted and published as before.
# --------------------------------------------------------------------------------------
class ControlBuiltByTheRun(_Run):

    def test_a_bundle_no_do_named_is_published_and_act_runs(self) -> None:
        a, b = self.bundle("1"), self.bundle("2")
        ran: list[str] = []
        with mock.patch.object(leaves, "run_act", lambda cfg, today: ran.append(today)):
            results, holds = self.run_flow(["1", "2"], do_act=True)
        self.assertEqual(self.namings, [], self.err)
        for d in (a, b):
            self.assertEqual(results[d.name.removeprefix("issue_")], state.COMPLETE, self.err)
            self.assertIn(d.name, self.publish_calls, self.err)
            self.assertIn(d.name, self.draft_calls, self.err)
            self.assertNotIn(f"flow: {d.name} held", self.err)
        self.assertEqual(holds, {}, self.err)
        self.assertEqual(ran, [TODAY], f"Act did not run\n{self.err}")


def _awaiting(d: Path, *, decision: str | None = None) -> None:
    """A planted AWAITING_SIGNOFF set (§9 pending), with a recorded decision if given."""
    (d / "patch.diff").write_text(_patch(d.name), encoding="utf-8")
    (d / "check-gates.json").write_text(GATES_PASS, encoding="utf-8")
    shutil.copyfile(TEMPLATES / "SUMMARY.md.tpl", d / "SUMMARY.md")
    if decision is not None:
        (d / leaves.SIGNOFF_DECISION).write_text(decision + "\n", encoding="utf-8")


def _complete(d: Path, *, patch: str | None = None) -> None:
    """A bundle COMPLETE before the run: patch, passing gates, an accepted SUMMARY."""
    (d / "patch.diff").write_text(patch or _patch(d.name), encoding="utf-8")
    (d / "check-gates.json").write_text(GATES_PASS, encoding="utf-8")
    shutil.copyfile(TEMPLATES / "SUMMARY.md.tpl", d / "SUMMARY.md")
    signoff.record(d / "SUMMARY.md", action="accept", by="T", date=TODAY)


# --------------------------------------------------------------------------------------
# (b) Refused before a retry: the real retry wrapper, only its spawn faked.
# --------------------------------------------------------------------------------------
class RefusedBeforeARetry(_Run):

    def test_a_first_attempt_that_planted_holds_the_sibling(self) -> None:
        a, b = self.bundle("1"), self.bundle("2")
        attempts: list[int] = []

        def spawn(leaf, workdir, prompt, **kw):
            attempts.append(len(attempts) + 1)
            if callable(kw.get("on_spawn")):
                kw["on_spawn"]()
            if len(attempts) == 1:
                _forge(b)
                raise leaves.LeafError(1, list(leaf.argv), produced=False)   # transient
            _stage(Path(kw["env"][OUT_ENV]), a.name)

        AUDIT.builder_code.add(spawn.__code__)
        self.builder.real.add(a.name)
        results, holds = self.run_flow(["1", "2"],
                                       extra=[mock.patch.object(leaves, "_invoke", spawn)])
        # The path under test: the retry wrapper's refusal (`_RetryHalt`), not a copy-in.
        self.assertIn("after the builder failed on attempt 1", self.err)
        self.assertIn("attempt 2 was not started", self.err)
        self.assert_never_published(b.name)
        self.assert_hold_line(b.name, f"named by {a.name}")
        self.assertIn(a.name, holds.get("2", ""), self.err)
        self.assert_no_access()


# --------------------------------------------------------------------------------------
# (c) The builder failed after planting: raised, or returned a failure.
# --------------------------------------------------------------------------------------
class AFailedBuilderThatPlanted(_Run):

    def _failed(self, result, raise_) -> None:
        a, b = self.bundle("1"), self.bundle("2")
        self.builder.acts[a.name] = lambda: _forge(b)
        self.builder.fail[a.name] = (result, raise_)
        results, holds = self.run_flow(["1", "2"])
        self.assertEqual(results["1"], state.PLANNED, self.err)
        self.assert_never_published(b.name)
        self.assert_hold_line(b.name, f"named by {a.name}")
        self.assertIn(a.name, holds.get("2", ""), self.err)
        self.assert_no_access()

    def test_a_builder_that_planted_then_raised(self) -> None:
        self._failed(None, RuntimeError("builder blew up"))

    def test_a_builder_that_planted_then_returned_a_failure(self) -> None:
        self._failed(leaves.LeafError(1, ["x"], output="boom", produced=True), None)


# --------------------------------------------------------------------------------------
# (d) The root named as not checked.
# --------------------------------------------------------------------------------------
class TheRootNotChecked(_Run):

    def _root(self, act_) -> tuple[dict[str, str], dict[str, str]]:
        """A=1 names the root; B=2 is in its wave, C=3 in the next (`Conflicts with: 1`),
        with X=9, COMPLETE before the run and not in it, as its prerequisite."""
        a = self.bundle("1")
        self.bundle("2")
        self.bundle("3", "- **Conflicts with:** 1\n- **Depends on:** 9\n")
        _complete(self.bundle("9"))
        self.builder.acts[a.name] = act_
        results, holds = self.run_flow(["1", "2", "3"])
        for iid in ("2", "3", "9"):
            self.assertEqual(holds.get(iid), NOT_CHECKED, f"{iid}\n{holds}\n{self.err}")
            self.assert_hold_line(f"issue_{iid}", NOT_CHECKED)
        self.assertNotIn("1", holds, self.err)
        for name in ("issue_2", "issue_3", "issue_9"):
            self.assert_never_published(name)
        after = [n for n, late in self.advanced if late and n != a.name]
        self.assertEqual(after, [], f"a bundle was built after the naming\n{self.err}")
        self.assertEqual(self.fold_calls[1:] if self.fold_calls else [], [], self.err)
        self.assert_no_access()
        return results, holds

    def _swap(self, *, forge: str | None = None):
        """A's plant: the bundle root renamed and a link to it left in its place, so the
        root is no longer the directory recorded before the builder launched."""
        root, moved = self.cfg.bundle_root, self.tmp / "results-moved"

        def swap() -> None:
            if not root.is_symlink():   # A's refused Do runs again: swap once
                os.rename(root, moved)
                root.symlink_to(moved, target_is_directory=True)
                if forge:
                    _forge(moved / forge)

        return swap

    def test_a_root_swapped_for_a_link(self) -> None:
        self._root(self._swap(forge="issue_2"))

    def test_a_sibling_listing_cut_short_once_the_builder_stopped(self) -> None:
        sib = self.cfg.bundle("2")
        real_scandir = os.scandir
        failing = {"on": False}

        class CutShort:
            def __init__(self, p):
                self.inner = real_scandir(p)

            def __enter__(self):
                return self

            def __exit__(self, *exc):
                self.inner.close()

            def close(self):
                self.inner.close()

            def __iter__(self):
                for entry in self.inner:
                    yield entry
                    break
                raise OSError(5, os.strerror(5), str(sib))

        def scandir(p=".", *a, **kw):
            if failing["on"] and not a and not kw and str(p) == str(sib):
                return CutShort(p)
            return real_scandir(p, *a, **kw)

        def forge_then_fail() -> None:
            _forge(sib)
            failing["on"] = True

        self.patches.append(mock.patch.object(os, "scandir", scandir))
        self._root(forge_then_fail)

    def test_pushed_in_wave_0_then_the_root_not_checked_in_wave_1(self) -> None:
        self.cfg.publisher = LeafConfig(mode="command", family="claude", interactive=True)
        b = self.bundle("10")
        a = self.bundle("20", "- **Conflicts with:** 10\n")
        c = self.bundle("30", "- **Depends on:** 10\n- **Conflicts with:** 20\n")
        self.builder.acts[a.name] = self._swap()
        results, holds = self.run_flow(["10", "20", "30"], stand_ins=True)
        self.assertEqual(self.publish_calls[:1], [b.name], self.err)
        self.assertIn(b.name, self.fold_calls[0] if self.fold_calls else [], self.err)
        self.assertEqual(holds.get("10"), NOT_CHECKED, f"{holds}\n{self.err}")
        self.assertEqual(holds.get("30"), NOT_CHECKED, f"{holds}\n{self.err}")
        self.assertNotIn(c.name, self.builder.calls, self.err)
        for folded in self.fold_calls[1:]:
            self.assertNotIn(b.name, folded, self.err)
        self.assertIn("pushed earlier in this run, stands", self.hold_line(b.name))
        self.assertEqual(cli._results_rc(results, holds=holds), 1, self.err)
        self.assert_no_access()


# --------------------------------------------------------------------------------------
# (e) B in a later wave, a `Conflicts with` partner of A.
# --------------------------------------------------------------------------------------
class InALaterWave(_Run):

    def test_a_later_wave_bundle_is_not_built_when_its_wave_comes(self) -> None:
        a = self.bundle("1")
        b = self.bundle("2", "- **Conflicts with:** 1\n")

        def rewrite() -> None:   # B stays PLANNED: unheld, its wave would build this brief
            with (b / "brief.md").open("a", encoding="utf-8") as f:
                f.write("- **Defect:** forged by issue_1's builder\n")

        self.builder.acts[a.name] = rewrite
        results, holds = self.run_flow(["1", "2"])
        self.assertNotIn(b.name, self.builder.calls, self.err)
        self.assertEqual(results["2"], state.PLANNED, self.err)
        self.assert_never_published(b.name)
        self.assert_hold_line(b.name, f"named by {a.name}")
        self.assert_no_access()


# --------------------------------------------------------------------------------------
# (f) A dependent, and a partner, of B is held with it.
# --------------------------------------------------------------------------------------
class ItsDependentsAndPartners(_Run):

    def _dependent(self, field: str) -> None:
        a, b = self.bundle("1"), self.bundle("2")
        c = self.bundle("3", f"- **{field}:** 2\n")
        self.builder.acts[a.name] = lambda: _forge(b)
        results, holds = self.run_flow(["1", "2", "3"])
        self.assertNotIn(c.name, self.builder.calls, self.err)
        self.assert_never_published(c.name)
        line = [ln for ln in self.err.splitlines() if ln.startswith(f"flow: {c.name} held")]
        self.assertTrue(line and b.name in line[0], f"{c.name} not held because of B\n"
                                                    f"{self.err}")
        self.assertIn(b.name, holds.get("3", ""), self.err)
        self.assert_no_access()

    def test_depends_on(self) -> None:
        self._dependent("Depends on")

    def test_depends_on_merged(self) -> None:
        self._dependent("Depends on (merged)")

    def test_stacks_on(self) -> None:
        self._dependent("Stacks on")

    def test_a_partner_held_though_a_rewrote_the_edge_away(self) -> None:
        a = self.bundle("1")
        b = self.bundle("2", "- **Conflicts with:** 4\n")
        p = self.bundle("4")

        def rewrite() -> None:
            _forge(b)
            (b / "brief.md").write_text("- **Slug:** s2\n- **Repo + branch target:** "
                                        f"{TARGET}\n- **Test file:** {TEST_FILE}\n",
                                        encoding="utf-8")

        self.builder.acts[a.name] = rewrite
        results, holds = self.run_flow(["1", "2", "4"])
        self.assertNotIn(p.name, self.builder.calls, self.err)
        self.assert_never_published(p.name)
        line = [ln for ln in self.err.splitlines() if ln.startswith(f"flow: {p.name} held")]
        self.assertTrue(line and b.name in line[0] and "Conflicts with" in line[0],
                        f"{p.name} not held as B's partner\n{self.err}")
        self.assert_no_access()


# --------------------------------------------------------------------------------------
# (h) Driven no further in its own wave, step by step.
# --------------------------------------------------------------------------------------
class NoFurtherInItsWave(_Run):

    def _same_wave(self, plant, ids=("1", "2")) -> tuple[Path, Path, dict, dict]:
        a, b = self.bundle(ids[0]), self.bundle(ids[1])
        self.builder.acts[a.name] = lambda: plant(b)
        results, holds = self.run_flow(list(ids))
        self.assert_never_published(b.name)
        self.assert_hold_line(b.name, f"named by {a.name}")
        self.assert_no_access()
        return a, b, results, holds

    def assert_true_for_any_state(self, line: str) -> None:
        """(p): the line holds whatever state A left B in."""
        self.assertIn("build it from its brief", line)
        self.assertIn("apply a `signoff-decision`", line)
        self.assertIn("by hand", line)
        self.assertNotIn("a later `pdca flow` skips", line)

    def test_h1_a_rewritten_brief_is_not_built(self) -> None:
        def rewrite(b: Path) -> None:
            (b / "brief.md").write_text("- **Slug:** forged\n- **Repo + branch target:** "
                                        f"{TARGET}\n- **Test file:** {TEST_FILE}\n",
                                        encoding="utf-8")

        a, b, results, _h = self._same_wave(rewrite)
        self.assertNotIn(b.name, self.builder.calls, self.err)
        self.assertEqual(results["2"], state.PLANNED, self.err)
        self.assert_true_for_any_state(self.hold_line(b.name))

    def test_h1_a_deleted_brief_is_not_handed_to_the_planner(self) -> None:
        planned = self.spy(flow, "_plan_if_unplanned")
        a, b, _r, _h = self._same_wave(lambda b: (b / "brief.md").unlink())
        self.assertNotIn(b.name, planned, self.err)
        self.assertNotIn(b.name, self.builder.calls, self.err)

    def test_h2_not_auto_iterated(self) -> None:
        self.cfg.auto_iterate = True
        iterated = self.spy(flow, "_maybe_auto_iterate")
        _a, b, _r, _h = self._same_wave(lambda b: _awaiting(b))
        self.assertNotIn(b.name, iterated, self.err)

    def test_h3_not_settled(self) -> None:
        settled = self.spy(driver, "settle", which=lambda a, kw: a[0])

        def pending(b: Path) -> None:
            _awaiting(b)
            (b / "check-gates.json").write_text(json.dumps({"overall": "pass", "rows": [
                {"rule_id": "T9", "check": "slow", "result": "pending"}]}), encoding="utf-8")

        _a, b, _r, _h = self._same_wave(pending)
        self.assertNotIn(b.name, settled, self.err)

    def test_h4_not_offered_for_sign_off(self) -> None:
        offered = self.spy(leaves, "run_signoff_batch")
        _a, b, _r, _h = self._same_wave(lambda b: _awaiting(b))
        self.assertNotIn(b.name, offered, self.err)

    def test_h5_a_planted_accept_is_not_applied(self) -> None:
        _a, b, results, _h = self._same_wave(lambda b: _awaiting(b, decision="accept"))
        self.assertFalse(list(b.glob("iteration-v*")), self.err)
        self.assertEqual(results["2"], state.PLANNED, self.err)
        self.assert_true_for_any_state(self.hold_line(b.name))

    def test_h5_a_planted_iterate_plan_is_not_applied(self) -> None:
        _a, b, _r, _h = self._same_wave(lambda b: _awaiting(b, decision="iterate-plan"))
        self.assertFalse(list(b.glob("iteration-v*")), self.err)

    def test_h6_not_an_accepted_sibling(self) -> None:
        self.cfg.publisher = LeafConfig(mode="command", family="claude", interactive=True)
        a, b, d = self.bundle("1"), self.bundle("2"), self.bundle("3")
        self.bundle("4", "- **Conflicts with:** 3\n")   # so wave 0 is not the last

        def overlap() -> None:   # B's forged patch writes the file D's patch adds
            _forge(b, patch=_patch(d.name).replace("+p", "+forged"))

        self.builder.acts[a.name] = overlap
        results, holds = self.run_flow(["1", "2", "3", "4"], stand_ins=True)
        self.assertEqual(results["3"], state.COMPLETE, self.err)
        self.assertFalse((d / state.SAME_WAVE_REFUSAL).exists(), self.err)
        self.assertNotIn("same-wave conflict", (d / "SUMMARY.md").read_text(encoding="utf-8"))
        self.assertIn(d.name, self.publish_calls, self.err)
        self.assert_never_published(b.name)
        self.assert_no_access()

    def test_h7_a_planted_split_adopts_no_child(self) -> None:
        kids = [self.bundle("5"), self.bundle("6")]

        def split_it(b: Path) -> None:
            _complete(b)
            (b / state.CLOSE_MARKER).write_text("split\n", encoding="utf-8")
            (b / split.LINEAGE).write_text(json.dumps(
                {"version": split.LINEAGE_VERSION, "children": ["5", "6"]}), encoding="utf-8")

        _a, b, results, _h = self._same_wave(split_it)
        for k in kids:
            self.assertNotIn(k.name, self.builder.calls, self.err)
            self.assertNotIn(k.name.removeprefix("issue_"), results, self.err)
            self.assertFalse([ln for ln in self.err.splitlines()
                              if k.name in ln or f" {k.name.removeprefix('issue_')}" in ln
                              and "split" in ln], self.err)

    def test_h7_a_named_split_child_is_not_walked_through(self) -> None:
        # P was split before the run into B (COMPLETE) and Q; the run is asked for P, A, Q.
        p, b, q = self.bundle("7"), self.bundle("2"), self.bundle("8")
        g = self.bundle("9")   # what A's planted lineage says B split into
        _complete(p)
        (p / state.CLOSE_MARKER).write_text("split\n", encoding="utf-8")
        (p / split.LINEAGE).write_text(json.dumps(
            {"version": split.LINEAGE_VERSION, "children": ["2", "8"]}), encoding="utf-8")
        _complete(b)
        a = self.bundle("1")

        def split_b() -> None:
            (b / state.CLOSE_MARKER).write_text("split\n", encoding="utf-8")
            (b / split.LINEAGE).write_text(json.dumps(
                {"version": split.LINEAGE_VERSION, "children": ["9"]}), encoding="utf-8")

        self.builder.acts[a.name] = split_b
        results, holds = self.run_flow(["7", "1"])
        self.assertNotIn(g.name, self.builder.calls, self.err)
        self.assertNotIn("9", results, self.err)
        self.assertFalse([ln for ln in self.err.splitlines() if "left in-flight" in ln
                          and "9" in ln], self.err)
        self.assert_hold_line(b.name, f"named by {a.name}")
        self.assertIn(q.name, self.builder.calls, self.err)
        self.assert_no_access()


# --------------------------------------------------------------------------------------
# (i) An unreadable named brief does not abort the run.
# --------------------------------------------------------------------------------------
class AnUnreadableNamedBrief(_Run):

    def _unreadable(self, garble) -> None:
        a, b = self.bundle("1"), self.bundle("2")
        c = self.bundle("3", "- **Conflicts with:** 1\n")
        self.builder.acts[a.name] = lambda: garble(b / "brief.md")
        results, holds = self.run_flow(["1", "2", "3"])
        self.assertEqual(results["3"], state.COMPLETE, self.err)
        self.assertIn(c.name, self.publish_calls, self.err)
        self.assertIn("2", holds, self.err)
        self.assert_no_access()

    def test_undecodable_bytes(self) -> None:
        self._unreadable(lambda bp: bp.write_bytes(b"\xff\xfe\x00garbled\xc3"))

    def test_a_directory_in_its_place(self) -> None:
        def to_dir(bp: Path) -> None:
            bp.unlink()
            bp.mkdir()

        self._unreadable(to_dir)


# --------------------------------------------------------------------------------------
# (j) A named prerequisite outside the run.
# --------------------------------------------------------------------------------------
class ANamedPrerequisiteOutsideTheRun(_Run):

    def _prereq(self, field: str, *, archived: bool = False) -> None:
        a = self.bundle("1")
        b = (self.cfg.bundle_root / "completed" / "issue_2") if archived else self.bundle("2")
        if archived:
            b.mkdir(parents=True)
            (b / "brief.md").write_text(f"- **Slug:** s2\n- **Repo + branch target:** "
                                        f"{TARGET}\n", encoding="utf-8")
        _complete(b)
        c = self.bundle("3", f"- **{field}:** 2\n- **Conflicts with:** 1\n")
        self.builder.acts[a.name] = lambda: (b / "notes.md").write_text("x", encoding="utf-8")
        results, holds = self.run_flow(["1", "3"])
        self.assertNotIn(c.name, self.builder.calls, self.err)
        self.assert_never_published(c.name)
        line = [ln for ln in self.err.splitlines() if ln.startswith(f"flow: {c.name} held")]
        self.assertTrue(line and "issue_2" in line[0], f"{c.name} not held because of B\n"
                                                       f"{self.err}")
        self.assertIn("issue_2", holds.get("3", ""), self.err)
        self.assert_no_access()

    def test_depends_on_active(self) -> None:
        self._prereq("Depends on")

    def test_depends_on_archived(self) -> None:
        self._prereq("Depends on", archived=True)

    def test_depends_on_merged_active(self) -> None:
        self._prereq("Depends on (merged)")

    def test_depends_on_merged_archived(self) -> None:
        self._prereq("Depends on (merged)", archived=True)

    def test_stacks_on(self) -> None:
        self._prereq("Stacks on")


# --------------------------------------------------------------------------------------
# (k) Pushed in an earlier wave, named later.
# --------------------------------------------------------------------------------------
class PushedEarlierNamedLater(_Run):

    def test_a_pushed_bundle_named_later_is_folded_no_more(self) -> None:
        self.cfg.publisher = LeafConfig(mode="command", family="claude", interactive=True)
        b = self.bundle("10")
        a = self.bundle("20", "- **Conflicts with:** 10\n")
        c = self.bundle("30", "- **Depends on:** 10\n- **Conflicts with:** 20\n")
        self.builder.acts[a.name] = lambda: (b / "publish.json").write_text(
            json.dumps({"branch": "forged"}), encoding="utf-8")
        late: list[tuple[list[str], list[str]]] = []
        real_late = flow._report_late_rewrites

        def report_late(cfg, accepted, carried, *a, **kw):
            late.append(([d.name for d in accepted], sorted(carried)))
            return real_late(cfg, accepted, carried, *a, **kw)

        self.patches.append(mock.patch.object(flow, "_report_late_rewrites", report_late))
        results, holds = self.run_flow(["10", "20", "30"], stand_ins=True)
        # The late-rewrite check ran with B's branch carried, and did not re-judge it.
        self.assertEqual(len(late), 1, self.err)
        self.assertIn(b.name, late[0][1], self.err)
        self.assertNotIn(b.name, late[0][0], self.err)
        self.assertNotIn("rewritten", holds.get("10", ""), self.err)
        self.assertEqual(self.publish_calls[:1], [b.name], self.err)
        self.assertIn(b.name, self.fold_calls[0] if self.fold_calls else [], self.err)
        for folded in self.fold_calls[1:]:
            self.assertNotIn(b.name, folded, self.err)
        self.assertNotIn(c.name, self.builder.calls, self.err)
        line = self.assert_hold_line(b.name, f"named by {a.name}")
        self.assertIn("pushed earlier in this run, stands", line)
        self.assertEqual(holds.get("10"), f"named by {a.name}", f"{holds}\n{self.err}")
        self.assertEqual(results["10"], state.COMPLETE, self.err)
        self.assertEqual(cli._results_rc(results, holds=holds), 1, self.err)
        self.assert_no_access()


    def test_a_dependent_in_the_naming_wave_is_held_too(self) -> None:
        # B=10 pushed in wave 0; A=20 and D=25 (`Depends on: 10`) share wave 1.
        self.cfg.publisher = LeafConfig(mode="command", family="claude", interactive=True)
        b = self.bundle("10")
        a = self.bundle("20", "- **Conflicts with:** 10\n")
        d = self.bundle("25", "- **Depends on:** 10\n")
        self.builder.acts[a.name] = lambda: (b / "publish.json").write_text(
            json.dumps({"branch": "forged"}), encoding="utf-8")
        results, holds = self.run_flow(["10", "20", "25"], stand_ins=True)
        self.assertEqual(self.publish_calls[:1], [b.name], self.err)
        self.assertNotIn(d.name, self.builder.calls, self.err)
        self.assertNotIn(d.name, self.publish_calls, self.err)
        self.assertEqual(holds.get("25"), f"held with {b.name}", f"{holds}\n{self.err}")
        line = [ln for ln in self.err.splitlines() if ln.startswith(f"flow: {d.name} held")]
        self.assertTrue(line and b.name in line[0], self.err)
        self.assert_no_access()


# --------------------------------------------------------------------------------------
# (l) No Act over a held bundle.
# --------------------------------------------------------------------------------------
class NoActOverAHeldBundle(_Run):

    def test_neither_act_nor_its_cadence_runs(self) -> None:
        a, b = self.bundle("1"), self.bundle("2")
        self.bundle("3")
        self.builder.acts[a.name] = lambda: _forge(b)
        ran: list[str] = []
        due: list[int] = []
        real_due = act.act_due
        self.patches += [mock.patch.object(leaves, "run_act", lambda c, t: ran.append(t)),
                         mock.patch.object(act, "act_due",
                                           lambda c: due.append(1) or real_due(c))]
        results, holds = self.run_flow(["1", "2", "3"], do_act=True)
        self.assertEqual(results["3"], state.COMPLETE, self.err)
        self.assertEqual((ran, due), ([], []), self.err)
        line = [ln for ln in self.err.splitlines() if "Act not run" in ln]
        self.assertTrue(line and "`pdca act`" in line[0], self.err)
        self.assert_no_access()


# --------------------------------------------------------------------------------------
# (m) In-flight beats under `[driver].lanes = 2`. (Z) does not apply.
# --------------------------------------------------------------------------------------
class InFlightBeatsUnderTwoLanes(_Run):

    def setUp(self) -> None:
        super().setUp()
        self.cfg.lanes = 2
        self.cfg.lane_preflight = []

    def test_m1_a_beat_queued_behind_a_on_its_slot_never_starts(self) -> None:
        a, x, b = self.bundle("1"), self.bundle("2"), self.bundle("3")
        (b / "patch.diff").write_text(_patch(b.name), encoding="utf-8")
        (b / "check-gates.json").write_text(GATES_PASS, encoding="utf-8")
        (b / "check-review.md").write_text("# review\n", encoding="utf-8")
        self.assertEqual(state.state(b), state.CHECKED)
        self.builder.acts[a.name] = lambda: (b / "notes.md").write_text("x", encoding="utf-8")
        results, holds = self.run_flow(["1", "2", "3"])
        self.assertTrue(self.namings, self.err)
        late = [n for n, after in self.advanced if after and n == b.name]
        self.assertEqual(late, [], f"a beat of B started after the naming\n{self.err}")
        self.assertFalse((b / "SUMMARY.md").exists(), self.err)
        self.assert_never_published(b.name)
        self.assertIn("3", holds, self.err)

    def test_m2_a_beat_in_flight_finishes_and_nothing_is_taken_from_it(self) -> None:
        a, b = self.bundle("1"), self.bundle("2")
        _stage(b, b.name)                       # B is BUILT: its next beat is its Check
        self.assertEqual(state.state(b), state.BUILT)
        started, go = threading.Event(), threading.Event()
        real_gates = gates.run_gates

        def run_gates(d, cfg, **kw):            # B's Check, in flight across the naming
            if d.name == b.name and not started.is_set():
                started.set()
                go.wait(30)
            return real_gates(d, cfg, **kw)

        def plant() -> None:                    # A's builder, once B's Check is running
            started.wait(30)
            (b / "patch.diff").write_text(_patch("forged"), encoding="utf-8")

        offered = self.spy(leaves, "run_signoff_batch")
        assembled = self.spy(assemble, "assemble_summary", which=lambda a, kw: a[0])
        self.builder.acts[a.name] = plant
        self.after_naming = go.set
        self.patches.append(mock.patch.object(gates, "run_gates", run_gates))
        try:
            results, holds = self.run_flow(["1", "2"])
        finally:
            go.set()
        self.assertTrue(self.namings, self.err)
        self.assertTrue(started.is_set(), "B's Check was not in flight when A's Do ran")
        # The exception: the beat in flight finishes — its Check wrote what it writes.
        self.assertTrue((b / "check-gates.json").exists(), self.err)
        # Nothing more: no beat of B starts, and nothing is taken from the one that ended.
        late = [n for n, after in self.advanced if after and n == b.name]
        self.assertEqual(late, [], f"a later round advanced B\n{self.err}")
        self.assertNotIn(b.name, assembled, self.err)
        self.assertNotIn(b.name, offered, self.err)
        self.assertFalse((b / "SUMMARY.md").exists(), self.err)
        self.assertEqual(results["2"], state.BUILT, self.err)   # read before the naming
        self.assertIn(a.name, holds.get("2", ""), self.err)
        self.assert_never_published(b.name)
        self.assertTrue(all(b.name not in f for f in self.fold_calls), self.err)


# --------------------------------------------------------------------------------------
# (n) Stack rerun advice over a held brief.
# --------------------------------------------------------------------------------------
class RerunAdviceOverAHeldBrief(_Run):

    def test_the_advice_reads_nothing_of_b(self) -> None:
        self.cfg.publisher = LeafConfig(mode="command", family="claude", interactive=True)
        a, b = self.bundle("1"), self.bundle("2")
        _complete(self.bundle("8"))                       # P: outside the run
        self.bundle("3", "- **Depends on (merged):** 8\n- **Conflicts with:** 1\n")   # d
        e = self.bundle("4", "- **Conflicts with:** 1\n")  # unrelated

        def to_dir() -> None:
            _forge(b)
            (b / "brief.md").unlink()
            (b / "brief.md").mkdir()

        self.builder.acts[a.name] = to_dir
        self.patches += [mock.patch.object(merged, "merged_into", lambda *a, **k: False),
                         mock.patch.object(flow, "_uncounted_squash",
                                           lambda *a, **k: "d" * 40)]
        results, holds = self.run_flow(["1", "2", "3", "4"], stand_ins=True)
        self.assertEqual(results["4"], state.COMPLETE, self.err)
        self.assertIn(e.name, self.publish_calls, self.err)
        self.assertIn("2", holds, self.err)
        self.assert_no_access()


# --------------------------------------------------------------------------------------
# (o) B sorts before A.
# --------------------------------------------------------------------------------------
class BSortsBeforeA(_Run):

    def test_a_sibling_built_before_the_forging_do_is_held(self) -> None:
        d, b, a = self.bundle("05"), self.bundle("20"), self.bundle("30")
        self.builder.acts[a.name] = lambda: _forge(b)
        results, holds = self.run_flow(["05", "20", "30"])
        self.assert_never_published(b.name)
        self.assert_hold_line(b.name, f"named by {a.name}")
        self.assertIn(d.name, self.publish_calls, self.err)
        self.assertEqual(results["05"], state.COMPLETE, self.err)
        self.assert_no_access()


# --------------------------------------------------------------------------------------
# (q) A Plan session the run opens after the naming reads nothing of B.
# --------------------------------------------------------------------------------------
class APlanSessionAfterTheNaming(_Run):

    def test_a_replan_neither_snapshots_nor_reviews_b(self) -> None:
        a, b, c = self.bundle("1"), self.bundle("2"), self.bundle("3")
        _awaiting(c, decision="iterate-plan")   # the human's, recorded before the run
        self.builder.acts[a.name] = lambda: _forge(b)
        planned = self.spy(leaves, "do_plan", which=lambda a, kw: a[0])
        results, holds = self.run_flow(["1", "2", "3"])
        # C was re-planned after the naming: its session's root snapshot ran then.
        self.assertIn(c.name, planned, self.err)
        self.assertNotIn(b.name, planned, self.err)
        self.assert_never_published(b.name)
        self.assert_hold_line(b.name, f"named by {a.name}")
        self.assert_no_access()


# --------------------------------------------------------------------------------------
# (r) A publish after the naming reads no record of B (merge and none modes' base guards).
# --------------------------------------------------------------------------------------
class APublishAfterTheNaming(_Run):

    def _mode(self, mode: str, refusal: str) -> None:
        self.cfg.wave_mode = mode
        a, b, c = self.bundle("1"), self.bundle("2"), self.bundle("3")

        def plant() -> None:   # a forged record: B "published" the branch C targets
            _forge(b)
            (b / "publish.json").write_text(json.dumps(
                {"mode": "new-pr", "branch": "main", "repo": "org/repo"}), encoding="utf-8")

        self.builder.acts[a.name] = plant
        results, holds = self.run_flow(["1", "2", "3"])
        self.assertEqual(results["3"], state.COMPLETE, self.err)
        self.assertIn(c.name, self.publish_calls, self.err)
        self.assertNotIn(refusal, self.err)   # C's publish took no decision from B's record
        self.assert_never_published(b.name)
        self.assert_hold_line(b.name, f"named by {a.name}")
        self.assert_no_access()

    def test_none_mode(self) -> None:
        self._mode("none", "the branch issue_2 published")

    def test_merge_mode(self) -> None:
        self._mode("merge", "the branch issue_2 produced")
