# Build notes: #1252, attempt 7

## 1. First: Check cannot run on this machine right now

The patch is finished. But `/tmp` on this machine has no free inodes, so no new file can be made
there, and Check has to make many. That is what turned T2 and host CI parity red last round, not
the patch: `iteration-v6/gate-logs/host-ci-docs.log` shows `OSError: [Errno 28] No space left on
device`. C4 ended unverifiable for the same reason, and the `code-review` leaf could not start.
When I began, 3 inodes were free. Now there are 0.

Attempt 6 said so only in prose, at the end of its notes, and the driver spent another round on it.
This time it is declared the way the contract asks for:

NEEDS-HUMAN external dependency: tmp-free-inodes — `/tmp` on this machine has no free inodes, so Check cannot judge this patch: last round C4 ended unverifiable, T2 and host CI parity failed, and neither review was completed

```toml
[[doctor.checks]]
id    = "tmp-free-inodes"
cmd   = '''python3 -c "import os, sys; s = os.statvfs(os.environ.get('TMPDIR') or '/tmp'); sys.exit(0 < s.f_files and s.f_favail < 20000)"'''
hint  = "make room in /tmp (`df -i /tmp` shows the free inodes; it is a tmpfs, so a reboot empties it)"
level = "MISSING"
```

Why 20,000: one run of the target's test suites had up to 8,025 files in its temp folder at once,
and left 1,266 of them there.

**What to do**

1. Make room in `/tmp`. A reboot empties it. Otherwise, nearly all of its 1,048,576 inodes are in
   four places: `/tmp/claude-1000`, Claude Code's temp folder (688,382); 78,604 folders named
   `/tmp/tmp????????` (293,690); 16,086 folders named `/tmp/pdca-guard-*` (32,172); and
   `/tmp/pytest-of-eddie` (25,542). I deleted nothing: I can't tell which of them a running program
   still uses, and cleaning up is not the builder's job.

   If you would rather not touch it, start the driver with `TMPDIR` and `CLAUDE_CODE_TMPDIR` set to
   a folder on another disk. C4, C5, T2 and host CI parity pass that way (section 4). I could not
   try the reviewers.
2. Answer `iterate-do`. The driver has no step that repeats Check alone, but the patch needs no
   rebuild. A rationale like "attempt 7 was never checked, `/tmp` has room now, hand in its patch
   and test unchanged" lets the next builder take both from `iteration-v7/`.

If `/tmp` has room again when the driver probes the row, the full Check runs by itself, and §6 only
says that my claim was refuted.

## 2. What changed (lines of the target, `3047b92`)

| where | what |
|---|---|
| `template/src/pdca_harness/assemble.py:1084-1087` | The loop finds the marker with `_DEP_MARKER_RE` and keeps the line only if `_names_external_dep` says so. How the item is cut out of the line stays the same. |
| `template/src/pdca_harness/assemble.py:1069`, new lines after it | The rule: `_DEP_MARKER_RE`, `_DEP_NAME_RE`, `_DEP_NONE_RE` and `_names_external_dep`, 24 lines. |
| `template/src/pdca_harness/assemble.py:1079` | The docstring sentence about the match now says what counts, including that an empty marker does. |
| `docs/04-do.md:300` | One sentence: a marker line that only runs on in prose, or says `none` or `n/a`, declares nothing. |
| `template/tests/test_dependency_marker_prose.py` | New, 8 tests. |

`dependency_halt.py` is unchanged and still reads the one parser (`:79-82`, `:87`).

The cause was the match itself. It took any line that starts with the marker and has the words
`external dependency` anywhere in it (`assemble.py:1086`). Now something must be named right after
the words. The rule has three steps:

1. `_DEP_MARKER_RE`: only `-`, `*`, `+`, `_` and whitespace may stand before `NEEDS-HUMAN`.
2. `_DEP_NAME_RE` finds each place where the words are followed by one of the brief's four forms,
   or by a separator with nothing behind it.
3. `_DEP_NONE_RE` takes out `none` and `n/a`. If a place is left, the line is an item.

No other line is read. `_BLOCK_RE` and `_heading_lines` are not back.

## 3. New against attempt 6

No review of attempt 6 was completed, and none of its red gates came from the patch. So I kept its
approach and tested it harder.

- **The test now covers every part of the rule.** I changed one part of the rule at a time and ran
  the test: all 84 changes make it fail. Attempt 6's test let 17 of 81 such changes pass.
- **`_DEP_NONE_RE` is simpler**, one pattern line instead of four. `none` or `n/a` now counts as "no
  name" whenever only periods, backticks, emphasis and whitespace follow it. Attempt 6 kept some of
  these lines as items, for example `none...`, or `none` with a space and a lone backtick behind it.
  The pattern allows no other letter or digit, so it cannot swallow a name.
