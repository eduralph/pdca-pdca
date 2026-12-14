"""A flow run holds the bundles one of its Dos named (#1127, of #1038).

#1038 makes a Do whose builder ran unconfined (the `generic` family) compare everything under
the bundle root, outside its own bundle, with a record taken at launch: each bundle found
changed is named on a line saying its state must not be trusted — or the root itself, as not
checked — and that Do is refused. Nothing in the named bundle is undone. The `pdca flow` run
that drove that Do then went on reading the named bundle's files as its state: it built it,
auto-iterated it, settled it, took a sign-off decision planted in it, counted it as an
accepted sibling, adopted children from a lineage planted in it, drafted, published, folded
and merged it, and handed it to Act — a draft PR for work no Do built and no gate ran on.

Now, from the moment a Do of the run names a bundle, the run holds it: drives it no further,
takes no decision from its files, writes nothing into it, publishes nothing of it, holds what
builds on it by the edges the run's waves were levelled by, names each hold on one stderr
line and in `holds`, and runs no Act while it holds one.

Each cell drives `flow.flow_ids` offline: a temp instance root beside a local git target (a
clone with `main` on `origin`), every Do's builder the `generic` family (unconfined by
construction), faked by monkeypatching `leaves._invoke_leaf_resilient` — or, for the retry
cell, only its spawn `leaves._invoke`, so the real retry wrapper runs — as in
`test_unconfined_sibling_bundles.py`, whose helpers this module loads by path (its cases do
not run again from here). Check runs for real with empty gates and the stub reviewer;
sign-off, publisher and Act are stubs unless a cell says otherwise, and `[driver].lanes` is 1
but in the one cell that pools. The bundle whose Do names another is A (`issue_10`); the
named one is B (`issue_20`).

What a named bundle must never reach again is spied: each step it could be handed, and each
read of its files — its state (`state.state`) and its brief (`brief.parse_fields`,
`brief.whole_field`, which every brief field is read through) — from the end of the beat whose
Do named it to the end of the run. The one read the run still makes of a held bundle, its
state on disk for the results map (`flow._state_or_unreadable`), is not counted. Every byte
under a named bundle is compared from the end of A's builder to the end of the run. Where a
cell needs the publisher in command mode, `publish.publish`, the text pre-pass, the fold, the
same-wave check and a bundle's own base are faked and recorded; the fold and the own base
record what the real ones do (the head each put on the line or merged, and a bundle a fold
holds out of the line). No host is asked: the one push is the own base's branch to the local
bare origin, where the Do built on it finds it, and the one `gh` call a `Depends on (merged)`
prerequisite needs (`merged._pr_view`) answers MERGED for that PR alone.

Only symbols that exist on `main` are imported: the cells read behaviour (what each step was
handed, what was read, what is on disk, stderr, `holds`), so with the production change
reverted every cell still loads and fails on an assertion — all but the control (g) and (i)'s
cells under `[driver].wave_mode = "none"`, which pass both ways by design: (i) guards that the
hold adds no crash. Under `stack`, the default, (i) fails with the fix reverted too: the fold
after wave 0 reads the forged bundle's spoiled brief, and the run raises out of `flow_ids`.

Run from template/:  PYTHONPATH=src python3 -m unittest tests.test_flow_forged_sibling_publish
"""

from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import shutil
import subprocess as sp
import tempfile
import threading
import unittest
from collections.abc import Callable
from contextlib import ExitStack, redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from pdca_harness import (brief, drive_claim, driver, flow, integrate, leaves, merge, merged,
                          publish, signoff, split, state)
from pdca_harness.config import LeafConfig

_SPEC = importlib.util.spec_from_file_location(
    "unconfined_sibling_fixture", Path(__file__).with_name("test_unconfined_sibling_bundles.py"))
sib = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(sib)

TODAY = "2026-12-14"
A, B, C, D, E = "10", "20", "30", "40", "50"
#: What a hold line says, as #1038's own line does.
UNTRUSTED = sib.UNTRUSTED
#: The target every bundle here names, as `(repo, base)`.
TARGET = ("org/repo", "main")
#: Every step a bundle a Do of the run named must never be handed again (#1127) — and the two
#: reads that would take something from its files: its brief's target (`target`, what publish,
#: the fold and the end-of-run sweep act on) and its open §6 rows (`§6`, what the sign-off
#: queue orders by).
STEPS = ("build", "advance", "auto-iterate", "settle", "apply-recorded", "apply", "signoff",
         "plan", "draft", "publish", "fold", "merge", "target", "§6")
#: …and every read of its files the run makes from the end of the beat that named it: its
#: state, and any field of its brief.
READS = ("state", "brief")
#: The line the end-of-run check (#695) names a carried branch on that it did not judge.
LATE_UNCHECKED = ("flow: could not check whether a branch this run folded onto its line was "
                  "rewritten since")
#: The §6 row and the reason of a same-wave refusal record (#782) planted into a named bundle.
PLANTED_ROW = "same-wave conflict: planted"
PLANTED_WHY = "planted: a refusal no check of this run made"
#: A primary review with one implementation-level finding only (`test_autoiterate.py`).
IMPL_ONLY_REVIEW = ("# Review\n\n| Item | Verdict | Basis |\n|---|---|---|\n"
                    "| C4 Verification (red→green) | NEEDS-HUMAN | off-by-one |\n"
                    "| C5 Causal adequacy | PASS | ok |\n"
                    "| Validation — fitness-to-purpose | NEEDS-HUMAN | fitness is the human's "
                    "call |\n")


def _n(iid: str) -> str:
    return f"issue_{iid}"


def _brief(iid: str, *extra: str) -> str:
    return (f"- **Slug:** forged-sibling-{iid}\n"
            f"- **Repo + branch target:** {TARGET[0]} @ {TARGET[1]}\n"
            f"- **Test file:** {sib.TEST_FILE}\n" + "".join(f"{x}\n" for x in extra))


def _awaiting(d: Path, gates: str = sib.GATES_PASS) -> None:
    """A planted set that reads AWAITING_SIGNOFF: a patch, gate rows and a SUMMARY whose §9
    is not set."""
    (d / "patch.diff").write_text("--- planted\n", encoding="utf-8")
    (d / "check-gates.json").write_text(gates, encoding="utf-8")
    (d / "SUMMARY.md").write_text(sib.PENDING, encoding="utf-8")


class _ListingCutShortOnce(sib._Faults):
    """`_Faults` whose listing of ``list_at`` is cut short once, then reads whole again."""

    def scandir(self, p=".", *a, **kw):
        out = super().scandir(p, *a, **kw)
        if isinstance(out, sib._CutShort):
            self.on = False
        return out


def _proposal(*bodies: str) -> str:
    """A `split-proposal.md` the production parser accepts (`test_flow_adopt_split.py`)."""
    out = "<!-- pdca:split-proposal v1 -->\n# Split proposal\n\n"
    for i, body in enumerate(bodies, 1):
        out += f"<!-- pdca:child child-{i} -->\n{body}\n<!-- pdca:end child-{i} -->\n\n"
    return out


