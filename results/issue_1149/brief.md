# Brief — issue 1149 / doctor-worktree-hookspath-v11-rule

> The Plan artifact (docs 02 §PLAN). Do reads ONLY this file.

- **Slug:** doctor-worktree-hookspath-v11-rule
- **Kind:** enhancement
- **Defect:** `pdca doctor`'s secret-guard row reports OK for a clone that secret guard v11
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
- **Success criterion:** `doctor.secret_guard_status(<clone>)` applies v11's worktree rule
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
- **Falsifiability:** RED is reachable in the offline driver suite, which C4 runs as
  `cd template && PYTHONPATH=src python3 -m unittest tests.test_doctor`. With the
  `doctor.py` hunks reverted, the `includeIf` tests get `('OK', '')` and fail. This was shown
  at Plan for `onbranch:` against `origin/main` code. The tests must reach the behaviour only
  through `doctor.secret_guard_status`, which exists before the fix. A test that imports a new
  helper fails to import on the red leg, and C4 exits 77 (UNVERIFIABLE) instead of red.
  **Fixture gotcha, verified with git 2.53:** `includeIf "gitdir:<clone>/.git/worktrees/linked/"`
  with a trailing slash does **not** match the linked worktree's own git directory. The exact
  path (no trailing slash), or `…/worktrees/**`, does. Use the resolved (`Path.resolve()`)
  temp path. Add the divergence **after** `self._activate()`, because activation refuses a
  divergent clone (as the existing `:1158` test already does).
  **Dot-prefixed fixture, verified with git 2.53:** `git worktree add <tmp>/.topic` names
  the git dir `worktrees/-topic`, **not** `.topic`, so it does not test dot-prefixed
  enumeration by itself. After adding it, rename `<clone>/.git/worktrees/-topic` to
  `…/worktrees/.topic` and rewrite `<tmp>/.topic/.git` to `gitdir: <clone>/.git/worktrees/.topic`.
  Git then accepts the worktree (`status`, `worktree list` work), and
  `git --git-dir=…/worktrees/.topic config --path core.hooksPath` returns the `includeIf`
  value.
  **Unexpandable fixture, verified with git 2.53:** put `hooksPath = ~nosuchuserzz/h` in the
  included file and match only the worktree git dir. `--get` exits 0, `--path` exits 128, and
  reads at the main checkout are unaffected. Add it after `worktree add`, because a shared
  value like that makes `worktree add` itself fail.
  **Bare fixture, verified at Plan:** `git clone --bare up bare.git`, then set
  `remote.origin.fetch` to `+refs/heads/*:refs/remotes/origin/*`, `fetch`, and
  `remote set-head origin -a`. Then `worktree add <wt> -b wt origin/master` and activate in
  `<wt>`; `secret_guard_status(<wt>)` returns OK. Next, give only the bare directory a value
  with `includeIf "gitdir:<bare.git resolved>"` (exact path), which sets `core.hooksPath` there
  and leaves the `wt` git directory unset. v11 activation in `<wt>` still exits 0. Doctor
  must not name `bare.git` as a differing directory. This leg is green both before and after
  the fix (v10 skipped bare too). It is a regression guard; the `includeIf` legs provide the
  red.
