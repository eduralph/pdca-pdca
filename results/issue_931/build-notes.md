# Build notes — issue 931, round 6 (publisher spawn drops forge/git credentials)

**Base.** Same as round 5: the lane worktree sits at `f4df6fb`, the stack base
`pdca-integration/main-r940f92e39f76` (bundle files `stack-base` / `stack-base-tip`). The
brief's `43b112c` is an ancestor of it. Line numbers below are on `f4df6fb` + this patch.

**What this round is.** Round 5's patch (`iteration-v5/patch.diff`, applied cleanly to
`f4df6fb`) plus the one fix the round-5 sign-off asked for and one new test method. Nothing
else changed: the hunks touch the base at exactly the same places as round 5 (same old-side
hunk ranges, same removed lines; checked by comparing the two patches' `@@` headers and `-`
lines). So round 5's check that the patch also applies to `43b112c` still holds, and I did
not repeat it (that check needs a scratch git index, which round 5 had to leave behind).

## The sign-off item: an oversized git version crashed `run_publish`

**The bug.** `_publisher_git_refusal` compares `(int(line[1]), int(line[2]))`
(`template/src/pdca_harness/leaves.py:5509`). The pattern it reads them from,
`_GIT_VERSION_LINE`, let each number be any length (`[0-9]+`). Python's `int()` refuses a
string of more than 4,300 digits by default (the gate host's Python 3.14.4 reports
`default_max_str_digits=4300`) and raises `ValueError`. Nothing caught it, so `run_publish`
(`:5556`) raised before it could print the refusal and the "write the two texts yourself and
publish again" line (`:5557-5561`).

**Reproduced first, through the real `run_publish`.** With round 5's code and the new test,
the runner's green leg showed the reviewer's exact failure:
`ValueError: Exceeds the limit (4300 digits) for integer string conversion: value has 4301
digits`, raised at the `int(line[1])` line and reached from `run_publish`'s
`refusal = _publisher_git_refusal(...)` line.

**The fix** (`leaves.py:5362-5373`). Each of the three version numbers in
`_GIT_VERSION_LINE` is now one to nine ASCII digits: `[0-9]{1,9}` in place of `[0-9]+`. The
comment above it says why. A longer number no longer matches the pattern, so the version
takes the path every other unreadable version already takes: the `elif not line:` branch
(`:5516-5517`), "reports '<the first 80 characters>...', which is not a version git prints",
then the same refusal text (`:5520-5523`) and the same stderr line and early return in
`run_publish` (`:5557-5561`). `int()` now only ever sees nine digits or fewer, so it cannot
raise, whatever limit the interpreter is set to.

What the driver now prints for the 4,301-digit case (from a direct call to
`_publisher_git_refusal` during the build, temp path shortened):

```
<tmp>/major/git reports 'git version 9999999999999999999999999999999999999999999999999999999999999999999...', which is not a version git prints. A git before 2.32 ignores GIT_CONFIG_GLOBAL and GIT_CONFIG_SYSTEM, so the leaf's git would still read your ~/.gitconfig and reach the credential helper it names, and a version that can't be read counts as older
```

`run_publish` wraps that in its usual line: "leaves: the publisher leaf is not started: … .
Upgrade git, or write …/commit-msg.txt and …/pr-description.md yourself and publish again."
A real `git version 2.53.0` still returns no refusal.

**The test** (`template/tests/test_leaf_workspace_admission.py:1241-1259`, new method
`test_publisher_is_not_started_on_a_version_number_too_long_to_read` in the
`PublisherLeafEnvironment` class, which never replaces `_invoke`). Four rows, each for a
claude and a codex publisher, each through the real `leaves.run_publish` (`_real_publish`,
`:916-928`):

| row | `git --version` prints | round 5 | now |
|---|---|---|---|
| major | `git version <4,301 nines>.53.0` | `ValueError` | refused |
| minor | `git version 2.<4,301 nines>.0` | `ValueError` | refused |
| patch | `git version 2.53.<4,301 nines>` | leaf started | refused |
| ten-digit major | `git version 1000000000.0.0` | leaf started | refused |

Each row asserts with the existing `_assert_not_started` (`:1199-1208`): the leaf recorded
no environment (it was not started), and the driver printed exactly one "not started" line
that names the git, `2.32`, `commit-msg.txt` and `pr-description.md`. It is a new method
rather than four more rows in `test_publisher_is_not_started_on_a_git_older_than_2_32`
(`:1210`) because that table labels its subtests with the whole version string, and a
failure would print 4,300 digits per subtest. Here the labels are `number=major` etc.

## What I chose, and what I ruled out

