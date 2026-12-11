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

Review of #1038 — detect and name sibling-bundle changes made during unconfined Do runs, and refuse that Do without touching other bundles.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines a falsifiable detect-and-refuse boundary covering archived bundles, retries and audit errors, with no sibling repair or new state (brief.md:11, brief.md:40, brief.md:54). |
| C2 Reproduction (red pre-fix) | PASS | With the production fix stashed, 14 of 16 tests failed on behavior, including the forged-sibling case that reached copy-in instead of refusing (template/tests/test_unconfined_sibling_bundles.py:178, :220). |
| C3 Change | PASS | The change stays within the approved flag-and-refuse scope. Confined launches skip the audit, and the sibling check does not alter sibling state, scheduling or evidence (template/src/pdca_harness/leaves.py:7147, :6812, :7327). |
| C4 Verification (red→green) | PASS | Restoring the fix made all 16 sibling tests and all 73 builder-sandbox tests pass independently. The frozen gate also shows the behavioral red and green legs (gate-logs/C4-verify.log:10, :97, :264). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Make an incomplete audit refuse Do — injected root metadata EIO and mid-scan sibling EIO each let Do reach BUILT without warning, violating fail-closed behavior (template/src/pdca_harness/leaves.py:6700, :6708, :6768). |
| T1 Structure | PASS | The driver keeps sibling findings separate from git findings and checks them deterministically before retry or copy-in, including a final check on builder failure (template/src/pdca_harness/leaves.py:7205, :7256, :7327). |
| T2 Shape | PASS | Independent docs lint, the 76-page render and internal-link audit, all six checker tests, and both base-side checkers passed (gate-logs/T2-docs.log:11, gate-logs/host-ci-docs.log:11). |
| T3 Runtime | PASS | Frozen render/update and driver suites passed. The local driver rerun had one host-only bwrap failure that also reproduced on the pre-fix base (gate-logs/T3-suite.log:67, :83, :3869, template/tests/test_leaf_sandbox_install.py:1293). |
| T4 Contribution | N/A | Contribution artifacts are absent by design at Check. The gate defers the substantive audit to its required publish rerun (gate-logs/T4-contribution.log:10). |
| T5 Judgment | NEEDS-HUMAN | Decide whether documenting `[driver].lanes = 1` is enough — two overlapping unconfined lanes both refused on legitimate driver writes in the review run, while both completed Do serially (docs/04-do.md:1003). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Accept detection without repair and the stop/crash boundary? A named sibling can still read COMPLETE, and post-audit writes and writes left by a driver killed before auditing can go unreported (docs/04-do.md:1001, :1008). |

**C5 evidence.** I ran production `driver.advance` in the shipped test fixture with the patch applied. Injecting `EIO` into root `lstat` made `lexists` report false, so both snapshots appeared empty. In a separate run, letting the real sibling iterator yield one entry and then raise `EIO` on each walk made both snapshots appear identically unlisted. In both runs the builder was invoked once, reached `BUILT`, and emitted no sibling or root warning. This is distinct from the permitted unchanged mode-000 sibling case. Distinguish absence from root metadata errors and a permission-denied subtree from interrupted enumeration. Add regression cases that require refusal and a root diagnostic (template/src/pdca_harness/leaves.py:6699, :6706, template/tests/test_unconfined_sibling_bundles.py:364). The production-path scanner passed independently (gate-logs/C5-prod-path.log:10).

**T3 host caveat.** The local offline rerun executed 3,875 tests with one failure and 18 skips. The optional real-host bwrap test found the installed copy but the leaf trust check rejected it, identically on patched and pre-fix trees. The frozen driver suite executed 3,875 tests with no failures and four skips, and the frozen root suite passed all 52 (template/tests/test_leaf_sandbox_install.py:1293, gate-logs/T3-suite.log:83, :3869).

