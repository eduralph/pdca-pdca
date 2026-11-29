"""A review bot's remark round reaches its PR as one commit (#922, the second child of #840).

With #921, a merge-mode PR blocked by review threads reopened as a remark round only for
threads from repo collaborators, and an accepted round stopped on "round publish not
available yet — apply patch.diff to <branch> by hand". Now:

* who opens a round: only a thread whose first comment's author is a ``[driver].review_bots``
  login (case and a trailing ``[bot]`` ignored on either side), and only when EVERY open
  thread is one. Any other thread — a person's, a deleted account's, an unlisted
  ``some-app[bot]``, one with no id — or a change request by anyone off the list leaves the
  PR to the human: no round, nothing archived or fetched, P unmerged and Q unbuilt, and one
  line naming what is theirs; no body of theirs reaches ``brief.md``. A value of the setting
  that is not a list of logins warns and names no bot;
* an accepted round is pushed: its ``patch.diff`` goes to the PR's branch as ONE commit whose
  parent is the round's ``pinned_head``, committed with a freshly drafted ``commit-msg.txt``
  (the first publish's moves to ``iteration-v1/``), by a plain push — never forced, no PR
  created, edited or readied. ``remark-round.json`` gets ``pushed`` = ``{"1": <sha>}`` (the
  threads stay ``open``), then ``publish.json`` gets ``round_commits`` and, only when it is
  already marked, the marker's hash for the round's patch. The run stops non-zero on a line
  naming the commit and the PR; nothing is merged or resolved.
* the PR is looked up first: unless the round's own PR is open from the branch (not closed,
  not merged by hand, not only another PR opened from it since), nothing is drafted, moved
  or pushed. A step that fails (that lookup, a branch moved or deleted, a host-CI row, a
  commit hook, a push the host refuses) stops with git's message and ``pdca publish <id>``
  as the retry, recording nothing and leaving the target checkout as it was found; a record
  write that fails after the push says the commit is on the PR and ``pdca publish`` must
  not run again, and the flow's stop line after it does not say otherwise; an empty delta
  records ``no-change`` and pushes nothing; a round already pushed pushes nothing again;
  ``--dry-run`` prints the plan and changes nothing. Declared host CI certifies
  ``pinned_head`` + ``patch.diff``, never a tip someone else moved.

Real git: the ``StackFoldGit`` fixture of tests/test_integrate_stack_bases.py (a bare
``origin``, a primary checkout and a scratch clone for the people outside the harness),
loaded by path as tests/test_merge_remark_round_open.py loads it. The run goes through
``flow.flow_ids`` with the real driver, worktrees, merge step and round publish. The builder,
reviewer, sign-off and publisher leaves are stubbed (the builder edits the real Do worktree;
the publisher leaf writes the texts), ``flow._publish_bundle`` cuts and pushes the first
attempt's PR branch the way publish does (a new branch, so a plain push), and ``gh`` is a
stub in front of ``subprocess.run`` answering the PR's state, rollup, merge state, review
threads (with ``authorAssociation`` NONE, as an app's comment has) and ``gh pr list``. The
publisher is not in stub mode: that turns the merge into a dry run.

Only modules are imported (never a symbol the change adds), so with the production change
reverted these cases still load and run, and fail on their assertions.
    cd template && PYTHONPATH=src python3 -m unittest tests.test_merge_remark_round_publish
"""

from __future__ import annotations

import dataclasses
import importlib.util
import io
import json
import shlex
import subprocess
import sys
import unittest
from contextlib import ExitStack, redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from pdca_harness import (cli, config, flow, leaves, merge, merged, publish, remark_round,
                          state, worktree)

_SPEC = importlib.util.spec_from_file_location(
    "stack_bases_fixture", Path(__file__).with_name("test_integrate_stack_bases.py"))
sb = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(sb)

TODAY = "2026-11-20"
P, Q = "50", "60"
PR = f"https://example.test/pr/{P}"
BRANCH = f"fix/{P}"
ROUND = "remark-round.json"
RESPONSES = "remark-responses.json"
REMARKS = "merge-remarks.json"
A = "".join(f"a line {i}\n" for i in range(1, 21))
B = "".join(f"b line {i}\n" for i in range(1, 11))
C = "".join(f"c line {i}\n" for i in range(1, 11))
MERGE_ERROR = ("GraphQL: Pull request is not mergeable: the base branch policy prohibits the "
               "merge. (mergePullRequest)")
FIRST_SUBJECT = "fix: stop the reads at the end of the list"
ROUND_SUBJECT = "fix: answer the review bots on the reads"
T3_BODY = "T3-BODY-FOR-THE-HUMAN: rewrite this module the way we discussed"

# A [gates] host_ci command that records the tree it ran in, without touching the index of
# the tree it is given (a scratch index file).
HOST_CI = r'''
import json, os, subprocess, sys, tempfile
here = os.getcwd()
with tempfile.TemporaryDirectory() as tmp:
    env = {**os.environ, "GIT_INDEX_FILE": os.path.join(tmp, "index")}
    subprocess.run(["git", "add", "--all"], cwd=here, env=env, check=True,
                   capture_output=True)
    tree = subprocess.run(["git", "write-tree"], cwd=here, env=env, check=True,
                          capture_output=True, text=True).stdout.strip()
with open(sys.argv[1], "a", encoding="utf-8") as fh:
    fh.write(json.dumps({"cwd": here, "tree": tree}) + "\n")
'''


def _node(tid: str | None, path: str, line: int, body: str, who: str | None,
          assoc: str = "NONE") -> dict:
    """One unresolved `reviewThreads` node as the host returns it: no ``id`` key when
    ``tid`` is None, and an author with no account (a deleted one) when ``who`` is None."""
    first = {"body": body, "url": f"{PR}#{tid}", "authorAssociation": assoc,
             "author": None if who is None else {"login": who}}
    node = {"isResolved": False, "isOutdated": False, "path": path, "line": line,
            "originalLine": line, "comments": {"nodes": [first]}}
    if tid is not None:
        node["id"] = tid
    return node


T1 = _node("T1", "a.py", 12, "a.py:12 reads past the end of the list", "lint-bot")
T2 = _node("T2", "b.py", 3, "b.py:3 should keep the old default", "codex-bot")
T3 = _node("T3", "c.py", 7, T3_BODY, "alice", "COLLABORATOR")