- **Ruled out: catch the `ValueError` around the two `int()` calls.** Sketch, about 5 lines
  in place of the 2-line `if` at `:5508-5509`:

  ```python
  try:
      version = (int(line[1]), int(line[2])) if line else None
  except ValueError:
      version = None
  if ran.returncode == 0 and version and version >= _PUBLISHER_MIN_GIT:
  ```

  plus `elif not line:` at `:5516` would have to test `version` instead. It stops the crash
  on a default interpreter, but the answer then depends on the interpreter's digit limit:
  with `PYTHONINTMAXSTRDIGITS=0`, `-X int_max_str_digits=0` or
  `sys.set_int_max_str_digits(0)`, the same 4,301-digit major converts, compares as newer
  than 2.32, and the leaf starts. The same git would be refused on one host and accepted on
  another. Sign-off asked for an oversized version to count as unreadable, and the bound in
  the pattern does that the same way everywhere, with a smaller diff (the pattern line, split
  in two for width, and the comment).
- **Ruled out: compare the digit strings without `int()`** (by length, then text). It never
  crashes, but it reads the 4,301-digit major as newer than 2.32 and starts the leaf.
  Sign-off asked for the opposite: an oversized version can't be read, so it is refused.
- **Ruled out: bound only the major and minor** (the two numbers that go through `int()`).
  That stops the crash, but a 4,301-digit patch number would still count as readable while
  the same number as the major does not. "An oversized version can't be read" is one rule
  for the whole version, and one bound on all three numbers is the simplest way to state it
  in the comment and test it.
- **Why nine digits.** No git release has printed a number longer than two digits, so nine
  is far beyond any real one. And `int()` can never refuse nine digits: the lowest limit
  Python lets anyone set is 640 digits (`sys.int_info.str_digits_check_threshold`), and the
  only lower setting, 0, means no limit at all. The test's ten-digit row is the one that pins
  this: `int()` converts ten digits under any setting, so the refusal there can only come
  from the bound, not from Python's limit.
- **Behaviour change beyond the crash, stated.** Two versions round 5 accepted are now
  refused: any number of ten digits or more that `int()` can convert (the ten-digit row),
  and an oversized patch number (the patch row). No real git prints either. Real versions
  are unaffected: the existing rows for `2.32.0`, `2.39.5 (Apple Git-154)`,
  `2.47.1.windows.1` and `2.53.0.rc1.12.gabcdef0` still start the leaf (`:1224-1228`), and
  so does the host's real git 2.53.0 in every other cell.
- **Docs 03 unchanged.** Its sentence "A `git --version` that fails, or prints anything but
  git's own one line (…), counts as too old" (`docs/03-plan.md:541-543`) already covers a
  ten-digit number: no git prints one. Sign-off said to keep everything else as is.
- **Not touched, per sign-off ("keep everything else as is", no scope growth):** the CI
  tokens, the checkout-local credential helper, `safe.directory`, and the round-5 advisory
  code-review notes (cell (i)'s `chmod` under root, the drop-list snapshot, cmd.exe's
  current-directory lookup, a test tying the docs lists to the code lists). The deferred
  findings in `deferred-findings.json` are untouched; they're the human's.

## Evidence (the project's own runners)

All run from the instance root with `PDCA_BUNDLE` / `PDCA_WORKTREE` set and under `timeout`.
Logs are in the bundle as `.round6-*.log`.

- **Red against round 5's code, only this round's fix reverted** (`engine/scripts/run-verify.sh`,
  `.round6-red-check.log`). I put back round 5's pattern and comment (then `leaves.py`'s diff
  equalled round 5's `leaves.py` hunks byte for byte), wrote that tree as the bundle's
  `patch.diff`, and ran the C4 runner. Its green leg is then "round 5's code + the final
  test": `Ran 34 tests … FAILED (failures=4, errors=4)`. The 4 errors are the `ValueError`
  above (major and minor, claude and codex). The 4 failures are "the leaf was started on a
  git that reads ~/.gitconfig" (patch and ten-digit major, claude and codex). The other 33
  tests passed. Then I restored the fix and checked the worktree diff equalled the saved
  final diff byte for byte.
- **C4 on the final patch** (`run-verify.sh`, `.round6-c4.log`): rc 0. Green leg
  `Ran 34 tests … OK`. Red leg (all production hunks reverted, test kept)
  `Ran 34 tests … FAILED (failures=71)`. Result:
  `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`. 71 is round 5's 63 plus the
  new cell's 8, which with no production code at all fail as "the leaf was started on a git
  that reads ~/.gitconfig" (there is no check to refuse them). The other reasons match round
  5's counts. After the run the worktree equalled base + `patch.diff` byte for byte.
- **T2** (`engine/scripts/run-docs-check.sh`, `.round6-t2.log`): `lint_docs: OK`;
  `render_site: wrote 70 page(s)`, `link audit OK`.