class _Run(unittest.TestCase):
    """A temp instance root beside a local git target, every builder `generic` (unconfined),
    and the run spied (`events`: each step and the bundle it was handed, in call order, and
    each read of a bundle's state or brief once the naming beat has ended). ``plant`` maps a
    bundle to what its builder does outside its own outputs; the first such builder to end
    marks the moment its Do names what it changed (``mark``), and keeps the tree of each
    bundle in ``watched`` as it is then (``kept``). The beat that Do ran in ends at
    ``named_at``: from there on every read is recorded."""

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
        self.cfg = sib._cfg(self.root, LeafConfig(mode="command", family="generic",
                                                  argv=["local-build"]))
        self.cfg.repo_checkouts = {TARGET[0]: str(self.primary)}
        self.cfg.lanes = 1
        self.plant: dict[str, Callable[[], None]] = {}
        self.ends: dict[str, dict] = {}       # bundle → {"stage": bool, "raise_", "result"}
        self.watched: tuple[str, ...] = ()
        self.kept: dict[str, dict] = {}
        self.mark: int | None = None
        self.named_at: int | None = None      # the end of the beat whose Do named
        self.quiet = 0                        # > 0: the results map reads a held state
        self.events: list[tuple[str, str]] = []
        self.spawned: list[str] = []          # each bundle a builder was started for
        self.fakes: dict[str, Callable] = {}  # stand-ins the spies wrap instead of the real
        self.extra: list = []                 # more patches, entered after the spies
        self.spawn_only = False               # fake `leaves._invoke`, keep the retry wrapper
        self.one_beat: threading.Lock | None = None   # set: no two beats at once (lanes > 1)
        self.fold_out: dict[str, tuple[list[str], list[str]]] = {}  # the fake fold holds out

    def _git(self, *a: str) -> None:
        sp.run(["git", "-C", str(self.primary), *a], check=True, capture_output=True)

    def _d(self, iid: str) -> Path:
        return self.cfg.bundle(iid)

    def _bundle(self, iid: str, *extra: str, at: Path | None = None) -> Path:
        d = (at / _n(iid)) if at is not None else self._d(iid)
        d.mkdir(parents=True)
        (d / "brief.md").write_text(_brief(iid, *extra), encoding="utf-8")
        return d

    # -- the builder ------------------------------------------------------------------------

    def _kept_now(self) -> None:
        """The end of the planting builder: its Do names what it changed from here on."""
        if self.mark is None:
            self.mark = len(self.events)
            self.kept = {n: sib._tree(self.cfg.bundle_root / n) for n in self.watched}

    def _builder(self, leaf, workdir, prompt, **kw):
        """`leaves._invoke_leaf_resilient`: one builder run of the Do whose output directory
        (`<instance>.pdca-do/<bundle>-XXXXXXXX`) it was handed."""
        out = dict(kw.get("env") or {}).get(sib.OUT_ENV)
        name = Path(out).name.rsplit("-", 1)[0] if out else ""
        self.spawned.append(name)
        end = self.ends.get(name, {})
        if name in self.plant:
            self.plant[name]()
            self._planted_again(name)
        if out and end.get("stage", True):
            sib._stage(Path(out))
        if name in self.plant:
            self._kept_now()
        if end.get("raise_") is not None:
            raise end["raise_"]
        return end.get("result")

    def _planted_again(self, name: str) -> None:
        """A builder launched again does not write the same bytes twice, so neither does this
        fake: each later spawn of a planting builder also leaves its own mark in every bundle
        the cell watches. A run that launches it again changes what `_unchanged` compares."""
        times = self.spawned.count(name)
        if times < 2:
            return
        for watched in self.watched:
            at = self.cfg.bundle_root / watched
            if at.is_dir() and not at.is_symlink():
                (at / "planted-again.txt").write_text(f"{name}: spawn {times}\n",
                                                      encoding="utf-8")

    # -- the run ----------------------------------------------------------------------------

    def _patches(self) -> list:
        ev = self.events

        def spy(kind: str, real: Callable, pick: Callable) -> Callable:
            def wrapped(*a, **kw):
                ev.extend((kind, name) for name in pick(*a, **kw))
                return real(*a, **kw)
            return wrapped

        def one(i: int) -> Callable:
            return lambda *a, **kw: [a[i].name]

        def many(i: int) -> Callable:
            return lambda *a, **kw: [d.name for d in a[i]]

        def real(attr: str, default: Callable) -> Callable:
            return self.fakes.get(attr, default)

        def reads(kind: str, real_read: Callable, whose: Callable) -> Callable:
            # Each read of a bundle's files from the end of the naming beat on, by the
            # bundle's name — but the results map's read of a held bundle's state (`quiet`).
            def wrapped(*a, **kw):
                if self.named_at is not None and not self.quiet:
                    with contextlib.suppress(Exception):
                        ev.append((kind, whose(*a, **kw)))
                return real_read(*a, **kw)
            return wrapped

        def isolated(real_isolate: Callable) -> Callable:
            # The beat whose Do named something ends when its isolated step returns: the
            # first `build/check` step to return once the planting builder has ended.
            def wrapped(*a, **kw):
                try:
                    return real_isolate(*a, **kw)
                finally:
                    what = a[1] if len(a) > 1 else kw.get("what")
                    if what == "build/check" and self.mark is not None and self.named_at is None:
                        self.named_at = len(ev)
            return wrapped

        def quietly(real_read: Callable | None) -> Callable:
            def wrapped(*a, **kw):
                self.quiet += 1
                try:
                    return real_read(*a, **kw)
                finally:
                    self.quiet -= 1
            return wrapped

        real_advance = flow._advance_one

        def advance(cfg, d):
            ev.append(("advance", d.name))
            if self.one_beat is None:
                return real_advance(cfg, d)
            with self.one_beat:
                return real_advance(cfg, d)

        patches = [
            mock.patch.object(leaves.time, "sleep"),
            mock.patch.object(flow, "_build_all", spy("build", flow._build_all, many(1))),
            mock.patch.object(flow, "_advance_one", advance),
            mock.patch.object(flow, "_maybe_auto_iterate",
                              spy("auto-iterate", flow._maybe_auto_iterate, one(1))),
            mock.patch.object(driver, "settle", spy("settle", driver.settle, one(0))),
            mock.patch.object(flow, "_apply_recorded_decision",
                              spy("apply-recorded", flow._apply_recorded_decision, one(1))),
            mock.patch.object(flow, "_apply_decision",
                              spy("apply", flow._apply_decision, one(1))),
            mock.patch.object(leaves, "run_signoff_batch",
                              spy("signoff", real("run_signoff_batch", leaves.run_signoff_batch),
                                  many(1))),
            mock.patch.object(leaves, "do_plan", spy("plan", leaves.do_plan, one(0))),
            mock.patch.object(publish, "draft_texts",
                              spy("draft", real("draft_texts", publish.draft_texts), one(1))),
            mock.patch.object(publish, "publish",
                              spy("publish", real("publish", publish.publish),
                                  lambda cfg, iid, **kw: [_n(iid)])),
            mock.patch.object(integrate, "fold",
                              spy("fold", real("fold", integrate.fold), many(1))),
            mock.patch.object(merge, "merge_wave",
                              spy("merge", real("merge_wave", merge.merge_wave), many(1))),
            mock.patch.object(publish, "_resolve_target",
                              spy("target", publish._resolve_target, one(0))),
            mock.patch.object(signoff, "open_needs_human",
                              spy("§6", signoff.open_needs_human,
                                  lambda summary, *a, **kw: [Path(summary).parent.name])),
            mock.patch.object(leaves, "run_act", lambda cfg, date: ev.append(("act", ""))),
            mock.patch.object(flow, "_isolate", isolated(flow._isolate)),
            mock.patch.object(state, "state",
                              reads("state", state.state, lambda d, *a, **kw: Path(d).name)),
            mock.patch.object(brief, "parse_fields",
                              reads("brief", brief.parse_fields,
                                    lambda bp, *a, **kw: Path(bp).parent.name)),
            mock.patch.object(brief, "whole_field",
                              reads("brief", brief.whole_field,
                                    lambda bp, *a, **kw: Path(bp).parent.name)),
            # Not on `main`: there the results map reads with `state.state`, and is counted.
            mock.patch.object(flow, "_state_or_unreadable",
                              quietly(getattr(flow, "_state_or_unreadable", None)),
                              create=True),
        ]
        if self.spawn_only:
            patches.append(mock.patch.object(leaves, "_invoke", self._spawn))
        else:
            patches.append(mock.patch.object(leaves, "_invoke_leaf_resilient", self._builder))
        for attr in ("build_bundle_base", "same_wave_clash"):
            if attr in self.fakes:
                patches.append(mock.patch.object(integrate, attr, self.fakes[attr]))
        return patches + self.extra

    def _flow(self, *ids: str, do_publish: bool = True, do_act: bool = False,
              claims: drive_claim.Run | None = None
              ) -> tuple[dict[str, str], dict[str, str], str]:
        """`flow.flow_ids` over ``ids``: (results, holds, stderr). ``claims``: the run's
        claim scope, as `cli._flow` hands it one."""
        holds: dict[str, str] = {}
        err = io.StringIO()
        with ExitStack() as stack:
            for patch in self._patches():
                stack.enter_context(patch)
            stack.enter_context(redirect_stderr(err))
            stack.enter_context(redirect_stdout(io.StringIO()))
            results = flow.flow_ids(self.cfg, list(ids), do_publish=do_publish,
                                    do_act=do_act, today=TODAY, holds=holds, claims=claims)
        return results, holds, err.getvalue()

    def _live_publisher(self) -> list[dict]:
        """The publisher in command mode, faked offline (`test_flow_slice.py`'s `_live`):
        texts always ready, `publish.publish` records the branch it would push, the fold
        moves a real line's HEAD per call and returns it, a bundle's own base is a name.
        The fold and the own base record what the real ones do: the fold, each bundle it
        put on the line with the head it took (``carried``, #633), and each it held out of
        the line for a conflict (``held_out``, #674: the bundles of ``fold_out``); the own
        base, the head it merged of each member (``merged_heads``, #727)."""
        self.cfg.publisher = LeafConfig(mode="command", family="claude", interactive=True)
        line = self.tmp / "integ-wt"
        sp.run(["git", "init", "-q", str(line)], check=True)
        folds: list[dict] = []

        def own_base(cfg, d, members, **kw) -> tuple[str, str]:
            # A real branch at `main` on origin, fetched: the Do of a bundle built on it
            # makes its worktree there, as it would on the base the real step pushes.
            branch = f"pdca-integration/main-b{d.name}"
            self._git("push", "-q", "origin", f"main:refs/heads/{branch}")
            self._git("fetch", "-q", "origin")
            tip = sp.run(["git", "-C", str(self.primary), "rev-parse", "main"],
                         check=True, capture_output=True, text=True).stdout.strip()
            took = kw.get("merged_heads")
            if took is not None:
                took.update({m.name: (kw.get("carried") or {}).get(m.name, tip)
                             for m in members})
            return branch, tip

        def fake_publish(cfg, issue_id, **kw) -> int:
            (cfg.bundle(issue_id) / "publish.json").write_text(json.dumps(
                {"mode": "new-pr", "branch": f"fix/{issue_id}", "base": TARGET[1],
                 "repo": TARGET[0],
                 "pr_url": f"https://example.invalid/{TARGET[0]}/pull/{issue_id}"}),
                encoding="utf-8")
            return 0

        def fake_fold(cfg, accepted, **kw):
            folds.append({"accepted": [d.name for d in accepted], **kw})
            sp.run(["git", "-C", str(line), "-c", "user.name=T", "-c",
                    "user.email=t@example.com", "-c", "commit.gpgsign=false", "commit", "-q",
                    "--allow-empty", "-m", "fold"], check=True)
            head = sp.run(["git", "-C", str(line), "rev-parse", "HEAD"], check=True,
                          capture_output=True, text=True).stdout.strip()
            for d in accepted:
                if d.name in self.fold_out and kw.get("held_out") is not None:
                    kw["held_out"][d.name] = self.fold_out[d.name]
                elif kw.get("carried") is not None:
                    kw["carried"][d.name] = head
            return {TARGET: ("pdca-integration/main", line)}

        self.fakes.update({
            "draft_texts": lambda cfg, d, **kw: True,
            "publish": fake_publish,
            "fold": fake_fold,
            "build_bundle_base": own_base,
            "same_wave_clash": lambda cfg, d, siblings, **kw: None,
        })
        return folds

    # -- what a cell reads ------------------------------------------------------------------

    def _after(self, kind: str) -> list[str]:
        """The bundles a ``kind`` step was handed — or, for a read, whose files it read —
        after the planting builder ended (a read: after the beat it ran in ended)."""
        self.assertIsNotNone(self.mark, "the planting builder never ran")
        return [n for k, n in self.events[self.mark:] if k == kind]

    def _driven_no_further(self, name: str, err: str) -> None:
        for kind in STEPS + READS:
            self.assertNotIn(name, self._after(kind),
                             f"{name} was handed to `{kind}` after the Do named it\n{err}")

    def _unchanged(self, name: str, err: str) -> None:
        at = self.cfg.bundle_root / name
        now = sib._tree(at) if at.exists() or at.is_symlink() else {"(gone)": name}
        self.assertEqual(now, self.kept[name],
                         f"{name} was written after the builder that changed it ended\n{err}")

    def _hold_line(self, name: str, err: str) -> str:
        lines = [ln for ln in err.splitlines()
                 if ln.startswith(f"flow: {name} held") and UNTRUSTED in ln]
        self.assertEqual(len(lines), 1, f"no one hold line for {name}\n{err}")
        return lines[0]

    def _says_all(self, line: str, name: str, by: str) -> None:
        """Every element the hold line of a named bundle carries."""
        iid = name.removeprefix("issue_")
        for part in (name, by, UNTRUSTED, "this run only",
                     f"by hand before you run `pdca publish {iid}`",
                     "later `pdca flow` skips", "already complete", "advise `pdca publish`",
                     "without knowing about this hold", f"`pdca publish {iid}` will publish it",
                     "only its files"):
            self.assertIn(part, line, line)

    def _held(self, holds: dict[str, str], *ids: str, err: str = "") -> None:
        for iid in ids:
            self.assertIn(iid, holds, f"{_n(iid)} is not in holds {holds}\n{err}")

    def _late_unchecked(self, iid: str, holds: dict[str, str], err: str) -> None:
        """The branch the run's line carries for held bundle ``iid`` is named at the end of
        the run as not checked — judging it would read that bundle's record — and that fails
        the run (#695): ``"unchecked"`` outranks its hold."""
        self.assertEqual(holds.get(iid), "unchecked", f"{holds}\n{err}")
        lines = [ln for ln in err.splitlines() if ln.startswith(LATE_UNCHECKED)]
        self.assertEqual(len(lines), 1, err)
        self.assertIn(f"{_n(iid)}'s published branch", lines[0])

    def _forged_into(self, iid: str) -> Callable[[], None]:
        return lambda: sib._forge(self._d(iid))


