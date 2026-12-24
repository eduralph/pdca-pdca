"""#1006: an operator `allowRead` is carried into a confined claude Check leaf's seed only when
it reaches nothing the harness denies by ANY channel the harness writes — its sandbox
`denyRead` AND its own `Read(...)` rules in `permissions.deny` (`Read(//proc/**)` is in the
second alone). Driven through both spawn sites, the reviewer and an advisory, on a fake host
(the shape of `test_driver_slice.py`'s
`test_a_confined_leaf_carries_the_operators_own_read_denies`).

Run from template/:  PYTHONPATH=src python -m unittest tests.test_operator_allow_read_carry
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path
from unittest import mock

from pdca_harness import leaf_confine, leaves, state
from pdca_harness.config import Config, LeafConfig

TOY_BRIEF = Path(__file__).resolve().parents[1] / "examples" / "toy" / "brief.md"
# The template's claude reviewer argv (template/pdca.toml.jinja), a shape the harness confines.
_CLAUDE_REVIEWER_ARGV = ["claude", "-p", "--agent", "reviewer", "--permission-mode",
                         "acceptEdits", "--allowedTools", "Read,Bash,Grep,Glob"]
_SITES = ("review", "advisory")
_LINUX_PROC = sys.platform.startswith("linux") and os.path.isdir("/proc/self")


class OperatorAllowReadCarry(unittest.TestCase):

    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.cfg = Config(
            root=self.tmp, bundle_root=self.tmp / "results", process_dir=self.tmp / "process",
            templates_dir=self.tmp / "templates", default_branch="main",
            tracker_system="github", tracker_url="", issue_id_example="#1",
            builder=LeafConfig(mode="stub", family="claude"),
            reviewer=LeafConfig(mode="stub", family="codex"))
        self._fake_host()

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _fake_host(self) -> None:
        """A FAKE host, never the CI host's own: the environment holds only PATH, `HOME` (a
        symlink to the real home dir) and `CLAUDE_CONFIG_DIR`; the password database says the
        real home. The home's `.claude` holds another session's `projects/` folder."""
        base = self.tmp.resolve() / "host"
        self.real = base / "home"
        claude = self.real / ".claude"
        (claude / "projects" / "-tmp-old-session").mkdir(parents=True)
        (claude / "projects" / "-tmp-old-session" / "f00d.jsonl").write_text("{}\n")
        self.link = base / "home-link"
        self.link.symlink_to(self.real, target_is_directory=True)
        config = base / "claude-config"
        (config / "projects" / "-tmp-other").mkdir(parents=True)
        self.enterContext(mock.patch.dict(os.environ, {
            "PATH": os.environ.get("PATH", ""), "HOME": str(self.link),
            "CLAUDE_CONFIG_DIR": str(config)}, clear=True))
        self.enterContext(mock.patch("pwd.getpwuid",
                                     return_value=mock.Mock(pw_dir=str(self.real))))

    def _settings(self, deny_read: list[str], allow_read: list[str]) -> None:
        (self.real / ".claude" / "settings.json").write_text(json.dumps({
            "sandbox": {"filesystem": {"denyRead": deny_read, "allowRead": allow_read}}}),
            encoding="utf-8")

    def _spawn(self, site: str) -> dict:
        """One Check site over a fresh bundle, the vendor CLI stood in: the seeded policy the
        confined claude leaf got, and what the harness said on stderr."""
        self._row = getattr(self, "_row", 0) + 1
        d = self.cfg.bundle(f"ROW{self._row}")
        d.mkdir(parents=True)
        shutil.copyfile(TOY_BRIEF, d / "brief.md")
        (d / "patch.diff").write_text("x\n", encoding="utf-8")
        (d / "check-gates.json").write_text("{}\n", encoding="utf-8")
        artifact = "check-review.md" if site == "review" else "check-advisory-lens.md"
        error_log = (d / state.REVIEW_ERROR_LOG if site == "review"
                     else leaves.advisory_error_log(d, "lens"))
        kept: list[Path] = []
        spawned: list[list[str]] = []

        @contextlib.contextmanager
        def keep(prefix=None, **_kw):
            path = Path(tempfile.mkdtemp(prefix=prefix, dir=self.tmp))
            kept.append(path)
            yield str(path)

        def vendor_cli(argv, *, cwd, **_kw):
            spawned.append(list(argv))
            (Path(cwd) / artifact).write_text("ok\n", encoding="utf-8")
            return 0, "", True

        leaf = LeafConfig(mode="command", family="claude", agent="reviewer",
                          argv=list(_CLAUDE_REVIEWER_ARGV))
        self.cfg.families = {}
        self.cfg.reviewer = leaf
        self.cfg.advisory_leaves = [{"id": "lens", "mode": leaf.mode, "family": leaf.family,
                                     "agent": leaf.agent, "argv": list(leaf.argv)}]
        run = {"review": lambda: leaves._run_review_sandboxed(d, self.cfg),
               "advisory": lambda: leaves._run_advisory_sandboxed(
                   d, self.cfg, leaf, {"id": "lens"}, "lens")}
        err = io.StringIO()
        with mock.patch.object(leaves.tempfile, "TemporaryDirectory", keep), \
                mock.patch.object(leaves.progress, "run_with_heartbeat", vendor_cli), \
                mock.patch.dict(os.environ, {"CLAUDE_CODE_RESTRICTED": "", "NODE_OPTIONS": ""}), \
                redirect_stderr(err):
            run[site]()
        seed = kept[0] / ".claude" / "settings.json" if kept else None
        log = error_log.read_text(encoding="utf-8") if error_log.exists() else ""
        self.assertEqual(len(spawned), 1, log)                       # it ran: nothing raised
        self.assertTrue(seed is not None and seed.is_file(), "no seeded policy")
        return {"seed": json.loads(seed.read_text(encoding="utf-8")), "stderr": err.getvalue()}

    def _assert_dropped(self, deny_read: list[str], allow: str) -> None:
        self._settings(deny_read, [allow])
        for site in _SITES:
            with self.subTest(allow=allow, site=site):
                got = self._spawn(site)
                self.assertEqual(got["seed"]["sandbox"]["filesystem"].get("allowRead", []), [],
                                 f"{allow!r} was carried")
                self.assertIn("NOT carried", got["stderr"])
                self.assertIn(repr(allow), got["stderr"])

    # ---- (a) the Read tool's `/proc` deny, which is not in `denyRead` ------------------------
    @unittest.skipUnless(_LINUX_PROC, "needs a Linux /proc")
    def test_an_allow_at_or_under_proc_is_not_carried(self) -> None:
        for allow in ("/proc", "/proc/self", "/srv/ro/../../proc/1"):
            self._assert_dropped(["/proc"], allow)

    @unittest.skipUnless(_LINUX_PROC, "needs a Linux /proc")
    def test_an_allow_through_a_home_link_to_proc_is_not_carried(self) -> None:
        (self.real / "p").symlink_to("/proc", target_is_directory=True)
        self._assert_dropped(["~"], "~/p/self")

    # ---- (b) any harness Read rule, not a `/proc` special case --------------------------------
    def _with_harness_rule(self, rule: str):
        real = leaf_confine._deny_credentials

        def wrapped(policy: dict) -> dict:
            real(policy)
            self.assertNotEqual(rule, leaf_confine._PROC_READ_DENY)
            self.assertNotIn("/srv/harness-only", policy["sandbox"]["filesystem"]["denyRead"])
            self.assertNotIn("/srv", policy["sandbox"]["filesystem"]["denyRead"])
            policy["permissions"]["deny"].append(rule)
            return policy

        return mock.patch("pdca_harness.leaf_confine._deny_credentials", wrapped)

    def test_an_allow_at_or_under_another_harness_read_rule_is_not_carried(self) -> None:
        with self._with_harness_rule("Read(//srv/harness-only/**)"):
            for allow in ("/srv/harness-only", "/srv/harness-only/x"):
                self._assert_dropped(["/srv"], allow)

    def test_an_allow_above_a_harness_file_rule_is_not_carried(self) -> None:
        with self._with_harness_rule("Read(//srv/harness-only)"):
            self._assert_dropped(["/srv"], "/srv")

    # ---- (c) + (d) no over-dropping; the wildcard rules lie under a harness denyRead ---------
    def test_an_allow_clear_of_every_harness_deny_is_carried(self) -> None:
        self._settings(["/srv/ro"], ["/srv/ro/pub"])
        for site in _SITES:
            with self.subTest(site=site):
                got = self._spawn(site)
                filesystem = got["seed"]["sandbox"]["filesystem"]
                self.assertEqual(filesystem.get("allowRead"), ["/srv/ro/pub"], got["stderr"])
                deny = got["seed"]["permissions"]["deny"]
                wild = [r for r in deny if r.startswith("Read(") and "*" in
                        r[len("Read("):-1].removesuffix("/**")]
                self.assertTrue(wild, "the seed holds no wildcard Read rule")   # (c)'s premise
                harness_deny_read = [p for p in filesystem["denyRead"] if p != "/srv/ro"]
                for rule in wild:                                                # (d)
                    parts = rule[len("Read("):-1][1:].split("/")
                    cut = next(i for i, part in enumerate(parts) if "*" in part)
                    head = "/".join(parts[:cut]) or "/"
                    self.assertTrue(any(head == p or head.startswith(p.rstrip("/") + "/")
                                        for p in harness_deny_read),
                                    f"{rule} ({head}) lies under no harness denyRead entry")


if __name__ == "__main__":
    unittest.main()