- **Invariant to restore:** Doctor's secret-guard row is OK only for a clone the guard would
  accept, as far as worktree divergence goes: every git directory the guard's worktree loop
  (`activate.sh:186-209`) would name, doctor names too. Doctor may report more than the guard
  enforces, never less. Source: `doctor.py:622-628` (doctor exists so the row means "the
  guard protects this clone") and the v11 rule text at `activate.sh:176-185`. Not covered:
  the guard's separate refusal of a reference value with an embedded newline
  (`activate.sh:163-166`). It is not a worktree condition, doctor does not check it today,
  and it is a follow-up candidate, not this slice.
- **Repo + branch target:** eduralph/pdca-harness @ main. The issue says so ("new behaviour,
  not a regression in the 0.60 candidate"), and INTEGRATION §2 sends non-regressions to
  `main`. The issue is on **Milestone 0.60.0**, but a `main` fix does not ship in `v0.60.0`;
  the milestone belongs to the human. `Fixes #1149`.
- **Ordering note:** Independent of 1148: no shared files (`doctor.py`, `test_doctor.py` here;
  two docs files there) and a different target branch. The v11 guard it mirrors (#1139) is
  already merged to `main`. Sizer: one function plus its tests; no split.
- **Surfaces:** data
- **Difficulty:** low
- **Scope:** Make the secret-guard row's worktree finding apply v11's effective-value rule in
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
- **Cases:** Reference R is `config --path core.hooksPath` at `repo`. W is the same read
  through each worktree git directory.
  - R unset, every W unset → no finding (`test_activated_and_current_is_ok`).
  - R = X, W inherits X → no finding.
  - R unset, W = Y via `includeIf "gitdir:"` → flagged (new test, red pre-fix).
  - R unset, W = Y via `includeIf "onbranch:"` → flagged (new test, red pre-fix).
  - R unset, W = `""` via `extensions.worktreeConfig` → flagged (existing `:1158` test; update
    its asserted hint text to the new wording).
  - R set but empty → the worktree finding is skipped and the existing empty-path hint
    (`doctor.py:809-811`) reports the row. The guard stops there too, before its loop
    (`activate.sh:167-168`).
  - R = X, W = X′ that differs only by a trailing slash or a symlink alias → flagged (literal
    compare; test 4).
  - R = `"/hooks"`, W = `"/hooks "` → flagged (only one trailing `\n` is removed).
  - W set (`--get` exits 0) but `--path` fails → flagged (the guard's `|| hpv=""`, `:197`;
    test 5).
  - R = X, W unset or empty → flagged.
  - The worktree's git directory is named with a leading dot (`worktrees/.topic`) → checked.
  - A `worktrees/<name>` entry with no `gitdir` file → skipped, as the guard skips it.
  - The worktree directory is missing or moved, but its git directory still has `gitdir` → still
    checked, because the read goes through the git directory, not the checkout.
  - A bare repository → its own directory is never reported; its linked worktrees are
    compared (new test).
  - No linked worktrees → no finding.

  Rule for every unlisted cell: doctor's verdict for a git directory equals the guard loop's
  verdict for it (`activate.sh:195-202`). In particular, a git directory whose config cannot
  be parsed (`--get` exits 3 or 128) counts as unset, as the guard counts it. Doctor does not
  claim more than the guard here, and Git itself refuses to run in a worktree whose config
  does not parse, so no commit can skip the hook there. No test is required for this cell.
- **Repro instruction:** On `main`, in a `template/tests/test_doctor.py` secret-guard fixture
  (`setUp` at `:1004`): `self._activate()`, then
  `git -C <clone> worktree add -q <tmp>/linked -b linked`, then
  `git -C <clone> config includeIf.onbranch:linked.path <tmp>/inc.cfg`, where `inc.cfg` sets
  `[core] hooksPath = <tmp>/elsewhere`. `doctor.secret_guard_status(clone)` returns
  `('OK', '')`. Re-running activation in the clone exits 1.
- **External dependencies:** none
- **Test file:** template/tests/test_doctor.py
- **Citations expected:** Do must cite path:line on `main` for every change. The peer is the
  v11 rule in `template/.secret-guard/activate.sh:186-209`. Mirror its enumeration (the
  common dir unless bare; `worktrees/*`, `.[!.]*`, `..?*` entries with a `gitdir` file), its
  set/unset/literal comparison, and its refusal text. Do may open that one range. The
  existing finding to replace is at `template/src/pdca_harness/doctor.py:718-731` and
  `:799-803`. The read helper is `_git_raw`, `doctor.py:640-643`; the guard's newline
  handling is `activate.sh:150-155`. The bare detection peer is `_repo_worktrees`, `doctor.py:687-696`.
- **Prior-art check (triage cycles):** Merged history (`git log origin/main -- template/src/pdca_harness/doctor.py`):
  2024ac5 "feat(doctor): report the secret guard in each clone the harness commits into
  (#959)" added the v10 rule. Later commits (5f11cf1, 8c67fa1, df11e82, 781599d) do not touch
  it. a6db455 (#1139) shipped v11 to the template and left doctor out of scope on purpose.
  Closed-unmerged PRs touching `doctor.py` / `test_doctor.py` (INTEGRATION §5 command): none.
  Open PRs touching them: none.
- **Supersedes:** none. #1139 explicitly deferred doctor and did not decide against changing
  it.
- **Disposition hint:** likely-fix

Plan-review response: all findings from both reviews taken. The fail-closed rule now matches
the guard (`--get` non-zero = unset; set but `--path` fails = differing; test 5) and can be
built on `_git_raw`. R and W drop exactly one trailing `\n`, never `.strip()`. When R is set
but empty, the worktree finding is skipped and the existing empty-path hint reports the row.
The criterion is now a list of named red→green tests plus green guards, with the
dot-prefixed test (3) and the trailing-slash test (4) added. Correction to the suggested
dot-prefixed fixture: git 2.53 names `<tmp>/.topic`'s git dir `-topic`, so the test renames
it (verified). A reference value with an embedded newline is left out of the invariant as a
follow-up.

## STOP discipline

Draft only until Check sign-off. Pushing to a feature/draft branch and opening a
draft PR MAY happen during the cycle (useful for CI feedback). The PR MUST NOT be
marked ready before sign-off accepts.

## Iteration 1 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 1): rebuilding for the implementation-level findings — C5 Causal adequacy — Preserve Git’s literal path values — v11 names the linked git directory for both a trailing carriage return and a non-UTF-8 path value, while doctor reports `OK` in the first case and raises `UnicodeDecodeError` in the second (`template/src/pdca_harness/doctor.py:643`, `template/src/pdca_harness/doctor.py:724`, `template/.secret-guard/activate.sh:196`).. Deferred, not addressed here: 7 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Full previous attempt preserved in `iteration-v1/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 2 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 2): rebuilding for the implementation-level findings — C5 Causal adequacy — Preserve the exact common Git directory so the warning names the worktree that needs repair. With a trailing space in an activated bare repository's directory name, v11 named its divergent linked worktree, while Doctor reported `not active in this clone` because `.strip()` removed that space before enumeration (`template/src/pdca_harness/doctor.py:825`, `template/src/pdca_harness/doctor.py:752`, `template/.secret-guard/activate.sh:189`, `review-test-tmp/git-common-dir-isolated.log:8`).; `template/tests/test_doctor.py:1260-1278`: the bare-repository test covers only half of the brief's bare case. The brief's Cases list says "its own directory is never reported; its linked worktrees are compared (new test)". The test checks that `bare.git` is never named, but never adds a divergence in the `worktrees/wt` git directory to check that doctor flags it. A regression that skipped every directory when the main worktree is bare (for example, `dirs = []` covering the `entries` too) would still pass. Suggested fix: after the final OK assertion, add `includeIf "gitdir:<bare>/worktrees/wt"` with a different value and call `self._assert_names`, adjusted so it builds the path from `self.d`, which is already `bare`. This is P3 coverage; the current code is correct.. Deferred, not addressed here: 8 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Full previous attempt preserved in `iteration-v2/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).
