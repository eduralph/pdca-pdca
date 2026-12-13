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

Issue #1149 aligns `pdca doctor`’s worktree `core.hooksPath` check with secret guard v11 so a divergent worktree is named before the clone is reported healthy.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines an observable false `OK`, the exact git-directory warning that replaces it, and regression cases for bare repositories and literal Git values (`brief.md:21`, `template/.secret-guard/activate.sh:176`). |
| C2 Reproduction (red pre-fix) | PASS | Both conditional-include cases independently returned `OK` before the fix, where the tests require `WARN` and the affected git directory (`template/tests/test_doctor.py:1181`, `template/tests/test_doctor.py:1208`, `template/tests/test_doctor.py:1216`). |
| C3 Change | PASS | The patch stays within Doctor’s secret-guard check and its tests, and preserves the early worktree warning so a later diagnostic cannot obscure which directory needs repair (`template/src/pdca_harness/doctor.py:840`). |
| C4 Verification (red→green) | PASS | Stashing only the production fix yielded 11 failures and one error with the updated tests retained. Restoring it passed all 88 tests, matching the frozen gate (`review-red.log:211`, `review-green.log:5`, `gate-logs/C4-verify.log:228`). |
| C5 Causal adequacy | PASS | Doctor and v11 agreed on which directories to name with real Git and installed pre-commit, including missing checkouts, bare-linked worktrees, and byte-level path differences (`template/src/pdca_harness/doctor.py:770`, `template/.secret-guard/activate.sh:196`, `template/tests/test_doctor.py:1304`). |
| T1 Structure | PASS | Instance and target clones use the same deterministic Doctor entry point, and the new comparison reads Git state without modifying those checkouts (`template/src/pdca_harness/doctor.py:746`, `template/src/pdca_harness/doctor.py:962`). |
| T2 Shape | PASS | Local docs lint, site rendering, relative-link and ADR checks passed. Both frozen shape logs show clean lint and link audits (`.github/workflows/docs-check.yml:40`, `gate-logs/T2-docs.log:16`, `gate-logs/host-ci-docs.log:15`). |
| T3 Runtime | PASS | The frozen render/update and offline suites passed. Both local reruns hit the same optional host `bwrap` trust failure, reproduced on the pre-fix code (`gate-logs/T3-suite.log:95`, `gate-logs/T3-suite.log:3880`, `template/tests/test_leaf_sandbox_install.py:1299`). |
| T4 Contribution | N/A | The Check gate deferred by design because `pr-description.md` is drafted later. Publish reruns the substantive audit (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN | Decide which milestone should track #1149 — it is assigned to 0.60.0 and the patch targets `main`, which the roadmap places on 0.61 (`docs/design/architecture/09-build-order-and-roadmap.md:31`). [Issue #1149](https://github.com/eduralph/pdca-harness/issues/1149) |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm the warning and recovery instructions give operators enough information to align the affected worktrees and rerun activation — the fix is useful only if users can act on the directories it names (`template/src/pdca_harness/doctor.py:842`). |

- **Prior art.** I checked both affected paths on the pinned base and on `main`. The last substantive change to the worktree rule introduced Doctor’s v10 check, and the v11 template update left both Doctor files untouched. I inspected the changed files of all 14 closed-unmerged PRs returned for the repository. Neither affected path appeared. [Doctor history](https://github.com/eduralph/pdca-harness/commits/main/template/src/pdca_harness/doctor.py), [test history](https://github.com/eduralph/pdca-harness/commits/main/template/tests/test_doctor.py), [v11 template update](https://github.com/eduralph/pdca-harness/commit/a6db455)
- **Production evidence.** The configured C5 scanner reported no new test files to inspect. The existing test file calls the production `secret_guard_status` directly. I reran 12 guard cases with Git 2.53.0 and installed pre-commit 4.7.0. In separate checks, both Doctor and v11 named both divergent directories, flagged a value with a trailing space and an unset linked value against a set reference, and retained the empty-reference diagnostic (`gate-logs/C5-prod-path.log:10`, `template/tests/test_doctor.py:1042`, `template/tests/test_doctor.py:1181`).
- **Reviewer host.** The installed `bwrap` and its directory appear as UID 65534 inside the reviewer sandbox, so the existing UID 0 trust check fails. The local rendered suite reached the same test. I stopped the first root run after finding that its rendered subprocess dropped `TMPDIR`. The rerun preserved the scratch path and skipped previous-release update compatibility because the disposable target has no release tags. The frozen gate shows the update tests ran and passed (`template/src/pdca_harness/leaves.py:673`, `review-driver-suite.log:3782`, `review-root-confined.log:67`, `review-root-confined.log:2102`, `gate-logs/T3-suite.log:77`).

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue 1149 (doctor worktree core.hooksPath, v11 rule)

Lenses: correctness bugs the patch introduces, plus reuse, simplification and efficiency. Grounded on `$PDCA_TARGET` with the patch applied. Gates: C4 shows red before the fix and green after it, and T3 (the root and driver suites) is green.

**Verdict: no P1 or P2 defects.** I checked `_worktree_divergence` against the guard loop at `template/.secret-guard/activate.sh:186-209`, cell by cell, and it matches:
- Bare detection on the main record reads `-z` up to the first blank line, as the guard's awk does.
- Enumeration includes dot-prefixed entries and skips entries with no `gitdir` file.
- Set or unset comes from `--get`.
- A value that is set but fails `--path` becomes `b""` and is flagged.
- Exactly one trailing `\n` is removed, the comparison is literal bytes, and `R == ""` skips to the empty-path hint.

The new tests reach the behaviour only through `secret_guard_status`. `_assert_names` pins the exact parenthesised list, so a stray extra directory would fail it. Each test also cross-checks that the real activation refuses the same git directory, so the tests can fail. The P3 notes below are advisory only. None of them needs a human decision.

- `template/src/pdca_harness/doctor.py:838` (with `:870`): this patch now keeps the common directory `d` byte-exact through `os.fsdecode`. Before, `_git_raw` text-decoded it and `.strip()` trimmed it. Only the divergence hint goes through `_printable_path` (`doctor.py:843`). The row's later hints still interpolate `d` raw: the symlink hint `f"... in {d} is a symlink"` at `:870`, and any hint that reaches `print` at `doctor.py:64`. So a git directory ending in `\r` can now overwrite the row on a terminal. A non-UTF-8 directory now carries lone surrogates into `print` and can raise `UnicodeEncodeError` there. Before the patch it failed earlier, inside `subprocess.run(text=True)`. That is the same "a name cannot forge a line of the report" class that `_printable_path`'s docstring (`:655-658`) claims to close, but it is only half closed. One fix is to route `d` through `_printable_path` wherever a hint embeds it. P3 hardening; it needs a pathological directory name to trigger.
- `template/src/pdca_harness/doctor.py:647-651`: `_git_bytes` is a copy of `_git_raw` (`:641-644`) without `text=True` and without the `env` pass-through. The brief asked for no new git helper. The byte read is justified by the round-1 finding about CR and non-UTF-8 values, but a `text: bool = True` keyword on `_git_raw` would give the same result without a second subprocess wrapper. It would also keep the `env=` option, which `_git_bytes` silently drops. This is a simplification nit, not a bug, because no caller of `_git_bytes` needs `env`.
- `template/src/pdca_harness/doctor.py:756` and `:849-850`: the reference core.hooksPath at `repo` is now read twice per doctor run. `_worktree_divergence` reads it as bytes with `--get` and `--path`, then the row's own path checks read it again as stripped text. The two reads cannot disagree on set versus unset, so this is not a bug. It costs two extra git processes per clone, on top of the 2 + 2N that the per-git-directory loop needs. Passing `ref` back, or computing it once in `secret_guard_status`, would remove that. Efficiency nit only.
- `template/src/pdca_harness/doctor.py:654-661`: `_printable_path` escapes non-printable characters and non-UTF-8 bytes, but leaves a literal backslash and the `", "` separator alone. A worktree whose name is written literally as `caf\xe9`, or one that contains `", "`, renders the same as an escaped name or as two directories in the hint. This is cosmetic, because the hint is advisory text and the guard's own refusal names the directory unambiguously. I'm noting it, not asking for a fix.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] T5 Judgment — Decide which milestone should track #1149 — it is assigned to 0.60.0 and the patch targets `main`, which the roadmap places on 0.61 (`docs/design/architecture/09-build-order-and-roadmap.md:31`). [Issue #1149](https://github.com/eduralph/pdca-harness/issues/1149)
- [x] Validation — fitness-to-purpose — Confirm the warning and recovery instructions give operators enough information to align the affected worktrees and rerun activation — the fix is useful only if users can act on the directories it names (`template/src/pdca_harness/doctor.py:842`).
- [x] **The stated fail-closed rule can't be built on `_git_raw`, and the brief doesn't say how to tell "unset" from "unreadable".** `_git_raw` returns `None` for any non-zero exit (`template/src/pdca_harness/doctor.py:640-643`). The existing `hooks_set` test and the old `_worktree_overrides` both read `None` as "unset" (`:806`, `:729`). `git config --get` exits 1 when the key is unset. For a malformed config it exits 3 (and 128 for other failures), and `_git_raw` returns `None` for these too. If Do reuses `_git_raw` for W, a git directory whose config can't be read looks unset. Its cell is then "R unset, W unset → no finding", which is exactly the fail-open the brief's rule forbids. The guard is no help as a reference: it sends every `config --get` failure to the unset branch (`template/.secret-guard/activate.sh:195-201`, `>/dev/null 2>&1 … else`). Suggestion: the brief should name the mechanism. Exit 1 means unset; any other non-zero from `--get` or `--path` means "could not establish", so the directory is reported. It should also add a test leg for it (for example, a `worktrees/<name>/config.worktree` with `extensions.worktreeConfig`, or an included file that doesn't parse), or else say explicitly that this cell is left untested.
- [x] **The reference value is stripped, which contradicts "compared literally".** Scope says "The reference value is the one `secret_guard_status` already reads at `repo` (`:806-807`)". That read is `(_git_raw(repo, "config", "--path", "core.hooksPath") or "").strip()` (`doctor.py:807`). The guard removes exactly one trailing newline, using a sentinel (`activate.sh:152-155`), and compares the rest byte for byte (`:198`). If Do reuses the stripped R and strips W the same way (the obvious way to remove `config`'s newline), then values that differ only by leading or trailing whitespace (`"/hooks "` against `"/hooks"`) compare equal. Doctor then reports OK where activation refuses, which breaks the brief's own invariant ("never less"). The brief needs to say how to normalise: strip only the single trailing `\n`, on both R and W. The same cell covers a value with an embedded newline, which the guard refuses outright (`activate.sh:163-166`). The brief doesn't mention it; the literal compare probably handles it, but it should be stated.
- [x] **R set but empty: the brief's "compare literally" and its "mirror v11" disagree, and the brief's ordering decides which hint appears.** v11 never compares with an empty R. It dies first with "set but empty" (`activate.sh:167-168`). Its loop also flags any W that is set-empty, even when R is the same empty value (`[ -n "$hpv" ]`, `:198`). The brief's Cases cover only "R = X, W unset or empty" and "R unset". In the brief, the worktree finding stays "before the empty / relative `core.hooksPath` checks", and the common dir is always enumerated for a non-bare clone. So with R = `""`:
- [x] **The fail-closed rule can't be built with the helper the brief points Do at, and no test checks it.** The brief says: "Fail-closed rule for every unlisted cell, including a git directory whose config cannot be read: report that git directory as differing (WARN …). Never return OK for a worktree whose effective value doctor could not establish." Doctor's only git helper is `_git_raw` (`doctor.py:640-643`). It returns `None` for any non-zero exit, so "key unset" (`git config --get` exit 1) and "config unreadable / git failed" (exit 128 etc.) come back the same. With `_git_raw`, an unreadable worktree config reads as "unset". When R is unset, that counts as a match, and doctor returns OK: the opposite of fail-closed. Building the rule as written means a second change: a return-code-aware git call, or a new helper. The brief doesn't name that, and no listed test covers it. The guard isn't fail-closed here either. At `activate.sh:197-201`, a failing `config --get` is treated as unset. So this goes beyond mirroring the peer. Either:
- [x] **Two of the issue's "Done when" requirements have no test, so Check can't verify them.** The issue's Done-when lists "read through each git directory, including dot-prefixed `worktrees/` entries" and "compare literally". The brief's test list covers only `includeIf "gitdir:"`, `includeIf "onbranch:"`, the existing `:1158` worktreeConfig case, and bare. The Cases table also lists dot-prefixed `worktrees/.topic`, the trailing-slash/symlink literal compare, R=X with W unset, a missing `gitdir` file, and a moved checkout. No test is required for any of them, so a Do that uses `Path.glob("*")`/`iterdir` wrongly, or normalises paths, would pass every gate. Two cheap tests would close this, and both fail on today's code because v10 ignores anything outside worktreeConfig:
- [x] **"Every clone" is a for-all claim; only the listed tests can show it.** The Success criterion says doctor "returns `WARN` for every clone where at least one worktree git directory's effective `core.hooksPath` differs". A gate can only check named fixtures. The Falsifiability section shows red→green only for the `includeIf` legs, and it calls the bare leg green-before-and-after. Restate the criterion as the list of red→green tests (with the two above added). Otherwise Check is judging a universal claim it can't falsify.
- [x] **A set-but-empty reference is handled differently from the guard, and the brief doesn't say so.** The guard flags a worktree only if `[ "$hooks_set" = yes ] && [ -n "$hpv" ] && [ "$hpv" = "$hooks_path" ]` fails (`activate.sh:199`). With R set to `""`, every worktree differs. The brief's "compared literally" treats W=`""` (inherited) as equal to R=`""`, so the worktree finding stays silent. The row still WARNs, because the later empty-`core.hooksPath` check (`doctor.py:809-811`) catches it. So the result is safe, but the hint differs from what the brief says the guard does. State in Cases that R set-empty falls through to the existing empty check. Then Do won't add a special case, and a reviewer won't flag the gap.
- [x] T5 Judgment — Confirm prior-art coverage for both changed paths and reconcile the 0.60.0 milestone with a `main` fix. Plan records a merged-history search for Doctor and a closed-unmerged PR search for both files, and the one-commit review snapshot cannot settle the full history (`brief.md:87`, `brief.md:157`).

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
- By / date: Eduard Ralph / 2026-12-13

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 7 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- Follow-up: doctor's secret-guard row still interpolates the raw git directory `d` in later hints (e.g. symlink hint, doctor.py:870) — route through `_printable_path` (P3, code-review on #1149).
- Follow-up: doctor does not check a reference core.hooksPath with an embedded newline, which activate.sh:163-166 refuses (left out of #1149's invariant).