**Prior art and target.** I checked recent history at the frozen base by all four affected paths and checked the file lists and disposition of the five closed-unmerged PRs named in the brief. All five touch `leaves.py`, and #1088 also touches the Do docs and sandbox tests. They cover other work, and the new sibling test path has no base history. The supplied tree contains #1089's directory identity check, and the full patch was confirmed present and restored after testing (brief.md:64, template/src/pdca_harness/leaves.py:4642). [Frozen path history](https://github.com/eduralph/pdca-harness/commits/91daa33faa52b9c2bb0cc8d9bdb85071642c58b9/template/src/pdca_harness/leaves.py), [closed backport #1088](https://github.com/eduralph/pdca-harness/pull/1088/files).

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue 1038 (unconfined-builder sibling-bundle forgery)

Probes ran offline against the patched `$PDCA_TARGET` (uid 1000, generic family, the new module's `_Case`/`_Fake`), with scratch files in this sandbox only.

## What held up (attempted to refute, could not)

- **Evidence.** The C4 log is genuine. With the fix reverted, 14 of the 16 new cells fail on assertions (`DoRefused` not raised, no "must not be trusted" line, attempt 2 spawned), not on a load error. The 2 controls pass both ways. The cells reach production through `driver.advance` → `_do_build_launch` (`template/src/pdca_harness/leaves.py:7147`, `:7207`, `:7267`), and (f) runs the real retry wrapper with only `_invoke` faked. I re-ran the module: 16/16 green.
- **Retry ordering.** A first attempt that fails transiently and leaves nothing, followed by a second attempt that forges a sibling and exits 0, is refused by the final check. The own bundle stays PLANNED.
- **Other evasions, all caught:**
  - a rewrite that restores size and mtime;
  - inode reuse;
  - replacing a sibling with a copied tree;
  - hard-linking a sibling file (each changes ctime or inode).
- **Robustness.** `_siblings_changed` cannot `KeyError`: the `was[rel]` and `now[rel]` reads at `leaves.py:6796-6797` are short-circuited. The root swapped for a link mid-run is named "not checked" and refused. A root that cannot be listed at launch is refused with the builder never spawned.
- **No driver-made false positive at `lanes = 1`.** Nothing the driver writes between the record and the compare lies under the bundle root:
  - the output base is beside the instance root (`leaves.py:3384-3387`);
  - the lane is beside the checkout (`worktree.py:786-791`);
  - claims live under `process_dir` (`drive_claim.py:84-85`);
  - telemetry and the error log are in the bundle being built (`leaves.py:3176`, `:1118`).

## Findings

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/leaves.py:6717` + `:6785` (P3, reproduced): **a sibling that can be listed but not searched blocks every unconfined Do, and the refusal claims something changed when nothing did.**
  - Case: `chmod 600 results/issue_X`, a classic `chmod -R 644` slip, with the builder touching nothing. The Do is refused with `"…/issue_X", outside this Do's bundle, changed: ["brief.md"]`, and every later Do is refused the same way.
  - Cause: `scandir` succeeds, each child's `lstat` returns `None`, and `now[rel] is None` counts as changed even when `then` was also `None`.
  - This contradicts brief (e) and Cases ("unreadable at launch and the same identity after → no finding"; "one unreadable sibling never blocks every Do") and `docs/04-do.md:999`. (e) only tests mode 000 (`test_unconfined_sibling_bundles.py:367`).
  - Fix: treat `None` → `None` as unchanged. A change to a child would need a chmod of the parent, and the parent's ctime shows that. Or record such a directory as `"unlisted"` like an unlistable one.
- NEEDS-HUMAN [impl] — `template/src/pdca_harness/leaves.py:6706-6712` (low likelihood, reproduced): **a sibling that can be searched but not listed lets a forgery through.**
  - Case: sibling at `0o300` with `SUMMARY.md` "Outcome: pending". The builder rewrites `SUMMARY.md` in place by its known name, with no chmod. Result: own Do **BUILT**, sibling reads **COMPLETE**, no line printed.
  - Cause: the `"unlisted"` record compares only the directory's own identity, and rewriting a file inside it does not change that.
  - This breaks the brief's fail-closed rule ("anything … the driver cannot show identical to launch counts as changed") and `docs/04-do.md:999-1000` ("once it changes, it is named"). Mode 000 is safe only because it has no search bit.
  - Fix: trust an unlisted directory as unchanged only when `not os.access(p, os.X_OK)`. Otherwise name it as not checked.
- NEEDS-HUMAN [human] — `template/src/pdca_harness/leaves.py:6718` vs `template/src/pdca_harness/config.py:559-561` (reproduced): **a symlinked `completed/` is never walked, though the harness reads archives through it.**
  - Case: `results/completed -> ../archive`. The builder creates `archive/issue_998` holding a forged set. Result: own Do **BUILT**, `cfg.find_bundle("998")` resolves through the link and reads **COMPLETE**, and nothing is named.
  - Cause: the walk is `lstat`-only and never goes into a link to a directory (Design §2, "without following links"). Yet `find_bundle`'s dependency reads and `cleanup`'s archive glob both follow the link.
  - `docs/04-do.md:989` says "the archived ones under `completed/`" are recorded, which is not true for this layout. A human needs to choose:
    - walk a link to a directory under the root as a root of its own, with the chain check;
    - name it as not checked (fail closed, but it blocks such layouts);
    - document it as a residual.
- NEEDS-HUMAN [human] — `template/src/pdca_harness/flow.py:1037-1039`: **the brief's own sign-off item, `lanes > 1`.**
  - The pooled sweep starts every Do of a wave at once. Each Do writes its own `loop-telemetry.json` before launch (`leaves.py:7167`) and its copy-in when done, so every other unconfined Do in the wave sees a change and is refused.
  - For a generic-family instance at `lanes > 1` with two or more bundles in a wave, this means nothing builds on any pass. That is option C in effect. Confirm that documenting it (`docs/04-do.md:1005-1007`) is enough.
- NEEDS-HUMAN [impl] — `template/src/pdca_harness/leaves.py:6676` (P3 wording): **the refusal advice names only `[driver].lanes = 1`, but `PDCA_LANES` overrides that key.** `PDCA_LANES` wins over the config (`config.py:750-751`), and so does `--lanes N`. An operator with `PDCA_LANES=2` exported who follows the advice stays refused on every pass. Name the override in the line and in `docs/04-do.md:1007`.
- NEEDS-HUMAN [impl] — `template/tests/test_unconfined_sibling_bundles.py` (test gap, P3): **two refusal paths the brief lists have no cell.**
  - Brief Cases lists "the walk itself cannot finish … → refused, naming the bundle root as not checked", and Design §3 lists the root-chain check (1089's rule). No cell exercises either: `leaves.py:6738-6742` (root unlistable at launch, builder not spawned) or `leaves.py:6768` (a chain step changed).
  - Both behave correctly when probed by hand, but a regression in either would leave the suite green. Add one cell each. The root-unlistable cell should assert `fake.calls == 0` and that the bundle stays PLANNED.

No finding against the reviewer's gate claims. C4, C5, T2, host-ci and T3 (3875 tests OK) are borne out by their logs and by my re-run.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue 1038 (unconfined builder, sibling bundles)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. All
citations are to the patched tree at `$PDCA_TARGET`.

Overall, I found no correctness bug in the production hunks. Points I checked and found sound:

- **Return value and callsites.** `_after_builder` now returns three values, and both callsites unpack all three (`template/src/pdca_harness/leaves.py:7207`, `:7267`, `:7331`). The one test that unpacks it directly was updated (`template/tests/test_builder_sandbox.py:1336-1344`).
- **Retry path.** The check before a retry keys on the launch's own `watch` record, not on the `unconfined=""` argument (`leaves.py:7207-7212`). When it has already named a sibling, the final check is skipped (`watch=None if outside else watch`, `:7267-7268`), so a sibling is never named twice. The `"; ".join(...) or (...)` fallback in the `_RetryHalt` reason picks the correct branch (`:7269` onward).
- **Copy-in refusal.** `_bring_in` checks `refuse_with` before its no-patch early return (`leaves.py:4308-4311`). So a builder that strays and stages no `patch.diff` is still refused, not let through as a no-patch Do.
- **Chain check.** `_dir_id` compares device, inode and type only (`leaves.py:4642-4656`). A new `issue_N/` under the root therefore does not trip the chain check; it is named as its own bundle, as case (c) requires.
- **No driver false positives under `lanes = 1`.** Nothing the driver writes between the launch record and the check lies under the bundle root:
  - the output dir is `<instance>.pdca-do` (`leaves.py:3384-3387`);
  - lanes come from `_wt_dir(primary)` (`worktree.py:1153`);
  - drive claims live under `process_dir/.drive-claims` (`drive_claim.py:36`, `:66`);
  - the attempt ledger and rubric snapshot are written into the own bundle, which the walk skips.
- **Unreadable entries.** An entry that could not be read at launch and still cannot (`None == None`) does not count as changed, which meets (e). One that becomes readable reads as changed through its `"unlisted"` marker (`leaves.py:6711`).
- **Tests fail without the fix.** `gate-logs/C4-verify.log`: 14 of 16 cells fail with the fix reverted. Only the two `control` cells pass, as intended.

Findings:

- NEEDS-HUMAN [impl] — Two fail-closed branches the brief lists under Cases have no test, so nothing pins them and they can break without any test failing:
  - `_siblings_changed`'s "the bundle root … was not checked" branch (`template/src/pdca_harness/leaves.py:6766-6782`), reached when a step of the chain to `cfg.bundle_root` no longer stands as at launch, or when the walk raises. Brief case: "The walk itself cannot finish … → refused, naming the bundle root as not checked."
  - `_sibling_record`'s pre-launch refusal when the root cannot be listed (`leaves.py:6737-6742`).

  The new module (`template/tests/test_unconfined_sibling_bundles.py`) never covers either one. Suggested cells, both using the existing `_Case`:
  - a builder `act` that swaps `results/` for a symlink to a copy: expect `DoRefused` and a line naming the root as "not checked";
  - `results/` at mode 000 before `advance`, skipped when run as root: expect `DoRefused`, with `fake.calls == 0`.
- [impl, P3] — When `_bring_in` refuses over the Do's own bundle first (`leaves.py:4304-4307`, planted or changed files there), its `Do refused:` line uses `_planted_line` and drops `refuse_with`. In that case the summary line does not mention the sibling bundles. They are still named on their own stderr lines, printed earlier by `_siblings_changed` (`leaves.py:6812-6816`), and the Do is still refused. So nothing goes unreported; only the one-line summary is incomplete. The git-redirect findings already behave the same way, so this is optional polish.
- NEEDS-HUMAN [human] — The brief asks for this decision at sign-off (Cases, `lanes > 1`). With `[driver].lanes > 1` and two or more unconfined bundles in one wave, each Do sees the others' legitimate writes, and the wave is refused on every pass until `max_passes`. The patch documents this, as the ruling decided. It does not enforce `lanes = 1` and does not exclude lane bundles. The docs are at `docs/04-do.md:1004-1008`, and every sibling line carries the advice through `_SIBLINGS_SERIAL` (`leaves.py:6676-6678`). Confirm that documenting it is enough for generic-family instances running at `lanes > 1`.

Reuse and efficiency: nothing to file.
- The new `_ARCHIVE_DIR = "completed"` (`leaves.py:6672`) repeats a string literal already used in `config.py:561`, `cleanup.py:604` and `sweep.py:72`. No shared constant exists for it, so this is not an existing helper being bypassed.
- The cost of the walk (one `lstat` per entry under the bundle root, `completed/` included, at launch and at each check) is the cost the brief accepts. It runs only for unconfined Do.
<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — Make an incomplete audit refuse Do — injected root metadata EIO and mid-scan sibling EIO each let Do reach BUILT without warning, violating fail-closed behavior (template/src/pdca_harness/leaves.py:6700, :6708, :6768).
- [ ] T5 Judgment — Decide whether documenting `[driver].lanes = 1` is enough — two overlapping unconfined lanes both refused on legitimate driver writes in the review run, while both completed Do serially (docs/04-do.md:1003).
- [ ] Validation — fitness-to-purpose — Accept detection without repair and the stop/crash boundary? A named sibling can still read COMPLETE, and post-audit writes and writes left by a driver killed before auditing can go unreported (docs/04-do.md:1001, :1008).
- [ ] `template/src/pdca_harness/leaves.py:6717` + `:6785` (P3, reproduced): **a sibling that can be listed but not searched blocks every unconfined Do, and the refusal claims something changed when nothing did.**
- [ ] `template/src/pdca_harness/leaves.py:6706-6712` (low likelihood, reproduced): **a sibling that can be searched but not listed lets a forgery through.**
- [ ] `template/src/pdca_harness/leaves.py:6718` vs `template/src/pdca_harness/config.py:559-561` (reproduced): **a symlinked `completed/` is never walked, though the harness reads archives through it.**
- [ ] `template/src/pdca_harness/flow.py:1037-1039`: **the brief's own sign-off item, `lanes > 1`.**
- [ ] `template/src/pdca_harness/leaves.py:6676` (P3 wording): **the refusal advice names only `[driver].lanes = 1`, but `PDCA_LANES` overrides that key.** `PDCA_LANES` wins over the config (`config.py:750-751`), and so does `--lanes N`. An operator with `PDCA_LANES=2` exported who follows the advice stays refused on every pass. Name the override in the line and in `docs/04-do.md:1007`.
- [ ] `template/tests/test_unconfined_sibling_bundles.py` (test gap, P3): **two refusal paths the brief lists have no cell.**
- [ ] Two fail-closed branches the brief lists under Cases have no test, so nothing pins them and they can break without any test failing:
- [ ] The brief asks for this decision at sign-off (Cases, `lanes > 1`). With `[driver].lanes > 1` and two or more unconfined bundles in one wave, each Do sees the others' legitimate writes, and the wave is refused on every pass until `max_passes`. The patch documents this, as the ruling decided. It does not enforce `lanes = 1` and does not exclude lane bundles. The docs are at `docs/04-do.md:1004-1008`, and every sibling line carries the advice through `_SIBLINGS_SERIAL` (`leaves.py:6676-6678`). Confirm that documenting it is enough for generic-family instances running at `lanes > 1`.
- [ ] **The goal and the Supersedes text claim more than the design detects.** The Goal says "no forged or tampered sibling goes unreported". The new docs bullet says "The forgery is now detected". The walk, however, only runs while the driver is alive, between launch and `_after_builder`. The residuals in the same docs section apply to siblings as well. `docs/04-do.md:919` says: "A process the builder leaves running can plant or change a file after the last check." `docs/04-do.md:920-923` covers a `kill -9` of the driver, after which no check runs. An unconfined builder can fork a background writer that forges a sibling after the final walk, and the Do then reads BUILT with no line printed. The brief's Scope says to "say what is now detected and what is not", but it never names these two gaps. The planner should narrow the Goal to "changes made before the builder's stop is observed" and require the rewritten docs bullet to keep the lingering-process and `kill -9` residuals for siblings explicitly.
- [ ] **With `[driver].lanes > 1`, the "accepted false positive" becomes a refusal every time.** `config.py:314-317` and `:745-751` make in-driver lanes a supported setting. With it, other lanes' Do and Check beats write into sibling bundles while this builder runs. The brief accepts this ("including parallel lanes in the same wave"; Impact) on the grounds that "a refused Do costs a rebuild". In a wave of N ≥ 2 unconfined bundles, though, each rebuild overlaps the other lanes again, so the wave can refuse every time until `max_passes` runs out. For generic-family instances with lanes > 1, that is effectively option C (refuse unconfined Do), which the ruling rejected because it "breaks generic-family instances". No success-criterion cell covers it. The human should decide whether the driver should force lanes = 1 when a wave holds an unconfined builder, exclude paths its own lanes are writing, or leave this as documented behaviour. Whichever is chosen, a criterion cell should pin it down.
- [ ] **Case 48 ("Builder failed, raised, or was interrupted → the check still runs") has no criterion cell, and the code paths don't refuse there.** At the final callsite, `redirects` from `_after_builder` (`leaves.py:6475`) is only used when `err is None` (`:6530-6540`, `refuse_with=why`). When the builder failed (`:6555-6561`) or raised (`:6520-6529`), the builder's own error is re-raised and `redirects` is thrown away. So "refuse this Do and name every changed bundle" can only be met there if the naming line is printed inside the check itself, not through the refusal. Criteria (a)–(d) only use builders that succeed, and (f) only covers the retry halt. A Do could pass (a)–(g) and still say nothing about a sibling forged by a builder whose final attempt failed or was interrupted. Add a cell: a single-attempt builder that plants into a sibling and then exits non-zero (and one that raises) must still name the sibling on stderr.
- [ ] **The plan is anchored on a dependency that is not built yet.** `dependency-state.json` shows 1089 as `"state": "PLANNED"`. The brief tells Do to compare "beside 1089's aliasing check" and to follow "1089's rule". It cites `_after_builder :6079`, `:6419` and `:6475` on main `7bd3061`, which 1089 is said to change too. The ordering is declared correctly, but if 1089 is reworked or rejected, the composition slice points at code that does not exist. Also, the brief's own design (an `lstat` walk that never follows links, Design §2) already avoids aliased chains without 1089, so the dependency seems to be about avoiding textual merge conflicts, not about correctness. The human should confirm whether 1089 is a real prerequisite or only an ordering preference. If it is only ordering, record it as `Conflicts with` / ordering, so a stalled 1089 does not block a sev:critical, P1 fix.
- [ ] **The refusal plumbing is not fixed, and the obvious route mislabels the finding.** `_after_builder` returns `(changed, linked)`, which both callsites turn into git-specific refusal text: "what tells git where a repository and its settings are … changed" (`leaves.py:6487-6489`, `:6535-6538`). The Design says to refuse "the way `_git_redirects`' findings refuse copy-in", but asks for its own wording ("its state must not be trusted", "check it by hand"). Criterion (a) asserts on stderr text, so if Do adds sibling paths to the `changed` list, the refusal will describe a sibling forgery as a git redirect. The brief should say that sibling findings travel on their own channel (a separate return value or a separate `why`) and keep their own refusal text, at both callsites and in the `_RetryHalt` `why` chain.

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
- Iteration delta (if iterating): Auto-iterate (round 1): rebuilding for the implementation-level findings — C5 Causal adequacy — Make an incomplete audit refuse Do — injected root metadata EIO and mid-scan sibling EIO each let Do reach BUILT without warning, violating fail-closed behavior (template/src/pdca_harness/leaves.py:6700, :6708, :6768).; `template/src/pdca_harness/leaves.py:6717` + `:6785` (P3, reproduced): **a sibling that can be listed but not searched blocks every unconfined Do, and the refusal claims something changed when nothing did.**; `template/src/pdca_harness/leaves.py:6706-6712` (low likelihood, reproduced): **a sibling that can be searched but not listed lets a forgery through.**; `template/src/pdca_harness/leaves.py:6676` (P3 wording): **the refusal advice names only `[driver].lanes = 1`, but `PDCA_LANES` overrides that key.** `PDCA_LANES` wins over the config (`config.py:750-751`), and so does `--lanes N`. An operator with `PDCA_LANES=2` exported who follows the advice stays refused on every pass. Name the override in the line and in `docs/04-do.md:1007`.; `template/tests/test_unconfined_sibling_bundles.py` (test gap, P3): **two refusal paths the brief lists have no cell.**; Two fail-closed branches the brief lists under Cases have no test, so nothing pins them and they can break without any test failing:. Deferred, not addressed here: 9 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-10

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 5 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
