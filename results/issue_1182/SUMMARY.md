# Result — issue 1182 / doctor-warn-hookspath-newline

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: Secret guard v11 refuses to activate when the clone's effective
  `core.hooksPath` contains a newline. It reads the value with `git config --path`,
  drops exactly one trailing newline, then dies if a newline is left
  (`template/.secret-guard/activate.sh:152-155`, `:163-166` on `origin/main` bb9d9ec).
  That check runs before the empty, relative and worktree checks (`:167`, `:169`,
  `:188-208`).

  `pdca doctor` has no such check. `secret_guard_status`
  (`template/src/pdca_harness/doctor.py:816-915`) runs the worktree rule first
  (`:840`). It then reads the value with `_git_raw(...).strip()` (`:849-850`), which
  removes every leading and trailing newline. So doctor reports something other than
  the guard's reason, and in one case reports **OK** on a clone the guard refuses.
  Reproduced at Plan on an export of bb9d9ec with the `SecretGuard` fixture:
  - value = `<ext-hooks>` plus a trailing `\n`, written quoted in `.git/config`,
    with `<ext-hooks>` holding the guard hook. Doctor returns `('OK', '')`.
    Activation refuses: `core.hooksPath contains a newline, which this check cannot
    compare reliably; set a plain absolute path, then re-run.` Git itself looks for
    the hook under the newline-suffixed directory, so the guard does not run.
  - value = `<ext-hooks>\nx`. Doctor returns `WARN "not active in this clone"`,
    which is not the guard's reason.

  This is the same "doctor says less than the guard" gap that #1149 (PR #1179) closed
  for worktrees.
- Success criterion: Doctor's secret-guard row returns `WARN` with a hint giving
  the guard's reason. The hint says that `core.hooksPath` contains a newline, says to
  set a plain absolute path, and ends with the activation command (`GUARD_ACTIVATE`).
  This holds whenever the effective `core.hooksPath` at the clone is set and, read as
  activation reads it (`config --path` bytes minus exactly one trailing newline),
  still contains a newline. The hint takes precedence over the worktree-divergence,
  empty, relative/work-tree and not-active hints, because the guard checks the
  newline first.

  New `SecretGuard` cells in `template/tests/test_doctor.py` prove this for
  (a) a trailing newline (today `OK`), (b) a newline mid-value, (c) a value that is
  only a newline, and (d) a newline value together with a linked worktree that
  diverges. In each cell the same state must also make activation refuse with
  "contains a newline" (`self._activate(refused=True)`), which ties doctor to the
  guard. The hint does **not** echo the `core.hooksPath` value. This matches the
  guard's wording (`activate.sh:164-165`), keeps the row on one line, and makes the
  hint independent of #1181. Cells (a)-(d) assert that the hint holds no `\n` and does
  not contain `str(ext)`.

  A CR is not a newline to the guard, and doctor must not newline-warn on it. New cell
  (e) has two sub-cells. It sets the **reference** clone's `core.hooksPath` to
  `"<ext>\r"` (quoted, CR, no LF), then to `"<ext>\rx"` (a CR in the middle of the
  value). In each, it asserts that the hint does not contain "contains a newline". A
  text-mode read (`_git_raw`, `text=True`, `doctor.py:643`) turns `\r` into `\n`
  through universal newlines. This was probed at Plan: git prints `/abs/ext\r\n`, and
  the text read returns `'/abs/ext\n'`. So the mid-value CR would false-warn even
  after one trailing `\n` is stripped. So the newline check must read the
  value as bytes, as `_hooks_path_at` (`doctor.py:736-743`) does. Cell (e) is green
  before the fix too, by design: it is there to catch a wrong implementation, not to
  show the defect. Every existing `SecretGuard` test stays green, including the
  CR-ending worktree cell (`test_doctor.py:1247`).
