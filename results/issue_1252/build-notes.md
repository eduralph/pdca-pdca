# Build notes: which lines declare an external dependency (#1252)

The three lines from the last sign-off are items again, in §6 and in the Do-exit halt. This is
attempt 8's patch with a stricter test for "none". It drops nothing that attempt 8 reports.

I went one step further than the direction you tried. On its own, the direction still drops lines of
the same kind, for example the reviewer's second one when its code span opens at the words
`external dependency`. The extra step costs three lines.

Line numbers are those of the target branch, `main` at `463654a`. "Now" marks a line in the patched
file. The brief measured on `3047b92`; the merges since then change five files, none of them in this
patch.

## What changed since attempt 8

- **The test for "none"**, now `template/src/pdca_harness/assemble.py:1083-1085`. Around `none` or
  `n/a` it accepts emphasis, one final period, and a code span that closes with as many backticks as
  it opened with. Attempt 8 accepted stray backticks and a second period.
- **Code spans that open at the words**, now `:1086-1088` and `:1099`. In
  `` `external dependency: none` `` the last backtick closes a span that opened before the name, so
  it is taken off before the name is tested. This happens only if the span ends in `none` or `n/a`.
- **The test**, `template/tests/test_dependency_marker_prose.py`. Your three lines are at `:113`,
  `:115` and `:116`. Seven more hold the rest of the change in place: `:72`, `:79`, `:117-119` and
  `:125-126`. Every line that was there before keeps its verdict.

The rest is attempt 8's, unchanged:

- the four forms and the wider prefix, inserted at `assemble.py:1069`
- the match, `:1083-1087`, now `:1126-1129`
- the docstring, `:1079`, now `:1114-1122`
- the sentence in `docs/04-do.md:300`

`dependency_halt.py` needs no change. It calls the same parser (`:87`).

## Why the direction alone was not enough

The test has the line `` `external dependency: none` ``, and it must stay "not an item". A rule that
looks only at the name therefore has to accept a backtick behind a bare `none`, and then it cannot
tell a closing backtick from a stray one. With the direction alone, these lines are still dropped
(text after the marker). On the target branch all three are items:

- `` external dependency: none` ``
- `` `external dependency: none`` — helper` ``
- ``` ``external dependency: none` ```

For numbers, I built 36,974,322 lines from parts. I judged 29,196,552 of them with a second version
of the brief's rule, written by hand.

| Rule | Declarations brought back | Items of attempt 8 lost | Change to `assemble.py` |
|---|---|---|---|
| Direction alone | 16,352 | 0 | +44 −5 |
| **This patch** | **119,385** | **0** | **+47 −5** |

The price is a false row on 7,492 of these lines that attempt 8 got right. The most natural one I
found is `` `the external dependency: none` ``, where the span opens one word before the words.

My first version took the closing backtick off every span that opens at the words. That dropped lines
attempt 8 reports, such as `` `external dependency sdk:` ``, so I limited it to spans that end in
`none` or `n/a`.

## Still dropped: your decision

You asked to change only what C5 needs, so I left three shapes alone. Attempt 8 drops them, too. Read
word for word, the brief makes the first two items.

1. `external dependency: none --- every tool was present`. The brief lists four dashes, and `---` is
   not one of them.
2. `` external dependency: none —` helper` ``. A backtick touches the dash.
3. `` external dependency `none`-ls ``. The code span says none. Behind a colon the same text is an
   item.

I would leave them. None of them hides a likely dependency, and changing the first turns a plain
"none" into a false row. If you do want them, these two edits are enough. I tried both, and the test
stays green.

```diff
 shapes 1 and 2, now assemble.py:1077
-(?P<value>.*?)(?=$|{_SPACED_DASH})
+(?P<value>.*?)(?=$|\s[\s*_]*(?:[—–]|--?)[*_]*(?:\s|$))
 shape 3, now assemble.py:1079
-(?P<code>`+[^`]*`*)
+(?P<code>`+[^`]*`*[-\w]*)
```

## Refuting my own test

- **(a) Genuine red? Yes.** The C4 runner took the production change back out and ran the test: 50
  assertion failures, no import error. All 13 prose lines fail, 32 of the 38 "none" lines, all four
  lines behind a new prefix, and the §6 test. The other six "none" lines stand behind `_` or `__`,
  which the target branch does not read. The named dependencies pass there, as the brief says. They
  guard the fix: six of the ten new lines fail with attempt 8's rule, and three with the direction
  alone. I also made 42 single changes to the new code. The test catches 41, and the last one changes
  no verdict.
- **(b) Production path? Yes.** The test calls `assemble._declared_external_deps`,
  `dependency_halt.declared_dependencies` and `assemble.assemble_summary`. Nothing is mocked. The §6
  test runs the real gate runner on a bundle folder. Its one gate always passes and its review is a
  hand-written clean one, so that only the build notes can open a row.
- **(c) Fixture includes the fault? Yes.** Both lines from the brief's repro and all three from the
  last sign-off are in the lists. The §6 test puts every "not an item" line and one real declaration
  into one file and expects exactly one row.

## Checks on the final patch

| Check | Result |
|---|---|
| C4, `run-verify.sh` | pass: 8 tests green with the patch, red without it |
| T2, `run-docs-check.sh`, and host CI, `run-host-ci.sh` | pass: lint, 80 pages rendered, link audit |
| C5, `run-prod-path.py` | pass |
| New test plus the three suites the brief names | 96 tests, all pass |
| T3, `run-suite.sh` | **not green in my sandbox, with or without the patch**, see below |
| Commit hook | no forbidden file name, gitleaks finds nothing, see below |
| Every line the brief lists | right verdict in both readers |
| Item text | the same as on the target branch for all 383,712 items in 1,000,000 random lines |

**T3.** I ran it on two clean clones of `463654a`, one with the patch. The driver suite has 4,190
tests without the patch and 4,198 with it; the 8 are mine, and they pass. The same four tests fail in
both clones:

- `test_publisher_gh_finds_no_login_in_the_os_keyring_either`: my sandbox forbids Unix sockets.
- `test_real_installed_copy_nests`: in my sandbox the installed `bwrap` belongs to "nobody".
- `test_no_pdca_toml_is_clean_error_not_traceback`, only in the rendered project: `/tmp` is read-only
  for me, so the test's temp folder lands inside a project.
- `test_render_then_slice`: it runs the rendered project's suite, so it fails with the other three.

**Commit hook.** It pins gitleaks 8.30.1, which `pre-commit` could not fetch through my sandbox's
proxy. I ran the hook's three checks with the installed 8.21.2 instead. That version does find a
made-up token. The target has no formatter or linter.

## Also worth knowing

- For `` `none`` — helper` `` the halt's name is `none`, because it cuts at the dash
  (`dependency_halt.py:71`). The brief puts that cut out of scope.
- I did not repeat the brief's count over the 10,247 build-notes files on this machine.
- My working files are in `.scratch-1252/` in the worktree (84 MB), plus one small script,
  `three.py`, in `$TMPDIR`. None of them is part of the patch.
