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

Review #1099 adds a warning when a Gemini Do builder’s command line grants a directory outside its own bundle or output directory, without changing how the sandbox launches.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The containment rule and the folded-base reproduction define a testable warning without promising to police Gemini settings or cwd-discovery launches (`brief.md:19`, `brief.md:41`, `brief.md:47`). |
| C2 Reproduction (red pre-fix) | PASS | On the supplied folded base, the real PLANNED-to-Do driver path emitted zero warnings for an instance-root grant with the sandbox enabled (`template/tests/test_builder_sandbox_gemini_include_dirs.py:233`, `gate-logs/C4-verify.log:84`). |
| C3 Change | PASS | The scope is an argv-only advisory on the ordinary Gemini launch. It preserves the driver’s own grants and the sandbox-on environment and leaves cwd discovery and settings enforcement alone (`template/src/pdca_harness/leaves.py:5786`, `template/src/pdca_harness/leaves.py:5938`, `docs/04-do.md:1261`). |
| C4 Verification (red→green) | PASS | Independently stashing and restoring the fix yielded 33 assertion failures on the folded base and 52 selected tests passing on the patched tree. The widening cells went red→green, while the own-grant and no-flag guards stayed green (`gate-logs/C4-verify.log:10`, `gate-logs/C4-verify.log:489`, `template/tests/test_builder_sandbox_gemini_include_dirs.py:317`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Resolve drive-less rooted Windows paths against Gemini’s launch drive before checking containment. On supported Python 3.11–3.12, they can reach realpath unqualified and be checked on the harness drive instead, so a cross-drive launch can incorrectly go unreported (`template/src/pdca_harness/leaves.py:6008`, `template/src/pdca_harness/leaves.py:6025`, `template/pyproject.toml.jinja:10`). |
| T1 Structure | PASS | The screen and launch share deterministic argv assembly, and the grant exemption tracks token origin even when an operator ends option parsing. No gate or STOP authority changes (`template/src/pdca_harness/leaves.py:205`, `template/src/pdca_harness/families.py:670`, `template/tests/test_builder_sandbox_gemini_include_dirs.py:443`). |
| T2 Shape | PASS | Independently reran docs lint, the 76-page render and internal-link audit, and the host workflow’s link and ADR checks. The existing guide section names the limits and both frozen docs logs agree (`docs/04-do.md:1206`, `gate-logs/T2-docs.log:16`, `gate-logs/host-ci-docs.log:15`). |
| T3 Runtime | NEEDS-HUMAN | Confirm the full runtime suite on a representative host — the frozen suites hit a Claude publisher PATH mismatch, both local full reruns instead hit the installed bwrap ownership check (also red on the base), and update compatibility passed only in the tagged frozen run (`gate-logs/T3-suite.log:67`, `gate-logs/T3-suite.log:2106`, `gate-logs/T3-suite.log:5913`, `template/tests/test_leaf_sandbox_install.py:1299`). |
| T4 Contribution | N/A | Contribution artifacts are absent by design at Check. The substantive PR-body and commit-message audit reruns at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN | Decide whether to require native Windows launch evidence before sign-off — the cross-drive launch was not exercised on Windows, so the evidence covers POSIX with a fake builder and isolated Windows path rules, not native filesystem or subprocess behavior (`template/tests/test_builder_sandbox_gemini_include_dirs.py:398`, `template/tests/test_builder_sandbox_gemini_include_dirs.py:507`, `docs/04-do.md:1256`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether an argv-only warning is adequate for the intended use — settings files and other documented non-argv grants can still broaden what the builder reaches without producing this warning (`docs/04-do.md:1263`). |

- **Red-leg caveat.** The brief predicts red for both malformed forms, but the folded #1098 reader already warns for the trailing bare flag and a space-separated dash-leading value. The equals and comma dash-leading cases were red and became green. The production-import scan also reran clean and the widening test drove the production driver rather than a copy (`brief.md:41`, `template/tests/test_builder_sandbox_gemini_include_dirs.py:355`, `gate-logs/C5-prod-path.log:10`).
- **Windows check.** I drove the patched resolver with a recording realpath on Linux. For a benign drive-less rooted path and a lane on another drive, Python 3.12 passed the drive-less path through, while Python 3.14 passed a drive-qualified path. Node’s Windows resolver chose the lane drive. On native Windows, check the two-drive case on Python 3.12 and 3.13 using disposable directories and compare the scanner’s path with Gemini’s workspace path. Check for one warning naming the lane-drive directory when it is outside both grants and no warning for a contained directory. [Python isabs version change](https://docs.python.org/3/library/os.path.html#os.path.isabs) · [Windows drive-root resolution](https://learn.microsoft.com/en-us/dotnet/standard/io/file-path-formats#apply-the-current-directory) · [Gemini’s pinned workspace resolver](https://github.com/google-gemini/gemini-cli/blob/v0.73.0/packages/core/src/utils/workspaceContext.ts#L137-L149).
- **Runtime caveat.** The local offline run reported 3,778 tests. The local root run, using the interpreter with Copier installed, reported 47 tests. The render-and-slice test reported the same bwrap trust failure as the offline suite. The installed copy and its directory are owned by UID 65534, not 0. I reran that failing case against the folded base and got the same result. The frozen Claude publisher assertion passed locally on base and head. The reviewer snapshot has no release tag (`template/src/pdca_harness/leaves.py:662`, `tests/test_render_and_run.py:87`, `gate-logs/T3-suite.log:5924`).
- **Prior art.** Checked merged main by all five affected file paths and searched closed tracker work by path and grant terms. No prior Gemini argv-widening warning surfaced. The nearest path overlap, #1096, addresses Codex and leaves this slice distinct. [Merged main tree](https://github.com/eduralph/pdca-harness/tree/f2a472e6046c94c230a6ac12177644bacec7dafe) · [#1096 affected files](https://github.com/eduralph/pdca-harness/pull/1096/files).

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review: #1099 (gemini `--include-directories` widening)

Lens: bugs the patch introduces, plus reuse, simplification and efficiency. Every line cited is on the patched target tree.

**Verdict: I found no correctness bug and nothing that needs a human.** Below are two optional cleanups and a list of what I checked.

## Optional cleanups (P3, not NEEDS-HUMAN)

- `template/src/pdca_harness/leaves.py:5945`: the offset of the driver's own grants comes from a second `_spawn_head(...)` call that runs separately from the `_spawn_argv(...)` at `leaves.py:5940`. Today the two agree, because `_spawn_argv` puts `extra_argv` right after `_spawn_head` (`leaves.py:224-225`). If someone later inserts a word between them, `own` would shift without any error. `DriverGrantsWithCommaAndPercent.test_the_drivers_own_grants_are_found_after_what_the_config_maps` (`template/tests/test_builder_sandbox_gemini_include_dirs.py`) covers this for the `-m` mapping, so I'm only noting it. If `_spawn_argv` returned the offset of `extra` itself, this would be correct by construction.
- `template/src/pdca_harness/families.py:661`, `families.py:683`: `gemini_include_dirs` and `gemini_cwd_moved` each run `_gemini_parse` over the same argv again. `gemini_argv_unconfined` (`leaves.py:5941`) has already parsed it twice. The cost is trivial because this runs once per Do launch on a short argv. Parsing once and passing the `sets` in would remove the duplication, but it isn't required.

## What I checked and found correct

- **Ownership test** (`families.py:670`): `own` counts the `gemini` word and `at` doesn't, and the `+1` adjustment lines them up. I checked it against `launched()` in the reader cells. A value is exempt only when all the words that give it lie inside the driver's range. After an operator's `--`, `_gemini_parse` stops before the driver's words, so nothing is exempt, which is right.
- **Trailing operator option before the driver's grants.** A trailing `--include-directories`, `-p`, `-w` or `--worktree` can't take the driver's `--include-directories` word as its value: `_gemini_takes` refuses a value that starts with `-` for `list` and `one`, and refuses `--x` for a short `str` option. The value-taking cases fall into `unread`, so they hit the earlier unconfined line, and a valueless `-w`/`--worktree` still counts as moving the cwd (`gemini_cwd_moved`). No case lets an operator's value pass as the driver's.
- **Lone empty value** (`families.py:671`): it's kept only when it is the only value across all spellings, driver's included. That matches `coerceCommaSeparated` running once over the whole array.
- **Quote stripping**: it applies only to a one-word (`=`) value with `len > 1`, which matches yargs-parser's `stripQuotes`, including its lone-quote behaviour.
- **Environment**: `{**os.environ, **env}` in `_gemini_widened` matches `_leaf_env` / `_inherited_env` (`leaves.py:636-649`), whose `drop` removes only sandbox keys. So `HOME` and `GEMINI_CLI_HOME` are read as the builder sees them.
- **Fail-closed rule**: no-string, `-`-leading, relative under `--worktree`, `%`-bearing, drive-relative and Windows-like-host values each add a reason and `continue`. None of them falls through to "confined".
- **Path containment**: `Path.is_relative_to` needs Python 3.9+, and `requires-python >=3.11` covers it. Both the grants and the values are compared by real path, so a symlink inside the bundle that points outside it is reported.
- **`_windows_like` extraction**: `leaves.py:5951` is a pure refactor of the `_gemini_sandbox_env` condition, with the same behaviour.
- **Sibling test change**: in `template/tests/test_builder_sandbox_gemini.py`, VALUES now uses `--allowed-tools skills` instead of `--include-directories skills`. `allowed-tools` is also a `("list", "")` option (`families.py:448`), so the cell still tests that a value-taking list option consumes a subcommand-named word. It doesn't weaken the test.
- **Gate evidence**: C4 is red without the fix and green with it (`gate-logs/C4-verify.log`). Both T3 suites fail only on the Claude publisher `PATH` test (`gate-logs/T3-suite.log:2106`, `:5913`) and on `test_render_then_slice` (`:83`). Neither touches code in this diff, and no `include_dirs` test fails.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — Resolve drive-less rooted Windows paths against Gemini’s launch drive before checking containment. On supported Python 3.11–3.12, they can reach realpath unqualified and be checked on the harness drive instead, so a cross-drive launch can incorrectly go unreported (`template/src/pdca_harness/leaves.py:6008`, `template/src/pdca_harness/leaves.py:6025`, `template/pyproject.toml.jinja:10`).
- [ ] T3 Runtime — Confirm the full runtime suite on a representative host — the frozen suites hit a Claude publisher PATH mismatch, both local full reruns instead hit the installed bwrap ownership check (also red on the base), and update compatibility passed only in the tagged frozen run (`gate-logs/T3-suite.log:67`, `gate-logs/T3-suite.log:2106`, `gate-logs/T3-suite.log:5913`, `template/tests/test_leaf_sandbox_install.py:1299`).
- [ ] T5 Judgment — Decide whether to require native Windows launch evidence before sign-off — the cross-drive launch was not exercised on Windows, so the evidence covers POSIX with a fake builder and isolated Windows path rules, not native filesystem or subprocess behavior (`template/tests/test_builder_sandbox_gemini_include_dirs.py:398`, `template/tests/test_builder_sandbox_gemini_include_dirs.py:507`, `docs/04-do.md:1256`).
- [ ] Validation — fitness-to-purpose — Decide whether an argv-only warning is adequate for the intended use — settings files and other documented non-argv grants can still broaden what the builder reaches without producing this warning (`docs/04-do.md:1263`).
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
- Iteration delta (if iterating): Auto-iterate (round 3): rebuilding for the implementation-level findings — C5 Causal adequacy — Resolve drive-less rooted Windows paths against Gemini’s launch drive before checking containment. On supported Python 3.11–3.12, they can reach realpath unqualified and be checked on the harness drive instead, so a cross-drive launch can incorrectly go unreported (`template/src/pdca_harness/leaves.py:6008`, `template/src/pdca_harness/leaves.py:6025`, `template/pyproject.toml.jinja:10`).; T3 Runtime — Confirm the full runtime suite on a representative host — the frozen suites hit a Claude publisher PATH mismatch, both local full reruns instead hit the installed bwrap ownership check (also red on the base), and update compatibility passed only in the tagged frozen run (`gate-logs/T3-suite.log:67`, `gate-logs/T3-suite.log:2106`, `gate-logs/T3-suite.log:5913`, `template/tests/test_leaf_sandbox_install.py:1299`).. Deferred, not addressed here: 9 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-09

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 8 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
