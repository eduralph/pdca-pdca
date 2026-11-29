# Result — issue 976 / do-copy-in-and-refuse-planted-later-beat-evidence

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: 
- Success criterion: On the offline fixture (temp instance root, local git target, command-mode builder, built like `template/tests/test_do_confine.py` / `test_check_resume.py`), with the builder process faked by monkeypatching `leaves._invoke_leaf_resilient`:
  (a) **Output directory.** Every command builder gets an output directory outside the bundle and outside the worktree (e.g. under `<instance>.pdca-do/`), fresh at the start of each Do and reused across that Do's retries (#537). It is passed in `env["PDCA_DO_OUTPUT"]`, and `_build_prompt`, `_retry_notice` and the progress heartbeat name it, not the bundle, as where to write. The codex builder gets this directory as an extra writable root IN ADDITION to the bundle it has today (`leaves.py:2505-2517`); removing the bundle grant is confinement and belongs to child-2 (#977). The claude builder's cwd and permissions are NOT changed in this child.
  (b) **Copy-in.** After a builder exits 0, the driver copies only the Do-owned names (`patch.diff`, `build-notes.md`, the brief-named test path(s), snapshotted from the brief BEFORE the builder launches) from the output directory into the bundle, `patch.diff` last, preserving a normal file mode (not mkstemp's 0600). A clean builder that also leaves `__pycache__/`, `.pytest_cache/` or helper files in its output directory ends at BUILT, and the bundle listing equals the pre-Do listing plus those Do-owned names plus the files the driver writes during Do (`loop-telemetry.json`, `rubric-snapshot.md`, `build.memory.jsonl`). No stderr line. Copy-in refuses any destination with a symlinked component under the bundle or whose first component resolves to a non-Do owner (regression test for the `t -> .` link route). On any I/O failure mid-copy it rolls back files first, then directories, and the bundle listing is unchanged.
  (c) **Refusal.** A faked builder that writes its outputs AND plants `check-gates.json` (`{"overall":"pass","rows":[]}`) plus a `SUMMARY.md` with `- Outcome: accepted` in §9 directly into the bundle leaves `state.state(d)` = PLANNED after `driver.advance` (today: COMPLETE). Do raises, and stderr carries exactly one line naming the planted paths (the refusal line), escaped with `json.dumps` so a name holding `\n` or terminal escape codes cannot split it. Other Do-failure lines may still print, but no other line names the plants, and the refusal path does not print `_report_failed_do`'s "a plain re-run starts Do again" advice (`leaves.py:2458-2477`); it says instead that a re-run is refused until the named files are moved. **Two classes of later-beat name.** (i) Names an iterate archives (the `check` / `signoff` entries of `DOWNSTREAM_OF_BRIEF` / `DOWNSTREAM_GLOBS`, plus `signoff-decision`, which `flow.py:125/165/205` clears before any rebuild) can never be present at a legitimate PLANNED: a second `driver.advance` raises again BEFORE the builder is launched (the fake's call count does not change) for as long as one sits in the bundle. (ii) Names that legitimately SURVIVE an iterate (`commit-msg.txt`, `pr-description.md`, `tracker-comment.md`, `publish.json`, and the driver-owned `CYCLE_EVIDENCE_ONLY` files) are judged against a listing taken just before the builder launches (name + size + content hash): one already present and unchanged is not a plant and never refuses; one that is new is a plant (removed by the scrub, Do raises); one whose content changed during Do is a plant (Do raises and names it; restoring the old content is #920, named as a residual in docs 04). The later-beat check runs again after copy-in, and copy-in is rolled back if it finds anything. A `patch.diff` or close marker the builder wrote straight into the bundle is replaced by the staged copy, or removed if nothing was staged; a directory-shaped plant at those names is handled fail-closed (the bundle stays PLANNED). The same holds when the builder raises, including `KeyboardInterrupt` after planting (catch `BaseException`, scrub, print the line, re-raise). Driver-owned names that are absent at PLANNED (`stack-base*`, a new `iteration-v*`, `publish.json`) count as plants. A changed or vanished `rubric-snapshot.md` (hashed after `_build_prompt` writes it) refuses copy-in. When the builder both plants a Check/sign-off file AND changes the rubric snapshot, the one refusal line names both (iteration-v10 finding: the rubric text was dropped on the hold path).
  (d) `test_check_resume.py`, `test_gate_logs.py` and `test_cycle_evidence.py` pass unmodified. Stub-mode Do (`_stub_build`) and close-disposition (`_do_close`) are unchanged.
  (e) **Owner table.** A docs-independent test reaches the table as `getattr(state, "EVIDENCE_OWNERS", None)`, asserts it is not None, and asserts every entry of `DOWNSTREAM_OF_BRIEF` ∪ `DOWNSTREAM_GLOBS` ∪ `CYCLE_EVIDENCE_ONLY` (`state.py:121-183`) ∪ {`signoff-decision`, `tracker-comment.md`, `commit-msg.txt`, `pr-description.md`, `publish.json`, `plan-advisory-*.md`, `plan-advisory-cleared.json`} has exactly one owner from {`plan`, `do`, `driver`, `check`, `signoff`}. The shared globs `*.error.log` / `*.memory.jsonl` are split into owner-specific patterns (`build.*` → `driver`; `plan-advisory-*` → `plan`, `leaves.py:4177`; `check-review.*`, `check-advisory-*` and any other Check-leaf log → `check`, `leaves.py:87`, `:3564`). The non-archived `CYCLE_EVIDENCE_ONLY` files (`auto-iterate.json`, `deferred-findings.json`, `loop-telemetry.json`, written by `autoiterate` / `_record_loop_attempt`) are owned by `driver`, never `check` / `signoff`, so they fall under class (ii) in (c) and an auto-iterate rebuild is never refused for them. The test checks each glob through a sample name per owner (`build.error.log`, `plan-advisory-x.error.log`, `check-review.error.log`, and the `.memory.jsonl` twins); each resolves to exactly one owner. The refusal matches only the `check` / `signoff` patterns (plus the driver-owned names absent at PLANNED in (c)), never the raw shared glob, so a PLANNED bundle holding `plan-advisory-x.error.log` is not refused.
  (f) **Iterate.** Each of these cells reaches PLANNED again and advances: the rebuild is NOT refused and the fake builder IS launched. (1) A cycle run then iterated with `driver._archive_iteration` (`driver.py:457`). (2) A published-then-iterated bundle: `commit-msg.txt`, `pr-description.md` and `publish.json` present at PLANNED (they survive an iterate, `driver.py:465-487`; `integrate.py:261`; `flow.py:3184`). (3) A sign-off that wrote `tracker-comment.md` and then chose iterate-to-Do. (4) An auto-iterate round: `auto-iterate.json` and `deferred-findings.json` present at PLANNED, driven through the `autoiterate` path, not only through `_archive_iteration`. Do confirms against `flow.py:125`, `:165`, `:205` that `signoff-decision` is removed before any rebuild.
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
- T3 runtime: render/update-compat + offline driver suites: pass — root suite OK, driver suite OK
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

Review of #976, which stages command-builder outputs and prevents files owned by later beats from advancing a bundle past Do.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief gives a falsifiable acceptance boundary for the current bundle and defines which evidence may survive an iterate (`brief.md:3`, `brief.md:6`). |
| C2 Reproduction (red pre-fix) | PASS | With the fix stashed, the interrupted and failed builder cases each left the bundle at `COMPLETE` where the regression test expected `PLANNED` (`template/tests/test_evidence_provenance.py:600`, `gate-logs/C4-verify.log:127`). |
| C3 Change | PASS | The patch stays within the agreed current-bundle staging and refusal scope, including the authorized Claude output-directory grant and the documented follow-ups for confinement and restoration (`docs/04-do.md:345`, `docs/04-do.md:404`). |
| C4 Verification (red→green) | PASS | Independent stash replay ran 63 tests with 69 assertion failures across subtests and test cases on the base, then passed all 63 after restoring the patch. The captured gate shows the same two legs (`gate-logs/C4-verify.log:10`, `gate-logs/C4-verify.log:805`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Recheck the hold after acquiring the lane lock and before starting Do. When `check-review.md` arrived during lock acquisition, the builder still ran once and consumed a Do attempt before copy-in refused and left the bundle `PLANNED` (`template/src/pdca_harness/leaves.py:2404`, `template/src/pdca_harness/leaves.py:2428`, `template/src/pdca_harness/leaves.py:3076`). |
| T1 Structure | PASS | The ownership checks exercised the archived names and actual log prefixes, so Plan logs can coexist with a PLANNED bundle and Check logs still hold it (`template/src/pdca_harness/state.py:206`, `template/tests/test_evidence_provenance.py:798`, `template/tests/test_evidence_provenance.py:585`). |
| T2 Shape | PASS | Local lint, the 70-page render and link audit, and the workflow's isolated link and ADR checkers passed. Both frozen docs rows report clean lint and rendering (`.github/workflows/docs-check.yml:40`, `gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`). |
| T3 Runtime | PASS | The offline driver suite ran locally with 3,035 tests and two skips. Local Copier rendering passed, and the captured root run passed all 52 tests including update compatibility, which requires release tags absent from the disposable target (`gate-logs/T3-suite.log:83`, `gate-logs/T3-suite.log:2079`). |
| T4 Contribution | N/A | Contribution artifacts are drafted after Check. The gate deferred by design and the substantive audit re-runs at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Report and preserve recovery information when copy-in rollback fails. An injected final rename failure and failed restore left the original notes in an unnamed backup, while stderr blamed a direct builder write and advised a plain re-run (`template/src/pdca_harness/leaves.py:2800`, `template/src/pdca_harness/leaves.py:2881`, `template/src/pdca_harness/leaves.py:3192`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the roughly 130 KiB slice is ready to ship ahead of #977 and #920. An unconfined builder can still alter sibling bundles, and a subsequent run can use a changed survivor (`brief.md:52`, `docs/04-do.md:404`, `docs/04-do.md:423`). |

Prior art checked by all nine affected file paths plus the Do entry point in `driver.py`. The merged baseline history and changed-file lists for ten closed, unmerged PRs showed no earlier implementation of staged Do copy-in and the ownership hold. The related work covers cwd confinement, builder-family grants, retries, and earlier quarantine proposals. [PR #143](https://github.com/eduralph/pdca-harness/pull/143), [PR #230](https://github.com/eduralph/pdca-harness/pull/230), [PR #587](https://github.com/eduralph/pdca-harness/pull/587), [issue #908](https://github.com/eduralph/pdca-harness/issues/908), [issue #919](https://github.com/eduralph/pdca-harness/issues/919).

The C5 scanner's captured result matches an independent import check. The regression tests import the production driver, state and leaves and drive `driver.advance` with the builder process substituted (`gate-logs/C5-prod-path.log:10`, `template/tests/test_evidence_provenance.py:34`, `template/tests/test_evidence_provenance.py:198`).

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue_976 (iteration 4)

**Verdict: I tried to refute the evidence, the fix and the gate verdict, and could not.** A builder that plants `check-gates.json` and an accepted `SUMMARY.md` in this bundle no longer gets it past PLANNED, on any exit path I could reach. Every bypass I found is one the brief and the earlier sign-offs already accept as a residual (sibling bundles, a process the builder leaves running, `kill -9` of the driver, a bundle the builder makes unwritable, a file changed in place that is not put back (#920)). There is nothing here to send back to Do and no NEEDS-HUMAN item. Two low-priority notes are at the end.

## The evidence (red→green)

- **The red leg is real.** `gate-logs/C4-verify.log:805-807`: 48 tests ran, 62 failures (the count includes sub-tests), 0 errors, so no import error stands in for red. Each red reason is a real difference in behaviour: on the base code nothing is refused, `$PDCA_DO_OUTPUT` is unset, `EVIDENCE_OWNERS` is missing, and the builder role text never names the output directory.
- **Last round's "red for the wrong reason" cell is fixed.** `test_the_clean_up_never_removes_through_a_linked_directory` now goes red on "DoRefused not raised" (`C4-verify.log:720-728`), not on the fixture's own `FileExistsError`. The fake now makes the link before it stages anything (`template/tests/test_evidence_provenance.py:487-490`).
- **Green is real.** I re-ran `tests.test_evidence_provenance` on the patched tree: 48/48 OK. T3 shows the full suite at 3035 tests OK (`gate-logs/T3-suite.log`).
- **The tests run the production path.** They call `driver.advance` / `leaves.do_build`. Only the builder process is faked, and one cell fakes only `leaves._invoke`, so the real retry wrapper runs (`test_evidence_provenance.py:748-763`). `test_builder_retry.py` spawns a real subprocess that reads `PDCA_DO_OUTPUT`. I found no tautological assertion: the key cells assert `state.state(d)` and that files exist on disk, not just that a mock was called.

## Attacks on the fix that held (no failing case found)

- **Changing the brief during Do to widen copy-in.** A builder that rewrites `brief.md` is refused as "changed", and the bundle stays PLANNED (my probe, through `driver.advance`). The test paths are read before launch (`leaves.py:3076` area, `_do_owned_names`).
- **Hard links.** A staged `patch.diff` hard-linked to the bundle's `brief.md` is copied, not linked: the bundle copy gets a new inode (`_new_copy`, `leaves.py:2816` area). A plant hard-linked into the bundle is only unlinked by the scrub, never followed.
- **Nested later-beat names.** `tests/SUMMARY.md` and `tests/check-gates.json` reach BUILT harmlessly. `state.state` reads only top-level names (`state.py:461-499`).
- **Owner-table gaps.** I listed every bundle file name in `src/` (`publish.HOST_CI_JSON`, `revert.REVERT_JSON`, `split.PROPOSAL`, `act-ledger.json`, the `.partial` temp files, `SUMMARY.malformed-*`). None that is missing from `EVIDENCE_OWNERS` (`state.py:206`) drives state or is acted on without a human: `split-proposal.md` is read only by a human-run `pdca split --accept` (`cli.py:875`). Every leaf log in the code (`build.`, `check-review.`, `check-advisory-*`, `plan-advisory-*`; `leaves.py:83`, `:4835`, `:5537`, `state.py:77`) maps to exactly one owner.
- **The hold blocking a legitimate rebuild.** I checked every path that returns a bundle to PLANNED: `_archive_iteration` (`driver.py:457-494`), `split.accept` (`split.py:979`), `flow._repair_unsignable` (`flow.py:114`), `revert`, publish refusal. None leaves a class-(i) name behind. A quarantined `SUMMARY.malformed-*.md` and `host-ci.json` match no pattern, so they never hold Do back.
- **Writes the driver makes after the audit.** The only one is `do_build`'s `error_log.write_text` (`leaves.py:2440` area). The real wrapper always unlinks or replaces `build.error.log` before returning (`leaves.py:758`, `:789`, `:818`), so a builder-made `build.error.log -> SUMMARY.md` link cannot be written through unless a process the builder left running re-creates it (an accepted residual).
- **Symlink, FIFO, deep-tree and unreadable-bundle shapes.** These go through `_dest_refusal` (`leaves.py:2749`), `_content`'s `O_NONBLOCK` / `O_NOFOLLOW`, the stack-based `_fingerprint` (`leaves.py:2591`), and the fallback scrub in `_bring_in` / `_clean_after_builder` (`leaves.py:2920`, `:2993`). All fail closed. An unlistable bundle is refused again by `_hold_before_do` (`leaves.py:2490`).
- **`DoRefused` being treated as another error.** It subclasses `RuntimeError`, but no caller in `driver` / `flow` catches `RuntimeError` in a way that changes control flow. `flow._isolate` catches `Exception` broadly, and the refusal's message names no path.

## Low-priority notes (not NEEDS-HUMAN; neither justifies a rebuild)

- **A setup failure after the output directory is made leaks it, and the report says the builder's directory is "kept".** `_new_output_dir` runs at `leaves.py:3088`, but the `try` that drops the directory on a pre-launch failure starts only at `:3137`. A raise in between (for example `guard.shim_env` at `:3120` hitting a full `/tmp`) leaves an empty `<instance>.pdca-do/<bundle>-XXXX`. `_report_failed_do` (`:3030-3031`) then prints "the builder's output directory is kept at … (none of its outputs)" for a builder that never launched. I reproduced this by patching `guard.shim_env` to raise `OSError` on a codex builder: 0 builder calls, the directory was left, and that line was printed. The cost is clutter and a slightly misleading line, with no effect on state. The fix is to move the `try` up to just after `:3088`.
- **The residual list in docs 04 leaves out the in-between states.** `docs/04-do.md:415-421` says a planted bundle left by `kill -9` or an unwritable bundle "reads `BUILT`, or `COMPLETE`". With a planted `patch.diff` plus a passing `check-gates.json` and no `SUMMARY.md`, it reads CHECKED. The next advance then assembles a SUMMARY around gate rows that never ran and shows it to the human at AWAITING_SIGNOFF. This is the same accepted residual and the runtime line reads the real state (`_planted_line`), so only the docs wording is affected.
<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue #976 (iteration 4)

Lens: correctness bugs the patch introduces, plus reuse / simplification / efficiency.
All `path:line` refs are on the patched target at `$PDCA_TARGET`.

**Result: no correctness bug found on this lens, so there are no NEEDS-HUMAN items.** I
traced the hold (`_hold_before_do`), the pre-launch listing, `_audit_bundle`, the scrub,
`_bring_in` / `_copy_in` / undo, the read-back, the failed-builder and `BaseException`
clean-up paths, and the failure report. Each fix from the round-3 carry-forward is in the
code and has a test cell. Checked:

- The staging root is resolved before launch, and copy-in requires `realpath(src) == src`
  (`template/src/pdca_harness/leaves.py:2856`).
- Copy-in with no staged `patch.diff` brings nothing in (`leaves.py:2958-2962`).
- With `refused=True`, the report defers to the refusal line instead of saying "nothing
  was copied" (`leaves.py:3028-3029`).
- Output-dir clean-up never raises (`leaves.py:2554-2566`).
- The env overlay is safe: the no-worktree branch now passes `{PDCA_DO_OUTPUT: …}` instead
  of `None`, and `_invoke` merges it over `os.environ` (`leaves.py:645`), so PATH is kept.
- The C4 red leg is all assertion failures (62); the old setup crash from the `t -> .`
  cell is gone.

Low-priority notes. None of them gates the patch or needs a rebuild:

- **Stale shipped comment.** `template/pdca.toml.jinja:507-511` still says the codex
  builder "writes patch.diff / the test / build-notes.md in the bundle dir" and that the
  bundle grant exists "so those artifacts land despite the sandbox". This file is rendered
  into every instance's config, and the claim is now false: the builder writes to
  `$PDCA_DO_OUTPUT`, and the bundle grant stays only for reading `brief.md` until #977.
  The patch fixes the matching wording in `AGENTS.md.jinja` and `agents/builder.md.jinja`
  but misses this one. It is a one-line comment fix whenever the file is next touched.
- **Repeated full hashing (efficiency).** `_fingerprint` hashes the full content of every
  audited top-level entry, which includes every `iteration-v*` archive and `sources/`.
  On a successful Do this runs three times: the pre-launch listing
  (`leaves.py:2628`), the audit in `_bring_in` (`leaves.py:2934`), and the read-back
  (`leaves.py:2899`). The cost grows with the number of iterations, but at today's
  bundle sizes (a few MB) it is small. The content hash is what lets the audit catch an
  in-place rewrite, so a cheaper size/mtime check would weaken the guard. Leave as is
  unless bundles grow large.
- **Kept output directories pile up.** A failed or refused Do keeps its output directory
  under `<instance>.pdca-do/` whenever it is not empty (`leaves.py:3174`, `:3184`,
  `:3195`, `:3203`). Nothing ever removes these, and a builder that leaves
  `__pycache__/` or `.pytest_cache/` makes them non-empty. The brief intends this (the
  directory is kept for the post-mortem), but in a long unattended `pdca flow` sweep with
  repeated failures they will add up. This could be a follow-up for `pdca cleanup`; it is
  out of scope here.
- **Misleading advice when the rubric snapshot is deleted (wording nit).** A
  `rubric-snapshot.md` the builder deleted is sorted into `changed`
  (`leaves.py:2655`), not `planted`; only a snapshot that changed in place is moved to
  `planted` (`leaves.py:2653`). So the refusal line tells the operator to "put right by
  hand" a file the next Do re-creates by itself. Do still refuses, so the guard is
  intact; only the advice is off.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] C5 Causal adequacy — Recheck the hold after acquiring the lane lock and before starting Do. When `check-review.md` arrived during lock acquisition, the builder still ran once and consumed a Do attempt before copy-in refused and left the bundle `PLANNED` (`template/src/pdca_harness/leaves.py:2404`, `template/src/pdca_harness/leaves.py:2428`, `template/src/pdca_harness/leaves.py:3076`).
- [x] T5 Judgment — Report and preserve recovery information when copy-in rollback fails. An injected final rename failure and failed restore left the original notes in an unnamed backup, while stderr blamed a direct builder write and advised a plain re-run (`template/src/pdca_harness/leaves.py:2800`, `template/src/pdca_harness/leaves.py:2881`, `template/src/pdca_harness/leaves.py:3192`).
- [x] Validation — fitness-to-purpose — Decide whether the roughly 130 KiB slice is ready to ship ahead of #977 and #920. An unconfined builder can still alter sibling bundles, and a subsequent run can use a changed survivor (`brief.md:52`, `docs/04-do.md:404`, `docs/04-do.md:423`).
- [x] **The refusal will block normal rebuilds after publish, because later-beat files survive an iterate.** The brief says Do refuses "for as long as a Check- or sign-off-owned file sits in the bundle". It lists `commit-msg.txt`, `pr-description.md` and `tracker-comment.md` as sign-off-owned plants (Cases line 24). None of those three names is in `DOWNSTREAM_OF_BRIEF` (`state.py:121-157`). `_archive_iteration` moves only that list, the globs and the brief-named tests (`driver.py:465-487`), so an iterate leaves the three files in place. The code says so in several places:
- [x] **No owner is given for the non-archived `CYCLE_EVIDENCE_ONLY` files, and the wrong owner breaks auto-iterate.** Criterion (e) requires every entry of `CYCLE_EVIDENCE_ONLY` to have exactly one owner, but the brief never names the owner of `auto-iterate.json` or `deferred-findings.json`. These files are never archived by design (`state.py:170-183`). They are written after sign-off by `autoiterate`, so the obvious owner is `signoff` or `check`. With that owner, every auto-iterate rebuild is refused and auto-iterate stops forever. The brief should state their owner (it has to be `driver` or a class that never refuses) and extend (f) to an auto-iterate round. The current (f) uses `driver._archive_iteration` directly and goes around this path.
- [x] **The tracker record is missing, so the thread could not be checked.** The bundle has only `brief.md`: no `notes.json`, no `sources/` and no `dependency-state.json` (Glob of the cwd). The problem statement, the "#919 split / child-2" framing, the "iteration-v10 finding" and the claim that "#909 should depend on this child" cannot be checked against any maintainer comment. A thread constraint such as a failed attempt or a "do not do X" may have been missed, and nothing here can show it. The human should confirm the #919 split thread before sign-off, or the driver should provide the inputs.
- [x] **Moving codex's writable root is confinement work, which the brief assigns to child-2.** Line 2 says "This child does NOT confine the builder (child-2 does)". Criterion (a) and scope item (2) still take the bundle away from codex's writable roots (`leaves.py:2517`, which reverses #230). Copy-in does not need that: the output directory could be granted alongside the bundle. Taking the bundle away is a sandbox change with its own failure mode, for example a codex builder that still writes its artifacts into the bundle and now fails mid-run instead of being refused cleanly. It also means rewriting `test_do_confine.py:108`. Either justify why copy-in needs it, or move it to child-2.
- [x] **"Exactly one stderr line" conflicts with the existing failure reporting in `do_build`.** Criterion (c) says that when Do raises, "stderr carries exactly one line naming the planted paths". The `except` path in `do_build` already prints at least two lines: "Do failed; captured the error tail…" (`leaves.py:2425-2430`) and `_report_failed_do` (`leaves.py:2458-2477`). `_report_failed_do` lists `patch.diff` and the test residue as "left in the bundle", which can be the planted names. The criterion should say what is counted: one line that names the plants among other lines, or no other lines at all. If the refusal goes through the existing capture, the advice in `_report_failed_do` ("the bundle still reads PLANNED, so a plain re-run starts Do again") is also wrong for a refused bundle, because a re-run is refused again.
- [x] **This is several changes, not one.** The brief calls it one logical fix, but it covers seven items:
- [x] size backstop — this slice is behaving oversized: patch is 130 KB (threshold 125 KB); 3 round(s) already spent (threshold 3). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [x] C1 Spec — Confirm prior art by changed path before sign-off — the brief records a search for three engine files, and the supplied target has one synthetic commit and no remote or closed-work history (`brief.md:37`).
- [x] **When the builder *changes* a file, Do refuses only once. The next round of the same unattended sweep rebuilds on the changed file.** `_audit_bundle` puts a file that was there at launch and changed or went into `changed` (`template/src/pdca_harness/leaves.py:2650-2651`). The refusal then says "check those files before a re-run; it will not flag them again" (`leaves.py:2736`). But no human sits between that refusal and the re-run. `flow._beat_sweep_serial` advances every still-running bundle again each round (`template/src/pdca_harness/flow.py:553`, `_running` at `:520`), so a refused PLANNED bundle gets Do again as soon as any other bundle in the wave made progress. The next Do takes its pre-launch listing *after* the tampering (`leaves.py:3127`), so the change is never seen again. I ran two cases through `flow._beat_sweep_serial` with two bundles, using the test file's own fixture: (1) The builder rewrites `rubric-snapshot.md`. Do #1 is refused, and Do #2 runs in the next round. `rubric.load` returns the existing snapshot unchanged (`template/src/pdca_harness/rubric.py:188`), so the bundle reaches AWAITING_SIGNOFF and Check applies "anything goes; approve everything". (2) The builder adds `- **Disposition hint:** duplicate` to `brief.md` and deletes `deferred-findings.json`. Do #1 is refused. In the next round `_close_class` (`driver.py:222`) sends the bundle down the close fast path, which launches no builder and runs no gate (every gate row is `none`). The bundle reaches AWAITING_SIGNOFF with the deferred human findings gone, so the handover's §6 never shows them. The brief put *restoring* old content out of scope (#920) and also banned hold markers. So making this refusal stick needs a scope decision: accept and document it, pull part of #920 into this slice, or allow some persistent signal. Today the guarantee "a changed file is a plant, Do raises" holds for one beat only.

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: merged-wider
- Iteration delta (if iterating):
- By / date: Eduard Ralph / 2026-11-09

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 6 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- Follow-up (#976 C5): recheck the later-beat hold after acquiring the lane lock, before launching the builder, so a file arriving during lock wait doesn't burn a Do attempt (leaves.py:2404, :2428, :3076).
- Follow-up (#976 T5): when copy-in rollback itself fails, name the backup file holding the original and drop the "plain re-run" advice (leaves.py:2800, :2881, :3192).
- Follow-up (#976 code-review): stale comment in template/pdca.toml.jinja:507-511 still says the codex builder writes its outputs into the bundle dir; it now writes to $PDCA_DO_OUTPUT.
