# Advisory code review: correctness and simplification

One finding, for the builder.

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/leaf_confine.py:1158`: an operator's own exception written `Read(./!x)` is copied into the publisher's policy instead of being left out.
  - **Cause:** `_own_settings` detects an exception with `path.lstrip().startswith("!")`. The patch's other detector, `_EXCEPTION_RULE` (`leaf_confine.py:1402`), also counts a `!` after `./`. It refuses the leaf for that spelling in the tracked settings and in `--disallowedTools`.
  - **Effect:** the rule lands in the same `permissions.deny` list as the harness's own denies and those from the operator's other file. By the patch's own reasoning it could take paths out of them there. Nothing is printed, although `docs/03-plan.md:635` says an exception is left out and named on stderr. Whether Claude Code honours the exception was not tested.
  - **Evidence:** in a scratch copy, I changed `Read(!sample.env)` to `Read(./!sample.env)` in `template/tests/test_publisher_leaf_sandbox.py:554`. That cell then failed, with `"Read(./!sample.env)"` in the policy handed to the leaf.
  - **Same class:** `Grep(!x)` and `Glob(./!x)` are carried as written by the `tools.append(rule)` branch (`leaf_confine.py:1152`), before any exception check. `_EXCEPTION_RULE` refuses both in the tracked file.
  - **Fix:** test each operator deny rule of a reading tool with `_EXCEPTION_RULE` before that branch, so there is one definition of an exception. Add cells for the `./!` spelling and for a `Grep` rule, in both settings files.

## Checked, no finding

- **Git directory discovery** (`leaf_confine.py:867`, `:897`): compared with `git rev-parse --absolute-git-dir` on 15 nested layouts, including a linked `HEAD`, a linked `.git`, missing `objects`, reftable and a dangling link. Every directory git chose was in the list, allowing for links and `..` in the spelling.
- **Tests:** `tests.test_publisher_leaf_sandbox` and `tests.test_publisher_confine_boundary` pass on the patched tree (123 run, 1 skipped). The skip is the live Claude Code class, so enforcement by the real CLI is still unproven, as the brief says.
- **Reuse and efficiency:** the builder's argv screen and settings reader were moved and shared, not copied. Apart from the two exception detectors above, I found no cleanup worth a round.

<!-- pdca:leaf-complete -->