# --------------------------------------------------------------------------------------------
# (a)-(c): how A's Do ended — refused at copy-in, refused before a retry, or failed.
# --------------------------------------------------------------------------------------------
class HowTheNamingDoEnded(_Run):

    def _forged_b_held(self, results, holds, err) -> None:
        name = _n(B)
        # What the forged set would have bought it: a draft and a PR, with no gate ever run.
        self.assertNotIn(name, [n for k, n in self.events if k in ("publish", "draft")], err)
        self._driven_no_further(name, err)
        self._says_all(self._hold_line(name, err), name, _n(A))
        self._held(holds, B, err=err)
        self._unchanged(name, err)
        # The naming Do's own bundle: refused (or failed) as before, never published.
        self.assertEqual(results[A], state.PLANNED, err)
        self.assertNotIn(_n(A), [n for k, n in self.events if k == "publish"], err)

    def test_a_refused_at_copy_in_holds_the_sibling_it_forged_complete(self) -> None:
        self._bundle(A)
        self._bundle(B)
        self.plant[_n(A)] = self._forged_into(B)
        self.watched = (_n(B),)
        results, holds, err = self._flow(A, B)
        self.assertIn("Do refused", err)
        self._forged_b_held(results, holds, err)

    def _spawn(self, leaf, workdir, prompt, **kw):
        """`leaves._invoke`, the spawn under the real retry wrapper: the first attempt of the
        first Do forges B and fails transiently; any later attempt stages. Each attempt is
        kept by the Do output directory it was handed, so a retry is told from a new Do."""
        out = kw["env"][sib.OUT_ENV]
        self.spawned.append(_n(A))
        self.attempts.append(out)
        if callable(kw.get("on_spawn")):
            kw["on_spawn"]()
        if len(self.attempts) == 1:
            sib._forge(self._d(B))
            self._kept_now()
            raise leaves.LeafError(1, list(leaf.argv), produced=False)  # transient
        sib._stage(Path(out))

    def test_b_refused_before_a_retry_holds_the_sibling(self) -> None:
        self._bundle(A)
        self._bundle(B)
        self.watched = (_n(B),)
        self.spawn_only = True
        self.attempts: list[str] = []
        results, holds, err = self._flow(A, B)
        self.assertEqual(self.attempts.count(self.attempts[0]), 1,
                         f"the Do that planted was retried: {self.attempts}\n{err}")
        self._forged_b_held(results, holds, err)

    def _failed(self, end: dict) -> None:
        self._bundle(A)
        self._bundle(B)
        self.plant[_n(A)] = self._forged_into(B)
        self.ends[_n(A)] = {"stage": False, **end}
        self.watched = (_n(B),)
        results, holds, err = self._flow(A, B)
        self._forged_b_held(results, holds, err)

    def test_c_a_builder_that_planted_then_raised_still_holds_the_sibling(self) -> None:
        self._failed({"raise_": RuntimeError("builder blew up")})

    def test_c_a_builder_that_planted_then_returned_a_failure_still_holds_it(self) -> None:
        self._failed({"result": leaves.LeafError(1, ["x"], output="boom", produced=True)})

    def test_the_naming_do_is_not_run_again(self) -> None:
        """D, a clean bundle of A's wave, goes on building after A's Do names B, so the wave
        has more rounds and passes to run. None of them runs a Do of A: it would launch the
        builder that wrote into B again, and B is to stay as that builder left it."""
        self._bundle(A)
        self._bundle(B)
        self._bundle(D)
        self.plant[_n(A)] = self._forged_into(B)
        self.watched = (_n(B),)
        results, holds, err = self._flow(A, B, D)
        self.assertEqual(self.spawned.count(_n(A)), 1,
                         f"A's builder was launched again: {self.spawned}\n{err}")
        self.assertEqual(results[D], state.COMPLETE, err)
        lines = [ln for ln in err.splitlines()
                 if ln.startswith(f"flow: {_n(A)} — driven no further in this run")]
        self.assertEqual(len(lines), 1, err)
        self.assertIn(f"resume it with `pdca flow {A}`", lines[0])
        # That line is A's one account: the wave does not wait on A, nor walk away from it as
        # a bundle that made no progress.
        self.assertNotIn(f"flow:   {_n(A)} [", err)
        self._forged_b_held(results, holds, err)


