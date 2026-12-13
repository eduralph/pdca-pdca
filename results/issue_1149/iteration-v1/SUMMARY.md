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

Issue #1149 updates `pdca doctor` to warn when a worktree’s effective `core.hooksPath` differs under secret guard v11’s activation rule.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines the false `OK` in terms of v11’s refusal and requires the warning to name the differing git directory (`brief.md:21`, `brief.md:79`, `template/.secret-guard/activate.sh:186`). |
| C2 Reproduction (red pre-fix) | PASS | With the production fix stashed, all five new divergence tests returned `OK` where they required `WARN`. The existing worktree override still warned and failed on the updated hint (`template/tests/test_doctor.py:1158`, `template/tests/test_doctor.py:1187`, `gate-logs/C4-verify.log:105`). |
| C3 Change | PASS | The patch stays within doctor’s worktree warning and its tests, with the warning on the normal doctor path for instance and target checkouts (`template/src/pdca_harness/doctor.py:823`, `template/src/pdca_harness/doctor.py:940`, `template/tests/test_doctor.py:1171`). |
| C4 Verification (red→green) | PASS | All 84 doctor tests passed after restoring the fix, including the git-directory-specific warnings and the bare-repository regression guard (`template/tests/test_doctor.py:1171`, `template/tests/test_doctor.py:1228`, `gate-logs/C4-verify.log:13`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Preserve Git’s literal path values — v11 names the linked git directory for both a trailing carriage return and a non-UTF-8 path value, while doctor reports `OK` in the first case and raises `UnicodeDecodeError` in the second (`template/src/pdca_harness/doctor.py:643`, `template/src/pdca_harness/doctor.py:724`, `template/.secret-guard/activate.sh:196`). |
| T1 Structure | PASS | The disposable target matched the supplied patch byte for byte and passed `git diff --check`, so the test and review evidence cover the supplied change (`template/src/pdca_harness/doctor.py:719`, `template/tests/test_doctor.py:1164`). |
| T2 Shape | PASS | Independent docs lint, the 76-page render, and the link and ADR checks passed. Both frozen docs logs also show clean renders and link audits (`.github/workflows/docs-check.yml:40`, `gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`). |
| T3 Runtime | PASS | Frozen evidence shows the render and update cases passed in the 61-test root suite and the 3,965-test driver suite passed with five skips. The local runtime replay hit the same `bwrap` ownership failure with and without the fix (`gate-logs/T3-suite.log:39`, `gate-logs/T3-suite.log:77`, `gate-logs/T3-suite.log:3878`, `template/tests/test_leaf_sandbox_install.py:1299`). |
| T4 Contribution | N/A | Contribution artifacts are drafted after Check and the substantive audit runs at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | PASS | The warning gives users the affected directories and actionable remediation in one logical change. The prior-art check found no conflicting work on either path (`template/src/pdca_harness/doctor.py:825`, `brief.md:157`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether to ship the v11 parity fix on `main` once comparison parity is restored — the brief targets `main` while #1149 carries the 0.60.0 milestone (`brief.md:79`, `brief.md:87`). |

- **Literal comparison.** On Git 2.53.0 with real pre-commit 4.7.0, Git returned the same path followed by `\n` in the main checkout and by `\r\n` in the linked git directory. Python’s `text=True` read made those outputs equal before the patch removed its trailing newline. A separate linked-worktree path containing a non-UTF-8 byte failed at the text read. The real v11 script exited 1 and named the linked git directory in both runs. Doctor and v11 also agreed in direct checks for a moved checkout, a missing `gitdir` marker, and a trailing space (`template/src/pdca_harness/doctor.py:643`, `template/src/pdca_harness/doctor.py:724`, `template/.secret-guard/activate.sh:150`).
- **Production test path.** The scanner’s selection was empty because the patch adds cases to an existing file. The file imports production `doctor`, and the tests call `secret_guard_status` through their shared status helper (`gate-logs/C5-prod-path.log:10`, `template/tests/test_doctor.py:17`, `template/tests/test_doctor.py:1034`).
- **Runtime replay.** The installed `bwrap` directory and binary appeared under UID 65534 in the review sandbox. The existing trust rule requires UID 0, and the same optional host test failed on the pre-fix production code. The local root replay skipped prior-release compatibility because the disposable checkout has no tags. The frozen log records the five update cases passing (`template/src/pdca_harness/leaves.py:673`, `template/tests/test_leaf_sandbox_install.py:1293`, `tests/test_update_compat.py:55`, `gate-logs/T3-suite.log:77`).
- **Prior art.** The path-filtered `main` histories for `template/src/pdca_harness/doctor.py` and `template/tests/test_doctor.py` trace the original secret-guard check to #959. I checked the changed-file lists for all 14 closed-unmerged PRs returned by GitHub. None touched either path. [Doctor history](https://github.com/eduralph/pdca-harness/commits/main/template/src/pdca_harness/doctor.py), [test history](https://github.com/eduralph/pdca-harness/commits/main/template/tests/test_doctor.py).

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue 1149 (doctor: v11 worktree core.hooksPath rule)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. Every line cited is in the patched tree at `$PDCA_TARGET`. Gate evidence: in `gate-logs/C4-verify.log`, all six affected tests fail on the pre-fix code (the five new `includeIf` tests and the reworded `:1158` test) and pass with the fix. T3 is green.

**Correctness: no defects found.** I checked `_worktree_divergence` against the guard loop at `template/.secret-guard/activate.sh:186-209`, and each point below matches it:
- Enumeration: `template/src/pdca_harness/doctor.py:742-748`. `iterdir()` returns every entry, dot-prefixed ones included, and never `.` or `..`. That is the same set as the guard's `*`, `.[!.]*` and `..?*` globs. The `gitdir` filter (`is_file`, which follows symlinks) is the same as `[ -f ]`. A failed `worktree list` leaves the list as `[""]`, so the repository is treated as not bare, which is also what the guard's awk does.
- Bare detection: `doctor.py:742-743`. Reading the `-z` porcelain output up to the first empty field is the same as the guard's awk `/^$/ { exit }`. I confirmed the record layout with git 2.53 (`worktree <p>\0bare\0\0…`).
- Set/unset and literal comparison: `doctor.py:719-727` and `doctor.py:751-752`. The function removes exactly one trailing `\n` and treats a failed `--path` as `""`. `same = (ref_set and bool(w) and w == ref) if w_set else not ref_set` matches the guard's branches at `activate.sh:195-201` exactly.
- When R is set but empty or unreadable, the function returns early at `doctor.py:739`, and the existing empty-path WARN at `doctor.py:834-836` reports the row. The guard dies before its loop in the same cases. A relative R is not skipped, so the divergence check may report it before the relative-path check does. Doctor then says more than the guard, which the brief's invariant allows.

**Findings (advisory, none blocking):**

- `template/tests/test_doctor.py:1239-1241`: the bare-repository regression guard never checks that its fixture works. It does not assert that `git --git-dir=<bare> config --get core.hooksPath` now returns the included value. If the `gitdir:` include did not match (for example, a temp path reached through a symlink), the final `(OK, "")` assertion would pass without testing the bare-skip branch at `doctor.py:743`. The rubric requires that "a test must be able to fail". I ran the same fixture by hand with git 2.53 and the include does apply (`bare.git` reads the value; `worktrees/wt` exits 1), so the test is sound today. A one-line assertion would keep it that way. This is P3-level, so it is not tagged NEEDS-HUMAN.
- `template/tests/test_doctor.py:1204`: the dot-prefixed fixture assumes that `git worktree add <tmp>/.topic` names the git directory `-topic`. The brief verified this with git 2.53. On a git version that names it differently, `rename` raises `FileNotFoundError`, so the test errors loudly rather than passing silently. CI runs on `ubuntu-latest`, which has a recent git, so this is a note, not a defect.
- `template/src/pdca_harness/doctor.py:738` vs `doctor.py:832-833`: the row now reads `core.hooksPath` at `repo` twice: once without stripping through `_hooks_path_at`, and once more with `.strip()` for the existing checks below it. That costs two extra `git` subprocesses per doctor run, which is negligible. Reusing `_hooks_path_at` for the later reads would make the two reads agree, but the later checks still strip on purpose, and changing that is outside this slice's scope. No action needed.

Reuse: the patch builds on `_git_raw` as the brief asks and adds no new git helper. It deletes `_worktree_overrides`, and nothing else in `$PDCA_TARGET` still refers to it or to the old hint text. The template/render parity rule does not apply, because `doctor.py` exists only under `template/`.

No NEEDS-HUMAN items. On both lenses, the diff is clean apart from the minor test-hardening notes above.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — Preserve Git’s literal path values — v11 names the linked git directory for both a trailing carriage return and a non-UTF-8 path value, while doctor reports `OK` in the first case and raises `UnicodeDecodeError` in the second (`template/src/pdca_harness/doctor.py:643`, `template/src/pdca_harness/doctor.py:724`, `template/.secret-guard/activate.sh:196`).
- [ ] Validation — fitness-to-purpose — Decide whether to ship the v11 parity fix on `main` once comparison parity is restored — the brief targets `main` while #1149 carries the 0.60.0 milestone (`brief.md:79`, `brief.md:87`).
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
- Iteration delta (if iterating): Auto-iterate (round 1): rebuilding for the implementation-level findings — C5 Causal adequacy — Preserve Git’s literal path values — v11 names the linked git directory for both a trailing carriage return and a non-UTF-8 path value, while doctor reports `OK` in the first case and raises `UnicodeDecodeError` in the second (`template/src/pdca_harness/doctor.py:643`, `template/src/pdca_harness/doctor.py:724`, `template/.secret-guard/activate.sh:196`).. Deferred, not addressed here: 7 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-13

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 7 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
