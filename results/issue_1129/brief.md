# Brief — issue 1129 / do-accepts-another-worktree-readded

> The Plan artifact (docs 02 §PLAN). Do reads ONLY this file.
> Keep the `- **Label:** value` shape: the driver parses it. Paths are in
> eduralph/pdca-harness, read at `origin/main` @ `02a45db`.

- **Slug:** do-accepts-another-worktree-readded
- **Defect:** Do refuses a finished build, and throws it away, when someone else's ordinary git ran meanwhile. At launch Do records every `<common>/worktrees/` entry, and `worktrees/` itself, by device and inode (`_scan_git`, `template/src/pdca_harness/do_safety.py:1589`, recorded at `:1656-1665`). Once the builder stops, `_moved` (`:1692`) takes any other inode for a swapped directory, so copy-in is refused before the entry is read. `git worktree remove` followed by `git worktree add` of the same name gives an entry a new inode, and removing the last worktree deletes `worktrees/`, which the next `add` makes again. Both are what a person, a second `pdca` process or a gate's overflow tree does (`worktree.py:1353`, `:1419`). `docs/04-do.md:457-459` promises that such git "is neither undone nor refused"; `:501-503` says the opposite.
- **Success criterion:** In `template/tests/test_builder_sandbox.py`, through `driver.advance` from PLANNED with the faked builder:
  - (a) with a lane, another worktree is removed and added again under the same name while the builder runs: Do reaches BUILT, no line names that entry, and nothing is written into it;
  - (b) with no lane (`cfg.worktree = False`), the only other worktree is removed, so `worktrees/` goes, and one is added again: the same;
  - (c) another worktree's git dir, or with no lane `worktrees/`, is replaced by a real directory whose entry does not read as git's (its `commondir` names another repository): copy-in is refused, the refusal names the file or its directory, and nothing is written into the replacement;
  - (d) each directory the driver's own git goes through is still refused when replaced, even by a copy holding the same bytes: the common dir, the lane worktree, the lane's git dir, `worktrees/` while a lane is in it, and, when the target checkout is itself a linked worktree, the target's own git dir (with a lane and without one) and the `worktrees/` holding it (no lane; the refusal names `worktrees/`).

  (a) and (b) fail on the unpatched tree. (c) and (d) guard against loosening too far.