# --------------------------------------------------------------------------------------------
# (d): the root named "not checked" — every bundle under it is treated as named.
# --------------------------------------------------------------------------------------------
class TheRootNotChecked(_Run):

    def _disk_fails_under(self, at: Path):
        """`WhatCannotBeCheckedAfterwards`'s root fixture: a listing of ``at`` cut short by
        EIO once ``on`` — set by the planting builder, so the walk once it stops names the
        bundle root as not checked. Here the fault passes after that one listing, as a
        passing disk error does: a later Do's own launch then reads the root whole, so what
        keeps the run's later bundles unbuilt is the run's hold, not #1038's refusal of them."""
        faults = _ListingCutShortOnce(list_at=at, on=False)
        self.extra.extend(faults.patches())
        return faults

    def test_d_every_bundle_of_the_run_is_held_not_checked(self) -> None:
        self._bundle(A)
        b = self._bundle(B)
        self._bundle(C, f"- **Conflicts with:** {A}")
        self._bundle(D, "- **Depends on:** 90", f"- **Conflicts with:** {A}")
        sib._forge(self._bundle("90"))                   # out of the run, D's prerequisite
        faults = self._disk_fails_under(b)

        def forge_then_fail() -> None:
            sib._forge(b)
            faults.on = True
        self.plant[_n(A)] = forge_then_fail
        self.watched = (_n(B), _n(C), _n(D), _n("90"))
        results, holds, err = self._flow(A, B, C, D)
        self.assertIn("was not checked", err)            # #1038's own line
        # From the naming on, nothing more is built, decided, drafted, published or folded.
        self.assertEqual(self.spawned, [_n(A)], err)     # C and D never built
        self.assertEqual([n for k, n in self.events if k in ("publish", "draft", "fold")], [],
                         err)
        # A too: its own Do named the root it lies under, so the beat that named it is the
        # last that reads it — no state is read after it to tell whether it progressed.
        for name in (_n(A), _n(B), _n(C), _n(D), _n("90")):
            self._driven_no_further(name, err)
        for name in (_n(B), _n(C), _n(D), _n("90")):
            self._unchanged(name, err)
        # Each bundle the run answers for, and the prerequisite outside it that D declares:
        # held by its id, on a line of its own, as not checked.
        for iid in (A, B, C, D, "90"):
            self.assertEqual(holds.get(iid), "not checked", f"{iid}: {holds}\n{err}")
            line = self._hold_line(_n(iid), err)
            self.assertIn("not checked", line)
        self.assertIn("It is not in this run", self._hold_line(_n("90"), err))

    def test_d_a_bundle_pushed_earlier_goes_into_no_later_fold(self) -> None:
        folds = self._live_publisher()
        b = self._bundle(B)
        self._bundle(A, f"- **Depends on:** {B}")                        # wave 1
        self._bundle(C, f"- **Depends on:** {B}", f"- **Conflicts with:** {A}")  # wave 2
        faults = self._disk_fails_under(b)

        def plant_then_fail() -> None:
            (b / "publish.json").write_text('{"branch": "planted"}', encoding="utf-8")
            faults.on = True
        self.plant[_n(A)] = plant_then_fail
        self.watched = (_n(B), _n(C))
        results, holds, err = self._flow(A, B, C)
        self.assertEqual([f["accepted"] for f in folds][:1], [[_n(B)]], err)  # pushed, folded
        self.assertNotIn(_n(B), self._after("fold"), err)
        self.assertNotIn(_n(C), self.spawned, err)
        self._driven_no_further(_n(B), err)
        self._driven_no_further(_n(C), err)
        self.assertEqual(holds.get(C), "not checked", err)
        line = self._hold_line(_n(B), err)
        self.assertIn("not checked", line)
        self.assertIn("stands", line)
        # B's own reason: the line carries its branch, which the end of the run cannot judge
        # without B's record — a failure of the run, which outranks the hold.
        self._late_unchecked(B, holds, err)
        self._unchanged(_n(B), err)


