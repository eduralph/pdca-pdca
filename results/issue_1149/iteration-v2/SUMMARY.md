# Result — issue 1149 / doctor-worktree-hookspath-v11-rule

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: `pdca doctor`'s secret-guard row reports OK for a clone that secret guard v11
  refuses to activate. Secret guard v11 (`template/.secret-guard/activate.sh:176-209` on
  `main`, the same as the root copy since #1139/a6db455) refuses when any worktree's
  **effective** `core.hooksPath` differs from the value where activation runs. It reads each
  worktree through its own git directory, so it also catches a conditional include
  (`includeIf "gitdir:"` / `"onbranch:"`). Doctor still uses v10's narrower rule:
  `_worktree_overrides` (`template/src/pdca_harness/doctor.py:718-731`, called from
  `secret_guard_status` at `:799-803`) returns nothing unless `extensions.worktreeConfig` is
  true, and then only reads `config --worktree core.hooksPath`. Doctor's dry activation
  (`_dry_activation`, `:747-774`) runs in a throwaway shared clone with no worktrees, so it
  cannot catch this either. Verified at Plan on `origin/main` with git 2.53: an activated
  clone plus a linked worktree whose `includeIf "onbranch:linked"` sets `core.hooksPath`
  gets `('OK', '')` from `secret_guard_status`, while re-running activation in that clone
  exits 1 and names `…/.git/worktrees/linked`.
- Success criterion: `doctor.secret_guard_status(<clone>)` applies v11's worktree rule
  (`activate.sh:186-209`). This is shown by the named tests below in
  `template/tests/test_doctor.py`, all through `doctor.secret_guard_status` only. Each **red**
  test asserts `WARN` **and** that the hint names the differing git directory
  (`…/.git/worktrees/<name>`), so a WARN from a later check of the row cannot pass it. Each
  red test returns `('OK', '')` on today's `main`:
  1. `includeIf "gitdir:"` (exact worktree git-dir path) sets `core.hooksPath` only in a
     linked worktree. Red.
  2. `includeIf "onbranch:"` does the same. Red.
  3. Dot-prefixed git directory: the linked worktree's git dir is renamed to
     `worktrees/.topic` (fixture below), with an `includeIf "gitdir:"` divergence. Red.
  4. Literal compare: R = `<tmp>/ext-hooks` (activated external hooks dir, as at the end of
     `test_hooks_path_rules`, `:1100-1117`), W = `<tmp>/ext-hooks/` (trailing slash) through
     `includeIf "gitdir:"`. Red.
  5. A value set in the worktree that `--path` cannot expand (`~nosuchuser/h` through
     `includeIf "gitdir:"`): `--get` exits 0, `--path` exits 128. Flagged as differing. Red.
  6. The existing `extensions.worktreeConfig` case (`test_a_worktree_hooks_path_override_warns`,
     `:1158`), with its asserted hint text updated to the new wording. Green before and after
     (it already WARNs).
  7. A bare repository's own directory is never named (fixture below). Green before and after:
     a regression guard.
  8. `test_activated_and_current_is_ok` (`:1049`) and the rest of the file stay green.

  The hint names each differing git directory and tells the user what to do, in line with
  the guard's refusal (`activate.sh:203-207`): write `core.hooksPath` identically in every
  worktree (same absolute path), or unset it everywhere, then run activation again (doctor's
  `again` text).
- Repo + branch target: eduralph/pdca-harness @ main. The issue says so ("new behaviour,
  not a regression in the 0.60 candidate"), and INTEGRATION §2 sends non-regressions to
  `main`. The issue is on **Milestone 0.60.0**, but a `main` fix does not ship in `v0.60.0`;
  the milestone belongs to the human. `Fixes #1149`.
- Scope (one logical fix) / out of scope: Make the secret-guard row's worktree finding apply v11's effective-value rule in
  place of v10's `extensions.worktreeConfig`-only rule, and replace the row's hint for that
  finding. The reference R is read at `repo`, the same key `secret_guard_status` reads at
  `:806-807`, but **not** through `.strip()`. The finding does its own read of R and of each W:
  set/unset from `config --get` (a non-zero exit means unset, as the guard does at
  `activate.sh:159` and `:196`), and the value from `config --path` with exactly one trailing
  `\n` removed (the guard's sentinel, `activate.sh:150-155`). Nothing else is stripped, so
  `"/hooks "` and `"/hooks"` differ. `_git_raw` (`doctor.py:640-643`) is enough for this; no
  new git helper. For doctor's normal callers (`cfg.root` and `sweep.target_checkouts`,
  `:913-919`) that is the main checkout's value, matching activation's "differently from
  here". Keep the finding where it sits in the row's order (before the empty / relative
  `core.hooksPath` checks). Update the docstring/comment that describes the old rule. /
  out of scope: any change to `activate.sh` (either copy); `_dry_activation` and the artifact
  comparison; the other doctor rows; resolving symlinks or normalising paths (v11 compares
  literally on purpose); `hasconfig:` beyond what reading through each git directory already
  gives.

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: likely-fix
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix: pass — C4 PASS — red without the fix, green with it
- C5 added test exercises production, not a copy: pass — patch adds no new test file — nothing to assert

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

Review of #1149: make `pdca doctor` report the linked worktrees whose effective `core.hooksPath` causes secret guard v11 to refuse activation.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines a visible success criterion for the false OK: Doctor must warn and name each git directory that v11 would name (`brief.md:21`, `brief.md:79`, `template/.secret-guard/activate.sh:203`). |
| C2 Reproduction (red pre-fix) | PASS | With the production change stashed, Doctor returned `OK` for divergent `gitdir:` and `onbranch:` includes in real Git worktrees (`template/tests/test_doctor.py:1204`, `template/tests/test_doctor.py:1212`, `review-test-tmp/red.log:124`). |
| C3 Change | PASS | The patch applies to the supplied base and reaches the shipped Doctor row through its normal call site, where the focused warning can appear before generic hook checks (`template/src/pdca_harness/doctor.py:827`, `template/src/pdca_harness/doctor.py:949`). |
| C4 Verification (red→green) | PASS | The independent run produced eight assertion failures with production code stashed, then passed all 86 tests with the patch restored. Seven failed on status and the existing per-worktree case failed on its revised hint (`review-test-tmp/red.log:213`, `review-test-tmp/green.log:96`, `gate-logs/C4-verify.log:139`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Preserve the exact common Git directory so the warning names the worktree that needs repair. With a trailing space in an activated bare repository's directory name, v11 named its divergent linked worktree, while Doctor reported `not active in this clone` because `.strip()` removed that space before enumeration (`template/src/pdca_harness/doctor.py:825`, `template/src/pdca_harness/doctor.py:752`, `template/.secret-guard/activate.sh:189`, `review-test-tmp/git-common-dir-isolated.log:8`). |
| T1 Structure | PASS | The production edit lives in the shipped Doctor module and the regression cases extend its existing suite. `git diff --check` passed (`template/src/pdca_harness/doctor.py:736`, `template/tests/test_doctor.py:1172`). |
| T2 Shape | PASS | Local docs lint, the 76-page render and link audit, and the workflow's additional docs checks passed. Both frozen docs runs show clean lint and link audits (`.github/workflows/docs-check.yml:40`, `gate-logs/T2-docs.log:16`, `gate-logs/host-ci-docs.log:15`). |
| T3 Runtime | PASS | The frozen run passed the 61-test root suite and the 3,967-test driver suite (five skips). Both local suites hit a Bubblewrap trust failure reproduced on the base, and the disposable copy lacked release tags for update compatibility (`gate-logs/T3-suite.log:77`, `gate-logs/T3-suite.log:93`, `gate-logs/T3-suite.log:3878`, `template/tests/test_leaf_sandbox_install.py:1299`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check by design, and the substantive audit reruns at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN | Confirm prior-art coverage for both changed paths and reconcile the 0.60.0 milestone with a `main` fix. Plan records a merged-history search for Doctor and a closed-unmerged PR search for both files, and the one-commit review snapshot cannot settle the full history (`brief.md:87`, `brief.md:157`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm that v11's literal comparison and the proposed repair guidance meet operators' needs, since they rely on the warning to locate and correct divergence before rerunning activation (`brief.md:44`, `template/.secret-guard/activate.sh:203`). |

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue 1149 (doctor worktree core.hooksPath, v11 rule)

Lenses: correctness bugs the patch introduces, plus reuse, simplification and efficiency. Grounded on `$PDCA_TARGET` (pre-fix base 8bf9f3a with the patch applied). Gate evidence: C4 shows 8 tests red before the fix and 86/86 green after it (`gate-logs/C4-verify.log:19-136`). T3 passes.

## Correctness: no defects found

I checked `_worktree_divergence` (`template/src/pdca_harness/doctor.py:736-759`) line by line against the guard loop at `template/.secret-guard/activate.sh:186-209`:
- **Enumeration matches the guard.** Bare detection reads only the main record, as the awk does (`doctor.py:749-750` vs `activate.sh:186-187`). `iterdir()` returns every entry except `.` and `..`, which is the same set as the three globs (`*`, `.[!.]*`, `..?*`). `os.path.isfile(a/"gitdir")` follows symlinks the same way `[ -f ]` does (`doctor.py:755-756`).
- **The comparison matches the guard.** `_hooks_path_at` (`doctor.py:726-733`) returns None when `--get` fails, b"" when `--path` fails, and otherwise the bytes minus exactly one trailing `\n`. So `!= ref` covers all four of the guard's cases (`activate.sh:195-201`), because `ref == b""` returns early at `doctor.py:745-746`. That early return matches the guard stopping at `:167-168`. Reading bytes keeps the CR and non-UTF-8 cases from the iteration-1 finding.
- **Order is kept.** The finding still comes before the empty/relative checks (`doctor.py:827-833`). Some states make the guard die before its loop (relative R, R with an embedded newline). In those states doctor can report a divergence where the guard would report something else. That is "doctor may report more, never less", as the brief allows.
- **The tests can fail.** Each new test asserts WARN, names the `worktrees/<name>` git directory, and also asserts that real activation refuses and names the same directory (`template/tests/test_doctor.py:1175-1182`). That ties doctor to the guard instead of to a copy of it.

## Findings

- NEEDS-HUMAN [impl] — `template/tests/test_doctor.py:1260-1278`: the bare-repository test covers only half of the brief's bare case. The brief's Cases list says "its own directory is never reported; its linked worktrees are compared (new test)". The test checks that `bare.git` is never named, but never adds a divergence in the `worktrees/wt` git directory to check that doctor flags it. A regression that skipped every directory when the main worktree is bare (for example, `dirs = []` covering the `entries` too) would still pass. Suggested fix: after the final OK assertion, add `includeIf "gitdir:<bare>/worktrees/wt"` with a different value and call `self._assert_names`, adjusted so it builds the path from `self.d`, which is already `bare`. This is P3 coverage; the current code is correct.
- `template/src/pdca_harness/doctor.py:647-651`: `_git_bytes` is a near-copy of `_git_raw` (`:641-644`). The only difference is `text=True` and the `env` parameter. The brief asked for no new git helper. The byte read is justified, because the carry-forward CR and non-UTF-8 cases can't survive a text-mode read. A smaller alternative is an optional `text: bool = True` keyword on `_git_raw`. Optional cleanup; it does not block.

Beyond these, the diff is clean on both lenses. There is no partial-state, lock or Markdown-parsing surface. No docs or `template/` render step refers to the old `extensions.worktreeConfig`-only doctor rule or its hint text.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — Preserve the exact common Git directory so the warning names the worktree that needs repair. With a trailing space in an activated bare repository's directory name, v11 named its divergent linked worktree, while Doctor reported `not active in this clone` because `.strip()` removed that space before enumeration (`template/src/pdca_harness/doctor.py:825`, `template/src/pdca_harness/doctor.py:752`, `template/.secret-guard/activate.sh:189`, `review-test-tmp/git-common-dir-isolated.log:8`).
- [ ] T5 Judgment — Confirm prior-art coverage for both changed paths and reconcile the 0.60.0 milestone with a `main` fix. Plan records a merged-history search for Doctor and a closed-unmerged PR search for both files, and the one-commit review snapshot cannot settle the full history (`brief.md:87`, `brief.md:157`).
- [ ] Validation — fitness-to-purpose — Confirm that v11's literal comparison and the proposed repair guidance meet operators' needs, since they rely on the warning to locate and correct divergence before rerunning activation (`brief.md:44`, `template/.secret-guard/activate.sh:203`).
- [ ] `template/tests/test_doctor.py:1260-1278`: the bare-repository test covers only half of the brief's bare case. The brief's Cases list says "its own directory is never reported; its linked worktrees are compared (new test)". The test checks that `bare.git` is never named, but never adds a divergence in the `worktrees/wt` git directory to check that doctor flags it. A regression that skipped every directory when the main worktree is bare (for example, `dirs = []` covering the `entries` too) would still pass. Suggested fix: after the final OK assertion, add `includeIf "gitdir:<bare>/worktrees/wt"` with a different value and call `self._assert_names`, adjusted so it builds the path from `self.d`, which is already `bare`. This is P3 coverage; the current code is correct.
- [ ] **The stated fail-closed rule can't be built on `_git_raw`, and the brief doesn't say how to tell "unset" from "unreadable".** `_git_raw` returns `None` for any non-zero exit (`template/src/pdca_harness/doctor.py:640-643`). The existing `hooks_set` test and the old `_worktree_overrides` both read `None` as "unset" (`:806`, `:729`). `git config --get` exits 1 when the key is unset. For a malformed config it exits 3 (and 128 for other failures), and `_git_raw` returns `None` for these too. If Do reuses `_git_raw` for W, a git directory whose config can't be read looks unset. Its cell is then "R unset, W unset → no finding", which is exactly the fail-open the brief's rule forbids. The guard is no help as a reference: it sends every `config --get` failure to the unset branch (`template/.secret-guard/activate.sh:195-201`, `>/dev/null 2>&1 … else`). Suggestion: the brief should name the mechanism. Exit 1 means unset; any other non-zero from `--get` or `--path` means "could not establish", so the directory is reported. It should also add a test leg for it (for example, a `worktrees/<name>/config.worktree` with `extensions.worktreeConfig`, or an included file that doesn't parse), or else say explicitly that this cell is left untested.
- [ ] **The reference value is stripped, which contradicts "compared literally".** Scope says "The reference value is the one `secret_guard_status` already reads at `repo` (`:806-807`)". That read is `(_git_raw(repo, "config", "--path", "core.hooksPath") or "").strip()` (`doctor.py:807`). The guard removes exactly one trailing newline, using a sentinel (`activate.sh:152-155`), and compares the rest byte for byte (`:198`). If Do reuses the stripped R and strips W the same way (the obvious way to remove `config`'s newline), then values that differ only by leading or trailing whitespace (`"/hooks "` against `"/hooks"`) compare equal. Doctor then reports OK where activation refuses, which breaks the brief's own invariant ("never less"). The brief needs to say how to normalise: strip only the single trailing `\n`, on both R and W. The same cell covers a value with an embedded newline, which the guard refuses outright (`activate.sh:163-166`). The brief doesn't mention it; the literal compare probably handles it, but it should be stated.
- [ ] **R set but empty: the brief's "compare literally" and its "mirror v11" disagree, and the brief's ordering decides which hint appears.** v11 never compares with an empty R. It dies first with "set but empty" (`activate.sh:167-168`). Its loop also flags any W that is set-empty, even when R is the same empty value (`[ -n "$hpv" ]`, `:198`). The brief's Cases cover only "R = X, W unset or empty" and "R unset". In the brief, the worktree finding stays "before the empty / relative `core.hooksPath` checks", and the common dir is always enumerated for a non-bare clone. So with R = `""`:
- [ ] **The fail-closed rule can't be built with the helper the brief points Do at, and no test checks it.** The brief says: "Fail-closed rule for every unlisted cell, including a git directory whose config cannot be read: report that git directory as differing (WARN …). Never return OK for a worktree whose effective value doctor could not establish." Doctor's only git helper is `_git_raw` (`doctor.py:640-643`). It returns `None` for any non-zero exit, so "key unset" (`git config --get` exit 1) and "config unreadable / git failed" (exit 128 etc.) come back the same. With `_git_raw`, an unreadable worktree config reads as "unset". When R is unset, that counts as a match, and doctor returns OK: the opposite of fail-closed. Building the rule as written means a second change: a return-code-aware git call, or a new helper. The brief doesn't name that, and no listed test covers it. The guard isn't fail-closed here either. At `activate.sh:197-201`, a failing `config --get` is treated as unset. So this goes beyond mirroring the peer. Either:
- [ ] **Two of the issue's "Done when" requirements have no test, so Check can't verify them.** The issue's Done-when lists "read through each git directory, including dot-prefixed `worktrees/` entries" and "compare literally". The brief's test list covers only `includeIf "gitdir:"`, `includeIf "onbranch:"`, the existing `:1158` worktreeConfig case, and bare. The Cases table also lists dot-prefixed `worktrees/.topic`, the trailing-slash/symlink literal compare, R=X with W unset, a missing `gitdir` file, and a moved checkout. No test is required for any of them, so a Do that uses `Path.glob("*")`/`iterdir` wrongly, or normalises paths, would pass every gate. Two cheap tests would close this, and both fail on today's code because v10 ignores anything outside worktreeConfig:
- [ ] **"Every clone" is a for-all claim; only the listed tests can show it.** The Success criterion says doctor "returns `WARN` for every clone where at least one worktree git directory's effective `core.hooksPath` differs". A gate can only check named fixtures. The Falsifiability section shows red→green only for the `includeIf` legs, and it calls the bare leg green-before-and-after. Restate the criterion as the list of red→green tests (with the two above added). Otherwise Check is judging a universal claim it can't falsify.
- [ ] **A set-but-empty reference is handled differently from the guard, and the brief doesn't say so.** The guard flags a worktree only if `[ "$hooks_set" = yes ] && [ -n "$hpv" ] && [ "$hpv" = "$hooks_path" ]` fails (`activate.sh:199`). With R set to `""`, every worktree differs. The brief's "compared literally" treats W=`""` (inherited) as equal to R=`""`, so the worktree finding stays silent. The row still WARNs, because the later empty-`core.hooksPath` check (`doctor.py:809-811`) catches it. So the result is safe, but the hint differs from what the brief says the guard does. State in Cases that R set-empty falls through to the existing empty check. Then Do won't add a special case, and a reviewer won't flag the gap.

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
- Iteration delta (if iterating): Auto-iterate (round 2): rebuilding for the implementation-level findings — C5 Causal adequacy — Preserve the exact common Git directory so the warning names the worktree that needs repair. With a trailing space in an activated bare repository's directory name, v11 named its divergent linked worktree, while Doctor reported `not active in this clone` because `.strip()` removed that space before enumeration (`template/src/pdca_harness/doctor.py:825`, `template/src/pdca_harness/doctor.py:752`, `template/.secret-guard/activate.sh:189`, `review-test-tmp/git-common-dir-isolated.log:8`).; `template/tests/test_doctor.py:1260-1278`: the bare-repository test covers only half of the brief's bare case. The brief's Cases list says "its own directory is never reported; its linked worktrees are compared (new test)". The test checks that `bare.git` is never named, but never adds a divergence in the `worktrees/wt` git directory to check that doctor flags it. A regression that skipped every directory when the main worktree is bare (for example, `dirs = []` covering the `entries` too) would still pass. Suggested fix: after the final OK assertion, add `includeIf "gitdir:<bare>/worktrees/wt"` with a different value and call `self._assert_names`, adjusted so it builds the path from `self.d`, which is already `bare`. This is P3 coverage; the current code is correct.. Deferred, not addressed here: 8 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-13

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 7 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
