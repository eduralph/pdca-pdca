"""End-to-end vertical slice for the PDCA driver (stdlib unittest — no deps).

Run from the project root:  PYTHONPATH=src python -m unittest discover -s tests
Exercises the full control flow on the toy brief with stub leaves/gates:
init → Do → gates → reviewer → assembled SUMMARY → human sign-off → COMPLETE,
plus the C6 accept-gate, the independence contract, and an iterate transition.
"""

from __future__ import annotations

import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from contextlib import contextmanager, redirect_stderr
from pathlib import Path
from unittest import mock

from pdca_harness import act, assemble, driver, gates, publish, queue, leaves, signoff, state
from pdca_harness.config import DEFAULT_CLOSE_DISPOSITIONS, Config, LeafConfig

TOY_BRIEF = Path(__file__).resolve().parents[1] / "examples" / "toy" / "brief.md"
TEMPLATES_DIR = Path(__file__).resolve().parents[1] / "templates"
_FIXTURES = Path(__file__).resolve().parent / "fixtures"

# #916: the fail-closed boundary every claude Check leaf's seeded policy carries.
_BOUNDARY = {"enabled": True, "allowUnsandboxedCommands": False, "failIfUnavailable": True}
# The variables that NAME a credential location (#916): each test starts with all unset.
_CREDENTIAL_LOCATION_VARS = (
    "CLAUDE_CONFIG_DIR", "CODEX_HOME", "GH_CONFIG_DIR", "GLAB_CONFIG_DIR", "XDG_CONFIG_HOME",
    "XDG_DATA_HOME", "XDG_CACHE_HOME", "NETRC", "AWS_SHARED_CREDENTIALS_FILE",
    "AWS_CONFIG_FILE", "AWS_WEB_IDENTITY_TOKEN_FILE", "AWS_CONTAINER_AUTHORIZATION_TOKEN_FILE",
    "KUBECONFIG", "DOCKER_CONFIG", "REGISTRY_AUTH_FILE", "XDG_RUNTIME_DIR",
    "NPM_CONFIG_USERCONFIG", "CARGO_HOME", "HF_HOME", "TF_CLI_CONFIG_FILE",
    "CLOUDSDK_CONFIG", "GOOGLE_APPLICATION_CREDENTIALS", "AZURE_CONFIG_DIR",
    "AZURE_CLIENT_CERTIFICATE_PATH", "AZURE_FEDERATED_TOKEN_FILE")
# The named minimum of the brief's (b), home-relative: (path, is a directory). `~/.claude` is
# not here: it is denied whole to the commands and entry by entry to the Read tool (round 5,
# its own test below). Nor are the files a tool reads at every start (rounds 5-6, also below).
_HOME_CREDENTIALS = (
    (".claude.json", False), (".codex", True), (".gemini", True),
    (".config/gh", True), (".config/glab-cli", True), (".ssh", True),
    (".git-credentials", False), (".config/git/credentials", False), (".netrc", False),
    (".aws", True), (".kube", True), (".docker/config.json", False), (".dockercfg", False),
    (".config/containers/auth.json", False), (".npmrc", False),
    (".cargo/credentials.toml", False), (".cargo/credentials", False), (".pypirc", False),
    (".gem/credentials", False), (".local/share/gem/credentials", False),
    (".cache/huggingface/stored_tokens", False), (".terraform.d/credentials.tfrc.json", False),
    (".terraformrc", False), (".config/gcloud", True), (".azure", True))
# The CLI's own config-dir entries its Read tool is denied by name, present or not (round 5).
_CLAUDE_CONFIG_NAMED = (
    (".credentials.json", False), ("settings.json", False), ("settings.local.json", False),
    ("history.jsonl", False), ("file-history", True), ("paste-cache", True),
    ("session-env", True), ("shell-snapshots", True), ("sessions", True), ("todos", True),
    ("plans", True), ("ide", True), ("debug", True), ("backups", True), ("jobs", True),
    ("daemon", True), ("daemon.json", False))
# …and of (c), the variables unset for every sandboxed command.
_SCRUBBED_VARS = (
    "ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "CLAUDE_CODE_OAUTH_TOKEN", "OPENAI_API_KEY",
    "GEMINI_API_KEY", "GOOGLE_API_KEY", "AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY",
    "AWS_SESSION_TOKEN", "AWS_CONTAINER_AUTHORIZATION_TOKEN", "NPM_TOKEN",
    "CARGO_REGISTRY_TOKEN", "DOCKER_AUTH_CONFIG", "SSH_AUTH_SOCK", "GH_TOKEN", "GITHUB_TOKEN",
    "GH_ENTERPRISE_TOKEN", "GITHUB_ENTERPRISE_TOKEN", "ACTIONS_ID_TOKEN_REQUEST_TOKEN",
    "ACTIONS_RUNTIME_TOKEN", "GITLAB_TOKEN", "GITLAB_ACCESS_TOKEN", "GL_TOKEN", "CI_JOB_TOKEN",
    "TWINE_PASSWORD", "GEM_HOST_API_KEY", "COMPOSER_AUTH", "HF_TOKEN", "HUGGING_FACE_HUB_TOKEN",
    "VAULT_TOKEN", "AZURE_CLIENT_SECRET", "AZURE_CLIENT_CERTIFICATE_PASSWORD", "AZURE_PASSWORD")
# A stand-in `claude` for the Check sites (#916 (i)), as test_plan_advisory's is for the plan
# site: a Python interpreter in the leaf's own argv that replays PINNED vendor bytes
# (tests/fixtures/README.md), so the run goes through the production spawn, stream drain and
# classification. $FAKE_REPLAY holds one numbered directory per attempt (`1/`, `2/`, …), each
# with `stdout`, `stderr` and `rc`; the Nth spawn replays `N/`, or the last one once they run
# out — so a retried leaf can die one way and then another. Each spawn leaves `spawned-N`.
_REPLAY_CLAUDE = (
    "import os,pathlib,sys\n"
    "sys.stdin.read()\n"
    "d=pathlib.Path(os.environ['FAKE_REPLAY'])\n"
    "n=len(list(d.glob('spawned-*')))+1\n"
    "(d/f'spawned-{n}').touch()\n"
    "a=d/str(min(n,len(list(d.glob('[0-9]*')))))\n"
    "sys.stdout.buffer.write((a/'stdout').read_bytes())\n"
    "sys.stderr.buffer.write((a/'stderr').read_bytes())\n"
    "sys.exit(int((a/'rc').read_text()))\n"
)


class _NoBackoff:
    """`time` as `leaves` sees it, minus the retry loop's backoff wait — the shape of
    tests/test_terminal_error_classification.py's `_Clock`, which records it instead."""

    @staticmethod
    def sleep(_seconds: float) -> None:
        pass

    def __getattr__(self, name: str):
        return getattr(time, name)


def _walk(node):
    """Every dict in a JSON document, depth first."""
    if isinstance(node, dict):
        yield node
        for value in node.values():
            yield from _walk(value)
    elif isinstance(node, list):
        for value in node:
            yield from _walk(value)


def _passwd_entry(home: Path):
    """This user's password-database entry with its home moved to ``home`` — so a test
    decides the home the system records (#916) instead of reading the runner's real one."""
    import pwd
    try:
        fields = list(pwd.getpwuid(os.getuid()))
    except KeyError:   # no entry for this uid (a container): only the home is read
        fields = ["pdca", "x", os.getuid(), os.getgid(), "", "", "/bin/sh"]
    fields[5] = str(home)
    return pwd.struct_passwd(fields)


def _result_event(text: str) -> str:
    """A claude ``result`` wrap-up of a session that ended in error, its text ``text`` —
    SYNTHETIC (built here, not pinned vendor bytes), for the shapes no host produced."""
    return json.dumps({"type": "result", "subtype": "success", "is_error": True,
                       "num_turns": 2, "result": text}) + "\n"


def _bash_failed(output: str = "") -> str:
    """One Bash call that RAN and exited non-zero: the pinned `false` call of
    claude_bash_ran.stream.jsonl (its lines 3-4; result ``Exit code 1``, ``is_error: true``).
    With ``output``, that result's text becomes ``Exit code 1`` + ``output`` — SYNTHETIC text
    in the pinned shape, for the outputs no host produced."""
    pair = (_FIXTURES / "claude_bash_ran.stream.jsonl").read_text(
        encoding="utf-8").splitlines(keepends=True)[2:4]
    if not output:
        return "".join(pair)
    event = json.loads(pair[1])
    event["message"]["content"][0]["content"] = f"Exit code 1\n{output}"
    event["tool_use_result"] = f"Error: Exit code 1\n{output}"
    return pair[0] + json.dumps(event) + "\n"


def _stub_config(root: Path) -> Config:
    return Config(
        root=root,
        bundle_root=root / "results",
        process_dir=root / "process",
        templates_dir=root / "templates",
        default_branch="main",
        tracker_system="github",
        tracker_url="",
        issue_id_example="#1",
        builder=LeafConfig(mode="stub", family="claude"),
        reviewer=LeafConfig(mode="stub", family="codex"),
    )


