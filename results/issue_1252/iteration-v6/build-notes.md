# Build notes: which lines declare an external dependency (#1252)

Line numbers are those of the target branch, `main` at `3047b92`. "Now" marks a line number in the
patched file.

## What changed

- **The match** (`template/src/pdca_harness/assemble.py:1084-1087`). Today a line counts when it
  starts with the marker and the words `external dependency` stand anywhere in it. Now the loop
  asks two questions: does the line start with the marker (`_DEP_MARKER_RE`), and does a name
  follow the words (`_names_external_dep`)? Now `:1119-1122`.
- **The rule itself** is three patterns and a two-line function, inserted before the parser at
  `:1069`, now `:1070-1094`. `_DEP_NAME_RE` has one branch for each of the brief's four forms.
  `_DEP_NONE_RE` says when a name means "none".
- **The parser's docstring** (`:1079`) described the old match. It now states the rule, the wider
  prefix and the known gap (`protoc is missing`).
- **`docs/04-do.md:300`** has the one sentence the brief asks for.
- **`template/tests/test_dependency_marker_prose.py`** is new.
- `dependency_halt.py:76-94` is unchanged. It reads the same parser, so the Do-exit halt follows.

## The finding from the last round

The line `` NEEDS-HUMAN external dependency `external dependency scanner CLI` `` was dropped because
attempt 5 cleaned up the whole line before reading it. It removed the backticks of every code span
that held the words, even when that span was the name.

This attempt never rewrites the line. It looks at what stands right after each occurrence of the
words. After the first one stands a code span, so there is a name, whatever the span says. The test
has this line and four relatives (list `NAMED`, "The words again, inside the name").

## What I tried and ruled out

I compared the candidates on the same 998,672 random lines, garbled markup included. 259,356 of them
hold a real name in one of the four forms.

| Candidate | Cost |
|---|---|
| Attempt 4's one-line rule as it was | Loses 28,795 of the 259,356 names. It reads the reported line but drops `` `none — legacy` ``. |
| Attempt 5's rule plus an exception for the reported line | Attempt 5's rule loses 8,481 of them. The clean-up step is the cause, so an exception would treat one symptom. |
| Replace the words and all code spans with placeholders first | My first draft. It needed 9 patterns, where the patch has 3, and it newly dropped `` external dependency`: `protoc` is missing ``. |
| Pair `*` and `_` the way Markdown does | My second draft, 8 lines more than the patch. On 1,397,430 constructed lines it changed 24,720 verdicts and no real name was among them: 14,220 were `none` with a lone `_` at its edge, 10,500 were `none` behind a backtick that closes after the separator. It is also the kind of hand-written Markdown parsing that was rejected after attempt 4. |
| **The patch** | **Loses 0 of the 259,356.** |

The brief already excludes two other ways, and neither is back: looking at the lines below the
marker, and requiring ` — <what it blocks>`.

## Evidence

- **C4** (`engine/scripts/run-verify.sh`): PASS. 7 tests green with the patch. With the production
  change reverted there are 39 failures, in 4 of the 7 tests.
- **T2** (`run-docs-check.sh`): lint, site render and link audit are clean.
- **T3** (`run-suite.sh`): not green in this sandbox, and the same five tests fail without the patch.
  I ran it on two clean clones of the target commit, one with the patch. The driver suite runs 4,183
  tests without it and 4,190 with it; the difference is the new test file. The five:
  - `test_publisher_gh_finds_no_login_in_the_os_keyring_either`: the sandbox forbids Unix sockets.
  - `test_real_installed_copy_nests`: the sandbox changes who owns the installed `bwrap`.
  - `test_remove_mode_drops_lane_and_owner_sidecar`: it wants no `.pdca-` in a path, and my temp
    folder is `.pdca-tool-cache`.
  - `test_no_pdca_toml_is_clean_error_not_traceback`, only in the rendered project: that run ignores
    `TMPDIR`, and `/tmp` is not usable here.
  - `test_render_then_slice`: it runs the rendered project's suite, so it fails with the ones above.
- **The three suites the brief names** are unchanged and green.
- **The brief's lists:** every line has its listed result with both readers. Each of the three empty
  markers stays an item with all five things below it.
- **Constructed lines:** 1,397,430 lines whose right verdict follows from their parts: 0 wrong.
- **Item text:** on 400,000 random lines, every line that both the old and the new parser read gives
  the same item text. No line is newly read unless its prefix is one of the new ones.
- **Commit hooks:** the target has only a file-name ban and gitleaks, no formatter or linter. The
  file names are fine and gitleaks finds nothing. I used the installed gitleaks 8.21.2; the hook
  pins 8.30.1, which I did not download.

The scripts behind the random and constructed lines are scratch files, not part of the patch.

## Refuting my own test

- **(a) Genuine red? Yes.** The C4 runner reverted the production change and the test went red. The
  prose lines, the `none` lines, the new prefixes and the §6 test all fail. As the brief says, the
  "still an item" list passes on the unpatched tree, because it guards the fix. To show that it can
  fail, I changed one part of the rule at a time, 43 times. The test caught 42. The one it missed
  accepts a code span closed by the wrong number of backticks, which no realistic line has.
- **(b) Production path? Yes.** The test calls `assemble._declared_external_deps`,
  `dependency_halt.declared_dependencies` and `assemble.assemble_summary`. Nothing is mocked. The §6
  test runs the real gate runner on a real bundle folder and reads §6 back with
  `signoff.open_needs_human`.
- **(c) Fixture includes the fault? Yes.** The two false lines from the brief's repro are in the
  lists, and so is the line from the last round. The §6 test puts every "not an item" line and one
  real declaration into the same file and expects exactly one row.

## For you at sign-off

**Lines the brief does not list.** I decided them by its rule and its fail-closed clause:

| Line after the marker | Verdict | Why |
|---|---|---|
| `external dependency: none_` | not an item | The brief counts `_` around a name as emphasis. |
| `` `external dependency:` none `` | item | The backtick closes after the colon, not at the words, so it can be read two ways. |
| `external dependency (` at the end of a line | item | The name may have wrapped onto the next line. |
| `external dependency .` | item | A lone period is not `none`. |

**One existing limit stays.** For `` NEEDS-HUMAN `external dependency` — protoc `` the §6 row is there,
but the halt finds no name: `dependency_halt.py:69-94` cuts at the first spaced dash, and only the
backtick stands before it. The target branch does the same, and the brief puts that cut out of scope.

**Not done.** I did not repeat the brief's count over the 10,247 build-notes files on this machine. The
seven deferred findings are untouched: I did not open `deferred-findings.json`.

**`/tmp` is out of inodes.** During this build it was at 1,048,569 of 1,048,576, mostly leftover
`tmp*` and `pdca-guard-*` folders. The test suites leave such folders behind: my runs left about
4,600 files and folders in my own temp folder. I deleted nothing in `/tmp` and ran the tests with
`TMPDIR` inside my output folder. The Check runners use `mktemp`. If `/tmp` is still full by then,
C4 ends as PDCA-UNVERIFIABLE and T3 does not run. That would say nothing about this patch.