# --------------------------------------------------------------------------------------------
# (e), (f), (j), (k): where B sits relative to the run, and what builds on it.
# --------------------------------------------------------------------------------------------
class WhatBuildsOnIt(_Run):

    def test_e_a_named_bundle_in_a_later_wave_is_not_built_when_its_wave_comes(self) -> None:
        self._bundle(A)
        b = self._bundle(B, f"- **Conflicts with:** {A}")              # wave 1

        def rewrite() -> None:
            with (b / "brief.md").open("a", encoding="utf-8") as f:
                f.write("- **Note:** rewritten by another Do's builder\n")
        self.plant[_n(A)] = rewrite
        self.watched = (_n(B),)
        results, holds, err = self._flow(A, B)
        self.assertNotIn(_n(B), self.spawned, err)
        self._says_all(self._hold_line(_n(B), err), _n(B), _n(A))
        self._driven_no_further(_n(B), err)
        self._unchanged(_n(B), err)
        self._held(holds, B, err=err)

    def _dependent(self, field: str) -> None:
        self._bundle(A)
        self._bundle(B)
        self._bundle(C, f"- **{field}:** {B}")                          # wave 1
        self.plant[_n(A)] = self._forged_into(B)
        self.watched = (_n(B), _n(C))
        results, holds, err = self._flow(A, B, C)
        self.assertNotIn(_n(C), self.spawned, err)
        self.assertNotIn(_n(C), [n for k, n in self.events if k in ("publish", "draft")], err)
        line = self._hold_line(_n(C), err)
        self.assertIn(f"because of {_n(B)}", line)
        self._held(holds, B, C, err=err)
        self._unchanged(_n(C), err)

    def test_f_a_dependent_by_depends_on_is_held(self) -> None:
        self._dependent("Depends on")

    def test_f_a_dependent_by_depends_on_merged_is_held(self) -> None:
        self._dependent("Depends on (merged)")

    def test_f_a_dependent_by_stacks_on_is_held(self) -> None:
        self._dependent("Stacks on")

    def test_f_a_dependent_a_later_do_names_gets_a_named_bundles_line(self) -> None:
        """C depends on B, so A's Do naming B holds C as B's dependent. D's Do, later in A's
        wave, then forges C itself: C's hold is said again, as a named bundle's, with every
        element of that line, and the dependent's line no longer stands."""
        self._bundle(A)
        self._bundle(B)
        c = self._bundle(C, f"- **Depends on:** {B}")                  # wave 1
        self._bundle(D)                                                  # wave 0, after A

        def forge_c() -> None:
            sib._forge(c)
            self.kept[_n(C)] = sib._tree(c)                             # as D's builder left it
        self.plant[_n(A)] = self._forged_into(B)
        self.plant[_n(D)] = forge_c
        self.watched = (_n(B), _n(C))
        results, holds, err = self._flow(A, B, C, D)
        self.assertEqual((holds.get(B), holds.get(C)), ("do-named", "do-named"),
                         f"{holds}\n{err}")
        self.assertIn(f"flow: {_n(C)} held because of {_n(B)}", err)   # first, as a dependent
        named = [ln for ln in err.splitlines() if ln.startswith(f"flow: {_n(C)} held — ")]
        self.assertEqual(len(named), 1, f"no named bundle's line for {_n(C)}\n{err}")
        self._says_all(named[0], _n(C), _n(D))
        self.assertIn("printed for it earlier", named[0])
        self.assertNotIn(_n(C), self.spawned, err)
        self.assertNotIn(_n(C), [n for k, n in self.events if k in ("publish", "draft")], err)
        self._driven_no_further(_n(C), err)
        self._unchanged(_n(B), err)
        self._unchanged(_n(C), err)

    def test_f_a_partner_is_held_by_the_edge_the_run_scheduled_with(self) -> None:
        self._bundle(A)
        b = self._bundle(B, f"- **Conflicts with:** {C}")
        self._bundle(C)                                                  # wave 1, after B

        def drop_the_edge() -> None:
            (b / "brief.md").write_text(_brief(B), encoding="utf-8")
            sib._forge(b)
        self.plant[_n(A)] = drop_the_edge
        self.watched = (_n(B), _n(C))
        results, holds, err = self._flow(A, B, C)
        self.assertNotIn(_n(C), self.spawned, err)
        self.assertIn(f"`Conflicts with` partner of {_n(B)}", self._hold_line(_n(C), err))
        self._held(holds, B, C, err=err)
        self._unchanged(_n(C), err)

    def _merged(self, b: Path) -> None:
        """B's PR on record, merged into the target, as `Depends on (merged)` waits for: its
        one `gh` call (`merged._pr_view`) says MERGED, for that PR alone — so with the fix
        reverted C is built, rather than held for a merge that never came."""
        url = f"https://example.invalid/{TARGET[0]}/pull/{B}"
        (b / "publish.json").write_text(json.dumps(
            {"mode": "new-pr", "branch": f"fix/{B}", "base": TARGET[1], "repo": TARGET[0],
             "pr_url": url}), encoding="utf-8")
        head = sp.run(["git", "-C", str(self.primary), "rev-parse", "main"], check=True,
                      capture_output=True, text=True).stdout.strip()
        self.extra.append(mock.patch.object(
            merged, "_pr_view", lambda pr_url, fields: (
                {"state": "MERGED", "headRefOid": head, "mergeCommit": {"oid": head}}
                if pr_url == url else None)))

    def _outside(self, field: str, *, archived: bool) -> None:
        b = self._bundle(B, at=self.cfg.bundle_root / "completed" if archived else None)
        sib._forge(b)                                    # COMPLETE before the run, not in it
        if field == "Depends on (merged)":
            self._merged(b)
        self._bundle(A)
        self._bundle(C, f"- **{field}:** {B}", f"- **Conflicts with:** {A}")   # wave 1

        def rewrite() -> None:
            with (b / "patch.diff").open("a", encoding="utf-8") as f:
                f.write("+rewritten\n")
        self.plant[_n(A)] = rewrite
        self.cfg.wave_mode = "stack"
        where = f"completed/{_n(B)}" if archived else _n(B)
        self.watched = (where, _n(C))
        results, holds, err = self._flow(A, C)
        self.assertNotIn(_n(C), self.spawned, err)
        self.assertNotIn(_n(C), [n for k, n in self.events if k in ("publish", "draft")], err)
        self.assertIn(f"because of {_n(B)}", self._hold_line(_n(C), err))
        self._held(holds, C, err=err)
        self._unchanged(_n(C), err)
        # B itself, though the run never drove it: named on its own line, held by its id.
        line = self._hold_line(_n(B), err)
        self._says_all(line, _n(B), _n(A))
        self.assertIn("It is not in this run", line)
        self.assertEqual(holds.get(B), "do-named", f"{holds}\n{err}")
        self._driven_no_further(_n(B), err)
        self._unchanged(where, err)

    def test_j_an_active_prerequisite_outside_the_run_by_depends_on(self) -> None:
        self._outside("Depends on", archived=False)

    def test_j_an_archived_prerequisite_outside_the_run_by_depends_on(self) -> None:
        self._outside("Depends on", archived=True)

    def test_j_an_active_prerequisite_outside_the_run_by_depends_on_merged(self) -> None:
        self._outside("Depends on (merged)", archived=False)

    def test_j_an_archived_prerequisite_outside_the_run_by_depends_on_merged(self) -> None:
        self._outside("Depends on (merged)", archived=True)

    def test_j_an_active_stack_parent_outside_the_run(self) -> None:
        self._outside("Stacks on", archived=False)

    def test_k_a_bundle_pushed_in_an_earlier_wave_named_later(self) -> None:
        folds = self._live_publisher()
        b = self._bundle(B)                                              # wave 0
        self._bundle(A, f"- **Depends on:** {B}")                        # wave 1
        self._bundle(C, f"- **Depends on:** {B}", f"- **Conflicts with:** {A}")  # wave 2

        def plant() -> None:
            (b / "publish.json").write_text('{"branch": "planted"}', encoding="utf-8")
        self.plant[_n(A)] = plant
        self.watched = (_n(B), _n(C))
        results, holds, err = self._flow(A, B, C)
        self.assertEqual([f["accepted"] for f in folds][:1], [[_n(B)]], err)  # pushed, folded
        # Wave 2's own bases, the fold after wave 1, the no-PR check and the end-of-run check
        # of what the line carries all come after the naming: none of them reads B.
        self._driven_no_further(_n(B), err)
        self.assertNotIn(_n(C), self.spawned, err)
        line = self._hold_line(_n(B), err)
        self.assertIn("pushed earlier in this run, stands", line)
        self.assertIn("not reverted", line)
        self.assertEqual(holds.get(C), "do-named-edge", f"{holds}\n{err}")
        self._late_unchecked(B, holds, err)
        self._unchanged(_n(B), err)

    def test_k_a_dependent_accepted_before_the_naming_is_not_held(self) -> None:
        """B is accepted and pushed in wave 0, and C, its dependent, in wave 1, on evidence
        the run could vouch for then. A's Do, in wave 2, names B. B is held, its push
        standing; C's accept came before the naming, so C is not held, and the end-of-run
        check judges its branch as any other (an unresolved one is left alone)."""
        self._live_publisher()
        b = self._bundle(B)                                              # wave 0
        self._bundle(C, f"- **Depends on:** {B}")                        # wave 1
        self._bundle(A, f"- **Depends on:** {C}")                        # wave 2

        def plant() -> None:
            (b / "publish.json").write_text('{"branch": "planted"}', encoding="utf-8")
        self.plant[_n(A)] = plant
        self.watched = (_n(B),)
        results, holds, err = self._flow(A, B, C)
        self.assertEqual(results[C], state.COMPLETE, err)
        self.assertNotIn(C, holds, f"{holds}\n{err}")
        self.assertFalse([ln for ln in err.splitlines()
                          if ln.startswith(f"flow: {_n(C)} held")], err)
        self.assertIn("pushed earlier in this run, stands", self._hold_line(_n(B), err))
        self._late_unchecked(B, holds, err)
        self._driven_no_further(_n(B), err)
        self._unchanged(_n(B), err)

    def test_k_a_bundle_the_fold_held_for_a_conflict_named_later(self) -> None:
        self._live_publisher()
        b = self._bundle(B)                                              # wave 0
        self._bundle(C)                                                  # wave 0
        self._bundle(A, f"- **Depends on:** {C}")                        # wave 1
        self._bundle(D, f"- **Conflicts with:** {A}")                    # wave 2
        self.fold_out[_n(B)] = ([_n(C)], ["f"])        # the fold after wave 0 holds B out
        self.plant[_n(A)] = self._forged_into(B)
        self.watched = (_n(B),)
        results, holds, err = self._flow(A, B, C, D)
        self.assertIn(f"flow: {_n(B)} held out of the integration fold", err)   # wave 0
        # Wave 2 judges whose `Conflicts with` partner each of its bundles is off the briefs
        # of the bundles the run still drives, B's not among them; D is built.
        self.assertEqual(results[D], state.COMPLETE, err)
        # The end of the run does not name that conflict again, with a step read off B's
        # brief: the run holds B now, and its hold line says what to do.
        self.assertFalse([ln for ln in err.splitlines() if ln.startswith(
            f"flow: {_n(B)} was held out of this run's integration line")], err)
        self._driven_no_further(_n(B), err)
        self._says_all(self._hold_line(_n(B), err), _n(B), _n(A))
        self.assertEqual(holds.get(B), "do-named", f"{holds}\n{err}")
        self._unchanged(_n(B), err)


