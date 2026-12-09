# Result — issue 1099 / builder-sandbox-gemini-include-directories-widening

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: 
- Success criterion: In the gated suite, using sibling A's fixture (monkeypatched `leaves._invoke_leaf_resilient`, `driver.advance` from PLANNED in a lane, `HOME` at a temp dir), for a gemini-family command builder whose argv carries `-s` and whose environment is clean:
  - An operator-configured builder-argv `--include-directories` value prints exactly one stderr line per Do containing `ran unconfined` and `gemini` whenever its resolved path neither equals nor lies inside `d` or `staging` (the invariant's containment rule).
  - Values are read the way gemini-cli reads them:
    - comma-separated and repeated;
    - `--include-directories=<v>` and the camel-case `--includeDirectories`;
    - `~`, `~/` and `%userprofile%` expanded against the cell's `HOME`;
    - relative paths resolved against the launch workdir, provided Do cites the gemini-cli site that resolves them. `resolvePath` only expands and normalises. If Do cannot cite the site, every relative value is unclassifiable and prints the line;
    - empty comma elements (`a,,b`, `a, b`) are dropped and trimmed, as `coerceCommaSeparated` does (`config.ts:124-132`, `.trim()` then `.filter(Boolean)`). They are not unclassifiable.
  - Cells:
    - `--include-directories <cfg.root>` → line;
    - another bundle via `~/…` or a relative path → line;
    - `a,<cfg.root>` comma form → line;
    - the output base itself, and a sibling Do's output directory under it → line;
    - `~` alone (an ancestor of everything under the temp `HOME`) and `/` → line;
    - an unrelated absolute path (`/etc`) → line;
    - another lane's worktree, and the operator's non-worktree checkout → line;
    - only the driver's own grants, meaning a value equal to `d` or `staging` or a subdirectory of either, → **no** line (guard);
    - no operator `--include-directories` at all → **no** line (guard).
  - **Fail-closed cells.** A value Do cannot classify prints the line. Two cells cover it:
    - a trailing bare `--include-directories` with no value → line;
    - a value that starts with `-` → line.
  - **Docs cell.** A doc-presence test asserts that #1098's `### Where the gemini builder runs` section in `docs/04-do.md` now names `--include-directories`, `context.includeDirectories` and `.gemini/settings.json`. It is modelled on `test_docs_04_says_where_it_runs_and_what_still_holds` (`template/tests/test_builder_sandbox_claude.py:1986` on `f475324`).
- Repo + branch target: eduralph/pdca-harness @ main (main only; no backport)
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

Review #1099 — Warn once when a Gemini Do builder’s operator-supplied include directories reach beyond its bundle or output directory, without changing how the sandbox launches.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The containment rule, one-warning contract, driver-only controls, and prerequisite verification base make the operator-visible outcome falsifiable (`brief.md:10`, `brief.md:19`, `brief.md:41`). |
| C2 Reproduction (red pre-fix) | PASS | With the production changes stashed and the tests retained, the prerequisite base produced zero warnings for the instance-root grant while both no-warning controls passed. The two malformed-option cases already warned on the base, so they are retained controls rather than new red cases (`template/tests/test_builder_sandbox_gemini_include_dirs.py:260`, `template/tests/test_builder_sandbox_gemini_include_dirs.py:336`, `template/tests/test_builder_sandbox_gemini_include_dirs.py:364`, `gate-logs/C4-verify.log:61`). |
| C3 Change | PASS | The change stays within argv-based reporting for the non-cwd-discovery Gemini launch. It preserves the sibling’s sandbox environment behavior and leaves settings-based grants out of the reader (`template/src/pdca_harness/leaves.py:5727`, `template/src/pdca_harness/leaves.py:5929`, `docs/04-do.md:1259`). |
| C4 Verification (red→green) | PASS | The independent stash/pop run went from 32 failing assertions across 33 tests to all 33 passing. Both widening and guard assertions exercised the real driver with a fake builder, matching the frozen C4 evidence (`template/tests/test_builder_sandbox_gemini_include_dirs.py:225`, `gate-logs/C4-verify.log:10`, `gate-logs/C4-verify.log:475`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Preserve the origin of each parsed grant and add a regression case — in the comma-path fixture, ending option parsing before the driver’s appended flags changed the warning count from one to zero even though the pinned yargs parser retained the operator’s grant. The exemption discards a matching value regardless of which argv tokens supplied it (`template/src/pdca_harness/families.py:530`, `template/src/pdca_harness/families.py:675`, `template/src/pdca_harness/leaves.py:216`, `template/tests/test_builder_sandbox_gemini_include_dirs.py:421`). |
| T1 Structure | PASS | The warning stays advisory in the existing launch flow, with no accept, STOP, workflow, or config changes. The new tests reach the actual driver entry point (`template/src/pdca_harness/leaves.py:5935`, `template/tests/test_builder_sandbox_gemini_include_dirs.py:229`, `gate-logs/C5-prod-path.log:10`). |
| T2 Shape | PASS | The updated docs passed independent lint, the 76-page site link audit, both base-commit checkers, and the checker tests. The frozen docs and host-parity runs agree (`.github/workflows/docs-check.yml:40`, `gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`). |
| T3 Runtime | NEEDS-HUMAN | Confirm the full runtime suite on a representative host — both frozen suites hit a Claude publisher PATH mismatch that passed locally on base and head. The local offline suite’s only failure was the installed `bwrap` trust check, also red on the base (UID 65534 rather than 0). Frozen update cases passed, but the local snapshot has no release tag to repeat them (`gate-logs/T3-suite.log:67`, `gate-logs/T3-suite.log:2106`, `gate-logs/T3-suite.log:5913`, `template/tests/test_leaf_sandbox_install.py:1299`). |
| T4 Contribution | N/A | The contribution artifacts are undrafted by design at Check. The mandatory contribution audit reruns at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | PASS | The affected-path search of merged history and the changed-file lists for all 12 closed-unmerged PRs found no equivalent Gemini include-directory reader. The related rejected backport concerned builder placement, and the merged Codex change retained Gemini’s existing grant (`docs/05-check.md:1058`, `template/src/pdca_harness/families.py:147`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether an argv-only warning is sufficient for the supported Gemini deployments — offline tests validate the driver message, but no real sandbox or native Windows launch was exercised, and settings, IDE, and late-loaded environment grants remain outside the warning’s coverage (`template/tests/test_builder_sandbox_gemini_include_dirs.py:225`, `docs/04-do.md:1252`, `docs/04-do.md:1259`). |

Prior art was checked at the gate evidence cutoff against canonical main and 389 closed PRs, 12 of them unmerged. The related records were [merged PR #1096](https://github.com/eduralph/pdca-harness/pull/1096) and [closed-unmerged PR #1088](https://github.com/eduralph/pdca-harness/pull/1088). The disposable target matched the reviewed patch and retained sibling A’s behavior on the stash leg.

If native Windows is in the supported release scope, use three fresh PLANNED bundles in a disposable instance with Gemini CLI v0.73.0 and a configured sandbox backend. Run `pdca run <id>` once with command-mode `gemini -s` alone, once with an operator include path inside the bundle, and once with a benign sibling directory outside the bundle and output directory. In Do stderr, expect no warning for the first two runs and exactly one Gemini `ran unconfined` line for the third. Check that the backend still starts.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue_1099 (gemini `--include-directories` widening)

Two lenses: correctness bugs the patch introduces, and reuse/simplification/efficiency. Line numbers are from the patched tree at `$PDCA_TARGET`.

**Result: no NEEDS-HUMAN findings.** I traced these paths and found them correct:

- **Removing the driver's own grants.** `gemini_include_dirs` (`template/src/pdca_harness/families.py:664-682`) removes each of the driver's own grants once. It matches on the exact `(said, value)` pair that `_gemini_parse` gives for the words `_builder_launch` appends (`template/src/pdca_harness/leaves.py:216`, after the operator argv). An operator's identical `--include-directories <d>` removes the same tuple either way, which is harmless. A `--` in the operator argv hides both the operator values and the driver's values from the parse. A trailing operator option that would swallow the driver's flag is already caught as unread by `gemini_argv_unconfined` before `_gemini_widened` runs (`leaves.py:5932-5934`).
- **The iteration-1 comma `TMPDIR` regression is fixed by design.** The driver's grants are never split or classified. The `DriverGrantsWithCommaAndPercent` guard pins this (`template/tests/test_builder_sandbox_gemini_include_dirs.py:724-744`).
- **The iteration-1 non-ASCII assertion issue is fixed.** The test's `_named` and the production reason both `json.dumps` the real path, so escaping matches on both sides (`leaves.py:6017`, test `:423-425`).
- **The Cygwin/MSYS2 iteration-1 finding is addressed.** `_windows_like` (`leaves.py:5940-5945`) is extracted, reused by `_gemini_sandbox_env` (`leaves.py:6048`), and used to fail closed for every operator value.
- **Fail-closed branches.** A non-string value, a `-`-leading value, a relative value under `--worktree`, a `%` in the path, a drive-relative result and a `realpath` error (`ValueError` on NUL is caught) each print the line rather than pass silently (`leaves.py:5982-6018`).
- **Quote stripping.** The `" " not in head` test in `_gemini_include_values` (`families.py:656-659`) strips quotes only from the `=` form, even when a space-form value itself contains `=`.
- **The edit to sibling #1098's test.** In `template/tests/test_builder_sandbox_gemini.py:242`, `--include-directories skills` becomes `--allowed-tools skills`. Both options are the same `list` kind, so the cell still proves "a value after a list option is not a subcommand". Under the new reading, the old cell would have printed the widening line because it grants the relative `skills`.
- **The test can fail.** C4 is red without the fix (32 failures) and green with it (`gate-logs/C4-verify.log`). The reader cells use `getattr`, as the brief requires.

Minor notes (P3 / informational, no action needed for acceptance):

- **Efficiency/reuse nit.** One launch parses the same spawned argv with `_gemini_parse` four times: two passes in `gemini_argv_unconfined`, then `_gemini_include_values` and `gemini_cwd_moved` (`families.py:651`, `:690`, called from `leaves.py:5978` and `:5982`). One `_GEMINI_OPTIONS` parse could feed both new readers. It runs once per Do, so the cost is negligible; simplification only.
- **Edge case, fails closed.** With `HOME=""` in the builder's environment, `~` resolves to `""`, which `posixpath.normpath` turns into `.`. That is joined to the lane and reported as widening (`leaves.py:5976-5977`, `families.py:707`). This may be a false positive against Node's `os.homedir()`, but it is degenerate and fails closed. Not worth a round.
- **T3 is red, but the red rows do not touch this diff's code.** They are `test_render_and_run.test_render_then_slice` (transient `overloaded_error 529` from a live leaf, `gate-logs/T3-suite.log:83-100`) and `test_leaf_workspace_admission…test_publisher_git_check_asks_with_the_environment_the_leaf_gets` for family `claude` (`gate-logs/T3-suite.log:2106`, `:5913`). This is the same publisher `PATH` failure the iteration-1 carry-forward recorded as red on the base too. The T3 log shows no failure in the gemini suites.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — Preserve the origin of each parsed grant and add a regression case — in the comma-path fixture, ending option parsing before the driver’s appended flags changed the warning count from one to zero even though the pinned yargs parser retained the operator’s grant. The exemption discards a matching value regardless of which argv tokens supplied it (`template/src/pdca_harness/families.py:530`, `template/src/pdca_harness/families.py:675`, `template/src/pdca_harness/leaves.py:216`, `template/tests/test_builder_sandbox_gemini_include_dirs.py:421`).
- [ ] T3 Runtime — Confirm the full runtime suite on a representative host — both frozen suites hit a Claude publisher PATH mismatch that passed locally on base and head. The local offline suite’s only failure was the installed `bwrap` trust check, also red on the base (UID 65534 rather than 0). Frozen update cases passed, but the local snapshot has no release tag to repeat them (`gate-logs/T3-suite.log:67`, `gate-logs/T3-suite.log:2106`, `gate-logs/T3-suite.log:5913`, `template/tests/test_leaf_sandbox_install.py:1299`).
- [ ] Validation — fitness-to-purpose — Decide whether an argv-only warning is sufficient for the supported Gemini deployments — offline tests validate the driver message, but no real sandbox or native Windows launch was exercised, and settings, IDE, and late-loaded environment grants remain outside the warning’s coverage (`template/tests/test_builder_sandbox_gemini_include_dirs.py:225`, `docs/04-do.md:1252`, `docs/04-do.md:1259`).
- [ ] **The tracker record is missing, so the problem statement can't be checked against it.** The cwd has only `brief.md`, `dependency-state.json` and `.claude/`. There is no `notes.json` and no `sources/`. The brief's authority is a ruling held somewhere else: "Split child C of #1032 (Plan ruling 2026-12-09, `sources/rulings.md` in #1032's bundle)". Its gemini-cli citations (`config.ts:124`, `:469-476`, `:717-720`, `resolvePath.ts:10-26`, v0.73.0) are also sourced only from "#1032's sources/rulings.md" (brief line 31). This leaf can check none of it. That includes the Reuse line that points at "#1032's `iteration-v4/patch.diff`". Copy the ruling and the gemini-cli excerpts into this bundle's `sources/`, or a human should confirm them at sign-off.
- [ ] **The prerequisite isn't accepted yet, but the falsifiability base needs its accepted result.** `dependency-state.json` lists `"1098": {"exists": true, "state": "PLANNED"}`. Falsifiability (brief line 23) sets `$PDCA_VERIFY_BASE` = "`main` folded with #1031 and sibling A's accepted result". The whole red→green argument rests on "A's reading makes `-s` + clean env confined". On `main` @ target, gemini is in `_SANDBOX_FAMILIES` (`template/src/pdca_harness/leaves.py:3943`), so `_unconfined_why` returns `""` for gemini whether or not `-s` is present (`leaves.py:4088-4094`). With 1098 not yet built, the C4 revert has no defined base. Two further gaps:
- [ ] **The invariant is broader than the success criterion, so the gate can't falsify the invariant.**
- [ ] **The fail-closed rule has no cell.** Line 22 says "Any value Do cannot classify prints the line (fail-closed)", but none of the five Cells (lines 17-21) and none of the Cases (line 30) exercises an unclassifiable value. Examples would be a bare `--include-directories` with no value, a value starting with `-`, an unexpanded `$VAR`, or an empty comma element `a,,b`. As written, a builder can skip fail-closed and the gate stays green. Add at least one cell.
- [ ] **"Covers" is ambiguous for ancestors and for the driver's own grants.** The criterion says "covers `cfg.root`, a bundle other than this Do's own, or the output base beyond this Do's own output directory", but never says whether these trigger the line:
- [ ] **The cwd_discovery gemini path is not covered.** The invariant cites only "`_builder_launch`'s non-cwd-discovery return, `leaves.py:5739`". A gemini builder set to `cwd_discovery = true` takes the other branch (`leaves.py:5716-5730`). That branch launches from `staging`, grants only `edit_root`, and is always unconfined. So relative paths resolve against a different workdir there, and the driver's own grants differ. The brief should say whether that branch is out of scope (it already prints the line) so that Do doesn't extend the reading to it.
- [ ] **The scope includes a second, unrelated docs deliverable.** Line 27 adds a `docs/04-do.md` note on residuals that this fix doesn't touch: "the bundle grant is kept, temp roots, and a planted workspace `.gemini/settings.json` … that is not read". No gate verifies that note. The settings-file residual is also something the Out-of-scope list (line 29) explicitly excludes from the fix. The note is reasonable, but it is extra review surface with no criterion. Either add a doc-presence check (the existing docs tests grep for phrases, e.g. `test_builder_sandbox_claude.py:1977-1993`) or drop it.
- [ ] **The gemini-cli parsing claims are unverified, and the cells depend on them.**
- [ ] C1 Spec — Confirm prior art by affected path before sign-off — the brief defines the containment rule and inherits #1032’s search, but the path-scoped Git query returned only the synthetic base and the bundle has no closed or rejected work records (`brief.md:11`, `brief.md:68`).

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
- Iteration delta (if iterating): Auto-iterate (round 2): rebuilding for the implementation-level findings — C5 Causal adequacy — Preserve the origin of each parsed grant and add a regression case — in the comma-path fixture, ending option parsing before the driver’s appended flags changed the warning count from one to zero even though the pinned yargs parser retained the operator’s grant. The exemption discards a matching value regardless of which argv tokens supplied it (`template/src/pdca_harness/families.py:530`, `template/src/pdca_harness/families.py:675`, `template/src/pdca_harness/leaves.py:216`, `template/tests/test_builder_sandbox_gemini_include_dirs.py:421`).; T3 Runtime — Confirm the full runtime suite on a representative host — both frozen suites hit a Claude publisher PATH mismatch that passed locally on base and head. The local offline suite’s only failure was the installed `bwrap` trust check, also red on the base (UID 65534 rather than 0). Frozen update cases passed, but the local snapshot has no release tag to repeat them (`gate-logs/T3-suite.log:67`, `gate-logs/T3-suite.log:2106`, `gate-logs/T3-suite.log:5913`, `template/tests/test_leaf_sandbox_install.py:1299`).. Deferred, not addressed here: 8 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-09

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 8 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