- **The finding from round 4 stays fixed.** `external dependency scanner CLI` in a code span is one
  item with one name for both readers. Five lines of the test have the words again inside the name.

## 4. Evidence

All of it is for the final `patch.diff` (sha256 `3ee700a9…`). I used the project's own runners, with
`TMPDIR` on another disk.

| check | result |
|---|---|
| C4 `run-verify.sh` | PASS. 8 tests green with the fix, 46 failures without it. |
| C5 `run-prod-path.py` | PASS |
| T2 `run-docs-check.sh` and `run-host-ci.sh` | Clean, with and without the patch. These two were last round's red gates. |
| T3 `run-suite.sh` | 5 tests are red in my sandbox, the same 5 with and without the patch. The patch adds 8 tests (4,183 to 4,191) and no red one. |
| the three test files the brief names | Green, unchanged. |
| the target's commit hooks | Both gitleaks hooks pass, with the pinned version. |

The 5 red tests in T3 come from where I ran them, for example no Unix sockets, no nested `bwrap`,
and `.pdca-` in the path. They are `test_publisher_gh_finds_no_login_in_the_os_keyring_either`,
`test_real_installed_copy_nests`, `test_remove_mode_drops_lane_and_owner_sidecar`,
`test_no_pdca_toml_is_clean_error_not_traceback` and `test_render_then_slice`. At last round's
Check, outside my sandbox, T3 passed with attempt 6's patch.

Checks of the rule itself:

- Every line in the brief's lists gets the brief's verdict. On the old code, all the "Not an item"
  lines and the three lines marked "new" fail, as the brief says.
- I wrote a second reading of the brief's rule, character by character and without the regexes, and
  compared the two on random lines. Of 2,991,221 lines that name something by that reading, the
  patch drops 7,182. All of those are garbled: `none` with a stray backtick or extra periods
  (5,106), a bare word that ends in a colon (1,862), or a parenthesis with only a stray backtick in
  it (214).
- The item text is as before: the same on all of 801,349 random lines that old and new code both
  read.
- On the 709 build-notes files in this instance's `results/` (archived attempts included), old and
  new code find the same 36 items. A script compared them and showed me only the counts. I did not
  repeat the brief's count over 10,247 files on this machine.

## 5. Does the test prove the fix?

- **(a) Does it fail without the fix? Yes.** With `assemble.py` reverted, 46 checks fail: all 13
  prose lines, 26 of the 27 `none` lines, the 6 lines with a new prefix, and the §6 test. The 27th
  `none` line starts with `_`, which the old code does not read at all. The other lines pass on
  both sides, as the brief asks: they make sure the fix drops no real declaration.
- **(b) Does it run the production code? Yes.** It calls `assemble._declared_external_deps`,
  `dependency_halt.declared_dependencies`, `gates.run_gates`, `assemble.assemble_summary` and
  `signoff.open_needs_human`. Nothing is mocked, and the rule is not repeated in the test.
- **(c) Is the fault in the fixture? Yes.** The fault is the text of the notes. The §6 test puts all
  40 lines that declare nothing around one real declaration, and expects exactly that one row.

## 6. What I ruled out

- **Attempt 4's one-line rule as it was**, which the brief allows. It has 41 lines, against 24 now,
  and it drops 167,948 of the 2,991,221 lines above, for example a dependency given as the code span
  `none — legacy`.
- **Attempt 5's rule.** It has 35 lines and drops 78,669 of them, including the line from the
  round 4 finding.
- **Attempt 6's patch unchanged.** Its rule meets the brief (25 lines, 6,978 dropped), but its test
  leaves the 17 gaps named above.
- **Making the gates work without `/tmp`.** Their scripts are in this instance's `engine/scripts/`,
  which I may not write, and #1252 is not about them.

## 7. For you at sign-off

- **Lines the brief does not list.** `external dependency: none_`, `none..` and `none...` are not
  items: nothing is named there. (Read to the letter, the brief allows `none` one final period
  only.) These stay items, because they can be read either way:
  `` `external dependency:` none `` with the colon inside the code span, `external dependency (`
  at the end of a line, and `external dependency .` with a space before the period.
- **The halt still misses one form, as it does today.** For `` `external dependency` — protoc ``
  behind the marker, §6 gets its row, but the halt finds no name, so the full Check runs. How the
  halt cuts out the name (`dependency_halt.py:69`, `:90`) is out of scope here.
- **The test suites fill `/tmp`.** One run leaves 307 `tmp????????` and 65 `pdca-guard-*` folders
  behind, with or without this patch. For the second kind that is on purpose: `guard.py:75` leaves
  them "to the OS tmp reaper". This needs its own issue, or later bundles will hit the same wall.
- **The deferred findings are still open.** They need your judgment, so I did not act on them.