- **Falsifiability:** Reproduced at Plan on `02a45db` with this suite's own fixture and real git: (a) and (b) are both refused, with the "no longer the directory that stood there" line. **The red depends on the inode really changing.** When the filesystem hands the freed inode back, the same sequence is accepted today. So the fixture must keep the old directory open across the remove and the add: `os.open(<entry or worktrees/>, os.O_RDONLY)` before `git worktree remove`, closed after `git worktree add`. An open directory's inode cannot be handed out again. Measured at Plan on ext4: 20 of 20 remove-then-add rounds gave the old identity back with nothing open, 0 of 20 with both directories open. Assert as well that the identity differs, so a fixture that lost the fault fails, never skips. The C4 gate reverts `do_safety.py`, keeps the test and runs `tests.test_builder_sandbox` from `template/`; it needs only git.
- **Invariant to restore:** What another worktree's owner may do with git while a builder runs never refuses that Do, and the driver never writes into, or runs git through, a directory that is not the one it recorded at launch. Identity decides where the driver may write or run git; content decides whether anything else is git's. Source (internal): #1029's contract (`docs/04-do.md:457-459`) and #1089's (`:490-491`, "Nothing is put back, removed or run through a directory that no longer stands as it did").
- **Repo + branch target:** eduralph/pdca-harness @ main
- **Conflicts with:** 1287
- **Ordering note:** 1287 edits `docs/04-do.md` too, and may touch `do_safety.py`. 982 shares no file with this one. Wave plan at Plan: 1129, then 1287, then 982. No backport: P2, and no instance is known to have hit it.
- **Surfaces:** data
- **Difficulty:** medium
- **Scope:** Another worktree's git dir, or a `worktrees/` that holds neither a lane's entry nor the target's own git dir, that is a different REAL directory after the build than at launch is judged by what it holds, by the rule a git dir made since launch already meets (`_git_redirects`, `do_safety.py:1778`), and is never written into. "Another worktree's" means neither the lane's nor the target's. Nothing recorded at launch says today which entry is the target's (`_GitLinks`, `:1574`), so recording that is in scope. Update the docstrings that state the old rule (`_moved`, `_git_redirects`, `_GitLinks.dirs`) and both passages of `docs/04-do.md` (`:457-459`, `:490-510`) so they agree. / out of scope: the lane's, the common dir's and the target's own identity rule; the hold before Do; which files of an entry are checked; the links rule; `leaves.py`'s HEAD check, which asks only about the lane, its git dir and the common dir (`:5402-5408`); unifying the audits (#1130); splitting `do_safety.py` (#1221).
- **Cases:** *An entry or `worktrees/` that was there at launch, once the builder stopped:*
  - the same directory → as today, put-backs included.
  - gone → left to git, as today.
  - a link, or anything else that is no directory → as today: removed or named, never followed.
  - another real directory, reading as `git worktree add` leaves one (`commondir` exactly `../..`; `gitdir` naming a tree that names it back, or one not there yet) → accepted: (a), (b).
  - the same, caught part-way through the `add` (no `commondir` or `gitdir` yet) → accepted, as for a new entry. What the OLD entry read as at launch must not count against it: a missing `gitdir` there is not "deleted from a worktree still there".
  - its `config.worktree` → judged as a new entry's: none, or git's copy of one read at launch. One recorded as unreadable or oversized at launch gets no pass for having been so.
  - another real directory, not reading as git's → named, copy-in refused, nothing written into it, not even the `../..` a new entry would get: (c).
  - an entry, or `worktrees/`, whose identity could not be read at launch (recorded as `None`: git removed it between the listing and the `lstat`), or an entry that was no directory then, and is a real directory now → judged by what it holds, like a replaced one. Nothing read there at launch counts for or against it.
  - another real directory whose `gitdir` names an existing tree that does not name it back → refused and named, nothing written, as for a new entry today (`_gitdir_change` gives `"name"`). An `add` passes through this state only while it writes the tree's `.git`; before that, the `gitdir` names nothing that exists and is accepted. That short race stays, on purpose. (a) and (b) cannot hit it: their `add` ends inside the builder's act.
  - `worktrees/` replaced, holding neither a lane's entry nor the target's own git dir → each entry in it is a replaced or new one, judged as above. If it cannot be listed, refused, as today.
  - `worktrees/` replaced with a lane in it → refused: git never empties it while the lane's entry is there: (d).
  - the target checkout is a linked worktree, and its own git dir was replaced → refused, with a lane or without: (d). The driver's git runs in the target either way; with a lane, the next `worktree.ensure` fetches and adds from it (`worktree.py:1168-1196`).
  - the same, no lane, and `worktrees/` itself was replaced → refused, naming `worktrees/`, before anything in it is read: git never empties it while the target's entry is there: (d).
  - a directory ABOVE the common dir replaced → refused, as today.

  **Fail-closed rule for anything not listed:** copy-in is refused, the path is named, and nothing is written there.
- **Residual to state in docs 04:** a builder that swaps another worktree's git dir for a copy that reads as git's is no longer named. That gives it nothing new: it can already make such an entry under another name, or edit the old one's `HEAD` in place, and neither is refused today.
- **Repro instruction:** In `TheAuditGoesThroughNoMovedDirectory`'s fixture: `other = self._other_lane()`; in the builder's act open the entry and `worktrees/` read-only, run `git worktree remove --force <other>`, then `git worktree add --detach <other> origin/main`, then close both; drive with `self._launched(_Fake(act=…))`. It raises `DoRefused`, naming `…/worktrees/other-lane`, or `…/worktrees` with `cfg.worktree = False`.
- **External dependencies:** none
- **Test file:** template/tests/test_builder_sandbox.py (append (a)–(d); restate the cells below)
- **Existing cells this changes** (all in that file; list each in build-notes):
  - `:1260`, `:1263` and `:1267` (`…swapped_for_the_same_bytes…`, with no lane, and another git dir beside a lane) pin the refusal this removes. They become accepted cells, or are folded into (a) and (b).
  - `:1248`, `:1251` and `:1254` (`…is_not_written_through`) stay refused, but their helper `_a_git_dir_swapped` asserts that nothing there was READ and that the refusal names the directory. Reading is now how it is judged, so they keep "not written" and "named".
  - `:1271` (`worktrees/` beside a lane) and `:1275` (removed meanwhile) must pass unchanged.
