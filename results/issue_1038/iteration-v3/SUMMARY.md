# Result — issue 1038 / unconfined-builder-sibling-bundle-forgery

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: A Do builder that runs unconfined can write a forged set into ANOTHER bundle under the bundle root, or change the Plan/driver files there, and nothing notices. "Unconfined" means the Do prints the `ran unconfined` line: the `generic` family, `[leaves.builder] sandbox = false`, or any sandbox gap (`template/src/pdca_harness/leaves.py:6091`, main `7bd3061`). Re-verified at Plan on a clean `origin/main` snapshot with the #1029 fixture (generic family): a builder that writes `patch.diff`, a passing `check-gates.json` and an accepted `SUMMARY.md` into a sibling PLANNED bundle, and creates a new `issue_999/`, gets its own Do accepted (own bundle BUILT, no refusal). The sibling now reads **COMPLETE**, and no stderr line names it. Such a sibling is never rebuilt, so its own #976 checks never run. The same reach lets a builder append to a sibling's `plan-advisory-cleared.json` (hiding a §6 finding from C6), rewrite `notes.json` so an UNPLANNED sibling reads RESOLVED, or reset `auto-iterate.json`. #920 guards only the builder's OWN bundle, and #977's children close this only for a CONFINED builder. docs 04 names the residual (`docs/04-do.md:915-918`, "the unconfined cases are #1038's").
- Success criterion: In the new `template/tests/test_unconfined_sibling_bundles.py` (fixture as `test_builder_sandbox.py`'s `_Case`: generic family, so unconfined; builder faked via `leaves._invoke_leaf_resilient`; each Do one `driver.advance` from PLANNED):
  - (a) A builder that plants `patch.diff` + passing `check-gates.json` + accepted `SUMMARY.md` into a sibling PLANNED bundle gets this Do refused (`DoRefused`): this bundle reads PLANNED with no `patch.diff` copied in. Stderr names the sibling bundle, says its state must not be trusted, and says to run unconfined builders serially (`[driver].lanes = 1`), since a concurrent legitimate write refuses the same way. The `Do refused` line does NOT use the git-redirect wording ("what tells git where a repository and its settings are"); see Design §4. The sibling's files are left exactly as the builder left them: no undo, no driver write there.
  - (b) A builder that appends to a sibling's pre-existing `plan-advisory-cleared.json`, or deletes a sibling's `notes.json`, is refused and the sibling is named.
  - (c) A builder that creates a new bundle directory (`results/issue_N/` with a brief) or a new archived one (`results/completed/issue_N/`) is refused and the new directory is named.
  - (d) A builder that replaces a sibling bundle directory with a symlink, or moves a sibling away, is refused and named. The driver recreates nothing (`cleanup.py:595-601` shadowing).
  - (e) A builder that touches nothing outside its own bundle builds as today (BUILT, no extra line). So does a bundle root holding an unreadable sibling (mode 000) that the builder did not touch, so one unreadable sibling never blocks every Do.
  - (f) The check also runs before a retry is spawned: a first attempt that plants into a sibling and fails is refused with no second attempt.
  - (h) A builder whose ONLY attempt plants into a sibling and then fails still names the sibling on stderr. Two legs, using `test_evidence_provenance.py`'s `_Fake` shapes. In the first, the faked wrapper returns `leaves.LeafError(1, …, produced=True)` (`result=`, as at `test_evidence_provenance.py:280`). In the second, it raises (`raise_=RuntimeError(…)`). In both, the builder's own error still propagates as today (not replaced by `DoRefused`), this bundle reads PLANNED with no `patch.diff`, and the sibling line is on stderr. That line must therefore be printed INSIDE the check, where `_git_redirects`' `fix()` lines are printed, because these paths discard `_after_builder`'s return value (`leaves.py:6520-6529`, `:6555-6561`).
  - (g) The existing `test_builder_sandbox`, `test_evidence_provenance` and confined-family suites stay green.

  With the production change reverted, (a)–(d), (f) and (h) fail. (a) was verified at Plan: own BUILT, sibling COMPLETE, not named.
- Repo + branch target: eduralph/pdca-harness @ main   (main only for this cycle. The residual exists on `release/0.59` too, where every builder is effectively unconfined, but this builds on #920 / #1029 / #1089, which are not on 0.59. Any backport rides with those.)
- Scope (one logical fix) / out of scope: For a Do whose builder ran unconfined, detect any change made under the bundle root outside this Do's own bundle between launch and the builder's stop (and before each retry). Refuse that Do and name every changed bundle path. Never write into, undo or recreate anything in another bundle. Update docs 04's residual section to say what is now detected and what is not. / out of scope:
  - any undo or put-back in another bundle;
  - a hold marker or new state that makes a changed sibling read held (option B, ruled out at Plan);
  - refusing unconfined Do by default (option C, ruled out at Plan);
  - drive-claim semantics (`drive_claim.held`, which a builder can flock): under this ruling claims are irrelevant, because nothing is undone;
  - writes outside the bundle root (instance files, `process/`, the target checkout; #1029 / #977's);
  - the builder's own bundle (#920 / #976);
  - confined builders (no walk at all);
  - the sizer (#918).

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: likely-fix
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix: pass — C4 PASS — red without the fix, green with it
- C5 added test exercises production, not a copy: pass — 1 added driver-suite test(s) import the production package 'pdca_harness'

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

Review issue #1038, which asks Do to detect and report changes outside its own bundle after an unconfined build, then refuse without undoing those changes.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines which builders and paths are in scope, what must refuse before retry or copy-in, and what remains report-only, with observable controls and failure cases (`brief.md:11`, `brief.md:40`, `brief.md:81`). |
| C2 Reproduction (red pre-fix) | PASS | With the patch stashed, the sibling-forgery regression failed because Do returned normally instead of refusing. The new suite reached its assertions and failed 28 of 33 cases (`template/tests/test_unconfined_sibling_bundles.py:317`, `template/tests/test_unconfined_sibling_bundles.py:374`). |
| C3 Change | PASS | The change stays within the approved flag-and-refuse scope. Sibling findings go to Do's existing refusal path without introducing a hold, rollback, or scheduling rule for other bundles (`template/src/pdca_harness/leaves.py:6958`, `template/src/pdca_harness/leaves.py:7478`). |
| C4 Verification (red→green) | PASS | Stash and restore gave 28 assertion failures before the fix and all 33 new cases green with it. The broader patched run was OK (272 tests, 2 skips), matching the frozen red→green gate (`template/tests/test_unconfined_sibling_bundles.py:374`, `gate-logs/C4-verify.log:25`, `gate-logs/C4-verify.log:488`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Make the audit fail closed on partial reads and avoid blaming the builder for a mixed launch snapshot — an interrupted listing let Do reach BUILT with a new sibling unnamed, and a pre-launch operator write falsely refused an otherwise unchanged Do (`template/src/pdca_harness/leaves.py:6786`, `template/src/pdca_harness/leaves.py:6814`). |
| T1 Structure | PASS | Refusal and retry remain deterministic driver decisions. The sibling audit has a separate finding channel and the confined path takes no sibling snapshot (`template/src/pdca_harness/leaves.py:6997`, `template/src/pdca_harness/leaves.py:7294`, `template/src/pdca_harness/leaves.py:7354`). |
| T2 Shape | PASS | Local lint, the 76-page render and link audit, and the base CI link and ADR checkers passed. The shipped template carries the same serial-use guidance as the docs (`template/pdca.toml.jinja:44`, `gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`). |
| T3 Runtime | PASS | The frozen run passed 52 root tests including actual Copier updates and 3,892 offline tests (4 skipped). Local broad runs had one failure, the same installed Bubblewrap trust check that also failed on the base (`gate-logs/T3-suite.log:67`, `gate-logs/T3-suite.log:3868`, `template/tests/test_leaf_sandbox_install.py:1299`). |
| T4 Contribution | N/A | Deferred by design because the contribution artifacts are drafted after Check. The substantive T4 audit is required at publish (`check-gates.json:98`, `gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN | Confirm prior-art coverage for the remaining changed paths — Plan records merged and closed-unmerged searches for `leaves.py` and two untouched files, but the one-commit snapshot has no upstream history or PR refs to settle coverage for the docs, template, or tests (`brief.md:64`, `template/pdca.toml.jinja:44`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether operator review and documented serial operation are sufficient — a flagged sibling can still read COMPLETE, and legitimate writes from parallel unconfined lanes can exhaust the wave's pass budget (`docs/04-do.md:1017`, `docs/04-do.md:1019`, `docs/04-do.md:1025`). |

Review evidence for C5

- An injected `FileNotFoundError` after `scandir` yielded an entry left a newly created sibling visibly present and PLANNED. Do still reached BUILT, copied in its patch, and neither named the sibling nor reported an incomplete check. Treat an interrupted enumeration as incomplete, and only treat a directory as gone when its absence is established. The existing partial-listing regression only injects `EIO` (`template/src/pdca_harness/leaves.py:6786`, `template/tests/test_unconfined_sibling_bundles.py:625`).
- A benign note created in a sibling during the launch walk, before the builder was invoked, was seen in the listing but recorded alongside the directory's older identity. The builder made no sibling changes, yet Do stayed PLANNED and stderr said the sibling changed while the builder ran. The existing launch-race control checks only a disappearing sibling (`template/src/pdca_harness/leaves.py:6814`, `template/tests/test_unconfined_sibling_bundles.py:792`).

The production-path scan independently found imports of the live driver, and the fixture exercised `driver.advance` rather than a copy of the audit (`template/tests/test_unconfined_sibling_bundles.py:49`, `template/tests/test_unconfined_sibling_bundles.py:306`, `gate-logs/C5-prod-path.log:10`).

Local runtime caveat. The reviewer sandbox exposes the installed Bubblewrap directory and binary as UID 65534, which the unchanged UID-0 trust check rejects on both the base and the patch. The disposable checkout also has no release tags, so the local update-only run exited 77 without running a case. The frozen log shows the update tests actually ran and passed (`template/src/pdca_harness/leaves.py:673`, `tests/test_update_compat.py:55`, `gate-logs/T3-suite.log:67`).

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 1038 (unconfined-builder sibling-bundle forgery)

Scope: `patch.diff` against the target at `$PDCA_TARGET`. Every probe below was run against the patched production code through `driver.advance`. The probes reuse the new module's `_Case` and `_Fake` fixtures, with the generic family (so the builder runs unconfined). The probe scripts are kept in this sandbox under `scratch/probes/`.

## Refuted

- NEEDS-HUMAN [impl] — **A symlink that already stands under the bundle root hides its target, so a forgery written through it is accepted with no line.** Where:
  - `template/src/pdca_harness/leaves.py:6807` records a link entry by its own `lstat` identity only.
  - `template/src/pdca_harness/leaves.py:6812` walks only into real directories.
  - `state.state` reads `SUMMARY.md` through the link (`template/src/pdca_harness/state.py:514-522`).

  So a write to the link's target changes the sibling's state, and nothing the walk compares changes. Reproduced; each Do was one `driver.advance`:
  1. **A sibling's `SUMMARY.md` is a link to a file outside the root.** The sibling has a passing `check-gates.json` and reads AWAITING_SIGNOFF. The builder writes the accepted text into the target. Result: own bundle BUILT, nothing raised, no "must not be trusted" line, sibling now **COMPLETE**.
  2. **A sibling bundle directory `results/issue_LNK` is itself a link.** The builder forges into its target. Result: own BUILT, no line, PLANNED → **COMPLETE**.
  3. **`results/completed` is a link to another disk** (an archive layout an operator could plausibly choose). The builder forges `completed/issue_ARCH` into **COMPLETE** through it. That is enough for a dependent's `Depends on` gate (`template/src/pdca_harness/cli.py:1167`, via `find_bundle`, `config.py:545-562`).

  **The patch's own refusal can leave such a link behind.** In a chain I reproduced, Do #1 swaps a sibling's `SUMMARY.md` for a link to an identical copy. Do #1 is refused and the sibling named, correctly. A check by hand finds the sibling's state unchanged (AWAITING_SIGNOFF → AWAITING_SIGNOFF), and `docs/04-do.md:1018` never says to look for links. Every later unconfined Do is then blind to that file: Do #2 writes through the link and reaches BUILT with no line, and the sibling reads COMPLETE.

  **Why this is a conformance gap, not a design choice.** The brief's fail-closed rule says anything the driver "cannot show identical to launch counts as changed". The new doc text promises "What the driver cannot read whole is never taken for unchanged" (`docs/04-do.md:998`). A link's target is neither read nor shown identical.

  **Fix (within the brief's no-follow walk):**
  - For a link to a non-directory, also record the identity of the file it leads to, as `_dir_id` already does for #1089 (`leaves.py:4655-4657`).
  - Treat a link to a directory, or one that cannot be resolved, as not recordable: `_Unwalked`, refused before launch, as the search-but-not-list case is.
  - Add a cell for "pre-existing link in a sibling, builder writes through it".
  - State the rule in docs 04.

## Attempted, could not refute

- **The red→green evidence holds.** I re-ran the new module locally on the patched tree: 33/33 pass. With the `leaves.py` hunks reverted (copy in `scratch/red`), 28 fail, every one an assertion failure, none a load failure. The 5 that pass both ways are the cells labelled "control" (`AConfinedDoWalksNothing` and three in `NothingOutsideTouched`). This matches `gate-logs/C4-verify.log`.
  - The cells drive `driver.advance`, so they reach production `_do_build_launch` and `_after_builder` (`leaves.py:7354`, `:7414`). Cell (f) fakes only `_invoke`, so the real retry wrapper runs. There is no parallel re-implementation.
  - The one red in `test_builder_sandbox` is only the tuple-arity change. It is not evidence about the defect, but nothing else rests on it.
- **Rewrite with the mtime restored:** caught, because ctime is recorded.
- **Write through a hard link:** caught, because the inode is shared and its ctime moves.
- **Swapping our own bundle with a sibling:** caught; the sibling's path gets a new inode.
- **chmod, forge, chmod back on a closed directory:** caught by the ctime change.
- **Create then delete under the root:** leaves nothing to forge.
- **The parent-directory filter at `leaves.py:6936-6943` hiding a change:** it can't. Every entry found is named, or has a named descendant, so `strayed` is non-empty whenever anything differs.
- **`_siblings_changed` raising outside its `try`:** it can't. Every index into `now`/`was` is guarded by the `found` status.
- **Exit 0 with no `patch.diff`:** still refused. `refuse_with` is checked before the no-patch branch (`leaves.py:4308-4311`).
- **The driver refusing itself in a serial run:** it doesn't. The output base lies beside the instance root (`leaves.py:3384-3387`), claims live under `process_dir` (`drive_claim.py:36-39`), and the post-record writes (`_record_loop_attempt`, `leaves.py:7314`) go into this Do's own bundle, which the walk skips.
- **`bundle_root` resolution:** every CLI and flow path builds `d` with `cfg.bundle(...)` under the root, including `--rehearse` through `PDCA_BUNDLE_ROOT` (`cli.py:441`). So the new "bundle not under the root → refuse" branch does not bite a supported path.

## Note (not a new finding)

- The brief (`brief.md:50`) itself reserves a sign-off decision: whether documenting the `lanes > 1` false positive (`docs/04-do.md:1019-1024`, `template/pdca.toml.jinja:43-48`) is enough. The patch documents it as asked. That decision belongs to the human per the brief and is likely among the deferred findings already, so I have not re-tagged it here.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review: issue_1038 (unconfined builder, sibling-bundle forgery)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. Every line cited is on the patched target at `$PDCA_TARGET`.

## Verdict

**Clean on correctness.** I found no bug that needs a fix in this PR, and nothing here needs a human. I checked these areas:

- **The driver's own writes don't refuse its own Do.** The Do output directory is `<instance>.pdca-do`, beside the instance root (`template/src/pdca_harness/leaves.py:3384-3387`). Drive claims live under `process_dir` (`template/src/pdca_harness/drive_claim.py:36`, `:85`). The lane's launch record lies beside the lane. The chain check uses `_dir_id`, which has no mtime (`leaves.py:4645-4657`). So with `lanes = 1`, nothing the driver writes lands under the bundle root outside `d` between the record and the final check.
- **Each sibling line names the right bundle and status.** I traced the `parents` / `groups` logic (`leaves.py:6936-6963`) for four cases:
  - a forged file in a PLANNED sibling: named as that bundle, "changed";
  - a new `completed/issue_N/…`: named as the archive, not as `completed`;
  - a removed `completed/`: named;
  - a sibling replaced by a new directory or a link: "was replaced", found through `found.get(key)` even when the directory's own entry is held back from `groups`.
- **Each finding is reported once and the Do is refused on every path.**
  - The check before a retry passes the launch's own `watch` record (`leaves.py:7354-7356`), not the empty `unconfined` argument.
  - `outside` keeps the final callsite from printing the same lines twice (`:7414-7415`).
  - The failed-builder and raised-builder paths still print the lines, because they are printed inside `_siblings_changed`.
  - Sibling findings keep their own refusal text at both callsites (`:7428-7437`, `:7478-7485`), never the git wording.
- **The `_lstat_id` change keeps old behaviour.** It adds two keyword arguments with defaults (`leaves.py:4622-4636`), so existing callers get the same 5-tuple. The one test that unpacks `_after_builder` was updated (`template/tests/test_builder_sandbox.py:1336-1342`).
- **The tests can fail.** In `gate-logs/C4-verify.log`, 28 of the 33 new cells fail with the production change reverted. The 5 that pass are the controls: (e), the listable-but-not-searchable sibling, and the two confined-family cells (`template/tests/test_unconfined_sibling_bundles.py:820`, `:826`), which now pin "confined Do → no walk". T3 ran the full driver suite: 3892 tests, OK.
- **Template and docs change together.** The behaviour change is described in `template/pdca.toml.jinja` (`[driver].lanes` and `sandbox` comments), `docs/09-configuration-reference.md` and `docs/04-do.md`.

## Advisory notes (P3, not gating, no NEEDS-HUMAN)

- `template/src/pdca_harness/leaves.py:7414-7415`: **after a `_RetryHalt` from a cause other than a sibling, the final check walks the whole bundle root again for nothing.**
  - The causes are `between` with no sibling change, `hold.before_retry`, `unseeded` or `unfresh` (`:7360-7374`).
  - The check before the retry (`:7354`) has just walked the root clean, and no builder ran since. Yet `outside` is empty, so `watch=None if outside else watch` passes the record and the root is walked a second time.
  - That costs one full walk. Worse, if another shell writes a sibling between the two walks, its lines are printed, but the refusal text still says "the bundle could not be shown to read as it did at launch".
  - Fix: clear `watch` once the check before a retry has walked clean and raises, for example with a `walked` flag beside `outside`. The Do is refused anyway, so this is cosmetic and efficiency only.
- `template/src/pdca_harness/leaves.py:6720` with `:6776`: **`_closed` adds an `lstat(p/..)` for every directory on every walk.**
  - Each unconfined Do walks at launch, before each retry and at the end. Each walk visits every archived bundle under `completed/` with no bound, and each directory costs an extra `lstat`.
  - The brief accepts a walk proportional to the entry count. This only notes that cost grows with archive history. An `os.access(p, os.X_OK)` pre-check would not be equivalent: it misses the ACL/LSM case that `_Unwalked` must catch. So I propose no change, only a note in case slow Do launches are reported on large instances.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — Make the audit fail closed on partial reads and avoid blaming the builder for a mixed launch snapshot — an interrupted listing let Do reach BUILT with a new sibling unnamed, and a pre-launch operator write falsely refused an otherwise unchanged Do (`template/src/pdca_harness/leaves.py:6786`, `template/src/pdca_harness/leaves.py:6814`).
- [ ] T5 Judgment — Confirm prior-art coverage for the remaining changed paths — Plan records merged and closed-unmerged searches for `leaves.py` and two untouched files, but the one-commit snapshot has no upstream history or PR refs to settle coverage for the docs, template, or tests (`brief.md:64`, `template/pdca.toml.jinja:44`).
- [ ] Validation — fitness-to-purpose — Decide whether operator review and documented serial operation are sufficient — a flagged sibling can still read COMPLETE, and legitimate writes from parallel unconfined lanes can exhaust the wave's pass budget (`docs/04-do.md:1017`, `docs/04-do.md:1019`, `docs/04-do.md:1025`).
- [ ] **A symlink that already stands under the bundle root hides its target, so a forgery written through it is accepted with no line.** Where:
- [ ] **The goal and the Supersedes text claim more than the design detects.** The Goal says "no forged or tampered sibling goes unreported". The new docs bullet says "The forgery is now detected". The walk, however, only runs while the driver is alive, between launch and `_after_builder`. The residuals in the same docs section apply to siblings as well. `docs/04-do.md:919` says: "A process the builder leaves running can plant or change a file after the last check." `docs/04-do.md:920-923` covers a `kill -9` of the driver, after which no check runs. An unconfined builder can fork a background writer that forges a sibling after the final walk, and the Do then reads BUILT with no line printed. The brief's Scope says to "say what is now detected and what is not", but it never names these two gaps. The planner should narrow the Goal to "changes made before the builder's stop is observed" and require the rewritten docs bullet to keep the lingering-process and `kill -9` residuals for siblings explicitly.
- [ ] **With `[driver].lanes > 1`, the "accepted false positive" becomes a refusal every time.** `config.py:314-317` and `:745-751` make in-driver lanes a supported setting. With it, other lanes' Do and Check beats write into sibling bundles while this builder runs. The brief accepts this ("including parallel lanes in the same wave"; Impact) on the grounds that "a refused Do costs a rebuild". In a wave of N ≥ 2 unconfined bundles, though, each rebuild overlaps the other lanes again, so the wave can refuse every time until `max_passes` runs out. For generic-family instances with lanes > 1, that is effectively option C (refuse unconfined Do), which the ruling rejected because it "breaks generic-family instances". No success-criterion cell covers it. The human should decide whether the driver should force lanes = 1 when a wave holds an unconfined builder, exclude paths its own lanes are writing, or leave this as documented behaviour. Whichever is chosen, a criterion cell should pin it down.
- [ ] **Case 48 ("Builder failed, raised, or was interrupted → the check still runs") has no criterion cell, and the code paths don't refuse there.** At the final callsite, `redirects` from `_after_builder` (`leaves.py:6475`) is only used when `err is None` (`:6530-6540`, `refuse_with=why`). When the builder failed (`:6555-6561`) or raised (`:6520-6529`), the builder's own error is re-raised and `redirects` is thrown away. So "refuse this Do and name every changed bundle" can only be met there if the naming line is printed inside the check itself, not through the refusal. Criteria (a)–(d) only use builders that succeed, and (f) only covers the retry halt. A Do could pass (a)–(g) and still say nothing about a sibling forged by a builder whose final attempt failed or was interrupted. Add a cell: a single-attempt builder that plants into a sibling and then exits non-zero (and one that raises) must still name the sibling on stderr.
- [ ] **The plan is anchored on a dependency that is not built yet.** `dependency-state.json` shows 1089 as `"state": "PLANNED"`. The brief tells Do to compare "beside 1089's aliasing check" and to follow "1089's rule". It cites `_after_builder :6079`, `:6419` and `:6475` on main `7bd3061`, which 1089 is said to change too. The ordering is declared correctly, but if 1089 is reworked or rejected, the composition slice points at code that does not exist. Also, the brief's own design (an `lstat` walk that never follows links, Design §2) already avoids aliased chains without 1089, so the dependency seems to be about avoiding textual merge conflicts, not about correctness. The human should confirm whether 1089 is a real prerequisite or only an ordering preference. If it is only ordering, record it as `Conflicts with` / ordering, so a stalled 1089 does not block a sev:critical, P1 fix.
- [ ] **The refusal plumbing is not fixed, and the obvious route mislabels the finding.** `_after_builder` returns `(changed, linked)`, which both callsites turn into git-specific refusal text: "what tells git where a repository and its settings are … changed" (`leaves.py:6487-6489`, `:6535-6538`). The Design says to refuse "the way `_git_redirects`' findings refuse copy-in", but asks for its own wording ("its state must not be trusted", "check it by hand"). Criterion (a) asserts on stderr text, so if Do adds sibling paths to the `changed` list, the refusal will describe a sibling forgery as a git redirect. The brief should say that sibling findings travel on their own channel (a separate return value or a separate `why`) and keep their own refusal text, at both callsites and in the `_RetryHalt` `why` chain.
- [ ] T5 Judgment — Decide whether documenting `[driver].lanes = 1` is enough — two overlapping unconfined lanes both refused on legitimate driver writes in the review run, while both completed Do serially (docs/04-do.md:1003).
- [ ] `template/src/pdca_harness/leaves.py:6718` vs `template/src/pdca_harness/config.py:559-561` (reproduced): **a symlinked `completed/` is never walked, though the harness reads archives through it.**
- [ ] `template/src/pdca_harness/flow.py:1037-1039`: **the brief's own sign-off item, `lanes > 1`.**
- [ ] The brief asks for this decision at sign-off (Cases, `lanes > 1`). With `[driver].lanes > 1` and two or more unconfined bundles in one wave, each Do sees the others' legitimate writes, and the wave is refused on every pass until `max_passes`. The patch documents this, as the ruling decided. It does not enforce `lanes = 1` and does not exclude lane bundles. The docs are at `docs/04-do.md:1004-1008`, and every sibling line carries the advice through `_SIBLINGS_SERIAL` (`leaves.py:6676-6678`). Confirm that documenting it is enough for generic-family instances running at `lanes > 1`.
- [ ] C3 Change — Decide whether to narrow the guarantee to hosts with reliable metadata change times and builders with the driver’s access rights. The Windows install is documented, but its creation-time metadata does not establish that a sibling is unchanged, and the patch introduces an elevated-builder exception beyond the two Plan residuals (`template/README.md.jinja:21`, `template/src/pdca_harness/leaves.py:4636`, `docs/04-do.md:1006`).
- [ ] T5 Judgment — Decide whether documentation is enough for users of parallel unconfined Do. Legitimate writes in other lanes can repeatedly refuse the whole wave until `max_passes`, and the CLI and environment can override the serialized config (`docs/04-do.md:1011`, `template/src/pdca_harness/config.py:750`, `template/src/pdca_harness/cli.py:188`).
- [ ] **A symlinked `completed/`, or a sibling bundle that is a symlink to a directory outside the root, is never walked, so a forgery through it goes unseen.** `template/src/pdca_harness/leaves.py:6779-6785` records a link by `lstat` and only goes into `S_ISDIR` entries. But the rest of the harness reads these links as bundles:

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
- Iteration delta (if iterating): Auto-iterate (round 3): rebuilding for the implementation-level findings — C5 Causal adequacy — Make the audit fail closed on partial reads and avoid blaming the builder for a mixed launch snapshot — an interrupted listing let Do reach BUILT with a new sibling unnamed, and a pre-launch operator write falsely refused an otherwise unchanged Do (`template/src/pdca_harness/leaves.py:6786`, `template/src/pdca_harness/leaves.py:6814`).; **A symlink that already stands under the bundle root hides its target, so a forgery written through it is accepted with no line.** Where:. Deferred, not addressed here: 6 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-10

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 5 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
