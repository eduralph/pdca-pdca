# Brief — issue 1148 / template-integration-release-candidate-rule

> The Plan artifact (docs 02 §PLAN). Do reads ONLY this file.

- **Slug:** template-integration-release-candidate-rule
- **Defect:** The integration doc a rendered instance gets has no place for a
  **release-candidate rule** and does not say the branch map goes stale.
  `template/docs/INTEGRATION.md.jinja` §2 (lines 22–26 on `release/0.60`) asks for a per-area
  branch map, an override convention, cross-version cherry-pick rules and a
  master-vs-maintenance rule. It does not ask where a fix for a **candidate** goes while that
  candidate is tested. The guidance for §2, `template/PCDA/quality-cycle/05-repository-integration.md`
  §"2. Branch-target rules" (lines 49–56), has the same gap. Neither says the branch map
  names branches that change at each release (a new candidate branch, a retired maintenance
  branch), so the map has to be updated at every release step. The target's own release model
  has exactly this case. **On `main`** (not on `release/0.60`, whose `README.md` is 226 lines
  and has no candidates), `origin/main:README.md:237-241` says: the first candidate
  `vX.Y.0-rcN` cuts `release/X.Y`, candidate fixes land there, and `main` moves on. The
  self-hosting instance hit it in the 0.60 soak: its §2 named only `release/0.59` while
  `release/0.60` was live.
- **Success criterion:** With the patch applied, (a) the rendered `docs/INTEGRATION.md` §2 of
  a fresh `copier copy` has two new prompts after `Master-vs-maintenance rule`:
  **`Release-candidate rule:`** (TODO / none — where a fix for a candidate goes, where
  everything else goes meanwhile, how fixes travel between the lines, cite the project's own
  statement) and **`Live lines:`** (TODO — the branches the map names that are live now, and
  the release steps that change them: a release or candidate branch is created, a release
  ships, a maintenance branch is retired; updated through Act, as an act-log entry recorded
  with that release step); and (b) `05-repository-integration.md` §"2. Branch-target rules"
  lists the release-candidate rule beside the master-vs-maintenance rule and says the branch
  map's live lines change at release steps, so it is updated **through Act** at each such
  step (an act-log entry, A6), not only once at integration. §Maintenance (lines 179–185)
  is not edited and (b)'s text agrees with it: the release-step update is an Act update,
  never a mid-cycle edit. The template still renders and the root render suite stays green.
- **Falsifiability:** C4 cannot go red here, by design. Both files are classified
  non-behavioural by `engine/scripts/run-verify.sh` (`*.md.jinja`, `*.md`), so C4 exits 77
  `PDCA-UNVERIFIABLE` and the change goes to SUMMARY §6. INTEGRATION §4 lists docs-only
  bundles and edits under `template/PCDA/quality-cycle/` as human-only items, judged by
  reading. Red/green for (a) can be seen by rendering the template before and after the patch
  and grepping `docs/INTEGRATION.md` for the two labels. T2 (docs lint + site render) and T3
  (render + update-compat suites) are the advisory runtime evidence that nothing broke. This
  is the project's accepted path for a docs-only slice, not a Plan-blocking gap.
