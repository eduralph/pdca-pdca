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

Review #1099, which should warn once when an operator’s Gemini `--include-directories` grants access beyond this Do’s bundle and staging directory.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm prior art by affected path before sign-off — the brief defines the containment rule and inherits #1032’s search, but the path-scoped Git query returned only the synthetic base and the bundle has no closed or rejected work records (`brief.md:11`, `brief.md:68`). |
| C2 Reproduction (red pre-fix) | PASS | On the folded base, the instance-root grant reproduced the missing warning with zero lines instead of one. The bare flag and space-separated dash-leading cells already warned via #1098, so they are guards rather than new reproducers (`gate-logs/C4-verify.log:47`, `template/tests/test_builder_sandbox_gemini_include_dirs.py:319`). |
| C3 Change | PASS | The normal Gemini launch now reports widening without turning off its sandbox. The `cwd_discovery` branch and settings-file grants remain outside the change (`brief.md:18`, `template/src/pdca_harness/leaves.py:5931`, `docs/04-do.md:1227`). |
| C4 Verification (red→green) | PASS | Stashing the patch while retaining the new test gave 24 assertion failures, including the docs cell. Restoring it gave 26 passing tests across both Gemini modules, matching the frozen red and green legs (`gate-logs/C4-verify.log:10`, `gate-logs/C4-verify.log:369`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Keep driver-only launches from reporting operator widening — under a comma-bearing `TMPDIR`, the shipped no-operator test passes on the base but prints one warning with the patch because it splits the driver’s own grant paths into outside fragments (`template/src/pdca_harness/leaves.py:5930`, `template/src/pdca_harness/families.py:668`, `template/tests/test_builder_sandbox_gemini_include_dirs.py:314`). |
| T1 Structure | PASS | The regression asserts the actual Do stderr and sandbox environment on a Git-backed lane. The fixture replaces the external builder, not the driver decision being tested (`template/tests/test_builder_sandbox_gemini_include_dirs.py:134`, `template/tests/test_builder_sandbox_gemini_include_dirs.py:197`, `template/tests/test_builder_sandbox_gemini_include_dirs.py:284`). |
| T2 Shape | PASS | Docs lint, the 76-page render and link audit, and the workflow’s checker tests and base checkers all passed locally. The frozen docs and parity runs agree on lint and rendering (`.github/workflows/docs-check.yml:40`, `gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`). |
| T3 Runtime | NEEDS-HUMAN | Confirm runtime on a representative host — the frozen render and driver runs failed on the same Claude publisher `PATH` mismatch, which passed here on base and head. Both local reruns instead failed on the installed `bwrap` ownership check, also red on the base (UID 65534 rather than 0). The frozen update checks passed, but the local snapshot has no release tag to repeat them (`gate-logs/T3-suite.log:67`, `gate-logs/T3-suite.log:2106`, `gate-logs/T3-suite.log:5914`, `template/tests/test_leaf_sandbox_install.py:1299`, `template/src/pdca_harness/leaves.py:663`). |
| T4 Contribution | N/A | The PR description and commit message are drafted after Check. The substantive contribution audit runs at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Make the path assertion reliable for non-ASCII directories — the families-override test failed under an accented `TMPDIR` despite the correct warning because stderr JSON-escapes the path and the assertion expects literal characters (`template/src/pdca_harness/leaves.py:5978`, `template/tests/test_builder_sandbox_gemini_include_dirs.py:301`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether an argv-only warning is sufficient when settings can still widen access silently — the fake-builder runs prove the driver warning, but actual Gemini v0.73.0 parsing and sandbox access were not exercised (`brief.md:61`, `docs/04-do.md:1227`). |

For live sign-off if needed, use two fresh PLANNED bundles in a disposable instance with Gemini v0.73.0 and a working sandbox backend. Run `pdca run <issue-id>` once with builder argv `['gemini', '-s']` and once with `['gemini', '-s', '--include-directories', '<absolute-path-to-a-scratch-sibling-directory>']`. Expect no `ran unconfined` line in the first run and exactly one Gemini line naming the sibling directory in the second (`docs/08-command-reference.md:106`, `docs/04-do.md:1232`).

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review: issue #1099 (gemini `--include-directories` widening)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. Every line cited is on `$PDCA_TARGET`.

## Correctness

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/leaves.py:5953`: `_gemini_widened` detects Windows with `os.name == "nt"` only. Sibling #1098's `_gemini_sandbox_env` in the same file also treats a Cygwin or MSYS2 Python as Windows when the environment has a `PATHEXT` (`leaves.py:6000-6009`): "which calls itself POSIX but launches a Windows binary". On such a host the new reader uses POSIX rules for a native win32 gemini-cli in three ways:
  - it takes the home directory from `$HOME`, not `%USERPROFILE%`;
  - it does not expand a `~\` prefix;
  - it normalises with `posixpath`.

  Most of these values still end up outside the bundle and output directory, so the line prints anyway (fail-closed by accident). The exception is a `%USERPROFILE%/..`-style value when the Cygwin `$HOME` and the Windows profile are laid out differently: it can be placed inside `d` when gemini-cli actually grants somewhere else, which is a missed line. P3. Suggested fix: reuse #1098's `any_case`-style test (`os.name == "nt" or PATHEXT`) here, or say in the docstring and in `docs/04-do.md` that this reading is native-Windows/POSIX only. No cell covers it, and no cell covers the `~\` expansion, which `gemini_resolve_path` gates on `windows`.
- `template/src/pdca_harness/families.py:666-670` matches the brief's `coerceCommaSeparated` description:
  - a lone `--include-directories=` keeps `""`, which resolves to the lane and prints the line (fail-closed);
  - in any other list, empty or blank elements are dropped after a JS-style trim;
  - `--no-include-directories` becomes `None`, and `leaves.py:5961-5963` reports it.

  No defect found.
- `template/src/pdca_harness/leaves.py:5956` and `:5976-5978` compare the element's real path against the real paths of `d` and `staging` using `Path.is_relative_to`, so this is a path-component check, not a string-prefix one. A symlink inside the bundle that points out of it is caught, because the comparison uses the target's real path. An ancestor such as `/` or `~` is not contained in either grant, so it prints the line, as the brief requires. No defect found.

## Tests

- `template/tests/test_builder_sandbox_gemini_include_dirs.py:328-329`: the brief's two fail-closed cells (a bare trailing flag, and a `-`-leading value after a space) do not fail when this child is reverted. The test says so itself (`:22-24`): #1098's reader already reports them as unread. The brief's Falsifiability section claims "both fail-closed cells are red" with C reverted. This child's own fail-closed coverage comes from the `=-x`, comma-list `-x` and `--worktree` cells (`:326-327`, `:330-331`), and C4 passed on those. So this is a mismatch between the brief and the test, not a bug in the test. Informational for the reviewer and the human. It is not an implementation defect.
- `template/tests/test_builder_sandbox_gemini.py:242`: replacing `--include-directories skills` with `--allowed-tools skills` is correct. Both options are `list` kind (`families.py:448`, `:452`), so the cell still tests that an option's value is not read as a subcommand. The old argv would now print the widening line, because `skills` resolves to a relative path in the lane.
- Gate evidence: T3 (`gate-logs/T3-suite.log`) shows two failures, neither in a module this patch touches. `test_leaf_workspace_admission…test_publisher_git_check_asks_with_the_environment_the_leaf_gets` fails on a different `PATH`. `test_render_and_run…test_render_then_slice` fails after `overloaded_error 529` transient-infra retries. I attribute neither to this diff.

## Reuse and simplification

- `template/src/pdca_harness/families.py:660-662` duplicates the one-pair-of-quotes stripping for `--x="v"` that `_gemini_parse` already does for booleans at `families.py:562`. Doing the stripping once inside `_gemini_parse` for every `=` value (where `eq` and `not short` hold) would remove the second copy. The `" " not in head` test in the copy recovers, from the `said` string, information `_gemini_parse` already had. P3, optional.
- `template/src/pdca_harness/families.py:654`, `:676` and the existing `:590` run the full second parse of the same argv three times per gemini launch (`gemini_argv_unconfined`, `gemini_include_dirs`, `gemini_cwd_moved`). This happens once per Do, not in a hot path, so the cost is negligible. Passing in one `sets` list would be simpler but is not needed.

Overall: no blocking correctness defect is introduced. The only item to send back to Do is the Windows-detection inconsistency above.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — Confirm prior art by affected path before sign-off — the brief defines the containment rule and inherits #1032’s search, but the path-scoped Git query returned only the synthetic base and the bundle has no closed or rejected work records (`brief.md:11`, `brief.md:68`).
- [ ] C5 Causal adequacy — Keep driver-only launches from reporting operator widening — under a comma-bearing `TMPDIR`, the shipped no-operator test passes on the base but prints one warning with the patch because it splits the driver’s own grant paths into outside fragments (`template/src/pdca_harness/leaves.py:5930`, `template/src/pdca_harness/families.py:668`, `template/tests/test_builder_sandbox_gemini_include_dirs.py:314`).
- [ ] T3 Runtime — Confirm runtime on a representative host — the frozen render and driver runs failed on the same Claude publisher `PATH` mismatch, which passed here on base and head. Both local reruns instead failed on the installed `bwrap` ownership check, also red on the base (UID 65534 rather than 0). The frozen update checks passed, but the local snapshot has no release tag to repeat them (`gate-logs/T3-suite.log:67`, `gate-logs/T3-suite.log:2106`, `gate-logs/T3-suite.log:5914`, `template/tests/test_leaf_sandbox_install.py:1299`, `template/src/pdca_harness/leaves.py:663`).
- [ ] T5 Judgment — Make the path assertion reliable for non-ASCII directories — the families-override test failed under an accented `TMPDIR` despite the correct warning because stderr JSON-escapes the path and the assertion expects literal characters (`template/src/pdca_harness/leaves.py:5978`, `template/tests/test_builder_sandbox_gemini_include_dirs.py:301`).
- [ ] Validation — fitness-to-purpose — Decide whether an argv-only warning is sufficient when settings can still widen access silently — the fake-builder runs prove the driver warning, but actual Gemini v0.73.0 parsing and sandbox access were not exercised (`brief.md:61`, `docs/04-do.md:1227`).
- [ ] `template/src/pdca_harness/leaves.py:5953`: `_gemini_widened` detects Windows with `os.name == "nt"` only. Sibling #1098's `_gemini_sandbox_env` in the same file also treats a Cygwin or MSYS2 Python as Windows when the environment has a `PATHEXT` (`leaves.py:6000-6009`): "which calls itself POSIX but launches a Windows binary". On such a host the new reader uses POSIX rules for a native win32 gemini-cli in three ways:
- [ ] **The tracker record is missing, so the problem statement can't be checked against it.** The cwd has only `brief.md`, `dependency-state.json` and `.claude/`. There is no `notes.json` and no `sources/`. The brief's authority is a ruling held somewhere else: "Split child C of #1032 (Plan ruling 2026-12-09, `sources/rulings.md` in #1032's bundle)". Its gemini-cli citations (`config.ts:124`, `:469-476`, `:717-720`, `resolvePath.ts:10-26`, v0.73.0) are also sourced only from "#1032's sources/rulings.md" (brief line 31). This leaf can check none of it. That includes the Reuse line that points at "#1032's `iteration-v4/patch.diff`". Copy the ruling and the gemini-cli excerpts into this bundle's `sources/`, or a human should confirm them at sign-off.
- [ ] **The prerequisite isn't accepted yet, but the falsifiability base needs its accepted result.** `dependency-state.json` lists `"1098": {"exists": true, "state": "PLANNED"}`. Falsifiability (brief line 23) sets `$PDCA_VERIFY_BASE` = "`main` folded with #1031 and sibling A's accepted result". The whole red→green argument rests on "A's reading makes `-s` + clean env confined". On `main` @ target, gemini is in `_SANDBOX_FAMILIES` (`template/src/pdca_harness/leaves.py:3943`), so `_unconfined_why` returns `""` for gemini whether or not `-s` is present (`leaves.py:4088-4094`). With 1098 not yet built, the C4 revert has no defined base. Two further gaps:
- [ ] **The invariant is broader than the success criterion, so the gate can't falsify the invariant.**
- [ ] **The fail-closed rule has no cell.** Line 22 says "Any value Do cannot classify prints the line (fail-closed)", but none of the five Cells (lines 17-21) and none of the Cases (line 30) exercises an unclassifiable value. Examples would be a bare `--include-directories` with no value, a value starting with `-`, an unexpanded `$VAR`, or an empty comma element `a,,b`. As written, a builder can skip fail-closed and the gate stays green. Add at least one cell.
- [ ] **"Covers" is ambiguous for ancestors and for the driver's own grants.** The criterion says "covers `cfg.root`, a bundle other than this Do's own, or the output base beyond this Do's own output directory", but never says whether these trigger the line:
- [ ] **The cwd_discovery gemini path is not covered.** The invariant cites only "`_builder_launch`'s non-cwd-discovery return, `leaves.py:5739`". A gemini builder set to `cwd_discovery = true` takes the other branch (`leaves.py:5716-5730`). That branch launches from `staging`, grants only `edit_root`, and is always unconfined. So relative paths resolve against a different workdir there, and the driver's own grants differ. The brief should say whether that branch is out of scope (it already prints the line) so that Do doesn't extend the reading to it.
- [ ] **The scope includes a second, unrelated docs deliverable.** Line 27 adds a `docs/04-do.md` note on residuals that this fix doesn't touch: "the bundle grant is kept, temp roots, and a planted workspace `.gemini/settings.json` … that is not read". No gate verifies that note. The settings-file residual is also something the Out-of-scope list (line 29) explicitly excludes from the fix. The note is reasonable, but it is extra review surface with no criterion. Either add a doc-presence check (the existing docs tests grep for phrases, e.g. `test_builder_sandbox_claude.py:1977-1993`) or drop it.
- [ ] **The gemini-cli parsing claims are unverified, and the cells depend on them.**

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
- Iteration delta (if iterating): Auto-iterate (round 1): rebuilding for the implementation-level findings — C5 Causal adequacy — Keep driver-only launches from reporting operator widening — under a comma-bearing `TMPDIR`, the shipped no-operator test passes on the base but prints one warning with the patch because it splits the driver’s own grant paths into outside fragments (`template/src/pdca_harness/leaves.py:5930`, `template/src/pdca_harness/families.py:668`, `template/tests/test_builder_sandbox_gemini_include_dirs.py:314`).; T3 Runtime — Confirm runtime on a representative host — the frozen render and driver runs failed on the same Claude publisher `PATH` mismatch, which passed here on base and head. Both local reruns instead failed on the installed `bwrap` ownership check, also red on the base (UID 65534 rather than 0). The frozen update checks passed, but the local snapshot has no release tag to repeat them (`gate-logs/T3-suite.log:67`, `gate-logs/T3-suite.log:2106`, `gate-logs/T3-suite.log:5914`, `template/tests/test_leaf_sandbox_install.py:1299`, `template/src/pdca_harness/leaves.py:663`).; T5 Judgment — Make the path assertion reliable for non-ASCII directories — the families-override test failed under an accented `TMPDIR` despite the correct warning because stderr JSON-escapes the path and the assertion expects literal characters (`template/src/pdca_harness/leaves.py:5978`, `template/tests/test_builder_sandbox_gemini_include_dirs.py:301`).; `template/src/pdca_harness/leaves.py:5953`: `_gemini_widened` detects Windows with `os.name == "nt"` only. Sibling #1098's `_gemini_sandbox_env` in the same file also treats a Cygwin or MSYS2 Python as Windows when the environment has a `PATHEXT` (`leaves.py:6000-6009`): "which calls itself POSIX but launches a Windows binary". On such a host the new reader uses POSIX rules for a native win32 gemini-cli in three ways:. Deferred, not addressed here: 9 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-09

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 8 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
