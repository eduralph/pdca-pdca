# Build notes — issue 710 / signoff-session-cannot-grant-an-outcome (round 3)

Target: eduralph/pdca-harness @ main. The worktree base is `7a24f24`, not the brief's `3047b92`,
so the brief's line numbers are off by a few. "Base" lines are on `7a24f24`, "new" lines are on
the patched tree. Source files are in `template/src/pdca_harness/`, tests in `template/tests/`.
The patch is round 2's patch plus this round's edits: 24 files, 127,834 bytes.

**Please look at one thing first:** in one rare case the patch names the wrong signer in the
publish record. See "One case is slightly worse than before" near the end.

## What this round fixes

### 1. C5: a §10 note with a fence that nothing closes

I reproduced it on the round 2 code: a note that only quotes the §9 heading, in a fence that runs
to the end of the file, sent the summary aside.

- `signoff.py` new 99-145, `quoted_lines`: below §9, a block nothing closes now runs to the end of
  the file, as Markdown has it. A block opened above the driver's own §9 and not closed there
  quotes nothing, because it would hide that §9. The driver's own §9 is the last one standing
  directly under a `## 7.` and a `## 8.` heading (new 116-118).
- `signoff.py` new 453-493: the snapshot now holds, for each §9, the heading above it and the
  heading that ends it. A changed §9 is put back only between those same two headings.
  Otherwise its lines may belong to §10 or §6, and the file is moved aside whole.
