# Plan advisory — plan-reviewer (issue 1182 / doctor-warn-hookspath-newline)

I tried to fault the root cause, the criterion, the scope and the target, and checked them against bb9d9ec at `$PDCA_TARGET`. The root cause holds up. Every `path:line` I checked is correct:
- the guard's newline refusal is at `activate.sh:163-166`, before the empty (`:167`), relative (`:169`) and worktree (`:188-208`) checks.
- doctor runs `_worktree_divergence` first (`doctor.py:840`) and then reads the value with `_git_raw(...).strip()` (`:849-850`).
- `_hooks_path_at` is at `:736-743`.
- `SecretGuard` is at `test_doctor.py:997`, `_assert_names` at `:1177`, `_ext_hooks` at `:1199`, and the CR cell at `:1247`.
- `998a44b` (#1149) is the latest commit to touch `doctor.py`.

The brief matches the issue's "Done when". It has no `Depends on`, and it describes #1181 correctly as a conflict, not a prerequisite. Three findings are left. Each can be fixed by revising the brief:

- NEEDS-HUMAN — **The success criterion does not test the CR rule for the value Do will change.** The brief says "A CR is not a newline to the guard, and doctor must not newline-warn on it." The only cell that enforces this is `test_a_carriage_return_ending_the_worktree_value_warns` (`test_doctor.py:1247-1254`). That cell puts the CR in the **linked worktree's** included value. The reference value stays the plain `ext` (`:1250`), and the reference value is what the new check reads. `_git_raw` runs with `text=True` (`doctor.py:643`), so Python's universal-newline handling turns a lone `\r` into `\n`. If Do writes the check as `"\n" in _git_raw(repo, "config", "--path", ...)`, which is the same read as the existing `:850`, a reference value ending in CR becomes a false newline WARN. All four new cells and every existing cell would still pass. **Fix:** add cell (e). Set the reference `core.hooksPath` to `"<ext>\r"` (quoted, no LF) and assert that the hint does not contain "contains a newline". Alternatively, require the check to read the value through `_hooks_path_at` (bytes) and say so in the criterion. Today it is only a "peer call site to mirror" under Citations.

- NEEDS-HUMAN — **The "Invariant to restore" claims more than the Scope delivers, so Check will judge the patch against a promise the brief itself drops.** The invariant says: "Doctor never reports the secret guard OK, or with a different reason, on a clone where the reference activation script refuses activation because of how it reads the clone's effective `core.hooksPath`. Doctor reads that value exactly as activation reads it and applies the guard's refusals in the guard's order." Scope then excludes two cases that break that sentence after the patch lands:
  - The `.strip()` mismatch for whitespace. A lone-space value gives doctor's "set but empty" (`doctor.py:852-854`) while the guard says "relative" (`activate.sh:169-172`).
  - The unreadable-value refusal (`activate.sh:161`).

  The text-mode `.strip()` read also keeps "reads that value exactly as activation reads it" false for the empty, relative and hook-location checks at `:850-860`. **Fix:** narrow the invariant to "for the newline refusal" and name these as known gaps, or bring them into scope. If neither is done, a strict Check either fails a correct patch or has to ignore the invariant.

- NEEDS-HUMAN — **The criterion does not say whether the hint may echo the value, and that decides whether the #1181 ordering note applies.** The Ordering note says: "If 1181 lands first, any value the new hint shows must go through `_printable_path`." The value is newline-bearing by definition. Echoing it raw puts a line break inside the doctor row. The guard's own wording (`activate.sh:164-165`) names no value. **Fix:** add "the hint does not include the `core.hooksPath` value" to the success criterion, and assert it in cells (a) to (c), e.g. `assertNotIn(str(ext), hint)`. That makes the hint deterministic, keeps the row on one line, and makes it independent of whether #1181 has landed. No `dependency-state.json` was supplied, so I could not check #1181's state. The brief declares #1181 only as `Conflicts with`, which needs no resolution.

<!-- pdca:leaf-complete -->
