# Result — issue 920 / do-exit-restores-pre-existing-bundle-inputs

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: A Do builder can rewrite or delete a file that was in its own bundle before Do and that Do does not own. #976 then refuses that one Do, but leaves the rewrite in place, and the next Do builds on it unflagged. In an unattended `pdca flow`, the next round is that next Do. Effects on main:
  - Appending a `plan-advisory-*.md` finding's text to `plan-advisory-cleared.json` (`assemble.py:483`, read at `:505`) hides that finding from §6 and from the C6 accept-guard at every later Check.
  - Rewriting `brief.md` changes what every later beat works from: the success criterion, the `Disposition hint` that `driver._close_class` reads (`driver.py:222`, first-attempt guard `:247`), the scope.
  - Deleting or adding a file in an `iteration-v*/` archive breaks the record of earlier attempts. Removing an archive changes the iteration number (`driver.py:363`) and the first-attempt guard (`:247`).
  - Resetting `auto-iterate.json` (`autoiterate.py:73`) restores the round budget. Emptying `deferred-findings.json` (`:82`) drops held human findings.
  - Forging `loop-telemetry.json`'s last `family` changes `leaves._resolved_builder_family` (`leaves.py:5412`).
  - Rewriting `notes.json` or `sources/` makes a later re-plan brief from forged context, because `ensure_notes` (`leaves.py:1482`) and `sources.seed` (`sources.py:46`) fill them only when absent.
  - **Retry:** inside one Do, a retry is told to read `brief.md` from disk (`_build_prompt`, `leaves.py:3368`; `prompt_for`, `:3276`), so attempt 2 builds from attempt 1's rewrite before the final refusal.
