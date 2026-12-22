# Plan advisory — plan-reviewer — issue 898 / stop-guard-gh-allow-list

Checked against `$PDCA_TARGET` at `b0251be` ("pdca-integrate: issue_957", parent `46497ee`).
Several things hold. The defect matches the code: `BLOCKED` is at `builder_guard.py:47-51`,
`_GH_PR`/`_SUBSTITUTION` at `:57-58`, `block_reason` at `:105-114`, `_command` at `:206` and
`main` at `:229`. The shim's flattened `"gh $*"` is at `guard.py:35`. An unknown `--argv`
falls to `json.load(stdin)`, which fails, so `""` is returned and the exit is 0
(`:213-218`, `:235-236`). The scope matches the thread: owner comments 6823011115 and
6878957120 narrow #898 to the `gh` allow-list and close it on that alone. The dependency
resolves (`dependency-state.json`: 957 exists, COMPLETE), and the target line is the folded
#957 result the brief names. The cell counts add up: 13+14+5+10+5 = 47 must-block, 26
must-allow. Every doc line the Scope cites matches. I attempted to fault the root cause,
the criterion and the target and could not. The findings below are gaps where the brief
does not say what the frozen tests and the docs already require.

- NEEDS-HUMAN — **The criterion pins `STOP discipline`, but the repo pins the longer
  prefix `Blocked by the builder STOP discipline`.** The brief only says "A blocked call's
  stderr contains `STOP discipline`". These places require more:
  - `template/tests/test_builder_sandbox_claude.py:109`: `GUARD_BLOCK = "Blocked by the builder STOP discipline"`, asserted at `:2617` for `gh pr ready 1`. This is a live cell, so C4 skips it offline.
  - `docs/04-do.md:1280` (the live cell probes `gh pr ready --help` and `gh pr merge --help`) and `docs/04-do.md:1332` (they must show `` `Blocked by the builder STOP discipline` ``).
  - `docs/publishing/tools/test_docs_permission_mode.py:53` pins that doc sentence word for word, so Do cannot reword it.

  Under the new rules `gh pr ready --help` could be blocked with a new allow-list message.
  If that message does not start with the old prefix, the doc and the live cell become
  false, and no offline gate notices. Fix: make the criterion say every block message
  begins `Blocked by the builder STOP discipline`, or add these three files to Scope.

- NEEDS-HUMAN — **The frozen `test_guard_parser.py` pins exact old messages, but the
  criterion does not.** The brief says "Nothing else in that file changes" apart from rows
  `:85`, `:87` and `:91`. The other `UNCHANGED` rows (`test_guard_parser.py:78-93`) pin full
  stderr byte for byte, in both modes (`:250`, `:263`):
  - main's `_BLOCK_MSG` ("the Do beat must not mark a PR ready or merge it…") for `gh pr merge 5`, `gh pr ready 5`, `gh pr review 5 --approve`, `timeout 30 gh pr merge 123`, `git push origin feat && gh pr ready 123` and `bash -c 'cd x && gh pr merge 5'`.
  - main's `_SUBST_MSG` ("`gh pr` with command substitution cannot be statically verified — write the gh arguments literally") for `gh pr view $(echo 5)`.

  So the new hook must still print two legacy messages word for word, for exactly these
  spellings, next to the new allow-list, expansion and `--body-file` messages. v8 may
  already do this, but Do "reads ONLY this file", and the Success criterion and Citations
  never say it. The `_SUBST_MSG` text "write the gh arguments literally" also contradicts
  the new rule that a quoted `$(…)` is allowed in a `--body` value. Fix: say in the brief
  which block gets which message, or approve changing those rows too.

- NEEDS-HUMAN — **Two passages that describe what the guard blocks are missing from
  Scope.** Scope says "Update every passage that says what the guard blocks" and then
  gives a closed list. Two passages describe the old three-pattern design in detail and
  are not on it:
  - `template/PCDA/quality-cycle/03-cycle-automation.md:145`: "blocks `gh pr ready`, `gh pr merge`, and `gh pr review --approve` … while allowing `gh pr create --draft` and `git push`. The guard splits compound commands on shell operators and strips wrappers (`timeout`, `nice`, …)".
  - `template/PCDA/quality-cycle/06-quality-cycle-guidelines.md:168`: the same text, "splitting compound commands and stripping wrappers".

  Both will be wrong after this patch: the guard becomes a bashwalker allow-list.
  `docs/04-do.md:1280` (the guard "blocks them as it would the real commands") may also
  need a look. I could not see whether v8 edited these, because `iteration-v8/` is not
  among my inputs. Fix: add them to the Scope list, or say why they stay.

- NEEDS-HUMAN — **`--argv` with no parser in reach is not specified, so a reviewer cannot
  test it.** The criterion says "Text modes read the line through bashwalker, and #957's
  missing-parser behaviour stays as it is", and calls `--argv` the mode with "no shell
  reading". It does not say what `--argv` does when the launching Python lacks bashwalker:
  - judge without the parser;
  - re-run, where `_rerun` (`builder_guard.py:169-203`) today sends only `{"tool_input":{"command":…}}` JSON and would lose the split words;
  - or fall to `_no_parser`, which blocks every `gh` call, reads included, because the text names `gh` (`:131-139`).

  The shim runs the hook with the driver's `sys.executable` (`guard.py:63`), so this case
  is reachable. Fix: state the verdict and add one `ARGV` cell for it, or mark it out of
  scope.
<!-- pdca:leaf-complete -->
