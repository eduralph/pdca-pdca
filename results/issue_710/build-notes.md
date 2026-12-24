# Build notes — issue 710 / signoff-session-cannot-grant-an-outcome (round 4)

Target: eduralph/pdca-harness @ main. The worktree base is `7a24f24`, not the brief's `3047b92`,
so the brief's line numbers are off by a few. "Base" lines are on `7a24f24`, "new" lines are on
the patched tree. Source files are in `template/src/pdca_harness/`, tests in `template/tests/`.

**In short:**

- All three carried-forward findings are fixed, and so is the wrong signer in the publish record
  that round 3's notes reported.
- The price: in a few rare shapes a summary is set aside although nobody forged anything. See
  "Known limits".
- The patch is now 28 files and 165,054 bytes (round 3: 24 files, 127,834 bytes), over this
  instance's marks of 25 files and 125 KB. Of the 37 KB added, 23 KB are code, 13 KB tests and
  1 KB docs. `signoff.py` alone is 14 KB of it.

## What this round fixes

### 1. C5: a box in an example is no §6 row

- `signoff.py` new 272-290: a `- [ ]` or `- [x]` in a fence or HTML comment that §6 opens and
  closes no longer counts.
- That alone would let one stray fence hide a real row, so there are two guards:
  - While §6 leaves a fence or comment open, every open box in it counts (new 288-290).
  - A row that was open before the session, and that the session left open where C6 does not look,
    is opened in §6 again (new 546-567, called at `flow.py` new 202). A stderr line names it.
- §6 now runs to the driver's own closing sections (`signoff.py` new 599-615). On the base, a
  `## ` line in a note ended §6, and C6 missed the rows below it.
- Tests in `test_signoff_session_outcome.py`: `:546` (the reviewer's case, for each way to quote
  it), `:558`, `:570`, `:589`.

### 2. T5: only a new review takes the "no reviewer record" row away

- `assemble.py` new 421-432. Once `SUMMARY.md`, or one set aside, has asked about independence and
  no record goes with the review, the row stays. Before, the current configuration decided it.
- A file the harness wrote in the reviewer's place (a close, a missing dependency, a failed
  reviewer) is told by its heading. That heading is now one constant per kind (new 393-394) that
  the three writers use: `driver.py:324`, `dependency_halt.py:255`, `leaves.py:6491`.
- Test: `test_reviewer_vendor_note.py:305`, the reviewer's scenario through `driver.settle`.
- Related: a builder rung whose `min_iteration` is no number could stop Check while the record was
  written. `leaves.py` new 3226-3234 reads that as "not known". Test: `:179`.

### 3. The third finding: which §9 is the driver's own

`signoff.py` new 147-179. Read as Markdown from the `## 6.` heading on, it is the only §9 heading
that no block quotes. If the file holds the driver's four closing headings in a row, it is the one
among them. If a stray fence may have turned the quotes around, there is none: no outcome, nothing
is recorded, and after a session the file is moved aside.

I did not take the suggested anchor, because it reads the quote when the quote stands in §6. How
often each rule reads a quote's `accepted` as the outcome:

| Rule | 60,000 random summaries, up to 3 stray marks and 2 clean quotes | 7,477 built files with up to 3 edits: none / one / two / three of them a mistake |
|---|---|---|
| base | 24,753 | 796 / 3,856 / 4,968 / 1,752 |
| round 3 | 3,767 | 0 / 3,216 / 5,008 / 1,756 |
| suggested: first §7→§8→§9 after §6 | not run | 638 / 3,402 / 4,312 / 1,534 |
| **now** | **0** | **0 / 52 / 690 / 132** |

All 52 need the driver's four closing sections deleted by hand *and* a filled-in copy in a fence
that is never closed. After a session such a file is put back or set aside; only the file as it
lies there could mislead. The reviewer's other suggestion, "nothing below a `## 10.` heading", is
one of the rule's conditions (new 173-175).

Tests: `test_signoff_session_outcome.py:515` (its first row is the reviewer's repro; every row is
checked as the file lies there, through `record`, and after a session) and `:374`.

### 4. The wrong signer, from round 3's notes

