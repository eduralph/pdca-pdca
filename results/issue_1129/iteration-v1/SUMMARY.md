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

Review #1129, which lets Do accept another owner's Git worktree re-add while preserving the launch-time directory identity required for driver writes and Git operations.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief distinguishes ordinary Git recreation from changes that must refuse copy-in and gives reproducible cases with and without a lane (`brief.md:8`, `template/tests/test_builder_sandbox.py:1411`). |
| C2 Reproduction (red pre-fix) | PASS | The independent pre-fix run rejected both real Git re-add cases, naming the peer entry beside a lane and `worktrees/` without one, as the frozen run also recorded (`gate-logs/C4-verify.log:103`, `gate-logs/C4-verify.log:126`). |
| C3 Change | PASS | The three-file patch matches the supplied checkout and stays within the Do audit, its tests, and its documentation (`template/src/pdca_harness/do_safety.py:1711`, `template/tests/test_builder_sandbox.py:1379`, `docs/04-do.md:503`). |
| C4 Verification (red→green) | PASS | The same 79 tests produced five expected failures with the fix stashed and passed after it was restored, including the refusal controls for the driver's own directories (`template/tests/test_builder_sandbox.py:1419`, `template/tests/test_builder_sandbox.py:1456`, `gate-logs/C4-verify.log:134`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Preserve strict identity at put-back time. A concurrent Git re-add after inspection can leave a repair aimed at the new directory. A mocked identity check reported the replacement while the write guard still allowed it (`template/src/pdca_harness/do_safety.py:1905`, `template/src/pdca_harness/do_safety.py:2003`, `docs/04-do.md:492`). |
| T1 Structure | PASS | The shipped Do implementation and discoverable driver tests carry the change in their existing locations, alongside the user-facing audit contract (`template/src/pdca_harness/leaves.py:5367`, `template/Makefile:95`, `docs/04-do.md:458`). |
| T2 Shape | PASS | The independent docs lint, 81-page render and link audit, workflow checker tests, and base link and ADR checkers all passed, matching the relevant frozen evidence (`.github/workflows/docs-check.yml:40`, `gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`). |
| T3 Runtime | PASS | An additional 105 related tests passed independently. The frozen full suite reports 62 root tests passing and 4,403 offline driver tests run with five skips (`gate-logs/T3-suite.log:95`, `gate-logs/T3-suite.log:3890`). |
| T4 Contribution | N/A | Contribution artifacts are drafted after Check. The gate deferred the audit to its required publish rerun (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN | Confirm the merged and closed or rejected work search covered `template/tests/test_builder_sandbox.py` so sign-off accounts for prior decisions behind the changed refusal tests. Plan records searches for the production and docs paths but omits the test path (`brief.md:51`, `docs/05-check.md:1375`, `template/tests/test_builder_sandbox.py:1269`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | At sign-off, decide whether the exercised cases cover the concurrent worktree use this fix is meant to support, including the brief's intentional refusal window while Git writes a backlink (`brief.md:33`, `template/tests/test_builder_sandbox.py:1379`). |

The production-path scanner covers new test files and this patch edits an existing one (`gate-logs/C5-prod-path.log:10`). The independent replay drove the production `driver.advance` path and checked the transition to BUILT (`template/tests/test_builder_sandbox.py:224`, `template/tests/test_builder_sandbox.py:238`).

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue 1129 (do-accepts-another-worktree-readded)

Lenses: bugs the patch introduces, and reuse/simplification. Every line cited is in the patched tree at `$PDCA_TARGET`. Gate evidence: C4 is red before the fix, with 5 failures including (a) and (b), and green after it (`gate-logs/C4-verify.log`). T3 is OK.

**Correctness: no blocking defect found.** What I checked:

- `held` (`template/src/pdca_harness/do_safety.py:1686-1692`) holds every step to the common dir, the lane worktree, the lane's git dir and the target's own git dir. It also holds each `worktrees/` entry that `_same`-matches the lane's or the target's git dir, so a path spelled another way is still covered. Every one of those steps includes `worktrees/`, so `worktrees/` is held whenever a lane or a linked target is in it. This matches case (d) in the brief.
- `_standing` (`do_safety.py:1719-1739`) still returns a step as moved when it is a link, gone or unreadable, even outside `held`. Only a real directory that replaced the old one, at a step outside `held`, sets `replaced`. A step recorded as `None`, or recorded as a non-directory, that is now a real directory also gets `replaced`, as the brief asks. If `held is None`, every step is held, so that path fails closed.
- In a `fresh` git dir (`do_safety.py:2003-2019`), every write goes through `put` → `unwritten`. That includes the `../..` `commondir` and a `gitdir` put-back. A `gitdir` that names a tree which does not name it back still goes to `leave` (named, not written). `config.worktree` can only reach `leave`, because `fresh` implies `not mine`. A half-done `add` (no `commondir` or `gitdir`) passes, since `was`, `cd_was` and `gd_was` are all `None` there. Nothing recorded at launch is read for a fresh entry.
- A held `worktrees/` that was replaced makes `through(wts)` true, so `listed` is False and nothing in it is listed (`do_safety.py:1976-1977`).
- The new tests can fail. `_re_added` asserts that the identity really changed (`template/tests/test_builder_sandbox.py:1482-1483`), and it keeps the old directories open across the remove and the add, as the brief requires.

**Findings (advisory):**

- NEEDS-HUMAN [impl] — P3 test gap: some cases the brief lists as accepted-or-refused for a *replaced* entry have no test. The cells cover a planted `commondir` (c) and the same bytes or a real `add` (a), (b). These cases are not pinned:
  - a replaced entry whose `gitdir` names an existing tree that does not name it back. It should be named through `leave`, `do_safety.py:2016-2018`.
  - a replaced entry with a non-inert `config.worktree`, or one recorded as `"?"` at launch. Under `fresh` that should get no pass, `do_safety.py:1936`.
  - an entry recorded as `None`, or as a non-directory, at launch that is now a real directory (`_standing`, `do_safety.py:1735-1738`).

  Each of these branches can be reverted today without any test going red.
- `do_safety.py:1992-1995`: in a replaced, unheld `worktrees/` (`fresh_wts`), a non-directory entry that is a **link** still goes to `fix(p, None)`, which unlinks it. That is a write into a directory that replaced the one recorded at launch. The comment at `:1985-1987` ("nothing is written there") and the new paragraph in `docs/04-do.md` both say nothing is written there. Copy-in is refused either way, because `_git_symlinks` reports the link (`:1981`). The brief's "a link … as today: removed" allows it, so this is a wording mismatch, not a safety bug. Either name the link instead of removing it when `fresh_wts` is set, or narrow the comment.
- Efficiency nit, not a finding: `_standing` walks every step of the path to each entry twice, once through `through(Path(e.path))` (`do_safety.py:1980`) and again through `_replaced(links, p)` (`:2003`). Both are cheap `lstat` loops, so it costs nothing that matters. The `_moved`/`_replaced` split keeps the call sites readable, so I would leave it.
- Reuse: keeping `_static_common` as a thin wrapper over `_static_git_dirs` (`do_safety.py:1348-1350`) is correct. `leaves.py:102` imports it, and `tests/test_do_safety_boundary.py:62` lists it. Nothing to change.

No rubric-class issue: no partial state, no new locking, no Markdown parsing, no workflow paths. The docs change stays in `docs/` and touches no rendered template.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — Preserve strict identity at put-back time. A concurrent Git re-add after inspection can leave a repair aimed at the new directory. A mocked identity check reported the replacement while the write guard still allowed it (`template/src/pdca_harness/do_safety.py:1905`, `template/src/pdca_harness/do_safety.py:2003`, `docs/04-do.md:492`).
- [ ] T5 Judgment — Confirm the merged and closed or rejected work search covered `template/tests/test_builder_sandbox.py` so sign-off accounts for prior decisions behind the changed refusal tests. Plan records searches for the production and docs paths but omits the test path (`brief.md:51`, `docs/05-check.md:1375`, `template/tests/test_builder_sandbox.py:1269`).
- [ ] Validation — fitness-to-purpose — At sign-off, decide whether the exercised cases cover the concurrent worktree use this fix is meant to support, including the brief's intentional refusal window while Git writes a backlink (`brief.md:33`, `template/tests/test_builder_sandbox.py:1379`).
- [ ] P3 test gap: some cases the brief lists as accepted-or-refused for a *replaced* entry have no test. The cells cover a planted `commondir` (c) and the same bytes or a real `add` (a), (b). These cases are not pinned:
- [ ] **When the target is a linked worktree and there is no lane, two listed cells disagree.** One cell says "`worktrees/` replaced, no lane → each entry in it is a replaced or new one, judged as above". It does not exclude a target that is itself a linked worktree. In that setup `worktrees/` holds the target's own git dir, so git never empties it, the same reason the brief gives for refusing when a lane is there. A second cell and leg (d) say "the target checkout is a linked worktree, and its own git dir was replaced → refused". Nothing in the code today marks that entry as the target's. `_GitLinks` (`do_safety.py:1574-1586`) records `common`, `gitfile`, `lane` and `dirs`, but not the target's git dir. `_scan_git` puts it in `dirs` as just another entry (`:1659-1665`). `_git_redirects` judges it in the generic entries loop (`:1906-1935`). Today the generic identity rule happens to refuse it. Once that rule is loosened, Do has to add a new record of which entry is the target's, and then decide which cell wins. The brief should say: `worktrees/` holding the target's git dir counts as "with a lane in it" (refused), and `_GitLinks` gains that record. It should also confirm the record is in scope.
- [ ] **(d)'s reason for the target's git dir does not match the code when there is a lane.** (d) says to refuse because "the driver's git in the target goes through it". But the test at `test_builder_sandbox.py:1293-1296` says that with a lane, git "goes through the lane, its git dir and that common dir alone". `_lane_head_kept` checks only `(wt, links.lane, links.common)` (`leaves.py:5402-5408`). So when there is a lane, refusing a replaced target git dir is a policy choice, not a guard on the driver's own git. Refusing is fail-closed and fine. But the brief should say whether the (d) target leg applies with a lane, without one, or both, so the Check reviewer does not pick a side.
- [ ] **An entry whose identity could not be read at launch is not covered.** `_dir_id` returns `None` when `lstat` fails (`do_safety.py:1223-1239`), for example when a concurrent `git worktree remove` deletes an entry after `_worktree_entries` listed it but before `_scan_git` recorded it (`:1661-1665`). `_moved` treats a recorded `None` as moved, always (`:1700-1701`). If the same name is then added again, this is exactly the "concurrent git" scenario the issue is about, and it would still be refused. The Cases block starts "An entry … that was there at launch", which assumes a recorded directory. The brief should say whether an entry recorded as `None` is judged by content like a replaced one, or refused under the default rule. Either is defensible, but it has to be written down. Next to it, also unsaid: an entry that was **no directory** at launch (`seen[p] = "?"`, `:1524-1526`) and is a real directory now. Today it is refused through `_moved`. The brief has no row for it: is it "another real directory" (judged as new) or the default refusal?
- [ ] **A replaced entry's `gitdir` naming an existing tree that does not name it back is not covered.** This is the state `git worktree add` passes through after it writes `gitdir` and before the tree's `.git` exists. The accepted row lists only "`gitdir` naming a tree that names it back, or one not there yet". The part-way row lists only "no `commondir` or `gitdir` yet". For a new entry, `_gitdir_change` returns `"name"` here (`do_safety.py:1766-1767`, through `leave`, so copy-in is refused). "Judged as a new entry" therefore means refused, which matches the default rule. But the brief's parenthetical promises (a) and (b) are accepted as "what a gate's overflow tree does", and a slow add on the other side would make (a) refuse now and then. The brief should state this as refused on purpose (no write, named), or as accepted, so (a)'s fixture does not race on it.
- [ ] **The red→green depends on how the filesystem hands out inodes, and the proposed fixture does not fix that.** The brief's Falsifiability says: "When the filesystem hands the freed inode back, the same sequence is accepted today. So the fixture must take the freed inodes between the remove and the add (Plan made a few directories in the common dir) and must assert that the entry's … identity differs." Making "a few directories" does not guarantee anything. ext4, btrfs, tmpfs and APFS hand out inodes differently. When the new identity happens to equal the old one, the required "identity differs" assertion fails on the patched tree too. That makes (a) and (b) flaky in CI, not just weak at C4. The brief also leaves those directories in the real common dir, where later fixture asserts and scans will see them. Revise it to a deterministic method: open the old entry, or `worktrees/`, with `os.open(path, os.O_RDONLY)` before `git worktree remove`, and close it only after the `add`. While that descriptor is open, the kernel cannot reuse the inode, so the new directory always has a different identity on every filesystem and the identity assertion can never be the thing that fails. If the brief keeps the current approach, it should at least say whether an equal identity skips the test or fails it.
- [ ] **The scope wording "`worktrees/` with no lane in it" misses the case where the target is itself a linked worktree.** In that case `worktrees/` holds the target's own git dir even with `cfg.worktree = False`. Git cannot empty it, and the driver's git in the target goes through it, which is the same reason the brief gives for refusing a lane-occupied `worktrees/` ("git never empties it while the lane's entry is there"). Under the Cases as written ("`worktrees/` replaced, no lane → each entry in it is a replaced or new one, judged as above"), the result is still a refusal: the target's own entry is replaced, and (d) refuses that. But it is refused for the wrong reason and only indirectly. A Do who codes from the Scope line could accept that `worktrees/` and read through it. Change the line to "`worktrees/` with neither a lane's entry nor the target's own git dir in it". Then add a (d) cell: no lane, target is a linked worktree, `worktrees/` replaced → refused, naming `worktrees/`. The fixture at `:1293` can carry this cell.
- [ ] **I could not check "Conflicts with: 1287" and the wave order from these inputs.** There is no `dependency-state.json`, and `sources/` is empty. It is declared as a conflict, not a `Depends on`, so it cannot strand this bundle. But the Ordering note says 1287 "may touch `do_safety.py`". If 1287 lands first and touches `_git_redirects` or `_moved`, the line citations in this brief (`:1692`, `:1778`, `:1886-1935`) go stale. The human should confirm the 1129 → 1287 order at sign-off.
- [ ] **Which way the issue is resolved is still the human's decision.** Issue #1129 asks the maintainer to "pick one". The brief picks loosening, and its Residual (a builder may swap another worktree's git dir for a copy that reads as git's) is accepted on the argument that HEAD is edited in place and is not checked today. I checked that argument: `docs/04-do.md:460-487` audits only `commondir`, `gitdir` and `config.worktree`, so it holds. The brief already records this under "Supersedes"; this bullet only notes that it has to be confirmed on #1129 before publish, not after.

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
- Iteration delta (if iterating): Auto-iterate (round 1): rebuilding for the implementation-level findings — C5 Causal adequacy — Preserve strict identity at put-back time. A concurrent Git re-add after inspection can leave a repair aimed at the new directory. A mocked identity check reported the replacement while the write guard still allowed it (`template/src/pdca_harness/do_safety.py:1905`, `template/src/pdca_harness/do_safety.py:2003`, `docs/04-do.md:492`).; P3 test gap: some cases the brief lists as accepted-or-refused for a *replaced* entry have no test. The cells cover a planted `commondir` (c) and the same bytes or a real `add` (a), (b). These cases are not pinned:. Deferred, not addressed here: 9 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-26

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 8 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