- Repo + branch target: eduralph/pdca-harness @ main
- Scope (one logical fix) / out of scope: Make doctor's secret-guard row report the guard's newline refusal for a
  set `core.hooksPath` whose value (read as activation reads it) contains a newline,
  ahead of the row's other `core.hooksPath` and worktree findings. Read the value for
  this check as bytes, the way activation reads it (`_hooks_path_at`), not through the
  text-mode `_git_raw`. Add the test cells (a)-(e).
  / out of scope: changing `activate.sh` or the guard version; the guard's
  "set but cannot be read" refusal (`activate.sh:161`); the existing `.strip()`
  mismatch for whitespace-only values other than newline (e.g. a lone space, which
  doctor calls empty and the guard calls relative); escaping names in other hints
  (that is #1181); newline checks on per-worktree values beyond what
  `_worktree_divergence` already does.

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

Issue #1182 makes `pdca doctor` warn when the secret guard refuses a newline in the effective `core.hooksPath`.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines a falsifiable warning for the guard’s first hooks-path refusal, with clear precedence and carriage-return controls. `brief.md:32`, `template/.secret-guard/activate.sh:152` |
| C2 Reproduction (red pre-fix) | PASS | The base returned `OK` for the trailing newline and gave the wrong warning for the embedded newline, lone newline, and diverging-worktree cases. `template/tests/test_doctor.py:1516`, `gate-logs/C4-verify.log:16` |
| C3 Change | PASS | The change is confined to the agreed Doctor diagnostic and its tests. The warning supplies the activation command without exposing the configured path. `template/src/pdca_harness/doctor.py:845`, `template/tests/test_doctor.py:1504` |
| C4 Verification (red→green) | PASS | Stashing only production code gave four failures in 97 tests. Restoring it gave 97 passes, including both carriage-return controls. All five new tests also passed with installed pre-commit. `template/tests/test_doctor.py:1516`, `gate-logs/C4-verify.log:73` |
| C5 Causal adequacy | PASS | Doctor and activation recognize the same LF bytes before competing hooks-path warnings. The tests call production Doctor and run real activation against the same clone, including a genuinely diverging worktree. `template/src/pdca_harness/doctor.py:739`, `template/.secret-guard/activate.sh:163`, `template/tests/test_doctor.py:1535` |
| T1 Structure | PASS | The patch updates the shipped Doctor module and the existing discoverable test module. The working diff matched the supplied patch and passed `git diff --check`. `template/src/pdca_harness/doctor.py:971`, `template/tests/test_doctor.py:1516` |
| T2 Shape | PASS | Docs lint, the 76-page render, and its link audit passed independently and in both frozen docs logs. The relative-link and ADR scanners also passed locally. `gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10` |
| T3 Runtime | PASS | The frozen run passed the 61-test render and update suite and the 3,978-test driver suite with five skips. The local driver rerun had one baseline-reproducible host failure in the installed-bwrap test. `gate-logs/T3-suite.log:93`, `gate-logs/T3-suite.log:3878`, `template/tests/test_leaf_sandbox_install.py:1295` |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check. The gate deferred the audit to its required publish rerun. `gate-logs/T4-contribution.log:10` |
| T5 Judgment | PASS | The change addresses one refusal within the agreed scope. The path-based prior-art check found the merged worktree diagnostic and zero matches among 14 closed-unmerged PRs. `template/src/pdca_harness/doctor.py:845`, `brief.md:155` |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the one-line warning gives operators enough information to choose a plain absolute hooks path and rerun activation. `template/src/pdca_harness/doctor.py:845` |

The frozen C5 scanner covers new test files and reported zero in this patch. I checked the appended tests through their production entry point and the real activation script. `gate-logs/C5-prod-path.log:10`, `template/tests/test_doctor.py:1026`, `template/tests/test_doctor.py:1042`

The disposable checkout has no prior release tag, so update compatibility relies on the frozen log, which shows the update tests running successfully. The optional local sandbox test failed with and without the production patch because the host exposed the installed `bwrap` and its directory under UID 65534. The trust check requires UID 0. `gate-logs/T3-suite.log:77`, `template/tests/test_leaf_sandbox_install.py:1295`, `template/src/pdca_harness/leaves.py:692`

The upstream path histories corroborate the brief’s worktree precedent on both changed files. I checked current and previous filenames in all 14 closed-unmerged PRs and found neither file. [Doctor history](https://github.com/eduralph/pdca-harness/commits/main/template/src/pdca_harness/doctor.py), [Doctor test history](https://github.com/eduralph/pdca-harness/commits/main/template/tests/test_doctor.py), [Closed-unmerged PRs](https://github.com/eduralph/pdca-harness/pulls?q=is%3Apr+is%3Aclosed+is%3Aunmerged)

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review: issue 1182 (doctor-warn-hookspath-newline)

Two lenses: correctness bugs the patch introduces, and reuse, simplification and efficiency. Every citation points at the patched target tree (`$PDCA_TARGET`).

**Verdict: no blocking or NEEDS-HUMAN findings. The diff is clean on both lenses.**

## Correctness

- `template/src/pdca_harness/doctor.py:845`: the new check reuses `_hooks_path_at` (`doctor.py:739-746`). That function reads the value the way activation's `get_hooks_path` does (`template/.secret-guard/activate.sh:152-155`): `config --get` decides whether the value is set, `config --path` supplies the bytes, and exactly one trailing `\n` is dropped. The newline test is a byte test, so a CR never trips it. This matches the guard's `case … *"$nl"*` at `activate.sh:163-166`. The check sits after the no-guard and unreadable-default-branch returns (`doctor.py:819-836`) and before `_worktree_divergence` and the `.strip()` read. That order is the guard's order (newline before empty, relative and worktree). Correct.
- `doctor.py:845`: when the value is unset (`None`) or cannot be read (`b""`), `or b""` turns both into no finding. This keeps today's behaviour for the out-of-scope `activate.sh:161` "cannot be read" refusal, so the brief's fail-closed rule ("any state not listed keeps today's status and hint") holds. No new path fails open.
- `doctor.py:846-847`: the hint echoes no value and fits on one line. It ends with `again`, so it ends with `GUARD_ACTIVATE`. It does say "the guard cannot compare" where the guard says "this check cannot compare", which is fine because the test only pins the "contains a newline" and "set a plain absolute path" substrings.
- `doctor.py:628-631`: the design note now names both exceptions (newline and worktree), as the brief's Supersedes line requires.
- `template/tests/test_doctor.py:1497-1502`: `_set_hooks_path_raw` runs `--unset-all` and then appends a quoted `[core]` value byte for byte. Every caller runs it after `_activate()` and `_ext_hooks()`, so the value is set and `--unset-all` cannot fail. The quoted `\\n` reaches Git as an escape, which is how the brief's repro writes it.
- `test_doctor.py:1504-1514`: `_assert_newline` pairs the doctor `WARN` with `_activate(refused=True)` for the same state, mirroring the `_assert_names` peer. It also checks that the hint holds no `\n` and no `str(ext)`. Cells (a)-(d) at `:1516-1543` can fail: the C4 log (`gate-logs/C4-verify.log`) shows 4 failures without the production hunk (`'OK' != 'WARN'` for (a)) and a pass with it. Cell (d) first asserts that `_worktree_divergence` is really non-empty, so the precedence it proves is real and not vacuous.
- `test_doctor.py:1545-1552`: by design, cell (e) is green before the fix (brief). Its `\rx` sub-cell is the one that catches a text-mode `_git_raw` implementation. This is an observation, not a defect: (e) checks only doctor's side and never asks activation whether it refuses a CR value. That is all the brief's criterion asks for, so no action is needed.

## Reuse, simplification, efficiency

- `doctor.py:845` together with `_worktree_divergence` (`doctor.py:758`): `_hooks_path_at(repo)` now runs twice per row, which costs two extra `git config` subprocesses. Handing the value to `_worktree_divergence` would save them, but that changes its signature and contract for a doctor row that is not a hot path. This is a P3 at most, and not worth a round.
- The patch reuses the existing byte-exact reader (`_hooks_path_at`) and adds no parallel helper. That is the right reuse choice.

## Rubric conformance

- Deterministic driver, STOP discipline, template/rendered sync: not touched. The change is all under `template/`, with no new config key.
- Tests CI does not run: T3 (`gate-logs/T3-suite.log`) ran the root and driver suites, which were OK. C4 ran `tests.test_doctor`.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] Validation — fitness-to-purpose — Decide whether the one-line warning gives operators enough information to choose a plain absolute hooks path and rerun activation. `template/src/pdca_harness/doctor.py:845`
- [x] **The success criterion does not test the CR rule for the value Do will change.** The brief says "A CR is not a newline to the guard, and doctor must not newline-warn on it." The only cell that enforces this is `test_a_carriage_return_ending_the_worktree_value_warns` (`test_doctor.py:1247-1254`). That cell puts the CR in the **linked worktree's** included value. The reference value stays the plain `ext` (`:1250`), and the reference value is what the new check reads. `_git_raw` runs with `text=True` (`doctor.py:643`), so Python's universal-newline handling turns a lone `\r` into `\n`. If Do writes the check as `"\n" in _git_raw(repo, "config", "--path", ...)`, which is the same read as the existing `:850`, a reference value ending in CR becomes a false newline WARN. All four new cells and every existing cell would still pass. **Fix:** add cell (e). Set the reference `core.hooksPath` to `"<ext>\r"` (quoted, no LF) and assert that the hint does not contain "contains a newline". Alternatively, require the check to read the value through `_hooks_path_at` (bytes) and say so in the criterion. Today it is only a "peer call site to mirror" under Citations.
- [x] **The "Invariant to restore" claims more than the Scope delivers, so Check will judge the patch against a promise the brief itself drops.** The invariant says: "Doctor never reports the secret guard OK, or with a different reason, on a clone where the reference activation script refuses activation because of how it reads the clone's effective `core.hooksPath`. Doctor reads that value exactly as activation reads it and applies the guard's refusals in the guard's order." Scope then excludes two cases that break that sentence after the patch lands:
- [x] **The criterion does not say whether the hint may echo the value, and that decides whether the #1181 ordering note applies.** The Ordering note says: "If 1181 lands first, any value the new hint shows must go through `_printable_path`." The value is newline-bearing by definition. Echoing it raw puts a line break inside the doctor row. The guard's own wording (`activate.sh:164-165`) names no value. **Fix:** add "the hint does not include the `core.hooksPath` value" to the success criterion, and assert it in cells (a) to (c), e.g. `assertNotIn(str(ext), hint)`. That makes the hint deterministic, keeps the row on one line, and makes it independent of whether #1181 has landed. No `dependency-state.json` was supplied, so I could not check #1181's state. The brief declares #1181 only as `Conflicts with`, which needs no resolution.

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
- Plan advisory: 3 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- Follow-up (P2, design): doctor's empty/relative/hook-location checks still use the lossy `_git_raw(...).strip()` read (`doctor.py:850-860`); repro a suspected false-OK for a trailing space/CR value (`/abs/ext `) before filing.
- Follow-up (P2, design): doctor hand-mirrors guard core.hooksPath rules (newline + worktree, `doctor.py:628-631`); consider an `activate.sh` check-only mode doctor runs on the real clone, or a doctor↔guard parity test.
- Follow-up (P3, design): guard's "set but cannot be read" refusal (`activate.sh:161`) not mirrored by doctor; `or b""` folds unreadable into unset (`doctor.py:845`).
- Follow-up (P3, design): #1181 overlaps the same secret-guard row; whichever lands second rebases (text conflict only, new hint echoes no value).
- Follow-up (P3, impl): `_hooks_path_at` now runs twice per row (newline check + `_worktree_divergence`); pass the value through to save two `git config` calls.
- Follow-up (P3, impl): newline hint says "the guard cannot compare" vs guard's "this check cannot compare"; tests pin substrings only, so guard wording drift goes undetected.
- Follow-up (P3, impl): CR cell (e) asserts only doctor's side; add `_activate()` to confirm the guard accepts the CR value too (`test_doctor.py:1545-1552`).
- Follow-up (P3, impl): newline hint gives no concrete command for "set a plain absolute path" (e.g. `git config core.hooksPath /abs/dir`), unlike sibling hints.