def _edit(text: str, lines: dict[int, str]) -> str:
    out = text.splitlines(keepends=True)
    for n, new in lines.items():
        out[n - 1] = new + "\n"
    return "".join(out)


class RemarkRoundPublish(unittest.TestCase):

    def setUp(self) -> None:
        self.fx = sb.StackFoldGit()
        self.fx.setUp()
        self.addCleanup(self.fx.tearDown)
        self.cfg = self.fx.cfg
        self.cfg.publisher = dataclasses.replace(self.cfg.publisher, mode="command")
        self.cfg.wave_mode = "merge"
        self.cfg.merge_wait_secs = 0
        self.cfg.max_passes = 3
        self.cfg.remark_rounds = 1
        self.cfg.review_bots = ["codex-bot", "lint-bot"]
        for name, text in {"a.py": A, "b.py": B, "c.py": C}.items():
            (self.fx.primary / name).write_text(text, encoding="utf-8")
        sb._git(self.fx.primary, "add", "--all")
        sb._git(self.fx.primary, "commit", "-q", "-m", "base files")
        sb._git(self.fx.primary, "push", "-q", "origin", "main")
        self._real_run = subprocess.run
        # The owner `gh pr list` reports for the PR's head: origin's, as publish reads it.
        self.owner = publish._fork_owner(self.fx.primary)
        # The host.
        self.threads = [T1, T2]
        self.reviews: list[dict] = []
        self.review_decision = ""
        self.pr_open = True                          # `gh pr list --state open` finds P's PR
        self.other_prs: list[int] = []               # other open PRs from P's branch, listed first
        self.calls: list[list[str]] = []             # every gh and git call, in order
        self.refused_at: int | None = None           # len(calls) when P's merge failed
        self.head_at_refusal = ""
        # The leaves.
        self.edits = {P: {"a.py": {12: "a line 12 - first fix", 2: "a line 2 - first fix"},
                          "b.py": {3: "b line 3 - first fix"}},
                      Q: {"c.py": {4: "c line 4 - Q"}}}
        self.round_edits = {"a.py": {12: "a line 12 - round fix"},
                            "b.py": {8: "b line 8 - round fix"}}
        self.responses = {"T1": {"addressed": True, "reply": "Fixed: a.py:12 stops at the end."},
                          "T2": {"addressed": False, "reply": "Kept: b.py:3 keeps the default."}}
        self.builds: list[dict] = []
        self.drafted: list[tuple[str, bool]] = []    # (bundle, in a round) per publisher leaf
        self.round_signed_at: int | None = None      # len(calls) at the round's sign-off
        self.at_round_signoff = None                 # run at the round's sign-off, if set

    # -- stubs -----------------------------------------------------------------------------

    def _sub(self, args, *a, **kw):
        """`gh` answered as the host, `git` run for real; both recorded."""
        if not (isinstance(args, list) and args[:1] in (["gh"], ["git"])):
            return self._real_run(args, *a, **kw)
        self.calls.append([str(x) for x in args])
        if args[0] == "git":
            return self._real_run(args, *a, **kw)
        ok = lambda out="": subprocess.CompletedProcess(args, 0, out, "")   # noqa: E731
        if args[1:3] == ["api", "graphql"]:
            return ok(json.dumps({"data": {"resource": {"reviewThreads": {
                "pageInfo": {"hasNextPage": False, "endCursor": None},
                "nodes": self.threads}}}}))
        if args[1] == "issue":                       # the tracker: every issue is open
            if args[2] == "view":
                fields = str(args[args.index("--json") + 1]) if "--json" in args else ""
                return ok(json.dumps({"comments": []} if fields == "comments" else
                                     {"state": "OPEN", "stateReason": "", "closedAt": ""}))
            return ok()
        if args[1:3] == ["pr", "list"]:
            head = str(args[args.index("--head") + 1])
            iid = head.rsplit("/", 1)[-1]
            others = self.other_prs if head == BRANCH else []
            numbers = [*others, *([int(iid)] if self.pr_open else [])]
            return ok(json.dumps([{"url": f"https://example.test/pr/{n}", "number": n,
                                   "headRefName": head,
                                   "headRepositoryOwner": {"login": self.owner}}
                                  for n in numbers]))
        verb, url = args[2], str(args[3]) if len(args) > 3 else ""
        iid = url.rsplit("/", 1)[-1]
        if verb == "view":
            branch = f"fix/{iid}"
            head = self.fx._tip(branch) if self.fx._has(branch) else ""
            return ok(json.dumps({
                "state": "OPEN", "headRefOid": head, "baseRefName": "main",
                "mergeStateStatus": "BLOCKED", "reviewDecision": self.review_decision,
                "latestReviews": self.reviews}))
        if verb == "checks":
            return ok(json.dumps([{"name": "ci", "bucket": "pass"}]))
        if verb == "merge":
            if iid == P and self.refused_at is None:
                self.refused_at = len(self.calls)
                self.head_at_refusal = self.fx._tip(BRANCH)
            return subprocess.CompletedProcess(args, 1, "", MERGE_ERROR)
        if verb == "update-branch":                  # GitHub merges the base into the PR
            self.fx._update_branch(iid)
        return ok()

    def _build(self, d: Path, cfg) -> None:
        """Do: edit the real worktree (the first cycle on the base, the round on the PR's
        head) and write its diff; the round also writes the responses."""
        iid = d.name.removeprefix("issue_")
        in_round = (d / ROUND).exists()
        wt = worktree.ensure(d, cfg)
        self.builds.append({"bundle": d.name, "round": in_round, "wt": str(wt),
                            "head": sb._git(wt, "rev-parse", "HEAD").strip()})
        for name, lines in (self.round_edits if in_round else self.edits[iid]).items():
            (wt / name).write_text(_edit((wt / name).read_text(encoding="utf-8"), lines),
                                   encoding="utf-8")
        (d / "patch.diff").write_text(sb._git(wt, "diff", "HEAD"), encoding="utf-8")
        (d / "build-notes.md").write_text("test builder\n", encoding="utf-8")
        if in_round:
            (d / RESPONSES).write_text(json.dumps(self.responses), encoding="utf-8")

    def _signoff(self, cfg, bundles: list[Path]) -> None:
        """The sign-off session: accept, every §6 box ticked as the stub does. At the
        round's sign-off the case's hook runs (someone else acting on the PR, say)."""
        for d in bundles:
            if (d / ROUND).exists():
                self.round_signed_at = len(self.calls)
                if self.at_round_signoff:
                    self.at_round_signoff(d)
            summary = d / "SUMMARY.md"
            summary.write_text(summary.read_text(encoding="utf-8").replace("- [ ]", "- [x]"),
                               encoding="utf-8")
            (d / leaves.SIGNOFF_DECISION).write_text("accept\n", encoding="utf-8")

    def _publisher(self, d: Path, cfg) -> None:
        """The publisher leaf: the contribution texts, the round's told apart by subject."""
        iid = d.name.removeprefix("issue_")
        in_round = (d / ROUND).exists()
        self.drafted.append((d.name, in_round))
        subject = ROUND_SUBJECT if in_round else FIRST_SUBJECT
        (d / publish.COMMIT_MSG).write_text(f"{subject}\n\nFixes #{iid}\n", encoding="utf-8")
        (d / publish.PR_BODY).write_text(f"**User impact:** {subject}.\n\nFixes #{iid}\n",
                                         encoding="utf-8")

    def _first_publish(self, cfg, d: Path, **_kw) -> bool:
        """What the first attempt's publish does: cut `fix/<id>` from the base, apply the
        patch, commit it with the drafted message, push the new branch (a plain push), and
        record the PR."""
        iid = d.name.removeprefix("issue_")
        primary = self.fx.primary
        sb._git(primary, "fetch", "-q", "origin")
        sb._git(primary, "checkout", "-q", "-B", f"fix/{iid}", "origin/main")
        sb._git(primary, "apply", str((d / "patch.diff").resolve()))
        sb._git(primary, "add", "--all")
        sb._git(primary, "commit", "-q", "-s", "-F", str((d / publish.COMMIT_MSG).resolve()))
        sb._git(primary, "push", "-q", "origin", f"fix/{iid}")
        sb._git(primary, "checkout", "-q", "main")
        (d / "publish.json").write_text(json.dumps({
            "mode": "new-pr", "branch": f"fix/{iid}", "base": "main", "repo": "org/repo",
            "pr_url": f"https://example.test/pr/{iid}", "by": "T", "date": TODAY},
            indent=2) + "\n", encoding="utf-8")
        return True

    # -- running -----------------------------------------------------------------------------

    def _scenario(self) -> Path:
        """P (wave 0) and Q, which depends on it (wave 1), driven by one merge-mode run.
        P's PR is blocked by T1 and T2 unless a case changes the host."""
        d = self.cfg.bundle(P)
        sb._brief(d)
        sb._brief(self.cfg.bundle(Q), extra=f"- **Depends on:** {P}\n")
        err = io.StringIO()
        self.holds: dict[str, str] = {}
        try:
            with ExitStack() as stack:
                for owner, name, new in (
                        (subprocess, "run", self._sub), (leaves, "do_build", self._build),
                        (leaves, "run_review", leaves._stub_review),
                        (leaves, "run_signoff_batch", self._signoff),
                        (leaves, "run_publish", self._publisher),
                        (flow, "_publish_bundle", self._first_publish),
                        (merge, "_sleep", lambda _s: None)):
                    stack.enter_context(mock.patch.object(owner, name, new))
                stack.enter_context(redirect_stdout(io.StringIO()))
                stack.enter_context(redirect_stderr(err))
                self.results = flow.flow_ids(self.cfg, [P, Q], do_publish=True, do_act=False,
                                             by="T", today=TODAY, holds=self.holds)
        finally:
            self.err = err.getvalue()      # read by a case whose run raises, too
        self.rc = cli._results_rc(self.results, holds=self.holds)
        self.assertNotIn("Traceback", self.err)
        return d

    def _cli(self, *argv: str) -> tuple[int, str, list[list[str]]]:
        """``pdca <argv>`` on this instance: its exit code, its output, its gh/git calls."""
        mark = len(self.calls)
        out = io.StringIO()
        with mock.patch.object(cli.Config, "load", return_value=self.cfg), \
                mock.patch.object(subprocess, "run", self._sub), \
                mock.patch.object(leaves, "run_publish", self._publisher), \
                redirect_stdout(out), redirect_stderr(out):
            rc = cli.main(list(argv))
        return rc, out.getvalue(), self.calls[mark:]

    # -- reading -----------------------------------------------------------------------------

    def _record(self, d: Path) -> dict:
        return json.loads((d / ROUND).read_text(encoding="utf-8"))

    def _publish_record(self, d: Path) -> dict:
        return json.loads((d / "publish.json").read_text(encoding="utf-8"))

    @staticmethod
    def _pushes(calls: list[list[str]]) -> list[list[str]]:
        """The `git push` calls (`git stash push` is none)."""
        return [c for c in calls if c[:1] == ["git"] and "push" in c and "stash" not in c]

    def _round_builds(self) -> list[dict]:
        return [b for b in self.builds if b["round"]]

    def _tree(self, base: str, *patches: Path) -> str:
        """The tree of ``base`` with ``patches`` applied in order, made in the scratch clone."""
        h = self.fx.human
        sb._git(h, "fetch", "-q", "origin")
        sb._git(h, "checkout", "-q", "-f", "--detach", base)
        try:
            for p in patches:
                sb._git(h, "apply", str(p.resolve()))
            sb._git(h, "add", "--all")
            return sb._git(h, "write-tree").strip()
        finally:
            sb._git(h, "reset", "-q", "--hard")

    def _opened(self, d: Path) -> str:
        """The round opened on P's PR head and was accepted; its ``pinned_head``."""
        self.assertTrue((d / ROUND).is_file(), self.err)
        self.assertTrue((d / "iteration-v1").is_dir(), self.err)
        self.assertEqual(len(self._round_builds()), 1, self.err)
        self.assertEqual(state.state(d), state.COMPLETE, self.err)
        pinned = self._record(d)["pinned_head"]
        self.assertEqual(pinned, self.head_at_refusal)
        self.assertEqual(self._round_builds()[0]["head"], pinned)
        return pinned

    def _pushed(self, d: Path, pinned: str) -> str:
        """Exactly one new commit on the PR's branch, on ``pinned``, recorded in both
        records; its sha."""
        tip = self.fx._tip(BRANCH)
        self.assertEqual(sb._git(self.fx.origin, "rev-list", f"{pinned}..{tip}").split(), [tip])
        self.assertEqual(sb._git(self.fx.origin, "rev-parse", f"{tip}^").strip(), pinned)
        self.assertEqual(self._record(d).get("pushed"), {"1": tip})
        self.assertEqual(self._publish_record(d).get("round_commits"), [tip])
        return tip

    def _nothing_recorded(self, d: Path, pinned: str) -> None:
        """The round is accepted, its commit on no PR, and nothing says otherwise."""
        self.assertEqual(state.state(d), state.COMPLETE, self.err)
        self.assertNotIn("pushed", self._record(d))
        self.assertNotIn("round_commits", self._publish_record(d))
        self.assertIn(f"`pdca publish {P}` pushes it", remark_round.line(d))

    def _stop(self, step: str) -> str:
        """The round publish's one stop line, naming ``step`` and the retry."""
        lines = [x for x in self.err.splitlines()
                 if x.startswith(f"publish: issue_{P} — remark round 1") and "failed" in x]
        self.assertEqual(len(lines), 1, self.err)
        self.assertIn(step, lines[0])
        self.assertIn(f"`pdca publish {P}`", lines[0])
        self.assertIn("nothing was pushed or recorded", lines[0])
        self.assertNotEqual(self.rc, 0)
        return lines[0]

    def _held_for_the_human(self, d: Path, *parts: str) -> str:
        """No round: P left as #838 leaves it, nothing archived, written or fetched for a
        round, nothing built or pushed after P's refused merge, Q not built; one line naming
        ``parts`` as the human's. Returns that line."""
        self.assertIsNotNone(self.refused_at, self.err)
        self.assertFalse((d / ROUND).exists(), self.err)
        self.assertFalse((d / "iteration-v1").exists(), self.err)
        self.assertTrue((d / REMARKS).is_file(), self.err)
        self.assertEqual(state.state(d), state.COMPLETE, self.err)
        self.assertEqual(self._round_builds(), [])
        self.assertEqual([b["bundle"] for b in self.builds], [f"issue_{P}"])
        self.assertEqual(self.results.get(Q), state.PLANNED, self.err)
        after = self.calls[self.refused_at:]
        self.assertEqual(self._pushes(after), [])
        self.assertEqual([c for c in after if c[:1] == ["git"] and "fetch" in c
                          and any(BRANCH in a for a in c)], [])
        line = [x for x in self.err.splitlines() if "remark round not opened" in x]
        self.assertEqual(len(line), 1, self.err)
        for part in (PR, "[driver].review_bots", "the human's", *parts):
            self.assertIn(part, line[0])
        self.assertIn("did not merge; STOPPING", self.err)
        self.assertNotEqual(self.rc, 0)
        return line[0]

    # -- the criterion ------------------------------------------------------------------------

    def test_an_accepted_review_bot_round_is_pushed_to_its_pr_as_one_commit(self):
        d = self._scenario()
        pinned = self._opened(d)
        rec = self._record(d)
        self.assertEqual({t: e["status"] for t, e in rec["threads"].items()},
                         {"T1": "open", "T2": "open"})

        # (1) one new commit on the PR's branch, on pinned_head, by a plain push; no PR
        # created, edited or readied for it; its message is the round's, freshly drafted;
        # its tree is the base, the accepted attempt and the round's delta.
        tip = self._pushed(d, pinned)
        pushes = self._pushes(self.calls)
        self.assertTrue(pushes)
        self.assertEqual([c for c in pushes if any(a.startswith(("--force", "+")) or a == "-f"
                                                    for a in c)], [], pushes)
        self.assertIsNotNone(self.round_signed_at, self.err)
        after = self.calls[self.round_signed_at:]
        self.assertEqual(len(self._pushes(after)), 1, after)
        self.assertEqual([c for c in after if c[:2] == ["gh", "pr"]
                          and c[2] in ("create", "edit", "ready", "merge")], [])
        self.assertEqual([c for c in self.calls if c[:3] in (["gh", "pr", "create"],
                                                             ["gh", "pr", "edit"])], [])
        drafted = (d / publish.COMMIT_MSG).read_text(encoding="utf-8")
        self.assertTrue(drafted.startswith(ROUND_SUBJECT), drafted)
        self.assertEqual(self.drafted, [(f"issue_{P}", False), (f"issue_{P}", True)])
        message = sb._git(self.fx.origin, "log", "-1", "--format=%B", tip)
        self.assertTrue(message.startswith(drafted.strip()), message)
        self.assertIn("Signed-off-by:", message)
        first = (d / "iteration-v1" / publish.COMMIT_MSG).read_text(encoding="utf-8")
        self.assertTrue(first.startswith(FIRST_SUBJECT), first)
        self.assertEqual(sb._git(self.fx.origin, "rev-parse", f"{tip}^{{tree}}").strip(),
                         self._tree("origin/main", d / "iteration-v1" / "patch.diff",
                                    d / "patch.diff"))

        # (2) publish.json keeps its keys and gains the commit; its merge marker now names
        # the round's patch; the round record says pushed, its threads still open for the
        # replies a later stage posts, and the round's line names the commit.
        pub = self._publish_record(d)
        self.assertEqual((pub["mode"], pub["pr_url"], pub["branch"], pub["base"], pub["repo"]),
                         ("new-pr", PR, BRANCH, "main", "org/repo"))
        self.assertIs(pub.get("merge_eligible"), True)
        self.assertTrue(merged.marked_for_this_patch(d, pub))
        rec = self._record(d)
        self.assertEqual(rec.get("pushed"), {"1": tip})
        self.assertEqual({t: e["status"] for t, e in rec["threads"].items()},
                         {"T1": "open", "T2": "open"})
        (d / RESPONSES).unlink()
        problems = remark_round.reply_problems(d)
        for tid in ("T1", "T2"):
            self.assertEqual(len([p for p in problems if f"thread {tid} " in p]), 1, problems)
        self.assertIn(tip, remark_round.line(d))

        # (3) the run stops non-zero on a line naming the commit and the PR; Q is not built;
        # nothing is merged or resolved.
        self.assertNotEqual(self.rc, 0)
        stop = [x for x in self.err.splitlines() if "STOPPING" in x and tip in x and PR in x]
        self.assertEqual(len(stop), 1, self.err)
        self.assertNotIn("Ignored", stop[0])
        self.assertEqual(self.results[Q], state.PLANNED)
        self.assertEqual([b for b in self.builds if b["bundle"] == f"issue_{Q}"], [])
        self.assertEqual([c for c in self.calls if c[:3] == ["gh", "api", "graphql"]
                          and any("mutation" in a for a in c)], [])
        self.assertEqual([i for i, c in enumerate(self.calls) if c[:3] == ["gh", "pr", "merge"]],
                         [self.refused_at - 1])         # P's refused merge, before the round

    # -- (a), (b): any thread that is not a review bot's leaves the PR to the human ----------

    def test_a_a_person_thread_beside_the_bots_leaves_the_pr_to_the_human(self):
        self.threads = [T1, T2, T3]
        d = self._scenario()
        line = self._held_for_the_human(d, "T3 c.py:7 by alice")
        self.assertNotIn("T1", line)
        self.assertNotIn("T2", line)
        self.assertNotIn(T3_BODY, (d / "brief.md").read_text(encoding="utf-8"))

    def test_b_a_person_thread_alone_leaves_the_pr_to_the_human(self):
        self.threads = [T3]
        d = self._scenario()
        self._held_for_the_human(d, "T3 c.py:7 by alice")
        self.assertNotIn(T3_BODY, (d / "brief.md").read_text(encoding="utf-8"))

    def test_b_a_deleted_account_thread_is_no_bot_thread(self):
        self.threads = [_node("T4", "a.py", 5, "left by an account since deleted", None)]
        d = self._scenario()
        self._held_for_the_human(d, "T4 a.py:5 by ?")

    def test_b_an_unlisted_bot_suffixed_app_is_no_review_bot(self):
        # A `[bot]` suffix or an association of NONE says nothing: only the list counts.
        self.threads = [_node("T5", "b.py", 4, "an app nobody listed", "some-app[bot]")]
        d = self._scenario()
        self._held_for_the_human(d, "T5 b.py:4 by some-app[bot]")

    # -- (c), (d): who the setting names ------------------------------------------------------

    def test_c_a_listed_login_matches_whatever_its_case_and_bot_suffix(self):
        self.cfg.review_bots = ["Codex-Bot[bot]"]
        self.threads = [T2]
        d = self._scenario()
        pinned = self._opened(d)
        self.assertEqual(list(self._record(d)["threads"]), ["T2"])
        self._pushed(d, pinned)

    def test_c_a_thread_author_with_a_bot_suffix_matches_a_listed_bare_login(self):
        self.cfg.review_bots = ["lint-bot"]
        self.threads = [_node("T1", "a.py", 12, "a.py:12 reads past the end of the list",
                              "Lint-Bot[bot]")]
        d = self._scenario()
        pinned = self._opened(d)
        self._pushed(d, pinned)

    def _review_bots_read_from(self, raw: str | None) -> tuple[object, list[str]]:
        """``[driver].review_bots = <raw>`` (absent: None) loaded from a pdca.toml: the value
        read and the `config:` warnings naming it."""
        root = self.fx.tmp / "cfg"
        root.mkdir()
        (root / "pdca.toml").write_text(
            "[driver]\n" + ("" if raw is None else f"review_bots = {raw}\n"), encoding="utf-8")
        err = io.StringIO()
        with redirect_stderr(err):
            loaded = config.Config.load(root)
        warned = [x for x in err.getvalue().splitlines()
                  if x.startswith("config:") and "review_bots" in x]
        return getattr(loaded, "review_bots", None), warned

    def _no_bot_named(self, raw: str | None, malformed: object = None) -> None:
        """``[driver].review_bots = <raw>`` names no review bot: it reads as empty, with one
        warning naming the value TOML gives (``malformed``) when that is no list of logins,
        and T1 and T2 are the human's."""
        value, warned = self._review_bots_read_from(raw)
        if malformed is None:
            self.assertEqual(warned, [])
        else:
            self.assertEqual(len(warned), 1, warned)
            self.assertIn(repr(malformed), warned[0])
        self.assertEqual(value, ())
        self.cfg.review_bots = value
        d = self._scenario()
        self._held_for_the_human(d, "T1 a.py:12 by lint-bot", "T2 b.py:3 by codex-bot")

    def test_d_review_bots_unset_names_no_bot(self):
        self._no_bot_named(None)

    def test_d_review_bots_empty_names_no_bot(self):
        self._no_bot_named("[]")

    def test_d_review_bots_as_a_string_warns_and_names_no_bot(self):
        self._no_bot_named('"codex-bot"', "codex-bot")

    def test_d_review_bots_with_a_non_string_entry_warns_and_names_no_bot(self):
        self._no_bot_named('["codex-bot", 3]', ["codex-bot", 3])

    def test_d_review_bots_with_an_entry_empty_once_compared_warns_and_names_no_bot(self):
        # `[bot]` compares as "", which would match a deleted account's empty login.
        self._no_bot_named('["codex-bot", "[bot]"]', ["codex-bot", "[bot]"])

    # -- (e), (l), (m): a step that fails records nothing ------------------------------------

    def _move_the_branch(self, _d: Path) -> None:
        """Someone pushes a commit onto P's PR branch, past pinned_head."""
        self.moved = self.fx._push_from_human({"z.txt": "someone else's commit\n"},
                                              to=BRANCH, off=f"origin/{BRANCH}")

    def test_e_a_branch_moved_past_pinned_head_rejects_the_push_and_records_nothing(self):
        self.at_round_signoff = self._move_the_branch
        d = self._scenario()
        pinned = self._opened(d)
        stop = self._stop("the push")
        self.assertIn("rejected", stop)                  # git's own refusal
        self.assertEqual(self.fx._tip(BRANCH), self.moved)
        self.assertEqual(sb._git(self.fx.origin, "rev-parse", f"{self.moved}^").strip(), pinned)
        self._nothing_recorded(d, pinned)
        pushes = self._pushes(self.calls[self.round_signed_at:])
        self.assertEqual([c for c in pushes if any(a.startswith(("--force", "+")) or a == "-f"
                                                    for a in c)], [], pushes)

    def _checkout(self) -> tuple[str, str, str, str, str]:
        """The target checkout publish uses: its branch, what `git status` lists, what is
        staged, and the two files the test edits in it."""
        p = self.fx.primary
        return (sb._git(p, "symbolic-ref", "--short", "HEAD").strip(),
                sb._git(p, "status", "--porcelain", "--untracked-files=all"),
                sb._git(p, "diff", "--cached", "--name-only"),
                (p / "note.txt").read_text(encoding="utf-8"),
                (p / "c.py").read_text(encoding="utf-8"))

    def _refuse_commits(self, _d: Path) -> None:
        """A pre-commit hook in the target checkout refuses every commit, and the checkout
        holds edits of its own, as Do/Check leave it: a tracked file changed, a note."""
        hooks = self.fx.tmp / "hooks"
        hooks.mkdir()
        hook = hooks / "pre-commit"
        hook.write_text("#!/bin/sh\necho 'stub hook: commits are closed' >&2\nexit 1\n",
                        encoding="utf-8")
        hook.chmod(0o755)
        sb._git(self.fx.primary, "config", "core.hooksPath", str(hooks))
        (self.fx.primary / "c.py").write_text(C + "c line 11 - a local edit\n", encoding="utf-8")
        (self.fx.primary / "note.txt").write_text("a local note\n", encoding="utf-8")
        self.found = self._checkout()

    def test_e_a_refused_commit_leaves_the_target_checkout_as_it_was_found(self):
        self.at_round_signoff = self._refuse_commits
        d = self._scenario()
        pinned = self._opened(d)
        self.assertIn("stub hook: commits are closed", self._stop("the commit"))
        # Back on the branch it was on, with its own edits, none of the round's staged.
        self.assertEqual(self.found[0], "main")
        self.assertEqual(self._checkout(), self.found)
        self.assertEqual(self.fx._tip(BRANCH), pinned)
        self.assertEqual(self._pushes(self.calls[self.round_signed_at:]), [])
        self._nothing_recorded(d, pinned)
        # With the hook gone, the retry the line names pushes the commit, and the checkout
        # is again as it was found.
        sb._git(self.fx.primary, "config", "--unset", "core.hooksPath")
        rc, said, calls = self._cli("publish", P)
        self.assertEqual(rc, 0, said)
        self.assertEqual(len(self._pushes(calls)), 1, said)
        self._pushed(d, pinned)
        self.assertEqual(self._checkout(), self.found)

    def _mid_merge(self, _d: Path) -> None:
        """The target checkout stopped mid-merge on a conflict (an unmerged index, which `git
        stash push` refuses), with a note, and someone's own stash entry on top."""
        p = self.fx.primary
        (p / "c.py").write_text(_edit(C, {9: "c line 9 - stashed by someone"}), encoding="utf-8")
        sb._git(p, "stash", "push", "-q", "-m", "someone's")
        self.theirs = sb._git(p, "rev-parse", "refs/stash").strip()
        for branch, text in (("side", "c line 1 - side"), ("main", "c line 1 - main")):
            sb._git(p, "checkout", "-q", *(["-b"] if branch == "side" else []), branch)
            (p / "c.py").write_text(_edit(C, {1: text}), encoding="utf-8")
            sb._git(p, "commit", "-q", "-am", branch)
        self.assertNotEqual(sb._run(p, "merge", "side").returncode, 0)
        (p / "note.txt").write_text("a local note\n", encoding="utf-8")
        self.found = self._checkout()
        self.set_up_at = len(self.calls)

    def test_e_a_stash_that_fails_runs_no_step_and_pops_no_one_elses_entry(self):
        self.at_round_signoff = self._mid_merge
        d = self._scenario()
        pinned = self._opened(d)
        self._stop("stashing the target checkout")
        self.assertIn("UU c.py", self.found[1])
        self.assertEqual(self._checkout(), self.found)
        self.assertEqual(sb._git(self.fx.primary, "rev-parse", "refs/stash").strip(), self.theirs)
        after = self.calls[self.set_up_at:]
        self.assertEqual([c for c in after if c[:1] == ["git"] and (
            "-B" in c or "apply" in c or "commit" in c or "pop" in c)], [])
        self.assertEqual(self._pushes(after), [])
        self._nothing_recorded(d, pinned)

    def test_e_a_deleted_branch_fails_the_fetch_and_is_not_recreated(self):
        self.at_round_signoff = lambda _d: self.fx._delete(BRANCH)
        d = self._scenario()
        pinned = self._opened(d)
        stop = self._stop("the fetch")
        self.assertIn("remote ref", stop)                # git's own message
        self.assertFalse(self.fx._has(BRANCH))
        self.assertEqual(self._pushes(self.calls[self.round_signed_at:]), [])
        self._nothing_recorded(d, pinned)

    def _texts_untouched(self, d: Path) -> None:
        """The round's publish stopped before its texts: no publisher run for the round, and
        the first publish's texts where it left them, none moved to the round's archive."""
        self.assertEqual(self.drafted, [(f"issue_{P}", False)])
        self.assertTrue((d / publish.COMMIT_MSG).read_text(encoding="utf-8")
                        .startswith(FIRST_SUBJECT))
        self.assertFalse((d / "iteration-v1" / publish.COMMIT_MSG).exists())
        self.assertFalse((d / "iteration-v1" / publish.PR_BODY).exists())

    def test_l_a_pr_no_longer_open_pushes_nothing(self):
        # P's PR closed (or merged by hand) after the round opened; its branch is still there.
        self.at_round_signoff = lambda _d: setattr(self, "pr_open", False)
        d = self._scenario()
        pinned = self._opened(d)
        self._stop("the open-PR lookup")
        self.assertEqual(self.fx._tip(BRANCH), pinned)
        self.assertEqual(self._pushes(self.calls[self.round_signed_at:]), [])
        self._nothing_recorded(d, pinned)
        self._texts_untouched(d)          # the PR is looked up first

    def test_l_another_pr_open_from_the_branch_does_not_take_the_round_commit(self):
        # P's PR closed after the round opened, and someone opened PR 99 from its branch:
        # `gh pr list --head fix/50 --state open` lists PR 99 alone, which is not the round's.
        def replaced(_d: Path) -> None:
            self.pr_open, self.other_prs = False, [99]

        self.at_round_signoff = replaced
        d = self._scenario()
        pinned = self._opened(d)
        self.assertIn(PR, self._stop("the open-PR lookup"))
        self.assertEqual(self.fx._tip(BRANCH), pinned)
        self.assertEqual(self._pushes(self.calls[self.round_signed_at:]), [])
        self._nothing_recorded(d, pinned)
        self._texts_untouched(d)

    def test_l_the_rounds_pr_open_beside_another_from_the_branch_takes_the_commit(self):
        # PR 99 is open from P's branch too, and listed first: P's own PR is still open.
        self.at_round_signoff = lambda _d: setattr(self, "other_prs", [99])
        d = self._scenario()
        self._pushed(d, self._opened(d))

    def _declare_host_ci(self) -> Path:
        script, log = self.fx.tmp / "host_ci.py", self.fx.tmp / "host-ci.jsonl"
        script.write_text(HOST_CI, encoding="utf-8")
        cmd = " ".join(shlex.quote(str(x)) for x in (sys.executable, script, log))
        self.cfg.host_ci_checks = config._normalize_host_ci(
            [{"id": "host-ci-tree", "tier": "T2", "cmd": cmd}])
        return log

    def _publish_time_tree(self, log: Path) -> str:
        """The tree the last host-CI run saw: the publish's, in its own tree (not Do's)."""
        runs = [json.loads(x) for x in log.read_text(encoding="utf-8").splitlines()]
        self.assertGreaterEqual(len(runs), 3, runs)     # P's two Checks, then the publish
        self.assertNotEqual(Path(runs[-1]["cwd"]), Path(self._round_builds()[0]["wt"]))
        return runs[-1]["tree"]

    def test_m_host_ci_certifies_pinned_head_and_the_delta_even_with_the_branch_moved(self):
        log = self._declare_host_ci()
        self.at_round_signoff = self._move_the_branch
        d = self._scenario()
        pinned = self._opened(d)
        self.assertEqual(self._publish_time_tree(log), self._tree(pinned, d / "patch.diff"))
        # The commit built for the push is on pinned_head; nothing built on the moved tip.
        self.assertEqual(sb._git(self.fx.primary, "rev-parse", f"{BRANCH}^").strip(), pinned)
        parents = [ln.split()[1:] for ln in
                   sb._git(self.fx.primary, "rev-list", "--all", "--parents").splitlines()]
        self.assertEqual([p for p in parents if self.moved in p], [])
        stop = self._stop("the push")
        self.assertIn("rejected", stop)
        self.assertEqual(self.fx._tip(BRANCH), self.moved)
        self._nothing_recorded(d, pinned)

    def test_m_a_failing_host_ci_row_pushes_nothing(self):
        # Declared at the round's sign-off, so only the round's publish runs it.
        fails = " ".join(shlex.quote(x) for x in (sys.executable, "-c", "raise SystemExit(1)"))
        self.at_round_signoff = lambda _d: setattr(
            self.cfg, "host_ci_checks", config._normalize_host_ci([{"cmd": fails}]))
        d = self._scenario()
        pinned = self._opened(d)
        self._stop(f"host CI at pinned_head {pinned}")
        self.assertEqual(self.fx._tip(BRANCH), pinned)
        self.assertEqual(self._pushes(self.calls[self.round_signed_at:]), [])
        self._nothing_recorded(d, pinned)

    def test_m_host_ci_certifies_the_tree_the_push_publishes(self):
        log = self._declare_host_ci()
        d = self._scenario()
        tip = self._pushed(d, self._opened(d))
        self.assertEqual(self._publish_time_tree(log),
                         sb._git(self.fx.origin, "rev-parse", f"{tip}^{{tree}}").strip())

    # -- (f), (g), (h), (i): no change, a refused push retried, no marker, the dry run -------

    def test_f_an_empty_delta_pushes_nothing_and_records_no_change(self):
        self.round_edits = {}
        self.responses = {"T1": {"addressed": False, "reply": "Kept: the loop stops at 20."},
                          "T2": {"addressed": False, "reply": "Kept: the default stays."}}
        d = self._scenario()
        pinned = self._opened(d)
        self.assertEqual((d / "patch.diff").read_text(encoding="utf-8"), "")
        self.assertEqual(self.fx._tip(BRANCH), pinned)
        after = self.calls[self.round_signed_at:]
        self.assertEqual(self._pushes(after), [])
        self.assertEqual([c for c in after if c[:1] == ["git"] and "commit" in c], [])
        self.assertEqual(self._record(d).get("pushed"), {"1": "no-change"})
        self.assertNotIn("round_commits", self._publish_record(d))
        self.assertIn("accepted with no code change", remark_round.line(d))
        self.assertNotEqual(self.rc, 0)
        before = (d / ROUND).read_bytes()
        rc, said, calls = self._cli("publish", P)
        self.assertEqual(rc, 0, said)
        self.assertEqual(self._pushes(calls), [], said)
        self.assertEqual((d / ROUND).read_bytes(), before)
        self.assertEqual(self.fx._tip(BRANCH), pinned)

    def _refuse_pushes(self, _d: Path) -> None:
        hook = self.fx.origin / "hooks" / "pre-receive"
        hook.write_text("#!/bin/sh\necho 'stub policy: pushes are closed' >&2\nexit 1\n",
                        encoding="utf-8")
        hook.chmod(0o755)

    def test_g_a_refused_push_is_retried_by_pdca_publish_and_done_once(self):
        self.at_round_signoff = self._refuse_pushes
        d = self._scenario()
        pinned = self._opened(d)
        stop = self._stop("the push")
        self.assertIn("pre-receive hook declined", stop)
        self.assertEqual(self.fx._tip(BRANCH), pinned)
        self._nothing_recorded(d, pinned)

        # (i) the dry run, still refused: the plan only — nothing pushed, written or moved.
        kept = {name: (d / name).read_bytes()
                for name in ("publish.json", ROUND, publish.COMMIT_MSG, publish.PR_BODY)}
        rc, plan, calls = self._cli("publish", P, "--dry-run")
        self.assertEqual(rc, 0, plan)
        self.assertEqual(self._pushes(calls), [], plan)
        self.assertEqual({name: (d / name).read_bytes() for name in kept}, kept)
        self.assertEqual(self.fx._tip(BRANCH), pinned)
        lines = plan.splitlines()
        self.assertTrue([x for x in lines if "gh pr list" in x and f"--head {BRANCH}" in x
                         and "--state open" in x], plan)
        self.assertTrue([x for x in lines if "host CI" in x and pinned in x], plan)
        self.assertTrue([x for x in lines if f"checkout -B {BRANCH} {pinned}" in x], plan)
        self.assertTrue([x for x in lines if x.strip().endswith(f"push origin HEAD:{BRANCH}")],
                        plan)
        self.assertNotIn("--force", plan)
        self.assertNotIn("gh pr create", plan)

        # The hook removed, `pdca publish` pushes one commit and writes both records ...
        (self.fx.origin / "hooks" / "pre-receive").unlink()
        rc, said, calls = self._cli("publish", P)
        self.assertEqual(rc, 0, said)
        self.assertEqual(len(self._pushes(calls)), 1, said)
        tip = self._pushed(d, pinned)
        self.assertIn(tip, said)
        # ... and once more pushes nothing.
        kept = {name: (d / name).read_bytes() for name in ("publish.json", ROUND)}
        rc, said, calls = self._cli("publish", P)
        self.assertEqual(rc, 0, said)
        self.assertEqual(self._pushes(calls), [], said)
        self.assertEqual({name: (d / name).read_bytes() for name in kept}, kept)
        self.assertEqual(self.fx._tip(BRANCH), tip)

    def _publish_with_a_failing_write(self, owner, name: str) -> tuple[Path, str, str, str]:
        """The round's first push refused, then `pdca publish` pushes it while ``name`` on
        ``owner`` (the write of one record) fails: the bundle, pinned_head, the commit on
        the PR, and what publish said."""
        self.at_round_signoff = self._refuse_pushes
        d = self._scenario()
        pinned = self._opened(d)
        (self.fx.origin / "hooks" / "pre-receive").unlink()
        with mock.patch.object(owner, name, side_effect=OSError(28, "stub: no space left")):
            rc, said, calls = self._cli("publish", P)
        self.assertEqual(rc, 1, said)
        self.assertEqual(len(self._pushes(calls)), 1, said)
        tip = self.fx._tip(BRANCH)
        self.assertEqual(sb._git(self.fx.origin, "rev-parse", f"{tip}^").strip(), pinned)
        line = [x for x in said.splitlines() if "do NOT re-run" in x]
        self.assertEqual(len(line), 1, said)
        for part in (tip, "already on the PR", f"`pdca publish {P}`"):
            self.assertIn(part, line[0])
        return d, pinned, tip, line[0]

    def test_g_a_round_record_write_that_fails_after_the_push_says_not_to_publish_again(self):
        d, _pinned, _tip, line = self._publish_with_a_failing_write(remark_round, "_write")
        self.assertIn(f"writing {ROUND} failed", line)
        self.assertNotIn("pushed", self._record(d))
        self.assertNotIn("round_commits", self._publish_record(d))

    def test_g_a_publish_record_write_that_fails_after_the_push_says_not_to_publish_again(self):
        d, _pinned, tip, line = self._publish_with_a_failing_write(leaves, "_replace_record")
        self.assertIn("writing publish.json failed", line)
        self.assertEqual(self._record(d).get("pushed"), {"1": tip})       # written first
        self.assertNotIn("round_commits", self._publish_record(d))

    def test_g_the_flow_does_not_contradict_a_failed_write_after_its_push(self):
        # The flow's own round publish pushes the commit, then cannot write the round's record:
        # publish says not to run `pdca publish` again, and no line after it says to.
        real = remark_round._write

        def write(path: Path, data: dict) -> None:
            if isinstance(data, dict) and "pushed" in data:
                raise OSError(28, "stub: no space left")
            real(path, data)

        with mock.patch.object(remark_round, "_write", side_effect=write):
            d = self._scenario()
        pinned = self._opened(d)
        tip = self.fx._tip(BRANCH)
        self.assertEqual(sb._git(self.fx.origin, "rev-list", f"{pinned}..{tip}").split(), [tip])
        self.assertEqual(sb._git(self.fx.origin, "rev-parse", f"{tip}^").strip(), pinned)
        self.assertNotIn("pushed", self._record(d))
        self.assertNotIn("round_commits", self._publish_record(d))
        lines = self.err.splitlines()
        said = [i for i, x in enumerate(lines) if "do NOT re-run" in x]
        self.assertEqual(len(said), 1, self.err)
        for part in (tip, "already on the PR", f"`pdca publish {P}`"):
            self.assertIn(part, lines[said[0]])
        later = lines[said[0] + 1:]
        self.assertEqual([x for x in later if "pushes it" in x or "Retry with" in x], [],
                         self.err)
        stop = [x for x in later if f"stopped on issue_{P}'s remark round" in x
                and "STOPPING" in x]
        self.assertEqual(len(stop), 1, self.err)
        self.assertIn("the publish line above says what to do", stop[0])
        self.assertNotEqual(self.rc, 0)
        self.assertEqual(self.results[Q], state.PLANNED)

    def test_h_an_unmarked_pr_is_not_marked_by_the_round(self):
        def unmark(d: Path) -> None:
            rec = self._publish_record(d)
            rec.pop("merge_eligible", None)
            rec.pop(merged.MARKED_PATCH, None)
            (d / "publish.json").write_text(json.dumps(rec, indent=2) + "\n", encoding="utf-8")

        self.at_round_signoff = unmark
        d = self._scenario()
        self._pushed(d, self._opened(d))
        pub = self._publish_record(d)
        self.assertNotIn("merge_eligible", pub)
        self.assertNotIn(merged.MARKED_PATCH, pub)

    # -- (k): change requests, and a thread with no id ---------------------------------------

    def test_k_a_change_request_by_a_person_leaves_the_pr_to_the_human(self):
        self.reviews = [{"state": "CHANGES_REQUESTED", "author": {"login": "alice"}}]
        self.review_decision = "CHANGES_REQUESTED"
        d = self._scenario()
        line = self._held_for_the_human(d, "changes requested by alice")
        self.assertNotIn("T1", line)

    def test_k_a_change_request_naming_nobody_leaves_the_pr_to_the_human(self):
        self.review_decision = "CHANGES_REQUESTED"            # changes_requested_by: []
        d = self._scenario()
        remarks = json.loads((d / REMARKS).read_text(encoding="utf-8"))
        self.assertEqual(remarks["changes_requested_by"], [])
        self._held_for_the_human(d, "changes requested by ?")

    def test_k_a_change_request_by_a_listed_bot_opens_the_round(self):
        self.reviews = [{"state": "CHANGES_REQUESTED", "author": {"login": "codex-bot"}}]
        self.review_decision = "CHANGES_REQUESTED"
        d = self._scenario()
        self._pushed(d, self._opened(d))

    def test_k_a_thread_with_no_id_leaves_the_pr_to_the_human(self):
        self.threads = [T1, T2, _node(None, "a.py", 5, "a thread with no id", "lint-bot")]
        d = self._scenario()
        line = self._held_for_the_human(d, "? a.py:5 by lint-bot")
        self.assertNotIn("T1", line)


if __name__ == "__main__":
    unittest.main()