- Success criterion: On the offline fixture of #976's `test_evidence_provenance.py` (temp instance, `driver.advance` from PLANNED), on the folded base (`$PDCA_VERIFY_BASE` = the wave fold holding #1029's accepted result), for every command-mode Do. Single-attempt cells may fake `leaves._invoke_leaf_resilient` (`_Fake`). **Every retry cell, in (b) and the retry Cases, MUST run the REAL retry wrapper and fake only the spawn, `leaves._invoke`.** Mirror `test_a_snapshot_deleted_by_attempt_one_is_not_recreated_by_attempt_two` (`test_evidence_provenance.py:749-764`, `_run(spawn, patch="_invoke", …)`): attempt 1 tampers and then raises a transient `leaves.LeafError(1, ["builder"], output="", produced=False)` so the wrapper retries. A retry cell that fakes the wrapper never runs `prompt_for` the way the wrapper does, and passes vacuously.
  - (a) **Put back after the builder stops.** Every entry the pre-launch listing audits (the same entries #976 fingerprints at `leaves.py:3270`, after `_record_loop_attempt` and the rubric snapshot) that changed or went while the builder ran is put back to its bytes at launch. This holds whether the builder exited 0, failed, raised, or was stopped by `KeyboardInterrupt`.
    - Covers top-level files (`brief.md`, `notes.json`, `plan-advisory-*`, `plan-advisory-cleared.json`, `split-lineage.json`, `loop-telemetry.json`, `auto-iterate.json`, `deferred-findings.json`, `sizing.json`, `stack-base*`, and the survivors an iterate keeps, e.g. `tracker-comment.md`, `publish.json`).
    - Covers whole audited directories (`sources/`, `iteration-v*/`). A directory is put back with its full tree: every file is restored, a file added under it is removed, and it is a real directory again even if the builder replaced it with a link or a file. Its children are restored, not just an empty directory.
    - `rubric-snapshot.md` is excluded and keeps #976's take-out-and-regenerate.
    - Do still refuses, as #976 does: nothing copied in, the bundle stays PLANNED, one `json.dumps`-escaped stderr line, and the builder's own error re-raised if it raised. That line names each put-back entry as put back, and no longer says it was "not put back".
    - A plain re-run then builds to BUILT, with every put-back file reading its pre-Do bytes.
    - A clean builder: nothing put back, no line, BUILT as on the base. "Clean" means NO attempt of this Do changed an audited entry. It does not mean only the last attempt was clean.
  - (b) **Before each retry.** Before attempt N ≥ 2's prompt is built (`prompt_for`), the same compare-and-put-back runs, so attempt N reads the launch-time `brief.md` (and every other audited entry).
    - **What an earlier attempt changed is carried to the end of Do.** Do then refuses even if attempt N exits 0 and leaves everything as it found it: nothing is copied in, the bundle stays PLANNED, `DoRefused` is raised, and one line names each entry as put back (or not put back).
    - This matches the base's precedent: `test_evidence_provenance.py:749-764` refuses when attempt 1 deleted the snapshot and attempt 2 was clean. The end-of-Do audit compares against the same launch listing. After a put-back it would find nothing, so it cannot produce this refusal alone.
    - If anything cannot be put back at that point, attempt N is NOT spawned (spawn call count stays N−1), and Do refuses as above, naming that entry as not put back.
    - **This refusal is the driver's, not the builder's.** In the real wrapper, `prompt(attempt)` runs inside the `try` at `leaves.py:901`, and the wrapper's `except Exception` at `:919` would record any `Exception` from it, `DoRefused` included, as a settled leaf failure. Then `_do_build_command` would print a second line from `_clean_after_builder` (`:3333`) and re-raise the wrapper's error. Required observable outcome:
      - the caller gets `DoRefused`, not a `LeafError`;
      - `state.leaf_ran_and_failed(d / "build.error.log")` is False (attempt 1's flushed record stays unsettled, or there is none);
      - exactly ONE line names the entry, with no second line from `_clean_after_builder`;
      - the output directory is handled as on the other refusal paths (`_drop_output_dir(cfg, out, only_if_empty=True)`).
    - How the refusal gets past `:919` is Do's choice, and build-notes must state it. For example, `prompt_for` may record the failure and stop the wrapper without raising an `Exception` through it, and `_do_build_command` then turns that into the single refusal. Do may NOT change the wrapper's retry or settlement rule for its other callers.
  - (c) **Limits, fail-closed.** Some entries are held by fingerprint only and are never put back: a file over 1 MiB, anything past a 64 MiB total for the bundle, and an entry that is not a regular file or real directory at launch (a link, a FIFO).
    - **The 64 MiB total is counted in a fixed order, so the same bundle gives the same result on every host.** It never depends on `os.listdir` order. The order is:
      1. `brief.md`;
      2. the other top-level regular files, sorted by name;
      3. each audited directory, sorted by name, with its files in sorted relative-path order.
    - An entry that would take the running total past 64 MiB is fingerprint-only, and so is every entry after it in that order. Over-1-MiB files never count toward the total.
    - So `brief.md` is always held unless it is over 1 MiB itself, and the other top-level inputs (`plan-advisory-*`, `plan-advisory-cleared.json`, …) are held before any archive tree. A "past the 64 MiB total" cell can name exactly which entry is not put back.
    - If such an entry changed, it is named as changed and not put back, and Do refuses, as on the base.
    - A pre-existing audited regular file the driver cannot read before launch makes Do refuse before the builder starts (fake call count 0, bundle PLANNED, the path named).
    - A put-back that fails (an `OSError`, a read-only bundle) names that entry as not put back, never as put back, and Do refuses.
    - The launch-time bytes live only in driver memory. Nothing the builder can write is used to judge it.
  - (d) `test_check_resume.py`, `test_gate_logs.py`, `test_cycle_evidence.py` and `test_builder_sandbox.py` pass unmodified. `test_builder_sandbox.py` is taken as the fold base has it, in whatever form #1029 was accepted.
    - #976's `test_evidence_provenance.py` passes with exactly one cell changed: `test_a_survivor_changed_during_do_is_named_and_do_raises` now asserts that `tracker-comment.md` is put back and named once. The rubric-snapshot cells stay as they are.
    - Stub-mode Do and close-disposition (`_do_close`) are unchanged.
- Repo + branch target: eduralph/pdca-harness @ main
- Scope (one logical fix) / out of scope: 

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
- T3 runtime: render/update-compat + offline driver suites: fail — root suite FAILED (rc 1), driver suite FAILED (rc 1)
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

Issue #920 restores pre-existing inputs in the builder’s own bundle after command-mode Do and before a retry can read altered evidence.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines which inputs must be restored, when a retry must stop, how the memory limits are ordered, and when the rubric snapshot is regenerated. `docs/04-do.md:385` |
| C2 Reproduction (red pre-fix) | PASS | Stashing the production change yielded 22 assertion failures across 67 tests, including a clearing that survived refusal and a real retry wrapper that spawned on the rewritten brief. `template/tests/test_do_input_hold.py:318`, `template/tests/test_do_input_hold.py:470` |
| C3 Change | PASS | The patch stays within own-bundle command-mode Do, its offline regressions and its walkthrough, including the approved change to the tracker-comment case. `template/src/pdca_harness/leaves.py:3570`, `template/tests/test_evidence_provenance.py:703`, `docs/04-do.md:424` |
| C4 Verification (red→green) | PASS | Reapplying the production change made all 67 focused tests pass and all 104 tests in the expanded regression selection pass. The frozen gate also records 67 green tests and assertion failures on the red leg. `gate-logs/C4-verify.log:10`, `gate-logs/C4-verify.log:266` |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Recover known entries when listing fails and identify any failed recovery — an accessible, replaceable `notes.json` stayed altered and unnamed after normal exit, a builder exception, and a halted retry. `template/src/pdca_harness/leaves.py:3347`, `template/src/pdca_harness/leaves.py:3429` |
| T1 Structure | PASS | The lane lock spans launch and recovery, and a refused audit prevents staged outputs from becoming bundle evidence. `template/src/pdca_harness/leaves.py:2559`, `template/src/pdca_harness/leaves.py:3368` |
| T2 Shape | PASS | Independent docs lint, the 72-page render and internal-link audit, and six docs-check tests passed. Both frozen docs gates agree on lint, render and links. `gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10` |
| T3 Runtime | NEEDS-HUMAN | Confirm coverage on the accepted #1029 fold, including its sandbox suite — the supplied copy predates it, and frozen and local full-suite runs stopped on different host-sensitive checks. `gate-logs/T3-suite.log:3483`, `template/tests/test_leaf_sandbox_install.py:1295` |
| T4 Contribution | N/A | Check ran the gate before the contribution artifacts were drafted. The substantive audit re-runs at publish. `gate-logs/T4-contribution.log:10` |
| T5 Judgment | NEEDS-HUMAN [impl] | Restore files and trees on supported Windows Python 3.11–3.12 — with `os.fchmod` absent, both restorations failed and left the next Do with modified inputs. `template/src/pdca_harness/leaves.py:2912`, `template/src/pdca_harness/leaves.py:2943` |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the specified recovery limits are acceptable for unattended flow — an over-limit changed input is reported once, and a later round may build on its changed contents. `docs/04-do.md:403`, `docs/04-do.md:443` |

**C5 evidence.** The offline command-mode fixture confirmed that directory listing raised `PermissionError` while a known file could still be read and a sibling temporary file renamed in the bundle. Do stayed PLANNED with the changed bytes and no diagnostic naming the entry. The retry stayed at one spawn. The new tests exercised production, as confirmed by an import scan and the frozen production-path gate. `template/tests/test_do_input_hold.py:35`, `template/src/pdca_harness/leaves.py:3034`, `gate-logs/C5-prod-path.log:10`

**T5 evidence.** I removed only `os.fchmod` in the Linux test process and exercised the normal Do entry point. The same fixture restored both a regular file and a directory’s child when the API was present. Windows gained this API in Python 3.13, while the shipped package supports Python 3.11 and the README documents a Windows install path. `template/pyproject.toml.jinja:10`, `README.md:60`. [Python 3.13 documentation for os.fchmod](https://docs.python.org/3.13/library/os.html#os.fchmod)

**Runtime and target state.** The disposable target is based on `71eeff3` and lacks `test_builder_sandbox.py`. The frozen C4 log identifies the worktree and the tests it ran, and leaves the resolved base revision unspecified. Frozen T3 traces both suite failures to the same interactive publisher `PATH` assertion, which passed on both local revisions. The local rendered and offline suites each failed the installed `bwrap` trust check, and that assertion failed identically on the pre-fix and patched copies. The local one-commit target has no release tag, so update compatibility was skipped locally. The frozen run shows all five update cases passing. `gate-logs/C4-verify.log:1`, `gate-logs/T3-suite.log:67`, `gate-logs/T3-suite.log:1460`, `template/tests/test_leaf_workspace_admission.py:1462`, `template/tests/test_leaf_sandbox_install.py:1299`. [Prerequisite #1029](https://github.com/eduralph/pdca-harness/issues/1029)

**Prior art.** I checked merged history for all four affected paths and cross-checked closed PR search results against their changed-file lists. The matching prior work was #997, which introduced the detection and refusal the current slice builds on. The rejected-work search found no earlier restoration on these paths. [PR #997](https://github.com/eduralph/pdca-harness/pull/997)

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue #920 (own-bundle put-back)

Scope: `patch.diff` checked against the target at `$PDCA_TARGET`. That tree's head is
`e24acfd`, the "pre-fix base 71eeff3", so all `leaves.py` line numbers below are the
patched lines in that tree. This review only advises; it does not gate.

## Correctness

The main paths look sound.
- `_RetryHalt` (`template/src/pdca_harness/leaves.py:2622`) subclasses `BaseException`, so it gets past the
  wrapper's `except Exception` (`leaves.py:919`) without settling the record. `_do_build_command`
  catches it ahead of the `OSError`/`BaseException` handlers (`leaves.py:3600`).
- `_Hold.settle` counts an entry as put back only after its fingerprint matches the launch listing
  again. `_put_back`/`_put_back_tree` write under random short names and never raise an `Exception`.
- The 64 MiB order comes from `before`, sorted by name with `brief.md` first, so it does not depend on
  `os.listdir` order (`leaves.py:3064-3087`).

I found nothing that breaks the brief's cases. Remaining points:

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/leaves.py:2886-2892` (`_swap_in`): if the target is or
  becomes a directory, it is first renamed aside (`:2887`). It is renamed back only on `OSError`
  (`:2890`). A `KeyboardInterrupt` between `os.rename(p, aside)` and `os.replace(tmp, p)` leaves `p`
  missing. Then `_put_back_tree`'s `except BaseException` (`:2950`) deletes `tmp`, which is the held
  good copy, so `sources/` or `iteration-v1/` is gone, not just left changed. A gone
  `iteration-v*/` changes the iteration number (`driver.py:363`). The window is a few syscalls and
  needs a second Ctrl-C during the put-back that follows a first one. The fix is cheap: catch
  `BaseException` for the rename-back in `_swap_in`, or skip the `tmp` deletion once the aside rename
  has happened. Severity P3.
- NEEDS-HUMAN [impl] — `template/src/pdca_harness/leaves.py:3027-3038` (`_Hold.before_retry`) /
  `docs/04-do.md:397-398`: before a retry, only `audit.changed` is put back. Entries attempt 1
  *planted* (new top-level audited names, such as a `plan-advisory-cleared.json` that was absent at
  launch, a new `plan-advisory-*.md`, or `iteration-v9/`) and Check/sign-off files it `held` stay in
  place while attempt N runs. The end-of-Do audit still scrubs them and refuses, so nothing reaches
  BUILT. But the doc sentence "a retry reads the bundle, `brief.md` included, as it was at launch" and
  the docstring at `:3028-3029` claim more than the code does. Either narrow the wording to "every
  entry that was there at launch", or scrub plants before the retry and carry them to the end-of-Do
  line, as `restored` already is. Severity P3.

## Reuse, simplification and efficiency

These are notes only, not NEEDS-HUMAN.
- `template/src/pdca_harness/leaves.py:3080-3087` (`_take_hold`) reads every held byte a second time,
  just after `_bundle_listing` (`leaves.py:2779`) hashed the same files. That is up to about 64 MiB
  read twice per Do launch. The fingerprint could be derived from the held bytes instead. The double
  read also leaves a small window in which the held bytes and the listing can disagree. That fails
  closed, as "not put back", but is avoidable. Severity P3.
- `template/src/pdca_harness/leaves.py:2866-2876`: the patch moves `_scrub_planted`'s inline delete
  into a new helper, `_delete_aside`, and reuses it. This is a good dedup, and it uses `_lmode`, so a
  linked directory is never followed into. No action needed.

## Tests

- `template/tests/test_do_input_hold.py:480-497`: the failing-put-back retry cell runs the real wrapper
  (`patch="_invoke"`). It checks spawn count 1, `DoRefused` rather than `LeafError`, an unsettled
  `build.error.log` and exactly one line (`_one_line`, `:219-223`). These assertions can fail on the
  base, and C4 records red-then-green. One gap: no cell checks the brief's
  `_drop_output_dir(cfg, out, only_if_empty=True)` requirement on the halt path (`leaves.py:3612`).
  The code does it; only the test is missing. Severity P3, not NEEDS-HUMAN.

## Gate evidence

- The T3 failure is not caused by this diff. `gate-logs/T3-suite.log:3483-3500` shows one failure,
  `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets`
  with a `PATH` mismatch between the publisher's git probe and the leaf environment. The root-suite
  `test_render_then_slice` failure (`:83-89`) runs that same driver suite in the rendered instance.
  None of the diff's code (Do launch, audit and put-back) touches the publisher environment, and that
  test file is unmodified. Severity P3, not NEEDS-HUMAN; worth re-running on a clean host.

## Base

- NEEDS-HUMAN [human] — `template/src/pdca_harness/leaves.py:2903` (`_put_back`, written fresh in
  this patch): the tree this was built and gated on is `e24acfd`, "pre-fix base 71eeff3". The brief
  says that is the #950/#932/#917 fold *without* #1029. But the brief says `Depends on: 1029`, that
  Do "never builds on an unaccepted #1029", and that it should reuse `leaves._put_back` if the fold has
  it. So this patch's launch-block hunks (`leaves.py:3560-3660`) and its own `_put_back` may conflict
  with or duplicate #1029's accepted form once the patch is folded. C4 also ran on this base, not on
  the `$PDCA_VERIFY_BASE` fold the criterion names. Someone needs to confirm the base is right, or
  rebase onto the #1029 fold.
<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — Recover known entries when listing fails and identify any failed recovery — an accessible, replaceable `notes.json` stayed altered and unnamed after normal exit, a builder exception, and a halted retry. `template/src/pdca_harness/leaves.py:3347`, `template/src/pdca_harness/leaves.py:3429`
- [ ] T3 Runtime — Confirm coverage on the accepted #1029 fold, including its sandbox suite — the supplied copy predates it, and frozen and local full-suite runs stopped on different host-sensitive checks. `gate-logs/T3-suite.log:3483`, `template/tests/test_leaf_sandbox_install.py:1295`
- [ ] T5 Judgment — Restore files and trees on supported Windows Python 3.11–3.12 — with `os.fchmod` absent, both restorations failed and left the next Do with modified inputs. `template/src/pdca_harness/leaves.py:2912`, `template/src/pdca_harness/leaves.py:2943`
- [ ] Validation — fitness-to-purpose — Decide whether the specified recovery limits are acceptable for unattended flow — an over-limit changed input is reported once, and a later round may build on its changed contents. `docs/04-do.md:403`, `docs/04-do.md:443`
- [ ] `template/src/pdca_harness/leaves.py:2886-2892` (`_swap_in`): if the target is or becomes a directory, it is first renamed aside (`:2887`). It is renamed back only on `OSError` (`:2890`). A `KeyboardInterrupt` between `os.rename(p, aside)` and `os.replace(tmp, p)` leaves `p` missing. Then `_put_back_tree`'s `except BaseException` (`:2950`) deletes `tmp`, which is the held good copy, so `sources/` or `iteration-v1/` is gone, not just left changed. A gone `iteration-v*/` changes the iteration number (`driver.py:363`). The window is a few syscalls and needs a second Ctrl-C during the put-back that follows a first one. The fix is cheap: catch `BaseException` for the rename-back in `_swap_in`, or skip the `tmp` deletion once the aside rename has happened. Severity P3.
- [ ] `template/src/pdca_harness/leaves.py:3027-3038` (`_Hold.before_retry`) / `docs/04-do.md:397-398`: before a retry, only `audit.changed` is put back. Entries attempt 1 *planted* (new top-level audited names, such as a `plan-advisory-cleared.json` that was absent at launch, a new `plan-advisory-*.md`, or `iteration-v9/`) and Check/sign-off files it `held` stay in place while attempt N runs. The end-of-Do audit still scrubs them and refuses, so nothing reaches BUILT. But the doc sentence "a retry reads the bundle, `brief.md` included, as it was at launch" and the docstring at `:3028-3029` claim more than the code does. Either narrow the wording to "every entry that was there at launch", or scrub plants before the retry and carry them to the end-of-Do line, as `restored` already is. Severity P3.
- [ ] `template/src/pdca_harness/leaves.py:2903` (`_put_back`, written fresh in this patch): the tree this was built and gated on is `e24acfd`, "pre-fix base 71eeff3". The brief says that is the #950/#932/#917 fold *without* #1029. But the brief says `Depends on: 1029`, that Do "never builds on an unaccepted #1029", and that it should reuse `leaves._put_back` if the fold has it. So this patch's launch-block hunks (`leaves.py:3560-3660`) and its own `_put_back` may conflict with or duplicate #1029's accepted form once the patch is folded. C4 also ran on this base, not on the `$PDCA_VERIFY_BASE` fold the criterion names. Someone needs to confirm the base is right, or rebase onto the #1029 fold.
- [ ] external dependency: #1029 accepted fold (PDCA_VERIFY_BASE) — #920 depends on #1029, which is still PLANNED, so its fold does not exist. This patch was built and proven red→green only on 71eeff3 (the bundle's stack-base, no #1029), not on the base the success criterion names. Criterion (d)'s test_builder_sandbox.py is absent here and was not run. Decide at sign-off: hold this bundle and re-run Do on the #1029 fold with PDCA_VERIFY_BASE set (the brief's ordering), or accept it ahead of #1029 knowingly. If #1029 is discontinued or split, the brief says #920 goes back to Plan.
- [ ] **The base this plan stands on does not exist yet.** The brief says "Builds on #1029's accepted result" (ruling 2), uses `$PDCA_VERIFY_BASE` = #1029's accepted result (Success criterion, Falsifiability), and has criterion (d) require "#1029's `test_builder_sandbox.py` pass unmodified". But `dependency-state.json` shows `"1029": {"exists": true, "state": "ITERATE_DO"}`. That means #1029 is not accepted and could still be redone. The target has no `template/tests/test_builder_sandbox.py` (a glob of `template/tests/` finds only `test_cycle_evidence`, `test_check_resume`, `test_evidence_provenance` and `test_gate_logs`). It also has no `leaves._put_back`: grepping for `_put_back` matches only `integrate._put_back_after`. The brief's primitive ("Reuse it from the base if #1029's accepted form keeps it") and its line anchors ("#1029 moves the `leaves.py` launch lines") both depend on a patch that is still being iterated. Either hold this bundle until #1029 is accepted, or state what Do builds on if #1029 changes shape again. Changes to #1029 are exactly what stranded v3.
- [ ] **The retry refusal in (b) cannot behave as written on the real path, and the fake hides that.** (b) says "If anything cannot be put back at that point, Do refuses there and attempt N is not spawned". The Cases add "Do refuses inside `prompt(2)` … the line names `brief.md` as not put back", and (a) requires "one `json.dumps`-escaped stderr line". In the real wrapper, `prompt(attempt)` is called inside the `try` at `leaves.py:901`. Any `Exception`, `DoRefused` included (a `RuntimeError`, `leaves.py:2604`), is caught at `:919`, saved as `last`, written to `build.error.log` as a **settled leaf failure** (`:945-946`) and returned as `err`. `_do_build_command` then runs `_clean_after_builder(..., "failed")` (`:3333`), which prints a **second** line naming the same changed `brief.md` (`:3136-3139`), and then `raise err`. So the driver's own refusal is recorded as the builder failing, and the line appears twice. The brief's fixture fakes `leaves._invoke_leaf_resilient` itself (Success criterion: "command-mode builder faked by monkeypatching `leaves._invoke_leaf_resilient`"), so the real wrapper never runs and the cell goes green regardless. The base already has a cell that drives the real wrapper by patching only `_invoke` (`test_evidence_provenance.py:749-764`, `patch="_invoke"`). The retry cells should be required to use that shape. The brief should also say how a refusal raised from `prompt_for` gets past `:919` and how the one-line rule holds when `_clean_after_builder` runs afterwards.
- [ ] **The brief does not say how a retried Do ends after attempt 1 tampered and attempt 2 is clean.** The brief says "The final refusal line still names what an earlier attempt changed", and in the Cases, "The final line names `brief.md`". Neither says whether Do refuses in that case. If the put-back before `prompt(2)` succeeds and attempt 2 exits 0, `_bring_in` audits against the same `before` (`leaves.py:3065`, `_audit_bundle` `:2783`). It finds nothing changed, copies in, and the bundle reads **BUILT** with no line at all. The criterion then expects a refusal line that the stated mechanism never produces. To pass, Do would have to carry the "changed by an earlier attempt" set from `prompt_for` into `_bring_in`/`_clean_after_builder`. Nothing in the brief asks for that state. It also conflicts with "A clean builder: nothing put back, no line, BUILT." The brief must say plainly which end state is expected: PLANNED and refused, or BUILT with a line. Otherwise the retry cell cannot be checked either way.
- [ ] **Which files are "past a 64 MiB total" depends on listing order.** (c) says "anything past a 64 MiB total for the bundle" is held by fingerprint only. `_bundle_listing` builds from plain `os.listdir(d)` (`leaves.py:2759`), and `_fingerprint` sorts only within a directory (`:2735`). Unless the brief fixes an order (sorted names, smallest first, `brief.md`/`notes.json` first), the same bundle can have `brief.md` put back on one host and only named on another. A test of the "past the 64 MiB total" Case can't then pin which entry is named. The order also decides whether the most important files (`brief.md`, `plan-advisory-cleared.json`) are always held in memory. The brief should fix it.
- [ ] **The anchors are cited as `main @ cb3131b`, but the target is offset.** The brief says "Every line here is on `origin/main` @ cb3131b (re-checked 2026-12-04)". In the target the anchors sit about 3 lines lower: `_bundle_listing` at `leaves.py:2755` (brief: `:2752`), `_audited` at `:2748` (`:2745`), `_audit_bundle` at `:2771` (`:2768`), `_planted_line` at `:2837` with the "not put back (#920)" text at `:2853-2856` (`:2834`, `:2849-2853`), `_do_build_command` at `:3193` (`:3190`), the listing at `:3273` (`:3270`), `prompt_for` at `:3279` (`:3276`), `ensure_notes` at `:1485` (`:1491`), and `_resolved_builder_family` at `:5415` (`:5412`). The brief tells Do to find anchors by symbol, so this won't break Do. But the brief's "re-checked" claim and its red-leg claim ("on main @ cb3131b, which behaves the same here") were not checked against the tree this run grounds on. Re-run the red legs against the real fold base once #1029 settles. The docs 04 anchors (`docs/04-do.md:333`, `:385`, `:413`, `:423`) do match.
- [ ] C1 Spec — Decide whether a changed rubric snapshot must be restored after Do or regenerated on the next run. The brief promises byte-for-byte restoration and requires the unchanged #976 test, which asserts that the snapshot is absent after refusal. `brief.md:16`, `brief.md:21`, `template/tests/test_evidence_provenance.py:720`
- [ ] T5 Judgment — Confirm merged and closed or rejected work by affected path before accepting the scope. The brief records a landed-history search for `driver.py` and `leaves.py` plus a topic-based PR search, and the single-commit review copy cannot verify path coverage for the full diff. `brief.md:60`
- [ ] **The brief contradicts itself on sibling scope, and the reviewer had to pick one side.** (c) (`brief.md:18`) keeps only the state-deciding names of a sibling. The Invariant (`brief.md:23`: "every pre-existing non-Do file in every bundle the builder can reach") and the fail-closed case (`brief.md:55`: "every pre-existing non-Do file … in every unheld sibling") demand everything. The implementation follows (c) (`leaves.py:3380`). Consequence, reproduced: the builder appends a finding to a **sibling's** `plan-advisory-cleared.json`. Do reaches BUILT, nothing is named, and the finding is hidden from that sibling's §6 and C6 accept-guard at its next Check. That is the brief's headline attack (`assemble.py:483`/`:505`), moved one bundle over. The same applies to a sibling's `auto-iterate.json` (budget), `deferred-findings.json`, `iteration-v*/` (first-attempt guard and iteration number) and `loop-telemetry.json` (`family`). A human must decide whether (c)'s narrowing is intended, which would mean updating the invariant and the fail-closed case, or whether siblings get the full hold.
- [ ] **The exit-time "held → skip" can be set up by the builder itself, so a sibling forgery goes through silently.** Location: `template/src/pdca_harness/leaves.py:3711` (held at exit: `return`, nothing named) and `drive_claim.py:300` (`claim_state`). The claim file is at a fixed, computable path under `process_dir/claims` (`drive_claim.py:84-95`). An unconfined builder can forge a sibling and leave `flock <claim> sleep 60 &` running. Repro (the builder flocks the sibling's claim file on its own descriptor and keeps it open): the sibling reads **COMPLETE**, this Do reaches **BUILT**, and nothing is named. A locker left running by an earlier Do makes the sibling read held at every later launch, so it is never checked again. The brief mandates "held at either check is skipped", and its residual list (`brief.md:29`) names a background process that *writes* after the check, but not one that *holds a lock* during it. A human should decide whether free-at-launch → held-at-exit should at least be named and refused (not undone). Without that, (c) is defeated by the same actor it defends against.
- [ ] **docs 04 widens the residuals beyond what the brief approved.** Location: `docs/04-do.md:506-512`. (1) "`pdca run` or `pdca publish` on another bundle … is undone": `cli._run` (`template/src/pdca_harness/cli.py:547`) takes no drive claim, so two `pdca run`s in two shells undo each other. B's copy-in `patch.diff` and its Check outputs (`check-gates.json`, `gate-logs/`, `SUMMARY.md`) are removed, and A's *clean* Do is refused. Brief (c) said "Held counts … another shell's run alike". Its lost-write residual names only a human `signoff` and a claim-write-release run. (2) "A bundle directory … the builder created is not checked. A forged set in it reads as its files say": a builder can pre-create `issue_N/` with a forged COMPLETE set for a queued, not-yet-planned issue, and that issue is then never planned or built. The brief lists neither residual. Both look like scope or fitness decisions that a reviewer accepting the docs wording would wave through.
- [ ] `template/src/pdca_harness/leaves.py:3551-3553` (`_undo`, "the whole bundle went: make it again"): `_changes` treats a missing sibling root as a deleted bundle (`leaves.py:3468-3469`), and `_undo` recreates it. A legitimate move during the build has the same effect. One example is the manual `completed/` archive convention (`cleanup.py:595`), which takes no drive claim. Moving `issue_X` → `completed/issue_X` while a Do runs brings back a partial `issue_X` at the top level: only the brief and the Do/Check/sign-off names. Per the `Config.find_bundle` / cleanup rule, the active copy wins over the archived one (`cleanup.py:596-601`), so a stale active shadow now hides the archived bundle. The docs 04 residual list (patch, "legitimate write … is undone") covers writes, not a whole bundle being moved. Decide whether a sibling whose root has gone should be named only, not recreated, or whether this residual should be documented.
- [ ] `template/src/pdca_harness/leaves.py:3628-3652` (`_InputHold.take`): any `OSError` while copying ANY sibling refuses THIS Do before launch. That includes a sibling under `completed/` with one unreadable file, and a `FileNotFoundError` from `os.lstat` (`leaves.py:3423`) when an unclaimed process renames or deletes a sibling entry between `listdir` and `lstat`. So one damaged archived bundle blocks every Do in the instance until someone fixes it by hand. Brief (d) asks for fail-closed on "a pre-existing protected file", and that reads as aimed at this bundle. For siblings, the brief's unknown-claim rule (name the sibling, refuse) would give the same safety, and the message would say which bundle is damaged rather than only one path. Whether an unreadable sibling should block all Do is a scope call.
- [ ] **The brief is built on two prerequisites that have not landed, and one of them is still being rebuilt.** `dependency-state.json` shows `976: ITERATE_DO` and `977: PLANNED`. The brief's whole design rests on #976 artefacts: "#976's refusal model", the "`EVIDENCE_OWNERS` table", "pre-launch listing", "scrub", "output directory". It also says the C4 base is "`$PDCA_VERIFY_BASE` = the folded #976 + #977 result". `EVIDENCE_OWNERS` does not exist anywhere under `$PDCA_TARGET` (a Grep finds nothing). #976 is in ITERATE_DO, so the interface this brief copies (refusal line format, scrub, owner-table names) can still change. That is the same way attempt 1 broke: it was built on #919 parts that were later dropped (brief l.7-9). Freeze the brief only after #976 is accepted, or turn the #976 interface it uses into explicit assumptions that the Do leaf must re-check.
- [ ] **The cited `path:line`s are neither main lines nor base lines.** The brief says lines are cited "on the target branch (the folded #976 + #977 base)". That base does not exist yet, and on main several anchors are wrong:
- [ ] **Part (c), sibling bundles, is a second logical change, and it reverses the tracker's own scope.** The issue body (notes.json) lists "a builder rewriting files outside its own bundle that a later beat reads (`pdca.toml`, templates, a sibling bundle) — needs #710 item 3" as an *accepted residual*. The brief brings it in on the strength of "assigned to this issue at the #976 sign-off". That sign-off is not in `notes.json` (`"comments":[]`), and the bundle has no `sources/` directory, so nothing in the inputs backs the claim. Part (c) has its own design surface that (a), (b), (d) and (e) do not have:
- [ ] **(c) uses `drive_claim.held` for something its contract rules out, and fails open in a destructive way.** The docstring (`drive_claim.py:261-273`) says `held` is "A read-only snapshot for a report that must promise nothing — never a refusal". It also says it "Fails closed the OPPOSITE way from `take`: a claim file this cannot even open or lock reads as NOT held" (`:276-280`). In this brief, "not held" means the driver *undoes the changes in that bundle*. So when a claim file is unreadable, the driver reverts a live run's legitimate writes: a deleted `patch.diff` is put back, a new `check-gates.json` is removed. That contradicts the brief's own rule (d) "fail-closed". `held` also takes and releases the real lock on each call (`:264-267`). Calling it on every sibling at launch and again at exit adds lock contention on other runs' `take`. The brief needs either a different primitive or a stated rule that an unknown claim state means "skip and refuse", never "restore".
- [ ] **(c)'s "held at either check" rule reverts legitimate work, and the residual hides this.** The rule is: "each change in a bundle not held at either check (launch or exit) is undone". A short run that claims a sibling, writes to it and releases it, all between this Do's launch and exit, is unheld at both checks. Its real output is then deleted or rolled back. The residual names only the non-flow case and says only that it "makes that Do refuse (fail-closed, re-run)". Under the stated rule, though, a human's `pdca-pdca signoff` writing `signoff-decision` in another shell is not just flagged: the driver **deletes it**. A re-run of this Do does not bring it back. The residual should say plainly that the human's or other run's write is lost, or (c) should flag sibling changes without undoing them.
- [ ] **The success criterion for (e) is not well defined, and its blast radius is not covered by any gate.** `brief.test_files` (`brief.py:181-193`) is a regex over the field's prose (`[\w./-]+\.\w+`). The brief does not say how "exact Test-file path(s)" is to be told apart from "any other path-shaped token". Is it the first backticked token? Every token with a `/`? This brief's own Test-file field holds `template/tests/test_do_input_hold.py` and also `test_evidence_provenance.py` in its prose, so the rule matters right here. The function's documented main caller is the iterate unlink (`brief.py:184-185`, "Used by the iterate transitions to unlink the shipped test"). It is also used by `leaves._do_residue` (`leaves.py:2449`). Criterion (f) lists test files that must "pass unmodified", but no cell covers a multi-test or prose-heavy field through the iterate unlink. Add a case that pins the parse rule, and one that covers the iterate unlink and `_do_residue` after the change.
- [ ] **(a)'s KeyboardInterrupt and raise paths sit outside the current capture, and the brief leaves the placement open.** On main, Do's capture is `except Exception` (`leaves.py:2424`), inside `worktree.lane_lock` (`:2422`), and around `_do_build_command`. The copy must be taken after `_record_loop_attempt` (`:2495`) and the rubric snapshot write, which both happen inside `_do_build_command`. The put-back must run on `BaseException`. The brief names three change sites (`driver.py:75`, the `_do_build_command` launch, the retry hook) and leaves open which one owns the `finally`. If it sits in `driver.py`, the copy is taken before the driver's own writes. If it sits in `_do_build_command`, it runs inside the lane lock, after `worktree.ensure` (`:2499`), and a setup failure there skips it. Name one owner for the snapshot/put-back lifetime, so a reviewer can check that the "copied after those writes" requirement and the "on KeyboardInterrupt" requirement are both met.
- [ ] **The 64 MiB total cap in (d) is undefined once (c) is in scope.** The brief does not say whether the sibling snapshots (`patch.diff`, `SUMMARY.md` and so on, for every bundle including `completed/`) count toward the 64 MiB. If they do, a large results tree pushes own-bundle files to "hash only". Every later change to them then becomes "changed, not restorable", and the result depends on how many bundles exist. If they don't, sibling memory use has no bound. State which one it is and add a case for it.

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
- Iteration delta (if iterating): Auto-iterate (round 2): rebuilding for the implementation-level findings — C5 Causal adequacy — Recover known entries when listing fails and identify any failed recovery — an accessible, replaceable `notes.json` stayed altered and unnamed after normal exit, a builder exception, and a halted retry. `template/src/pdca_harness/leaves.py:3347`, `template/src/pdca_harness/leaves.py:3429`; T3 Runtime — Confirm coverage on the accepted #1029 fold, including its sandbox suite — the supplied copy predates it, and frozen and local full-suite runs stopped on different host-sensitive checks. `gate-logs/T3-suite.log:3483`, `template/tests/test_leaf_sandbox_install.py:1295`; T5 Judgment — Restore files and trees on supported Windows Python 3.11–3.12 — with `os.fchmod` absent, both restorations failed and left the next Do with modified inputs. `template/src/pdca_harness/leaves.py:2912`, `template/src/pdca_harness/leaves.py:2943`; `template/src/pdca_harness/leaves.py:2886-2892` (`_swap_in`): if the target is or becomes a directory, it is first renamed aside (`:2887`). It is renamed back only on `OSError` (`:2890`). A `KeyboardInterrupt` between `os.rename(p, aside)` and `os.replace(tmp, p)` leaves `p` missing. Then `_put_back_tree`'s `except BaseException` (`:2950`) deletes `tmp`, which is the held good copy, so `sources/` or `iteration-v1/` is gone, not just left changed. A gone `iteration-v*/` changes the iteration number (`driver.py:363`). The window is a few syscalls and needs a second Ctrl-C during the put-back that follows a first one. The fix is cheap: catch `BaseException` for the rename-back in `_swap_in`, or skip the `tmp` deletion once the aside rename has happened. Severity P3.; `template/src/pdca_harness/leaves.py:3027-3038` (`_Hold.before_retry`) / `docs/04-do.md:397-398`: before a retry, only `audit.changed` is put back. Entries attempt 1 *planted* (new top-level audited names, such as a `plan-advisory-cleared.json` that was absent at launch, a new `plan-advisory-*.md`, or `iteration-v9/`) and Check/sign-off files it `held` stay in place while attempt N runs. The end-of-Do audit still scrubs them and refuses, so nothing reaches BUILT. But the doc sentence "a retry reads the bundle, `brief.md` included, as it was at launch" and the docstring at `:3028-3029` claim more than the code does. Either narrow the wording to "every entry that was there at launch", or scrub plants before the retry and carry them to the end-of-Do line, as `restored` already is. Severity P3.. Deferred, not addressed here: 7 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-11-30

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 5 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