- **Fixture for (d)'s linked target:** `:1291` (`test_a_target_swapped_beside_its_common_dir…`) makes the target a linked worktree; it runs with a lane, so the no-lane cells set `cfg.worktree = False`.
- **Citations expected:** Do must cite path:line on the target branch for every change. Peer to mirror, which Do may open: how `_git_redirects` treats an entry made since launch (`do_safety.py:1886-1935`).
- **Prior-art check (triage cycles):** By path, at Plan. Merged: `do_safety.py` has only `3ac3a1f` (the move out of `leaves.py`), which changed no rule; the rule came with #1089 (PR #1123). Open PRs: none in the repository. Closed-unmerged on `docs/04-do.md` or the old location `leaves.py`: 1088, a 0.59 backport of #1029, unrelated to this. Nothing loosens the check.
- **Supersedes:** `docs/04-do.md:501-503` ("one replaced by another directory, even one holding the same bytes, is named") and the same sentence in `_git_redirects`' docstring, both from #1089, for other worktrees only. The issue offered two ways out, document the refusal or loosen the check; this brief takes the second. Confirmed by the human at Plan, 2026-12-26; to note on #1129 before publish.
- **Disposition hint:** likely-fix

## STOP discipline

Draft only until Check sign-off. The PR MUST NOT be marked ready before sign-off accepts.

## Plan review

Plan-review response: revised for the linked-worktree target (both reviews), the unreadable or non-directory entry at launch, the `gitdir` caught part-way, and the inode fixture.

Plan-review response: "Conflicts with: 1287" and the wave order stand. #1287 is open and is in this same run, and this bundle builds first, so its line numbers are read on the base it gets.

Plan-review response: loosening the check, rather than documenting the refusal, stands. The human confirmed it at Plan on 2026-12-26; it is noted on #1129 before publish (see Supersedes).

## Iteration 1 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 1): rebuilding for the implementation-level findings — C5 Causal adequacy — Preserve strict identity at put-back time. A concurrent Git re-add after inspection can leave a repair aimed at the new directory. A mocked identity check reported the replacement while the write guard still allowed it (`template/src/pdca_harness/do_safety.py:1905`, `template/src/pdca_harness/do_safety.py:2003`, `docs/04-do.md:492`).; P3 test gap: some cases the brief lists as accepted-or-refused for a *replaced* entry have no test. The cells cover a planted `commondir` (c) and the same bytes or a real `add` (a), (b). These cases are not pinned:. Deferred, not addressed here: 9 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Full previous attempt preserved in `iteration-v1/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 2 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 2): rebuilding for the implementation-level findings — C5 Causal adequacy — Keep each audit observation and repair bound to the directory whose identity was checked. A real re-add during inspection still causes a false refusal in both lane modes, and the repair still resolves the path separately from its final identity check (`template/src/pdca_harness/do_safety.py:1965`, `template/src/pdca_harness/do_safety.py:1883`, `template/src/pdca_harness/do_safety.py:1754`).. Deferred, not addressed here: 9 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Full previous attempt preserved in `iteration-v2/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 3 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 3): rebuilding for the implementation-level findings — C5 Causal adequacy — Keep the audit and repair bound to the directory whose identity was checked. In both lane modes the path fallback overwrote a real Git re-add's `commondir`, and the Linux scan read a replaced linked target's metadata before refusing (template/src/pdca_harness/do_safety.py:1906, template/src/pdca_harness/do_safety.py:2023, docs/04-do.md:503, docs/04-do.md:522).; T3 Runtime — Confirm native Windows runtime coverage for the path-based repair before sign-off. The frozen root and offline suites report 62 passing and 4,424 run with five skips, plus 88 adjacent tests passed locally, but the Windows behavior was exercised through a Linux shim (gate-logs/T3-suite.log:95, gate-logs/T3-suite.log:3902, template/tests/test_builder_sandbox.py:1797).. Deferred, not addressed here: 9 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Full previous attempt preserved in `iteration-v3/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).
