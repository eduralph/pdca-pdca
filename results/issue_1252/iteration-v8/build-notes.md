# Build notes: which lines declare an external dependency (#1252)

Every line the brief lists now gets its listed verdict from both readers. The red→green gate passes,
and so do the two docs gates that stopped attempt 6.

Line numbers are those of the target branch, `main` at `463654a`. "Now" marks a line in the patched
file. The brief measured on `3047b92`; the merges since then change none of the files it names.

## What changed

- **The match**, `template/src/pdca_harness/assemble.py:1083-1087`, now `:1122-1125`. The loop asked
  whether a line starts with the marker and holds the words `external dependency` anywhere. Now it
  asks whether the line starts with the marker (`_DEP_MARKER_RE`) and a name stands right after the
  words (`_names_external_dep`). The item's text is cut out as before.
- **The rule**, inserted at `:1069` of the same file, now `:1070-1097`. `_DEP_NAME_RE` has one branch
  for each of the brief's four forms, `_DEP_NONE_RE` says when a name means "none", and
  `_UNDERSCORE_PAIR_RE` says when a `_` is emphasis.
- **The docstring**, `:1079`, now `:1110-1118`. It described the old match.
- **`docs/04-do.md:300`** has the one sentence the brief asks for.
- **`template/tests/test_dependency_marker_prose.py`** is new.
- `dependency_halt.py` is unchanged. It calls the same parser (`:87`), so the Do-exit halt follows.

## The two carry-forwards

**Attempt 6: the docs gates failed because the disk was full, not because of the patch.**
`iteration-v6/gate-logs/T2-docs.log:35` and `host-ci-docs.log:41` both report "No space left on
device" under `/tmp`. The same error left C4 without a verdict (`C4-verify.log:17`) and kept the code
review from starting (`check-advisory-code-review.error.log:2`). The reviewer returned no verdict
either, so attempt 6 was never judged on its content.

**Attempt 5: the code span.** `` … `external dependency scanner CLI` `` was dropped because attempt 5
cleaned up the line first and removed the backticks of any span that held the words. This patch
never removes a backtick. It reads what stands right after the words. The test has the reported line
and three more like it.

**Why I did not resubmit attempt 6.** It reads that line correctly, but it drops a name with a single
`_` at its edge, such as `none_`. Attempts 4 and 5 kept those. A single `_` can be emphasis or part
of the name, so by the brief's fail-closed rule the line is an item. Here a `_` is emphasis only in a
pair.

## What I tried and ruled out

I built 7,348,128 lines from parts (bullet, emphasis, separator, name, what follows), so that the
right verdict follows from the parts. 5,032,776 of them have to be items.

| Rule | Items dropped | Change to `assemble.py` | A line it drops |
|---|---|---|---|
| Attempt 4's one-line rule, which the brief allows | 128,736 | +133 −6, with the look at other lines | `` …: `none — legacy` `` |
| Attempt 5 | 34,080 | +50 −5 | `` … `external dependency: none` `` |
| Attempt 6 | 99,936 | +40 −5 | `…: none_` |
| **This patch** | **0** | **+43 −5** | |

None of the four opens a false row on these lines.

I also tried two shorter versions of `_UNDERSCORE_PAIR_RE`:

- Pairing from the outside in saves 16 characters. It drops 7,776 of the lines, such as
  `…: _none -- _see below_`, and opens 27,264 false rows.
- Letting a pair close behind a blank saves 6 characters. It opens 3,600 false rows.

The brief rules out two more ways, and neither is back: looking at the lines below a marker, and
requiring ` — <what it blocks>`.

## Refuting my own test

- **(a) Genuine red? Yes.** The C4 runner took the production change back out and ran the test: 48
  assertion failures, no import error. All 13 prose lines fail, 30 of the 36 "none" lines, all four
  lines behind a new prefix, and the §6 test. The other 6 "none" lines stand behind `_` or `__`,
  which today's parser does not read. The list of named dependencies passes without the patch, as the
  brief says. To show that the test can fail there too, I made 82 single changes to the rule. The
  test caught all 82.
- **(b) Production path? Yes.** The test calls `assemble._declared_external_deps`,
  `dependency_halt.declared_dependencies` and `assemble.assemble_summary`. Nothing is mocked. The §6
  test runs the real gate runner on a bundle folder and reads §6 back with
  `signoff.open_needs_human`. Its one gate always passes and its review is a hand-written clean one,
  so that only the build notes can open a row.
- **(c) Fixture includes the fault? Yes.** Both lines from the brief's repro are in the lists, and so
  is the line from attempt 5. The §6 test puts every "not an item" line and one real declaration into
  one file and expects exactly one row.

## Checks on the final patch

| Check | Result |
|---|---|
| C4, `run-verify.sh` | pass: 8 tests green with the patch, red without it |
| T2, `run-docs-check.sh` | pass: lint, 80 pages rendered, link audit |
| Host CI, `run-host-ci.sh` | pass, same two checks |
| C5, `run-prod-path.py` | pass |
| T3, `run-suite.sh` | **not green in my sandbox, with or without the patch**, see below |
| Commit hooks | file names allowed, gitleaks finds nothing; the target has no formatter or linter |
| Item text | in 1,000,000 random lines, the same as today for every item both parsers read |

I ran the hook's gitleaks check with the installed 8.21.2. The hook pins 8.30.1.

**T3.** I ran it on two clean clones of `463654a`, one with the patch. The driver suite has 4,190
tests without the patch and 4,198 with it; the 8 are mine. They pass, also inside the rendered
project, and so do the three suites the brief names. The same four tests fail in both clones:

- `test_publisher_gh_finds_no_login_in_the_os_keyring_either`: my sandbox forbids Unix sockets.
- `test_real_installed_copy_nests`: in my sandbox the installed `bwrap` belongs to "nobody".
- `test_no_pdca_toml_is_clean_error_not_traceback`, only in the rendered project. That run does not
  pass `TMPDIR` on and I cannot write to `/tmp`, so its temp folder most likely lands inside a project.
- `test_render_then_slice`: it runs the rendered project's suite, so it fails with the other three.

I used clones because the render tests copy the whole worktree, and my sandbox keeps unreadable
placeholder files in it (`.mcp.json` and some under `.claude/`).

## For you at sign-off

**Lines the brief does not list.** I decided them by its rule and its fail-closed clause:

| Line after the marker | Verdict | Why |
|---|---|---|
| `external dependency: none_` | item | A single `_` can be part of the name. |
| `external dependency: — none` | item | Two separators, so it can be read more than one way. |
| `external dependency (` at the end of a line | item | The name may have wrapped onto the next line. |
| `external dependency .` | item | A period on its own is not "none". |
| `external dependency (**)` | not an item | The parenthesis holds only emphasis, so it is empty. |

**A limit in the halt stays.** For `` `external dependency` — protoc `` behind the marker, §6 has
the row but the halt finds no name (`dependency_halt.py:69-94`). The target does the same today, and
the brief puts that cut out of scope.

**Extreme lines are slow.** 16,000 characters with 8,000 nested `_` pairs take 3.4 seconds, and a run
of 16,000 blanks takes 1.2 seconds. An ordinary line of that length takes 0.2 milliseconds.

**Not done.**

- I did not repeat the brief's count over the 10,247 build-notes files on this machine.
- The bundle holds an `iteration-v7/`, but the brief has no carry-forward for it. I did not open it,
  nor `deferred-findings.json`. If attempt 7 left a finding, this patch does not know about it.

My helper scripts and the two clones are in `.scratch-1252-r7/` in the worktree (29 MB). They are not
part of the patch, and the driver's next `git clean` removes them.
