# Result — issue 1129 / do-accepts-another-worktree-readded

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: Do refuses a finished build, and throws it away, when someone else's ordinary git ran meanwhile. At launch Do records every `<common>/worktrees/` entry, and `worktrees/` itself, by device and inode (`_scan_git`, `template/src/pdca_harness/do_safety.py:1589`, recorded at `:1656-1665`). Once the builder stops, `_moved` (`:1692`) takes any other inode for a swapped directory, so copy-in is refused before the entry is read. `git worktree remove` followed by `git worktree add` of the same name gives an entry a new inode, and removing the last worktree deletes `worktrees/`, which the next `add` makes again. Both are what a person, a second `pdca` process or a gate's overflow tree does (`worktree.py:1353`, `:1419`). `docs/04-do.md:457-459` promises that such git "is neither undone nor refused"; `:501-503` says the opposite.
- Success criterion: In `template/tests/test_builder_sandbox.py`, through `driver.advance` from PLANNED with the faked builder:
  - (a) with a lane, another worktree is removed and added again under the same name while the builder runs: Do reaches BUILT, no line names that entry, and nothing is written into it;
  - (b) with no lane (`cfg.worktree = False`), the only other worktree is removed, so `worktrees/` goes, and one is added again: the same;
  - (c) another worktree's git dir, or with no lane `worktrees/`, is replaced by a real directory whose entry does not read as git's (its `commondir` names another repository): copy-in is refused, the refusal names the file or its directory, and nothing is written into the replacement;
  - (d) each directory the driver's own git goes through is still refused when replaced, even by a copy holding the same bytes: the common dir, the lane worktree, the lane's git dir, `worktrees/` while a lane is in it, and, when the target checkout is itself a linked worktree, the target's own git dir (with a lane and without one) and the `worktrees/` holding it (no lane; the refusal names `worktrees/`).

  (a) and (b) fail on the unpatched tree. (c) and (d) guard against loosening too far.
- Repo + branch target: eduralph/pdca-harness @ main
- Scope (one logical fix) / out of scope: Another worktree's git dir, or a `worktrees/` that holds neither a lane's entry nor the target's own git dir, that is a different REAL directory after the build than at launch is judged by what it holds, by the rule a git dir made since launch already meets (`_git_redirects`, `do_safety.py:1778`), and is never written into. "Another worktree's" means neither the lane's nor the target's. Nothing recorded at launch says today which entry is the target's (`_GitLinks`, `:1574`), so recording that is in scope. Update the docstrings that state the old rule (`_moved`, `_git_redirects`, `_GitLinks.dirs`) and both passages of `docs/04-do.md` (`:457-459`, `:490-510`) so they agree. / out of scope: the lane's, the common dir's and the target's own identity rule; the hold before Do; which files of an entry are checked; the links rule; `leaves.py`'s HEAD check, which asks only about the lane, its git dir and the common dir (`:5402-5408`); unifying the audits (#1130); splitting `do_safety.py` (#1221).

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: likely-fix
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix: pass — C4 PASS — red without the fix, green with it
- C5 added test exercises production, not a copy: pass — patch adds no new test file — nothing to assert

## 4. Conformance (Check — stack)
- T1 Structure: none — (no gate configured)
- T2 shape: docs lint + site render link audit: pass — docs lint clean, site render + link audit clean
- T2 host CI parity: target docs-check.yml on the pushed tree: pass — host CI parity on the patched tree — docs lint clean, site render + link audit clean
- T3 runtime: render/update-compat + offline driver suites: pass — root suite OK, driver suite OK
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

