"""A Check leaf the harness cannot confine is refused, or §6 says it ran unconfined (#982).

A reviewer or advisory re-runs the bundle's untrusted tests. A claude or codex one runs under the
harness's policy or not at all (#936, #981). Any other (gemini, ``generic``, a family of the
instance's own) used to run with everything the operator can read, and nothing in the bundle said
so. Now, for the reviewer AND an advisory:

* ``Refused`` (a): with no ``[leaves.sandbox] posture_reason`` the leaf is not spawned, and that is
  filed as a refused claude leaf is;
* ``Accepted`` (b): with one it runs as before, and §6 holds one open row about it;
* ``Record`` (c): that row is told from a record written before the spawn, so nothing configured
  or refused later changes it, and a leaf no record can be written for is not spawned;
* ``Confined`` (d): a leaf the harness confines runs as before and gets no row;
* ``DoctorRow`` (e): ``pdca doctor`` says beforehand what Check will do.

Each bundle starts at BUILT and ``driver.run_issue`` runs the real Check. Only the vendor's CLI is
faked, at ``progress.run_with_heartbeat``, which gets the final argv: the judging, the record, the
retry loop, the harvest and the §6 row are production code. Nothing this change adds is imported,
so with it reverted every cell still loads and fails on an assertion.

    cd template && PYTHONPATH=src python3 -m unittest tests.test_unconfined_check_leaf
"""

from __future__ import annotations

import importlib.util
import io
import json
import os
import shutil
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from pdca_harness import (assemble, autoiterate, doctor, driver, flow, gates, leaves, signoff,
                          state)
from pdca_harness.config import Config, LeafConfig

# A codex leaf is tried on the fake `codex` of its own suite, never on the host's (#981).
_SPEC = importlib.util.spec_from_file_location(
    "codex_check_leaf_cells", Path(__file__).with_name("test_codex_check_leaf_confine.py"))
_codex_cells = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_codex_cells)

SITES = ("review", "advisory")
#: One leaf per kind of family the harness has no confinement for, with its argv.
UNCONFINED = {"gemini": ["gemini", "-p"], "generic": ["review-cli", "--json"],
              "acme": ["acme-review"]}
CLAUDE = ["claude", "-p"]
CODEX = ["codex", "exec", "--sandbox", "workspace-write", "--skip-git-repo-check"]
REASON = "the lens runs on a throwaway VM; see ADR-x"
LATER = "we now accept it for the network grant"
RAN, UNKNOWN = "ran unconfined", "confinement is not known"
#: The records, spelled here: their names in the bundle are part of the contract.
RECORDS = "check-unconfined-*.json"
REVIEWER_RECORD = "check-unconfined-review.json"


def _advisory_record(leaf_id: str) -> str:
    return f"check-unconfined-advisory-{leaf_id}.json"