- Tests: `test_signoff_session_outcome.py:382` (the reviewer's case, for three kinds of block),
  `:404` (a quoted, ticked §6 does not pass C6) and `:350` (§9 is never put back over another
  section's lines).

While testing this I found three more cases of the same defect in my own earlier version, and
fixed them:

- A stray fence in a §6 note paired with the first fence in §10 and hid §7 to §9. Test `:442`.
- A bundle signed under an older harness, with an open fence in its pasted review and a fenced
  §10 note, read as not signed. Test `:454`.
- A fence opened on a list line was missed, so its closing line was taken for an opening one.
  One of the samples in `:53-60` covers it.

### 2. T5: an earlier review's record passed for a new one

I reproduced this too. `leaves.py` new 6235-6237 now removes the old `check-reviewer.json` before
the reviewer starts. If the new record is then not written, there is none, and §6 says so. If the
old one cannot be removed, Check stops before the reviewer is started. Tests:
`test_reviewer_vendor_note.py:321` (the reviewer's exact scenario) and `:326`.

### 3. Doctor reads a builder rung as Do builds it

`doctor.py` new 336-348 resolves each rung with `leaves._leaf_from_spec`, as the finding asked. A
rung with `family = ""` now gets the WARN. A rung whose `family` is no string (`family = 3`) first
made doctor crash, which the base did not do; it now gets the WARN too. Test:
`test_doctor.py:1645`.

### 4. A review with no record names that as the cause

- `assemble.py` new 415-423: its own row, "no reviewer record goes with this review". It says that
  no configuration change clears it. The advice to set `family` stays only where a family really
  is unknown (new 428-433).
- `docs/10-upgrading-an-instance.md:117-120`: a bundle in flight across the upgrade gets this
  blocking row once.
- Test: `test_reviewer_vendor_note.py:267`.

### 5. One change nobody asked for: the Act ledger

`act.py` new 810-831. Round 2 dropped *every* quoted line from the Act ledger; the code review
noted it without asking for a change. With fix 1 it would have become worse: one unclosed fence
in §10 would have dropped all later Act notes without a word (I confirmed that). Now only a
quoted heading and what follows it in its block are skipped. Test:
`test_signoff_session_outcome.py:464`, third case.

### 6. Tests that could not fail

- **"Not folded" was never really checked.** A run folds only between two waves, and the batch
  fixture had one. It now has a second (`test_signoff_session_outcome.py:224-238`). Without the fix
  the forged bundles are now published and folded; with it, neither.
- The check that §9 really reads as before after the write, a summary that already had two §9s,
  and a decision left beside a forgery in a batch had no test. They have one now (`:290`, `:342`,
  `:487`).

The findings in `deferred-findings.json` are untouched, as the carry-forward asks.

## Every change, base → new

| File | Base | New | What |
|---|---|---|---|
| `signoff.py` | 74 | 75-147 | which lines are quoted |
| | 339, 368 | 412-414, 442-445 | `record` writes by position, not by finding §9's text |
| | 368 | 448-504 | snapshot, put-back, section list |
| | 410-423 | 546-547 | `_section_span` uses that list |
| `flow.py` | 141 | 142-236 | snapshot, put-back, move aside, hold |
| | 741 | 836-844 | single-issue call site (`try`/`finally`) |
| | 4310, 4322, 4323 | 4416, 4429-4430, 4432-4433 | batch call site |
| | 927 | 1031-1032 | a bundle not put back returns `HELD` before publish |
| | 232-233 | 327-328 | comment |
| `hold.py` | 71, 127, 144, 174, 221, 240, 323, 388, 589 | 72, 131, 149, 180, 228, 247, 331, 397, 602 | the run remembers that bundle |
| `cli.py` | 755 | 755-758 | and exits 1 |
| `leaves.py` | 6235-6238 | 6235-6284 | removes, writes and reads the record of who reviewed |
| | 6290, 6320, 6354 | 6336, 6367, 6401 | says whether a review was filed |
| | 6654-6664 | 6701-6712 | `_last_attempt`, split out |
| `assemble.py` | 18, 388, 420 | 18, 389-443, 476-481 | the §6 vendor row |
| | 617, 644 | 678, 706-719 | text pasted above §6 cannot stand in for §9 |
| `act.py` | 810, 813 | 811-814, 817-822 | see 5 above |
| `families.py` | 195 | 196-223 | the one vendor rule |
| `config.py` | 280, 744, 938 | 281-284, 749-756, 951 | the `same_family_reason` key |
| `doctor.py` | 301, 1115 | 302-351, 1166-1169 | the "reviewer vendor" row |
| `state.py` | 150, 165, 284 | 151-156, 172, 292 | registers `check-reviewer.json` |
| `template/pdca.toml.jinja` | 619, 697, 701 | 619-621, 700-701, 706-710 | the key; both comments the brief names |
| `docs/04-do.md` | 854 | 855 | one more file that holds Do back |
| `docs/05-check.md` | 766, 1513 | 767-798, 1546-1570 | the vendor rule; what the session leaves in §9 |
| `docs/08-…`, `docs/09-…` | 428; 170 | 429-433; 171-176 | the row; the key |
| `docs/10-upgrading-an-instance.md` | 108 | 109-121 | upgrade note |
| `docs/design/adr/` | README 80 | README 81, ADR 0025 (new) | `status: Proposed`, no `supersedes:` |
| `docs/design/architecture/` | 08: 95, 224; 10: 20, 22, 37 | 08: 95-98, 226-233; 10: same | §8.5, §8.10, Q1, Q3, R1 |

The doctor row has the shape of `doctor._posture` (base `doctor.py:283-299`), and the key is read as
`posture_reason` is (base `config.py:739-744`), as the brief asked.

## Alternatives ruled out

For fix 1:

- **Compare only the first §9.** An unquoted copy of §6 and §9 pasted into §10 would stay. C6 reads
  the last §6, so an accept could pass on the copy's ticks.
- **Make C6 read only the §6 above §9** (about 4 lines). On a summary an older harness assembled,
  with a pasted §6 and §9 in §5, C6 would read the pasted §6 and could pass.
- **Let an unclosed block run to the end everywhere.** One stray fence in a pasted review or in a
  §6 note would hide the real §6 and §9.
- **Take the last §9 under a `## 8.` as the driver's own.** In about 33,000 random signed
  summaries it believed a quoted example 546 times. Asking for `## 7.` as well removed all of them.
- **Always read the driver's own §9 instead of the first one that counts.** The base's `record`
  wrote into the first §9, so a bundle signed there would read as open again.
- **End a fence on a list line where its list item ends**, as Markdown does (about 6 lines). It
  would change 39 of 52,056 random cases, and in none of those 39 is an outcome believed.
- **Refuse whenever any heading changed.** A forgery plus one added heading would set the human's
  ticks aside for nothing.

For fix 2:

- **Keep the evidence inside `check-review.md`.** That rewrites a file the model wrote, whose last
  line must stay the completion marker.
- **Drop the digest now that the old record is removed.** A close note, an older harness or a
  hand can still write over the review. The digest is what notices.

For the put-back write:

- **Write it atomically** (about 7 lines). It fails in a bundle directory that is not writable
  while `SUMMARY.md` is. `record` and the other writers of the file use a plain write too.

The hook on `Edit`/`Write`, and a side record for `state.state`, are ruled out by the brief.

## Refute your own test (forced)

- **(a) Genuine red? Yes.** The project's `run-verify.sh` reverts the production hunks and puts
  them back: `C4 PASS — red without the fix, green with it`.
  - Without the fix, 25 of 27 session tests, 15 of 21 vendor-row tests and 6 of 7 new doctor tests
    fail. The other 9 guard behaviour that must not change, such as "a valid decision is recorded"
    and "no row for different families". Each of the 9 went red under at least one break.
  - On the final code I broke 93 behaviours one at a time (76 across the patch, 17 in the quoting
    rule). 92 turn a test red. The last one makes no difference: an unreadable §9 noted as "no
    §9" instead of "not known" ends in the same reassembly.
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
| `run-suite.sh`, driver suite | 4,262 tests; 2 do not pass (below) |
| `run-suite.sh`, root suite | 57 tests; 3 errors (below) |
| `run-docs-check.sh` (T2) | lint, site render and link audit clean |
| `adr_index.py`, `docs_links.py` | 18 ADRs, 0 problems; 750 links, 0 broken |
| `patch.diff` on the clean base, `git diff --check` | applies and reverses; clean |
| The commit hook's `gitleaks` scan, on each changed file | nothing found (8.21.2; the hook pins 8.30.1) |
| ADR-0004's file and its index row | unchanged |
| Every reader of the summary, base against new, over this instance's 716 summaries (read-only) | no difference |
| 60,000 random session notes, compared with a CommonMark parser | no outcome from a session survived |

More on those 60,000 notes:

- 52,056 were harmless. 52,017 of these were kept with the open §6 row still seen, and 29 were set
  aside. In 10 the note was kept but C6 missed the row, as it did on the base. All 10 need a fence
  opened on a list line and never closed, followed by another fenced example.
- C6 sees the open row in 18,838 cases where the base missed it. The opposite never happened.

The target has no formatter or linter, only the secret guard.

## Not verified here

Five tests cannot pass in this sandbox. None of them reaches a line of the patch before it fails:

- `test_render_then_slice`, `test_namespaced_cli_name_reaches_every_rendered_command` and
  `UpdateCompat` copy the worktree, and the sandbox puts an unreadable `.mcp.json` in it. So **the
  full render and the update test did not run here**. Instead I rendered `pdca.toml.jinja` for the
  nine pairs of claude, codex and other: each parses, and the uncommented key lands in
  `[leaves.reviewer]`. Check's T3 gate runs the real ones; they passed there in round 2.
- `test_publisher_gh_finds_no_login_in_the_os_keyring_either` needs a Unix socket, and
  `test_real_installed_copy_nests` needs an installed `bwrap` that is trusted.

## For the human at sign-off

- **One case is slightly worse than before.** `publish._signoff_by` (`publish.py:1645`) takes the
  first `- By / date:` line in the file, and `gates._signoff_date` (`gates.py:162`) the first
  "Check sign-off" section. Neither knows what a quote is.
  - If a §6 note quotes a *filled-in* §9 and the bundle is then accepted without `--by`, the
    publish record names the person in the quote. On the base it named the right one, only because
    `record` wrote over the quote.
  - Without a decision the base was much worse: the quote alone completed the bundle.
  - It affects a name in the publish record and a hint-only sort order, never state. None of the
    716 summaries here has a second such line.
  - The fix is about 10 lines, but in 2 more files and 2-3 KB. That makes 26 files and about
    127 KB, and this instance flags a patch at 25 files or 125 KB (this one: 24 files, 124.8 KB).
    I suggest a small follow-up issue. If you want it in this patch, say so in §9.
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
- **Two small side effects of the quoting rule.** A review that quotes a whole §7 to §9 in a fence
  shows that `## 9.` as `### 9.` in the copy in §5; `check-review.md` is not touched. And a bundle
  an older harness signed inside a *quoted* §9 would read as not signed. None of the 716 is one.
- **Still open, as the ADR says (#854):** a driver killed outright, or a second `^C` while it is
  putting §9 back; a process the session leaves running; who really approved a tick.

## What I left behind

- In the worktree root, untracked and not in the patch: scratch scripts, logs and private index
  files whose names start with `.edit_`, `.patch`, `.pdca-do-`, `.fuzz`, `.mutate`, `.guards`,
  `.probe_`, `.compare_`, `.readers.`, `.render_`, `.sample.`, `.gl.`, `.verify.`, `.suite.` and
  `.docs.`. `.probe_base/` is a copy of the base source, and `.probe_root/` holds one test config.
- By mistake, two things outside my allowed folders: a temporary folder for Python bytecode under
  `$TMPDIR` (from a `mktemp -d` in one test run), and a private index file, `pdca-do-index`, in the
  worktree's own git directory. Git does not use it. I have not removed either.
