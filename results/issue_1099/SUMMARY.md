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

# Advisory review — NOT COMPLETED

The reviewer did not produce a verdict table (reviewer leaf failed: Command '['systemd-run', '--user', '--scope', '--quiet', '--collect', '--property', 'MemoryMax=16G', '--property', 'MemorySwapMax=0', '--property', 'ManagedOOMMemoryPressure=kill', '--', 'codex', 'exec', '--sandbox', 'workspace-write', '--skip-git-repo-check', '-c', 'model_reasoning_effort=high', '-c', 'sandbox_workspace_write.network_access=true', '--json']' returned non-zero exit status 1.).

<!-- pdca:leaf-status human-empty -->

Failure class: **substantive — needs a human.** The leaf ran but did not yield a usable verdict; do not assume an infra blip. See `check-review.error.log` in this bundle for the captured error.

- NEEDS-HUMAN — re-run the Check reviewer; this bundle has no advisory review and must not be accepted until one exists.

### Advisory — code-review

# Advisory code review — issue #1099 (gemini `--include-directories` widening)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. Grounded on `$PDCA_TARGET` (patched tree). I re-ran `tests.test_builder_sandbox_gemini_include_dirs` and `tests.test_builder_sandbox_gemini` there: 35 tests, all OK.

**Verdict: I found no correctness defect in this diff, and nothing needs a human.** The three items below are low-severity notes that don't block.

What I checked:
- **Driver-grant exemption.** The exemption goes by argv position, using `_spawn_argv_at`'s `at`, measured before the stream argv and the seed separator are added. It holds when an operator `-p x` comes before the grants, when a later operator value names `/d`, and after an operator `--` (`template/src/pdca_harness/leaves.py:232-249`, `template/src/pdca_harness/families.py:674`).
- **Lone-empty `coerceCommaSeparated` case.** It is decided over all values, the driver's included, before the driver's values are filtered out (`families.py:676-677`).
- **Quote stripping.** Quotes come off `=` values only, matching yargs-parser `eatArray`/`processValue` for array input (`families.py:670-672`).
- **Fail-closed branches.** A value that is not a string, a value starting with `-`, a Windows-like host, a relative value under `--worktree`, a path holding `%`, and a `realpath` error each add a line and never drop the value (`leaves.py:5995-6023`).
- **Env and home lookup.** `_gemini_widened` reads `os.environ` overlaid with `env` before `_gemini_sandbox_env` mutates `env`. The change only affects sandbox keys, so the `HOME`, `GEMINI_CLI_HOME` and `PATHEXT` lookups are unaffected (`leaves.py:5946-5948`, `:5985-5988`).
- **Gate failures.** The T3 failures (`gate-logs/T3-suite.log:83`, `:2106`, `:5913`) are the publisher-PATH and transient-529 cases from earlier rounds. They are not in code this diff touches.
- **Template copy of the docs.** `docs/04-do.md` has no `template/` copy, so the template-in-step rule doesn't apply.

Findings (advisory, none gating):

