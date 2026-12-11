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

Review of #1038 — detect and report changes to sibling bundles during unconfined Do, and refuse that Do without undoing sibling writes.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | Option A defines a testable refusal and reporting boundary for unconfined Do, including retries and failed builders, without authorizing any cleanup in siblings (`brief.md:11`, `brief.md:40`). |
| C2 Reproduction (red pre-fix) | PASS | With only the production fix stashed, the supplied driver regression ran and failed because no `DoRefused` was raised for the sibling write (`template/tests/test_unconfined_sibling_bundles.py:388`, `template/tests/test_unconfined_sibling_bundles.py:331`). |
| C3 Change | NEEDS-HUMAN | Confirm that pre-existing directory symlinks may block every unconfined Do before launch — a deployment with an unchanged linked `completed/` must change its archive layout to keep using unconfined Do (`template/src/pdca_harness/leaves.py:6922`, `template/tests/test_unconfined_sibling_bundles.py:977`). |
| C4 Verification (red→green) | PASS | With production stashed, 39 of the 45 sibling regression cases failed on assertions. With production restored, the expanded run of 304 tests had no failures and two skips (`template/tests/test_unconfined_sibling_bundles.py:388`, `gate-logs/C4-verify.log:25`, `gate-logs/C4-verify.log:655`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Make the final audit refuse a snapshot that goes stale before the walk ends — creating or editing a benign note in an already-scanned sibling let Do reach `BUILT` without warning, despite the documented fail-closed boundary (`template/src/pdca_harness/leaves.py:6887`, `template/src/pdca_harness/leaves.py:7021`, `docs/04-do.md:1021`). |
| T1 Structure | PASS | Refusal remains a deterministic driver decision before copy-in, with a separate retry refusal and no changes to the state model or publish path (`template/src/pdca_harness/leaves.py:7462`, `template/src/pdca_harness/leaves.py:7595`). |
| T2 Shape | PASS | Docs lint, the 76-page render, link and ADR audits, and six checker tests passed locally. The template and config reference both explain the parallel-lane restriction (`template/pdca.toml.jinja:44`, `docs/09-configuration-reference.md:47`, `gate-logs/T2-docs.log:14`, `gate-logs/host-ci-docs.log:13`). |
| T3 Runtime | PASS | The frozen render/update and offline suites passed. Both local reruns failed only the optional real-bwrap check, which also failed with the production fix stashed (`gate-logs/T3-suite.log:83`, `gate-logs/T3-suite.log:3868`, `template/tests/test_leaf_sandbox_install.py:1299`). |
| T4 Contribution | N/A | Contribution artifacts are absent by design at Check. The substantive T4 audit is required at publish (`check-gates.json:101`, `gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN | Confirm that serial-run guidance is sufficient when legitimate parallel writes can exhaust `max_passes`, and close prior-art coverage for the changed paths not covered in the brief (`docs/04-do.md:1037`, `brief.md:64`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether reporting without repair or a hold is sufficient — a named sibling may still read `COMPLETE` until checked by hand, and post-check changes or a killed driver can leave no warning (`docs/04-do.md:1034`, `docs/04-do.md:1043`). |

**C5 evidence.** I exercised the production driver with benign, precisely timed operator writes during its final walk. Adding a root-level note after the root listing, adding a note in an already-scanned sibling, and editing an existing note there each left the note changed and Do `BUILT`, with no untrusted-state line. The in-place edit also left the sibling directory's ctime unchanged. The walk checks a directory when it finishes that directory, then moves on, and the final chain check does not revalidate the entries already read (`template/src/pdca_harness/leaves.py:6887`, `template/src/pdca_harness/leaves.py:7021`, `template/src/pdca_harness/leaves.py:4645`). Add a regression for a change after the earlier subtree has been scanned. The production-import gate confirms the supplied suite imports `pdca_harness`, not that this timing is covered (`gate-logs/C5-prod-path.log:10`, `template/tests/test_unconfined_sibling_bundles.py:54`).

**Prior art.** The brief records both merged-history and closed-unmerged searches by path for `leaves.py`, `state.py`, and `drive_claim.py`. Of the changed paths, that covers `leaves.py`. The brief does not show searches for the two changed docs, the rendered config template, or the three changed test paths. The review target has one synthetic commit and no remote, so the actual merged and closed/rejected history cannot be independently corroborated from the supplied inputs (`brief.md:64`).

**Runtime host caveat.** Both local suites reached the one optional host test and rejected the installed `bwrap`, which this runner exposes as owned by `nobody`, not root. The same isolated test failed pre-fix, so that is not a patch regression. The synthetic review checkout also lacks release tags, so the local update fixture skipped. The frozen run actually exercised the update cases (`template/src/pdca_harness/leaves.py:673`, `template/tests/test_leaf_sandbox_install.py:1293`, `tests/test_update_compat.py:248`, `gate-logs/T3-suite.log:66`).

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue_1038 (unconfined-builder-sibling-bundle-forgery), round 4

Inputs: `patch.diff`, `brief.md`, `check-gates.json`, `gate-logs/`. Grounded on `$PDCA_TARGET` (the patch is applied there). I ran every probe under a scratch TMPDIR, as uid 1000, so the cells that skip as root did run.

## Evidence: re-run, and it holds

- C4 holds up. `gate-logs/C4-verify.log` shows 39 of 45 new cells red on the base, all as assertion failures (not load errors). The 6 that pass are the 6 marked "control". I re-ran `tests.test_unconfined_sibling_bundles` on the patched target: 45/45 green. The extra red in `test_builder_sandbox.py:1336` comes only from the tuple-arity change, and the gate verdict does not rest on it.
- The tests reach production code: they go through `driver.advance`, with only `_invoke_leaf_resilient` / `_invoke` and OS calls faked. I also mutated production in a scratch copy, and each change turned cells red:
  - `_SIBLING_TRIES = 1` (`leaves.py:6695`): 4 red.
  - ctime dropped from identities (`:6876`): 7 red.
  - the per-directory post-read `held(...)` disabled (`:6887`): 2 red.
  - the after-walk chain check removed (`:7021`): 2 red.

  So these cells can fail for the right reason. They are not tautologies.

## Refutation attempts that did not land

- I looked for a driver write under the bundle root while the builder runs with `lanes = 1`, which would refuse every Do. I found none:
  - claims live under `process_dir` (`drive_claim.py:85`);
  - the output directory sits beside the instance (`leaves.py:3385`);
  - lanes are the only threads (`flow.py:1037`).
- These all changed an identity the walk compares, and each was caught:
  - a rewrite that restores size and mtime (ctime);
  - a write through a hard link or a link to a file (`_led_to`);
  - a sibling renamed away and back during the check;
  - a swap of two siblings;
  - a new `completed/` holding a new archive.
- The retry path keys on `watch`, not on the `""` argument (`:7462`), and does not name a sibling twice (`:7523`).
- On the (h) paths, the sibling line is printed inside the check. The builder's own error still propagates.
- No template twin drifted. `template/docs/` has no copy of docs 04 or 09, and `pdca.toml.jinja` carries the new comments.

## Findings

- NEEDS-HUMAN [human] — `template/src/pdca_harness/leaves.py:6922`, `:6777`, `:6865` (also `docs/04-do.md:1000-1012`). The patch refuses every unconfined Do before launch while certain shapes stand anywhere under the bundle root outside this bundle. This goes beyond the Plan:
  - Brief Design §2 says unreadable entries are "recorded as unreadable, together with their own identity".
  - Brief Cases say "same identity after → no finding".
  - Brief (e) says "one unreadable sibling never blocks every Do".

  Concrete cases, verified: each of these refuses every unconfined Do, on every pass, until someone changes the tree.
  - A `results/completed` that is a symlink to another disk. `config.py:551` calls `completed/` "a manual archive convention", and the cell `test_an_archive_that_is_a_link_to_a_directory_refuses_before_launch` pins this as intended.
  - A single `loop -> loop` symlink inside any archived bundle. My probe was refused before launch, and so was the next Do.

  The documented remedy for a linked `completed/` is a bind mount, which needs root. For such an instance this is option C in effect, and option C was ruled out at Plan because it "breaks generic-family instances on `copier update`".

  Some of these shapes do have to refuse, because recording them alone would let a forgery through: a directory you can search but not list, and a link into an unsearchable directory. A looping link does not need to: like `_DANGLING`, it could be recorded as a terminal marker, and any change that makes it resolve would then differ. The human should confirm, or narrow, which shapes refuse at launch.
- NEEDS-HUMAN [impl] — `template/src/pdca_harness/leaves.py:6744-6746` (P3, test gap). Nothing tests the fail-closed branch in `_closed` for a refused search that the mode does not explain (an ACL deny or a security module). I replaced the branch with `if False:`, which treats any refused directory as closed and compares it by its own identity only. All 45 cells stayed green; the rubric says "a test must be able to fail".

  A one-cell fix, verified both ways: set the sibling to `0o755`, then `self._refused_before_launch(lambda: _forge(self.sib), _Faults(lstat_at=Path(os.path.join(self.sib, os.pardir)), err=errno.EACCES))`, and assert that the sibling and `"mode does not"` appear in the refusal. It passes on the patch and fails under the mutation ("the builder was started").
- NEEDS-HUMAN [human] — `template/src/pdca_harness/leaves.py:6872` (`if sub == own: continue`). This is pre-existing and outside the brief's scope, which excludes "this Do's own bundle directory and what is under it"; it needs a follow-up issue, not an in-PR fix. The walk leaves out this Do's bundle by its path, and the brief asks for that.

  The case: the builder moves its own bundle aside and puts a symlink to a PLANNED sibling (or an archived bundle) in its place. #920's own-bundle audit refuses the Do. But on the way out, the driver writes into the aliased sibling: the put-back rewrites `loop-telemetry.json` there, and the error capture writes `build.error.log`. Afterwards the sibling holds `['brief.md', 'build.error.log', 'loop-telemetry.json']`, and no line names it.

  `loop-telemetry.json` is driver-owned (`state.py:253`). It records which builder family ran (`leaves.py:9725`), and that choice drives the cross-family reviewer. I reproduced the same result on the base with the patch reversed, so #1038 neither causes this nor claims to cover it. It is a hole in #920's own-bundle domain, next to the line where this patch stops looking.

Attempted to refute the red→green evidence, the core detection (content, links, archives, new directories, moves, retries, failed or raised builders) and the template-in-step rule. I could not. The open items are the scope and fitness question above, one untested branch, and one pre-existing out-of-scope hole.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue 1038 (unconfined builder, sibling bundles)

Scope: `patch.diff`, read against the target at `$PDCA_TARGET`. I checked two things: correctness bugs the patch introduces, and reuse, simplification or efficiency. I found **no correctness defect, and none of my findings needs a human (no NEEDS-HUMAN item).** The two bullets at the end are P3 cleanups; neither blocks.

What I checked and found sound:
- **Launch-record placement and cleanup.** `_sibling_record` runs inside the pre-launch `try`. A refusal there drops the output directory (`template/src/pdca_harness/leaves.py:7439`) before the attempt is counted. Nothing the driver writes between the record and the spawn lies under the bundle root. Claims live in `process_dir` (`template/src/pdca_harness/drive_claim.py:84-85`), the output base sits beside the instance (`leaves.py:3384-3387`), and lanes sit beside the target, so a confined or clean unconfined Do sees no self-inflicted difference.
- **Return channel.** The sibling list travels on its own, as `_after_builder`'s third value (`leaves.py:7107`), at both callsites. The refusal text is joined with the git text and never uses the git wording (`leaves.py:7536-7545`, `:7586-7593`). `_bring_in` honours `refuse_with` before its `no_patch` branch (`leaves.py:4308-4310`), so a run with a sibling finding and no patch is still refused.
- **Retry path.** The retry check keys on `watch`, not on the empty `unconfined` argument (`leaves.py:7462-7467`). `outside` suppresses a second naming once the builder stops (`leaves.py:7523`), which the cell at `template/tests/test_unconfined_sibling_bundles.py:687-688` pins.
- **"Never raises."** In `_siblings_changed`, the grouping and status code after the `try` (`leaves.py:7034-7069`) only indexes `now[...]` and `was[...]` for keys the found-set construction guarantees. A `completed/` that was made or changed is folded into its archive's line, so this `finally`-path call cannot mask the builder's own error.
- **Tests can fail.** The C4 log shows 39 of 45 cells red with the production hunks reverted. The 6 that pass are the controls and the confined-family cells, as expected. Cells (a)–(h) assert on bundle files, `state.state`, the raised type and stderr text. The confined cells pin "no walk" (`test_unconfined_sibling_bundles.py:1005-1025`), and the root-only cells skip when run as root.
- **Other test edits.** The `test_difficulty_routing.py` move under `results/` follows from the new "bundle must lie under the bundle root" refusal for an unconfined Do. That refusal does not narrow a real path: flow already refuses bundles outside the root (`template/src/pdca_harness/flow.py:3536`). The tuple update in `test_builder_sandbox.py` follows the new arity.

Findings (advisory, P3, no human decision needed):

- `template/src/pdca_harness/leaves.py:6761` and `:6813` (simplification): the patch builds the same 6-field identity, `(dev, ino, mode, size, mtime_ns, ctime_ns)`, from a `stat_result` in three places. Two are written out by hand (`_led_to` and `_sibling_walk.read`), and the third is `_lstat_id(..., ctime=True)` (`leaves.py:4635`). If one copy later changes (say a field is added) and the others don't, a link's target or the root would compare differently from every other entry, a quiet mismatch. Fix: factor out a small `_ident(st, ctime=True)` helper and have `_lstat_id` and both call sites use it.
- `template/src/pdca_harness/leaves.py:7523` (efficiency, minor): `watch=None if outside else watch` skips the final walk only when the retry check halted on siblings. When the halt came from `between`, `hold.before_retry`, the seed or the TMPDIR, the retry check has already walked the root clean with no builder running since. Even so, the `finally` walks the whole bundle root again, and any result it finds is thrown away, because the `_RetryHalt` handler reads only `outside`. This costs one extra full walk per halted Do and doesn't change the outcome. It could key on "a retry check ran" rather than on `outside`, but it's harmless as it stands.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C3 Change — Confirm that pre-existing directory symlinks may block every unconfined Do before launch — a deployment with an unchanged linked `completed/` must change its archive layout to keep using unconfined Do (`template/src/pdca_harness/leaves.py:6922`, `template/tests/test_unconfined_sibling_bundles.py:977`).
- [ ] C5 Causal adequacy — Make the final audit refuse a snapshot that goes stale before the walk ends — creating or editing a benign note in an already-scanned sibling let Do reach `BUILT` without warning, despite the documented fail-closed boundary (`template/src/pdca_harness/leaves.py:6887`, `template/src/pdca_harness/leaves.py:7021`, `docs/04-do.md:1021`).
- [ ] T5 Judgment — Confirm that serial-run guidance is sufficient when legitimate parallel writes can exhaust `max_passes`, and close prior-art coverage for the changed paths not covered in the brief (`docs/04-do.md:1037`, `brief.md:64`).
- [ ] Validation — fitness-to-purpose — Decide whether reporting without repair or a hold is sufficient — a named sibling may still read `COMPLETE` until checked by hand, and post-check changes or a killed driver can leave no warning (`docs/04-do.md:1034`, `docs/04-do.md:1043`).
- [ ] `template/src/pdca_harness/leaves.py:6922`, `:6777`, `:6865` (also `docs/04-do.md:1000-1012`). The patch refuses every unconfined Do before launch while certain shapes stand anywhere under the bundle root outside this bundle. This goes beyond the Plan:
- [ ] `template/src/pdca_harness/leaves.py:6744-6746` (P3, test gap). Nothing tests the fail-closed branch in `_closed` for a refused search that the mode does not explain (an ACL deny or a security module). I replaced the branch with `if False:`, which treats any refused directory as closed and compares it by its own identity only. All 45 cells stayed green; the rubric says "a test must be able to fail".
- [ ] `template/src/pdca_harness/leaves.py:6872` (`if sub == own: continue`). This is pre-existing and outside the brief's scope, which excludes "this Do's own bundle directory and what is under it"; it needs a follow-up issue, not an in-PR fix. The walk leaves out this Do's bundle by its path, and the brief asks for that.
- [ ] **The goal and the Supersedes text claim more than the design detects.** The Goal says "no forged or tampered sibling goes unreported". The new docs bullet says "The forgery is now detected". The walk, however, only runs while the driver is alive, between launch and `_after_builder`. The residuals in the same docs section apply to siblings as well. `docs/04-do.md:919` says: "A process the builder leaves running can plant or change a file after the last check." `docs/04-do.md:920-923` covers a `kill -9` of the driver, after which no check runs. An unconfined builder can fork a background writer that forges a sibling after the final walk, and the Do then reads BUILT with no line printed. The brief's Scope says to "say what is now detected and what is not", but it never names these two gaps. The planner should narrow the Goal to "changes made before the builder's stop is observed" and require the rewritten docs bullet to keep the lingering-process and `kill -9` residuals for siblings explicitly.
- [ ] **With `[driver].lanes > 1`, the "accepted false positive" becomes a refusal every time.** `config.py:314-317` and `:745-751` make in-driver lanes a supported setting. With it, other lanes' Do and Check beats write into sibling bundles while this builder runs. The brief accepts this ("including parallel lanes in the same wave"; Impact) on the grounds that "a refused Do costs a rebuild". In a wave of N ≥ 2 unconfined bundles, though, each rebuild overlaps the other lanes again, so the wave can refuse every time until `max_passes` runs out. For generic-family instances with lanes > 1, that is effectively option C (refuse unconfined Do), which the ruling rejected because it "breaks generic-family instances". No success-criterion cell covers it. The human should decide whether the driver should force lanes = 1 when a wave holds an unconfined builder, exclude paths its own lanes are writing, or leave this as documented behaviour. Whichever is chosen, a criterion cell should pin it down.
- [ ] **Case 48 ("Builder failed, raised, or was interrupted → the check still runs") has no criterion cell, and the code paths don't refuse there.** At the final callsite, `redirects` from `_after_builder` (`leaves.py:6475`) is only used when `err is None` (`:6530-6540`, `refuse_with=why`). When the builder failed (`:6555-6561`) or raised (`:6520-6529`), the builder's own error is re-raised and `redirects` is thrown away. So "refuse this Do and name every changed bundle" can only be met there if the naming line is printed inside the check itself, not through the refusal. Criteria (a)–(d) only use builders that succeed, and (f) only covers the retry halt. A Do could pass (a)–(g) and still say nothing about a sibling forged by a builder whose final attempt failed or was interrupted. Add a cell: a single-attempt builder that plants into a sibling and then exits non-zero (and one that raises) must still name the sibling on stderr.
- [ ] **The plan is anchored on a dependency that is not built yet.** `dependency-state.json` shows 1089 as `"state": "PLANNED"`. The brief tells Do to compare "beside 1089's aliasing check" and to follow "1089's rule". It cites `_after_builder :6079`, `:6419` and `:6475` on main `7bd3061`, which 1089 is said to change too. The ordering is declared correctly, but if 1089 is reworked or rejected, the composition slice points at code that does not exist. Also, the brief's own design (an `lstat` walk that never follows links, Design §2) already avoids aliased chains without 1089, so the dependency seems to be about avoiding textual merge conflicts, not about correctness. The human should confirm whether 1089 is a real prerequisite or only an ordering preference. If it is only ordering, record it as `Conflicts with` / ordering, so a stalled 1089 does not block a sev:critical, P1 fix.
- [ ] **The refusal plumbing is not fixed, and the obvious route mislabels the finding.** `_after_builder` returns `(changed, linked)`, which both callsites turn into git-specific refusal text: "what tells git where a repository and its settings are … changed" (`leaves.py:6487-6489`, `:6535-6538`). The Design says to refuse "the way `_git_redirects`' findings refuse copy-in", but asks for its own wording ("its state must not be trusted", "check it by hand"). Criterion (a) asserts on stderr text, so if Do adds sibling paths to the `changed` list, the refusal will describe a sibling forgery as a git redirect. The brief should say that sibling findings travel on their own channel (a separate return value or a separate `why`) and keep their own refusal text, at both callsites and in the `_RetryHalt` `why` chain.
- [ ] size backstop — this slice is behaving oversized: 3 round(s) already spent (threshold 3). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [ ] T5 Judgment — Decide whether documenting `[driver].lanes = 1` is enough — two overlapping unconfined lanes both refused on legitimate driver writes in the review run, while both completed Do serially (docs/04-do.md:1003).
- [ ] `template/src/pdca_harness/leaves.py:6718` vs `template/src/pdca_harness/config.py:559-561` (reproduced): **a symlinked `completed/` is never walked, though the harness reads archives through it.**
- [ ] `template/src/pdca_harness/flow.py:1037-1039`: **the brief's own sign-off item, `lanes > 1`.**
- [ ] The brief asks for this decision at sign-off (Cases, `lanes > 1`). With `[driver].lanes > 1` and two or more unconfined bundles in one wave, each Do sees the others' legitimate writes, and the wave is refused on every pass until `max_passes`. The patch documents this, as the ruling decided. It does not enforce `lanes = 1` and does not exclude lane bundles. The docs are at `docs/04-do.md:1004-1008`, and every sibling line carries the advice through `_SIBLINGS_SERIAL` (`leaves.py:6676-6678`). Confirm that documenting it is enough for generic-family instances running at `lanes > 1`.
- [ ] C3 Change — Decide whether to narrow the guarantee to hosts with reliable metadata change times and builders with the driver’s access rights. The Windows install is documented, but its creation-time metadata does not establish that a sibling is unchanged, and the patch introduces an elevated-builder exception beyond the two Plan residuals (`template/README.md.jinja:21`, `template/src/pdca_harness/leaves.py:4636`, `docs/04-do.md:1006`).
- [ ] T5 Judgment — Decide whether documentation is enough for users of parallel unconfined Do. Legitimate writes in other lanes can repeatedly refuse the whole wave until `max_passes`, and the CLI and environment can override the serialized config (`docs/04-do.md:1011`, `template/src/pdca_harness/config.py:750`, `template/src/pdca_harness/cli.py:188`).
- [ ] **A symlinked `completed/`, or a sibling bundle that is a symlink to a directory outside the root, is never walked, so a forgery through it goes unseen.** `template/src/pdca_harness/leaves.py:6779-6785` records a link by `lstat` and only goes into `S_ISDIR` entries. But the rest of the harness reads these links as bundles:
- [ ] T5 Judgment — Confirm prior-art coverage for the remaining changed paths — Plan records merged and closed-unmerged searches for `leaves.py` and two untouched files, but the one-commit snapshot has no upstream history or PR refs to settle coverage for the docs, template, or tests (`brief.md:64`, `template/pdca.toml.jinja:44`).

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
- Iteration delta (if iterating): Human (sign-off 2026-12-10): rebuild to fix the implementation issues only; no new scope or hardening beyond these. - C5: the final audit must not accept a snapshot that goes stale before the walk ends — a create/edit of a file in an already-scanned sibling during the final walk let Do reach BUILT unnamed (leaves.py:6887, :7021; docs/04-do.md:1021). Either catch it or make the docs claim match what is detected; add a regression cell for a change after an earlier subtree was scanned. - Test gap: add a cell for the `_closed` fail-closed branch (refused search the mode does not explain, e.g. ACL/LSM deny) — leaves.py:6744-6746; replacing it with `if False:` currently leaves all 45 cells green.
- By / date: Eduard Ralph / 2026-12-10

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 5 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