- **Invariant to restore:** Every release-model rule an instance needs in order to place a
  fix, including the candidate line and how current the branch map is, has its own prompt in
  the template's integration doc and its own line in the §2 guidance. Source: 05 §"2.
  Branch-target rules" ("Integration MUST declare …", `05-repository-integration.md:51`,
  on `release/0.60`) and the candidate model in `origin/main:README.md:237-241` (on `main`
  only; the target branch's README predates it). The template stays model-neutral: the
  prompts ask the instance to cite its own statement, and the 05 text must not assert
  *when* a release branch is created. ADR-0020 §4 (`docs/design/adr/0020-bug-track.md:130-131`)
  says "created when that release ships"; the `main` README says the first candidate cuts
  it. The guidance follows neither in its wording (it says "a release or candidate branch is
  created"), so Check should not read it as contradicting the ADR.
- **Repo + branch target:** eduralph/pdca-harness @ release/0.60. Release first, then merge
  forward to `main` (not a cherry-pick), per ADR-0020 §4 and INTEGRATION §2, as the issue
  states ("Fix for `v0.60.0-rc1`"; Milestone 0.60.0). The PR to `release/0.60` uses
  `Refs #1148`, not a closing keyword. The issue closes through the forward merge to `main`.
  Both files are byte-identical on `release/0.60` and `main` today, so the forward merge is
  clean.
- **Ordering note:** Independent of 1149: no shared files (two docs files here, doctor.py +
  test_doctor.py there) and a different target branch. Sizer: one slice, two prose files; no
  split.
- **Surfaces:** data
- **Difficulty:** low
- **Scope:** Add the two §2 prompts to `template/docs/INTEGRATION.md.jinja`, using the
  section's existing `- **Label:** TODO …` style. In
  `template/PCDA/quality-cycle/05-repository-integration.md` §"2. Branch-target rules", add
  one bullet for the release-candidate rule beside the master-vs-maintenance bullet, and say
  that the branch map names live lines and is updated at each release step. Word it so it
  agrees with §Maintenance as it stands: the live-lines update goes through Act (an act-log
  entry recorded with the release step), the same route as any integration update; it is
  not a mid-cycle edit. The `Live lines:` prompt is **informational**: it does not answer
  ADR-0020's open item on where the supported-release list lives
  (`docs/design/adr/0020-bug-track.md:382-383`) and adds no `pdca.toml` key. Don't link
  the ADR from the template. /
  out of scope: editing 05 §Maintenance; ADR-0020's [OPEN] supported-release list and any
  `pdca.toml` key for it; the item-2 summary in `docs/01-render-and-integrate.md:94` (already
  partial — it omits master-vs-maintenance — so not a contract); staged `vX.Y.Z` releases on
  `main` (a separate decision; README §Releases does not describe them); any driver change
  (the brief's `Repo + branch target` already carries a release-branch target); the Gramps
  worked-example table in 05 (illustrative, gramps's); this instance's own
  `docs/INTEGRATION.md` (already has both rules); a new render test (the issue's item 3 is
  conditional on a test that already checks §2's fields, and none does: `git grep` of
  `tests/` and `template/tests/` finds no assertion on §2 labels).
- **Cases:** none: one path
- **Repro instruction:** `git -C ../pdca-harness show origin/release/0.60:template/docs/INTEGRATION.md.jinja | sed -n 22,26p`
  shows four §2 prompts and no release-candidate or live-lines prompt.
  `git -C ../pdca-harness grep -n -i candidate origin/release/0.60 -- template/docs/INTEGRATION.md.jinja template/PCDA/quality-cycle/05-repository-integration.md`
  returns nothing.
- **External dependencies:** none
- **Test file:** none: docs-only slice. C4 exits 77 `PDCA-UNVERIFIABLE` → §6, judged by
  reading (INTEGRATION §4). The render suite `tests/test_render_and_run.py` and the update
  suite `tests/test_update_compat.py` (via `./engine/scripts/run-suite.sh`) are the template
  contract evidence.
- **Citations expected:** Do must cite path:line on `release/0.60` for every change:
  `template/docs/INTEGRATION.md.jinja:22-26`,
  `template/PCDA/quality-cycle/05-repository-integration.md:49-56` and `:179-185`. The
  README candidate model is cited as `origin/main:README.md:237-241` (it is not on
  `release/0.60`); do not cite it as a `release/0.60` line. Mirror the
  prompt shape of `template/docs/INTEGRATION.md.jinja:26` (`- **Master-vs-maintenance rule:** TODO (cite the project's own statement)`).
- **Prior-art check (triage cycles):** Merged history (`git log origin/main -- template/docs/INTEGRATION.md.jinja template/PCDA/quality-cycle/05-repository-integration.md`):
  the last touches are 355718d, f918fd8, a641742 and older, none about release candidates or
  the branch map. `release/0.60` has the same history. Closed-unmerged PRs touching either path
  (INTEGRATION §5 command): none. Open PRs touching either path: none. Text search for
  `candidate` in both files on both lines: none.
- **Supersedes:** none
- **Disposition hint:** likely-fix

Plan-review response: all five plan-reviewer findings taken. (1) The README citation is now
explicitly `origin/main:README.md:237-241`, and the invariant is grounded on 05 §2 on the
target. (2) The live-lines update goes through Act (act-log entry with the release step);
§Maintenance is not edited, so criterion (b) is meetable. (3) `Live lines:` is informational
and leaves ADR-0020's [OPEN] item alone (now out of scope). (4) The guidance stays neutral on
when a release branch is created. (5) `docs/01-render-and-integrate.md:94` is listed as out of
scope.

## STOP discipline

Draft only until Check sign-off. Pushing to a feature/draft branch and opening a
draft PR MAY happen during the cycle (useful for CI feedback). The PR MUST NOT be
marked ready before sign-off accepts.

## Iteration 1 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 1): rebuilding for the implementation-level findings — C4 Verification (red→green) — Decide whether the rendered-text red→green suffices for docs-only sign-off — both prompts appeared after restoring the patch, and the bundle verifier exited 77 because there is no per-fix test. `template/docs/INTEGRATION.md.jinja:27` `gate-logs/C4-verify.log:10`. Deferred, not addressed here: 6 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Full previous attempt preserved in `iteration-v1/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 2 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 2): rebuilding for the implementation-level findings — C5 Causal adequacy — Make the regression catch loss of candidate routing and live-branch details if the test is retained — both omissions are addressed in the shipped prose, yet removing those details from both rendered documents left the test green. `template/docs/INTEGRATION.md.jinja:27` `template/PCDA/quality-cycle/05-repository-integration.md:57` `tests/test_render_and_run.py:225` `tests/test_render_and_run.py:237`; Efficiency: `tests/test_render_and_run.py:200-218` repeats the whole fixture from `test_render_then_slice` (`:41-60`): copying the repo tree, `git init`, adding, committing, tagging and running `copier.run_copy`. That doubles the most expensive setup in a suite that already takes about 364 s (`check-gates.json` T3 `duration_secs`). The two §2 assertions only read files from the render. Either fold them into `test_render_then_slice` as a `subTest`, or render once in a shared `setUpClass` and use it in both cases. The 14-line fixture is also pasted almost verbatim, which a shared helper would remove.; Inaccurate docstring that also duplicates an existing parser: `tests/test_render_and_run.py:115-116` says the new `_section` follows "the rules `template/src/pdca_harness/rubric.py` reads a section by". They differ. `rubric.py:51-58,92` matches a heading after lowercasing and also as a prefix (`title.startswith(wanted)`), while the test matches the exact title. `rubric.py:64-71` treats a line that opens and closes a comment on the same line as visible and skips the whole line that opens a comment, while the test uses last-`<!--`-vs-last-`-->` logic. Matching the exact title is the right choice here: the rubric says section names match exactly or as a documented prefix. So the fix is to correct the docstring, for example "the same fence and comment rules, with an exact title match", instead of claiming the two parsers agree. The test cannot reuse `rubric._section` as it stands, because prefix matching would let a `… (old)` heading stand in, which the comment at `:96-98` explicitly rules out.. Deferred, not addressed here: 8 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Full previous attempt preserved in `iteration-v2/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 3 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 3): rebuilding for the implementation-level findings — C5 Causal adequacy — If retaining the regression, make it catch loss of the release-step update obligation — replacing the guidance's requirement to update the map at each step with a warning that it may go stale still passed, allowing the original staleness problem to recur. `template/PCDA/quality-cycle/05-repository-integration.md:58` `tests/test_render_and_run.py:78`; T5 Judgment — If retaining the regression, require both prompts in the same list as the master-vs-maintenance rule — moving the prompts under a separate “Historical examples” heading passed for both rendered files. `tests/test_render_and_run.py:130` `tests/test_render_and_run.py:170`. Deferred, not addressed here: 7 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Full previous attempt preserved in `iteration-v3/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 4 — carry-forward (from the previous attempt)
- Sign-off rationale: Drop the render test. The brief puts "a new render test" out of scope and sets "Test file: none"; rounds 2-4 were spent hardening a test the round-1 auto-iterate pulled in, not the fix. - Revert ALL changes under tests/ (tests/test_render_and_run.py, tests/copier_support.py, tests/test_update_compat.py): no parser, no setUpClass refactor, no §2 / §Maintenance wording pins. - Ship ONLY the two doc hunks, keeping this round's wording as is: template/docs/INTEGRATION.md.jinja (Release-candidate rule + Live lines prompts) and template/PCDA/quality-cycle/05-repository-integration.md §2 (the two bullets). The human judged that prose fit for purpose. - C4 exit 77 (PDCA-UNVERIFIABLE, docs-only) is the accepted path, judged by reading per INTEGRATION §4. Do not add any test to make C4 go red/green.
- Sign-off session carry-forward (captured live, before §9 flattened it):
  Drop the render test. The brief puts "a new render test" out of scope and sets "Test file: none"; rounds 2-4 were spent hardening a test the round-1 auto-iterate pulled in, not the fix.
  - Revert ALL changes under tests/ (tests/test_render_and_run.py, tests/copier_support.py, tests/test_update_compat.py): no parser, no setUpClass refactor, no §2 / §Maintenance wording pins.
  - Ship ONLY the two doc hunks, keeping this round's wording as is: template/docs/INTEGRATION.md.jinja (Release-candidate rule + Live lines prompts) and template/PCDA/quality-cycle/05-repository-integration.md §2 (the two bullets). The human judged that prose fit for purpose.
  - C4 exit 77 (PDCA-UNVERIFIABLE, docs-only) is the accepted path, judged by reading per INTEGRATION §4. Do not add any test to make C4 go red/green.
- Full previous attempt preserved in `iteration-v4/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).
