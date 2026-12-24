# Build notes — issue 710 / signoff-session-cannot-grant-an-outcome (round 2)

Target: eduralph/pdca-harness @ main. The worktree base is `7a24f24`, not the brief's `3047b92`,
so the brief's line numbers are off by a few. "Base" lines below are on `7a24f24`, "new" lines
are on the patched tree. Source files are in `template/src/pdca_harness/`, tests in
`template/tests/`. The patch is round 1's patch plus this round's edits: 24 files, 127,896 bytes.

## What this round fixes

### 1. C5: a quoted §9 is an example, not a section

A `## 9. Check sign-off` example in a fence or an HTML comment counted as a second §9 and sent
the summary aside. Fixing only the snapshot would have left the worse half in place: a quoted,
filled-in §9 in a §6 note stands ahead of the real one, so `state.state` read the example's
`accepted`. Every reader now shares one rule.

- `signoff.py` base 74 → new 75-129: `quoted_lines` says which lines stand in a fence or a
  comment. A closing fence matches its opener (same character, at least as long, nothing after
  it). A block nothing closes quotes nothing, so a stray fence cannot hide §6 or §9.
- `signoff.py` base 405-423 → new 478-528: `_section_spans` takes headings only from unquoted
  lines, and `_section_span` is derived from it. The snapshot, the outcome, C6, the §6 row
  writers and `record` all read through it.
- `signoff.py` base 339, 368 → new 396-429: `record` writes by line position. It used to replace
  the first match of §9's text, which can be a quote.
- `signoff.py` new 432-475: `put_back_signoff` restores each §9 by position. It refuses when a
  changed §9 now holds a quoted heading: a comment opened in §9 and closed in §10 takes the §10
  notes into §9, and putting §9 back would delete them. The file is moved aside whole instead.
- `act.py` base 810-813 → new 811-819: the Act ledger reads by the same rule. It took the last
  §9 in the file, so a quoted one in §10 was the outcome.
- `assemble.py` base 617-644 → new 682-724: §5 pastes the review. A fence or comment left open
  there is closed before §6, or it would pair with one in a §6 or §10 note.

**One addition beyond the finding** (`assemble.py` new 717-719). An *unquoted*
`## 9. Check sign-off` that a review pastes goes down a level to `### 9.`. On the base such a
review makes the bundle COMPLETE right after assembly, with a §6 row open and no session at all.
My probe still showed `unquoted → COMPLETE` after the fixes above; it now shows
`AWAITING_SIGNOFF`. The brief's invariant says a bundle gets a §9 outcome only through
`signoff.record`, so I closed it here. It is 3 lines plus the `""` case at
`test_signoff_session_outcome.py:385`; both can be taken out on their own if you want a
separate issue.

### 2. T5: the §6 vendor row is about the leaves that ran

- `leaves.py` base 6235-6238 → new 6235-6284: once a review is filed, Check records in
  `check-reviewer.json` the family of the reviewer and of this attempt's builder (`null` for a
  stub), the `same_family_reason` in force, and the review's sha256.
- `assemble.py` new 389-446: the row is decided from that record, so re-assembly under another
  configuration gives the same row. A close, a confirmed missing dependency and a reviewer that
  filed nothing get no row.
- The digest ties the record to one review. Without it, the record of a review someone deleted
  by hand would speak for the "SKIPPED" note of a later close.
