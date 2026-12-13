# Plan review — issue 1139 / template-secret-guard-v11

I tried to fault the root cause, the success criterion, the scope and the target. The core of the brief holds up against the target (`479b82f`, detached at `origin/release/0.60`):
- `diff template/.secret-guard/activate.sh .secret-guard/activate.sh` shows exactly #972's hunks. The marks are `v10` at template `:53` and `v11` at root `:61`, and the Git 2.36 refusal is at root `:71`.
- The `.pre-commit-config.yaml` diff is exactly the `(?i)` comment plus the `files:` line.
- `copier.yml:13-14` (`_subdirectory: template`, `_templates_suffix: .jinja`) confirms that both files render verbatim. Neither file contains `{{` or `{%`.
- `render-check.yml` has no paths filter (`:10-13`). Its only root-module steps are `:44,47,51`, so the new CI step really is needed.
- No `managed hook v10` string exists outside `template/.secret-guard/activate.sh:53`, so nothing else pins the old mark.
- `template/tests/test_doctor.py:994` `GUARD_SCRIPT` is as cited.
- The thread asks for the fix and the drift test, and the brief covers both.

What remains is below.

- NEEDS-HUMAN — **The Falsifiability argument rests on a gate script that does not exist in the target.** The brief says "`engine/scripts/run-verify.sh` classifies `template/.secret-guard/activate.sh` and `template/.pre-commit-config.yaml` as PROD (its `case` falls through to `*) PROD+=`)" and describes the red leg as `git apply -R --exclude=tests/*`. On `release/0.60` the only such file is `template/engine/scripts/run-verify.sh`. It is a 94-line SKELETON that has no `case`, `PROD` or `TESTS` and ends in `exit 1` (`template/engine/scripts/run-verify.sh:91-94`). The classifier the brief quotes must belong to the instance that runs the cycle, so it cannot be checked from the target. Someone should confirm against the gate that will actually run C4 that:
  - `template/**` and `.pre-commit-config.yaml` are not on its non-behavioural or config glob list. If either were, the gate would return a 77 UNVERIFIABLE result instead of red→green.
  - the red leg really keeps `tests/test_secret_guard_sync.py`.

  Otherwise the planner should reword the brief to cite the instance's gate path rather than a target path.

- NEEDS-HUMAN — **The success criterion is stricter than the thread, and that is a policy choice.** The issue's "Done when" says the template files must "match the root v11 guard (or differ only where the template must, with the reason stated)". It also says the test fails "when the template's guard **version or protected-name pattern** falls behind". The brief instead requires the whole `template/.pre-commit-config.yaml` to be byte-identical to the root `.pre-commit-config.yaml` (Success criterion (1), Invariant).
  - Today the two files differ only in the `files:` line, so the criterion is achievable and verifiable.
  - But from now on, any repo-only hook added to the root pre-commit config would either be pushed into every rendered instance or force a named exception in the test.

  A maintainer should approve byte-identity for the whole pre-commit file, rather than for the guard hook block only, as the intended invariant. The `activate.sh` byte-identity is uncontroversial.

- NEEDS-HUMAN — **After this fix, a known gap between the guard and doctor ships unrecorded.** After the sync, rendered instances run v11, which refuses activation on `includeIf` hooksPath divergence. `pdca doctor` still uses the v10 rule:
  - `_worktree_overrides` checks only `extensions.worktreeConfig` (`template/src/pdca_harness/doctor.py:718-721`, used at `:799`).
  - Its dry activation runs with `GIT_CONFIG_GLOBAL=/dev/null` in a fresh shared clone (`doctor.py:747-773`), so it cannot see a user-level `includeIf`.

  The brief correctly scopes this out, but only as "a possible follow-up issue". The planner should either file that follow-up before sign-off and cite its id under Scope, or state explicitly that this divergence is accepted. Otherwise the out-of-scope note is lost once the bundle closes.

Scope check: I tried to fault this and found no smuggled second change. The `render-check.yml` step is needed for the "cannot drift again" half of the thread's Done-when. No `Depends on`/`Stacks on` ids are declared and no `dependency-state.json` is present. The target (`release/0.60`, `Refs #1139`, merge forward) is consistent with the thread and the tree.
<!-- pdca:leaf-complete -->