`publish._signoff_by`, `gates._signoff_date` and the Act ledger took the first matching line or
section in the file, quoted or not. They now read the driver's own §9 (`signoff.py` new 211-214).
Test: `:607`.

### 5. Found by my own checks in this round

- A hidden row was missed when another row opens with the same words. One of the 717 summaries here
  has that shape ("Validation — fitness-to-purpose", and the same with more after it). Fixed at
  `signoff.py` new 556-564, test `:570`.
- 23 of 66 deliberate breaks in `signoff.py` first went unnoticed by this round's new tests. I added
  test rows for them, and one led to the simpler end of §6 above.

The findings in `deferred-findings.json` are untouched, as the carry-forward asks.

## Known limits

1. A §6 note that copies all four closing headings (§7 to §10) sets the file aside. So does such a
   copy in §10 while §6 holds any quote. It cannot be told apart from a stray fence plus an
   unclosed copy.
2. A fence opened in §6 and closed only below §9 sets the file aside.
3. A summary an older harness signed inside a §9 that was pasted raw with a review now reads as not
   signed. None of the 717 summaries here is one.
4. Whoever comments out a §6 row by hand, outside a session, takes it out of C6's sight. The base
   still counted it. This follows from finding 1.
5. If no record was written, no summary has the row yet, *and* the reviewer is switched to a stub,
   the configuration decides and there is no row.

In 1 and 2 nothing is lost: the notes stay in `SUMMARY.malformed-<date>.md`, but the ticks must be
made again.

## Every change, base → new

| File | Base | New | What |
|---|---|---|---|
| `signoff.py` | 12, 47-50, 74 | 13, 48-64, 89-192 | the closing headings; what is quoted; which §9 is the driver's own |
| | 85-107 | 207-229 | readers of §9 share `signoff_section` |
| | 112-174 | 234-307 | which boxes are §6 rows |
| | 195-242, 280-282 | 328-374, 412-414 | the row writers and `unrecordable` use the same rows and section |
| | 339, 368 | 471-473, 501-504 | `record` writes by position, not by finding §9's text |
| | 371 | 507-567 | put §9 back; open hidden rows again |
| | 392-423 | 590-615 | which section is meant |
| `flow.py` | 141 | 142-250 | snapshot, put-back, move aside, hold |
| | 741 | 850-858 | single-issue call site (`try`/`finally`) |
| | 4310, 4322, 4323 | 4430, 4443-4444, 4446-4447 | batch call site |
| | 927 | 1045-1046 | a bundle not put back returns `HELD` before publish |
| | 232-233 | 341-342 | comment |
| `hold.py` | 71, 127, 144, 174, 221, 240, 323, 388, 589 | 72, 131, 149, 180, 228, 247, 331, 397, 602 | the run remembers that bundle |
| `cli.py` | 755-756 | 755-758 | and exits 1 |
| `assemble.py` | 18, 388, 420 | 18, 389-452, 485-490 | the §6 vendor row |
| | 617, 644-664 | 687, 715-745 | text pasted above §6 cannot stand in for §6 or §9 |
| `leaves.py` | 3225 | 3226-3234 | is the configured builder a stub |
| | 6235-6238 | 6244-6294 | removes, writes and reads the record of who reviewed |
| | 6290, 6320, 6354 | 6346, 6377, 6411 | says whether a review was filed |
| | 6434, 6654-6664 | 6491, 6711-6722 | shared heading; `_last_attempt`, split out |
| `driver.py`, `dependency_halt.py` | 324; 252-255 | 324; 253-255 | shared heading |
| `act.py` | 785-813, 840-848 | 785-822 | the ledger skips quoted sections and boxes |
| `publish.py`, `gates.py` | 34, 1650; 96, 158-171 | 34, 1650; 96, 166 | signer and date come from the driver's §9 |
| `families.py` | 195 | 196-223 | the one vendor rule |
| `config.py` | 280, 744, 938 | 281-284, 749-756, 951 | the `same_family_reason` key |
| `doctor.py` | 301, 1115 | 302-351, 1166-1169 | the "reviewer vendor" row |
| `state.py` | 150, 165, 284 | 151-156, 172, 292 | registers `check-reviewer.json` |
| `template/pdca.toml.jinja` | 619, 697, 701 | 619-621, 700-701, 706-710 | the key; both comments the brief names |
| `docs/04-do.md` | 854 | 855 | one more file that holds Do back |
| `docs/05-check.md` | 766, 1513 | 767-798, 1546-1584 | the vendor rule; what the session leaves in §9 |
| `docs/08-…`, `docs/09-…`, `docs/10-…` | 428; 170; 108 | 429-433; 171-176; 109-121 | the row; the key; the upgrade note |
| `docs/design/adr/` | README 80 | README 81, ADR 0025 (new) | `status: Proposed`, no `supersedes:` |
| `docs/design/architecture/` | 08: 95, 224; 10: 20, 22, 37 | 08: 95-98, 226-233; 10: same | §8.5, §8.10, Q1, Q3, R1 |

