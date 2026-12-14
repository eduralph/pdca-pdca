# Brief — issue 1182 / doctor-warn-hookspath-newline

> The Plan artifact (docs 02 §PLAN). Human-authored. Do reads ONLY this file.
> The field labels below are parsed by the driver — keep the `- **Label:** value`
> shape. The success criterion is the load-bearing field: it is the sentence
> Check tests "did this work" against.

- **Slug:** doctor-warn-hookspath-newline
- **Defect:** Secret guard v11 refuses to activate when the clone's effective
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
- **Success criterion:** Doctor's secret-guard row returns `WARN` with a hint giving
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
- **Falsifiability:** RED is reproducible offline on the C4 gate. `run-verify.sh` runs
  `tests.test_doctor` from `template/` (`PYTHONPATH=src`), reverts only the production
  hunks and keeps the new cells. The fixture runs the real `activate.sh`, so the
  "activation refuses" half is checked against the guard itself. Probed at Plan on an
  export of bb9d9ec: cell (a) returns `('OK', '')` before the fix and cell (b) returns
  "not active", so asserting `WARN` plus "contains a newline" goes red on both. No
  special topology is needed. Git accepts a quoted `\n` in a config value.
- **Invariant to restore:** Doctor never reports the secret guard OK, or with a
  different reason, on a clone where the reference activation script refuses
  activation **because the clone's effective `core.hooksPath` contains a newline**.
  For this refusal, doctor reads the value exactly as activation reads it (`config
  --path` bytes minus exactly one trailing newline). It also gives the refusal the
  guard's precedence over the worktree, empty, relative/work-tree and not-active
  findings.

  This patch leaves three known gaps, which the invariant does not claim:
  - **The `.strip()` text read at `doctor.py:850`.** The empty, relative and
    hook-location checks at `:850-860` keep it. For example, a lone-space value is
    "set but empty" to doctor and "relative" to the guard (`activate.sh:169-172`).
  - **The guard's "set but cannot be read" refusal** (`activate.sh:161`).
  - **A non-UTF-8 value, which crashes `_git_raw` at `:849`** (see #1181's brief).

  Each of these is a separate issue for the human to file if wanted.
  Source: the design note at `doctor.py:622-629` ("Doctor does not
  re-implement the guard's rules … The one exception is activation's worktree
  core.hooksPath rule"), which this brief extends with activation's newline rule
  (`activate.sh:163-166`). Also #1149's stated invariant (doctor applies the guard's
  rule, byte for byte, via `_hooks_path_at`, `doctor.py:736-743`). Self-test: this is
  a property of the value as read at every git directory doctor inspects, not of one
  module guard.
- **Repo + branch target:** eduralph/pdca-harness @ main
- **Conflicts with:** 1181
- **Ordering note:** Both 1182 and 1181 edit `secret_guard_status` in
  `template/src/pdca_harness/doctor.py`, including the `core.hooksPath` block at
  `:849-859`, and append to `SecretGuard` in `template/tests/test_doctor.py`. They
  run in different waves, in either order, because neither needs the other's change.
  The new hint echoes no value (criterion), so it needs no `_printable_path`, whichever
  lands first. Not oversized: one function plus tests.
- **Surfaces:** data
- **Difficulty:** low — one function (`secret_guard_status`) in one file, plus test
  cells. The return contract is unchanged.
- **Scope:** Make doctor's secret-guard row report the guard's newline refusal for a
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
- **Cases:**
  - `core.hooksPath` unset: unchanged (no newline finding).
  - Set, plain absolute, no newline: unchanged.
  - Set, one trailing newline in the value (e.g. `"<ext>\n"` in config): WARN with the
    newline reason. Criterion leg (a). Today this returns OK.
  - Set, newline inside the value (`"<ext>\nx"`): WARN with the newline reason.
    Leg (b).
  - Set, value is only `"\n"`: WARN with the newline reason, not "set but empty".
    Leg (c). The guard reads one newline after its strip, so it refuses with the
    newline reason.
  - Newline value plus a linked worktree whose value differs: WARN with the newline
    reason, not the worktree list. Leg (d), because the guard checks the newline first.
  - Value ending in CR (`\r`), or with a CR mid-value, and no LF: no newline finding.
    This is new cell (e) for the reference value. The existing #1149 cell
    `test_a_carriage_return_ending_the_worktree_value_warns`, for the worktree's value,
    stays green.
  - Set but unreadable by `config --path` (e.g. `~nosuchuser/h`): out of scope, so
    today's behaviour is kept.
  - Repo with no guard / unreadable default branch: unchanged, because those returns
    precede this check (`:819-835`).
  - Fail-closed rule: any state not listed keeps today's status and hint exactly. The
    newline finding fires only when the value is set and contains a newline as read
    the guard's way.
- **Repro instruction:** On `origin/main` (bb9d9ec), in `SecretGuard`
  (`template/tests/test_doctor.py:997`): `_activate()`, then `ext = _ext_hooks()`
  (`:1199`; `_status()` is now `('OK', '')`). Rewrite `.git/config`'s line
  `hooksPath = <ext>` to `hooksPath = "<ext>\n"` (a literal backslash-n inside the
  quotes). `_status()` still returns `('OK', '')`, while `_activate(refused=True)`
  prints "core.hooksPath contains a newline". Run from `template/`:
  `PYTHONPATH=src python3 -m unittest tests.test_doctor`.
- **External dependencies:** none
- **Test file:** template/tests/test_doctor.py (append cells to the existing
  `SecretGuard` class. The C4 gate reverts production hunks and keeps the test, so an
  appended cell earns its red.)
- **Citations expected:** Do must cite path:line on `origin/main` for every change.
  Peer call site to mirror: `_hooks_path_at` (`doctor.py:736-743`), which already
  reads the effective value "as activation's `get_hooks_path` reads it" (bytes, exactly
  one trailing newline removed) and is what #1149's worktree rule uses. The guard's
  wording is at `activate.sh:163-166`. Peer test: `_assert_names` (`test_doctor.py:1177`)
  pairs a doctor WARN with `_activate(refused=True)` for the same state.
- **Prior-art check (triage cycles):** by path, on `origin/main` after fetch.
  `git log -- template/src/pdca_harness/doctor.py`: 998a44b (#1149, added
  `_hooks_path_at` and the worktree rule, no newline check), 2024ac5 (#959, the row).
  Open PRs touching `doctor.py` / `test_doctor.py` / `activate.sh`: none.
  Closed-unmerged PRs touching `doctor.py` / `test_doctor.py`: none.
  `gh search issues hooksPath`: #1149 (closed, parent), #1181 (open, sibling), #971 /
  #1139 (guard v11 shipping, closed).
- **Supersedes:** none. The design note at `doctor.py:628-629` names the worktree rule
  as "the one exception" to not re-implementing guard rules. This change adds a second
  one, so that comment must be updated in the same patch to name both.
- **Disposition hint:** likely-fix

## STOP discipline

Draft only until Check sign-off. Pushing to a feature/draft branch and opening a
draft PR MAY happen during the cycle (useful for CI feedback). The PR MUST NOT be
marked ready before sign-off accepts.

Plan-review response: (1) Cell (e) is added. A reference `core.hooksPath` of
`"<ext>\r"`, and of `"<ext>\rx"` mid-value, must not newline-warn. The mid-value
sub-cell is needed because a Plan probe showed git prints `…\r\n`, which the text read
collapses to `…\n`; so a trailing-CR cell alone would pass a text-mode implementation
that strips one `\n`. The scope now requires the check to read bytes, via
`_hooks_path_at`. (2) The invariant is narrowed to the newline refusal. The `.strip()`
read of `:850-860`, the unreadable-value refusal (`activate.sh:161`) and the non-UTF-8
crash at `:849` are named as known gaps. (3) The criterion now says the hint echoes no
value, and asserts in (a)-(d) that it holds no `\n` and no `str(ext)`. The #1181
ordering caveat is therefore moot and has been removed. #1181 is confirmed OPEN.