Review of #1129, which should let Do accept an unrelated Git worktree re-added under the same name while preserving directory identity wherever the driver writes or runs Git.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines observable acceptance and refusal cases, including the linked target and the no-lane case, and requires the regression fixture to verify that the directory identity changed (`brief.md:9`, `brief.md:16`, `template/tests/test_builder_sandbox.py:1404`). |
| C2 Reproduction (red pre-fix) | PASS | Both real-Git re-add cases independently reproduced the directory-identity refusal with the production fix stashed (`template/tests/test_builder_sandbox.py:1437`, `template/tests/test_builder_sandbox.py:1440`, `reviewer-red.log:846`, `reviewer-red.log:921`). |
| C3 Change | PASS | The patch stays within the approved audit, regression tests and documentation scope. The lane and linked target both retain identity protection in the tested replacement cases (`template/src/pdca_harness/do_safety.py:1679`, `template/tests/test_builder_sandbox.py:1731`). |
| C4 Verification (red→green) | PASS | The independent rerun of the 90-test bundle suite had 42 failures with the production fix stashed and zero after restoring it, matching the frozen gate (`template/tests/test_builder_sandbox.py:1437`, `reviewer-red.log:957`, `reviewer-green.log:93`, `gate-logs/C4-verify.log:850`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Keep each audit observation and repair bound to the directory whose identity was checked. A real re-add during inspection still causes a false refusal in both lane modes, and the repair still resolves the path separately from its final identity check (`template/src/pdca_harness/do_safety.py:1965`, `template/src/pdca_harness/do_safety.py:1883`, `template/src/pdca_harness/do_safety.py:1754`). |
| T1 Structure | PASS | The new tests exercise the production audit from PLANNED through `driver.advance` and assert the resulting state and on-disk contents. The frozen production-path scanner had no new file to inspect (`template/tests/test_builder_sandbox.py:225`, `template/tests/test_builder_sandbox.py:1264`, `gate-logs/C5-prod-path.log:10`). |
| T2 Shape | PASS | The independent docs lint, 81-page render and internal-link audit passed, as did the workflow's permission-mode tests, relative-link checker and ADR index checker (`.github/workflows/docs-check.yml:40`, `.github/workflows/docs-check.yml:53`, `gate-logs/host-ci-docs.log:10`). |
| T3 Runtime | PASS | The focused driver rerun completed 406 cases with three skips and no failures. The frozen gate also ran 62 root cases, including the release update, and 4,414 driver cases with five skips and no failures (`template/tests/test_builder_sandbox.py:1437`, `gate-logs/T3-suite.log:77`, `gate-logs/T3-suite.log:95`, `gate-logs/T3-suite.log:3902`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check. The gate deferred and its substantive audit runs at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN | Confirm the merged and closed/rejected prior-art search for the changed existing test file. Plan records the searches for the production and docs paths but gives no result for `template/tests/test_builder_sandbox.py` (`brief.md:51`, `template/tests/test_builder_sandbox.py:1437`, `docs/05-check.md:1378`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the acceptance boundary meets maintainers' needs for concurrent Git maintenance and protects the directories the driver depends on, including when a re-add overlaps the audit (`docs/04-do.md:491`, `docs/04-do.md:513`). |

### C5 finding

**P2.** I drove `driver.advance` with an unrelated worktree whose launch `commondir` used an absolute path to the same repository, a spelling the audit accepts for an existing entry. I synchronized a real Git remove and re-add just after the audit read that file. In both lane modes Git left a new entry with `../..`, but Do remained PLANNED and named `commondir`. The classifier applied the replacement entry's rules to the old entry's bytes. The repair check also leaves an interval between verifying identity and accessing the file by path. The current race test interleaves at file reads, so it leaves that interval untested (`template/src/pdca_harness/do_safety.py:1919`, `template/src/pdca_harness/do_safety.py:1965`, `template/src/pdca_harness/do_safety.py:1880`, `template/src/pdca_harness/do_safety.py:1747`, `template/tests/test_builder_sandbox.py:1628`).

### Evidence limits

The reviewer target has one synthetic base commit and no release tags. The patch reverse-checks cleanly against its working tree. The local update-compatibility runner exited 77 before executing a case because no prior release tag was reachable. The full runtime verdict uses the frozen instance log, which shows the release-update cases executing and passing (`tests/test_update_compat.py:244`, `gate-logs/T3-suite.log:77`, `gate-logs/T3-suite.log:95`, `gate-logs/T3-suite.log:3902`).

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue #1129 (do-accepts-another-worktree-readded)

Lenses: correctness bugs the patch adds, and reuse, simplification or efficiency. Every
line is cited against `$PDCA_TARGET` (pre-fix base `02a45db` with the patch applied).

**Verdict: no P1 or P2 findings, and nothing that needs a human.** The patch holds up on
both lenses. Below are two P3 notes for the record, then what I checked and found clean.

## Findings (P3, advisory, no NEEDS-HUMAN)

- P3: `template/src/pdca_harness/do_safety.py:1883`: in `fix()`, the identity check
  (`_moved(links, f.parent)`) and the write (`_put_back`, `do_safety.py:1751-1766`) are
  still two separate steps. `_put_back` writes by path. It makes `tmp` in `p.parent` and
  then renames it into place, so a `git worktree remove` followed by `add` that lands
  between those two calls still sends the put-back into the new directory. The window is
  now microseconds, not the whole audit, and `docs/04-do.md:519` describes it correctly
  ("first asks again"). It doesn't say the window is not zero, though. To close it fully,
  open `f.parent` once, compare `fstat` with `links.dirs[f.parent]`, and write through
  that dir fd (`dir_fd=`/`openat`). That is a follow-up, not a fix for this PR. Under the
  rubric, a P3 is settled by a follow-up issue number.
- P3: `template/src/pdca_harness/do_safety.py:1679`: `ours` is a set of `_dir_id` values.
  If the lane's or the target's git dir was recorded as `None` (git removed it between
  the listing and the `lstat`), `ours` holds `None`. Then `others` (`:1680-1681`) leaves
  out any other entry also recorded as `None`, and strict identity is applied to that
  entry. The result is a false refusal, not a wrong accept, so it fails closed, and it
  needs two races at once. Filtering `None` out of `ours`, or keying `ours` by path for
  entries whose identity is unreadable, would remove it. Noted only; no test needs it.

## Checked and clean

- `_static_common` now returns a tuple (`do_safety.py:1323-1345`). Its only caller is
  `_scan_git` (`:1625`). `leaves.py:102` and `tests/test_do_safety_boundary.py:62` only
  re-export the name, and neither calls it, so the change breaks nothing.
- `dirs[g]` at `:1679` cannot raise `KeyError`: `lane` and `own` are added to `dirs`
  through `_steps` in the loop just above (`:1671-1674`).
- `others` holds only paths a builder cannot tie to the driver's own git. The lane's git
  dir, the target's own git dir (matched by identity, so another spelling doesn't slip
  past), and `worktrees/` whenever either is in it all stay strict. `_moved` relaxes the
  check only when `reading=True` (`:1727`). Every write path (`fix`, `:1883`), the common-dir, lane-gitfile and lane
  `through()` calls (`:1931`, `:1934`, `:1988-1997`) and `leaves.py:5408` still use the strict
  default.
- `fix` now goes through `leave` when the parent moved, so strict directories that moved
  are still named by `through(..., reading=True)` inside `leave` (`:1893-1894`). That
  matches the old output for the lane, the common dir and `worktrees/` beside a lane.
- `read_in` runs after `cd`/`gd` are read (`:1966`). If a re-add lands after that
  point, the write guard in `fix` catches it, and the file is named, not written.
- Tests: the re-add fixture holds the old inodes open and asserts that the identity
  changed (`test_builder_sandbox.py:1405-1410`, `:1435`), so a filesystem that hands
  inodes back fails the cell instead of skipping it. The `_small_file` patch at `:1641`
  hits the same module object that `do_safety._link_state` calls (`do_safety.py:1192`).
  The C4 red leg (`gate-logs/C4-verify.log`) shows the new cells fail when the fix is
  reverted, and T3 ran 4414 tests with no failures.
- Template parity: `docs/04-do.md` exists only at the repo root and is not rendered from
  `template/`, and the patch adds no config key, so the template has nothing to keep in
  step.
- Reuse: the new-entry rule is reused as it stands. `commondir_kept`, `settings_kept` and
  `_gitdir_change` take a `then` mapping, not a copy of the logic, so nothing is
  duplicated.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — Keep each audit observation and repair bound to the directory whose identity was checked. A real re-add during inspection still causes a false refusal in both lane modes, and the repair still resolves the path separately from its final identity check (`template/src/pdca_harness/do_safety.py:1965`, `template/src/pdca_harness/do_safety.py:1883`, `template/src/pdca_harness/do_safety.py:1754`).
- [ ] T5 Judgment — Confirm the merged and closed/rejected prior-art search for the changed existing test file. Plan records the searches for the production and docs paths but gives no result for `template/tests/test_builder_sandbox.py` (`brief.md:51`, `template/tests/test_builder_sandbox.py:1437`, `docs/05-check.md:1378`).
- [ ] Validation — fitness-to-purpose — Decide whether the acceptance boundary meets maintainers' needs for concurrent Git maintenance and protects the directories the driver depends on, including when a re-add overlaps the audit (`docs/04-do.md:491`, `docs/04-do.md:513`).
- [ ] **When the target is a linked worktree and there is no lane, two listed cells disagree.** One cell says "`worktrees/` replaced, no lane → each entry in it is a replaced or new one, judged as above". It does not exclude a target that is itself a linked worktree. In that setup `worktrees/` holds the target's own git dir, so git never empties it, the same reason the brief gives for refusing when a lane is there. A second cell and leg (d) say "the target checkout is a linked worktree, and its own git dir was replaced → refused". Nothing in the code today marks that entry as the target's. `_GitLinks` (`do_safety.py:1574-1586`) records `common`, `gitfile`, `lane` and `dirs`, but not the target's git dir. `_scan_git` puts it in `dirs` as just another entry (`:1659-1665`). `_git_redirects` judges it in the generic entries loop (`:1906-1935`). Today the generic identity rule happens to refuse it. Once that rule is loosened, Do has to add a new record of which entry is the target's, and then decide which cell wins. The brief should say: `worktrees/` holding the target's git dir counts as "with a lane in it" (refused), and `_GitLinks` gains that record. It should also confirm the record is in scope.
- [ ] **(d)'s reason for the target's git dir does not match the code when there is a lane.** (d) says to refuse because "the driver's git in the target goes through it". But the test at `test_builder_sandbox.py:1293-1296` says that with a lane, git "goes through the lane, its git dir and that common dir alone". `_lane_head_kept` checks only `(wt, links.lane, links.common)` (`leaves.py:5402-5408`). So when there is a lane, refusing a replaced target git dir is a policy choice, not a guard on the driver's own git. Refusing is fail-closed and fine. But the brief should say whether the (d) target leg applies with a lane, without one, or both, so the Check reviewer does not pick a side.
- [ ] **An entry whose identity could not be read at launch is not covered.** `_dir_id` returns `None` when `lstat` fails (`do_safety.py:1223-1239`), for example when a concurrent `git worktree remove` deletes an entry after `_worktree_entries` listed it but before `_scan_git` recorded it (`:1661-1665`). `_moved` treats a recorded `None` as moved, always (`:1700-1701`). If the same name is then added again, this is exactly the "concurrent git" scenario the issue is about, and it would still be refused. The Cases block starts "An entry … that was there at launch", which assumes a recorded directory. The brief should say whether an entry recorded as `None` is judged by content like a replaced one, or refused under the default rule. Either is defensible, but it has to be written down. Next to it, also unsaid: an entry that was **no directory** at launch (`seen[p] = "?"`, `:1524-1526`) and is a real directory now. Today it is refused through `_moved`. The brief has no row for it: is it "another real directory" (judged as new) or the default refusal?
- [ ] **A replaced entry's `gitdir` naming an existing tree that does not name it back is not covered.** This is the state `git worktree add` passes through after it writes `gitdir` and before the tree's `.git` exists. The accepted row lists only "`gitdir` naming a tree that names it back, or one not there yet". The part-way row lists only "no `commondir` or `gitdir` yet". For a new entry, `_gitdir_change` returns `"name"` here (`do_safety.py:1766-1767`, through `leave`, so copy-in is refused). "Judged as a new entry" therefore means refused, which matches the default rule. But the brief's parenthetical promises (a) and (b) are accepted as "what a gate's overflow tree does", and a slow add on the other side would make (a) refuse now and then. The brief should state this as refused on purpose (no write, named), or as accepted, so (a)'s fixture does not race on it.
- [ ] **The red→green depends on how the filesystem hands out inodes, and the proposed fixture does not fix that.** The brief's Falsifiability says: "When the filesystem hands the freed inode back, the same sequence is accepted today. So the fixture must take the freed inodes between the remove and the add (Plan made a few directories in the common dir) and must assert that the entry's … identity differs." Making "a few directories" does not guarantee anything. ext4, btrfs, tmpfs and APFS hand out inodes differently. When the new identity happens to equal the old one, the required "identity differs" assertion fails on the patched tree too. That makes (a) and (b) flaky in CI, not just weak at C4. The brief also leaves those directories in the real common dir, where later fixture asserts and scans will see them. Revise it to a deterministic method: open the old entry, or `worktrees/`, with `os.open(path, os.O_RDONLY)` before `git worktree remove`, and close it only after the `add`. While that descriptor is open, the kernel cannot reuse the inode, so the new directory always has a different identity on every filesystem and the identity assertion can never be the thing that fails. If the brief keeps the current approach, it should at least say whether an equal identity skips the test or fails it.
- [ ] **The scope wording "`worktrees/` with no lane in it" misses the case where the target is itself a linked worktree.** In that case `worktrees/` holds the target's own git dir even with `cfg.worktree = False`. Git cannot empty it, and the driver's git in the target goes through it, which is the same reason the brief gives for refusing a lane-occupied `worktrees/` ("git never empties it while the lane's entry is there"). Under the Cases as written ("`worktrees/` replaced, no lane → each entry in it is a replaced or new one, judged as above"), the result is still a refusal: the target's own entry is replaced, and (d) refuses that. But it is refused for the wrong reason and only indirectly. A Do who codes from the Scope line could accept that `worktrees/` and read through it. Change the line to "`worktrees/` with neither a lane's entry nor the target's own git dir in it". Then add a (d) cell: no lane, target is a linked worktree, `worktrees/` replaced → refused, naming `worktrees/`. The fixture at `:1293` can carry this cell.
- [ ] **I could not check "Conflicts with: 1287" and the wave order from these inputs.** There is no `dependency-state.json`, and `sources/` is empty. It is declared as a conflict, not a `Depends on`, so it cannot strand this bundle. But the Ordering note says 1287 "may touch `do_safety.py`". If 1287 lands first and touches `_git_redirects` or `_moved`, the line citations in this brief (`:1692`, `:1778`, `:1886-1935`) go stale. The human should confirm the 1129 → 1287 order at sign-off.
- [ ] **Which way the issue is resolved is still the human's decision.** Issue #1129 asks the maintainer to "pick one". The brief picks loosening, and its Residual (a builder may swap another worktree's git dir for a copy that reads as git's) is accepted on the argument that HEAD is edited in place and is not checked today. I checked that argument: `docs/04-do.md:460-487` audits only `commondir`, `gitdir` and `config.worktree`, so it holds. The brief already records this under "Supersedes"; this bullet only notes that it has to be confirmed on #1129 before publish, not after.
- [ ] T5 Judgment — Confirm the merged and closed or rejected work search covered `template/tests/test_builder_sandbox.py` so sign-off accounts for prior decisions behind the changed refusal tests. Plan records searches for the production and docs paths but omits the test path (`brief.md:51`, `docs/05-check.md:1375`, `template/tests/test_builder_sandbox.py:1269`).

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: iterated-to-Do
- Iteration delta (if iterating): Auto-iterate (round 2): rebuilding for the implementation-level findings — C5 Causal adequacy — Keep each audit observation and repair bound to the directory whose identity was checked. A real re-add during inspection still causes a false refusal in both lane modes, and the repair still resolves the path separately from its final identity check (`template/src/pdca_harness/do_safety.py:1965`, `template/src/pdca_harness/do_safety.py:1883`, `template/src/pdca_harness/do_safety.py:1754`).. Deferred, not addressed here: 9 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-26

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 8 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