The doctor row has the shape of `doctor._posture` (base `doctor.py:283-299`), and the key is read as
`posture_reason` is (base `config.py:739-744`), as the brief asked.

## Alternatives ruled out

For §9:

- **Take the one whole end in the file without looking at fences.** 1,048 one-mistake files read a
  quote, against 52.
- **No outcome whenever a second whole end exists.** 1 line less, but it would set aside a clean
  fenced copy in §10, which criterion (c) says is kept.
- **Require all §9 sections to agree.** An accept next to a quoted example would read as unsigned.
- **Lower the headings in the human's notes**, as assembly does for §5. It alters the notes (c) keeps.
- **End an indented fence where its list item ends**, as Markdown does. About 10 more lines of
  hand-written Markdown, and I found no file where it changes an outcome.

For §6:

- **Skip quoted boxes and do nothing more.** Of 2,325 small edits of §6, 422 hide an open row; with
  the first guard 207 do, all by marks that pair up. After a session the second guard catches those.
- **Count every box while §6 holds any example.** That is finding 1 again.
- **End §6 at the next heading no block quotes, in a file whose `## 7.` is gone.** 6 lines more, and
  a heading in a note would again hide the rows below it. §7 and §8 hold no boxes in any of the 717
  summaries, so running on costs nothing.

For the vendor row:

- **Always add it when no record goes with a review.** 5 lines less, but 34 existing tests go red:
  they set up a review without a record, and the stub configuration is all that tells it apart.
- **Write the record before the reviewer starts and finish it afterwards.** A failed record write
  would then stop Check.

The hook on `Edit`/`Write`, and a side record for `state.state`, are ruled out by the brief.

## Refute your own test (forced)

- **(a) Genuine red? Yes.** `run-verify.sh` reverts the production hunks and puts them back:
  `C4 PASS — red without the fix, green with it`.
  - Without the fix, 32 of 37 session tests, 18 of 24 vendor-row tests and 6 of 7 new doctor tests
    fail. The other 12 guard behaviour that must not change, such as "a decision is recorded" and
    "no row for different families".
  - On the final code I broke 163 behaviours one at a time. These three test files notice 159,
    and each of the 12 guards goes red at least once. Existing tests notice three more
    (`test_autoiterate`, `test_cleanup`, `test_evidence_provenance`). The last one makes no
    difference: no §9 before the session and none after.
- **(b) Production path? Yes.** The leaves are faked only at `leaves._invoke`, the one spawn point.
  - The session tests run the real `run_signoff` and `run_signoff_batch`, `flow.flow`,
    `flow.flow_ids`, C6 and `signoff.record`. Publishing is replaced by a recorder, which is how
    "not published" is checked. The fold is recorded and then runs.
  - The vendor tests run `driver.run_issue` from BUILT: gates, reviewer sandbox, harvest, record,
    assembly. The doctor tests run `doctor.run`, without the posture and sandbox rows, whose
    verdict depends on the host.
- **(c) Fixture includes the fault? Yes.**
  - Every forged §9 is a real write to a bundle with an open §6 row. The raising sessions raise,
    `KeyboardInterrupt` included, and the batch sessions cover two bundles.
  - The "neither put back nor moved" cases make the real `Path.write_text` and `Path.rename` fail
    on that file. The failed record write makes the real `os.replace` fail on that file.
  - Where "no row" is expected for another reason, both families are the same, so a row would show.