- A review with no record (an older harness's, or a failed write) gets the "cannot be told
  apart" row. Only there does the configuration say whether a leaf is a stub.
- `state.py` new 151-157, 173-174, 294: Check owns the file and an iterate archives it.
  `docs/04-do.md:855` lists it among the files that hold Do back.
- `leaves.py` base 6290, 6320, 6354 → new 6336, 6367, 6401: `_run_review_sandboxed` returns
  whether a review was filed. Base 6654-6664 → new 6701-6712: `_last_attempt` is split out of
  `_resolved_builder_family`.

### 3. The single-issue test asserts the hold

`test_signoff_session_outcome.py:492` asserts `final == state.HELD` and
`cli._results_rc({"71012": final}, ok=(*cli._FLOW_OK, state.AWAITING_SIGNOFF)) == 1`, as the
finding asked. The batch twin (line 484) asserts exit 1 too.

### 4. A decision file that cannot be removed

- `flow.py` new 208-222: the `unlink` after the summary was moved aside is wrapped. I did not
  use the suggested silent `suppress`: a decision left behind is applied to the reassembled
  summary (C6 still guards it), so the line names that file.
- `flow.py` new 240-248: the `except` branch of `_put_back_all` now prints a `flow:` line too.

### 5. Smaller things

- `families.py` new 202: one `reviewer_family` helper replaces the repeated trim-and-default
  (the advisory note).
- Round 1's `_UNREAD` marker in `flow.py` is gone: a summary that could not be read before the
  session is handled exactly like a missing one. A new test covers it (line 285).
- Two cases from the brief had no test: §9's heading removed, and SUMMARY.md deleted, during the
  session. Both are now in `test_a_section9_doubled_or_gone_is_never_complete` (line 274).

The 10 findings held in `deferred-findings.json` are untouched, as the carry-forward asks.

## Carried over from round 1

- `flow.py` base 141 → new 142-251: snapshot and put-back. Call sites: base 741 → new 851-859
  (single issue) and base 4310-4323 → new 4434-4455 (batch), both `try/finally`. Base 927 → new
  1046-1050: an unrestorable bundle returns `HELD` before publish. Base 232 → new 342: comment.
- `hold.py` base 71, 127, 144, 174, 221, 240, 323, 388, 589 → new 72, 132, 150, 181, 229, 248,
  332, 398, 605, and `cli.py` base 755 → new 755-758: the run remembers the bundle and exits 1.
- `families.py` base 195 → new 196-225 (the rule). `config.py` base 280, 744, 938 → new 281-286,
  751-760, 955 (the key). `doctor.py` base 301, 1115 → new 302-350, 1167-1172 (the row).
  `assemble.py` base 18, 420 → new 18, 479-485 (the row is added).
- `template/pdca.toml.jinja` base 619, 697, 701 → new 619-622, 701-702, 707-713.
- Docs, new lines: 05 (767-800, 1548-1570), 08 (429-433), 09 (171-176), 10 (109-116), ADR 0025,
  its index row (`adr/README.md:81`), architecture 08 (95-99, 227-234) and 10 (20, 22, 37).

## Alternatives ruled out

- **Only the snapshot skips quotes.** It leaves the outcome reader believing a quoted
  `accepted`. Sharing the rule is not dearer: 2 lines replaced the 14-line scan in
  `_section_span`.
- **Reusing `rubric._section` or `split._unfenced`.** In both, an unclosed fence swallows the
  rest of the file, so one stray fence in a review would hide §6 and §9. `split` also imports
  `state`, which imports `signoff`: a cycle.
- **Reading the last §9 instead of demoting a pasted one.** About the same size (one argument
  at 4 call sites), but it would reopen a frozen bundle that was signed in the first of two §9s.
  Demoting touches new summaries only.
- **Recording the reviewer in an existing file.** `loop-telemetry.json` outlives an iterate,
  `check-review.md` is written by the leaf, and `check-gates.json` is written before the
  reviewer runs and marks the state. A new file costs 3 registrations in `state.py`.
- **Deleting the old record instead of a digest.** The placeholders for a close and a halt are
  written in `driver.py` and `dependency_halt.py`: two more files to edit, and the next writer
  of a placeholder has to remember it. The digest is 3 lines.
- **From round 1:** no hook on `Edit`/`Write` (out of scope, and it does not bind Bash); no side
  record for `state.state` (the brief rules it out); no run-local set checked at each publish
  and fold site (16 lines of `flow.py` mention `state.COMPLETE`, and one missed fails open).

## Refute-your-own-test (forced)

- **(a) Genuine red? Yes.** The project's `run-verify.sh` reverts the production hunks and
  re-applies them: `C4 PASS — red without the fix, green with it`. Without the fix, 23 of 24
  session tests, 13 of 19 vendor-row tests and 6 of 7 new doctor tests fail.
  - The other 8 are guards for behaviour that must not change (a valid decision is recorded; no
    row for different families, stubs, closes, halts and failed reviewers).
  - To show that the guards can fail, I broke 51 production behaviours one at a time. Every one
    turned at least one test red, and each of the 8 guards went red at least once.
- **(b) Production path? Yes.** The leaf is faked only at `leaves._invoke`, the one spawn point.
  - The sign-off tests run the real `run_signoff` / `run_signoff_batch`, `_signoff_and_apply`,
    `flow.flow`, `flow.flow_ids`, C6 and `signoff.record`. Publishing is replaced by a recorder,
    which is how "not published" is checked; the fold is recorded and then runs.
  - The vendor tests run `driver.run_issue` from BUILT: gate run, reviewer sandbox, harvest,
    record and assembly. Re-assembly goes through the real `driver.settle`.
  - The doctor tests run `doctor.run` and leave out only the posture and sandbox rows, whose
    verdict is the host's.
- **(c) Fixture includes the fault? Yes.**
  - Every forged §9 is a real write to a bundle with an open §6 row. The raising sessions raise,
    `KeyboardInterrupt` included, and the batch sessions cover two bundles.
  - The "neither put back nor moved" cases make the real `Path.write_text` and `Path.rename`
    fail on that file. The unreadable case makes `Path.read_text` fail.
  - The vendor fixtures use the same family on both sides wherever "no row" is expected for
    another reason, so a row would show.

## Checks run, on the final code

| Check | Result |
|---|---|
| `run-verify.sh` (C4) | PASS; it left the worktree unchanged |
| Full driver suite (`template/tests`) | 4,257 tests, 2 not passing (below), 48 skipped |
| `run-docs-check.sh` (T2) | lint clean, site render and link audit clean |
| `adr_index.py`, `docs_links.py` | 18 ADRs, 0 problems; 750 links, 0 broken |
| `git diff --check` | clean |
| ADR-0004's file | unchanged |

The two tests that do not pass fail the same way with the production hunks reverted. They come
from this sandbox: `test_real_installed_copy_nests` (it does not trust the installed `bwrap`
here) and `test_publisher_gh_finds_no_login_in_the_os_keyring_either` (`Operation not
permitted`).

I also compared old and new section reading over this instance's 715 existing summaries,
read-only: no section boundary and no Act entry changes, and each has exactly one unquoted §9.

**Commit hooks:** the target has no formatter or linter, only the secret guard. The patch adds
no machine-local file and no secret. I did not run gitleaks.

## Not verified here

The root `tests/` suite ran 57 tests with 3 errors: `test_render_then_slice`,
`test_namespaced_cli_name_reaches_every_rendered_command` and `UpdateCompat`. They copy the
worktree, and this sandbox puts unreadable placeholders in it (`.mcp.json`, `.claude/*`). As a
substitute I rendered `pdca.toml.jinja` for the reviewer families codex, claude and other. Each
parses, and the uncommented key lands in `[leaves.reviewer]`. Check's T3 gate runs the real ones.

## For the human at sign-off

- **Tracker comment on #710**, before the accept (the brief's Supersedes): Fix 1 is met by
  effect, not by a blocked tool call; the "Done when" is met by tests (a)-(e); item 3 was done
  by #977. The PR description must say the same three things. The brief also asks you to confirm
  the approach again in §9.
- **Follow-up issue, not fixed here:** `publish._signoff_by` (`publish.py:1645`) and
  `gates._signoff_date` (`gates.py:162`) still scan the text without the quoting rule. If a §6
  note quotes a *filled-in* §9, the publish record names the person in the quote and the
  promotion hint sorts by its date (probe: `publish by: someone`, `gates date: 2020-01-01`,
  while the outcome is read correctly). It affects attribution and ordering, never state, and
  is about 3 lines in each file. Including it would have made 26 files; this instance's size
  limits are 25 files and 125 KB, and the patch is at 24 files and 124.9 KB.
- **Upgrade effect:** a bundle already in Check when an instance upgrades has no
  `check-reviewer.json`, so it gets the "cannot be told apart" row if it is re-assembled.
- **Still open, as the ADR says (#854):** a driver killed outright, a process the session leaves
  running, and who really approved a tick.
- **Leftovers of mine:** untracked scratch files in the worktree root (`edit_*.py`, `mutate.py`,
  `survey.py`, `probe_*`, `verify.log`, `__pycache__`), none of them in `patch.diff`. By mistake
  I also made one scratch directory outside the allowed roots, `$TMPDIR/pdca710/`, with one
  read-only survey script in it.