class VerticalSlice(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.cfg = _stub_config(self.tmp)
        self.d = self.cfg.bundle("TOY")
        self.d.mkdir(parents=True)
        shutil.copyfile(TOY_BRIEF, self.d / "brief.md")

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_runs_to_awaiting_signoff(self) -> None:
        self.assertEqual(state.state(self.d), state.PLANNED)
        final = driver.run_issue(self.d, self.cfg)
        self.assertEqual(final, state.AWAITING_SIGNOFF)
        for name in ("patch.diff", "build-notes.md", "check-gates.json", "check-review.md", "SUMMARY.md", "test_toy.py"):
            self.assertTrue((self.d / name).exists(), f"missing {name}")

    def test_independence_contract(self) -> None:
        # The reviewer's input list must never contain build-notes.md.
        inputs = leaves.reviewer_input_paths(self.d)
        self.assertNotIn(self.d / "build-notes.md", inputs)

    def test_accept_blocked_until_needs_human_cleared(self) -> None:
        driver.run_issue(self.d, self.cfg)
        summary = self.d / "SUMMARY.md"
        # Stub reviewer flags the always-human validation item → §6 is non-empty.
        self.assertTrue(signoff.open_needs_human(summary))
        # Simulate the human clearing §6 (check the box), then accept.
        summary.write_text(summary.read_text().replace("- [ ]", "- [x]"), encoding="utf-8")
        self.assertFalse(signoff.open_needs_human(summary))
        signoff.record(summary, action="accept", by="tester", date="2026-01-01")
        self.assertEqual(state.state(self.d), state.COMPLETE)

    def test_iterate_to_do_archives_downstream(self) -> None:
        # iterate-do ARCHIVES the prior attempt into iteration-v1/ (never deletes it):
        # the downstream leaves the top level → state PLANNED, brief.md stays, and the
        # attempt (patch + its bundle-local test) is preserved under iteration-v1/.
        driver.run_issue(self.d, self.cfg)
        signoff.record(self.d / "SUMMARY.md", action="iterate-do", by="tester", date="2026-01-01")
        self.assertEqual(state.state(self.d), state.ITERATE_DO)
        driver.advance(self.d, self.cfg)  # archive + rebuild
        self.assertEqual(state.state(self.d), state.PLANNED)
        self.assertFalse((self.d / "patch.diff").exists())          # left the top level
        self.assertFalse((self.d / "test_toy.py").exists())         # the bundle-local test moved too
        self.assertTrue((self.d / "brief.md").exists())             # brief stays for the rebuild
        self.assertTrue((self.d / "iteration-v1" / "patch.diff").exists())   # preserved, not deleted
        self.assertTrue((self.d / "iteration-v1" / "SUMMARY.md").exists())
        self.assertTrue((self.d / "iteration-v1" / "test_toy.py").exists())  # preserved

    def test_iterate_to_plan_archives_attempt(self) -> None:
        # iterate-plan archives the WHOLE attempt incl. the brief → state UNPLANNED;
        # the brief + downstream are preserved under iteration-v1/, never deleted.
        driver.run_issue(self.d, self.cfg)
        signoff.record(self.d / "SUMMARY.md", action="iterate-plan", by="tester", date="2026-01-01")
        driver.advance(self.d, self.cfg)
        self.assertEqual(state.state(self.d), state.UNPLANNED)
        self.assertFalse((self.d / "brief.md").exists())                     # left the top level
        self.assertTrue((self.d / "iteration-v1" / "brief.md").exists())     # preserved
        self.assertTrue((self.d / "iteration-v1" / "patch.diff").exists())   # attempt preserved

    def test_discontinue_derives_discontinued_and_does_not_transition(self) -> None:
        # discontinue is terminal: §9 records `discontinued`, state derives DISCONTINUED, and
        # run_issue performs NO transition (no archive — the attempt stays in place,
        # the bundle just drops out of the active set).
        driver.run_issue(self.d, self.cfg)
        signoff.record(self.d / "SUMMARY.md", action="discontinue", by="tester", date="2026-01-01")
        self.assertEqual(signoff.outcome_token(self.d / "SUMMARY.md"), "discontinued")
        self.assertEqual(state.state(self.d), state.DISCONTINUED)
        self.assertEqual(driver.run_issue(self.d, self.cfg), state.DISCONTINUED)  # no-op
        self.assertFalse((self.d / "iteration-v1").exists())   # nothing archived
        self.assertTrue((self.d / "patch.diff").exists())      # attempt left untouched

    def test_discontinue_not_guarded_by_open_needs_human(self) -> None:
        # Discontinue is a deliberate abandon, independent of §6 — unlike accept (C6), a
        # bundle with open NEEDS-HUMAN items can still be discontinued at the record layer.
        driver.run_issue(self.d, self.cfg)
        self.assertTrue(signoff.open_needs_human(self.d / "SUMMARY.md"))  # §6 still open
        signoff.record(self.d / "SUMMARY.md", action="discontinue", by="tester", date="2026-01-01")
        self.assertEqual(state.state(self.d), state.DISCONTINUED)

    def test_signoff_decision_accepts_discontinue_token(self) -> None:
        # The `discontinue` token was silently dropped before (#42); leaves now recognises it
        # and reads the rationale written below it.
        (self.d / leaves.SIGNOFF_DECISION).write_text(
            "discontinue\nrestructuring task — handled by hand upstream\n", encoding="utf-8")
        self.assertEqual(leaves.signoff_decision(self.d), "discontinue")
        self.assertEqual(leaves.signoff_rationale(self.d),
                         "restructuring task — handled by hand upstream")


class CloseDispositionFastPath(unittest.TestCase):
    """The close-disposition fast path (issue #60): a bundle whose Plan concluded a
    close / no-fix outcome skips the builder + reviewer leaves and routes straight to
    sign-off, where the human confirms or overrides the close."""

    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.cfg = _stub_config(self.tmp)

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _close_bundle(self, issue_id: str, disposition: str = "likely-close") -> Path:
        """A bundle whose toy brief carries a CLOSE disposition hint."""
        d = self.cfg.bundle(issue_id)
        d.mkdir(parents=True)
        text = TOY_BRIEF.read_text(encoding="utf-8").replace(
            "- **Disposition hint:** likely-fix",
            f"- **Disposition hint:** {disposition}")
        (d / "brief.md").write_text(text, encoding="utf-8")
        return d

    def test_fast_path_skips_leaves(self) -> None:
        d = self._close_bundle("CLOSE")
        final = driver.run_issue(d, self.cfg)
        self.assertEqual(final, state.AWAITING_SIGNOFF)
        # The builder leaf never ran — no patch, no shipped test.
        self.assertFalse((d / "patch.diff").exists())
        self.assertFalse((d / "test_toy.py").exists())
        # The close marker (the Do artifact) + the audit breadcrumb are present.
        self.assertTrue((d / state.CLOSE_MARKER).exists())
        self.assertEqual((d / state.CLOSE_MARKER).read_text(encoding="utf-8").strip(),
                         "likely-close")
        self.assertIn("Leaves skipped: disposition=likely-close",
                      (d / "build-notes.md").read_text(encoding="utf-8"))
        # The reviewer leaf was skipped (note, not a verdict table).
        self.assertIn("SKIPPED (close disposition)",
                      (d / "check-review.md").read_text(encoding="utf-8"))
        # Gates are N/A → overall pass, no gate command ran.
        gates_json = json.loads((d / "check-gates.json").read_text(encoding="utf-8"))
        self.assertEqual(gates_json["overall"], "pass")
        # The human must consciously confirm the close: §6 has a NEEDS-HUMAN → C6 blocks accept.
        self.assertTrue(signoff.open_needs_human(d / "SUMMARY.md"))

    def test_manual_verification_seeds_stub(self) -> None:
        self.cfg.templates_dir = TEMPLATES_DIR  # the real MANUAL-VERIFICATION.md.tpl
        d = self._close_bundle("MANUAL", "manual-verification")
        driver.run_issue(d, self.cfg)
        self.assertTrue((d / "MANUAL-VERIFICATION.md").exists())
        self.assertIn("Complete MANUAL-VERIFICATION.md",
                      (d / "check-review.md").read_text(encoding="utf-8"))

    def test_accept_then_publish_skips(self) -> None:
        d = self._close_bundle("CLOSE")
        driver.run_issue(d, self.cfg)
        summary = d / "SUMMARY.md"
        summary.write_text(summary.read_text().replace("- [ ]", "- [x]"), encoding="utf-8")
        signoff.record(summary, action="accept", by="tester", date="2026-01-01")
        self.assertEqual(state.state(d), state.COMPLETE)
        # Publish has nothing to git-apply: it skips gracefully (return 0), never errors.
        rc = publish.publish(self.cfg, "CLOSE", dry_run=True, skip_if_no_target=True)
        self.assertEqual(rc, 0)

    def test_reopen_does_a_real_build(self) -> None:
        # Reopening a close bundle to a fix path archives the close marker and runs the
        # real builder on the next pass — the fast path is a hint, not a gate.
        d = self._close_bundle("CLOSE")
        driver.run_issue(d, self.cfg)
        signoff.record(d / "SUMMARY.md", action="iterate-do", by="tester", date="2026-01-01")
        self.assertEqual(state.state(d), state.ITERATE_DO)
        driver.advance(d, self.cfg)  # archive the close attempt → PLANNED
        self.assertEqual(state.state(d), state.PLANNED)
        self.assertFalse((d / state.CLOSE_MARKER).exists())              # marker cleared
        self.assertTrue((d / "iteration-v1" / state.CLOSE_MARKER).exists())  # preserved
        driver.advance(d, self.cfg)  # real Do this time (iteration exists → not close)
        self.assertTrue((d / "patch.diff").exists())
        self.assertEqual(state.state(d), state.BUILT)

    def test_config_close_class(self) -> None:
        # Default set classifies the close hints; a non-close hint is "".
        self.assertTrue(all(self.cfg.close_class(c) for c in DEFAULT_CLOSE_DISPOSITIONS))
        self.assertEqual(self.cfg.close_class("likely-fix"), "")
        self.assertEqual(self.cfg.close_class("manual-verification → mac only"),
                         "manual-verification")
        # No-patch-lands-here triage outcomes are close-class (#62), matching the brief
        # template's canonical phrasing; POSSIBLY-FIXED needs verification, so it is NOT.
        self.assertEqual(self.cfg.close_class("UPSTREAM (not this repo's defect)"), "upstream")
        self.assertEqual(self.cfg.close_class("EXTERNAL (not a defect in scope)"), "external")
        self.assertEqual(self.cfg.close_class("POSSIBLY-FIXED → verify first"), "")
        # An instance override is honoured.
        self.cfg.close_dispositions = ["upstream"]
        self.assertEqual(self.cfg.close_class("UPSTREAM"), "upstream")
        self.assertEqual(self.cfg.close_class("likely-close"), "")


class ReviewerTargetAccess(unittest.TestCase):
    """The reviewer grounds citations on the brief's target checkout via $PDCA_TARGET
    (issue #75) — single-sourced from the brief, so it doesn't wander into other
    checkouts on the machine."""

    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.cfg = _stub_config(self.tmp)
        self.d = self.cfg.bundle("T")
        self.d.mkdir(parents=True)
        (self.d / "brief.md").write_text(
            "- **Slug:** x\n- **Repo + branch target:** org/myrepo @ main\n", encoding="utf-8")

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_resolves_target_checkout_when_present(self) -> None:
        self.cfg.repo_checkouts = {"org/myrepo": "target"}  # → <root>/target
        self.assertIsNone(leaves._reviewer_target(self.d, self.cfg))  # not on disk yet
        (self.cfg.root / "target").mkdir()
        self.assertEqual(leaves._reviewer_target(self.d, self.cfg),
                         (self.cfg.root / "target").resolve())

    def test_no_target_when_brief_has_no_target(self) -> None:
        (self.d / "brief.md").write_text("- **Slug:** x\n", encoding="utf-8")
        self.assertIsNone(leaves._reviewer_target(self.d, self.cfg))

    def test_review_prompt_grounds_on_pdca_target(self) -> None:
        # The prompt names $PDCA_TARGET and forbids wandering to other checkouts.
        self.assertIn("$PDCA_TARGET", leaves._REVIEW_PROMPT)
        self.assertIn("do NOT search other checkouts", leaves._REVIEW_PROMPT)

    def test_prefers_worktree_over_sibling(self) -> None:
        # When a per-cycle worktree exists it is the grounding target — pinned to the gate
        # base + patch applied — never the human's (possibly stale) sibling checkout (#120).
        wt = self.tmp / "checkout.pdca-wt"
        wt.mkdir()
        with mock.patch.object(leaves.worktree, "path", return_value=wt):
            self.assertEqual(leaves._reviewer_target(self.d, self.cfg), wt)

    def test_sibling_fallback_fetches_without_touching_working_tree(self) -> None:
        # Worktree off: ground on the sibling, but only `git fetch` it — NEVER reset or
        # checkout the human's working tree (#120). Real git, no network.
        self.cfg.worktree = False
        self.cfg.base_remote = "origin"
        origin = self.tmp / "origin.git"
        repo = self.tmp / "myrepo"
        subprocess.run(["git", "init", "-q", "--bare", str(origin)], check=True)
        subprocess.run(["git", "clone", "-q", str(origin), str(repo)], check=True)
        run = lambda *a: subprocess.run(["git", "-C", str(repo), *a], check=True,
                                        capture_output=True)
        run("config", "user.email", "t@e.com"); run("config", "user.name", "T")
        (repo / "f.txt").write_text("base\n", encoding="utf-8")
        run("add", "-A"); run("commit", "-q", "-m", "base"); run("branch", "-M", "main")
        run("push", "-q", "-u", "origin", "main")
        (repo / "f.txt").write_text("human edit\n", encoding="utf-8")   # uncommitted work
        (repo / "untracked.txt").write_text("x\n", encoding="utf-8")
        self.cfg.repo_checkouts = {"org/myrepo": str(repo)}
        got = leaves._reviewer_target(self.d, self.cfg)
        self.assertEqual(got, repo)
        self.assertEqual((repo / "f.txt").read_text(encoding="utf-8"), "human edit\n")
        self.assertTrue((repo / "untracked.txt").exists())   # fetch is refs-only


class AdvisoryReviewResilience(unittest.TestCase):
    """A failed/interrupted reviewer must degrade to a §6 NEEDS-HUMAN, never crash
    the deterministic spine (the review is advisory, not a gating artifact)."""

    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.cfg = _stub_config(self.tmp)
        self.d = self.cfg.bundle("TOY")
        self.d.mkdir(parents=True)
        shutil.copyfile(TOY_BRIEF, self.d / "brief.md")

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_assemble_survives_missing_review(self) -> None:
        # A check-review.md that never landed (reviewer connection dropped) must not
        # crash assemble; the bundle assembles with a §6 NEEDS-HUMAN blocking accept.
        driver.run_issue(self.d, self.cfg)
        (self.d / "check-review.md").unlink()
        assemble.assemble_summary(self.d, self.cfg)  # must not raise
        summary = self.d / "SUMMARY.md"
        self.assertIn("no check-review.md was produced",
                      summary.read_text(encoding="utf-8"))
        self.assertTrue(signoff.open_needs_human(summary))  # accept stays blocked

    def test_sandboxed_review_failure_writes_placeholder(self) -> None:
        # Both failure shapes — the reviewer leaf raises, and it returns 0 but writes
        # no file — leave a re-runnable bundle with a NEEDS-HUMAN placeholder.
        (self.d / "patch.diff").write_text("x\n", encoding="utf-8")
        (self.d / "check-gates.json").write_text("{}\n", encoding="utf-8")
        orig = leaves._invoke

        def boom(*a, **k):
            raise RuntimeError("dropped connection")

        leaves._invoke = boom
        try:
            leaves._run_review_sandboxed(self.d, self.cfg)  # must not raise
        finally:
            leaves._invoke = orig
        self.assertIn("NEEDS-HUMAN",
                      (self.d / "check-review.md").read_text(encoding="utf-8"))

        (self.d / "check-review.md").unlink()
        leaves._invoke = lambda *a, **k: None  # returns, writes nothing
        try:
            leaves._run_review_sandboxed(self.d, self.cfg)
        finally:
            leaves._invoke = orig
        self.assertIn("NOT COMPLETED",
                      (self.d / "check-review.md").read_text(encoding="utf-8"))

    def test_sandbox_seeds_project_agents_preserving_independence(self) -> None:
        # #161: the reviewer runs in a temp sandbox cwd; Claude Code (>=2.1.x) resolves
        # `--agent` by walking up from cwd, so the project's .claude/agents must be seeded
        # INTO the sandbox — exposing only the agent definition, never build-notes.md.
        (self.d / "patch.diff").write_text("x\n", encoding="utf-8")
        (self.d / "check-gates.json").write_text("{}\n", encoding="utf-8")
        (self.d / "build-notes.md").write_text("builder framing — must not leak\n", encoding="utf-8")
        agents = self.cfg.root / ".claude" / "agents"
        agents.mkdir(parents=True, exist_ok=True)
        (agents / "reviewer.md").write_text("---\nname: reviewer\n---\nrole\n", encoding="utf-8")
        seen: dict = {}
        orig = leaves._invoke

        def capture(leaf, workdir, prompt, **k):
            wd = Path(workdir)
            seen["agent"] = (wd / ".claude" / "agents" / "reviewer.md").exists()
            seen["build_notes"] = (wd / "build-notes.md").exists()
            (wd / "check-review.md").write_text("ok\n", encoding="utf-8")  # let the run succeed

        leaves._invoke = capture
        try:
            leaves._run_review_sandboxed(self.d, self.cfg)
        finally:
            leaves._invoke = orig
        self.assertTrue(seen.get("agent"))         # `--agent reviewer` now resolves from the sandbox
        self.assertFalse(seen.get("build_notes"))  # independence held: build-notes.md absent

    def test_sandbox_seeding_skips_dangling_symlink_keeps_good_agent(self) -> None:
        # #161 review: a broken symlink under .claude/agents must not abort Check, and the
        # good agent still seeds (ignore_dangling_symlinks).
        (self.d / "patch.diff").write_text("x\n", encoding="utf-8")
        (self.d / "check-gates.json").write_text("{}\n", encoding="utf-8")
        agents = self.cfg.root / ".claude" / "agents"
        agents.mkdir(parents=True, exist_ok=True)
        (agents / "reviewer.md").write_text("---\nname: reviewer\n---\n", encoding="utf-8")
        (agents / "dangling.md").symlink_to(agents / "no-such-target.md")  # broken link
        seen: dict = {}
        orig = leaves._invoke

        def capture(leaf, workdir, prompt, **k):
            seen["agent"] = (Path(workdir) / ".claude" / "agents" / "reviewer.md").exists()
            (Path(workdir) / "check-review.md").write_text("ok\n", encoding="utf-8")

        leaves._invoke = capture
        try:
            leaves._run_review_sandboxed(self.d, self.cfg)  # must NOT raise
        finally:
            leaves._invoke = orig
        self.assertTrue(seen.get("agent"))  # the good agent seeded despite the broken link

    def test_sandbox_seeding_copy_error_does_not_abort_check(self) -> None:
        # #161 review: any copy error (e.g. an unreadable file) under .claude/agents must
        # degrade to a no-op + the §6 placeholder, never crash the deterministic spine.
        (self.d / "patch.diff").write_text("x\n", encoding="utf-8")
        (self.d / "check-gates.json").write_text("{}\n", encoding="utf-8")
        agents = self.cfg.root / ".claude" / "agents"
        agents.mkdir(parents=True, exist_ok=True)
        (agents / "reviewer.md").write_text("---\nname: reviewer\n---\n", encoding="utf-8")
        orig = leaves._invoke
        leaves._invoke = lambda *a, **k: None  # leaf returns, writes nothing → placeholder
        try:
            with mock.patch.object(leaves.shutil, "copytree",
                                   side_effect=OSError("unreadable agent file")):
                leaves._run_review_sandboxed(self.d, self.cfg)  # must NOT raise
        finally:
            leaves._invoke = orig
        self.assertIn("NOT COMPLETED",
                      (self.d / "check-review.md").read_text(encoding="utf-8"))

    # -- #403: the round's frozen gate evidence must resolve from the sandbox ----------

    _EVIDENCE_GATE = {"id": "T3-log", "tier": "T3", "label": "runtime", "scope": "bundle",
                      "gating": True,
                      "cmd": "echo evidence-first-line; echo evidence-last-line"}

    def _sandbox_probe(self, seen: dict, out_name: str = "check-review.md"):
        """A fake leaf command that records what the sandbox cwd actually holds."""
        def capture(leaf, workdir, prompt, **k):
            wd = Path(workdir)
            rows = json.loads((wd / "check-gates.json").read_text(encoding="utf-8"))["rows"]
            seen["logged_rows"] = [r for r in rows if r.get("log")]
            seen["resolved"] = {r["log"]: (wd / r["log"]).is_file() for r in seen["logged_rows"]}
            seen["texts"] = {r["log"]: (wd / r["log"]).read_text(encoding="utf-8")
                             for r in seen["logged_rows"] if (wd / r["log"]).is_file()}
            seen["build_notes"] = (wd / "build-notes.md").exists()
            (wd / out_name).write_text("ok\n", encoding="utf-8")
        return capture

    def _real_gate_round(self) -> None:
        """Run a REAL bundle-scoped gate so check-gates.json + gate-logs/ are the
        production artifacts (gates.run_gates → gates.py:157/544), not hand-written."""
        (self.d / "patch.diff").write_text("--- a\n+++ b\n", encoding="utf-8")
        self.cfg.gates_checks = [self._EVIDENCE_GATE]
        gates.run_gates(self.d, self.cfg)
        (self.d / "build-notes.md").write_text("builder framing — must not leak\n",
                                               encoding="utf-8")
        self.assertTrue((self.d / state.GATE_LOGS_DIR / "T3-log.log").exists())

    def test_sandbox_seeds_gate_logs_so_every_row_log_resolves(self) -> None:
        # #403: each check-gates.json row carries `log: gate-logs/<rule_id>.log` (the full
        # captured output, gates.py:544) — the one artifact that lets the reviewer
        # adjudicate a row whose oracle it cannot re-run. Seeding copied file NAMES only,
        # so the row referenced a path that did not resolve in the leaf's cwd.
        self._real_gate_round()
        seen: dict = {}
        orig = leaves._invoke
        leaves._invoke = self._sandbox_probe(seen)
        try:
            leaves._run_review_sandboxed(self.d, self.cfg)
        finally:
            leaves._invoke = orig
        self.assertTrue(seen.get("logged_rows"), "no row carried a `log` key to resolve")
        # EVERY path a frozen row references resolves inside the leaf's cwd…
        self.assertTrue(all(seen["resolved"].values()), seen.get("resolved"))
        # …and it is the real evidence: header + verbatim output, not an empty stand-in.
        text = seen["texts"]["gate-logs/T3-log.log"]
        self.assertIn("# cmd: ", text)
        self.assertIn("evidence-first-line\nevidence-last-line\n", text)
        # …while independence still holds: the builder's rationale stays out.
        self.assertFalse(seen.get("build_notes"))

    def test_advisory_sandbox_seeds_gate_logs_too(self) -> None:
        # Both seeding call sites stay in step (leaves.py:1890/2205): the advisory leaves
        # share the reviewer's sandbox contract, so they get the same evidence.
        self._real_gate_round()
        seen: dict = {}
        orig = leaves._invoke
        leaves._invoke = self._sandbox_probe(seen, out_name="check-advisory-lens.md")
        try:
            leaves._run_advisory_sandboxed(
                self.d, self.cfg, LeafConfig(mode="command", family="codex"),
                {"id": "lens"}, "lens")
        finally:
            leaves._invoke = orig
        self.assertTrue(seen.get("logged_rows"))
        self.assertTrue(all(seen["resolved"].values()), seen.get("resolved"))
        self.assertFalse(seen.get("build_notes"))

    def test_gate_log_seed_failure_does_not_abort_check(self) -> None:
        # Best-effort, exactly like the agents seed (#161): an unreadable/failing copy
        # degrades to a no-op + the §6 placeholder — an OSError must never abort Check.
        self._real_gate_round()
        orig = leaves._invoke
        leaves._invoke = lambda *a, **k: None  # returns, writes nothing → placeholder
        try:
            with mock.patch.object(leaves.shutil, "copytree",
                                   side_effect=OSError("unreadable gate log")):
                with redirect_stderr(io.StringIO()):
                    leaves._run_review_sandboxed(self.d, self.cfg)  # must NOT raise
        finally:
            leaves._invoke = orig
        self.assertIn("NOT COMPLETED",
                      (self.d / "check-review.md").read_text(encoding="utf-8"))

    def test_sandbox_without_gate_logs_is_a_no_op(self) -> None:
        # An older bundle / a stub gate round has no gate-logs/: the seed is a no-op and
        # the leaf runs exactly as before (no crash, no empty directory invented).
        (self.d / "patch.diff").write_text("x\n", encoding="utf-8")
        (self.d / "check-gates.json").write_text('{"rows": []}\n', encoding="utf-8")
        seen: dict = {}
        orig = leaves._invoke
        leaves._invoke = self._sandbox_probe(seen)
        try:
            leaves._run_review_sandboxed(self.d, self.cfg)
        finally:
            leaves._invoke = orig
        self.assertEqual(seen.get("logged_rows"), [])
        self.assertIn("ok", (self.d / "check-review.md").read_text(encoding="utf-8"))

    def test_reviewer_contract_routes_unrepeatable_gate_to_its_log(self) -> None:
        # The contract text must stop being false about the sandbox contents, and must
        # send a row it cannot re-run to gate-logs/ instead of an automatic escalation —
        # the driver-side prompt and the vendored role body saying the same thing.
        prompt = leaves._REVIEW_PROMPT
        self.assertIn("gate-logs/", prompt)
        self.assertNotIn("You have ONLY patch.diff, brief.md and check-gates.json", prompt)
        self.assertIn("gate-logs/", leaves._advisory_prompt({}, "lens"))
        agents = Path(__file__).resolve().parents[1] / "agents"
        # The role body ships as `.md.jinja` in the template repo and as the rendered
        # `.md` in an instance — assert on whichever this checkout carries.
        role_path = next((p for p in (agents / "reviewer.md.jinja", agents / "reviewer.md")
                          if p.exists()), None)
        self.assertIsNotNone(role_path, f"no reviewer role body under {agents}")
        role = role_path.read_text(encoding="utf-8")
        self.assertIn("gate-logs/", role)
        self.assertIn("$PDCA_WORKTREE`-scoped by design", role)

    def _exempt(self, *commands: str) -> None:
        """Grant a leaf sandbox exemption, on a family that can actually be BOUNDED.

        Only a family with `settings_scope_argv` (claude: `--setting-sources project`) can be
        confined to the harness's own settings; without that, the operator's user-scope
        `excludedCommands` concatenate into the leaf and the list is a floor, not a ceiling.
        So the exemption is claude-only by construction (#288 review) — the default stub
        reviewer here is codex, which is refused (asserted separately below).
        """
        self.cfg.reviewer = LeafConfig(mode="stub", family="claude")
        self.cfg.leaf_unsandboxed_commands = list(commands)

    def _project_settings(self, payload: dict) -> None:
        cdir = self.cfg.root / ".claude"
        cdir.mkdir(parents=True, exist_ok=True)
        (cdir / "settings.json").write_text(json.dumps(payload), encoding="utf-8")

    def _capture_sandbox_settings(self) -> dict:
        """Run the sandboxed reviewer, returning what landed at <sandbox>/.claude/settings.json."""
        (self.d / "patch.diff").write_text("x\n", encoding="utf-8")
        (self.d / "check-gates.json").write_text("{}\n", encoding="utf-8")
        seen: dict = {}
        orig = leaves._invoke

        def capture(leaf, workdir, prompt, **k):
            f = Path(workdir) / ".claude" / "settings.json"
            seen["exists"] = f.exists()
            seen["content"] = json.loads(f.read_text(encoding="utf-8")) if f.exists() else None
            seen["extra_argv"] = list(k.get("extra_argv") or [])
            seen["workdir"] = Path(workdir)
            (Path(workdir) / "check-review.md").write_text("ok\n", encoding="utf-8")

        leaves._invoke = capture
        try:
            leaves._run_review_sandboxed(self.d, self.cfg)
        finally:
            leaves._invoke = orig
        return seen

    def _assert_seeds_the_deny_policy_and_no_grant(self) -> None:
        """#916: a claude reviewer is ALWAYS seeded the fail-closed deny policy and confined to
        it, and a grant that is off adds nothing beside it. codex is unchanged: no file."""
        self.cfg.reviewer = LeafConfig(mode="stub", family="claude")
        seen = self._capture_sandbox_settings()
        self.assertTrue(seen["exists"])
        sbx = seen["content"]["sandbox"]
        self.assertEqual({key: sbx.get(key) for key in _BOUNDARY}, _BOUNDARY)
        self.assertTrue(sbx["filesystem"]["denyRead"])            # the deny policy…
        self.assertTrue(sbx["credentials"]["envVars"])
        self.assertNotIn("network", sbx)                          # …and none of the grant
        self.assertNotIn("excludedCommands", sbx)
        self.assertEqual(set(seen["content"]), {"sandbox", "permissions"})
        self.assertEqual(set(seen["content"]["permissions"]), {"deny"})  # a deny grants nothing
        self.assertIn("--setting-sources", seen["extra_argv"])
        argv = seen["extra_argv"]
        self.assertEqual(argv[argv.index("--setting-sources") + 1], "project")
        self.cfg.reviewer = LeafConfig(mode="stub", family="codex")
        self.assertFalse(self._capture_sandbox_settings()["exists"])   # (g) codex: as today

    def test_sandbox_seeds_project_sandbox_settings(self) -> None:
        # #261: Claude Code loads project settings from `.claude/settings.json` relative to
        # the subprocess cwd. The reviewer runs in a temp cwd, so the project's sandbox
        # policy — notably sandbox.network.allowLocalBinding — never applied, and every
        # loopback-socket runtime test failed to bind before its assertion ran.
        self._project_settings({
            "sandbox": {"network": {"allowLocalBinding": True}},
            "permissions": {"allow": ["Edit", "Write"]},
        })
        seen = self._capture_sandbox_settings()
        self.assertTrue(seen["exists"])
        self.assertIs(seen["content"]["sandbox"]["network"]["allowLocalBinding"], True)
        # ONLY the loopback grant travels — the project's Edit/Write allow-list must not
        # widen the reviewer's surface past what its `tools:` frontmatter grants.
        self.assertNotIn("permissions", seen["content"])

    def test_never_seeds_excluded_commands_or_the_whole_sandbox_block(self) -> None:
        # PR #268 review (codex): docs 05 tells a project to use `sandbox.excludedCommands`
        # as the workaround for its GATES. Copying the whole `sandbox` object would carry
        # that into the reviewer's cwd, letting it run the excluded command OUTSIDE the
        # sandbox — a capability its `tools:` grant never gave it. The seed is an ALLOW-LIST
        # of named network keys, so `excludedCommands` / `enabled` can never ride along.
        #
        # #277 deliberately ADDED `allowedDomains` to that allow-list (the reviewer's
        # prior-art check needs api.github.com), so it is now carried — by name, not by a
        # loosened copy. The exclusions below are the part that must never change.
        self._project_settings({"sandbox": {
            "enabled": True,
            "excludedCommands": ["cargo *"],
            "network": {"allowLocalBinding": True, "allowedDomains": ["api.github.com"]},
        }})
        seen = self._capture_sandbox_settings()
        self.assertEqual(seen["content"], {"sandbox": {"network": {
            "allowLocalBinding": True, "allowedDomains": ["api.github.com"]}}})
        # the load-bearing exclusions
        self.assertNotIn("excludedCommands", seen["content"]["sandbox"])
        self.assertNotIn("enabled", seen["content"]["sandbox"])
        self.assertNotIn("permissions", seen["content"])

    def test_network_grant_is_seeded_for_the_prior_art_check(self) -> None:
        # #277: the reviewer's prior-art check needs the closed/rejected-PR corpus via
        # `gh pr list --state closed` → api.github.com. Without the grant it can never be
        # settled mechanically and is forced NEEDS-HUMAN on every bundle.
        self._project_settings({"sandbox": {"network": {
            "allowedDomains": ["github.com", "api.github.com"]}}})
        seen = self._capture_sandbox_settings()
        self.assertEqual(seen["content"]["sandbox"]["network"]["allowedDomains"],
                         ["github.com", "api.github.com"])

    def test_an_empty_domain_list_is_off_and_seeds_no_grant(self) -> None:
        # This is how the grant ships: documented in settings.json, but OFF. An empty list
        # must not reach the leaf as a configured (empty) network policy. Since #916 a claude
        # leaf is seeded its deny policy regardless — with no `network` key beside it.
        self._project_settings({"sandbox": {"network": {"allowedDomains": []}}})
        self._assert_seeds_the_deny_policy_and_no_grant()

    def test_the_shipped_default_seeds_only_the_loopback_grant(self) -> None:
        # The template's own .claude/settings.json: loopback ON (#261), domains OFF (#277).
        self._project_settings({"sandbox": {"network": {
            "allowLocalBinding": True, "allowedDomains": []}}})
        seen = self._capture_sandbox_settings()
        self.assertEqual(seen["content"], {"sandbox": {"network": {"allowLocalBinding": True}}})

    def test_denied_domains_are_carried(self) -> None:
        self._project_settings({"sandbox": {"network": {"deniedDomains": ["evil.example"]}}})
        seen = self._capture_sandbox_settings()
        self.assertEqual(seen["content"]["sandbox"]["network"]["deniedDomains"],
                         ["evil.example"])

    def test_a_non_list_domain_grant_seeds_no_grant(self) -> None:
        self._project_settings({"sandbox": {"network": {"allowedDomains": "github.com"}}})
        self._assert_seeds_the_deny_policy_and_no_grant()

    def test_named_conformance_command_is_exempted_from_the_sandbox(self) -> None:
        # #276: a Docker-backed conformance gate is denied the docker socket inside the leaf
        # sandbox even on a Docker-capable host, so its evidence always defers to a human.
        # Naming the command exempts THAT COMMAND — not the socket, not the whole leaf.
        self._exempt("cargo xtask fdb-conformance")
        self._project_settings({"sandbox": {"network": {"allowLocalBinding": True}}})
        seen = self._capture_sandbox_settings()
        self.assertEqual(seen["content"]["sandbox"]["excludedCommands"],
                         ["cargo xtask fdb-conformance"])

    def test_the_exemption_list_comes_from_pdca_toml_not_the_project_settings(self) -> None:
        # THE load-bearing distinction (#268 doctrine, preserved). The project's own
        # `sandbox.excludedCommands` is its GATE workaround — inheriting it would let the leaf
        # run whatever the operator exempted for CI. A leaf's exemption is declared in
        # pdca.toml, deliberately, and nowhere else.
        self.cfg.leaf_unsandboxed_commands = []                       # harness grants nothing
        self._project_settings({"sandbox": {
            "excludedCommands": ["docker *", "rm -rf /"],             # the operator's own list
            "network": {"allowLocalBinding": True},
        }})
        seen = self._capture_sandbox_settings()
        self.assertNotIn("excludedCommands", seen["content"]["sandbox"])

    def test_the_harness_list_does_not_merge_with_the_project_list(self) -> None:
        # Even when BOTH exist, only the harness-declared commands reach the leaf.
        self._exempt("cargo xtask fdb-conformance")
        self._project_settings({"sandbox": {"excludedCommands": ["docker *"]}})
        seen = self._capture_sandbox_settings()
        self.assertEqual(seen["content"]["sandbox"]["excludedCommands"],
                         ["cargo xtask fdb-conformance"])

    def test_no_exemptions_by_default(self) -> None:
        # Off unless declared: an instance that names nothing gets a fully sandboxed leaf.
        self._project_settings({"sandbox": {"network": {"allowLocalBinding": True}}})
        seen = self._capture_sandbox_settings()
        self.assertNotIn("excludedCommands", seen["content"]["sandbox"])

    def test_the_exemption_is_seeded_without_any_project_settings(self) -> None:
        # PR #288 review (codex). The exemption list is HARNESS-owned (pdca.toml), so it must
        # not depend on the project having a `.claude/settings.json` at all. Gating it on that
        # file made the documented Docker exemption silently do nothing for an instance
        # without one — the leaf stayed sandboxed and still deferred to a human confirmer.
        self._exempt("cargo xtask fdb-conformance")
        self.assertFalse((self.cfg.root / ".claude" / "settings.json").is_file())
        seen = self._capture_sandbox_settings()
        sbx = dict(seen["content"]["sandbox"])
        self.assertIn("denyRead", sbx.pop("filesystem", {}))  # #916: the deny policy beside it
        self.assertIn("envVars", sbx.pop("credentials", {}))
        self.assertEqual(sbx, {
            "enabled": True,
            "excludedCommands": ["cargo xtask fdb-conformance"],
            "allowUnsandboxedCommands": False,
            "failIfUnavailable": True})
        self.assertEqual(set(seen["content"]), {"sandbox", "permissions"})

    def test_an_unparseable_settings_file_still_seeds_the_exemption(self) -> None:
        # A corrupt settings.json costs the NETWORK grant and nothing else.
        cdir = self.cfg.root / ".claude"
        cdir.mkdir(parents=True, exist_ok=True)
        (cdir / "settings.json").write_text("{ not json", encoding="utf-8")
        self._exempt("cargo xtask fdb-conformance")
        buf = io.StringIO()
        with redirect_stderr(buf):
            seen = self._capture_sandbox_settings()      # must NOT raise
        self.assertEqual(seen["content"]["sandbox"]["excludedCommands"],
                         ["cargo xtask fdb-conformance"])
        self.assertNotIn("network", seen["content"]["sandbox"])   # …but no network grant
        self.assertIn("no network grant", buf.getvalue())

    def test_nothing_granted_still_seeds_the_deny_policy(self) -> None:
        # #916 reverses "no settings, no exemption ⇒ no file": the claude reviewer re-runs the
        # patch's tests on the operator's host, so it is ALWAYS seeded the fail-closed deny
        # policy — and nothing more, when nothing is granted.
        self.cfg.leaf_unsandboxed_commands = []
        self._assert_seeds_the_deny_policy_and_no_grant()

    def test_an_exemption_alone_is_enough_to_seed(self) -> None:
        # No network grant at all, but a named command ⇒ it lands in the seeded file.
        self._exempt("cargo xtask tikv-conformance")
        self._project_settings({"permissions": {"allow": ["Read"]}})
        seen = self._capture_sandbox_settings()
        sbx = dict(seen["content"]["sandbox"])
        self.assertIn("denyRead", sbx.pop("filesystem", {}))  # #916: the deny policy beside it
        self.assertIn("envVars", sbx.pop("credentials", {}))
        self.assertEqual(sbx, {
            "enabled": True,
            "excludedCommands": ["cargo xtask tikv-conformance"],
            "allowUnsandboxedCommands": False,
            "failIfUnavailable": True})
        # The project's own allow-list never rides along; the harness's denies do.
        self.assertEqual(set(seen["content"]["permissions"]), {"deny"})

    def test_the_exemption_list_is_a_ceiling_not_a_floor(self) -> None:
        """PR #288 review (codex). An exemption LIST does not bound what escapes the sandbox.
        Claude Code's `allowUnsandboxedCommands` defaults to TRUE (settings schema, v2.1.207:
        `sandbox?.allowUnsandboxedCommands ?? true`), and while true the model may retry ANY
        sandbox-denied command with `dangerouslyDisableSandbox` and have it run unconfined. So
        seeding only `excludedCommands` left the named list a floor: "only these commands run
        outside the sandbox" — which pdca.toml, docs 05 and the seed's own docstring all
        promise — was simply not true. Setting it false makes `dangerouslyDisableSandbox`
        "completely ignored" (the schema's own words), so the list becomes the only way out."""
        self._exempt("cargo xtask fdb-conformance")
        seen = self._capture_sandbox_settings()
        self.assertIs(seen["content"]["sandbox"]["allowUnsandboxedCommands"], False)

    def test_an_exempted_leaf_is_confined_to_the_harnesss_own_settings(self) -> None:
        """PR #288 review (codex), the second hole — and the one no seeded file can close.

        Array-valued settings CONCATENATE across scopes (user → project → local → managed):
        the CLI folds each scope through a merge customizer that unions any two arrays, and the
        union is MONOTONIC — no scope can remove what a lower one added. So a maintainer whose
        own `~/.claude/settings.json` exempts `docker *` for their INTERACTIVE use has that
        merged straight into the leaf, and the harness's list is a floor, not the promised
        ceiling. Since nothing we WRITE can subtract, the only fix is to stop the lower scope
        loading at all: `--setting-sources project`.
        """
        self._exempt("cargo xtask fdb-conformance")
        seen = self._capture_sandbox_settings()
        argv = seen["extra_argv"]
        self.assertIn("--setting-sources", argv)
        self.assertEqual(argv[argv.index("--setting-sources") + 1], "project")

    def _failing_seed(self):
        """Make ONLY the seed's own write fail (ENOSPC) — the fixture's writes, the error log
        and the placeholder still land."""
        real_write = Path.write_text

        def enospc(path, *a, **k):
            if path.name == "settings.json":
                raise OSError(28, "No space left on device (ENOSPC)")
            return real_write(path, *a, **k)

        return mock.patch.object(Path, "write_text", enospc)

    def test_a_failed_seed_never_leaves_the_leaf_unsandboxed(self) -> None:
        """PR #290 review (codex), then #916.

        #290: a failed seed write still passed `--setting-sources project`, so the leaf loaded
        ONLY project scope — the file that had just failed to be written — and ran COMPLETELY
        unconfined. Its answer was to withhold the flag and run the leaf under the operator's
        ambient sandbox. #916: the boundary is now the seeded file itself (the credential
        confinement exists nowhere else), and the ambient settings may hold no sandbox at all —
        so there is nothing to fall back to. The claude leaf is NOT spawned; a settled error log
        and a `startup-empty` placeholder say why, naming the seed path and the OSError.
        """
        self._exempt("cargo xtask fdb-conformance")
        with self._failing_seed(), redirect_stderr(io.StringIO()):
            seen = self._capture_sandbox_settings()
        self.assertEqual(seen, {})                                  # never spawned
        text = (self.d / "check-review.md").read_text(encoding="utf-8")
        self.assertEqual(assemble.leaf_status(text), assemble.LEAF_STATUS_STARTUP)
        self.assertIn("could not write the sandbox policy", text)   # the widened prose
        for named in ("/.claude/settings.json", "No space left on device"):
            self.assertIn(named, text)                              # the seed path + OSError
        error_log = self.d / state.REVIEW_ERROR_LOG
        self.assertTrue(state.leaf_ran_and_failed(error_log))      # SETTLED, as a spent leaf's
        self.assertIn("/.claude/settings.json", error_log.read_text(encoding="utf-8"))
        self.assertFalse(leaves.review_never_ran(self.d))           # its existing route
        # (g) codex: the seed is not its sandbox, so a failed write costs it nothing it reads.
        self.cfg.reviewer = LeafConfig(mode="stub", family="codex")
        self._project_settings({"sandbox": {"network": {"allowLocalBinding": True}}})
        with self._failing_seed(), redirect_stderr(io.StringIO()):
            seen = self._capture_sandbox_settings()
        self.assertFalse(seen["exists"])                            # spawned, as before
        self.assertNotIn("--setting-sources", seen["extra_argv"])

    def test_an_exempted_leaf_actually_has_a_sandbox_to_be_bounded_by(self) -> None:
        """PR #290 review (codex). Without this key the whole feature was worse than useless.

        `sandbox.enabled` DEFAULTS TO FALSE (`sandbox?.enabled ?? false`), and
        `failIfUnavailable` is gated on it (`enabled && … && failIfUnavailable`). Worse:
        `--setting-sources project` (#288) drops the user/local scope — exactly where an
        operator's `sandbox.enabled: true` lives. So BOUNDING the exemption was REMOVING the
        sandbox it claims to bound: the leaf ran fully unconfined, every command escaped, and
        the fail-closed guard never fired — while pdca.toml and docs 05 promised a boundary.

        Verified end-to-end: with these keys but no `enabled`, a leaf starts silently on a
        socat-less host; with it, it refuses — "sandbox required but unavailable … refusing to
        start without a working sandbox".
        """
        self._exempt("cargo xtask fdb-conformance")
        seen = self._capture_sandbox_settings()
        self.assertIs(seen["content"]["sandbox"]["enabled"], True)

    def test_a_leaf_with_no_exemption_still_gets_the_failclosed_sandbox(self) -> None:
        # #916: `enabled` used to ride WITH the exemption, so an instance granting none kept its
        # ambient policy — possibly no sandbox at all — while the reviewer re-ran untrusted
        # tests. A claude leaf now gets it regardless, the network grant merged beside it;
        # codex, which never reads this file, still gets only the grant.
        self.cfg.leaf_unsandboxed_commands = []
        self._project_settings({"sandbox": {"network": {"allowLocalBinding": True}}})
        self.cfg.reviewer = LeafConfig(mode="stub", family="claude")
        sbx = self._capture_sandbox_settings()["content"]["sandbox"]
        self.assertEqual({key: sbx.get(key) for key in _BOUNDARY}, _BOUNDARY)
        self.assertIs(sbx["network"]["allowLocalBinding"], True)
        self.cfg.reviewer = LeafConfig(mode="stub", family="codex")
        self.assertNotIn("enabled", self._capture_sandbox_settings()["content"]["sandbox"])

    def test_an_exempted_leaf_refuses_to_run_unsandboxed(self) -> None:
        """Issue #289 — the hole that swallows the other two whole.

        Claude Code's sandbox does NOT fail closed. With `sandbox.enabled` true and a
        dependency missing (observed: `socat`), it DISABLES the sandbox, warns, and runs every
        command unconfined. A bounded exemption on top of no sandbox at all is not bounded — it
        is nothing, while pdca.toml and docs 05 both promise the leaf is confined to the named
        commands. `failIfUnavailable` makes the leaf REFUSE to start instead ("Exit with an
        error at startup if sandbox.enabled is true but the sandbox cannot start").
        """
        self._exempt("cargo xtask fdb-conformance")
        seen = self._capture_sandbox_settings()
        self.assertIs(seen["content"]["sandbox"]["failIfUnavailable"], True)

    def test_a_codex_leaf_is_not_forced_to_fail(self) -> None:
        # (g) of #916: codex never reads the seeded file, so it gets no `failIfUnavailable`
        # it could not honour. A claude leaf is forced to refuse, exemption or not — see
        # `_assert_seeds_the_deny_policy_and_no_grant`.
        self.cfg.reviewer = LeafConfig(mode="stub", family="codex")
        self.cfg.leaf_unsandboxed_commands = []
        self._project_settings({"sandbox": {"network": {"allowLocalBinding": True}}})
        seen = self._capture_sandbox_settings()
        self.assertNotIn("failIfUnavailable", seen["content"]["sandbox"])
    def test_a_codex_leaf_gets_the_network_grant_that_reaches_docker(self) -> None:
        """Issue #291. #276's whole goal — a Docker-gated conformance leg earning its green at
        Check — was UNMET for codex, the harness's DEFAULT reviewer and the family whose
        NEEDS-HUMAN notes #276 quotes. It got a refusal and a docs line saying it was "out of
        harness scope". Both were wrong: it is one config flag.

        Verified on codex-cli 0.142.3, on a Docker-capable host: `--sandbox workspace-write`
        alone denies `docker ps`; adding `sandbox_workspace_write.network_access=true` yields
        `server=29.6.1`. The denial is codex's seccomp/network layer, NOT the filesystem — a
        relayed socket in a granted writable dir is refused too — so no path grant can fix it.
        The filesystem stays confined either way (a write outside the workspace is denied).
        """
        self.cfg.reviewer = LeafConfig(mode="stub", family="codex")
        self.cfg.leaf_network_access = True
        argv = self._capture_sandbox_settings()["extra_argv"]
        self.assertIn("-c", argv)
        self.assertIn("sandbox_workspace_write.network_access=true", argv)

    def test_no_network_grant_by_default(self) -> None:
        # Opt-in: it opens the socket/network layer for EVERY command in the leaf, so it never
        # rides along with anything else.
        self.cfg.reviewer = LeafConfig(mode="stub", family="codex")
        argv = self._capture_sandbox_settings()["extra_argv"]
        self.assertNotIn("sandbox_workspace_write.network_access=true", argv)

    def test_the_network_grant_does_not_ride_on_the_command_exemption(self) -> None:
        # THE distinction (#291). `unsandboxed_commands` promises "only these commands leave the
        # sandbox". codex's grant frees the network for EVERY command, so honouring that key
        # with this flag would silently break the promise. Separate keys, separate opt-ins.
        self.cfg.reviewer = LeafConfig(mode="stub", family="codex")
        self.cfg.leaf_unsandboxed_commands = ["cargo xtask fdb-conformance"]  # NOT network
        buf = io.StringIO()
        with redirect_stderr(buf):
            argv = self._capture_sandbox_settings()["extra_argv"]
        self.assertNotIn("sandbox_workspace_write.network_access=true", argv)
        self.assertIn("network_access", buf.getvalue())   # …but the refusal names the fix

    def test_the_refusal_warning_states_the_posture_the_leaf_actually_gets(self) -> None:
        """PR #292 review (local codex pass). With BOTH keys set on codex, the per-command
        exemption is correctly refused — but the same run then appends the network grant. The
        warning still said "The leaf stays fully sandboxed", which was simply false; a warning
        that misstates the active security posture is worse than no warning at all."""
        self.cfg.reviewer = LeafConfig(mode="stub", family="codex")
        self.cfg.leaf_unsandboxed_commands = ["cargo xtask fdb-conformance"]   # refused…
        self.cfg.leaf_network_access = True                                    # …but this IS on
        buf = io.StringIO()
        with redirect_stderr(buf):
            argv = self._capture_sandbox_settings()["extra_argv"]
        self.assertIn("sandbox_workspace_write.network_access=true", argv)   # the grant is live
        warning = buf.getvalue()
        self.assertNotIn("stays fully sandboxed", warning)     # …so it must not claim otherwise
        self.assertIn("socket/network layer IS open", warning)

    def test_claude_does_not_take_the_blanket_network_grant(self) -> None:
        # claude scopes network by DOMAIN (`allowedDomains`, #277), which is strictly better
        # where it exists — so it must not also get codex's blanket opener.
        self.cfg.reviewer = LeafConfig(mode="stub", family="claude")
        self.cfg.leaf_network_access = True
        argv = self._capture_sandbox_settings()["extra_argv"]
        self.assertNotIn("sandbox_workspace_write.network_access=true", argv)

    def test_a_codex_leaf_gets_no_confinement_flag(self) -> None:
        # (g) of #916: codex has no flag that confines it to the harness's settings, so its
        # argv is as before. A claude leaf carries `--setting-sources project` exemption or
        # not — see `_assert_seeds_the_deny_policy_and_no_grant`.
        self.cfg.reviewer = LeafConfig(mode="stub", family="codex")
        self.cfg.leaf_unsandboxed_commands = []
        seen = self._capture_sandbox_settings()
        self.assertNotIn("--setting-sources", seen["extra_argv"])

    def test_a_family_that_cannot_be_bounded_is_refused_the_exemption(self) -> None:
        # Fail closed. codex has no way to be confined to the harness's settings (it does not
        # read them at all), so an exemption there could only ever be unbounded. Refuse it and
        # say why, rather than grant a boundary that does not hold.
        self.cfg.reviewer = LeafConfig(mode="stub", family="codex")
        self.cfg.leaf_unsandboxed_commands = ["cargo xtask fdb-conformance"]
        buf = io.StringIO()
        with redirect_stderr(buf):
            seen = self._capture_sandbox_settings()
        self.assertFalse(seen["exists"])                     # nothing granted at all
        self.assertIn("NOT granted", buf.getvalue())

    def test_a_codex_leaf_is_not_handed_claude_policy(self) -> None:
        # (g) of #916: the seeded file is not codex's sandbox, so it carries no claude
        # boundary key for it. A claude leaf has the escape hatch closed exemption or not.
        self.cfg.reviewer = LeafConfig(mode="stub", family="codex")
        self.cfg.leaf_unsandboxed_commands = []
        self._project_settings({"sandbox": {"network": {"allowLocalBinding": True}}})
        seen = self._capture_sandbox_settings()
        self.assertNotIn("allowUnsandboxedCommands", seen["content"]["sandbox"])

    def test_the_socket_wide_grant_is_never_seeded(self) -> None:
        # We deliberately do NOT ship `allowAllUnixSockets`: it would let ANY command the leaf
        # runs reach the docker socket, and a root-owned daemon (the common setup) is
        # root-adjacent. It is not in the allow-list, so configuring it cannot reach a leaf.
        self._project_settings({"sandbox": {
            "allowAllUnixSockets": True,
            "network": {"allowLocalBinding": True},
        }})
        seen = self._capture_sandbox_settings()
        self.assertNotIn("allowAllUnixSockets", seen["content"]["sandbox"])

    def test_a_false_grant_is_carried_faithfully(self) -> None:
        self._project_settings({"sandbox": {"network": {"allowLocalBinding": False}}})
        seen = self._capture_sandbox_settings()
        self.assertIs(seen["content"]["sandbox"]["network"]["allowLocalBinding"], False)

    def test_no_sandbox_key_seeds_no_grant(self) -> None:
        # An instance that configures no sandbox gets no grant — and, since #916, its claude
        # reviewer still gets the deny policy (the project's allow-list never rides along).
        self._project_settings({"permissions": {"allow": ["Read"]}})
        self._assert_seeds_the_deny_policy_and_no_grant()

    def test_sandbox_block_without_the_grant_seeds_no_grant(self) -> None:
        # A project that configures a sandbox but not loopback binding has no grant to carry,
        # and its own `excludedCommands` never ride along (#268). #916: the claude reviewer
        # runs under the harness's deny policy instead of the ambient one.
        self._project_settings({"sandbox": {"enabled": True, "excludedCommands": ["cargo *"]}})
        self._assert_seeds_the_deny_policy_and_no_grant()

    def test_non_boolean_grant_seeds_no_grant(self) -> None:
        self._project_settings({"sandbox": {"network": {"allowLocalBinding": "yes"}}})
        self._assert_seeds_the_deny_policy_and_no_grant()

    def test_absent_project_settings_seeds_no_grant(self) -> None:
        self._assert_seeds_the_deny_policy_and_no_grant()

    def test_malformed_project_settings_does_not_abort_check(self) -> None:
        # Best-effort, like the agent seeding: a corrupt settings.json degrades to a no-op.
        # (On codex, with no pdca.toml exemption declared there is nothing else to grant, so no
        # file is written at all; a claude leaf still gets its #916 deny policy. The
        # exemption's independence from this file is pinned separately.)
        self.cfg.reviewer = LeafConfig(mode="stub", family="codex")
        cdir = self.cfg.root / ".claude"
        cdir.mkdir(parents=True, exist_ok=True)
        (cdir / "settings.json").write_text("{ not json", encoding="utf-8")
        buf = io.StringIO()
        with redirect_stderr(buf):
            seen = self._capture_sandbox_settings()          # must NOT raise
        self.assertFalse(seen["exists"])
        self.assertIn("could not read sandbox settings", buf.getvalue())

    def test_advisory_sandbox_seeds_settings_too(self) -> None:
        # The advisory leaves hit the same bind wall as the main reviewer (#261 names
        # advisory explicitly), so they get the same policy.
        self._project_settings({"sandbox": {"network": {"allowLocalBinding": True}}})
        (self.d / "patch.diff").write_text("x\n", encoding="utf-8")
        (self.d / "check-gates.json").write_text("{}\n", encoding="utf-8")
        seen: dict = {}
        orig = leaves._invoke

        def capture(leaf, workdir, prompt, **k):
            f = Path(workdir) / ".claude" / "settings.json"
            seen["content"] = json.loads(f.read_text(encoding="utf-8")) if f.exists() else None
            (Path(workdir) / "check-advisory-lens.md").write_text("ok\n", encoding="utf-8")

        leaves._invoke = capture
        try:
            leaves._run_advisory_sandboxed(
                self.d, self.cfg, LeafConfig(mode="command", family="claude"),
                {"id": "lens", "role": "a lens"}, "lens")
        finally:
            leaves._invoke = orig
        self.assertIs(seen["content"]["sandbox"]["network"]["allowLocalBinding"], True)

    # -- #916: a claude Check leaf always runs under a fail-closed, read-denying policy ------

    def _linked_dir(self, name: str) -> tuple[Path, Path]:
        """A directory reached through a symlink: (the link, the resolved real dir)."""
        real = self.tmp / f"{name}-real"
        real.mkdir(exist_ok=True)
        link = self.tmp / f"{name}-link"
        if not link.is_symlink():
            link.symlink_to(real, target_is_directory=True)
        return link, real.resolve()

    @contextmanager
    def _credential_env(self, *, passwd_home: Path | None = None, **named: str):
        """HOME behind a symlink — so every default location has two spellings — every
        location variable unset, then ``named`` set (``HOME`` included). The home the
        password database records is ``passwd_home``, by default that same HOME (an ordinary
        host), so no test reads the runner's real one."""
        home, _real = self._linked_dir("home")
        env = {k: v for k, v in os.environ.items() if k not in _CREDENTIAL_LOCATION_VARS}
        env["HOME"] = str(home)
        env.update(named)
        entry = _passwd_entry(passwd_home if passwd_home is not None else home)
        with mock.patch.dict(os.environ, env, clear=True), \
                mock.patch("pwd.getpwuid", return_value=entry):
            yield

    def _check_policy(self, *, passwd_home: Path | None = None, **named: str) -> dict:
        """The policy a claude reviewer is seeded under ``_credential_env(...)``."""
        self.cfg.reviewer = LeafConfig(mode="stub", family="claude")
        with self._credential_env(passwd_home=passwd_home, **named):
            seen = self._capture_sandbox_settings()
        self.assertTrue(seen["exists"], "no policy was seeded for the claude reviewer")
        self.assertIn("filesystem", seen["content"]["sandbox"])
        self.assertIn("credentials", seen["content"]["sandbox"])
        return seen["content"]

    @staticmethod
    def _expected(given: Path, real: Path, is_dir: bool) -> tuple[set[str], set[str]]:
        """``denyRead`` entries and ``Read(...)`` rules for one location, both spellings."""
        paths = {str(given), str(real)}
        return paths, {f"Read(/{p}/**)" if is_dir else f"Read(/{p})" for p in paths}

    def test_a_claude_advisory_is_seeded_and_confined_like_the_reviewer(self) -> None:
        # (a): a claude Check advisory with no `[leaves.sandbox]` keys gets the same seeded
        # policy as the reviewer and the same confinement flag. On main it got no file at all
        # and ran under the operator's ambient settings.
        (self.d / "patch.diff").write_text("x\n", encoding="utf-8")
        (self.d / "check-gates.json").write_text("{}\n", encoding="utf-8")
        seen: dict = {}
        orig = leaves._invoke

        def capture(leaf, workdir, prompt, **k):
            f = Path(workdir) / ".claude" / "settings.json"
            seen["content"] = json.loads(f.read_text(encoding="utf-8")) if f.exists() else None
            seen["extra_argv"] = list(k.get("extra_argv") or [])
            (Path(workdir) / "check-advisory-lens.md").write_text("ok\n", encoding="utf-8")

        leaves._invoke = capture
        try:
            leaves._run_advisory_sandboxed(
                self.d, self.cfg, LeafConfig(mode="command", family="claude"),
                {"id": "lens"}, "lens")
        finally:
            leaves._invoke = orig
        self.assertIsNotNone(seen["content"], "no policy was seeded for the claude advisory")
        sbx = seen["content"]["sandbox"]
        self.assertEqual({key: sbx.get(key) for key in _BOUNDARY}, _BOUNDARY)
        self.assertIn("--setting-sources", seen["extra_argv"])
        argv = seen["extra_argv"]
        self.assertEqual(argv[argv.index("--setting-sources") + 1], "project")
        self.cfg.reviewer = LeafConfig(mode="stub", family="claude")
        self.assertEqual(seen["content"], self._capture_sandbox_settings()["content"])

    def test_the_seeded_policy_denies_every_named_credential_location(self) -> None:
        # (b): every location of the named minimum, absolute, as given AND symlink-resolved, in
        # `sandbox.filesystem.denyRead` and as a `Read(...)` deny (`/**` for a directory, bare
        # for a file). None of them exists on disk: a file created later must not be readable.
        home, home_real = self._linked_dir("home")
        cfg_link, cfg_real = self._linked_dir("cfg")
        self.assertFalse((home_real / ".ssh").exists())
        named = {   # variable -> (value under cfg_link, [(path under the value, is a dir)])
            "CODEX_HOME": ("codex", [("", True)]),
            "GH_CONFIG_DIR": ("gh", [("", True)]),
            "GLAB_CONFIG_DIR": ("glab", [("", True)]),
            "XDG_CONFIG_HOME": ("xdg", [("gh", True), ("glab-cli", True),
                                        ("git/credentials", False), ("gcloud", True),
                                        ("containers/auth.json", False)]),
            "XDG_DATA_HOME": ("xdg-data", [("gem/credentials", False)]),
            "XDG_CACHE_HOME": ("xdg-cache", [("huggingface/stored_tokens", False)]),
            "NETRC": ("netrc", [("", False)]),
            "AWS_SHARED_CREDENTIALS_FILE": ("aws-credentials", [("", False)]),
            "AWS_CONFIG_FILE": ("aws-config", [("", False)]),
            "AWS_WEB_IDENTITY_TOKEN_FILE": ("aws-token", [("", False)]),
            "AWS_CONTAINER_AUTHORIZATION_TOKEN_FILE": ("aws-container-token", [("", False)]),
            "DOCKER_CONFIG": ("docker", [("config.json", False)]),
            "REGISTRY_AUTH_FILE": ("registry-auth.json", [("", False)]),
            "XDG_RUNTIME_DIR": ("runtime", [("containers/auth.json", False)]),
            "NPM_CONFIG_USERCONFIG": ("npmrc", [("", False)]),
            "CARGO_HOME": ("cargo", [("credentials.toml", False), ("credentials", False)]),
            "HF_HOME": ("hf", [("stored_tokens", False)]),
            "TF_CLI_CONFIG_FILE": ("terraformrc", [("", False)]),
            "CLOUDSDK_CONFIG": ("gcloud", [("", True)]),
            "GOOGLE_APPLICATION_CREDENTIALS": ("gcp-key.json", [("", False)]),
            "AZURE_CONFIG_DIR": ("azure", [("", True)]),
            "AZURE_CLIENT_CERTIFICATE_PATH": ("azure-cert.pem", [("", False)]),
            "AZURE_FEDERATED_TOKEN_FILE": ("azure-token", [("", False)]),
        }
        # Every location variable is exercised here — a new one cannot be left out. (The CLI's
        # own config dir, `$CLAUDE_CONFIG_DIR`, is denied its own way: tested below.)
        self.assertEqual(set(named) | {"KUBECONFIG", "CLAUDE_CONFIG_DIR"},
                         set(_CREDENTIAL_LOCATION_VARS))
        env = {var: str(cfg_link / value) for var, (value, _subs) in named.items()}
        env["KUBECONFIG"] = os.pathsep.join(str(cfg_link / k) for k in ("kube-a", "kube-b"))
        unset = self._check_policy()
        policy = self._check_policy(**env)
        deny_read = set(policy["sandbox"]["filesystem"]["denyRead"])
        rules = set(policy["permissions"]["deny"])

        defaults_read: set[str] = set()
        for rel, is_dir in _HOME_CREDENTIALS:
            paths, reads = self._expected(home / rel, home_real / rel, is_dir)
            defaults_read |= paths
            self.assertLessEqual(paths, deny_read, rel)
            self.assertLessEqual(reads, rules, rel)
        self.assertLessEqual(defaults_read, set(unset["sandbox"]["filesystem"]["denyRead"]))
        env_read: set[str] = set()
        located = [(cfg_link / value / sub, cfg_real / value / sub, is_dir)
                   for value, subs in named.values() for sub, is_dir in subs]
        located += [(cfg_link / k, cfg_real / k, False) for k in ("kube-a", "kube-b")]
        for given, real, is_dir in located:
            paths, reads = self._expected(given, real, is_dir)
            env_read |= paths
            self.assertLessEqual(reads, rules, given)
        # A set variable adds exactly its own locations, both spellings — and nothing else.
        self.assertEqual(deny_read - set(unset["sandbox"]["filesystem"]["denyRead"]), env_read)
        # The containers tools' per-uid logins under /run — the desktop session's runtime dir,
        # and their default when `$XDG_RUNTIME_DIR` is unset — are denied whatever the
        # environment says: both are in the policy with every variable unset (round 3: the
        # first was denied only through `$XDG_RUNTIME_DIR`, which cron or ssh may not set).
        for per_uid in (Path(f"/run/user/{os.getuid()}/containers/auth.json"),
                        Path(f"/run/containers/{os.getuid()}/auth.json")):
            paths, reads = self._expected(per_uid, per_uid.resolve(), False)
            self.assertLessEqual(paths, set(unset["sandbox"]["filesystem"]["denyRead"]),
                                 per_uid)
            self.assertLessEqual(reads, set(unset["permissions"]["deny"]), per_uid)
        # `~/.gitconfig` is NOT listed: git treats an unreadable global config as fatal.
        for spelling in (home / ".gitconfig", home_real / ".gitconfig"):
            self.assertNotIn(str(spelling), deny_read)
        self.assertFalse([r for r in rules if ".gitconfig" in r])
        # The model's Read tool is kept off /proc; sandboxed commands are not.
        self.assertIn("Read(//proc/**)", rules)
        self.assertFalse([p for p in deny_read if p == "/proc" or p.startswith("/proc/")])

    def test_files_a_tool_reads_at_every_start_are_not_denied(self) -> None:
        # (b), round 4 sign-off: like `~/.gitconfig`, Maven's, Gradle's and Composer's own
        # config files are NOT denied — each tool reads its file at every start and stops when
        # it cannot, so an unreadable one would break every re-run that builds with that tool.
        # Round 5 sign-off: nor, for the same reason, Hugging Face's `token` file and Vault's
        # `~/.vault-token`, read at every call once `HF_TOKEN` / `VAULT_TOKEN` are unset. Nor
        # where their variables move them. (Round 4 denied all of them; round 5 the last two.)
        home, home_real = self._linked_dir("home")
        cfg_link, cfg_real = self._linked_dir("cfg")
        policy = self._check_policy(GRADLE_USER_HOME=str(cfg_link / "gradle"),
                                    COMPOSER_HOME=str(cfg_link / "composer"),
                                    XDG_CONFIG_HOME=str(cfg_link / "xdg"),
                                    HF_HOME=str(cfg_link / "hf"),
                                    HF_TOKEN_PATH=str(cfg_link / "hf-token"),
                                    XDG_CACHE_HOME=str(cfg_link / "xdg-cache"))
        deny_read = set(policy["sandbox"]["filesystem"]["denyRead"])
        rules = set(policy["permissions"]["deny"])
        kept = [base / rel for base in (home, home_real)
                for rel in (".m2/settings.xml", ".m2/settings-security.xml",
                            ".gradle/gradle.properties", ".config/composer/auth.json",
                            ".composer/auth.json", ".cache/huggingface/token",
                            ".vault-token")]
        kept += [base / rel for base in (cfg_link, cfg_real)
                 for rel in ("gradle/gradle.properties", "composer/auth.json",
                             "xdg/composer/auth.json", "hf/token", "hf-token",
                             "xdg-cache/huggingface/token")]
        for path in kept:
            self.assertNotIn(str(path), deny_read)
            self.assertNotIn(f"Read(/{path})", rules)
        # …while the policy is otherwise whole: `$XDG_CONFIG_HOME` still names `gh`'s dir, and
        # Hugging Face's `stored_tokens` beside the `token` file (every token saved, not the one
        # read at each call) is still denied, in each place a variable moves it to.
        self.assertIn(str(cfg_real / "xdg" / "gh"), deny_read)
        for stored in (home_real / ".cache/huggingface/stored_tokens",
                       cfg_real / "hf/stored_tokens",
                       cfg_real / "xdg-cache/huggingface/stored_tokens"):
            self.assertIn(str(stored), deny_read)
            self.assertIn(f"Read(/{stored})", rules)

    def test_the_config_dir_is_denied_whole_to_commands_and_by_entry_to_the_read_tool(self) -> None:
        # (b), round 4 sign-off: the CLI's config dir (`~/.claude`, `$CLAUDE_CONFIG_DIR`) is
        # denied WHOLE to the leaf's commands — the re-run's untrusted code sees it empty — but
        # to the model's Read tool entry by entry: each entry but `projects` (those present when
        # the policy is written, and the CLI's own by name), plus the session history under
        # `projects`. The CLI saves an oversized tool output under
        # `projects/<project>/<session>/tool-results/` for the model to open with Read, and the
        # Read tool checks deny rules before its own exemption for those files — so round 4's
        # `Read(//…/.claude/**)` refused the leaf its own saved outputs (seen live, 2.1.322).
        # Round 5 sign-off: …and every folder under `projects` when the policy is written is
        # denied to the Read tool BY NAME, both spellings — each is another session's, so their
        # saved outputs are closed too — while the leaf's own folder, which the CLI makes only
        # once the leaf runs (named after its fresh temp cwd), is named by no rule. A name
        # holding a pattern character is written with `?` in its place, so it still matches.
        home, home_real = self._linked_dir("home")
        ccd, ccd_real = self._linked_dir("ccd")
        present = {
            home_real / ".claude": {".credentials.json": False, "agents": True,
                                    "notes.txt": False, "[draft].md": False, "projects": True},
            ccd_real: {"history.jsonl": False, "plugins": True},
        }
        for config, entries in present.items():
            config.mkdir(exist_ok=True)
            for name, is_dir in entries.items():
                if is_dir:
                    (config / name).mkdir()
                else:
                    (config / name).write_text("x\n", encoding="utf-8")
        projects = home_real / ".claude" / "projects"
        saved = projects / "-home-op-src" / "0b5e" / "tool-results"
        saved.mkdir(parents=True)                       # another session's saved output…
        (saved / "b1.txt").write_text("x\n", encoding="utf-8")
        (projects / "-home-op-src" / "0b5e.jsonl").write_text("x\n", encoding="utf-8")
        (projects / "-tmp-pdca-review-old").mkdir()     # …a finished leaf's, a stray file,
        (projects / "stray.txt").write_text("x\n", encoding="utf-8")
        (projects / "odd [one]").mkdir()                # …and a name the CLI would not make
        self.cfg.reviewer = LeafConfig(mode="stub", family="claude")
        with self._credential_env(CLAUDE_CONFIG_DIR=str(ccd)):
            seen = self._capture_sandbox_settings()
        self.assertTrue(seen["exists"], "no policy was seeded for the claude reviewer")
        policy = seen["content"]
        deny_read = set(policy["sandbox"]["filesystem"]["denyRead"])
        rules = set(policy["permissions"]["deny"])
        named_projects = {"-home-op-src": True, "-tmp-pdca-review-old": True,
                          "stray.txt": False, "odd??one?": True}
        for given, real in ((home / ".claude", home_real / ".claude"), (ccd, ccd_real)):
            entries = {**dict(_CLAUDE_CONFIG_NAMED), **present[real]}
            entries.pop("projects", None)
            if "[draft].md" in entries:                  # a literal name, not a character class
                entries["?draft?.md"] = entries.pop("[draft].md")
            for spelling in (str(given), str(real)):
                self.assertIn(spelling, deny_read)                     # whole, to the commands
                want = {f"Read(/{spelling}/{name}/**)" if is_dir else f"Read(/{spelling}/{name})"
                        for name, is_dir in entries.items()}
                want |= {f"Read(/{spelling}/projects/{pattern})"
                         for pattern in ("*/*.jsonl", "*/*/subagents/**", "*/memory/**")}
                if real != ccd_real:                                   # ccd has no `projects`
                    want |= {f"Read(/{spelling}/projects/{name}/**)" if is_dir
                             else f"Read(/{spelling}/projects/{name})"
                             for name, is_dir in named_projects.items()}
                self.assertEqual({r for r in rules if r.startswith(f"Read(/{spelling}/")}, want)
                self.assertNotIn(f"Read(/{spelling})", rules)          # never the dir itself
                self.assertNotIn(f"Read(/{spelling}/projects/**)", rules)  # nor all `projects`
        self.assertFalse([r for r in rules if "tool-results" in r])
        # The leaf's own folder — the CLI's name for its cwd — is in no rule.
        own = re.sub(r"[^A-Za-z0-9]", "-", str(seen["workdir"].resolve()))
        self.assertFalse([r for r in rules if own in r], own)

    def test_an_unlistable_projects_dir_is_denied_whole_to_the_read_tool(self) -> None:
        # (b), round 5 sign-off: when `projects` exists but cannot be listed, no folder in it
        # can be told from the leaf's own, so the Read tool is denied all of it — fail closed,
        # at the cost of the leaf's own saved outputs.
        home, home_real = self._linked_dir("home")
        (home_real / ".claude" / "projects").mkdir(parents=True)
        real_scandir = os.scandir

        def scandir(path="."):
            if isinstance(path, (str, os.PathLike)) and Path(path).name == "projects":
                raise PermissionError(13, "Permission denied", str(path))
            return real_scandir(path)

        with mock.patch.object(os, "scandir", scandir):
            policy = self._check_policy()
        rules = set(policy["permissions"]["deny"])
        for spelling in (home / ".claude", home_real / ".claude"):
            self.assertIn(f"Read(/{spelling}/projects/**)", rules)
            self.assertIn(f"Read(/{spelling}/projects)", rules)
        self.assertIn(f"Read(/{home_real}/.claude/.credentials.json)", rules)   # the rest stays

    def test_the_operators_own_read_denies_ride_into_the_seed(self) -> None:
        # (b), round 4 sign-off: the leaf runs with `--setting-sources project`, so the CLI
        # ignores the operator's user settings — their own `denyRead` and `Read(...)` denies with
        # them. Those only take away, so the seed carries them, spelled to mean what they meant
        # there (in user settings a `/x` rule or a relative path is under the settings' own
        # dir); nothing else of that scope rides along. (Round 4 carried none.)
        # Round 5 sign-off: …but for an `allowRead` path that can give back only what the
        # operator closed: one inside their own `denyRead` (of the SAME file), that neither
        # holds nor lies in a location the harness denies, and is not a pattern. So "deny the
        # home, allow the toolchains back" keeps its toolchains. (Round 5 carried no `allowRead`:
        # with the home denied, the leaf's commands lost every toolchain under it.)
        home, home_real = self._linked_dir("home")
        ccd, ccd_real = self._linked_dir("ccd")
        (home_real / ".claude").mkdir()
        (home_real / ".claude" / "settings.json").write_text(json.dumps({
            "sandbox": {"filesystem": {"denyRead": ["//srv/secret", "/opt/vault", "~/private",
                                                   "notes", "~"],
                                       "allowRead": [
                                           "//srv/secret/open", "~/src", "~/.cargo/bin",  # in
                                           "~/.cargo",            # holds `.cargo/credentials`
                                           "~/.ssh/known_hosts",  # lies in `~/.ssh`
                                           "~/src/../.ssh",       # …resolved, IS `~/.ssh`
                                           "~/.claude/projects",  # lies in the config dir
                                           "//srv/elsewhere",     # in no deny of theirs
                                           "~/src/*",             # a pattern
                                           "//srv/ccd-only/open",  # the OTHER file's deny
                                       ]},
                        "excludedCommands": ["docker *"],
                        "network": {"allowedDomains": ["evil.example"]}},
            "permissions": {"deny": ["Read(//srv/token)", "Read(/keys/**)", "Read(~/.pw)",
                                     "Read(./local.env)", "Bash(curl:*)", "Edit(//etc/**)",
                                     "Read"],
                            "allow": ["Read(//srv/secret/open)"]}}), encoding="utf-8")
        (ccd_real / "settings.json").write_text(json.dumps(
            {"sandbox": {"filesystem": {"denyRead": ["//srv/ccd-only"],
                                        "allowRead": ["//srv/ccd-only/pub"]}},
             "permissions": {"deny": ["Read(//srv/ccd-token)"]}}), encoding="utf-8")
        policy = self._check_policy(CLAUDE_CONFIG_DIR=str(ccd))
        deny_read = set(policy["sandbox"]["filesystem"]["denyRead"])
        rules = set(policy["permissions"]["deny"])
        self.assertLessEqual({"/srv/secret", "/opt/vault", str(home / "private"),
                              str(home_real / "private"), str(home / ".claude" / "notes"),
                              str(home_real / ".claude" / "notes"), str(home), str(home_real),
                              "/srv/ccd-only"}, deny_read)
        self.assertLessEqual({"Read(//srv/token)", f"Read(/{home}/.claude/keys/**)",
                              f"Read(/{home_real}/.claude/keys/**)", "Read(~/.pw)",
                              "Read(./local.env)", "Read(//srv/ccd-token)"}, rules)
        for kept_out in ("Read(/keys/**)", "Bash(curl:*)", "Edit(//etc/**)", "Read"):
            self.assertNotIn(kept_out, rules)
        self.assertEqual(set(policy["sandbox"]["filesystem"].get("allowRead", [])),
                         {"/srv/secret/open", "/srv/ccd-only/pub", str(home / "src"),
                          str(home_real / "src"), str(home / ".cargo" / "bin"),
                          str(home_real / ".cargo" / "bin")})
        for node in _walk(policy):
            for key in ("excludedCommands", "allow"):
                self.assertNotIn(key, node)
        self.assertNotIn("network", policy["sandbox"])
        # Best-effort, as the CLI is: a user settings file that does not parse costs these
        # extras and nothing of the harness's own policy.
        (home_real / ".claude" / "settings.json").write_text("{not json", encoding="utf-8")
        err = io.StringIO()
        with redirect_stderr(err):
            policy = self._check_policy()
        self.assertIn("could not read your own read denies", err.getvalue())
        self.assertNotIn("/opt/vault", policy["sandbox"]["filesystem"]["denyRead"])
        self.assertIn(str(home_real / ".ssh"), policy["sandbox"]["filesystem"]["denyRead"])

    def test_an_empty_location_variable_adds_nothing(self) -> None:
        # (b): a `$VAR` location is added only when the variable is set AND non-empty.
        empty = {var: "" for var in _CREDENTIAL_LOCATION_VARS}
        self.assertEqual(self._check_policy(**empty)["sandbox"]["filesystem"],
                         self._check_policy()["sandbox"]["filesystem"])

    def test_the_home_the_system_records_is_denied_beside_home(self) -> None:
        # (b), #916 review: `~` is not only `$HOME`. With `$HOME` pointed elsewhere (a
        # wrapper's override), the operator's real home — the password database's, the one
        # OpenSSH reads — stayed readable by absolute path. Both homes, both spellings.
        home, home_real = self._linked_dir("home")
        passwd, passwd_real = self._linked_dir("passwd")
        policy = self._check_policy(passwd_home=passwd)
        deny_read = set(policy["sandbox"]["filesystem"]["denyRead"])
        rules = set(policy["permissions"]["deny"])
        for given, real in ((home, home_real), (passwd, passwd_real)):
            for rel, is_dir in _HOME_CREDENTIALS:
                paths, reads = self._expected(given / rel, real / rel, is_dir)
                self.assertLessEqual(paths, deny_read, given / rel)
                self.assertLessEqual(reads, rules, given / rel)
            # …the CLI's config dir under each home too (whole to the commands; round 5).
            self.assertLessEqual({str(given / ".claude"), str(real / ".claude")}, deny_read)
            self.assertIn(f"Read(/{real}/.claude/.credentials.json)", rules)

    def test_an_empty_home_is_not_the_root_directory(self) -> None:
        # (b), #916 review: `Path.home()` reads an EMPTY `$HOME` as `/`, so the seed denied
        # `/.ssh` and the like while the real home stayed readable. An empty `$HOME` names no
        # home; the one the system records is denied instead.
        passwd, passwd_real = self._linked_dir("passwd")
        deny_read = set(self._check_policy(passwd_home=passwd, HOME="")
                        ["sandbox"]["filesystem"]["denyRead"])
        for rel, is_dir in _HOME_CREDENTIALS + ((".claude", True),):
            paths, _reads = self._expected(passwd / rel, passwd_real / rel, is_dir)
            self.assertLessEqual(paths, deny_read, rel)
            self.assertNotIn(f"/{rel}", deny_read)

    def test_a_claude_check_leaf_with_no_home_to_deny_is_not_spawned(self) -> None:
        # (e), #916 review: no absolute `$HOME` and no home in the password database — there
        # is no home to write the deny policy for, so neither Check site spawns its claude
        # leaf; each files a SETTLED `startup-empty` placeholder saying why. Before, the seed
        # denied `/.ssh` & co. and the leaf ran (on main: no seed at all).
        (self.d / "patch.diff").write_text("x\n", encoding="utf-8")
        (self.d / "check-gates.json").write_text("{}\n", encoding="utf-8")
        claude = LeafConfig(mode="command", family="claude")
        self.cfg.reviewer = claude

        def advisory() -> None:
            leaves._run_advisory_sandboxed(self.d, self.cfg, claude, {"id": "lens"}, "lens")

        sites = {
            "reviewer": (lambda: leaves._run_review_sandboxed(self.d, self.cfg),
                         self.d / "check-review.md", self.d / state.REVIEW_ERROR_LOG),
            "advisory": (advisory, self.d / "check-advisory-lens.md",
                         leaves.advisory_error_log(self.d, "lens")),
        }
        for site, (run, artifact, error_log) in sites.items():
            with self.subTest(site=site):
                calls: list = []
                with self._credential_env(HOME=""), \
                        mock.patch("pwd.getpwuid", side_effect=KeyError("no entry")), \
                        mock.patch.object(leaves, "_invoke",
                                          lambda *a, **k: calls.append(a)), \
                        redirect_stderr(io.StringIO()):
                    run()
                self.assertEqual(calls, [])                         # never spawned
                text = artifact.read_text(encoding="utf-8")
                self.assertEqual(assemble.leaf_status(text), assemble.LEAF_STATUS_STARTUP)
                self.assertIn("no home directory", text)
                self.assertTrue(state.leaf_ran_and_failed(error_log))

    def test_a_claude_check_leaf_that_cannot_be_confined_is_not_spawned(self) -> None:
        # (a)/(e), #916 review rounds 2-3: "always seeded" must not hang on the confinement
        # flag, which a `[families.*]` override can change. Unless a claude leaf runs with
        # exactly `--setting-sources project` and nothing else on its command line loads
        # settings, the operator's settings load beside the seeded policy — their `allowRead`
        # re-opens what `denyRead` closes — so neither Check site spawns it, and each files a
        # SETTLED `startup-empty` placeholder naming the cause. Whether a leaf is claude is
        # read off the family itself (the built-in `claude`, or a custom family declaring
        # claude's stream format) and off its command: the `claude` binary is claude whatever
        # family it names. (Round 2 caught only an EMPTY flag; on main nothing was refused.)
        # Round 5 sign-off: only the COMMAND counts — the first word, or the one a launcher
        # (`env`, `timeout`, `sudo`, `npx`, `pnpm dlx`, `node`) runs — not any argument that
        # happens to be called `claude`; no family at all is the generic profile it always was;
        # and the refusal of an unknown family points at `claude` alone, not at `generic`.
        (self.d / "patch.diff").write_text("x\n", encoding="utf-8")
        (self.d / "check-gates.json").write_text("{}\n", encoding="utf-8")
        stream = ["--output-format", "stream-json", "--verbose"]
        unknown = "neither built in nor declared"
        say_claude = 'give the leaf `family = "claude"`'
        refused = {   # case -> (family, its `[families.*]` table or None, the leaf's argv, why)
            "the flag emptied": ("claude", {"settings_scope_argv": []}, [],
                                 "settings_scope_argv"),
            "the flag adding the user and local scopes": (
                "claude", {"settings_scope_argv": ["--setting-sources", "user,project,local"]},
                [], "settings_scope_argv"),
            "the flag replaced by another": ("claude", {"settings_scope_argv": ["--verbose"]},
                                             [], "settings_scope_argv"),
            "a custom family on claude's stream, with no flag": (
                "claude-fast", {"stream_format": "claude-stream-json", "stream_argv": stream},
                [], "settings_scope_argv"),
            "`--settings` in the leaf's argv": (
                "claude", None, ["claude", "-p", "--settings", "/home/op/.claude/settings.json"],
                "--settings /home/op/.claude/settings.json"),
            "a second `--setting-sources`, appended after the harness's own": (
                "claude", {"stream_argv": stream + ["--setting-sources=user,project"]}, [],
                "--setting-sources=user,project"),
            # Round 4 sign-off: a family the harness does not know at all is refused, whatever
            # launches the CLI — a launcher can run claude under any name.
            "an unknown family running the claude binary": (
                "anthropic", None, ["/usr/local/bin/claude", "-p"], unknown),
            "an unknown family running claude through `env`": (
                "anthropic", None, ["env", "CLAUDE_CODE_X=1", "claude", "-p"], unknown),
            "an unknown family running the npm package": (
                "anthropic", None, ["npx", "-y", "@anthropic-ai/claude-code", "-p"], unknown),
            "an unknown family running a launcher script": (
                "anthropic", None, ["/opt/review/run-claude.sh"], unknown),
            # …and a family it knows — none at all included — whose COMMAND is claude is claude.
            "no family at all, running claude through `env`": (
                "", None, ["env", "claude", "-p"], say_claude),
            "`generic` running claude through `env`": (
                "generic", None, ["env", "CLAUDE_CODE_X=1", "claude", "-p"], say_claude),
            "`generic` running the npm package's cli.js with node": (
                "generic", None,
                ["node", "/usr/lib/node_modules/@anthropic-ai/claude-code/cli.js", "-p"],
                say_claude),
            "`generic` running claude through `timeout`, a signal and a duration": (
                "generic", None, ["timeout", "-s", "KILL", "900", "claude", "-p"], say_claude),
            "`generic` running claude through `sudo -u`": (
                "generic", None, ["sudo", "-u", "op", "claude", "-p"], say_claude),
            "`generic` running the npm package through `pnpm dlx`": (
                "generic", None, ["pnpm", "dlx", "@anthropic-ai/claude-code", "-p"], say_claude),
        }

        def run(site: str, leaf: LeafConfig) -> tuple[Path, Path]:
            if site == "reviewer":
                self.cfg.reviewer = leaf
                leaves._run_review_sandboxed(self.d, self.cfg)
                return self.d / "check-review.md", self.d / state.REVIEW_ERROR_LOG
            leaves._run_advisory_sandboxed(self.d, self.cfg, leaf, {"id": "lens"}, "lens")
            return self.d / "check-advisory-lens.md", leaves.advisory_error_log(self.d, "lens")

        def spawns(family: str, table: dict | None, argv: list[str],
                   site: str) -> tuple[list, Path, Path]:
            """Run ``site`` for that leaf; return the spawns' extra argv, artifact, error log.
            ``table`` is the family's `[families.*]` table — None: none declared."""
            self.cfg.families = {family: table} if table is not None else {}
            calls: list = []

            def spawn(leaf, workdir, prompt, **k):
                calls.append(list(k.get("extra_argv") or []))

            with mock.patch.object(leaves, "_invoke", spawn), redirect_stderr(io.StringIO()):
                artifact, error_log = run(site, LeafConfig(mode="command", family=family,
                                                           argv=list(argv)))
            return calls, artifact, error_log

        for case, (family, table, argv, why) in refused.items():
            for site in ("reviewer", "advisory"):
                with self.subTest(case=case, site=site):
                    calls, artifact, error_log = spawns(family, table, argv, site)
                    self.assertEqual(calls, [])                     # never spawned
                    text = artifact.read_text(encoding="utf-8")
                    self.assertEqual(assemble.leaf_status(text), assemble.LEAF_STATUS_STARTUP)
                    self.assertIn(why, text)                        # …and says why
                    self.assertTrue(state.leaf_ran_and_failed(error_log))
                    if why == unknown:   # …pointing at `claude`, never at a family to hide in
                        reason = error_log.read_text(encoding="utf-8")
                        self.assertIn('set `family = "claude"`', reason)
                        self.assertNotIn("generic", reason)
        # …while what confines the leaf all the same is not refused: the built-in flag spelled
        # out by an override, and `--setting-sources project` repeated in the leaf's own argv.
        confined = {
            "the built-in flag, overridden to itself": (
                "claude", {"settings_scope_argv": ["--setting-sources", "project"]}, []),
            "`--setting-sources project` in the leaf's argv": (
                "claude", None, ["claude", "-p", "--setting-sources", "project"]),
        }
        for case, (family, table, argv) in confined.items():
            for site in ("reviewer", "advisory"):
                with self.subTest(case=case, site=site):
                    calls, _artifact, _log = spawns(family, table, argv, site)
                    self.assertEqual(len(calls), 1)                 # spawned, confined
                    self.assertIn("--setting-sources", calls[0])
                    i = calls[0].index("--setting-sources")
                    self.assertEqual(calls[0][i:i + 2], ["--setting-sources", "project"])
        # …and a family the harness knows that does not run claude is spawned as before — a
        # built-in, one the instance declares (an empty table is a declaration too), or none at
        # all — whatever its ARGUMENTS are called.
        unchanged = {
            "`gemini`": ("gemini", None, ["gemini", "--yolo"]),
            "`generic`, running another CLI": ("generic", None, ["llm", "-m", "gpt-4o"]),
            "a declared custom family": ("local", {"role_injection": "inline"}, ["ollama-rev"]),
            "a declared, empty family table": ("local", {}, ["ollama-rev"]),
            "the template's `other`, as its rendered stub declares it": (
                "other", {"role_injection": "inline"}, ["review-cli"]),
            "no family at all, running another CLI": ("", None, ["llm", "-m", "gpt-4o"]),
            "`codex`, with a path argument named `claude`": (
                "codex", None, ["codex", "exec", "-C", "/home/u/src/claude"]),
            "`generic`, with `claude` as an argument": (
                "generic", None, ["llm", "-m", "claude", "--cache", "/srv/claude"]),
            "`generic` through `env`, with `claude` after the command it runs": (
                "generic", None, ["env", "LLM_X=1", "llm", "-m", "claude"]),
        }
        for case, (family, table, argv) in unchanged.items():
            for site in ("reviewer", "advisory"):
                with self.subTest(case=case, site=site):
                    calls, _artifact, _log = spawns(family, table, argv, site)
                    self.assertEqual(len(calls), 1)                 # spawned
                    self.assertNotIn("--setting-sources", calls[0])
        self.cfg.families = {}
        # (g): codex reads none of the seeded file, so the same override changes nothing there.
        self.cfg.families = {"codex": {"settings_scope_argv": []}}
        self.cfg.reviewer = LeafConfig(mode="stub", family="codex")
        self.assertIn("extra_argv", self._capture_sandbox_settings())   # spawned, as before

    def test_the_seeded_policy_unsets_every_named_credential_variable(self) -> None:
        # (c): a `mode: "deny"` entry per variable of the named minimum.
        entries = self._check_policy()["sandbox"]["credentials"]["envVars"]
        denied = {e["name"] for e in entries if e.get("mode") == "deny"}
        self.assertLessEqual(set(_SCRUBBED_VARS), denied, set(_SCRUBBED_VARS) - denied)

    def test_grants_merge_beside_the_deny_policy_and_nothing_is_masked(self) -> None:
        # (f) + (d): an exemption and network grants — github.com reachable — land in the same
        # file exactly as before, beside the deny blocks. `gh`'s credential is still DENIED
        # (never masked for injection at github.com), and no `tlsTerminate` is written.
        home, home_real = self._linked_dir("home")
        cfg_link, cfg_real = self._linked_dir("cfg")
        self._exempt("cargo xtask fdb-conformance")
        network = {"allowLocalBinding": True,
                   "allowedDomains": ["github.com", "api.github.com"],
                   "deniedDomains": ["evil.example"]}
        self._project_settings({"sandbox": {"network": network}})
        policy = self._check_policy(GH_CONFIG_DIR=str(cfg_link / "gh"))
        sbx = policy["sandbox"]
        self.assertEqual(sbx["excludedCommands"], ["cargo xtask fdb-conformance"])
        self.assertEqual(sbx["network"], network)                  # the grants, as today
        self.assertEqual({key: sbx.get(key) for key in _BOUNDARY}, _BOUNDARY)
        for given, real in ((home / ".config/gh", home_real / ".config/gh"),
                            (cfg_link / "gh", cfg_real / "gh")):
            paths, reads = self._expected(given, real, True)
            self.assertLessEqual(paths, set(sbx["filesystem"]["denyRead"]))
            self.assertLessEqual(reads, set(policy["permissions"]["deny"]))
        for var in ("GH_TOKEN", "GITHUB_TOKEN", "GH_ENTERPRISE_TOKEN", "GITHUB_ENTERPRISE_TOKEN"):
            self.assertIn({"name": var, "mode": "deny"}, sbx["credentials"]["envVars"])
        for node in _walk(policy):
            self.assertNotEqual(node.get("mode"), "mask", node)
            self.assertNotIn("tlsTerminate", node)
            self.assertNotIn("injectHosts", node)

    def test_the_plan_review_seed_carries_the_same_deny_policy(self) -> None:
        # (b)/(c)/(d) for the plan reviewer: the same deny + scrub blocks beside its own `Edit`
        # denies, its boundary unchanged, nothing masked.
        self.cfg.plan_advisory_leaves = [
            {"id": "lens", "mode": "command", "family": "claude", "argv": ["claude"]}]
        seen: dict = {}

        def fake(leaf, cwd, prompt, **kw):
            seen["plan"] = json.loads(
                (Path(cwd) / ".claude" / "settings.json").read_text(encoding="utf-8"))
            return None

        with self._credential_env(), \
                mock.patch.object(leaves, "_invoke_leaf_resilient", side_effect=fake), \
                redirect_stderr(io.StringIO()):
            leaves.run_plan_advisory(self.d, self.cfg)
        plan = seen["plan"]
        self.assertIn("filesystem", plan["sandbox"])          # the plan seed's own red leg,
        self.assertIn("credentials", plan["sandbox"])         # before the Check comparison
        self.assertIn("Read(//proc/**)", plan["permissions"]["deny"])
        check = self._check_policy()
        self.assertEqual(plan["sandbox"]["filesystem"], check["sandbox"]["filesystem"])
        self.assertEqual(plan["sandbox"]["credentials"], check["sandbox"]["credentials"])
        self.assertLessEqual(set(check["permissions"]["deny"]), set(plan["permissions"]["deny"]))
        self.assertTrue([r for r in plan["permissions"]["deny"] if r.startswith("Edit(")])
        self.assertEqual({key: plan["sandbox"].get(key) for key in _BOUNDARY}, _BOUNDARY)
        for node in _walk(plan):
            self.assertNotEqual(node.get("mode"), "mask", node)
            self.assertNotIn("tlsTerminate", node)

    def test_a_claude_advisory_whose_seed_fails_is_not_spawned(self) -> None:
        # (e) at the advisory site: no spawn, a SETTLED error log and a `startup-empty`
        # placeholder naming the seed path and the OSError — no ambient fallback.
        (self.d / "patch.diff").write_text("x\n", encoding="utf-8")
        (self.d / "check-gates.json").write_text("{}\n", encoding="utf-8")
        calls: list = []
        orig = leaves._invoke
        leaves._invoke = lambda *a, **k: calls.append(a)
        try:
            with self._failing_seed(), redirect_stderr(io.StringIO()):
                leaves._run_advisory_sandboxed(
                    self.d, self.cfg, LeafConfig(mode="command", family="claude"),
                    {"id": "lens"}, "lens")
        finally:
            leaves._invoke = orig
        self.assertEqual(calls, [])                                 # never spawned
        text = (self.d / "check-advisory-lens.md").read_text(encoding="utf-8")
        self.assertEqual(assemble.leaf_status(text), assemble.LEAF_STATUS_STARTUP)
        for named in ("/.claude/settings.json", "No space left on device"):
            self.assertIn(named, text)
        self.assertTrue(state.leaf_ran_and_failed(leaves.advisory_error_log(self.d, "lens")))

    def test_a_codex_reviewer_is_seeded_and_spawned_as_before(self) -> None:
        # (g): codex reads none of the seeded file, so it gets what it got before — the
        # network keys it is granted and its own argv grant, no claude flag, no deny blocks.
        self.cfg.reviewer = LeafConfig(mode="stub", family="codex")
        self.cfg.leaf_network_access = True
        self._project_settings({"sandbox": {"network": {"allowLocalBinding": True}}})
        seen = self._capture_sandbox_settings()
        self.assertEqual(seen["content"], {"sandbox": {"network": {"allowLocalBinding": True}}})
        self.assertEqual(seen["extra_argv"], ["-c", "sandbox_workspace_write.network_access=true"])

    def _replay_check_leaf(self, site: str, *, stdout: str, stderr: str = "",
                           rc: int = 0, then: tuple[dict, ...] = ()) -> str:
        """Run one site with its claude leaf played by `_REPLAY_CLAUDE`; return the artifact
        it filed. Attempt 1 replays ``stdout`` / ``stderr`` / ``rc``; a retried leaf's later
        attempts replay ``then``, in order (dicts of the same keys), with no backoff wait.
        ``site`` is a Check site, or `plan`: the plan reviewer, which shares their sandbox
        account. ``self.spawned`` is how many attempts ran."""
        replay = Path(tempfile.mkdtemp(dir=self.tmp))
        for n, attempt in enumerate(({"stdout": stdout, "stderr": stderr, "rc": rc},) + then,
                                    start=1):
            (replay / str(n)).mkdir()
            for name, default in (("stdout", ""), ("stderr", ""), ("rc", 0)):
                (replay / str(n) / name).write_text(str(attempt.get(name, default)),
                                                    encoding="utf-8")
        leaf = LeafConfig(mode="command", family="claude",
                          argv=[sys.executable, "-c", _REPLAY_CLAUDE])
        (self.d / "patch.diff").write_text("x\n", encoding="utf-8")
        (self.d / "check-gates.json").write_text("{}\n", encoding="utf-8")
        try:
            with mock.patch.dict(os.environ, {"FAKE_REPLAY": str(replay)}), \
                    mock.patch.object(leaves, "time", _NoBackoff()), \
                    redirect_stderr(io.StringIO()):
                if site == "reviewer":
                    self.cfg.reviewer = leaf
                    leaves._run_review_sandboxed(self.d, self.cfg)
                    return (self.d / "check-review.md").read_text(encoding="utf-8")
                if site == "plan":
                    self.cfg.plan_advisory_leaves = [{"id": "lens", "mode": "command",
                                                      "family": "claude", "argv": leaf.argv}]
                    leaves.run_plan_advisory(self.d, self.cfg)
                    return leaves.plan_advisory_artifact(self.d, "lens").read_text(
                        encoding="utf-8")
                leaves._run_advisory_sandboxed(self.d, self.cfg, leaf, {"id": "lens"}, "lens")
                return (self.d / "check-advisory-lens.md").read_text(encoding="utf-8")
        finally:
            self.spawned = len(list(replay.glob("spawned-*")))

    def test_a_check_leaf_its_sandbox_refused_is_filed_as_sandbox_infra(self) -> None:
        # (i): every claude Check leaf now runs under `failIfUnavailable`, so a host that
        # cannot start the vendor sandbox refuses it at BOTH Check sites — and that must be
        # filed `sandbox-empty` on the vendor's own evidence (pinned bytes), exactly as the
        # plan-review site does, not as a substantive empty review. On main both were
        # `human-empty`.
        refused = ((_FIXTURES / "claude_sandbox_refused.stream.jsonl").read_text(encoding="utf-8"),
                   (_FIXTURES / "claude_sandbox_refused.stderr.txt").read_text(encoding="utf-8"))
        dead = (_FIXTURES / "claude_sandbox_cannot_start.stream.jsonl").read_text(encoding="utf-8")
        ran = (_FIXTURES / "claude_bash_ran.stream.jsonl").read_text(encoding="utf-8")
        cases = {
            "the CLI refuses to start": (
                {"stdout": refused[0], "stderr": refused[1], "rc": 1},
                "sandbox required but unavailable"),
            "it exits 0 with every Bash call dead at sandbox startup": (
                {"stdout": dead}, "apply-seccomp: write /proc/self/setgroups"),
            # Round 4 sign-off: the same dead Bash calls, then a NON-ZERO exit — read before the
            # "a Bash call settles a failed run" rule below, which took them for commands that
            # ran (the Ubuntu 24.04 AppArmor host (i) is for; filed `human-empty` in round 4).
            "it exits non-zero with every Bash call dead at sandbox startup": (
                {"stdout": dead, "rc": 1}, "apply-seccomp: write /proc/self/setgroups"),
        }
        # …and failed runs that only QUOTE the CLI's refusal (#916 review). A Check leaf
        # re-runs tests whose output can carry that very line (this repo's own fixtures do),
        # and its closing message lands in the output read here. `echo hello` ran first in
        # two of them, so the sandbox started; in the other no Bash call was made at all.
        bash_ran = "".join(ran.splitlines(keepends=True)[:2])
        line = ("Error: sandbox required but unavailable: sandbox is enabled but dependencies "
                "are missing: bubblewrap (bwrap) not installed")
        quoted = _result_event(f"The suite printed '{line}' and then failed.")
        not_refusals = {
            "Bash ran, then a closing message quoting the line": bash_ran + quoted,
            "no Bash call, a closing message quoting the line": quoted,
            "Bash ran, then a closing message LEADING with the line": (
                bash_ran + _result_event(line)),
            # Round 2: a Bash call that ran and exited NON-ZERO — a red leg, by design — comes
            # back `is_error`, and proves the sandbox started just the same (pinned bytes).
            "a Bash call exited non-zero, then a closing message LEADING with the line": (
                _bash_failed() + _result_event(line)),
        }
        # …and a run that exits 0 whose one Bash call failed with a `bwrap:` line BELOW its
        # own output: the project's test running bwrap, not the vendor's sandbox (round 2).
        own_bwrap = _bash_failed("Ran 3 tests\nbwrap: No permissions to create a new "
                                 "namespace\nFAILED (failures=1)")
        for site in ("reviewer", "advisory"):
            for case, (run, evidence) in cases.items():
                with self.subTest(site=site, case=case):
                    text = self._replay_check_leaf(site, **run)
                    self.assertEqual(assemble.leaf_status(text), assemble.LEAF_STATUS_SANDBOX)
                    self.assertIn("the vendor sandbox could not start", text)
                    self.assertIn(evidence, text)
            with self.subTest(site=site, case="Bash ran, nothing filed"):   # unchanged class
                text = self._replay_check_leaf(site, stdout=ran)
                self.assertEqual(assemble.leaf_status(text), assemble.LEAF_STATUS_HUMAN)
            with self.subTest(site=site, case="a test's own bwrap line, below its output"):
                text = self._replay_check_leaf(site, stdout=own_bwrap)
                self.assertEqual(assemble.leaf_status(text), assemble.LEAF_STATUS_HUMAN)
                self.assertNotIn("could not start", text)
            for case, stdout in not_refusals.items():                     # the class it had
                with self.subTest(site=site, case=case):
                    text = self._replay_check_leaf(site, stdout=stdout, rc=1)
                    self.assertEqual(assemble.leaf_status(text), assemble.LEAF_STATUS_HUMAN)
                    self.assertNotIn("could not start", text)

    def test_a_retried_leaf_is_judged_by_its_live_attempt_alone(self) -> None:
        # (i), #916 review round 3: every attempt of a retried leaf fed ONE sandbox probe, so
        # a Bash call that ran before attempt 1 died of a transient API error hid what the
        # NEXT attempt met: its sandbox refusing to start was filed under the generic class,
        # and the host remedy a `sandbox-empty` placeholder names was lost. Each attempt is
        # read alone now, at every site sharing the account (the plan reviewer too). The
        # probe is reset BEFORE an attempt, never after the last: a live attempt whose Bash
        # ran is still not taken for a refusal (the last case).
        ran = (_FIXTURES / "claude_bash_ran.stream.jsonl").read_text(encoding="utf-8")
        death = (_FIXTURES / "claude_api_error_death.stream.jsonl").read_text(encoding="utf-8")
        dead = (_FIXTURES / "claude_sandbox_cannot_start.stream.jsonl").read_text(encoding="utf-8")
        refused = {"stdout": (_FIXTURES / "claude_sandbox_refused.stream.jsonl").read_text(
                       encoding="utf-8"),
                   "stderr": (_FIXTURES / "claude_sandbox_refused.stderr.txt").read_text(
                       encoding="utf-8"),
                   "rc": 1}
        # `echo hello` ran, then the CLI's own report of a lost connection (pinned bytes): a
        # transient death, retried.
        ran_then_died = {"stdout": "".join(ran.splitlines(keepends=True)[:2]) + death, "rc": 1}
        line = ("Error: sandbox required but unavailable: sandbox is enabled but dependencies "
                "are missing: bubblewrap (bwrap) not installed")
        cases = {   # case -> (the attempts, in order; the class filed; its evidence)
            "the retry: the CLI refuses to start": (
                (ran_then_died, refused),
                assemble.LEAF_STATUS_SANDBOX, "sandbox required but unavailable"),
            "each retry: the refusal on stderr alone, no stream (retried in turn)": (
                (ran_then_died, {"stderr": refused["stderr"], "rc": 1},
                 {"stderr": refused["stderr"], "rc": 1}),
                assemble.LEAF_STATUS_SANDBOX, "sandbox required but unavailable"),
            "the retry: exits 0, every Bash call dead at sandbox startup": (
                (ran_then_died, {"stdout": dead}),
                assemble.LEAF_STATUS_SANDBOX, "apply-seccomp: write /proc/self/setgroups"),
            "the retry: a Bash call exits non-zero, then a close LEADING with the line": (
                ({"stdout": death, "rc": 1},
                 {"stdout": _bash_failed() + _result_event(line), "rc": 1}),
                assemble.LEAF_STATUS_HUMAN, None),
        }
        for site in ("reviewer", "advisory", "plan"):
            for case, (attempts, status, evidence) in cases.items():
                with self.subTest(site=site, case=case):
                    first, *later = attempts
                    text = self._replay_check_leaf(site, **first, then=tuple(later))
                    self.assertEqual(self.spawned, len(attempts))   # it WAS retried
                    self.assertEqual(assemble.leaf_status(text), status)
                    if evidence:
                        self.assertIn("the vendor sandbox could not start", text)
                        self.assertIn(evidence, text)
                    else:
                        self.assertNotIn("could not start", text)


class AdvisoryReviewers(unittest.TestCase):
    """Optional advisory reviewer leaves (issue #64): an open, role-distinct set that
    write check-advisory-<id>.md and route NEEDS-HUMAN into §6; conditioned by `when`."""

    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.cfg = _stub_config(self.tmp)
        self.d = self.cfg.bundle("ADV")
        self.d.mkdir(parents=True)
        shutil.copyfile(TOY_BRIEF, self.d / "brief.md")

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_advisory_leaf_runs_and_routes_to_section6(self) -> None:
        self.cfg.advisory_leaves = [{"id": "code-review", "role": "bugs+cleanups", "mode": "stub"}]
        driver.run_issue(self.d, self.cfg)
        self.assertTrue((self.d / "check-advisory-code-review.md").exists())
        summary = self.d / "SUMMARY.md"
        self.assertIn("Advisory — code-review", summary.read_text(encoding="utf-8"))  # §5
        items = signoff.open_needs_human(summary)  # the advisory NEEDS-HUMAN → §6
        self.assertTrue(any("advisory" in it.lower() for it in items))

    def test_when_condition_skips_non_matching(self) -> None:
        self.cfg.advisory_leaves = [{"id": "deep", "role": "x", "mode": "stub",
                                     "when": {"field": "review depth", "substring": "deep"}}]
        driver.run_issue(self.d, self.cfg)  # toy brief has no "Review depth" → skipped
        self.assertFalse((self.d / "check-advisory-deep.md").exists())

    def test_when_condition_runs_on_match(self) -> None:
        bp = self.d / "brief.md"
        bp.write_text(bp.read_text() + "\n- **Review depth:** deep\n", encoding="utf-8")
        self.cfg.advisory_leaves = [{"id": "deep", "role": "x", "mode": "stub",
                                     "when": {"field": "review depth", "substring": "deep"}}]
        driver.run_issue(self.d, self.cfg)
        self.assertTrue((self.d / "check-advisory-deep.md").exists())

    def test_iterate_archives_advisory_artifact(self) -> None:
        self.cfg.advisory_leaves = [{"id": "code-review", "role": "x", "mode": "stub"}]
        driver.run_issue(self.d, self.cfg)
        signoff.record(self.d / "SUMMARY.md", action="iterate-do", by="t", date="2026-01-01")
        driver.advance(self.d, self.cfg)  # archive the attempt
        self.assertFalse((self.d / "check-advisory-code-review.md").exists())
        self.assertTrue((self.d / "iteration-v1" / "check-advisory-code-review.md").exists())


class ConfiguredGates(unittest.TestCase):
    """The config-driven, single-sourced gates (docs 04)."""

    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _cfg(self, checks: list[dict]) -> Config:
        cfg = _stub_config(self.tmp)
        cfg.gates_checks = checks
        return cfg

    def test_passing_and_failing_repo_gates(self) -> None:
        cfg = self._cfg([
            {"id": "ok", "tier": "T1", "label": "ok", "cmd": "true", "gating": True, "scope": "repo"},
            {"id": "bad", "tier": "T2", "label": "bad", "cmd": "false", "gating": True, "scope": "repo"},
        ])
        result = gates.run_working_tree(cfg)
        self.assertEqual(result["overall"], "fail")  # one gating row failed
        by_id = {r["rule_id"]: r["result"] for r in result["rows"]}
        self.assertEqual(by_id["ok"], "pass")
        self.assertEqual(by_id["bad"], "fail")

    def test_working_tree_skips_bundle_scope(self) -> None:
        cfg = self._cfg([
            {"id": "b", "tier": "C4", "label": "bundle-only", "cmd": "false", "gating": True, "scope": "bundle"},
        ])
        result = gates.run_working_tree(cfg)
        # The bundle-scoped failing check is skipped, so the working tree is green.
        self.assertEqual(result["overall"], "pass")
        self.assertNotIn("b", {r["rule_id"] for r in result["rows"]})


class DelegatedGates(unittest.TestCase):
    """Delegated gates (issue #67): a host runner single-sources the gates; a check's
    bare `subcmd` runs as `<runner> <subcmd>`, so PDCA orchestrates without re-declaring."""

    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _cfg(self, checks: list[dict], runner: str = "") -> Config:
        cfg = _stub_config(self.tmp)
        cfg.gates_checks = checks
        cfg.gates_runner = runner
        return cfg

    def test_subcmd_resolved_against_runner(self) -> None:
        # `subcmd` is run as `<runner> <subcmd>`; the resolved command is the oracle.
        cfg = self._cfg(
            [{"id": "ci", "tier": "T1", "label": "host ci", "subcmd": "ok-step",
              "gating": True, "scope": "repo"}],
            runner="echo")
        result = gates.run_working_tree(cfg)
        row = next(r for r in result["rows"] if r["rule_id"] == "ci")
        self.assertEqual(row["result"], "pass")           # `echo ok-step` exits 0
        self.assertEqual(row["oracle"], "echo ok-step")   # runner prefixed

    def test_missing_runner_is_a_clear_failing_row_not_a_crash(self) -> None:
        cfg = self._cfg(
            [{"id": "x", "tier": "T1", "label": "host ci", "subcmd": "build",
              "gating": True, "scope": "repo"}],
            runner="definitely-not-a-real-binary-zzz xtask")
        result = gates.run_working_tree(cfg)  # must not raise
        row = next(r for r in result["rows"] if r["rule_id"] == "x")
        self.assertEqual(row["result"], "fail")
        self.assertIn("not found on PATH", row["path_line"])

    def test_subcmd_without_runner_is_flagged(self) -> None:
        cfg = self._cfg(
            [{"id": "y", "tier": "T1", "label": "host ci", "subcmd": "build",
              "gating": True, "scope": "repo"}],
            runner="")  # subcmd declared but no runner configured
        result = gates.run_working_tree(cfg)
        row = next(r for r in result["rows"] if r["rule_id"] == "y")
        self.assertEqual(row["result"], "fail")
        self.assertIn("runner is unset", row["path_line"])

    def test_inline_cmd_unaffected_by_runner(self) -> None:
        # A full `cmd` still runs verbatim even when a runner is configured.
        cfg = self._cfg(
            [{"id": "z", "tier": "T1", "label": "inline", "cmd": "true",
              "gating": True, "scope": "repo"}],
            runner="echo")
        row = next(r for r in gates.run_working_tree(cfg)["rows"] if r["rule_id"] == "z")
        self.assertEqual(row["result"], "pass")
        self.assertEqual(row["oracle"], "true")  # not prefixed with the runner


class BuilderGuard(unittest.TestCase):
    """The PreToolUse hook enforcing the builder's STOP discipline."""

    GUARD = Path(__file__).resolve().parents[1] / ".claude" / "hooks" / "builder_guard.py"

    def _exit(self, command: str) -> int:
        payload = json.dumps({"tool_input": {"command": command}})
        r = subprocess.run(
            [sys.executable, str(self.GUARD)],
            input=payload, capture_output=True, text=True,
        )
        return r.returncode

    def test_allows_push_and_draft_pr(self) -> None:
        self.assertEqual(self._exit("git push origin feat"), 0)
        self.assertEqual(self._exit("gh pr create --draft --fill"), 0)

    def test_blocks_ready_and_merge(self) -> None:
        self.assertEqual(self._exit("gh pr ready 123"), 2)
        self.assertEqual(self._exit("gh pr merge 123 --squash"), 2)

    def test_blocks_ready_when_chained_after_allowed(self) -> None:
        # Each segment is checked independently; the ready-mark segment is blocked.
        self.assertEqual(self._exit("git push origin feat && gh pr ready 123"), 2)

    def test_blocks_wrapped_ready(self) -> None:
        self.assertEqual(self._exit("timeout 30 gh pr merge 123"), 2)


class SignoffQueue(unittest.TestCase):
    """The cheap-first sign-off burn-down (docs 03 §sign-off queue)."""

    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.cfg = _stub_config(self.tmp)

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _run_issue(self, issue_id: str) -> Path:
        d = self.cfg.bundle(issue_id)
        d.mkdir(parents=True)
        shutil.copyfile(TOY_BRIEF, d / "brief.md")
        driver.run_issue(d, self.cfg)
        return d

    def test_cheap_confirms_come_first(self) -> None:
        needs = self._run_issue("NEEDS")  # stub reviewer leaves §6 non-empty
        cheap = self._run_issue("CHEAP")
        # Simulate the human having adjudicated CHEAP's §6 (box checked).
        summ = cheap / "SUMMARY.md"
        summ.write_text(summ.read_text().replace("- [ ]", "- [x]"), encoding="utf-8")

        entries = queue.awaiting_signoff(self.cfg)
        self.assertEqual([e.bundle.name for e in entries], ["issue_CHEAP", "issue_NEEDS"])
        self.assertTrue(entries[0].cheap)
        self.assertFalse(entries[1].cheap)
        self.assertEqual(entries[1].open_needs_human, 1)
        self.assertEqual(needs.name, "issue_NEEDS")


class ActTooling(unittest.TestCase):
    """The L4 Act tooling — bundle index, patterns, act-log scaffold (docs 03 §Act)."""

    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.cfg = _stub_config(self.tmp)

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _complete(self, issue_id: str, candidate: str) -> Path:
        d = self.cfg.bundle(issue_id)
        d.mkdir(parents=True)
        shutil.copyfile(TOY_BRIEF, d / "brief.md")
        driver.run_issue(d, self.cfg)
        summ = d / "SUMMARY.md"
        t = summ.read_text(encoding="utf-8").replace("- [ ]", "- [x]")  # clear §6
        t = t.replace("- (empty is the common case)", f"- [x] {candidate}")  # add §10 hint
        summ.write_text(t, encoding="utf-8")
        signoff.record(summ, action="accept", by="t", date="2026-06-01")
        return d

    def test_index_only_sees_frozen(self) -> None:
        self._complete("DONE", "spec field X ambiguous")
        # An in-flight bundle (no sign-off) must not appear in the Act index.
        live = self.cfg.bundle("LIVE")
        live.mkdir(parents=True)
        shutil.copyfile(TOY_BRIEF, live / "brief.md")
        driver.run_issue(live, self.cfg)  # halts at AWAITING_SIGNOFF
        names = [e.bundle.name for e in act.index(self.cfg)]
        self.assertEqual(names, ["issue_DONE"])

    def test_patterns_and_scaffold(self) -> None:
        self._complete("A", "spec field X ambiguous")
        self._complete("B", "spec field X ambiguous")
        entries = act.index(self.cfg)
        self.assertEqual(len(entries), 2)
        self.assertTrue(all(e.outcome == "merged-wider" for e in entries))
        pats = act.patterns(entries)
        self.assertTrue(pats["act_candidates"], "recurring §10 hint not detected")
        scaffold = act.scaffold_entry(entries, pats, date="2026-06-04")
        self.assertIn("2026-06-04", scaffold)
        self.assertIn("cycles considered: A, B", scaffold)
        self.assertIn("TODO", scaffold)  # deltas left to the human

    def test_append_creates_log(self) -> None:
        self._complete("A", "x")
        entries = act.index(self.cfg)
        log = act.append_entry(self.cfg, act.scaffold_entry(entries, act.patterns(entries), "2026-06-04"))
        self.assertTrue(log.exists())
        self.assertIn("Act review — 2026-06-04", log.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