- `template/src/pdca_harness/families.py:674`: simplification. `at` counts from `argv[1:]` while `own` counts from the full argv, so the containment test needs `+ 1` on both ends. It is correct and the reader cells cover it. Still, two frames of reference in a security check are fragile. Converting `own` to the `words` frame once at the top of `gemini_include_dirs` (`own = range(own.start - 1, own.stop - 1)`) would remove the scattered offset. This is a nit, so no NEEDS-HUMAN tag.
- `template/tests/test_builder_sandbox_gemini_include_dirs.py:276`: weak assertion. For the `` `/` `` cell, `_named(Path("/"))` is the string `"/"` with its quotes, which would also match a line that only names some other quoted path ending in `/`. The cell still fails without the fix, because it asserts exactly one line, so it does not need to be fixed. A tighter check would assert `reaches "/",` in the line. Nit.
- `template/src/pdca_harness/families.py:665`: efficiency. `gemini_include_dirs` parses the same argv again after `gemini_argv_unconfined` has parsed it (`families.py:589`). This runs once per Do on a short argv, so the cost is negligible. Passing the `sets` through isn't worth widening the API. No action.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] leaf produced no usable verdict (needs a human) — re-run the Check reviewer; this bundle has no advisory review and must not be accepted until one exists.
- [x] **The tracker record is missing, so the problem statement can't be checked against it.** The cwd has only `brief.md`, `dependency-state.json` and `.claude/`. There is no `notes.json` and no `sources/`. The brief's authority is a ruling held somewhere else: "Split child C of #1032 (Plan ruling 2026-12-09, `sources/rulings.md` in #1032's bundle)". Its gemini-cli citations (`config.ts:124`, `:469-476`, `:717-720`, `resolvePath.ts:10-26`, v0.73.0) are also sourced only from "#1032's sources/rulings.md" (brief line 31). This leaf can check none of it. That includes the Reuse line that points at "#1032's `iteration-v4/patch.diff`". Copy the ruling and the gemini-cli excerpts into this bundle's `sources/`, or a human should confirm them at sign-off.
- [x] **The prerequisite isn't accepted yet, but the falsifiability base needs its accepted result.** `dependency-state.json` lists `"1098": {"exists": true, "state": "PLANNED"}`. Falsifiability (brief line 23) sets `$PDCA_VERIFY_BASE` = "`main` folded with #1031 and sibling A's accepted result". The whole red→green argument rests on "A's reading makes `-s` + clean env confined". On `main` @ target, gemini is in `_SANDBOX_FAMILIES` (`template/src/pdca_harness/leaves.py:3943`), so `_unconfined_why` returns `""` for gemini whether or not `-s` is present (`leaves.py:4088-4094`). With 1098 not yet built, the C4 revert has no defined base. Two further gaps:
- [x] **The invariant is broader than the success criterion, so the gate can't falsify the invariant.**
- [x] **The fail-closed rule has no cell.** Line 22 says "Any value Do cannot classify prints the line (fail-closed)", but none of the five Cells (lines 17-21) and none of the Cases (line 30) exercises an unclassifiable value. Examples would be a bare `--include-directories` with no value, a value starting with `-`, an unexpanded `$VAR`, or an empty comma element `a,,b`. As written, a builder can skip fail-closed and the gate stays green. Add at least one cell.
- [x] **"Covers" is ambiguous for ancestors and for the driver's own grants.** The criterion says "covers `cfg.root`, a bundle other than this Do's own, or the output base beyond this Do's own output directory", but never says whether these trigger the line:
- [x] **The cwd_discovery gemini path is not covered.** The invariant cites only "`_builder_launch`'s non-cwd-discovery return, `leaves.py:5739`". A gemini builder set to `cwd_discovery = true` takes the other branch (`leaves.py:5716-5730`). That branch launches from `staging`, grants only `edit_root`, and is always unconfined. So relative paths resolve against a different workdir there, and the driver's own grants differ. The brief should say whether that branch is out of scope (it already prints the line) so that Do doesn't extend the reading to it.
- [x] **The scope includes a second, unrelated docs deliverable.** Line 27 adds a `docs/04-do.md` note on residuals that this fix doesn't touch: "the bundle grant is kept, temp roots, and a planted workspace `.gemini/settings.json` … that is not read". No gate verifies that note. The settings-file residual is also something the Out-of-scope list (line 29) explicitly excludes from the fix. The note is reasonable, but it is extra review surface with no criterion. Either add a doc-presence check (the existing docs tests grep for phrases, e.g. `test_builder_sandbox_claude.py:1977-1993`) or drop it.
- [x] **The gemini-cli parsing claims are unverified, and the cells depend on them.**
- [x] size backstop — this slice is behaving oversized: 3 round(s) already spent (threshold 3). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [x] C1 Spec — Confirm prior art by affected path before sign-off — the brief defines the containment rule and inherits #1032’s search, but the path-scoped Git query returned only the synthetic base and the bundle has no closed or rejected work records (`brief.md:11`, `brief.md:68`).
- [x] T5 Judgment — Decide whether to require native Windows launch evidence before sign-off — the cross-drive launch was not exercised on Windows, so the evidence covers POSIX with a fake builder and isolated Windows path rules, not native filesystem or subprocess behavior (`template/tests/test_builder_sandbox_gemini_include_dirs.py:398`, `template/tests/test_builder_sandbox_gemini_include_dirs.py:507`, `docs/04-do.md:1256`).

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
- By / date: Eduard Ralph / 2026-12-09

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 8 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- Reviewer leaf misreads a codex `cyber_policy` refusal (`task_complete.error`, exit 1, no verdict) as "substantive — needs a human"; classify it as a provider-policy refusal → retry / fall back to another family, and surface the reason in `check-review.error.log` (#1099 check-review; 6 such codex sessions in Dec 2026).
- Publisher git check (`_publisher_gits`) resolves `git` on the leaf PATH without the trusted sandbox-bin dir `_with_sandbox_bin` prepends for a claude leaf, so check and leaf can see different gits; `test_publisher_git_check_asks_with_the_environment_the_leaf_gets` fails with `['PATH'] != []` on any host with the copy installed (T3 red on base too; #1099 `gate-logs/T3-suite.log:5913`, build-notes "For the human" #5).