- **T3** (`engine/scripts/run-suite.sh`, `.round6-t3.log`), run on the final files: root
  suite `Ran 52 tests … OK`; driver suite `Ran 3003 tests … OK (skipped=2)`, round 5's 3002
  plus the new method. The 2 skips are in other modules: this module run alone (the C4 green
  leg) reports a plain `OK`, which unittest would print as `OK (skipped=N)` if any test here
  were skipped. That covers `tests/test_publish_slice.py` (criterion (g)) too. (I ran T3
  once before two comment-only edits and once after; both green.)
- **Commit-ready.** As round 5 found, the target has no pre-commit config, no formatter or
  linter settings, no `core.hooksPath` and only sample hooks; I re-checked all four.
  `git diff --check` is clean. The longest line this round adds is 92 columns (the file
  already has many lines of 93-99). `docs/03-plan.md` didn't change this round. The
  bundle's `test_leaf_workspace_admission.py` is byte-identical to the worktree's.

## Refuting my own test

- **(a) Genuine red? Yes, at two levels.** With only this round's fix reverted (`leaves.py`
  exactly as round 5 had it), the new method's 8 subtests go red: 4 crash with the
  reviewer's `ValueError`, 4 start the leaf. With every production hunk reverted (the C4 red
  leg), all 8 fail because the leaf starts. Both runs went through `run-verify.sh`.
- **(b) Production path? Yes.** Each subtest calls the real `leaves.run_publish`
  (`_real_publish`, `test_leaf_workspace_admission.py:927`), in the class that never
  replaces `_invoke`. The refusal comes from the real `_publisher_git_refusal`, which runs
  the `git` the real `_publisher_gits` finds on the leaf's PATH with the real
  `subprocess.run`. The only stand-ins are the leaf program (a script that records its
  environment, unchanged from round 5) and that `git`: a shell script that prints the
  oversized line for `--version` and runs the real git for anything else. That script is
  the fault itself, a git that prints such a line, not a copy of production code.
- **(c) Fixture includes the fault? Yes.** The fake git prints the same 4,301-digit major
  the reviewer used, and the pre-fix run shows it crashing `run_publish` with the error the
  reviewer reported ("value has 4301 digits").

## Files I left behind

- In the bundle: my runner logs `.round6-red-check.log`, `.round6-c4.log`,
  `.round6-t2.log`, `.round6-t3.log`, and `.round6-final-diff.log`, a byte-copy of the final
  `patch.diff` that I saved before the revert check (renamed from `.diff` so nothing that
  looks for `*.diff` in the bundle picks it up). They hold test output only: fixture values
  and key names, no real credential. I'm not allowed to delete files, so they stay.
- In the worktree: nothing beyond the patch. `git status` shows the four patched files and
  no untracked file. The runners made their usual temp dirs under `/tmp`, as in round 5.

## Carried from round 5 unchanged (for orientation)

- `_inherited_env(drop)` (`leaves.py:583-586`) and `_leaf_env(env, drop)` (`:589-596`);
  `_invoke` takes `drop_env=` (`:612`, documented at `:647-651`) and builds the spawn's
  environment with `_leaf_env` (`:667`). A drop set works even with an empty or `None`
  overlay (cell (i)).
- `_PUBLISHER_DROP_NAMES` (`:5343-5347`, with the four CI tokens),
  `_PUBLISHER_DROP_PREFIXES` (`:5355-5356`), `_PUBLISHER_MIN_GIT` (`:5361`),
  `_CMD_PATHEXT` (`:5375`), `_publisher_drop_keys` (`:5378`), `_publisher_scrub_env`
  (`:5393`, `GIT_ALLOW_PROTOCOL=""`), `_publisher_gits` (`:5438`, the Windows lookup), and
  `_publisher_git_refusal` (`:5479-5524`), whose body is unchanged: only the pattern it
  reads changed.
- `run_publish` (`:5527-5569`): the git check inside the handoff session with the leaf's
  final environment (`:5556`), then `_invoke(..., env=merged, drop_env=drop)`. The grant
  stays `_bundle_grant([d], cfg, profile)`; the codex `gh` shim and the handoff env are kept.
- The Leaf 5 header comment, with residual 6 the right way round (no transport does not
  protect the checkout from planted config, #933); the prompt and the wrapper body wording.
- Docs 03 publisher paragraph with the exact lists and residuals 1-8 (`docs/03-plan.md`,
  from `:496`), unchanged.
- The two admission tests the brief names stay unchanged and green:
  `test_publish_admits_the_bundles_own_checkout` (`test_leaf_workspace_admission.py:212`)
  and `test_no_spawn_admits_a_directory_nobody_named` (`:396`).
