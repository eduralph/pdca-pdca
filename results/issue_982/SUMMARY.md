# Result — issue 982 / unconfined-check-leaf-refused-or-flagged

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: A Check reviewer or advisory re-runs the bundle's untrusted tests. A claude leaf (#936) and a codex one (#981) either run under the harness's policy or do not run. Every other leaf (gemini, antigravity, `generic`, `other`, a family of the instance's own) still runs with the operator's full read access, unless its argv is one of the claude shapes: `_check_leaf_confinement` returns "not confined" and the leaf is spawned (`template/src/pdca_harness/leaf_confine.py:1288`, `:1309-1318`). `pdca doctor` reports it (`doctor.py:363`, #917), but a run does not ask doctor, and nothing in the bundle says so. The human signs a review without learning that it ran unconfined.
- Success criterion: In the new test file, for a reviewer AND an advisory, with family `gemini`, `generic`, and a name of the instance's own:
  - (a) **Refused by default:** with no `[leaves.sandbox] posture_reason`, the leaf is not spawned. It is filed as #936's refusal is: a settled error log, `_FAIL_STARTUP`, "leaf did not run" in §6. The reason names the family and both ways out: run a claude or codex leaf, or record a `posture_reason`.
  - (b) **Accepted, never silent:** with a `posture_reason`, the leaf is spawned with the argv and seed it gets today, and §6 holds one row for it that names the leaf and its family, says it ran unconfined, and quotes the reason.
  - (c) The row says how the leaf WAS spawned, from a record written before the spawn. Assembling SUMMARY again after `posture_reason` or `family` changed gives the same row; a new Check with a confined leaf gives none. A leaf killed mid-run and refused on resume, its reason gone by then, keeps its row beside "leaf did not run". When the record cannot be written, the leaf is not spawned.
  - (d) A leaf the harness confines (claude; codex; `generic` or `other` in an allowed claude shape) is spawned as today and gets no row.
  - (e) `pdca doctor`'s posture row agrees with the run. Without a reason it stays a required `MISSING`, now says Check will not run the leaf, and still offers the reason as a way out. With one it is the `WARN` it is today.

  (a), (b) and (e)'s new text fail on the unpatched tree.
- Repo + branch target: eduralph/pdca-harness @ main
- Scope (one logical fix) / out of scope: What Check does with a reviewer or advisory the harness does not confine, what the bundle records about it, and what doctor says. The confinement decision stays in `leaf_confine.py`, which never imports `leaves` (`template/tests/test_leaf_confine_boundary.py`); doctor keeps using the spawn's own reading. Docs: 05 (`:1055-1061`, `:1096-1108`, and the posture-row text near `:1566-1585`; add a short table saying, for each built-in family and for custom ones, how its Check leaf is confined), 08 (`:426-430`), 09 (`:188`), 10 (an upgrade note beside #981's, `:122`, which must say outright: an instance that already has a `posture_reason`, say for `network_access`, and runs an unconfined reviewer or advisory gets no refusal; that reason now also accepts the unconfined leaf, and the §6 row is the sign. Reword the reason or move to a confined leaf. Also that a review filed before the upgrade gets no row), 11 (`:302`), the `posture_reason` comment and the gemini advisory example in `template/pdca.toml.jinja` (`:1023-1032`, `:849-856`), and the architecture pages: 08 §8.10 (the gemini row and "known gaps"), 09 (`:67`, which says non-claude Check leaves "are confined (#981, #982)": this refuses or records them, it confines none), 10 Q11 and R10. No ADR: this applies the rule #936 and #981 set, and they have none. / out of scope: confining gemini or any other vendor; an `antigravity` family (see Supersedes); letting a `[families.<name>]` table claim confinement, which the harness could not check; plan advisories (they run no patch); the builder; a per-leaf reason; the four side findings in the issue's comment (see Follow-up).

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

Review #982, which makes Check refuse an unconfined reviewer or advisory unless an operator records acceptance, and makes §6 show which accepted leaves ran.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm prior art by path for the full patch before sign-off. The brief records merged and closed-unmerged checks for the original surfaces, but the supplied target has one synthetic base commit and no remote, so the review could not confirm coverage for additional affected paths such as `template/src/pdca_harness/gates.py:247` and `template/src/pdca_harness/leaves.py:6544`. |
| C2 Reproduction (red pre-fix) | PASS | With the production patch stashed and the tests retained, Gemini still spawned as both reviewer and advisory without a posture reason. Both failed the spawn assertion in `template/tests/test_unconfined_check_leaf.py:231`. |
| C3 Change | PASS | The default refusal closes the silent launch path for both roles. The accepted path preserves argv, and doctor distinguishes an acceptable unconfined leaf from a confinement refusal, without requiring another configuration key. `template/src/pdca_harness/leaf_confine.py:1337`, `template/src/pdca_harness/doctor.py:366`, `template/tests/test_unconfined_check_leaf.py:308`. |
| C4 Verification (red→green) | PASS | The same 182 tests produced 154 assertion failures before the fix and all passed after it was restored. The frozen gate also shows passing green legs and assertion failures on red. `template/tests/test_unconfined_check_leaf.py:231`, `gate-logs/C4-verify.log:136`, `gate-logs/C4-verify.log:2426`. |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Classify a memory wrapper that exits before reaching the exec probe as a failed launch. The probe already returns false for that case, yet real subprocess runs for both roles left “may have run unconfined” in §6 even though the leaf did not execute. That asks sign-off to assess exposure where the runner has evidence of no launch. `template/src/pdca_harness/leaves.py:1004`, `template/src/pdca_harness/leaves.py:1030`, `template/src/pdca_harness/leaves.py:1100`, `template/tests/test_unconfined_check_leaf.py:480`. |
| T1 Structure | PASS | Reviewer and advisory records have distinct paths, and shared advisory IDs still retain separate entries. I reran the duplicate and default ID cases at both configured widths and checked that evidence is owned by Check and archived on iterate. `template/src/pdca_harness/state.py:366`, `template/tests/test_unconfined_check_leaf.py:516`, `template/tests/test_unconfined_check_leaf.py:684`. |
| T2 Shape | PASS | The family table matches the spawn decision. Docs lint, the 82-page render and internal-link audit, the relative-link and ADR scanners, and the permission-mode tests passed locally. The frozen docs and parity logs report clean lint and rendering. `docs/05-check.md:1253`, `gate-logs/T2-docs.log:11`, `gate-logs/host-ci-docs.log:11`. |
| T3 Runtime | PASS | The frozen run completed 62 root tests and 4,773 offline driver tests with five skips. Another 425 related tests passed locally. I also ran a real `systemd-run --user --scope` memory-bound Check for both roles and confirmed a missing reviewer executable left no run record. `gate-logs/T3-suite.log:95`, `gate-logs/T3-suite.log:3903`, `template/src/pdca_harness/leaves.py:382`. |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check. The gate deferred the audit to its publish rerun. `gate-logs/T4-contribution.log:10`. |
| T5 Judgment | NEEDS-HUMAN [impl] | Carry failed fresh-Check record cleanup through `pdca gates` and the subsequent `pdca run`. At widths 1 and 0, an unremovable prior advisory record prevented its spawn on direct run, but gates followed by run spawned the confined advisory and carried the obsolete record into §6. `template/src/pdca_harness/gates.py:1024`, `template/src/pdca_harness/leaves.py:7254`, `template/tests/test_unconfined_check_leaf.py:742`. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm that reusing an existing instance-wide posture reason is acceptable on upgrade. A reason recorded for network access also permits an unconfined Check leaf, and §6 surfaces that decision after launch. `docs/10-upgrading-an-instance.md:175`. |

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue 982 / unconfined-check-leaf-refused-or-flagged

**Result:** I could not refute the main fix or its red→green proof. I found one broken edge case
(low severity) and one shipped document the patch leaves out of date.

## Findings

- NEEDS-HUMAN [impl] — **A leaf whose earlier record cannot be removed is still spawned when Check
  continues as a resume** (`template/src/pdca_harness/leaves.py:7254`). The list of stuck records is
  built only in a fresh round (`{} if resume else gates.drop_unconfined_records(d)`) and is not kept
  anywhere. The gate run finds the stuck record first, but it only prints a warning
  (`template/src/pdca_harness/gates.py:1026`).
  - **Failing case:** a bundle back at BUILT holds an earlier `check-unconfined-advisory-lens.json`
    whose `unlink` fails, and `lens` is now a confined claude leaf. I ran it three ways:
    - `pdca run`: `lens` is refused, as intended.
    - `pdca gates`, then `pdca run`: `lens` is spawned.
    - Driver killed after the gate rows, then `pdca run`: `lens` is spawned.
  - **Effect:** in the last two, §6 says `lens` "ran unconfined" in this Check, which is false. An
    unconfined leaf is not exposed: its preflight has to rewrite the same record.
  - **Contradicts:** the brief ("If one cannot be removed, that leaf is not spawned"),
    `docs/05-check.md:1500`, and the docstring at `gates.py:1026`.
  - **Test gap:** `test_a_leaf_whose_earlier_record_stays_is_not_spawned`
    (`template/tests/test_unconfined_check_leaf.py:742`) covers only `pdca run`. Its neighbour at
    `:727` covers both entry points.
  - **Severity:** low. It needs a file that cannot be removed, and the error is a row too many, not
    a missing one.

- NEEDS-HUMAN [impl] — **A shipped process document still describes the old behaviour**
  (`template/PCDA/quality-cycle/03-cycle-automation.md:155`). It says a Gemini Check leaf "rests on
  its vendor's own sandbox" and that only `pdca doctor` objects until a reason is recorded. After
  this patch Check does not run that leaf without a `posture_reason`, and §6 names it when it does
  run. The paragraph also says nothing of `generic` or custom families, which now follow the same
  rule. The patch corrects the matching row in
  `docs/design/architecture/08-crosscutting-concepts.md:232` but touches nothing under
  `template/PCDA`. This file is rendered into every instance. The brief's docs list does not name
  it either.

## Attempted and not refuted

- **Red→green evidence** (`template/tests/test_unconfined_check_leaf.py`). I re-ran the new file on
  scratch copies: 42 tests pass with the patch. With `template/src` reverted there are 151 failures
  and no load or runtime errors, so the red leg fails on assertions. It drives the real
  `driver.run_issue`. Most cells fake only the vendor CLI, and `Started` spawns real commands.
- **Tests that cannot fail.** I made 12 one-line breaks in `gates.py`, `leaves.py`, `state.py` and
  `assemble.py` (such as no record before the spawn, no archive on iterate, no owner, or the record
  dropped on resume). The new file caught all 12.
- **The three findings carried forward from iteration 1.** A missing executable now gives only "leaf
  did not run". A fresh Check gets past an earlier removable record. Advisories that share an id
  each get a row, including three identical ones and families that differ only by case.
- **The row's text** (`template/src/pdca_harness/assemble.py:463`). Reasons and family names holding
  `NEEDS-HUMAN [impl]`, a ticked box, a code fence, a newline, an escape code or `<!--` still give
  one HUMAN row with no verdict.
- **Retry** (`template/src/pdca_harness/leaves.py:1424`). A transient failure before the start,
  followed by a successful run, gives exactly one "ran unconfined" row.
- **Existing suites.** `test_doctor`, `test_driver_slice`, `test_leaf_memory_cap`,
  `test_leaf_confine_boundary` and `test_codex_check_leaf_confine` pass on the patched copy (279
  tests, 5 skipped). I did not re-run the full T3 suite; its log shows 62 and 4773 tests, both OK.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue 982 (unconfined Check leaf refused or flagged)

Two lenses: correctness bugs the patch introduces, and reuse or simplification. I checked the refusal path (`leaf_confine._check_leaf_confinement` / `_LeafUnaccepted`), the record lifecycle (`leaves._Unconfined`, `state.unconfined_*`, `gates._start_afresh` / `drop_unconfined_records`), the §6 row (`assemble.unconfined_items`) and doctor's posture row. All of it is against the patched tree at `$PDCA_TARGET`. The round-1 carry-forward findings look fixed:
- A command that could not start now restores the earlier record instead of leaving "ran unconfined" behind (`over()`, `leaves.py:6582`).
- A fresh Check drops earlier records inside `run_gates`, before `_refuse_leftovers` could block on them (`gates.py:247-253`, `:1001`).
- Advisories that share an id get one entry each, keyed by `(family, nth)` (`leaves.py:6593-6598`, `_nth_alike` `:6615`). `spec` identity holds through `_advisory_picks` (`leaves.py:7222-7224`).

The handler order in doctor is right: `_LeafUnaccepted` is caught before `_LeafNotSpawned` (`doctor.py:272-275`). I found no blocking correctness bug. Findings:

- NEEDS-HUMAN [human] — **A memory-bounded unconfined leaf no longer gets the argv it gets today.** Success criterion (b) says an accepted leaf "is spawned with the argv and seed it gets today". `_LeafHarvest.run` now gives every `_Unconfined` leaf an `on_spawn` (`template/src/pdca_harness/leaves.py:1433`). Under a memory bound, that puts the harness's exec probe (`python -I -c _EXEC_PROBE <fd>`) between the wrapper's `--` and the leaf's command (`leaves.py:995`, `:1029`, `_exec_watched` `:1067`). With `on_spawn` set, the `#!/usr/bin/env` pre-check (`leaves.py:970-979`) also runs for these leaves. The patch rewrites the pin to match: `assertWrapped` → `assertProbed` (`template/tests/test_leaf_memory_cap.py:276`). The probe execs the same command, so the effect is the same. This is the price of the round-1 fix that tells a real start from an intended one. It is still a stated deviation from (b), so a human should accept it, or word (b) to allow it.
- NEEDS-HUMAN [impl] — **An unlistable bundle crashes Check instead of filing the leaf.** `run_check_leaves` calls `gates.drop_unconfined_records(d)` outside any handler (`template/src/pdca_harness/leaves.py:7254`). That function lists the bundle and raises `OSError` when it cannot (`gates.py:1010-1013`). The same is true of `_start_afresh` in `run_close_gates` (`gates.py:532`) and the `earlier` listing in `run_gates` (`gates.py:247`), which runs right after `_refuse_leftovers` caught the same `OSError` and turned it into a refusal (`gates.py:1001-1006`). An exception that escapes leaves the round without a settled leaf outcome, which is the class round 1 flagged under T5. It fails safe (nothing is spawned), so severity is low. The fix is to refuse the way `_refuse_leftovers` does, or to treat every leaf as stuck so each one is filed `_FAIL_STARTUP`.
- **Reuse / placement (P3, no action needed):** `drop_unconfined_records` (`template/src/pdca_harness/gates.py:1010`) only touches bundle files through `state.unconfined_records`. It is called from both `gates` and `leaves` (`leaves.py:7254`), so it would sit more naturally in `state.py` beside `unconfined_record` / `unconfined_records` / `unconfined_runs` (`state.py:366-397`). That would also drop the `leaves → gates` call for a state operation.
- **Imprecise but intended (no action):** `_Unconfined.over` leaves "may have run" when a memory wrapper died before its probe ran (a `LeafError`, not `_FAIL_STARTUP`) (`template/src/pdca_harness/leaves.py:6582-6591`). In that case the leaf certainly did not run. It errs on the side of reporting, and `test_a_bounds_wrapper_that_died_first_says_no_more_either` pins it on purpose, so I am only noting it.

Apart from the two NEEDS-HUMAN bullets above, I found no correctness defect the diff introduces.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] C1 Spec — Confirm prior art by path for the full patch before sign-off. The brief records merged and closed-unmerged checks for the original surfaces, but the supplied target has one synthetic base commit and no remote, so the review could not confirm coverage for additional affected paths such as `template/src/pdca_harness/gates.py:247` and `template/src/pdca_harness/leaves.py:6544`.
- [x] C5 Causal adequacy — Classify a memory wrapper that exits before reaching the exec probe as a failed launch. The probe already returns false for that case, yet real subprocess runs for both roles left “may have run unconfined” in §6 even though the leaf did not execute. That asks sign-off to assess exposure where the runner has evidence of no launch. `template/src/pdca_harness/leaves.py:1004`, `template/src/pdca_harness/leaves.py:1030`, `template/src/pdca_harness/leaves.py:1100`, `template/tests/test_unconfined_check_leaf.py:480`.
- [x] T5 Judgment — Carry failed fresh-Check record cleanup through `pdca gates` and the subsequent `pdca run`. At widths 1 and 0, an unremovable prior advisory record prevented its spawn on direct run, but gates followed by run spawned the confined advisory and carried the obsolete record into §6. `template/src/pdca_harness/gates.py:1024`, `template/src/pdca_harness/leaves.py:7254`, `template/tests/test_unconfined_check_leaf.py:742`.
- [x] Validation — fitness-to-purpose — Confirm that reusing an existing instance-wide posture reason is acceptable on upgrade. A reason recorded for network access also permits an unconfined Check leaf, and §6 surfaces that decision after launch. `docs/10-upgrading-an-instance.md:175`.
- [x] **A leaf whose earlier record cannot be removed is still spawned when Check continues as a resume** (`template/src/pdca_harness/leaves.py:7254`). The list of stuck records is built only in a fresh round (`{} if resume else gates.drop_unconfined_records(d)`) and is not kept anywhere. The gate run finds the stuck record first, but it only prints a warning (`template/src/pdca_harness/gates.py:1026`).
- [x] **A shipped process document still describes the old behaviour** (`template/PCDA/quality-cycle/03-cycle-automation.md:155`). It says a Gemini Check leaf "rests on its vendor's own sandbox" and that only `pdca doctor` objects until a reason is recorded. After this patch Check does not run that leaf without a `posture_reason`, and §6 names it when it does run. The paragraph also says nothing of `generic` or custom families, which now follow the same rule. The patch corrects the matching row in `docs/design/architecture/08-crosscutting-concepts.md:232` but touches nothing under `template/PCDA`. This file is rendered into every instance. The brief's docs list does not name it either.
- [x] **A memory-bounded unconfined leaf no longer gets the argv it gets today.** Success criterion (b) says an accepted leaf "is spawned with the argv and seed it gets today". `_LeafHarvest.run` now gives every `_Unconfined` leaf an `on_spawn` (`template/src/pdca_harness/leaves.py:1433`). Under a memory bound, that puts the harness's exec probe (`python -I -c _EXEC_PROBE <fd>`) between the wrapper's `--` and the leaf's command (`leaves.py:995`, `:1029`, `_exec_watched` `:1067`). With `on_spawn` set, the `#!/usr/bin/env` pre-check (`leaves.py:970-979`) also runs for these leaves. The patch rewrites the pin to match: `assertWrapped` → `assertProbed` (`template/tests/test_leaf_memory_cap.py:276`). The probe execs the same command, so the effect is the same. This is the price of the round-1 fix that tells a real start from an intended one. It is still a stated deviation from (b), so a human should accept it, or word (b) to allow it.
- [x] **An unlistable bundle crashes Check instead of filing the leaf.** `run_check_leaves` calls `gates.drop_unconfined_records(d)` outside any handler (`template/src/pdca_harness/leaves.py:7254`). That function lists the bundle and raises `OSError` when it cannot (`gates.py:1010-1013`). The same is true of `_start_afresh` in `run_close_gates` (`gates.py:532`) and the `earlier` listing in `run_gates` (`gates.py:247`), which runs right after `_refuse_leftovers` caught the same `OSError` and turned it into a refusal (`gates.py:1001-1006`). An exception that escapes leaves the round without a settled leaf outcome, which is the class round 1 flagged under T5. It fails safe (nothing is spawned), so severity is low. The fix is to refuse the way `_refuse_leftovers` does, or to treat every leaf as stuck so each one is filed `_FAIL_STARTUP`.
- [x] **Record timing: the named peer contradicts three listed Cases.** The brief says "the §6 row told from a record of the run … `leaves._record_review_leaves` (`leaves.py:6274`)". That peer is written only *after* a review was filed: `run_review` returns early when `_run_review_sandboxed` is False (`leaves.py:6268-6271`), before `_record_review_leaves` runs at `:6272`. Its record is also keyed to the review's digest (`"review_sha256": _review_digest(d)`, `:6290`; `review_leaves` returns None on a mismatch, `:6306-6316`). If Do mirrors it, three cells break:
- [x] **"Older harness" and "record not written" are the same state on disk, and the brief gives them opposite outcomes.** Cases: "*A review an older harness filed* → nothing recorded, so no row". Fail-closed rule: "spawned and that could not be recorded → §6 says … not known". With no record present, §6 cannot tell these apart. The peer resolves this exact cell the *other* way: `reviewer_vendor_item` turns "no record" into a "not known" row covering both "an older harness filed the review, or its record was not written" (`assemble.py:431-441`). The brief should name the rule that tells them apart: a marker written before spawn, an attempt-format version, or "no record ⇒ no row" with the not-known leg dropped. Otherwise Do picks one and Check flags the other.
- [x] **Where the row is stored when several leaves record at once is unsaid.** "*Several unconfined leaves in one Check* → one row each, also when they run at once" says what must happen, not how. Advisories run on a thread pool (`leaves.py:6941`, `_run_advisory_sandboxed` → `_confine_and_seed` at `:7128`). One shared JSON record like `check-reviewer.json` (`state.py:155`, rewritten whole by `_replace_record`) would lose writes under concurrency. The "Facts for Do" line points to the alternative, a driver-written file among `check-advisory-*.md` (`assemble.py:462-472`). That glob is keyed on leaf ids the operator chooses, and `decorrelation` is already reserved there. An advisory whose id matches the new note's name would collide, and the brief does not list that cell. State the storage rule: one record per leaf, keyed by role and leaf id, under a name no leaf id can take. Or name the lock.
- [x] **The brief says two different things about a missing record.** The Cases say "*A review an older harness filed* → nothing recorded, so no row". The fail-closed rule says "If it was spawned and that could not be recorded, §6 says the leaf's confinement is not known." In both cases there is no record on disk, so at assemble time the two look the same. The brief does not say how to tell them apart. Its own peer, `assemble.reviewer_vendor_item` (`assemble.py:436-445`), settles the same question the other way: if no record goes with a review, it writes a row that says "not known", whether an older harness filed it or the write failed. Criterion (c) cannot be checked until the brief picks one rule. Either an older review gets a "not known" row, as #710 does, or a failed write gets no row, which goes against the brief's own invariant.
- [x] **Criterion (c) needs a new persisted record, and the brief never names or specifies it.** "Assembling SUMMARY again after `posture_reason` or `family` changed gives the same row" means the driver must write down, at spawn time, the family, the confinement result and the reason in force, for every reviewer and every advisory. That includes leaves run at once under `check_leaf_concurrency`, and the record must survive a #369 resume. The existing `check-reviewer.json` (`state.py:155`) only covers the reviewer. `_run_review_sandboxed`'s caller deletes it at the start of every round (`leaves.py:6265-6267`), and it is written only after a review is filed (`leaves.py:6271`). That clashes with "Spawned, then failed or filed nothing → the row is there". The "Facts for Do" point at `check-advisory-*.md` files, but the reviewer is not an advisory. Also, a driver-written `check-advisory-<x>.md` sits in the same glob as real leaf ids (`assemble.py:479`), so a name like `unconfined` could collide with an operator's advisory id. The brief should name the artifact, its key (per leaf id), when it is written (before spawn) and how it is archived. Otherwise Do designs that state format with no spec to check it against.
- [x] **The issue ruled doctor out, and the brief brings it in.** The issue body says "Out of scope: claude (#936), codex (sibling follow-up), posture record and doctor rows (#917)." The brief makes doctor criterion (e) and lists three `test_doctor.py` cells it will change. Keeping doctor in step is defensible, since a refusal makes the "refused" text at `doctor.py:367-369` false. But it goes against the reporter's stated scope, and the brief does not say so. Flag it for the human alongside the two items the brief already lists under Supersedes.
- [x] **The brief drops the goal the issue actually states.** The issue asks for "a family-level 'how is this leaf confined' declaration … Each family states how its Check leaf is confined" and for "antigravity support". The brief drops both under Supersedes (1)/(2) and swaps in a docs table. The reasoning is sound: a key an instance sets is not something the harness can check, and #1097 is still open. But merging will *close* #982 ("Merging this closes #982"), and part of what the reporter asked for will be unbuilt, with no follow-up issue for it. #1290 only takes the four side findings. Either keep #982 open, or file the dropped part, or have the human accept closing it.
- [x] **A reason already in place becomes an acceptance without any warning.** The brief does name the cost ("one written for `network_access` also lets an unconfined leaf run"). The upgrade case it does not cover: an instance that already set `posture_reason` for `unsandboxed_commands`/`network_access` and runs a gemini reviewer sees no refusal and no doctor change. The only sign is a new §6 row, so the operator never actively accepts the new meaning. The docs 10 upgrade note should say this case outright. As written it is only listed as "an upgrade note beside #981's", which nothing checks.
- [x] **The docs work is large enough to count as a second change.** On top of the fix, Do must write a new per-family confinement table in docs 05 and edit docs 08/09/10/11, two `pdca.toml.jinja` blocks and architecture 08 §8.10, 09 `:67` and 10 Q11/R10. It also touches three existing test files. I verified the architecture 09 claim is real (`docs/design/architecture/09-build-order-and-roadmap.md` says "#981, #982"), so correcting that is needed. The new table, though, is a "while we're here" addition: no criterion verifies it. Either drop it or add a check for it.
- [x] **I could not verify the dependency and conflict ids.** `gh` is not logged in on this host, so I could not resolve #1287, #1129, #1290 or #1097. There is no `dependency-state.json`. `Conflicts with: 1287` and the wave order "1129, then 1287, then this one" are taken on trust. If #1287 lands first and moves `leaves.py`, the brief's line numbers go stale, as its Ordering note admits. The human should confirm #1290 exists before the "Follow-up" claim is relied on.
- [x] size backstop — this slice is behaving oversized: patch is 131 KB (threshold 125 KB). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [x] C1 Spec — Confirm prior art for the added driver and state lifecycle paths before sign-off. Plan records a merged and closed-unmerged search for confinement, doctor, and assembly, and the disposable target has one commit and no remote (`brief.md:56`, `template/src/pdca_harness/driver.py:127`, `template/src/pdca_harness/state.py:304`).
- [x] **"Never silently" does not hold against the code the row is about** (`template/src/pdca_harness/assemble.py:463`; claimed at `docs/design/architecture/08-crosscutting-concepts.md:248` and in Q11, `docs/design/architecture/10-quality-risks-glossary.md:30`). The only trace of an accepted leaf is a file in the bundle, and that leaf's untrusted tests run with the operator's full write access. I had the faked CLI delete `check-unconfined-review.json` (and, separately, the advisory's record) before it exited. The bundle still reached sign-off, with no row and no stderr line. The driver does not look at the record again after the leaf returns. Decide whether this falls under the open provenance gap, R11 / #1289 (`10-quality-risks-glossary.md:47`), in which case the two docs claims need that limit. The alternative is that the driver checks the record after the leaf ends and puts it back.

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
- By / date: Eduard Ralph / 2026-12-26

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 10 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- Follow-up: a stuck check-unconfined-* record is not honoured when pdca gates precedes pdca run; an unlistable bundle raises instead of filing a refusal (#982)
- Follow-up: template/PCDA/quality-cycle/03-cycle-automation.md still describes the pre-#982 Gemini posture