class _Check(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(os.path.realpath(tempfile.mkdtemp(prefix="pdca-982-")))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        home, codex_home, fakes = (self.tmp / n for n in ("home", "codex-home", "bin"))
        for made in (home, codex_home, fakes):
            made.mkdir()
        _codex_cells.fake_codex(fakes)
        # A fake home, and nothing in the flow's environment that refuses a confined leaf.
        self.enterContext(mock.patch.dict(os.environ, {
            "PATH": f"{fakes}{os.pathsep}{os.environ.get('PATH', os.defpath)}",
            "HOME": str(home), "CODEX_HOME": str(codex_home)}, clear=True))
        self.enterContext(mock.patch("pwd.getpwuid", return_value=mock.Mock(
            pw_dir=str(home), pw_shell="/bin/sh")))
        self.cfg = Config(
            root=self.tmp, bundle_root=self.tmp / "results", process_dir=self.tmp / "process",
            templates_dir=self.tmp / "templates", default_branch="main",
            tracker_system="github", tracker_url="", issue_id_example="#1",
            builder=LeafConfig(mode="stub", family="claude"),
            reviewer=LeafConfig(mode="stub", family="codex"))
        self.err = io.StringIO()
        self.does: dict[str, str] = {}            # leaf id → what its CLI does; "ok" when unset
        self.writes = "ok\n"
        self.spawned: list[tuple[str, list[str], list[str]]] = []   # (leaf, argv, records then)
        self.n = 0

    # ---- the setup -----------------------------------------------------------------------------
    def leaf(self, site: str, family: str, argv: list[str] | None = None) -> str:
        """Configure one Check leaf at ``site``, the other one a stub or none; return its id."""
        argv = list(argv or UNCONFINED[family])
        self.cfg.reviewer = LeafConfig(mode="stub", family="codex")
        self.cfg.advisory_leaves = []
        if site == "review":
            self.cfg.reviewer = LeafConfig(mode="command", family=family, argv=argv)
            return "reviewer"
        self.cfg.advisory_leaves = [self.spec("lens", family, argv)]
        return "lens"

    @staticmethod
    def spec(leaf_id: str, family: str, argv: list[str] | None = None) -> dict:
        return {"id": leaf_id, "mode": "command", "family": family,
                "argv": list(argv or UNCONFINED[family])}

    def built(self, *, hint: str = "likely-fix", notes: str = "# notes\n") -> Path:
        self.n += 1
        d = self.cfg.bundle(f"982{self.n}")
        d.mkdir(parents=True)
        return self.rebuilt(d, hint=hint, notes=notes)

    def rebuilt(self, d: Path, *, hint: str = "likely-fix", notes: str = "# notes\n") -> Path:
        (d / "brief.md").write_text(
            f"- **Slug:** x\n- **Defect:** x\n- **Disposition hint:** {hint}\n", encoding="utf-8")
        (d / "patch.diff").write_text("--- a\n+++ b\n", encoding="utf-8")
        (d / "build-notes.md").write_text(notes, encoding="utf-8")
        self.assertEqual(state.state(d), state.BUILT)
        return d

    def cli(self, argv, *, cwd, label, **_kw):
        """The vendor's CLI. It notes what the bundle held when it started."""
        what, name = label.rsplit(" ", 1)
        leaf = "reviewer" if what == "Check review" else what.removeprefix("Advisory ")
        held = sorted(p.name for p in self.cfg.bundle_root.joinpath(name).glob(RECORDS))
        self.spawned.append((leaf, list(argv), held))
        how = self.does.get(leaf, "ok")
        if how == "killed":
            raise KeyboardInterrupt
        if how == "fails":
            return 1, "boom\n", True
        if how == "ok":
            artifact = "check-review.md" if leaf == "reviewer" else f"check-advisory-{leaf}.md"
            (Path(cwd) / artifact).write_text(self.writes, encoding="utf-8")
        return 0, "", True

    def drive(self, d: Path, call=None):
        """Run the bundle to its next halt, or ``call``, with the vendor's CLI faked."""
        with mock.patch.object(leaves.progress, "run_with_heartbeat", self.cli), \
                redirect_stderr(self.err), redirect_stdout(io.StringIO()):
            return call() if call else driver.run_issue(d, self.cfg)

    def checked(self, d: Path | None = None) -> Path:
        d = d or self.built()
        self.spawned.clear()
        self.assertEqual(self.drive(d), state.AWAITING_SIGNOFF, self.err.getvalue())
        return d

    def killed(self, leaf: str) -> Path:
        """A fresh bundle whose Check dies while ``leaf`` runs: it is left at CHECKED."""
        d = self.built()
        self.does[leaf] = "killed"
        with self.assertRaises(KeyboardInterrupt):
            self.drive(d)
        self.does.clear()
        self.assertEqual(state.state(d), state.CHECKED)
        return d

    # ---- what the bundle says ------------------------------------------------------------------
    @staticmethod
    def open(d: Path) -> list[str]:
        return signoff.open_needs_human(d / "SUMMARY.md")

    def rows(self, d: Path) -> list[str]:
        """Every open §6 row about a leaf's confinement."""
        return [row for row in self.open(d) if RAN in row or UNKNOWN in row]

    def one(self, d: Path, *says: str) -> str:
        rows = self.rows(d)
        self.assertEqual(len(rows), 1, self.open(d))
        for text in says:
            self.assertIn(text, rows[0])
        return rows[0]

    def ids(self) -> list[str]:
        return [leaf for leaf, _argv, _held in self.spawned]

    def refused(self, d: Path, leaf: str, *says: str) -> None:
        """``leaf`` was not spawned, and that is filed as #936's refusal is."""
        self.assertNotIn(leaf, self.ids(), "spawned")
        review = leaf == "reviewer"
        log = d / (state.REVIEW_ERROR_LOG if review else f"check-advisory-{leaf}.error.log")
        artifact = d / ("check-review.md" if review else f"check-advisory-{leaf}.md")
        self.assertTrue(state.leaf_ran_and_failed(log), "no settled error log")
        self.assertEqual(assemble.leaf_status(artifact.read_text(encoding="utf-8")),
                         assemble.LEAF_STATUS_STARTUP)
        text = log.read_text(encoding="utf-8")
        for what in ("did NOT spawn the leaf", *says):
            self.assertIn(what, text)
        if (d / "SUMMARY.md").exists():
            self.assertTrue(any("leaf did not run" in row for row in self.open(d)), self.open(d))

    @staticmethod
    def records(d: Path) -> list[str]:
        return sorted(p.name for p in d.glob(RECORDS))


class Refused(_Check):
    def test_with_no_reason_the_leaf_is_not_spawned(self) -> None:
        for family in UNCONFINED:
            for site in SITES:
                with self.subTest(family=family, site=site):
                    leaf = self.leaf(site, family)
                    d = self.checked()
                    self.refused(d, leaf, f'family "{family}"', "claude or codex leaf",
                                 "[leaves.sandbox] posture_reason")
                    self.assertEqual((self.rows(d), self.records(d)), ([], []))

    def test_a_reason_that_is_no_text_is_none(self) -> None:
        for reason in ("", "  \n", 5, True, None):
            with self.subTest(reason=reason):
                self.cfg.leaf_posture_reason = reason
                leaf = self.leaf("review", "gemini")
                self.refused(self.checked(), leaf, "posture_reason")

    def test_a_reason_accepts_no_leaf_the_harness_refuses_to_confine(self) -> None:
        # The harness has a policy for these two; it cannot put it on this argv, or in this flow.
        self.cfg.leaf_posture_reason = REASON
        for family, argv, env, says in (
                ("claude", ["npx", "claude", "-p"], {}, '"npx"'),
                ("", ["my-reviewer"], {}, '"my-reviewer"'),
                ("claude", CLAUDE, {"NODE_OPTIONS": "--require=/x"}, "`NODE_OPTIONS`"),
                ("generic", CLAUDE, {"NODE_OPTIONS": "--require=/x"}, "`NODE_OPTIONS`"),
                ("codex", ["codex", "exec", "--yolo"], {}, "--yolo")):
            for site in SITES:
                with self.subTest(argv=argv, env=env, site=site), mock.patch.dict(os.environ, env):
                    leaf = self.leaf(site, family, argv)
                    d = self.checked()
                    self.refused(d, leaf, says)
                    self.assertEqual((self.rows(d), self.records(d)), ([], []))

    def test_vendor_complement_makes_no_second_pick(self) -> None:
        self.cfg.advisory_selection = {"mode": "vendor-complement"}
        self.cfg.advisory_leaves = [self.spec("other", "gemini"), self.spec("own", "claude", CLAUDE)]
        d = self.built()
        leaves._record_loop_attempt(d, 1, LeafConfig(mode="command", family="codex", argv=["x"]),
                                    self.cfg)
        self.checked(d)
        self.refused(d, "other", 'family "gemini"')
        self.assertEqual(self.spawned, [])

    def test_a_leaf_that_is_a_stub_or_is_never_reached_is_neither(self) -> None:
        self.cfg.dependency_halt = True
        self.cfg.doctor_checks = [{"id": "protoc", "cmd": "false", "hint": "install it"}]
        for why, built in (("close", {"hint": "duplicate"}), ("halt", {
                "notes": "NEEDS-HUMAN external dependency: protoc — not here\n"}), ("stub", {})):
            for reason in ("", REASON):
                with self.subTest(why=why, reason=reason):
                    self.cfg.leaf_posture_reason = reason
                    self.leaf("review", "gemini")
                    if why == "stub":
                        self.cfg.reviewer.mode = "stub"
                    d = self.checked(self.built(**built))
                    self.assertEqual((self.spawned, self.rows(d), self.records(d)), ([], [], []))
                    self.assertFalse((d / state.REVIEW_ERROR_LOG).exists())


class Accepted(_Check):
    def setUp(self) -> None:
        super().setUp()
        self.cfg.leaf_posture_reason = REASON

    def test_the_leaf_runs_as_before_and_section_6_says_so(self) -> None:
        for family, argv in UNCONFINED.items():
            for site in SITES:
                with self.subTest(family=family, site=site):
                    leaf = self.leaf(site, family)
                    d = self.checked()
                    self.assertEqual([(i, a) for i, a, _ in self.spawned], [(leaf, argv)])
                    self.one(d, RAN, f'(family "{family}")', json.dumps(REASON),
                             "Check's reviewer" if site == "review" else 'Check\'s advisory "lens"')
                    self.assertFalse(any("leaf did not run" in row for row in self.open(d)))

    def test_a_scoped_family_keeps_its_flag_and_its_grant(self) -> None:
        self.cfg.families = {"acme": {"settings_scope_argv": ["--setting-sources", "project"]}}
        self.cfg.leaf_unsandboxed_commands = ["docker *"]
        for site in SITES:
            with self.subTest(site=site):
                self.leaf(site, "acme")
                self.one(self.checked(), RAN)
                self.assertEqual(self.spawned[0][1], ["acme-review", "--setting-sources", "project"])

    def test_a_gemini_leaf_that_names_claude_code_is_one_like_any_other(self) -> None:
        for reason in (REASON, ""):
            with self.subTest(reason=reason):
                self.cfg.leaf_posture_reason = reason
                self.err = io.StringIO()
                leaf = self.leaf("review", "gemini", CLAUDE)
                d = self.checked()
                self.assertEqual(self.err.getvalue().count('set `family = "claude"`'), 1)
                if reason:
                    self.one(d, RAN, '"gemini"')
                else:
                    self.refused(d, leaf, 'family "gemini"')

    def test_each_leaf_has_its_own_row_one_at_a_time_or_together(self) -> None:
        # Ids an operator may choose: a driver's note's, the reviewer's, and names a file would
        # end on or that a pattern would read.
        ids = ["reviewer", "review", "decorrelation", "lens.error.log", "a.json", "[x]*", "é b"]
        for width in (1, 0):
            with self.subTest(width=width):
                self.cfg.check_leaf_concurrency = width
                self.leaf("review", "gemini")
                self.cfg.advisory_leaves = [self.spec(i, "generic") for i in ids]
                d = self.checked()
                self.assertEqual(len(self.spawned), 1 + len(ids))
                rows = self.rows(d)
                self.assertEqual(len(rows), 1 + len(ids), rows)
                self.assertEqual(sum("Check's reviewer (" in row for row in rows), 1, rows)
                for i in ids:
                    named = f"advisory {json.dumps(i, ensure_ascii=False)} ("
                    self.assertEqual(sum(named in row for row in rows), 1, (i, rows))

    def test_a_leaf_that_failed_or_filed_nothing_ran_all_the_same(self) -> None:
        for how in ("fails", "files nothing"):
            for site in SITES:
                with self.subTest(how=how, site=site):
                    leaf = self.leaf(site, "gemini")
                    self.does = {leaf: how}
                    self.one(self.checked(), RAN)
                    self.assertEqual(self.ids(), [leaf])

    def test_an_interactive_reviewer_is_told_too(self) -> None:
        self.leaf("review", "gemini")
        self.cfg.reviewer.interactive = True
        real, sessions = leaves.subprocess.run, []

        def run(argv, *args, **kw):
            if argv[:1] != ["gemini"]:
                return real(argv, *args, **kw)
            sessions.append(argv)
            (Path(kw["cwd"]) / "check-review.md").write_text("ok\n", encoding="utf-8")
            return mock.Mock(returncode=0)
        with mock.patch.object(leaves.subprocess, "run", run):
            self.one(self.checked(), RAN)
        self.assertEqual(len(sessions), 1)

    def test_the_row_asks_for_no_rebuild_stops_none_and_is_not_deferred(self) -> None:
        self.cfg.auto_iterate = True
        self.leaf("advisory", "gemini")
        d = self.checked()
        items = [i for i in assemble.collect_needs_human(d, self.cfg) if RAN in i.text]
        self.assertEqual([(i.kind, i.no_verdict) for i in items], [(assemble.HUMAN, True)])
        self.assertFalse(autoiterate.eligible(assemble.collect_needs_human(d, self.cfg)))
        self.writes = "- NEEDS-HUMAN [impl] — off-by-one at src/x.py:12\n"
        d = self.checked()
        self.one(d, RAN)
        fired = self.drive(d, lambda: flow._maybe_auto_iterate(
            self.cfg, d, by="t", today="2026-01-01", apply_now=False))
        self.assertTrue(fired)
        ledger = d / autoiterate.DEFERRED_FILE
        self.assertNotIn(RAN, ledger.read_text(encoding="utf-8") if ledger.exists() else "")


class Record(_Check):
    def setUp(self) -> None:
        super().setUp()
        self.cfg.leaf_posture_reason = REASON

    def _confined(self) -> None:
        """The same two leaves, now ones the harness confines, and no reason left."""
        self.cfg.leaf_posture_reason = ""
        if self.cfg.reviewer.mode == "command":
            self.cfg.reviewer = LeafConfig(mode="command", family="claude", argv=list(CLAUDE))
        self.cfg.advisory_leaves = [self.spec(s["id"], "claude", CLAUDE)
                                    for s in self.cfg.advisory_leaves]

    def test_it_is_there_before_the_leaf_starts(self) -> None:
        for site, name in (("review", REVIEWER_RECORD), ("advisory", _advisory_record("lens"))):
            with self.subTest(site=site):
                self.leaf(site, "gemini")
                d = self.checked()
                self.assertEqual(self.spawned[0][2], [name])
                self.assertEqual(state.evidence_owners(name), {state.OWNER_CHECK})
                self.assertNotIn(name, [p.name for p in d.glob("check-advisory-*.md")])

    def test_a_later_configuration_changes_no_row(self) -> None:
        for site in SITES:
            with self.subTest(site=site):
                self.leaf(site, "gemini")
                self.cfg.leaf_posture_reason = REASON
                d = self.checked()
                row = self.one(d, RAN)
                for change in (lambda: setattr(self.cfg, "leaf_posture_reason", LATER),
                               lambda: setattr(self.cfg, "leaf_posture_reason", ""),
                               lambda: self.leaf(site, "acme"), self._confined):
                    change()
                    assemble.assemble_summary(d, self.cfg)
                    self.assertEqual(self.rows(d), [row])

    def test_a_leaf_killed_mid_run_keeps_its_row_when_the_resume_refuses_it(self) -> None:
        for site in SITES:
            with self.subTest(site=site):
                self.cfg.leaf_posture_reason = REASON
                leaf = self.leaf(site, "gemini")
                d = self.killed(leaf)
                self.cfg.leaf_posture_reason = ""
                self.checked(d)
                self.refused(d, leaf, "posture_reason")
                self.one(d, RAN, json.dumps(REASON))

    def test_a_resume_keeps_the_row_of_a_leaf_it_skips_or_runs_confined(self) -> None:
        self.leaf("review", "gemini")
        self.cfg.advisory_leaves = [self.spec("lens", "generic")]
        d = self.killed("lens")          # the reviewer had filed its review by then
        self._confined()
        self.checked(d)
        self.assertEqual(self.ids(), ["lens"])
        self.assertIn("--setting-sources", self.spawned[0][1])
        rows = self.rows(d)
        self.assertEqual(len(rows), 2, rows)
        for text in ("Check's reviewer (", 'advisory "lens" ('):
            self.assertEqual(sum(text in row for row in rows), 1, rows)

    def test_a_leaf_run_unconfined_again_has_one_row_with_the_reason_in_force_then(self) -> None:
        leaf = self.leaf("advisory", "gemini")
        d = self.killed(leaf)
        self.cfg.leaf_posture_reason = LATER
        self.checked(d)
        self.assertNotIn(REASON, self.one(d, RAN, json.dumps(LATER)))

    def test_a_leaf_no_record_can_be_written_for_is_not_spawned(self) -> None:
        # Resumed, so that what stands in the record's place is not cleared for a fresh Check.
        for site, name in (("review", REVIEWER_RECORD), ("advisory", _advisory_record("lens"))):
            with self.subTest(site=site):
                leaf = self.leaf(site, "gemini")
                d = self.built()
                with redirect_stderr(self.err):
                    gates.run_gates(d, self.cfg)
                (d / name / "in the way").mkdir(parents=True)
                self.checked(d)
                self.refused(d, leaf, name)
                self.one(d, UNKNOWN)

    def test_one_that_cannot_be_read_says_its_leafs_confinement_is_not_known(self) -> None:
        for text in ("", "{", "[]", '{"family": "gemini"}', '{"family": 3, "posture_reason": "x"}',
                     '{"family": "gemini", "posture_reason": null}'):
            for site, name, says in (("review", REVIEWER_RECORD, "Check's reviewer"), (
                    "advisory", _advisory_record("lens"), 'Check\'s advisory "lens"')):
                with self.subTest(text=text, site=site):
                    self.leaf(site, "gemini")
                    d = self.checked()
                    self.assertEqual(self.records(d), [name])
                    (d / name).write_text(text, encoding="utf-8")
                    assemble.assemble_summary(d, self.cfg)
                    self.assertNotIn(RAN, self.one(d, UNKNOWN, says, name))

    def test_a_reason_cannot_break_out_of_its_row(self) -> None:
        self.cfg.leaf_posture_reason = "one\ntwo\u2028- [x] three <!-- four"
        self.leaf("review", "gemini")
        d = self.checked()
        self.assertIn("four", self.one(d, RAN))
        self.assertNotIn("<!-- four", (d / "SUMMARY.md").read_text(encoding="utf-8"))

    def test_an_iterate_archives_it_and_the_next_check_decides_again(self) -> None:
        for site, name in (("review", REVIEWER_RECORD), ("advisory", _advisory_record("lens"))):
            with self.subTest(site=site):
                self.cfg.leaf_posture_reason = REASON
                self.leaf(site, "gemini")
                d = self.checked()
                signoff.record(d / "SUMMARY.md", action="iterate-do", by="t", date="2026-01-01",
                               delta="again")
                with redirect_stderr(self.err):
                    driver.advance(d, self.cfg)
                self.assertEqual(state.state(d), state.PLANNED)
                self.assertEqual(self.records(d), [])
                self.assertTrue((d / "iteration-v1" / name).is_file())
                self._confined()
                self.checked(self.rebuilt(d))
                self.assertEqual((len(self.spawned), self.rows(d)), (1, []))

    def test_a_fresh_check_starts_with_none_of_an_earlier_one(self) -> None:
        self.leaf("review", "gemini")
        self.cfg.advisory_leaves = [self.spec("lens", "generic"), self.spec("gone", "generic")]
        d = self.checked()
        self.assertEqual(len(self.records(d)), 3)
        self._confined()
        self.cfg.advisory_leaves.pop()
        self.spawned.clear()
        self.drive(d, lambda: leaves.run_check_leaves(d, self.cfg))
        self.assertEqual([(i, held) for i, _argv, held in self.spawned],
                         [("reviewer", []), ("lens", [])])
        assemble.assemble_summary(d, self.cfg)
        self.assertEqual(self.rows(d), [])

    def test_a_fresh_check_that_cannot_clear_them_spawns_no_leaf(self) -> None:
        for width in (1, 0):
            with self.subTest(width=width):
                self.cfg.check_leaf_concurrency = width
                self.leaf("review", "claude", CLAUDE)
                self.cfg.advisory_leaves = [self.spec("lens", "claude", CLAUDE)]
                d = self.checked()
                self.assertEqual(sorted(self.ids()), ["lens", "reviewer"])
                stale = d / _advisory_record("lens")
                (stale / "in the way").mkdir(parents=True)
                self.spawned.clear()
                self.drive(d, lambda: leaves.run_check_leaves(d, self.cfg))
                assemble.assemble_summary(d, self.cfg)
                for leaf in ("reviewer", "lens"):
                    self.refused(d, leaf, stale.name)
                    log = "review" if leaf == "reviewer" else f"advisory-{leaf}"   # confined ones
                    self.assertNotIn("outside the sandbox policy", (
                        d / f"check-{log}.error.log").read_text(encoding="utf-8"))

    def test_a_close_or_a_halt_keeps_none_of_an_earlier_check(self) -> None:
        self.cfg.dependency_halt = True
        self.cfg.doctor_checks = [{"id": "protoc", "cmd": "false", "hint": "install it"}]
        for built in ({"hint": "duplicate"},
                      {"notes": "NEEDS-HUMAN external dependency: protoc — not here\n"}):
            with self.subTest(built):
                self.leaf("review", "gemini")
                d = self.checked()
                self.one(d, RAN)
                for name in ("check-gates.json", "check-review.md", "SUMMARY.md"):
                    (d / name).unlink()
                self.checked(self.rebuilt(d, **built))
                self.assertEqual((self.spawned, self.rows(d)), ([], []))


class Confined(_Check):
    def test_a_leaf_the_harness_confines_runs_and_gets_no_row(self) -> None:
        for reason in ("", REASON):
            self.cfg.leaf_posture_reason = reason
            for family, argv in (("claude", CLAUDE), ("", CLAUDE), ("codex", CODEX),
                                 ("generic", CLAUDE), ("other", CLAUDE), ("acme", CLAUDE)):
                for site in SITES:
                    with self.subTest(family=family, site=site, reason=reason):
                        leaf = self.leaf(site, family, argv)
                        d = self.checked()
                        self.assertEqual(self.ids(), [leaf], self.err.getvalue())
                        self.assertEqual((self.rows(d), self.records(d)), ([], []))


class DoctorRow(_Check):
    def configured(self, site: str, family: str, reason: str) -> None:
        """The same leaf, read from a pdca.toml: what doctor and Check are both given."""
        leaf = f'mode = "command"\nfamily = "{family}"\nargv = {json.dumps(UNCONFINED[family])}\n'
        reviewer, advisory = (leaf, "") if site == "review" else (
            'mode = "stub"\n', f'[[leaves.advisory]]\nid = "lens"\n{leaf}')
        accepted = f"[leaves.sandbox]\nposture_reason = {json.dumps(reason)}\n" if reason else ""
        (self.tmp / "pdca.toml").write_text(
            '[project]\ndefault_branch = "main"\n[leaves.builder]\nmode = "stub"\n'
            f"[leaves.reviewer]\n{reviewer}{accepted}{advisory}", encoding="utf-8")
        self.cfg = Config.load(self.tmp)

    def test_the_row_says_beforehand_what_check_does(self) -> None:
        for family in UNCONFINED:
            for site, role in (("review", "reviewer"), ("advisory", "advisory:lens")):
                for reason in ("", REASON):
                    with self.subTest(family=family, site=site, reason=reason):
                        self.configured(site, family, reason)
                        out = io.StringIO()
                        with redirect_stdout(out), redirect_stderr(self.err):
                            rc = doctor.run(self.cfg)
                        row = next(line for line in out.getvalue().splitlines()
                                   if f"reviewer sandbox posture ({role})" in line)
                        d = self.checked()
                        if reason:
                            self.assertEqual(row.split()[0], doctor.WARN)
                            self.assertIn(json.dumps(REASON), row)
                            self.assertNotIn("will not run it", row)
                            self.one(d, RAN)
                        else:
                            self.assertEqual((row.split()[0], rc), (doctor.MISSING, 1))
                            self.assertIn("Check will not run it", row)
                            self.assertIn("record why in [leaves.sandbox] posture_reason", row)
                            self.assertNotIn("cannot accept", row)
                            self.refused(d, "reviewer" if site == "review" else "lens")


if __name__ == "__main__":
    unittest.main()
