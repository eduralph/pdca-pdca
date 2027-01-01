# Advisory code review: correctness + reuse/simplification

**Result: no defect found that needs a human or another iteration.** One minor note is below.

- Note, no action needed: `template/src/pdca_harness/publisher_confine.py:932` (`_read_patterns`)
  strips one leading `./` and treats only `<name>` and `<name>/**` as matching at any depth. So an
  operator deny written `Read(././issue_1/**)` or `Read(issue_1/**/**)` is read as anchored at the
  instance root, and the leaf starts. `_EXCEPTION_RULE`
  (`template/src/pdca_harness/leaf_confine.py:1406`) does accept a repeated `./`. I did not verify
  how Claude Code matches these two spellings. The deny is still carried into the policy
  unchanged, so at worst the leaf starts and cannot read its bundle; it does not get extra access.

## The iteration 6 points, as checked

- `Read(<name>/**)` is treated as an any-depth match (`publisher_confine.py:932`). Undoing that
  makes the new cells fail, and so does undoing the `./` strip.
- `_own_settings` uses `_EXCEPTION_RULE` before the other-tools branch (`leaf_confine.py:1152`).
  Limiting it to Read rules makes the `Grep(!x)` cells fail.
- `docs/03-plan.md` item 9 now names `--permission-mode auto` as a way to open a domain.
- The two guards without a cell now have one. Replacing the `os.X_OK` check with a plain existence
  check, or applying the exception screen to the Do builder as well, each fails a cell.

## What this rests on

- I read the production code in the diff, most of the new test file, and the docs hunks.
- `tests.test_publisher_leaf_sandbox` on the patched target: 118 run, 1 skipped, rest pass.
- Ten single-line mutations in a scratch copy each failed at least one cell. They cover the five
  changes above plus the bundle grant, the two `block…OutsideWorkingDirectories` settings, the UTF-8
  check on read denies, and the `..`-after-a-pattern rule.
- I did not re-run the full driver suite; `check-gates.json` records T3 as passing.
- Not shown here: that Claude Code enforces the policy. The skipped cell is the live
  `RealClaudePublisher`. The brief already lists it, and one interactive publish, as owed at
  sign-off.

<!-- pdca:leaf-complete -->
