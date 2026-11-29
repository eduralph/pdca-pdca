"""Merge mode answers a review block with a remark round on the PR's own head (issue #840).

Since #838 a non-final wave's PR that the host refuses on unresolved review threads stops the
run, naming them in ``merge-remarks.json``. The fix then had to be made by hand on the PR
branch, outside the bundle, so the bundle no longer described its PR (getwyrd/wyrd#793).
With ``[driver].remark_rounds`` on, the flow treats those threads as late Check findings
instead: it archives the accepted attempt to ``iteration-v<N>/``, records the round in
``remark-round.json`` (pinned to the PR head at the stop), carries the threads into
``brief.md``, and re-drives the bundle through Do and Check on that head. After the human's
accept it appends ONE commit (the round's delta) to the PR branch with a plain push, replies
on and resolves each thread the round addressed, records every other one ``declined``, and
merges the wave again.

Besides the brief's legs, the ways earlier builds got this wrong are pinned here: a §6
finding that cites only where a thread is (``a.py:12``), not its id, must still keep the
harness off that thread, while one the human cleared at the accept must not come back and
hold it; text a delta adds (``+++ b/a.py`` inside a hunk) must not count as a change to a
file it never touches, while a quoted file name (``"a/caf\\303\\251.py"``) must count; a
round commit that was pushed but not recorded must be recognised as the round's own — by a
flow re-run and by ``pdca publish`` — never refused as a branch someone moved; a reply the
host took must never be sent again, whether its record failed or its answer was lost; a
reopen that fails part-way must put the bundle back as the stop left it; and a branch that
moves after the round's publish checked it, or before a round signed off in a later run is
published, must open the next round on the new head. The stop lines must not advise what a
re-run, or ``pdca publish``, would not do.

Real git (the ``StackFoldGit`` fixture of tests/test_integrate_stack_bases.py, loaded by path:
a bare ``origin``, a primary checkout, a scratch clone playing the people on the host), the
real flow, driver, gates, worktree, publish and merge. Stubbed: ``gh`` (a host in front of
``subprocess.run`` that keeps each PR's state, review threads with their comments and branch,
really merges on ``origin``, and records the GraphQL mutations), and the builder, reviewer,
sign-off and publisher leaves. The builder stub does what Do does first — ``worktree.ensure``
— and writes its ``patch.diff`` as the diff of what it changed in that worktree. One gate is
configured: the per-fix verifier row, whose command logs the base it was given and the
worktree's HEAD.

Only modules are imported (never a symbol the fix adds; the two new file names are spelled
out), so with the production change reverted these cases still load and run — and fail on
their assertions.
    cd template && PYTHONPATH=src python3 -m unittest tests.test_merge_remark_round
"""

from __future__ import annotations

import dataclasses
import importlib.util
import io
import json
import os
import subprocess
import unittest
from collections.abc import Callable
from contextlib import ExitStack, redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from pdca_harness import (cli, drift, driver, flow, leaves, merge, merged, publish, signoff,
                          state, worktree)

_SPEC = importlib.util.spec_from_file_location(
    "stack_bases_fixture", Path(__file__).with_name("test_integrate_stack_bases.py"))
sb = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(sb)

TODAY = "2026-11-09"
ROUND = "remark-round.json"            # the round's record
RESPONSES = "remark-responses.json"    # the builder's answers
REMARKS = "merge-remarks.json"         # #838's record of the stop
T1, T2, T3 = "PRRT_t1", "PRRT_t2", "PRRT_t3"   # review thread node ids, as the host names them

A_PY = "".join(f"a{i} = {i}\n" for i in range(1, 16))
B_PY = "".join(f"b{i} = {i}\n" for i in range(1, 6))
A_ROUND = A_PY.replace("a12 = 12\n", "a12 = twelve()  # the reviewer's T1\n")
B_ROUND = B_PY.replace("b3 = 3\n", "b3 = three()\n")
C_ROUND = "c = 'for T3'\n"
CAFE = "café.py"                       # Git quotes this name in a diff header

# The per-fix verifier row (tier C4): the one row the driver gives a base. It logs, per run,
# the bundle, PDCA_BASE, the other two base exports, and the HEAD of the tree it was handed.
VERIFY = {"id": "verify", "tier": "C4", "scope": "bundle", "label": "verify", "gating": True,
          "cmd": 'printf "%s|%s|%s|%s\\n" "$(basename "$PDCA_BUNDLE")" "${PDCA_BASE:-}" '
                 '"${PDCA_VERIFY_BASE:-}${PDCA_BRIEF_BASE:-}" '
                 '"$(git -C "$PDCA_WORKTREE" rev-parse HEAD)" >> gate-env.log'}


def _thread(tid: str, path: str, line: int, body: str, who: str) -> dict:
    return {"id": tid, "path": path, "line": line, "body": body, "author": who,
            "resolved": False, "replies": []}