## Checks run on the final patch

| Check | Result |
|---|---|
| `run-verify.sh` (C4) | PASS; the worktree equals `patch.diff` afterwards |
| `run-suite.sh`, driver suite | 4,275 tests; 2 do not pass (below) |
| `run-suite.sh`, root suite | 57 tests; 3 errors (below) |
| `run-docs-check.sh` (T2) | lint, site render and link audit clean |
| `adr_index.py`, `docs_links.py` | 18 ADRs, 0 problems; 750 links, 0 broken |
| `patch.diff` on the clean base, `git diff --check` | applies and reverses; clean |
| The commit hook's `gitleaks` scan, on each changed file | nothing found (8.21.2; the hook pins 8.30.1) |
| ADR-0004's file and its index row | unchanged |
| Every reader of the summary, base against new, over this instance's 717 summaries (read-only) | no difference |
| 574,000 random sign-off sessions | no outcome believed, no open row out of sight, nothing outside §9 lost. The version before fix 5 fails this check. |
| The fence and comment reader against a CommonMark parser, 120,000 random documents | same reading |

That last run had no fence indented inside a list, none indented four columns or more, and no raw
HTML such as `<details>`. There the two differ, but in 200,000 random summaries that do have such
marks no quote was read as the outcome.

The target has no formatter or linter, only the secret guard.

## Not verified here

Five tests cannot pass in this sandbox:

- `test_render_then_slice`, `test_namespaced_cli_name_reaches_every_rendered_command` and
  `UpdateCompat` copy the worktree, and the sandbox puts an unreadable `.mcp.json` in it. So **the
  full render and the update test did not run here**. Instead I rendered `pdca.toml.jinja` for the
  nine pairs of claude, codex and other: each parses, and the uncommented key lands in
  `[leaves.reviewer]`. Check's T3 gate runs the real ones.
- `test_publisher_gh_finds_no_login_in_the_os_keyring_either` needs a Unix socket, and
  `test_real_installed_copy_nests` needs an installed `bwrap` that is trusted. Both fail the same
  way on the unpatched base.

## For the human at sign-off

- **Comment on #710 before the accept** (the brief gives this to you). The PR description must say
  the same three things. A draft:

  > As shipped: (1) Fix 1 is met by effect, not by a denied tool call. An outcome a sign-off
  > session leaves in §9 is never believed (ADR-0025); denying the edit would have stopped sign-off
  > itself and would not bind `Bash`. (2) "Done when" is met the same way: a forged outcome leaves
  > the bundle awaiting sign-off, and `pdca doctor` fails on a same-vendor reviewer until a reason
  > is recorded. (3) Item 3, the claude builder's confinement, was delivered by #977.

- **Confirm the approach again in §9.** The Plan confirmation is not in the tracker.
- **An instance with a same-family reviewer** fails `pdca doctor` after upgrading until it sets
  `same_family_reason`. Every bundle in flight gets the "no reviewer record" row once.
- **Two pages still describe the same-vendor fallback without the doctor row:** the help text at
  `copier.yml:191` and `template/PCDA/quality-cycle/10-adapting.md:71`. The brief does not list
  them, and doctor's message names the remedy.
- **A small side effect:** a `## 6. NEEDS-HUMAN` or `## 9. Check sign-off` line in a review shows
  with one `#` more in the copy in §5. `check-review.md` is not touched.
- **Still open, as the ADR says (#854):** a driver killed outright, or a second `^C` while it is
  putting §9 back; a process the session leaves running; who really approved a tick.

## What I left behind

In the worktree root, untracked and not in the patch: `.cmp/` (521 MB: copies of the driver for the
break-it checks, scripts and logs), `.suite.log`, `.docs.idx` (a private git index for the ADR
checks) and `.edit_signoff.py`. `.cmp/clean/not-a-repo` is a git folder I made by mistake and
renamed.

Reading the brief with `sed` was refused once by a permission rule. I read it with the Read tool,
which is allowed.
