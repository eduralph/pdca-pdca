# Build notes: issue 1252, attempt 4

**Result.** The success criterion holds, proven red→green by C4. The prose and "none" lines the
brief lists no longer become §6 items or Do-exit declarations, and a dependency named in one of its
four forms is kept. Every finding that rounds 1–3 sent back to the build is fixed.

## What changed

All line numbers in this table are on `main` @ `3047b92`.

| Where | Change |
|---|---|
| `template/src/pdca_harness/assemble.py:1070` (inserted before it) | `_names_external_dep`, the brief's rule for one line; `_heading_lines`, which finds the Markdown headings |
| `template/src/pdca_harness/assemble.py:1079` | docstring: the new rule replaces "Match is bullet- and case-insensitive" |
| `template/src/pdca_harness/assemble.py:1083-1087` | the loop asks these two functions instead of testing for the words anywhere |
| `docs/04-do.md:300` | one sentence: a line that names nothing, or says `none` or `n/a`, declares nothing |
| `template/tests/test_dependency_marker_prose.py` | new, 11 tests |

In the patched file the functions are at `assemble.py:1088`, `:1127` and `:1181`.
`dependency_halt.py` is unchanged and still reads the same parser (`dependency_halt.py:87`).

## Why this approach

Attempts 1–3 looked only at the few lines around the marker and guessed whether the next line was
a heading. Each review then found another construct that broke the guess. This attempt walks the
whole file once and tracks what decides it: list items, code fences, HTML comments, tables and
paragraphs. Code spans are read as literal text before the "none" test.

| Finding | Now |
|---|---|
| R1: `(sdk:)` and a code span `sdk:` were dropped | kept; only a bare word ending in a colon is prose |
| R1: `#1234 blocks the stubs` was taken for a heading | kept; a heading needs a space after the `#` |
| R1, R2: false row above an underlined heading, also with a dash in its title | no row |
| R2: `n_one` was read as "none" | kept; only a pair of `_` around text is emphasis |
| R2: "none" padded with tabs opened a row | no row |
| R3: the code spans `_none_` and `none``tool` were dropped | kept |
| R3: false row above an underlined link, and above a `#` heading after a commented fence | no row |

While testing I found one more that is not in those findings: an empty marker above a table with
`---` right under it was dropped. It is fixed and has a test.

## For your decision at sign-off

1. **Size.** The brief says "low", and `assemble.py` grows by 133 lines. 66 of them are the heading
   walk, needed only for "the next line is a heading". See "Ruled out" for the comparison.
2. **Some markers are read for the first time.** `main` ignores a marker with a bullet in front of
   bold (`- **…:** qemu`), a `+` bullet, or `__…__` around it. They count now, because the brief says
   bullets and emphasis carry no meaning. `1.`, `>`, `###` and `- [ ]` still hide a marker, as on
   `main`.
3. **A bare name with `---` right under it.** After a blank line, Markdown reads that as a heading,
   so an empty marker above it declares nothing; `main` keeps the row. Without the blank line it
   stays an item. The reviews of rounds 2 and 3 noted this and asked for no change.
4. **Some "none" lines stay items**, by the letter of the brief: `: (none)`, `: none, all present`,
   `: none (all present)`, `(none — all present)`. Each costs one tick.

## Known limits

- A heading inside a quote (`> # …`) is not recognised, so a false row stays.
- An empty marker inside raw HTML with a `# …` line right below it is dropped in two cases: the
  opening tag shares its line with other text, or the marker stands in a `<pre>` block after a
  blank line. `main` keeps both.
- Two test gaps are left on purpose. They concern a dash with a space on one side only
  (`none -x`, `none- x`), which the brief does not define.

## Ruled out

- **Patching attempt 3 once more.** It adds 100 lines to `assemble.py`, this patch 133. I ran both
  on 10.2 million generated notes with one empty marker each and compared them with the docs site's
  Markdown parser:

  | | wrongly dropped (of 5.6 million) | wrongly kept (of 4.6 million) |
  |---|---|---|
  | attempt 3 | 2,543 | 389,338 |
  | this patch | 15 | 247 |

- **A Markdown parser at runtime.** It would replace the 66 lines with about 3. ADR-0024
  (`docs/design/adr/0024-one-pinned-shell-reader.md:40`) keeps the driver on the standard library,
  and any other dependency needs its own ADR. I used `markdown-it-py` only to measure.
- **Extending `split._unfenced`** (`split.py:69`) to know HTML comments. Four other callers would
  change with it (`split.py:111`, `:603`, `:1126`, `:1132`). It knows neither list items nor
  underlined headings, so the walk would still be needed.
- **Removing every `*` and `_` before the "none" test.** One line instead of four, but it turns
  `n_one` into "none" (round 2).
- **Requiring ` — <what it blocks>`.** The brief excludes it (#642, attempt 4).

## Is the test binding?

- **(a) Genuine red? Yes.** With the production change reverted, C4 reports 116 failures in 7 of the
  11 tests, all of them assertion failures. The other 4 pass on `main` too: they guard what must
  not change, such as a declaration that must not be dropped.
- **(b) Production path? Yes.** The tests call `assemble._declared_external_deps`,
  `dependency_halt.declared_dependencies` and, for §6, `gates.run_gates` and
  `assemble.assemble_summary`. None of the changed code is replaced. The §6 test uses the stub
  config other tests use, a gate row that runs `true`, and a one-line review text, so that only
  the build notes can feed §6.
- **(c) Fixture includes the fault? Yes.** The §6 notes file holds every "not an item" line plus one
  real declaration. On `main` it produces 29 false rows; with the patch only the declared one is
  left.

I also broke the production code in 87 ways, one detail at a time. The test noticed 85; the other
two are the dash gaps listed above.

## Checks on the final patch

| Check | Result |
|---|---|
| C4 `run-verify.sh` | pass |
| Case lines extracted from the brief's own text | all correct; kept items have the same text as on `main` |
| `test_external_dependency_section6`, `test_builder_dependency_halt`, `test_evidence_provenance` | pass, files unchanged |
| New test and those three on Python 3.11, 3.12, 3.13 and 3.14 | pass |
| Heading detection on the repository's 125 Markdown files (987 headings) | same as the site's parser |
| T2 docs check, host-CI parity, C5 production path | pass |
| T3 whole suite, on clean clones | same 3 failures with and without the patch |
| gitleaks (the hook's stdin command) | no leaks |
| Slowest input tried, one line of 20,000 characters | 1.3 s |

- **T3 failures.** `test_publisher_gh_finds_no_login_in_the_os_keyring_either` needs a Unix socket,
  which my sandbox blocks. `test_real_installed_copy_nests` rejects the installed `bwrap`, whose
  owner looks different inside the sandbox. `test_no_pdca_toml_is_clean_error_not_traceback` fails
  only inside the rendered instance; I did not look for its cause.
- **Clones.** In the worktree itself three root tests cannot start, because they copy placeholder
  files that the sandbox puts there. So I ran T3 on a clean clone of the base and of base + patch.
- **Commit hooks.** I did not run the hook itself. My gitleaks is 8.21.2, the hook pins 8.30.1. The
  repository configures no formatter.

## Side notes

- No dependency was missing for this work.
- I read the brief, the parts of the target it cites, and the iteration folders 1–3 it points to. I
  did not open `deferred-findings.json`.
- My logs and the two clones are in `.pdca-tool-cache/` in my output folder.
- One check left a temporary git index in `$TMPDIR` (`issue1252-check.index`: file names and hashes
  of the base). That is outside the folders I may write to. I did not delete it, because clean-up
  belongs to the harness.
