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