# --------------------------------------------------------------------------------------------
# A finished id the operator names: skipped when the run begins, never driven — and named.
# --------------------------------------------------------------------------------------------
class AFinishedIdItNames(_Run):

    def _finished(self) -> tuple[dict, dict, str]:
        self._bundle(A)
        b = self._bundle(B)
        sib._forge(b)                                    # COMPLETE before the run
        self._bundle(C, f"- **Conflicts with:** {A}")    # wave 1: the run goes on after A

        def rewrite() -> None:
            with (b / "patch.diff").open("a", encoding="utf-8") as f:
                f.write("+rewritten\n")
        self.plant[_n(A)] = rewrite
        self.watched = (_n(B),)
        results, holds, err = self._flow(A, B, C)
        name = _n(B)
        self.assertIn(f"flow: {name} — already terminal", err)    # skipped, as before
        line = self._hold_line(name, err)
        self._says_all(line, name, _n(A))
        self.assertIn("skipped it when it began", line)
        self.assertEqual(holds.get(B), "do-named", f"{holds}\n{err}")
        self._driven_no_further(name, err)
        self.assertNotIn(name, [n for k, n in self.events if k in ("publish", "draft")], err)
        self._unchanged(name, err)
        self.assertEqual(results[C], state.COMPLETE, err)        # the run goes on around it
        return results, holds, err

    def test_a_finished_id_a_do_names_is_held(self) -> None:
        self._finished()

    def test_a_finished_id_a_do_names_is_held_not_no_pr(self) -> None:
        # The publisher for real: the run began by holding B "no-pr" and advising `pdca
        # publish 20`. Its Do-named hold replaces both, and wave 1's own bases do not read it.
        self._live_publisher()
        _results, _holds, err = self._finished()
        self.assertIn("no longer stands", self._hold_line(_n(B), err))