class RemarkRound(unittest.TestCase):

    def setUp(self) -> None:
        self.fx = sb.StackFoldGit()          # the fixture's real-git setUp/tearDown and helpers
        self.fx.setUp()
        self.addCleanup(self.fx.tearDown)
        env = mock.patch.dict(os.environ)
        env.start()
        self.addCleanup(env.stop)
        for var in ("PDCA_BASE", "PDCA_VERIFY_BASE", "PDCA_BRIEF_BASE"):
            os.environ.pop(var, None)
        cfg = self.cfg = self.fx.cfg
        cfg.publisher = dataclasses.replace(cfg.publisher, mode="command")
        cfg.wave_mode = "merge"
        cfg.merge_wait_secs = 0              # read each rollup once
        cfg.remark_rounds = 1
        cfg.gates_checks = [dict(VERIFY)]
        self.base0 = self.fx._tip("main")    # what wave 0 is cut from
        self._real_run = subprocess.run
        # -- the host -------------------------------------------------------------------
        self.prs: dict[str, dict] = {}       # id → {"url", "branch", "state", "draft"}
        self.seed: dict[str, list[dict]] = {"P": [
            _thread(T1, "a.py", 12, "Use a context manager here.", "alice"),
            _thread(T2, "b.py", 3, "Off by one?", "bob")]}
        self.threads: dict[str, list[dict]] = {}
        self.changes_requested: set[str] = set()   # ids whose PR has a CHANGES_REQUESTED review
        self.unreadable_threads = False            # `gh api graphql` thread reads fail
        self.unreadable_comments = False           # reads of one thread's comments fail
        self.fail_resolve: dict[str, int] = {}     # thread id → resolves that fail first
        self.fail_reply: dict[str, int] = {}       # thread id → replies the host never takes
        self.lost_reply: dict[str, int] = {}       # thread id → replies taken, answer lost
        self.gh_calls: list[list[str]] = []
        self.mutations: list[tuple[str, str, dict]] = []   # (reply | resolve, thread, fields)
        self.comment_reads: list[str] = []         # each thread whose comments were read
        self.pushes: list[list[str]] = []          # every `git push` the harness ran
        self.pushing_at_push: list[object] = []    # P's recorded `pushing` as its round pushes
        self.reported: dict[str, list[str]] = {}   # id → each head `gh pr view` reported
        self.at_stop: dict[str, dict[str, bytes]] = {}   # id → files at its first refused merge
        self.before_round_push: list[Callable[[], None]] = []  # once, before P's round push
        self.on_round_push: list[Callable[[], None]] = []  # run once P's round commit lands
        # A stand-in for `leaves._replace_record` while set: a write that fails (disk full).
        self.flaky: Callable[[Path, str], None] | None = None
        # A stand-in for `driver._archive_iteration` while set.
        self.archive_fault: Callable[..., None] | None = None
        # -- the leaves -----------------------------------------------------------------
        self.files = {"P": {"a.py": A_PY, "b.py": B_PY}, "S": {"s.txt": "s\n"},
                      "D": {"d.txt": "d\n"}}
        self.round_files: list[dict[str, str]] = [{"a.py": A_ROUND}, {"c.py": C_ROUND}]
        self.responses: list[dict] = [
            {T1: {"addressed": True, "reply": "Wrapped it in a context manager."},
             T2: {"addressed": False, "reply": "Not changing this: it is in range."}},
            {T3: {"addressed": True, "reply": "Added c.py."}}]
        self.builds: list[dict] = []
        self.sessions: list[str] = []
        self.at_round_build: Callable[[Path], None] | None = None
        self.at_round_session: Callable[[Path], None] | None = None
        self.withhold_round = False                # the human decides no round session
        self.hold_once: dict[str, str] = {}        # bundle → a §6 row it leaves unticked once
        self.review_note: dict[str, str] = {}      # bundle → a NEEDS-HUMAN bullet in its round
        self.round_mark = 0                        # gh calls / pushes before the round's build
        self.push_mark = 0
        for iid, extra in (("P", ""), ("S", ""), ("D", "- **Depends on:** P\n")):
            sb._brief(self.cfg.bundle(iid), extra=extra)

    # -- the host ---------------------------------------------------------------------------

    def _pr(self, url: str) -> tuple[str, dict]:
        iid = url.rstrip("/").rsplit("/", 1)[-1]
        return iid, self.prs[iid]

    def _open_threads(self, iid: str) -> list[dict]:
        return [t for t in self.threads.get(iid, []) if not t["resolved"]]

    def _blocked(self, iid: str) -> bool:
        return bool(self._open_threads(iid)) or iid in self.changes_requested

    def _on_origin(self, *steps: tuple[str, ...]) -> None:
        """Run git steps in the scratch clone (the people on the host), quietly."""
        for args in steps:
            sb._git(self.fx.human, *args)

    def _host_merge(self, branch: str) -> None:
        self._on_origin(("fetch", "-q", "origin"),
                        ("checkout", "-q", "-B", "main", "origin/main"),
                        ("merge", "-q", "--no-ff", "--no-edit", f"origin/{branch}"),
                        ("push", "-q", "origin", "main"))

    def _host_update(self, branch: str) -> None:
        """GitHub's "Update branch": merge the base into the PR's branch."""
        self._on_origin(("fetch", "-q", "origin"),
                        ("checkout", "-q", "-B", "upd", f"origin/{branch}"),
                        ("merge", "-q", "--no-ff", "--no-edit", "origin/main"),
                        ("push", "-q", "origin", f"HEAD:refs/heads/{branch}"))

    def _thread_by_id(self, tid: str) -> dict:
        return next(t for ts in self.threads.values() for t in ts if t["id"] == tid)

    def _graphql(self, args: list[str]) -> subprocess.CompletedProcess:
        fields = dict(a.split("=", 1) for a in args[args.index("graphql") + 1:]
                      if "=" in a and not a.startswith("-"))
        query = fields.get("query", "")
        ok = lambda out: subprocess.CompletedProcess(args, 0, json.dumps(out), "")  # noqa: E731
        failed = lambda why: subprocess.CompletedProcess(args, 1, "", why)  # noqa: E731
        if "reviewThreads" in query:
            if self.unreadable_threads:
                return failed("HTTP 502")
            iid, _pr = self._pr(fields["url"])
            nodes = [{"id": t["id"], "isResolved": t["resolved"], "isOutdated": False,
                      "path": t["path"], "line": t["line"], "originalLine": t["line"],
                      "comments": {"nodes": [{"body": t["body"], "url": f"{fields['url']}#"
                                              f"{t['id']}", "author": {"login": t["author"]}}]}}
                     for t in self.threads.get(iid, [])]
            return ok({"data": {"resource": {"reviewThreads": {
                "pageInfo": {"hasNextPage": False, "endCursor": None}, "nodes": nodes}}}})
        tid = fields.get("thread", "")
        thread = self._thread_by_id(tid)
        if "node(id" in query:                       # one thread's comments, oldest first
            self.comment_reads.append(tid)
            if self.unreadable_comments:
                return failed("HTTP 502")
            return ok({"data": {"node": {"comments": {"nodes": [
                {"body": b} for b in [thread["body"], *thread["replies"]]]}}}})
        if "addPullRequestReviewThreadReply" in query:
            self.mutations.append(("reply", tid, fields))
            if self.fail_reply.get(tid):
                self.fail_reply[tid] -= 1
                return failed("HTTP 502: Bad Gateway")
            thread["replies"].append(fields["body"])
            if self.lost_reply.get(tid):
                self.lost_reply[tid] -= 1
                return failed("HTTP 504: Gateway Timeout")
            return ok({"data": {"addPullRequestReviewThreadReply": {"comment": {"id": "c"}}}})
        if "resolveReviewThread" in query:
            self.mutations.append(("resolve", tid, fields))
            if self.fail_resolve.get(tid):
                self.fail_resolve[tid] -= 1
                return failed("HTTP 502: Bad Gateway")
            thread["resolved"] = True
            return ok({"data": {"resolveReviewThread": {"thread": {"id": tid,
                                                                   "isResolved": True}}}})
        raise AssertionError(f"unexpected GraphQL request: {query[:80]}")

    def _gh(self, args: list[str]) -> subprocess.CompletedProcess:
        self.gh_calls.append(list(args))
        if args[:3] == ["gh", "api", "graphql"]:
            return self._graphql(args)
        verb = args[2]
        if verb == "create":
            branch = args[args.index("--head") + 1].split(":", 1)[1]
            iid = Path(args[args.index("--body-file") + 1]).parent.name.removeprefix("issue_")
            url = f"https://github.com/org/repo/pull/{iid}"
            self.prs[iid] = {"url": url, "branch": branch, "state": "OPEN", "draft": True}
            self.threads[iid] = [json.loads(json.dumps(t)) for t in self.seed.get(iid, [])]
            return subprocess.CompletedProcess(args, 0, url + "\n", "")
        if verb == "repo":
            return subprocess.CompletedProcess(args, 1, "", "not stubbed")
        iid, pr = self._pr(args[3])
        head = self.fx._tip(pr["branch"]) if self.fx._has(pr["branch"]) else ""
        if verb == "view":
            self.reported.setdefault(iid, []).append(head)
            blocked = self._blocked(iid)
            out = {"state": pr["state"], "headRefOid": head, "baseRefName": "main",
                   "mergeStateStatus": "BLOCKED" if blocked and not pr["draft"] else
                   ("DRAFT" if pr["draft"] else "CLEAN"),
                   "reviewDecision": ("CHANGES_REQUESTED" if iid in self.changes_requested
                                      else ""),
                   "latestReviews": ([{"state": "CHANGES_REQUESTED",
                                       "author": {"login": "carol"}}]
                                     if iid in self.changes_requested else [])}
            return subprocess.CompletedProcess(args, 0, json.dumps(out), "")
        if pr["state"] != "OPEN" and verb in ("ready", "merge", "update-branch"):
            return subprocess.CompletedProcess(args, 1, "", f"the PR is {pr['state']}")
        if verb == "ready":
            pr["draft"] = "--undo" in args
        elif verb == "checks":
            return subprocess.CompletedProcess(args, 0, json.dumps(
                [{"name": "ci", "bucket": "pass"}]), "")
        elif verb == "update-branch":
            self._host_update(pr["branch"])
        elif verb == "merge":
            pin = args[args.index("--match-head-commit") + 1] if "--match-head-commit" in args \
                else head
            if pin != head:
                return subprocess.CompletedProcess(args, 1, "", "head moved")
            if self._blocked(iid):
                d = self.cfg.bundle(iid)
                self.at_stop.setdefault(iid, {n: (d / n).read_bytes()
                                              for n in ("brief.md", "patch.diff", "SUMMARY.md")})
                return subprocess.CompletedProcess(
                    args, 1, "", "GraphQL: Pull request is not mergeable: the base branch "
                    "policy prohibits the merge. (mergePullRequest)")
            self._host_merge(pr["branch"])
            pr["state"] = "MERGED"
        return subprocess.CompletedProcess(args, 0, "", "")

    def _run_stub(self, args, *a, **kw):
        if isinstance(args, list) and args[:1] == ["gh"]:
            return self._gh(args)
        if not ({"capture_output", "stdout", "stderr"} & kw.keys()):
            kw["capture_output"] = True       # publish lets git talk to the terminal
        harness_push = (isinstance(args, list) and args[:1] == ["git"] and "push" in args
                        and str(self.fx.primary) in args)
        pb = self.prs.get("P", {}).get("branch")
        round_push = (harness_push and bool(pb) and f"HEAD:refs/heads/{pb}" in args
                      and self._live("P") is not None)
        if round_push:
            self.pushing_at_push.append(self._live("P").get("pushing"))
            hooks, self.before_round_push[:] = list(self.before_round_push), []
            for hook in hooks:
                hook()
        r = self._real_run(args, *a, **kw)
        if harness_push:
            self.pushes.append(list(args))
            if r.returncode == 0 and round_push:
                hooks, self.on_round_push[:] = list(self.on_round_push), []
                for hook in hooks:
                    hook()
        return r

    # -- the leaves -------------------------------------------------------------------------

    def _live(self, iid: str) -> dict | None:
        p = self.cfg.bundle(iid) / ROUND
        return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else None

    def _build(self, d: Path, cfg) -> None:
        """Do: the real worktree off the bundle's base, then this build's files in it."""
        wt = worktree.ensure(d, cfg)
        self.assertIsNotNone(wt, d.name)
        head = sb._git(wt, "rev-parse", "HEAD").strip()
        rnd = self._live(d.name.removeprefix("issue_"))
        if rnd is not None and not any(b["round"] == rnd["rounds"] and b["bundle"] == d.name
                                       for b in self.builds):
            self.round_mark, self.push_mark = len(self.gh_calls), len(self.pushes)
            if self.at_round_build is not None:
                self.at_round_build(d)
        self.builds.append({"bundle": d.name, "head": head, "state": state.state(d),
                            "round": rnd["rounds"] if rnd else 0})
        files = (self.round_files[rnd["rounds"] - 1] if rnd
                 else self.files[d.name.removeprefix("issue_")])
        for name, text in files.items():
            (wt / name).write_text(text, encoding="utf-8")
        sb._git(wt, "add", "-A")
        # Git's default header quoting, whatever the machine's own config says.
        (d / "patch.diff").write_text(sb._git(wt, "-c", "core.quotePath=true", "diff",
                                              "--cached"), encoding="utf-8")
        (d / "build-notes.md").write_text("stub build\n", encoding="utf-8")
        if rnd is not None:
            (d / RESPONSES).write_text(json.dumps(self.responses[rnd["rounds"] - 1]),
                                       encoding="utf-8")

    def _review(self, d: Path, cfg) -> None:
        leaves._stub_review(d, cfg)
        note = self.review_note.get(d.name)
        if note and self._live(d.name.removeprefix("issue_")):
            p = d / "check-review.md"
            text = p.read_text(encoding="utf-8")
            p.write_text(f"{text.rstrip()}\n\n- NEEDS-HUMAN — {note}\n", encoding="utf-8")

    def _signoff(self, cfg, bundles: list[Path]) -> None:
        """The human: ticks §6 (but a row ``hold_once`` names, the first time) and accepts —
        except a round session while ``withhold_round`` is set, where they decide nothing."""
        for d in bundles:
            self.sessions.append(d.name)
            live = self._live(d.name.removeprefix("issue_")) is not None
            if live and self.at_round_session:
                self.at_round_session(d)
            if live and self.withhold_round:
                continue
            hold = self.hold_once.pop(d.name, None) if live else None
            summary = d / "SUMMARY.md"
            lines = summary.read_text(encoding="utf-8").splitlines(keepends=True)
            summary.write_text("".join(
                ln if (hold and hold in ln) else ln.replace("- [ ]", "- [x]", 1)
                for ln in lines), encoding="utf-8")
            (d / leaves.SIGNOFF_DECISION).write_text("accept\n", encoding="utf-8")

    # -- the run ----------------------------------------------------------------------------

    def _flow(self, ids=("P", "S", "D"), *, do_publish: bool = True) -> dict[str, str]:
        err = io.StringIO()
        self.holds: dict[str, str] = {}
        with ExitStack() as ctx:
            ctx.enter_context(mock.patch.object(subprocess, "run", self._run_stub))
            ctx.enter_context(mock.patch.object(merge, "_sleep", lambda _s: None))
            ctx.enter_context(mock.patch.object(leaves, "do_build", self._build))
            ctx.enter_context(mock.patch.object(leaves, "run_review", self._review))
            ctx.enter_context(mock.patch.object(leaves, "run_signoff_batch", self._signoff))
            ctx.enter_context(mock.patch.object(
                leaves, "run_publish", lambda d, cfg: leaves._stub_publish(d, cfg)))
            if self.flaky is not None:
                ctx.enter_context(mock.patch.object(leaves, "_replace_record", self.flaky))
            if self.archive_fault is not None:
                ctx.enter_context(mock.patch.object(driver, "_archive_iteration",
                                                    self.archive_fault))
            ctx.enter_context(redirect_stdout(io.StringIO()))
            ctx.enter_context(redirect_stderr(err))
            results = flow.flow_ids(self.cfg, list(ids), do_publish=do_publish, do_act=False,
                                    by="T", today=TODAY, holds=self.holds)
        self.err = err.getvalue()
        self.assertNotIn("Traceback", self.err)
        return results

    def _publish_direct(self, iid: str = "P") -> int:
        """`pdca publish <iid>`, against the same host."""
        out, err = io.StringIO(), io.StringIO()
        with ExitStack() as ctx:
            ctx.enter_context(mock.patch.object(subprocess, "run", self._run_stub))
            ctx.enter_context(mock.patch.object(
                leaves, "run_publish", lambda d, cfg: leaves._stub_publish(d, cfg)))
            ctx.enter_context(redirect_stdout(out))
            ctx.enter_context(redirect_stderr(err))
            rc = publish.publish(self.cfg, iid, by="T", today=TODAY)
        self.err = err.getvalue() + out.getvalue()
        return rc

    def _fail_once(self, when: Callable[[Path, str], bool]) -> Callable[[Path, str], None]:
        """``leaves._replace_record``, but the first write ``when`` picks fails (disk full)."""
        real, left = leaves._replace_record, [1]

        def flaky(path: Path, text: str) -> None:
            if left[0] and when(Path(path), text):
                left[0] -= 1
                raise OSError(28, "No space left on device")
            real(path, text)

        return flaky

    # -- reading what happened --------------------------------------------------------------

    @property
    def p(self) -> Path:
        return self.cfg.bundle("P")

    def _rec(self, iid: str = "P") -> dict:
        return json.loads((self.cfg.bundle(iid) / "publish.json").read_text(encoding="utf-8"))

    def _round_commit(self) -> str:
        """The last round commit P's publish.json records, asserted to be there first, so a
        run that appended none fails on that rather than on a KeyError."""
        rec = self._rec()
        self.assertIn("round_commits", rec, self.err)
        return rec["round_commits"][-1]

    def _calls(self, verb: str, iid: str, since: int = 0) -> list[list[str]]:
        url = f"https://github.com/org/repo/pull/{iid}"
        return [c for c in self.gh_calls[since:] if c[1:3] == ["pr", verb] and url in c]

    def _muts(self, kind: str, tid: str) -> list[dict]:
        return [f for k, t, f in self.mutations if k == kind and t == tid]

    def _round_builds(self, n: int = 1) -> list[dict]:
        return [b for b in self.builds if b["bundle"] == "issue_P" and b["round"] == n]

    def _gate_lines(self, bundle: str = "issue_P") -> list[list[str]]:
        log = self.fx.tmp / "gate-env.log"
        rows = log.read_text(encoding="utf-8").splitlines() if log.is_file() else []
        return [r.split("|") for r in rows if r.startswith(bundle + "|")]

    def _merged(self, iid: str) -> bool:
        return self.prs.get(iid, {}).get("state") == "MERGED"

    def _tree(self, rev: str) -> str:
        return sb._git(self.fx.origin, "rev-parse", f"{rev}^{{tree}}").strip()

    def _rebuilt_tree(self, *patches: Path) -> str:
        """The tree of the wave's base with ``patches`` applied in order."""
        h = self.fx.human
        sb._git(h, "checkout", "-q", "--detach", self.base0)
        for p in patches:
            sb._git(h, "apply", str(p))
        sb._git(h, "add", "-A")
        tree = sb._git(h, "write-tree").strip()
        sb._git(h, "reset", "-q", "--hard")
        sb._git(h, "clean", "-fdq")
        return tree

    def _statuses(self) -> dict[str, str]:
        rnd = self._live("P")
        self.assertIsNotNone(rnd, self.err)
        return {t: v["status"] for t, v in rnd["threads"].items()}

    def _no_round(self) -> None:
        """No round opened: no archive, no record, no second build of P, no mutation."""
        self.assertFalse((self.p / "iteration-v1").exists(), self.err)
        self.assertFalse((self.p / ROUND).exists(), self.err)
        self.assertEqual([b["round"] for b in self.builds if b["bundle"] == "issue_P"], [0])
        self.assertEqual(self.mutations, [])

    def _resolved_by_its_reviewer_once_the_round_lands(self) -> None:
        """T2's reviewer resolves it by hand once the round's commit is on the PR, so only
        T1 — the harness's to answer — still blocks the merge."""
        self.on_round_push.append(lambda: self.threads["P"][1].update(resolved=True))

    # -- (1)–(6): one round, accepted, appended, answered, merged ---------------------------

    def test_a_round_rebuilds_on_the_pr_head_appends_one_commit_answers_and_merges(self):
        seen: dict = {}

        def at_build(d: Path) -> None:      # (1) what the reopen left, as Do starts
            seen["state"] = state.state(d)
            arch = d / "iteration-v1"
            seen["archived"] = sorted(p.name for p in arch.iterdir()) if arch.is_dir() else []
            seen["outcome"] = (signoff.outcome_token(arch / "SUMMARY.md")
                               if (arch / "SUMMARY.md").is_file() else "")
            seen["archive_state"] = state.state(arch)
            seen["record"] = self._live("P")
            seen["brief"] = (d / "brief.md").read_text(encoding="utf-8")
            seen["head_at_stop"] = self.reported["P"][-1]

        def at_session(d: Path) -> None:    # (3) before the round's accept
            seen["merges_before_accept"] = len(self._calls("merge", "P", self.round_mark))
            seen["mutations_before_accept"] = len(self.mutations)
            seen["pushes_before_accept"] = self.pushes[self.push_mark:]
            seen["tip_before_accept"] = self.fx._tip(self.prs["P"]["branch"])
            seen["state_at_session"] = state.state(d)

        self.at_round_build, self.at_round_session = at_build, at_session
        self._resolved_by_its_reviewer_once_the_round_lands()
        results = self._run_and_check_main_path(seen)

        # (5) the wave goes on: S merges after P, and the next wave (D) builds and publishes.
        self.assertTrue(self._merged("S"), self.err)
        self.assertIn("issue_D", [b["bundle"] for b in self.builds])
        self.assertEqual(results["D"], state.COMPLETE, self.err)
        d_build = next(b for b in self.builds if b["bundle"] == "issue_D")
        self.assertEqual(d_build["head"], self.fx._tip("main"))   # D built on the merged base
        # (c) the round never touched auto-iterate's budget, and needed no auto-iterate.
        self.assertFalse(self.cfg.auto_iterate)
        self.assertFalse((self.p / "auto-iterate.json").exists())
        # (6) `pdca status` lists P with its state, as any bundle; its archive is in the bundle.
        out = io.StringIO()
        with redirect_stdout(out):
            cli._status(self.cfg, None)
        rows = [ln.split() for ln in out.getvalue().splitlines()]
        self.assertIn([state.COMPLETE, "issue_P", "[PR", f"{self.prs['P']['url']}]"], rows)
        self.assertTrue((self.p / "iteration-v1").is_dir())

    def _run_and_check_main_path(self, seen: dict) -> dict[str, str]:
        results = self._flow()
        branch = self.prs["P"]["branch"]
        # (1) the stop opened a round: the accepted attempt archived with its accept and the
        # stop's remarks, the record pinned to the head the host reported, the threads carried.
        self.assertEqual(len(self._round_builds()), 1, self.err)       # the builder, once
        self.assertEqual(seen["state"], state.PLANNED)
        self.assertTrue({"SUMMARY.md", "patch.diff", REMARKS} <= set(seen["archived"]),
                        seen["archived"])
        self.assertEqual(seen["outcome"], "merged-wider")      # what an accept records
        self.assertEqual(seen["archive_state"], state.COMPLETE)  # the accept stands there
        rnd = seen["record"]
        pinned = rnd["pinned_head"]
        self.assertEqual(rnd["rounds"], 1)
        self.assertEqual(pinned, seen["head_at_stop"])
        self.assertEqual(rnd["branch"], branch)
        self.assertEqual({t: v["status"] for t, v in rnd["threads"].items()},
                         {T1: "open", T2: "open"})
        tail = seen["brief"].rsplit("\n## ", 1)[-1]
        self.assertTrue(tail.startswith("Remark round 1 — carry-forward"), tail[:80])
        for tid, where in ((T1, "a.py:12"), (T2, "b.py:3")):
            self.assertIn(tid, tail)
            self.assertIn(where, tail)
        # (2) Do and the gate read are based on the pinned PR head, not on origin/main.
        self.assertNotEqual(pinned, self.base0)
        self.assertEqual(self._round_builds()[0]["head"], pinned)
        gate = self._gate_lines()[-1]
        self.assertEqual(gate[1], pinned, gate)          # PDCA_BASE
        self.assertEqual(gate[2], "", gate)              # and no other base export
        self.assertEqual(gate[3], pinned, gate)          # the tree the gate read
        self.assertEqual(drift._resolve_base(self.cfg, self.p, "main")[2], pinned)
        # (3) nothing reached the host before the human's accept.
        self.assertEqual(seen["state_at_session"], state.AWAITING_SIGNOFF)
        self.assertEqual(seen["merges_before_accept"], 0)
        self.assertEqual(seen["mutations_before_accept"], 0)
        self.assertEqual(seen["pushes_before_accept"], [])
        self.assertEqual(seen["tip_before_accept"], pinned)
        # (4) one commit on the PR branch, on the pinned head, pushed without force, no new PR.
        new = [c for c in sb._git(self.fx.origin, "rev-list", f"{pinned}..{branch}").split()]
        self.assertEqual(len(new), 1, new)
        sha = new[0]
        self.assertEqual(sb._git(self.fx.origin, "rev-parse", f"{sha}^").strip(), pinned)
        round_pushes = [c for c in self.pushes[self.push_mark:]
                        if any(a.endswith(branch) for a in c[4:])]
        self.assertEqual(len(round_pushes), 1, self.pushes[self.push_mark:])
        for push in round_pushes:
            self.assertFalse([a for a in push if a.startswith("--force")], push)
        # The commit's sha was on disk (`pushing`) before the push left, and is `round_commit`
        # once recorded.
        self.assertEqual(self.pushing_at_push, [sha])
        self.assertEqual(self._live("P").get("round_commit"), sha)
        self.assertNotIn("pushing", self._live("P"))
        creates = [c for c in self.gh_calls if c[1:3] == ["pr", "create"]
                   and Path(c[c.index("--body-file") + 1]).parent == self.p]
        self.assertEqual(len(creates), 1)                # the first publish's, and no other
        rec = self._rec()
        self.assertEqual(rec["mode"], "new-pr")
        self.assertEqual(rec["pr_url"], self.prs["P"]["url"])
        self.assertEqual(rec["round_commits"], [sha])
        self.assertEqual(self._tree(sha), self._rebuilt_tree(
            self.p / "iteration-v1" / "patch.diff", self.p / "patch.diff"))
        # (5) T1 addressed (its file changed, answered true): one reply naming the commit and
        # one resolve. T2 answered false: no call, declined. Then P merged, once.
        self.assertEqual(len(self._muts("reply", T1)), 1, self.mutations)
        self.assertIn(sha, self._muts("reply", T1)[0]["body"])
        self.assertEqual(len(self._muts("resolve", T1)), 1)
        self.assertEqual(self._muts("reply", T2) + self._muts("resolve", T2), [])
        self.assertEqual(self._statuses(), {T1: f"resolved:{sha}", T2: "declined"})
        self.assertNotIn("replying", self._live("P")["threads"][T1])
        self.assertEqual(len(self._calls("merge", "P", self.round_mark)), 1)
        self.assertTrue(self._merged("P"), self.err)
        self.assertEqual(results["P"], state.COMPLETE)
        return results

    # -- (a) off by default -----------------------------------------------------------------

    def test_a_no_round_with_remark_rounds_off(self):
        self.cfg.remark_rounds = 0
        results = self._flow()
        self.assertTrue((self.p / REMARKS).is_file(), self.err)   # #838's stop, as before
        self._no_round()
        self.assertIn("did not merge; STOPPING", self.err)
        self.assertNotIn("remark round", self.err)
        self.assertEqual(results["D"], state.PLANNED)
        self.assertFalse(self._merged("P"))

    def test_a_the_default_is_off(self):
        # Unset in the dataclass and in a pdca.toml that does not name it.
        default = type(self.cfg)(
            root=self.cfg.root, bundle_root=self.cfg.bundle_root,
            process_dir=self.cfg.process_dir, templates_dir=self.cfg.templates_dir,
            default_branch="main", tracker_system="github", tracker_url="",
            issue_id_example="#1", builder=self.cfg.builder, reviewer=self.cfg.reviewer)
        self.assertEqual(getattr(default, "remark_rounds", None), 0)
        (self.fx.tmp / "pdca.toml").write_text("[driver]\nwave_mode = \"merge\"\n",
                                               encoding="utf-8")
        with redirect_stderr(io.StringIO()):
            loaded = type(self.cfg).load(self.fx.tmp)
        self.assertEqual(getattr(loaded, "remark_rounds", None), 0)

    # -- a reopen that fails part-way --------------------------------------------------------

    def test_a_reopen_that_fails_puts_the_bundle_back_as_the_stop_left_it(self):
        # P ships a test file in the bundle, at a path the archive flattens.
        sb._brief(self.p, extra="- **Test file:** tests/test_p.py\n")
        (self.p / "tests").mkdir()
        (self.p / "tests" / "test_p.py").write_text("# P's test\n", encoding="utf-8")
        real = driver._archive_iteration

        def archive_then_fail(d: Path, n: int, *, include_brief: bool) -> None:
            real(d, n, include_brief=include_brief)    # every file moved …
            raise OSError(5, "Input/output error")     # … then the step fails

        self.archive_fault = archive_then_fail
        results = self._flow()
        self.archive_fault = None
        failed = [x for x in self.err.splitlines() if "open a remark round failed" in x]
        self.assertEqual(len(failed), 1, self.err)
        self.assertIn("left COMPLETE", failed[0])
        self.assertIn("did not merge; STOPPING", self.err)
        # Put back as the stop left it: no round counted, nothing archived, the accepted
        # attempt and its texts where they were, the brief as it was.
        self.assertFalse((self.p / ROUND).exists(), self.err)
        self.assertFalse((self.p / "iteration-v1").exists())
        self.assertEqual(state.state(self.p), state.COMPLETE)
        for name, data in self.at_stop["P"].items():
            self.assertEqual((self.p / name).read_bytes(), data, name)
        for name in (REMARKS, publish.COMMIT_MSG, publish.PR_BODY, "check-gates.json",
                     "check-review.md", "build-notes.md"):
            self.assertTrue((self.p / name).is_file(), name)
        self.assertEqual((self.p / "tests" / "test_p.py").read_text(encoding="utf-8"),
                         "# P's test\n")
        self.assertFalse([p.name for p in self.p.iterdir() if p.name.endswith(".partial")])
        self.assertEqual(self._round_builds(), [])
        self.assertEqual(self.mutations, [])
        self.assertEqual(results["D"], state.PLANNED)
        # Nothing is stuck: once its threads are resolved at the PR, a re-run merges P (the
        # merge marker still names the patch it holds) and builds D.
        self.assertTrue(merged.marked_for_this_patch(self.p, self._rec()))
        for t in self.threads["P"]:
            t["resolved"] = True
        results = self._flow()
        self.assertTrue(self._merged("P"), self.err)
        self.assertEqual(results["D"], state.COMPLETE, self.err)

    # -- (b) the cap ------------------------------------------------------------------------

    def test_b_a_thread_still_open_after_the_last_round_stops_the_run(self):
        results = self._flow()
        self.assertEqual(len(self._round_builds()), 1, self.err)
        self.assertEqual(self._statuses()[T2], "declined")
        self.assertEqual(self._round_builds(2), [])
        lines = [x for x in self.err.splitlines() if "remark rounds exhausted" in x]
        self.assertEqual(len(lines), 1, self.err)
        self.assertIn(self.prs["P"]["url"], lines[0])
        self.assertIn(T2, lines[0])
        self.assertFalse(self._merged("P"))
        self.assertEqual(results["D"], state.PLANNED)
        # The line's advice is one a re-run can follow: rounds open only in the run that
        # stopped on the block, so it does not offer more rounds.
        self.assertIn("Resolve them at the PR, then re-run.", lines[0])
        self.assertNotIn("raise", lines[0])
        # Followed: T2 resolved at the PR, the re-run merges P and builds D, with no round.
        self.threads["P"][1]["resolved"] = True
        mark, muts = len(self.gh_calls), len(self.mutations)
        results = self._flow()
        self.assertEqual(len(self._calls("merge", "P", mark)), 1, self.err)
        self.assertTrue(self._merged("P"), self.err)
        self.assertEqual(results["D"], state.COMPLETE, self.err)
        self.assertEqual(self._round_builds(2), [])
        self.assertEqual(self.mutations[muts:], [])

    def test_b_a_new_thread_on_the_rounds_commit_opens_a_second_round_for_it_alone(self):
        self.cfg.remark_rounds = 2
        # A reviewer posts T3 on c.py once the round's commit is on the PR; T2 stays open.
        self.on_round_push.append(lambda: self.threads["P"].append(
            _thread(T3, "c.py", 1, "Please add c.py.", "dave")))
        self._flow()
        self.assertEqual(len(self._round_builds(2)), 1, self.err)
        rnd = self._live("P")
        self.assertEqual(rnd["rounds"], 2)
        brief = (self.p / "brief.md").read_text(encoding="utf-8")
        tail = brief.rsplit("\n## ", 1)[-1]
        self.assertTrue(tail.startswith("Remark round 2 — carry-forward"), tail[:80])
        self.assertIn(T3, tail)
        self.assertNotIn(T2, tail)             # declined in round 1: never carried again
        self.assertEqual(rnd["threads"][T2]["status"], "declined")
        self.assertTrue(rnd["threads"][T3]["status"].startswith("resolved:"), rnd)
        self.assertEqual(self._muts("reply", T2) + self._muts("resolve", T2), [])
        self.assertTrue((self.p / "iteration-v2").is_dir())
        self.assertEqual(len(self._rec()["round_commits"]), 2)
        # T2 still blocks after round 2, and the budget is spent.
        self.assertIn("remark rounds exhausted", self.err)

    # -- (c) auto-iterate's budget is not the round's cap ------------------------------------

    def test_c_a_round_neither_needs_nor_spends_auto_iterate(self):
        self.cfg.auto_iterate = False
        self.cfg.max_auto_iters = 0
        self._resolved_by_its_reviewer_once_the_round_lands()
        self._flow()
        self.assertEqual(len(self._round_builds()), 1, self.err)
        self.assertFalse((self.p / "auto-iterate.json").exists())
        self.assertTrue(self._merged("P"), self.err)

    # -- (d) a finding the reviewer raises for the human ------------------------------------

    def _raised_for_the_human(self, note: str, row: str) -> None:
        """The round's review raises ``note`` for the human; its §6 row (found by ``row``) is
        left open at the first session and ticked at the second. T1 is answered addressed and
        its file changed — and still neither replied to nor resolved."""
        self.review_note["issue_P"] = note
        self.hold_once["issue_P"] = row          # the first round session leaves its row open
        self.sessions_seen: list[tuple[str, list[str]]] = []
        self.at_round_session = lambda d: self.sessions_seen.append(
            (state.state(d), signoff.open_needs_human(d / "SUMMARY.md")))
        self._flow()
        self.assertGreaterEqual(len(self.sessions_seen), 2, self.err)
        first_state, first_rows = self.sessions_seen[0]
        self.assertEqual(first_state, state.AWAITING_SIGNOFF)
        self.assertTrue([r for r in first_rows if row in r], first_rows)   # its row in §6
        # The first accept was refused with that row open; the second, with it ticked, went on.
        again_state, again_rows = self.sessions_seen[1]
        self.assertEqual(again_state, state.AWAITING_SIGNOFF)
        self.assertTrue([r for r in again_rows if row in r], again_rows)
        self.assertEqual(state.state(self.p), state.COMPLETE)
        self.assertEqual(self._muts("reply", T1) + self._muts("resolve", T1), [])
        self.assertEqual(self._statuses()[T1], "declined")
        self.assertFalse(self._merged("P"))

    def test_d_a_finding_that_names_the_thread_holds_it(self):
        self._raised_for_the_human(f"Review thread {T1} asks for a design decision the patch "
                                   "cannot settle alone.", T1)

    def test_d_a_finding_that_cites_only_where_it_is_holds_the_thread(self):
        # The usual way a reviewer cites a finding: by file and line, not by the thread's id.
        note = "The change asked at a.py:12 alters the public API; a design decision."
        self._raised_for_the_human(note, "a.py:12")
        self.assertNotIn(T1, (self.p / "SUMMARY.md").read_text(encoding="utf-8")
                         .split("## 6.")[-1].split("## 7.")[0])

    def _cleared_at_the_accept(self, name: str, text: str) -> None:
        """P carries ``text`` in ``name`` before it is built: a finding at a.py:5, the file T1
        is on, that P's first §6 shows and the human ticks at the accept. The reopen carries
        that tick as an iterate does, so the finding is not back in the round's §6, open or
        ticked, and holds nothing: T1 is answered and P merges."""
        (self.p / name).write_text(text, encoding="utf-8")
        rows: list[str] = []
        self.at_round_session = lambda d: rows.extend(
            signoff.open_needs_human(d / "SUMMARY.md")
            + signoff.cleared_needs_human(d / "SUMMARY.md"))
        self._resolved_by_its_reviewer_once_the_round_lands()
        self._flow()
        first = self.p / "iteration-v1" / "SUMMARY.md"
        self.assertTrue(first.is_file(), self.err)
        self.assertTrue([r for r in signoff.cleared_needs_human(first) if "a.py:5" in r],
                        first.read_text(encoding="utf-8"))           # seen, and ticked
        self.assertTrue(rows, self.err)                              # the round's session
        self.assertEqual([r for r in rows if "a.py:5" in r], [])
        sha = self._round_commit()
        self.assertEqual(len(self._muts("reply", T1)), 1, self.mutations)
        self.assertEqual(self._statuses(), {T1: f"resolved:{sha}", T2: "declined"})
        self.assertTrue(self._merged("P"), self.err)

    def test_d_a_plan_advisory_finding_cleared_at_the_accept_holds_no_thread(self):
        self._cleared_at_the_accept(
            "plan-advisory-x.md",
            "# Plan review\n\n- NEEDS-HUMAN — the plan's scope note at a.py:5 should be "
            "confirmed\n\n<!-- pdca:leaf-complete -->\n")
        self.assertTrue((self.p / "plan-advisory-x.md").is_file())     # kept, as an iterate
        cleared = json.loads((self.p / "plan-advisory-cleared.json").read_text(encoding="utf-8"))
        self.assertTrue([t for t in cleared["items"] if "a.py:5" in t], cleared)

    def test_d_a_deferred_finding_cleared_at_the_accept_holds_no_thread(self):
        self._cleared_at_the_accept(
            "deferred-findings.json",
            json.dumps({"items": ["An earlier finding at a.py:5 should be confirmed."]}))
        ledger = self.p / "deferred-findings.json"
        self.assertNotIn("a.py:5", ledger.read_text(encoding="utf-8") if ledger.is_file()
                         else "")

    # -- (e) "addressed" needs the delta to touch the thread's file --------------------------

    def test_e_addressed_without_a_change_to_its_file_is_declined(self):
        self.round_files = [{"b.py": B_ROUND}]  # the delta changes b.py, never a.py
        self._flow()
        self.assertEqual(len(self._round_builds()), 1, self.err)
        self.assertEqual(self.mutations, [])
        self.assertEqual(self._statuses(), {T1: "declined", T2: "declined"})
        self.assertFalse(self._merged("P"))

    def test_e_text_the_delta_adds_never_names_a_file_it_does_not_change(self):
        # The delta only adds note.txt, one of whose lines reads `++ b/a.py`: in the diff that
        # is the hunk line `+++ b/a.py`, the shape of a file header for a.py.
        self.round_files = [{"note.txt": "a note\n++ b/a.py\n"}]
        self._flow()
        self.assertEqual(len(self._round_builds()), 1, self.err)
        patch = (self.p / "patch.diff").read_text(encoding="utf-8")
        self.assertIn("\n+++ b/a.py\n", patch)
        self.assertEqual([ln for ln in patch.splitlines() if ln.startswith("diff --git")],
                         ["diff --git a/note.txt b/note.txt"])
        self.assertEqual(self.mutations, [])
        self.assertEqual(self._statuses(), {T1: "declined", T2: "declined"})
        self.assertFalse(self._merged("P"))

    def test_e_a_file_git_quotes_in_the_diff_still_counts_as_changed(self):
        self.files["P"] = {CAFE: "c1 = 1\n"}
        self.seed["P"] = [_thread(T1, CAFE, 1, "Name this.", "alice")]
        self.round_files = [{CAFE: "c1 = one()\n"}]
        self.responses = [{T1: {"addressed": True, "reply": "Named it."}}]
        self._flow()
        self.assertEqual(len(self._round_builds()), 1, self.err)
        patch = (self.p / "patch.diff").read_text(encoding="utf-8")
        self.assertIn('diff --git "a/caf\\303\\251.py" "b/caf\\303\\251.py"', patch)
        sha = self._round_commit()
        self.assertEqual(len(self._muts("reply", T1)), 1, self.mutations)
        self.assertEqual(len(self._muts("resolve", T1)), 1)
        self.assertEqual(self._statuses(), {T1: f"resolved:{sha}"})
        self.assertTrue(self._merged("P"), self.err)

    # -- (f) a failed call: no merge now, never a second reply later ------------------------

    def test_f_a_failed_resolve_stops_without_merging_and_the_rerun_finishes_it(self):
        self.fail_resolve[T1] = 1
        self._resolved_by_its_reviewer_once_the_round_lands()
        results = self._flow()
        self.assertIn("round_commits", self._rec(), self.err)     # the round's commit landed
        sha = self._round_commit()
        self.assertEqual(self._calls("merge", "P", self.round_mark), [], self.err)
        self.assertFalse(self._merged("P"))
        self.assertNotEqual(cli._results_rc(results, holds=self.holds), 0)
        self.assertEqual(self._statuses()[T1], f"replied:{sha}")
        self.assertEqual(len(self._muts("reply", T1)), 1)
        # The re-run: P is finished, D waits for it, so P is merged before wave 0.
        mark = len(self.gh_calls)
        results = self._flow()
        self.assertEqual(len(self._muts("reply", T1)), 1, self.mutations)   # no second reply
        self.assertEqual(len(self._muts("resolve", T1)), 2)
        self.assertEqual(self._statuses()[T1], f"resolved:{sha}")
        self.assertEqual(len(self._calls("merge", "P", mark)), 1, self.err)
        self.assertTrue(self._merged("P"), self.err)
        self.assertEqual(results["D"], state.COMPLETE, self.err)

    def test_f_a_reply_whose_record_failed_is_not_posted_again(self):
        # The host takes T1's reply; the write recording it then fails (disk full; a run
        # killed right after the call is the same).
        self._resolved_by_its_reviewer_once_the_round_lands()
        self.flaky = self._fail_once(
            lambda path, text: path.name == ROUND and '"replied:' in text)
        results = self._flow()
        self.flaky = None
        sha = self._round_commit()
        self.assertEqual(len(self._muts("reply", T1)), 1, self.err)
        self.assertEqual(len(self.threads["P"][0]["replies"]), 1)      # it is on the thread
        self.assertEqual(self._statuses()[T1], "open")                  # its outcome is not
        self.assertFalse(self._merged("P"))
        self.assertNotEqual(cli._results_rc(results, holds=self.holds), 0)
        self.assertEqual(self.comment_reads, [])       # a first reply needs no read
        # A re-run that cannot read the thread posts nothing and does not merge.
        self.unreadable_comments = True
        self._flow()
        self.assertEqual(len(self._muts("reply", T1)), 1, self.mutations)
        self.assertEqual(len(self.threads["P"][0]["replies"]), 1)
        self.assertEqual(self._muts("resolve", T1), [])
        self.assertEqual(self.comment_reads, [T1])
        self.assertIn("could not be read to check", self.err)
        self.assertFalse(self._merged("P"))
        self.assertEqual(self._live("P")["threads"][T1].get("replying"), sha)   # still unsure
        # One that can finds the reply there: none is sent again, T1 is resolved, P merges.
        self.unreadable_comments = False
        results = self._flow()
        self.assertEqual(len(self._muts("reply", T1)), 1, self.mutations)
        self.assertEqual(len(self.threads["P"][0]["replies"]), 1)
        self.assertEqual(self.comment_reads, [T1, T1])
        self.assertEqual(len(self._muts("resolve", T1)), 1)
        self.assertEqual(self._statuses(), {T1: f"resolved:{sha}", T2: "declined"})
        self.assertNotIn("replying", self._live("P")["threads"][T1])
        self.assertTrue(self._merged("P"), self.err)
        self.assertEqual(results["D"], state.COMPLETE, self.err)

    def test_f_a_reply_whose_answer_was_lost_is_found_on_the_host(self):
        self.lost_reply[T1] = 1                  # the host takes it; the answer never arrives
        self._resolved_by_its_reviewer_once_the_round_lands()
        results = self._flow()
        sha = self._round_commit()
        self.assertEqual(len(self.threads["P"][0]["replies"]), 1, self.err)
        self.assertFalse(self._merged("P"))
        self.assertNotEqual(cli._results_rc(results, holds=self.holds), 0)
        results = self._flow()
        self.assertEqual(len(self._muts("reply", T1)), 1, self.mutations)
        self.assertEqual(len(self.threads["P"][0]["replies"]), 1)
        self.assertEqual(self.comment_reads, [T1])
        self.assertEqual(self._statuses(), {T1: f"resolved:{sha}", T2: "declined"})
        self.assertTrue(self._merged("P"), self.err)
        self.assertEqual(results["D"], state.COMPLETE, self.err)

    def test_f_a_reply_the_host_never_took_is_sent_by_the_rerun(self):
        self.fail_reply[T1] = 1
        self._resolved_by_its_reviewer_once_the_round_lands()
        self._flow()
        sha = self._round_commit()
        self.assertEqual(self.threads["P"][0]["replies"], [], self.err)
        self.assertFalse(self._merged("P"))
        results = self._flow()
        self.assertEqual(len(self._muts("reply", T1)), 2, self.mutations)   # sent, refused …
        self.assertEqual(len(self.threads["P"][0]["replies"]), 1)           # … sent once more
        self.assertIn(sha, self.threads["P"][0]["replies"][0])
        self.assertEqual(self._statuses(), {T1: f"resolved:{sha}", T2: "declined"})
        self.assertTrue(self._merged("P"), self.err)
        self.assertEqual(results["D"], state.COMPLETE, self.err)

    # -- the round's commit pushed, then its record failed ----------------------------------

    def _pushed_but_unrecorded(self) -> str:
        """A round whose commit reaches the PR, and whose publish.json write recording it then
        fails once (disk full; a run killed right after the push is the same). Returns that
        commit."""
        self._resolved_by_its_reviewer_once_the_round_lands()
        self.flaky = self._fail_once(
            lambda path, text: path.name == "publish.json" and '"round_commits"' in text)
        results = self._flow()
        self.flaky = None
        rnd = self._live("P")
        self.assertIsNotNone(rnd, self.err)
        branch = self.prs["P"]["branch"]
        new = sb._git(self.fx.origin, "rev-list", f"{rnd['pinned_head']}..{branch}").split()
        self.assertEqual(len(new), 1, self.err)            # the commit is on the PR …
        self.assertNotIn("round_commits", self._rec())       # … and not recorded there
        self.assertNotIn("round_commit", rnd)
        self.assertEqual(rnd.get("pushing"), new[0])          # but its sha is on disk
        self.assertIn("recording it failed", self.err)
        self.assertEqual(self.mutations, [])
        self.assertFalse(self._merged("P"))
        self.assertNotEqual(cli._results_rc(results, holds=self.holds), 0)
        return new[0]

    def _round_pushes(self) -> list[list[str]]:
        branch = self.prs["P"]["branch"]
        return [c for c in self.pushes if f"HEAD:refs/heads/{branch}" in c]

    def test_a_rerun_records_a_pushed_round_commit_then_answers_and_merges(self):
        sha = self._pushed_but_unrecorded()
        results = self._flow()
        self.assertEqual(len(self._round_pushes()), 1, self.pushes)   # never pushed again
        rec, rnd = self._rec(), self._live("P")
        self.assertEqual(rec["round_commits"], [sha])
        self.assertEqual(rec[merged.MARKED_PATCH], merged.patch_hash(self.p))
        self.assertEqual(rnd.get("round_commit"), sha)
        self.assertNotIn("pushing", rnd)
        self.assertEqual(len(self._muts("reply", T1)), 1, self.err)
        self.assertIn(sha, self._muts("reply", T1)[0]["body"])
        self.assertEqual(self._statuses(), {T1: f"resolved:{sha}", T2: "declined"})
        self.assertEqual(self._round_builds(2), [])              # no round on its own commit
        self.assertTrue(self._merged("P"), self.err)
        self.assertEqual(results["D"], state.COMPLETE, self.err)

    def test_publish_records_its_own_pushed_commit_rather_than_refusing_it(self):
        sha = self._pushed_but_unrecorded()
        rc = self._publish_direct()
        self.assertEqual(rc, 0, self.err)
        self.assertEqual(len(self._round_pushes()), 1, self.pushes)   # nothing pushed again
        rec, rnd = self._rec(), self._live("P")
        self.assertEqual(rec["round_commits"], [sha])
        self.assertEqual(rec[merged.MARKED_PATCH], merged.patch_hash(self.p))
        self.assertEqual(rnd.get("round_commit"), sha)
        self.assertNotIn("pushing", rnd)
        self.assertEqual(self._statuses(), {T1: "open", T2: "open"})   # answered at the merge

    # -- (g) the PR branch moved during the round -------------------------------------------

    def _moved_during_round(self, also: Callable[[], None] | None = None) -> str:
        moved: dict[str, str] = {}

        def push_on_pr(_d: Path) -> None:
            if not moved:
                branch = self.prs["P"]["branch"]
                moved["head"] = self.fx._push_from_human({"z.txt": "someone else\n"},
                                                         to=branch, off=f"origin/{branch}")
                if also is not None:
                    also()

        self.at_round_session = push_on_pr
        self._flow()
        self.assertIn("head", moved, f"no remark round reached sign-off\n{self.err}")
        return moved["head"]

    def test_g_a_branch_that_moved_is_refused_with_nothing_pushed(self):
        pinned_before: list[str] = []
        self.at_round_build = lambda d: pinned_before.append(self._live("P")["pinned_head"])
        moved = self._moved_during_round()
        pinned = pinned_before[0]
        self.assertEqual(self.fx._tip(self.prs["P"]["branch"]), moved)   # nothing pushed
        self.assertNotIn("round_commits", self._rec())
        lines = [x for x in self.err.splitlines() if moved in x and pinned in x]
        self.assertTrue(lines, self.err)
        self.assertIn("new remark round", lines[0])
        self.assertEqual(self.mutations, [])
        self.assertFalse(self._merged("P"))
        # remark_rounds = 1: no budget. The stop says the round's commit never reached the PR
        # and leaves it to a human, as a re-run cannot append it.
        stop = [x for x in self.err.splitlines() if "remark rounds exhausted" in x]
        self.assertEqual(len(stop), 1, self.err)
        self.assertIn(pinned, stop[0])
        self.assertIn("not appended", stop[0])
        self.assertIn("a human decides", stop[0])
        self.assertNotIn("re-run", stop[0])

    def test_g_with_budget_left_the_next_round_is_pinned_to_the_new_head(self):
        self.cfg.remark_rounds = 2
        self.round_files = [{"a.py": A_ROUND}, {"a.py": A_ROUND}]
        self.responses = [self.responses[0], {T1: self.responses[0][T1]}]
        pinned_before: list[str] = []
        self.at_round_build = lambda d: pinned_before.append(self._live("P")["pinned_head"])
        # T2's reviewer resolves it at the PR while round 1 waits for sign-off.
        moved = self._moved_during_round(also=lambda: self.threads["P"][1].update(resolved=True))
        rnd = self._live("P")
        self.assertEqual(rnd["rounds"], 2, self.err)
        self.assertEqual(rnd["pinned_head"], moved)
        self.assertEqual(self._round_builds(2)[0]["head"], moved)
        opened = [x for x in self.err.splitlines() if "remark round 2 of 2" in x]
        self.assertEqual(len(opened), 1, self.err)
        self.assertIn(pinned_before[0], opened[0])
        self.assertIn(moved[:12], opened[0])
        # Round 1 never answered T2 and the host no longer lists it: not round 2's thread.
        self.assertNotIn(T2, rnd["threads"])
        self.assertNotIn(T2, (self.p / "brief.md").read_text(encoding="utf-8")
                         .rsplit("\n## ", 1)[-1])
        self.assertEqual(self._muts("reply", T2) + self._muts("resolve", T2), [])
        sha = self._round_commit()
        self.assertEqual(sb._git(self.fx.origin, "rev-parse", f"{sha}^").strip(), moved)
        self.assertEqual(rnd["threads"][T1]["status"], f"resolved:{sha}")
        self.assertTrue(self._merged("P"), self.err)

    def test_g_a_push_refused_as_the_branch_moved_during_host_ci_opens_the_next_round(self):
        # Someone pushes to the PR branch after publish checked it is at the pinned head and
        # before its own push (the host CI gate runs in between): the plain push is refused.
        self.cfg.remark_rounds = 2
        self.round_files = [{"a.py": A_ROUND}, {"a.py": A_ROUND}]
        self.responses = [self.responses[0], dict(self.responses[0])]
        moved: list[str] = []
        pinned: list[str] = []
        self.before_round_push.append(lambda: moved.append(self.fx._push_from_human(
            {"z.txt": "someone else\n"}, to=self.prs["P"]["branch"],
            off=f"origin/{self.prs['P']['branch']}")))
        self.at_round_build = lambda d: pinned.append(self._live("P")["pinned_head"])
        self._resolved_by_its_reviewer_once_the_round_lands()
        results = self._flow()
        self.assertTrue(moved, self.err)
        refused = [x for x in self.err.splitlines() if "push was refused" in x]
        self.assertEqual(len(refused), 1, self.err)
        self.assertIn(moved[0], refused[0])
        self.assertIn(pinned[0], refused[0])
        self.assertNotIn("step failed", self.err)
        rnd = self._live("P")
        self.assertEqual(rnd["rounds"], 2, self.err)
        self.assertEqual(rnd["pinned_head"], moved[0])
        self.assertEqual(self._round_builds(2)[0]["head"], moved[0])
        sha = self._round_commit()
        self.assertEqual(self._rec()["round_commits"], [sha])    # round 1's never landed
        self.assertEqual(sb._git(self.fx.origin, "rev-parse", f"{sha}^").strip(), moved[0])
        self.assertEqual(rnd["threads"][T1]["status"], f"resolved:{sha}")
        self.assertTrue(self._merged("P"), self.err)
        self.assertEqual(results["D"], state.COMPLETE, self.err)

    def _signed_off_in_a_later_run(self) -> str:
        """Round 1 reaches its sign-off in run 1, where the human decides nothing; the next
        run is the one where the human accepts. Returns the round's pinned head."""
        self.withhold_round = True
        self._flow()
        self.withhold_round = False
        rnd = self._live("P")
        self.assertIsNotNone(rnd, self.err)
        self.assertEqual(state.state(self.p), state.AWAITING_SIGNOFF, self.err)
        self.assertEqual(self.mutations, [])
        self.assertFalse(self._merged("P"))
        self.assertEqual(self.fx._tip(self.prs["P"]["branch"]), rnd["pinned_head"])
        return rnd["pinned_head"]

    def _signed_off_in_a_later_run_after_the_branch_moved(self) -> tuple[str, str]:
        """As :meth:`_signed_off_in_a_later_run`, and someone pushes to the PR branch between
        the two runs. Returns the round's pinned head and the head the branch moved to."""
        pinned = self._signed_off_in_a_later_run()
        branch = self.prs["P"]["branch"]
        moved = self.fx._push_from_human({"z.txt": "someone else\n"}, to=branch,
                                         off=f"origin/{branch}")
        return pinned, moved

    def test_g_a_round_signed_off_in_a_later_run_is_appended_answered_and_merged(self):
        pinned = self._signed_off_in_a_later_run()
        self._resolved_by_its_reviewer_once_the_round_lands()
        results = self._flow()            # the run's own publish appends the round's commit
        sha = self._round_commit()
        self.assertEqual(sb._git(self.fx.origin, "rev-parse", f"{sha}^").strip(), pinned)
        self.assertEqual(len(self._muts("reply", T1)), 1, self.mutations)
        self.assertEqual(self._statuses(), {T1: f"resolved:{sha}", T2: "declined"})
        self.assertEqual(self._round_builds(2), [])
        self.assertTrue(self._merged("P"), self.err)
        self.assertEqual(results["D"], state.COMPLETE, self.err)

    def test_g_a_round_signed_off_in_a_later_run_after_the_branch_moved_opens_the_next(self):
        self.cfg.remark_rounds = 2
        self.round_files = [{"a.py": A_ROUND}, {"a.py": A_ROUND}]
        self.responses = [self.responses[0], dict(self.responses[0])]
        pinned, moved = self._signed_off_in_a_later_run_after_the_branch_moved()
        self._resolved_by_its_reviewer_once_the_round_lands()
        results = self._flow()
        rnd = self._live("P")
        self.assertEqual(rnd["rounds"], 2, self.err)
        self.assertEqual(rnd["pinned_head"], moved)
        self.assertEqual(self._round_builds(2)[0]["head"], moved)
        self.assertTrue((self.p / "iteration-v2").is_dir())     # round 1, accepted, archived
        sha = self._round_commit()
        self.assertEqual(self._rec()["round_commits"], [sha])    # round 1's never landed
        self.assertEqual(sb._git(self.fx.origin, "rev-parse", f"{sha}^").strip(), moved)
        self.assertEqual(rnd["threads"][T1]["status"], f"resolved:{sha}")
        self.assertTrue(self._merged("P"), self.err)
        self.assertEqual(results["D"], state.COMPLETE, self.err)
        self.assertEqual([x for x in self.err.splitlines() if "pdca publish" in x], [], self.err)

    def test_g_a_round_signed_off_later_with_no_rounds_left_never_advises_publish(self):
        pinned, moved = self._signed_off_in_a_later_run_after_the_branch_moved()
        results = self._flow()
        self.assertEqual(state.state(self.p), state.COMPLETE)
        self.assertEqual(self.fx._tip(self.prs["P"]["branch"]), moved)   # nothing pushed
        self.assertEqual(self.mutations, [])
        self.assertFalse(self._merged("P"))
        self.assertEqual(results["D"], state.PLANNED)
        stop = [x for x in self.err.splitlines() if "remark rounds exhausted" in x]
        self.assertEqual(len(stop), 1, self.err)
        self.assertIn(pinned, stop[0])
        self.assertIn("a human decides", stop[0])
        # `pdca publish` cannot append a round whose branch moved, so nothing says to run it.
        self.assertEqual([x for x in self.err.splitlines() if "pdca publish" in x], [], self.err)

    # -- (h) a block with no thread to reply to --------------------------------------------

    def test_h_a_block_with_no_threads_opens_no_round(self):
        # A CHANGES_REQUESTED review with nothing to reply to.
        self.seed["P"] = []
        self.changes_requested.add("P")
        self._flow()
        self.assertEqual(json.loads((self.p / REMARKS).read_text(encoding="utf-8"))["threads"],
                         [])
        self._no_round()
        self.assertIn("did not merge; STOPPING", self.err)

    def test_h_threads_that_could_not_be_read_open_no_round(self):
        self.seed["P"] = []
        self.changes_requested.add("P")
        self.unreadable_threads = True
        self._flow()
        self.assertIsNone(json.loads((self.p / REMARKS).read_text(encoding="utf-8"))["threads"])
        self._no_round()

    # -- (i) a dry run, --no-publish and stack mode never open one ---------------------------

    def test_i_a_dry_run_opens_no_round(self):
        self.cfg.publisher = dataclasses.replace(self.cfg.publisher, mode="stub")
        self._flow()
        self._no_round()
        self.assertEqual([c for c in self.gh_calls if c[1:3] == ["pr", "merge"]], [])

    def test_i_no_publish_opens_no_round(self):
        self._flow(do_publish=False)
        self._no_round()
        self.assertEqual(self.gh_calls, [])

    def test_i_stack_mode_opens_no_round(self):
        self.cfg.wave_mode = "stack"
        self._flow()
        self._no_round()
        self.assertEqual([c for c in self.gh_calls if c[1:3] == ["pr", "merge"]], [])


if __name__ == "__main__":
    unittest.main()