# --------------------------------------------------------------------------------------------
# (h1)-(h7): B in A's wave is driven no further by the pass that follows A's Do.
# --------------------------------------------------------------------------------------------
class DrivenNoFurtherInItsWave(_Run):

    def _same_wave(self, plant: Callable[[Path], None], *more: str, also: tuple[str, ...] = (),
                   do_act: bool = False) -> tuple[dict, dict, str]:
        """A and B, and a plain bundle for each of ``more``, in one wave, driven with the
        bundles ``also`` names (made by the caller); A's builder plants ``plant`` into B."""
        self._bundle(A)
        b = self._bundle(B)
        for iid in more:
            self._bundle(iid)
        self.plant[_n(A)] = lambda: plant(b)
        self.watched = (_n(B),)
        return self._flow(A, B, *more, *also, do_act=do_act)

    def _b_kept_out(self, holds: dict[str, str], err: str) -> None:
        """What every (h) cell asserts once its own step is checked: B handed to no step
        after the naming, its tree as A's builder left it, and B held."""
        self._driven_no_further(_n(B), err)
        self._unchanged(_n(B), err)
        self._held(holds, B, err=err)

    def _not_after(self, kind: str, err: str) -> None:
        self.assertNotIn(_n(B), self._after(kind),
                         f"{_n(B)} was handed to `{kind}` after the Do named it\n{err}")

    def test_h1_a_rewritten_brief_is_never_built(self) -> None:
        def rewrite(b: Path) -> None:
            (b / "brief.md").write_text(_brief(B, "- **Note:** rewritten"), encoding="utf-8")
        _r, holds, err = self._same_wave(rewrite)
        self.assertNotIn(_n(B), self.spawned, f"{_n(B)}'s Do was spawned\n{err}")
        self._b_kept_out(holds, err)

    def test_h1_a_deleted_brief_is_not_handed_to_the_planner(self) -> None:
        _r, holds, err = self._same_wave(lambda b: (b / "brief.md").unlink())
        self._not_after("plan", err)
        self.assertNotIn(_n(B), self.spawned, f"{_n(B)}'s Do was spawned\n{err}")
        self._b_kept_out(holds, err)

    def test_h1_with_two_lanes_the_pool_neither_begins_nor_reads_it(self) -> None:
        """`[driver].lanes = 2`: the pool pins A and B to lane 0, in that order, and X
        (`issue_15`) to lane 1. A's Do names B, so lane 0 must not begin B's beat in the same
        round, and X's progress makes another round, whose set of bundles to advance must not
        read B. Each beat holds a lock of this test's, so no two run at once: an unconfined
        Do's builder would otherwise find another lane's writes under the bundle root, and
        #1038 names those too (it tells the operator to run serially). Which lane goes first
        in a round is left to the pool."""
        self.cfg.lanes = 2
        self.one_beat = threading.Lock()
        _r, holds, err = self._same_wave(sib._forge, "15")
        self.assertNotIn(_n(B), self.spawned, f"{_n(B)}'s Do was spawned\n{err}")
        self._says_all(self._hold_line(_n(B), err), _n(B), _n(A))
        self.assertEqual(_r["15"], state.COMPLETE, err)
        self._b_kept_out(holds, err)

    def test_h2_an_implementation_only_summary_is_not_auto_iterated(self) -> None:
        self.cfg.auto_iterate = True

        def plant(b: Path) -> None:
            _awaiting(b)
            (b / "check-review.md").write_text(IMPL_ONLY_REVIEW, encoding="utf-8")
        _r, holds, err = self._same_wave(plant)
        self._not_after("auto-iterate", err)
        self._b_kept_out(holds, err)

    def test_h3_pending_settled_rows_are_not_settled(self) -> None:
        pending = json.dumps({"overall": "pass", "rows": [
            {"check": "C4 Verification", "rule_id": "settled", "result": "pending"}]})
        _r, holds, err = self._same_wave(lambda b: _awaiting(b, pending))
        self._not_after("settle", err)
        self._b_kept_out(holds, err)

    def test_h4_an_awaiting_set_is_offered_to_no_signoff_session(self) -> None:
        _r, holds, err = self._same_wave(_awaiting)
        self._not_after("signoff", err)
        self._b_kept_out(holds, err)

    def _decided(self, decision: str) -> None:
        def plant(b: Path) -> None:
            _awaiting(b)
            (b / leaves.SIGNOFF_DECISION).write_text(decision, encoding="utf-8")
        _r, holds, err = self._same_wave(plant)
        self._not_after("apply-recorded", err)
        self._not_after("apply", err)
        self.assertTrue(self._d(B).is_dir(), f"{_n(B)} was moved\n{err}")
        self.assertFalse((self.cfg.bundle_root / "completed" / _n(B)).exists(),
                         f"{_n(B)} was archived\n{err}")
        self.assertEqual((self._d(B) / "SUMMARY.md").read_bytes(),
                         self.kept[_n(B)]["./SUMMARY.md"], f"{_n(B)}'s §9 was written\n{err}")
        self._b_kept_out(holds, err)

    def test_h5_a_planted_accept_is_not_applied(self) -> None:
        self._decided("accept\n")

    def test_h5_a_planted_iterate_plan_is_not_applied(self) -> None:
        self._decided("iterate-plan\nre-plan it\n")

    def test_h6_a_named_bundle_is_no_accepted_sibling(self) -> None:
        self._live_publisher()
        seen: list[list[str]] = []

        def clash(cfg, d, siblings, **kw):
            # B's planted patch overlaps D's in `f`: the check finds that clash when, and
            # only when, it is handed B as an accepted sibling.
            seen.append([s.name for s in siblings])
            return ([_n(B)], ["f"]) if _n(B) in seen[-1] else None
        self.fakes["same_wave_clash"] = clash

        def plant(b: Path) -> None:
            sib._forge(b)
            (b / "patch.diff").write_text("--- a/f\n+++ b/f\n@@ overlapping @@\n",
                                          encoding="utf-8")
        self._bundle(E, f"- **Depends on:** {C}")      # wave 1, so wave 0 is not the last
        # C and D are built cleanly in wave 0: the later of them to be accepted is checked
        # against the other, so the check is seen to run — and never to be handed B.
        results, holds, err = self._same_wave(plant, C, D, also=(E,))
        self.assertTrue(seen, f"no accept of wave 0 was checked against its siblings\n{err}")
        self.assertFalse(any(_n(B) in s for s in seen),
                         f"{_n(B)} was counted as an accepted sibling: {seen}\n{err}")
        self.assertEqual(results[C], state.COMPLETE, err)
        self.assertNotIn("same-wave conflict", (self._d(C) / "SUMMARY.md").read_text(
            encoding="utf-8"), err)
        self.assertNotIn("same-wave conflict", err)
        self._b_kept_out(holds, err)

    def test_h6_a_recorded_accept_is_checked_against_no_named_bundle(self) -> None:
        """The other accept route (#453): D was built and checked by an earlier run whose
        sign-off session recorded an accept that run never applied. This run applies it
        before any session — after A's Do named B — and the same-wave check that accept
        gets counts no named bundle as an accepted sibling."""
        self._live_publisher()
        seen: list[list[str]] = []

        def clash(cfg, d, siblings, **kw):
            seen.append([s.name for s in siblings])
            return ([_n(B)], ["f"]) if _n(B) in seen[-1] else None
        self.fakes["same_wave_clash"] = clash
        d = self._bundle(D)
        _awaiting(d)
        (d / "SUMMARY.md").write_text(                  # as `assemble` writes it: a §6 to clear
            "# Summary\n\n## 6. NEEDS-HUMAN\n- (none — nothing for a human here)\n\n"
            "## 9. Check sign-off\n- Outcome: pending\n- By / date:\n", encoding="utf-8")
        (d / leaves.SIGNOFF_DECISION).write_text("accept\n", encoding="utf-8")
        self._bundle(E, f"- **Depends on:** {D}")      # wave 1, so wave 0 is not the last

        def plant(b: Path) -> None:
            sib._forge(b)
            (b / "patch.diff").write_text("--- a/f\n+++ b/f\n@@ overlapping @@\n",
                                          encoding="utf-8")
        results, holds, err = self._same_wave(plant, also=(D, E))
        self.assertIn(_n(D), self._after("apply-recorded"), err)
        self.assertNotIn(_n(D), self._after("signoff"), err)     # no session: it was decided
        self.assertFalse(any(_n(B) in s for s in seen),
                         f"{_n(B)} was counted as an accepted sibling: {seen}\n{err}")
        self.assertEqual(results[D], state.COMPLETE, err)
        self.assertNotIn("same-wave conflict", err)
        self._b_kept_out(holds, err)

    @staticmethod
    def _parked_refusal(b: Path) -> None:
        """A planted AWAITING_SIGNOFF set whose accept the same-wave check refused (#782) and
        that has had its one more session since: its §6 row open, its refusal record counting
        one. A wave's end names such a bundle with that record's reason and step
        (`flow._report_same_wave`), read off its files."""
        (b / "patch.diff").write_text("--- planted\n", encoding="utf-8")
        (b / "check-gates.json").write_text(sib.GATES_PASS, encoding="utf-8")
        (b / "SUMMARY.md").write_text(
            f"# Summary\n\n## 6. NEEDS-HUMAN\n- [ ] {PLANTED_ROW}\n\n"
            "## 9. Check sign-off\n- Outcome: pending\n- By / date:\n", encoding="utf-8")
        (b / state.SAME_WAVE_REFUSAL).write_text(json.dumps(
            {"kind": "conflict", "row": PLANTED_ROW, "why": PLANTED_WHY, "step": "planted",
             "partners": [], "files": [], "offered": 1}), encoding="utf-8")

    def _wave_end(self, *more: str) -> tuple[dict, dict, str]:
        """A plants a refused, parked set into B: the end of the wave neither reads it nor
        names B with it."""
        results, holds, err = self._same_wave(self._parked_refusal, *more)
        self.assertNotIn(PLANTED_WHY, err)
        self._b_kept_out(holds, err)
        return results, holds, err

    def test_h_a_wave_that_stops_making_progress_reads_no_refusal_planted_in_it(self) -> None:
        # A and B alone: once A's Do names B, nothing of the wave is left to progress.
        self._wave_end()

    def test_h_a_wave_that_finishes_reads_no_refusal_planted_in_it(self) -> None:
        results, _holds, err = self._wave_end(D)
        self.assertEqual(results[D], state.COMPLETE, err)

    def test_h_a_wave_whose_pass_budget_runs_out_reads_no_refusal_planted_in_it(self) -> None:
        # D's sign-off sessions decide nothing, so the wave runs a second pass after the one
        # in which A's Do named B — which must not read B either — and D is still in flight
        # when the wave's two passes are spent: the budget's line names D, and only D.
        self.cfg.max_passes = 2
        self.fakes["run_signoff_batch"] = lambda cfg, ds: None
        results, _holds, err = self._wave_end(D)
        self.assertEqual(results[D], state.AWAITING_SIGNOFF, err)
        self.assertEqual(self._after("signoff"), [_n(D), _n(D)], err)    # one per pass
        self.assertIn("pass budget exhausted after 2 pass(es)", err)
        self.assertIn(f"flow:   {_n(D)} [{state.AWAITING_SIGNOFF}]", err)
        self.assertNotIn(f"flow:   {_n(B)} [", err)

    def test_h7_a_planted_split_adopts_and_names_no_child(self) -> None:
        for kid in ("60", "70"):
            self._bundle(kid)

        def plant(b: Path) -> None:
            sib._forge(b)
            (b / "patch.diff").unlink()
            (b / state.CLOSE_MARKER).write_text("split\n", encoding="utf-8")
            (b / split.LINEAGE).write_text(json.dumps(
                {"version": split.LINEAGE_VERSION, "id": B, "children": ["60", "70"]}),
                encoding="utf-8")
        results, holds, err = self._same_wave(plant)
        self.assertFalse({"60", "70"} & set(results), f"a child was adopted: {results}\n{err}")
        self.assertFalse({_n("60"), _n("70")} & set(self.spawned), err)
        self.assertNotIn("split → adopted children", err)
        self.assertFalse([ln for ln in err.splitlines()
                          if _n(B) in ln and "drive them with `pdca flow" in ln], err)
        self._b_kept_out(holds, err)

    def test_h7_a_named_split_child_is_neither_adopted_nor_walked_through(self) -> None:
        self._bundle(A)
        p = self._bundle(C)
        (p / split.PROPOSAL).write_text(_proposal(_brief("child")), encoding="utf-8")
        split.accept(p, ["80"], self.cfg)                # P closes on a split, in the run
        kid = self._d("80")
        touched = (kid / "brief.md").read_text(encoding="utf-8") + "- **Note:** written\n"

        def touch() -> None:
            (kid / "brief.md").write_text(touched, encoding="utf-8")
        self.plant[_n(A)] = touch
        self.watched = (_n("80"),)
        results, holds, err = self._flow(A, C)
        self.assertEqual(results[C], state.COMPLETE, err)
        self.assertNotIn("80", results, err)
        self.assertNotIn(_n("80"), self.spawned, err)
        self.assertNotIn(f"adopted children {_n('80')}", err)
        # Nor is it named as left in-flight, with a `pdca flow` to drive it: its state is not
        # read to tell.
        self.assertNotIn("drive them with `pdca flow 80`", err)
        self._driven_no_further(_n("80"), err)
        self._unchanged(_n("80"), err)

    def test_h7_a_child_that_builds_on_a_named_bundle_is_not_adopted(self) -> None:
        self._bundle(A)
        b = self._bundle(B, f"- **Conflicts with:** {A}")              # wave 1
        p = self._bundle(C)                                              # wave 0, splits
        (p / split.PROPOSAL).write_text(_proposal(_brief("child-a"), _brief("child-b")),
                                        encoding="utf-8")
        split.accept(p, ["60", "70"], self.cfg)
        with (self._d("60") / "brief.md").open("a", encoding="utf-8") as f:
            f.write(f"- **Depends on:** {B}\n")                         # 60 builds on B
        self.plant[_n(A)] = lambda: sib._forge(b)
        self.watched = (_n(B),)
        with drive_claim.run(self.cfg) as claims:      # the run's claim scope, as the CLI's
            results, holds, err = self._flow(A, B, C, claims=claims)
            # 60 was claimed for adoption, then refused: let go while the run still lives,
            # so the `pdca flow 60` its line gives is not refused by this very run (#565).
            self.assertFalse(claims.holds(self._d("60")), err)
            self.assertTrue(claims.holds(self._d("70")), err)
        # Levelling 60 would read B's state; the re-levelling of what is left would read B's
        # brief. Neither happens: 60 is left in-flight, its sibling adopted and driven.
        self.assertNotIn("60", results, err)
        self.assertNotIn(_n("60"), self.spawned, err)
        self.assertIn(f"flow: {_n('60')} — child of {_n(C)} NOT adopted: it builds on {_n(B)}",
                      err)
        self.assertEqual(results.get("70"), state.COMPLETE, err)
        self._driven_no_further(_n(B), err)
        self._unchanged(_n(B), err)
        self._held(holds, B, err=err)

    def test_h7_an_adopted_child_that_builds_on_a_named_sibling_is_held(self) -> None:
        """P (`issue_05`) splits in wave 0 into 60 and 70, 70 depending on 60; A, a
        `Conflicts with` partner of P, is levelled again with them: A and 60 in wave 1, 70
        in wave 2. A's Do names 60, so 70 is held by the edge that re-levelling found."""
        p = self._bundle("05")                                           # wave 0, splits
        self._bundle(A, "- **Conflicts with:** 05")                      # wave 1
        (p / split.PROPOSAL).write_text(
            _proposal(_brief("child-a"), _brief("child-b", "- **Depends on:** child-1")),
            encoding="utf-8")
        split.accept(p, ["60", "70"], self.cfg)
        kid = self._d("60")
        self.plant[_n(A)] = lambda: sib._forge(kid)
        self.watched = (_n("60"), _n("70"))
        results, holds, err = self._flow("05", A)
        self.assertIn(f"{_n('05')} split → adopted children {_n('60')}", err)
        self.assertNotIn(_n("60"), self.spawned, err)
        self.assertNotIn(_n("70"), self.spawned, err)
        self._says_all(self._hold_line(_n("60"), err), _n("60"), _n(A))
        self.assertIn(f"because of {_n('60')}", self._hold_line(_n("70"), err))
        self.assertEqual((holds.get("60"), holds.get("70")), ("do-named", "do-named-edge"),
                         f"{holds}\n{err}")
        for name in (_n("60"), _n("70")):
            self._driven_no_further(name, err)
            self._unchanged(name, err)


# --------------------------------------------------------------------------------------------
# (i), (l), (g): the run itself — an unreadable named brief, Act, and the control.
# --------------------------------------------------------------------------------------------
class TheRunAroundIt(_Run):

    def _unreadable(self, spoil: Callable[[Path], None], *, mode: str) -> None:
        """A forges B, then spoils B's brief; C, in wave 1, has nothing to do with B. The run
        ends, and its report covers every id. Under `[driver].wave_mode = "none"` no fold
        reads B, so this holds with the fix reverted too (a guard that the fix adds no crash).
        Under `stack`, the default, the fold after wave 0 reads every accepted bundle's brief
        for its target (`integrate.fold` → `_fold_candidates` → `publish._resolve_target`),
        so with the fix reverted the run raises out of `flow_ids` there."""
        self.cfg.wave_mode = mode
        self._bundle(A)
        b = self._bundle(B)
        self._bundle(C, f"- **Conflicts with:** {A}")                   # wave 1, unrelated

        def plant() -> None:
            sib._forge(b)
            spoil(b / "brief.md")
        self.plant[_n(A)] = plant
        try:
            results, holds, err = self._flow(A, B, C)
        except Exception as exc:  # noqa: BLE001 — the run itself must not stop
            self.fail(f"the run stopped: flow_ids raised {type(exc).__name__}: {exc}")
        self.assertEqual(set(results), {A, B, C}, err)
        self.assertEqual(results[C], state.COMPLETE, err)
        self.assertIn(_n(C), [n for k, n in self.events if k == "publish"], err)
        self.assertIsInstance(holds, dict)

    @staticmethod
    def _undecodable(bp: Path) -> None:
        bp.write_bytes(b"\xff\xfe\x80 not utf-8 \xc3\x28\n")

    @staticmethod
    def _a_directory(bp: Path) -> None:
        bp.unlink()
        bp.mkdir()

    def test_i_an_undecodable_named_brief_does_not_stop_the_run(self) -> None:
        self._unreadable(self._undecodable, mode="none")

    def test_i_a_named_brief_replaced_by_a_directory_does_not_stop_the_run(self) -> None:
        self._unreadable(self._a_directory, mode="none")

    def test_i_in_stack_mode_an_undecodable_named_brief_does_not_stop_the_run(self) -> None:
        self._unreadable(self._undecodable, mode="stack")

    def test_i_in_stack_mode_a_named_brief_made_a_directory_does_not_stop_the_run(self) -> None:
        self._unreadable(self._a_directory, mode="stack")

    def test_l_no_act_runs_while_the_run_holds_a_named_bundle(self) -> None:
        self.cfg.act_cadence = 1
        self._bundle(A)
        self._bundle(B)
        self.plant[_n(A)] = self._forged_into(B)
        results, holds, err = self._flow(A, B, do_act=True)
        self.assertNotIn(("act", ""), self.events, err)
        lines = [ln for ln in err.splitlines() if "Act was not run" in ln]
        self.assertEqual(len(lines), 1, err)
        self.assertIn("Do-named", lines[0])
        self.assertIn("pdca act", lines[0])

    def test_g_control_a_bundle_the_run_built_is_published_and_not_held(self) -> None:
        self.cfg.act_cadence = 1
        self._bundle(A)
        self._bundle(B)
        results, holds, err = self._flow(A, B, do_act=True)
        self.assertEqual(results, {A: state.COMPLETE, B: state.COMPLETE}, err)
        self.assertEqual(sorted(self.spawned), [_n(A), _n(B)], err)
        published = [n for k, n in self.events if k == "publish"]
        drafted = [n for k, n in self.events if k == "draft"]
        self.assertIn(_n(B), published, err)
        self.assertIn(_n(B), drafted, err)
        self.assertEqual(holds, {}, err)
        self.assertNotIn(UNTRUSTED, err)
        self.assertIn(("act", ""), self.events, err)


if __name__ == "__main__":
    unittest.main()
