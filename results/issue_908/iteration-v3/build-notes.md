# Build notes — issue 908 / do-exit-sets-aside-builder-planted-evidence (iteration 3)

Target: `eduralph/pdca-harness @ main`, built in the cycle worktree at `a36826c`
(`pdca-integrate: issue_864`, the stack base in `stack-base-tip`). Every `path:line`
below is in that worktree **with the patch applied**, unless it says "base". The patch
also applies cleanly to plain `origin/main` (`43b112c`): `git apply --cached --check`
passes on both, and the stack base touches none of the 15 files this patch changes.

Inputs: `brief.md` with its two carry-forward blocks. They point at `iteration-v2/`, so I
started from that attempt's `patch.diff` and read its `build-notes.md` and the C5 finding
text in its `SUMMARY.md` (the carry-forward quotes the finding but not the probe
sequence). I read `deferred-findings.json` only to avoid making a deferred item worse.
Nothing else from other cycles.

## What this round fixes

### 1. C5, part 1: a quarantine move could go through a link into a sibling bundle

The reviewer's sequence (real retries): attempt 1 swaps the held `sources/` for a link to
a sibling bundle and dies. The retry sweep files the link as `evidence-quarantine/sources`.
Attempt 2 rewrites the held `sources/check-gates.json` and `sources/SUMMARY.md`. The exit
sweep then filed those at `evidence-quarantine/sources/…`, which is through the stored
link, so they landed in the sibling's top level and the sibling read COMPLETE.

Fix: every path set aside goes **straight into** the quarantine directory under **one flat
name** (`_flat`, `provenance.py:402`: `/` → `%2F`, `%` → `%25`, cut to 200 bytes; the
record maps it back). No destination ever passes through a directory or link that came
from the builder (`provenance.py:712-737`, the move at `:722`). The quarantine directory
must be a real directory (`lstat`, `:719`), and the source's parents must be real
directories of the bundle (`_real_parents`, `:363`).

While self-reviewing I found three more ways the driver itself could write outside the
bundle, and closed them:

- **Restore through a hard link.** If the builder replaced a held file with a hard link
  to another bundle's file, and the sweep could neither move nor remove it, v2 wrote the
  held bytes back with `O_TRUNC`, into the sibling's file. Now a restore never writes over
  anything still at the path (`provenance.py:755-759`). `_write` always creates a fresh
  file and renames it onto the name (`:380-399`), so it never writes into what stands
  there.
- **The hold marker through a hard link.** v2's `_mark` opened the marker with `O_TRUNC`,
  so a planted hard link at `evidence-quarantine.hold` would get the sibling's file
  truncated and filled with the hold text. Now `_mark` only creates (`O_EXCL`,
  `provenance.py:188-198`). An existing marker is only updated by rename (`:824-830`).
- **The bundle directory itself swapped for a link.** If the builder moves its bundle away
  and leaves a link to a sibling at the path, every sweep path leads into the sibling: v2
  would set aside the sibling's `SUMMARY.md` and write this bundle's held files into it.
  The hold now records the directory's `(device, inode)` (`provenance.py:514`, `_ident`
  `:921`). A sweep that finds a different directory touches nothing, writes no record or
  hold, and stops the run with "do NOT run it on" (`:620-627`). This is listed as a
  residual in docs 04 (`docs/04-do.md:452`): the path then holds whatever the builder
  left.

### 2. C5, part 2: an unreadable file was left out of the hold

v2 stored `None` for a file it could not read before Do, and `_same` then treated it as
unchanged. The reviewer set `plan-advisory-plan-reviewer.md` to mode 000. The builder made
it writable, emptied the finding, and no line, record or §6 item appeared.

Fix, as the reviewer asked ("capture the original bytes … or fail closed when the hold is
incomplete; apply the same policy to initially unlistable directories"):

- The hold gives itself read permission for the moment and then puts the file's own bits
  back (`_read_held`, `provenance.py:342-355`). For a directory it lends read and search,
  and gives them back once everything inside has been read (`_scan(lend=True)` `:258-300`,
  `_give_back` `:303`, called at `:525-527`).
- If a file still cannot be read, or a directory listed, **the builder is not run**:
  `DoHold.__init__` raises `QuarantineError` before `leaves.do_build` (`:528-535`). The
  bundle stays PLANNED, with nothing changed (tested by listing plus bytes).
- **Permissions are held and put back.** This goes beyond the reviewer's request, but the
  read-permission fix needs it. v2's compare step gave the owner read+write permanently,
  and that side effect was the only thing keeping a held file the builder `chmod 000`-ed
  readable afterwards. With the lend now temporary, that variant would reopen:
  `autoiterate.count` reads an unreadable `auto-iterate.json` as 0
  (base `autoiterate.py:228-234`), which resets the round budget. So the hold records each
  path's permission bits (`_Entry`, `:247`). The sweep compares the bits it listed (before
  it changed any) with the held ones (`:654`). At the end it puts every held path back
  to its held bits, deepest first (`_put_permissions_back`, `:774-801`, called at `:681`).
  A change the builder made is named; the sweep's own temporary widening goes back
  silently.
- Reads never block on a FIFO and never follow a link (`_open_read` `:174`, a regular-file
  check in `_read` `:322-339`).

### 3. The Test-file field switched off the hold for files already in the bundle

v2's `_do_owned_names` exempted every token of the Test-file field, plus each token's bare
name, from the hold. The token regex (base `brief.py:197`) picks up prose, so `… (reads the
notes.json fixture)` exempted the bundle's real `notes.json`.

Fix: the hold covers **every** file already in the bundle except the four Do outputs
(`patch.diff`, `build-notes.md`, `build.error.log`, `build.memory.jsonl`). That is
`_do_output` (`provenance.py:434`) used at `:519`, exactly the list the brief gives. A
Test-file token only gives the builder **new** paths (`new_is_do_owned`, `:543`), and only
source-code names: no owner holds it, it is not under `sources/` or `iteration-v*/`, and
its suffix is none the harness writes (`.json .jsonl .md .txt .log .diff …`,
`_HARNESS_SUFFIXES` `:104`, `_builder_test_name` `:443`). So a field that mentions
`notes.json` gives the builder neither the existing file nor a new one. A new top-level
`notes.json` would block the tracker re-fetch, because `leaves.ensure_notes` skips when one
exists (base `leaves.py:1356`). The docs claim the reviewer flagged
(`docs/04-do.md`, "held and put back like the rest") is now true, and it says so
explicitly.

The cost of the strict rule, measured: builders usually ship the test at the bundle's top
level by its bare name, and today's iterate archive only moves the token's exact path
(base `driver.py:518-522`). In this instance's `results/`, 91 of 141 bundles that name a
nested test path have the top-level copy. **58 of 89 iterated bundles still have one at
the top level now.** Under a strict hold, the rebuild writing its own copy would be
restored and flagged as tampering on most iterates. So the iterate archive now also moves
the attempt's top-level copy (`provenance.test_copies` `:482`; `driver.py:521-546`). It
never moves over the named path's own copy (`~2` suffix), and it reads the brief before an
iterate-plan moves it. A test file left by a *failed* Do and then re-run is still held: the
rebuild's change is set aside and named. The failed-Do report now says so when a test file
is among the residue (`leaves.py:2482-2487`), and docs 04 too (`docs/04-do.md:394-404`).

### 4. ADR-0003 was not amended

ADR-0003 is Accepted, and `docs-immutability.yml` allows exactly one edit to it: a
supersession stamp. The ADR index also has `supersession: index-only`, and
`adr_index.py` refuses to show an Accepted ADR as Superseded unless the successor is
accepted (`.github/docs-check/adr_index.py:219-224`). Only a maintainer accepts an ADR,
never an agent (`docs/design/adr/README.md`, step 6). So:

- New `docs/design/adr/0022-owned-file-bundle-state.md`, status Proposed,
  `supersedes: 0003`. It restates ADR-0003's decision and adds the ownership rule, the
  owner table and **the new state row** (`evidence-quarantine.hold` → BUILT, held). Its
  "Rejected" list includes a separate who-wrote-what store, which would break ADR-0003's
  no-second-record argument. Number 0022: the highest in the index is 0021, and none of the
  5 open PRs adds an ADR (`gh pr list`, checked).
- Index row added (`docs/design/adr/README.md:76`). ADR-0003's file and row are
  untouched; the row flips to `Superseded by 0022` when a maintainer accepts 0022.
- `template/PCDA/quality-cycle.md:68` gains the hold row in the shipped state table, and
  `:74-80` the ownership rule. `template/PCDA/quality-cycle/08-glossary.md:122` covers
  BUILT-while-held. Architecture 08 cites ADR-0022 (`08-crosscutting-concepts.md:20`).
  `state.py:129` notes that the hold is a file like the close marker.

## Everything the patch changes (15 files)

- `template/src/pdca_harness/provenance.py` (new): the routine. Entry points:
  `hold_do` `:958`, `reimage` `:966`, `restore_before_retry` `:974`, `builder_exited`
  `:998`, `hold_detail` `:1009`, `needs_human_items` `:1026`, `test_copies` `:482`.
  `DoHold.sweep` is at `:613`, `DoHold.finish` at `:899`.
- `state.py`: the owner table and the split lists, as in v2 (`ARTIFACT_OWNERS` `:260`,
  `owners_of` `:270`, `evidence_held` `:281`, the BUILT cap `:481`). Comments updated at
  `:129` and `:141-146`.
- `driver.py`: the hold around the builder (`:155`, touch point (a), base `driver.py:69-75`),
  the refusal on a held bundle (`:44`), and the archive of the top-level test copy
  (`:521-546`).
- `leaves.py`: the touch-point-(b) seams as in v2 (`:2504`, `:2562`, `:2574`, `:2600`) and
  the leftover-test advice (`:2482-2487`).
- `assemble.py:449` (the §6 item), `:1091` (one line per §6 row). `brief.py`:
  `STUB_TEST_FILE`.
- Docs: `docs/04-do.md:350-457` (section rewritten for all of the above),
  `docs/design/adr/0022-…` (new), the ADR index, architecture 05/06/08,
  `template/PCDA/quality-cycle.md`, `template/PCDA/quality-cycle/08-glossary.md`.

## Alternatives ruled out, with their cost

- **Exempt only the exact named test path when it already exists** (the reviewer's second
  option). It does not close the reviewer's own probe: `notes.json` *is* an exact token
  of that field (`brief.test_files` returns it), so the top-level `notes.json` stays
  exempt. Restricting to the first token is a guess about prose, and a first token
  `tests/fixtures/notes.json` would still exempt `notes.json` by bare name.
- **A driver record of which test files each Do wrote**, so the next hold could exempt
  exactly those. Every clean build would then add a file, which breaks the Success
  criterion's clean-build clause (pre-Do listing plus only Do-owned outputs, no record).
  Writing it into `loop-telemetry.json` instead changes a file the Cases say must "stay as
  written".
- **Strict hold without the archive change.** About 0 lines, but on this instance's own
  data it flags most iterates (58 of 89). See item 3.
- **Restore bytes only, not permissions.** About 30 fewer lines, but it reopens the
  `chmod 000 auto-iterate.json` budget reset (mutation M3 below shows the 3 cells that
  catch it).
- **Edit ADR-0003 in place.** CI's `docs-immutability` job rejects it.
- **Stamp ADR-0003 Superseded now.** `adr_index.py` rejects it while 0022 is Proposed.
- Still holding from earlier rounds: a hold registry keyed by bundle path instead of a new
  `do_build` argument (6 test sites swap `leaves.do_build` for a two-argument function),
  and fail-closed for every unowned new path instead of an allowlist.

## Not addressed — for the human

- **Deferred findings** (`deferred-findings.json`) are untouched policy questions: caches
  like `tests/__pycache__/` raise a tampering-worded §6 item, and the paid sizer runs
  before the hold. Item 3's suffix rule adds one case of the same kind: a builder that
  copies a `.json`/`.md`/`.txt` fixture named in the Test-file field into the bundle has it
  set aside and named. That is fail-closed, not silent.
- **Cost of the sweep:** each Do reads every file in the bundle twice (before and after the
  builder), and re-hashes the quarantine after each sweep that found something. A builder
  that plants a huge sparse file makes that slow, but not wrong. I did not cap it.
- Not re-verified on Python 3.11 (the target's floor): only 3.14 is installed here. A
  tokenizer scan found no 3.12+ syntax (no nested same-quote f-strings, no backslashes in
  f-string expressions). `BaseException.add_note` is 3.11. v2's 3.11 run covered the
  rest of the shape.

## Test — `template/tests/test_evidence_provenance.py` (53 tests)

It imports only modules that exist on base: `assemble, autoiterate, brief, driver, gates,
leaves, plan_policy, rubric, signoff, state, config`. New names are reached through
`getattr`. The quarantine lookup now reads the driver's record (`_quarantined`, `:223`),
because the layout is flat. New cells this round:

- `CommandModeDriverInputs.test_no_move_into_the_quarantine_passes_through_a_link_the_builder_left`
  (`:941`): the reviewer's sequence on real retry attempts, with a COMPLETE-able sibling.
- `UnreadableInputsAreHeldOrDoStops` (`:627`): the reviewer's mode-000 probe (real
  `chmod`, `skipIf` root); a file and a directory the driver cannot read (monkeypatched
  `_open_read` / `_list_dir`, so it also holds under a root runner) stop Do before the
  builder, with the bundle byte-identical; an unlistable `sources/`; a held budget made
  unreadable (`autoiterate.count` stays 2).
- `TheTestFieldHandsOverNoBundleFile` (`:741`): the reviewer's probe brief (prose names
  `notes.json`, plus `tests/fixtures/notes.json`) with an existing `notes.json` (restored)
  and without one (a new one is set aside); a leftover test file is held; an iterate
  archives the top-level copy and the rebuild flags nothing.
- `FailClosed` (`:1172`, `:1200`): hard links into a sibling with nothing movable; the
  bundle directory swapped for a link to a signed-off sibling.

## Refuting my own test (forced)

- **(a) Genuine red? Yes.** The project's C4 gate, run as configured
  (`PDCA_BUNDLE=… PDCA_WORKTREE=… ./engine/scripts/run-verify.sh` from the instance
  root): green leg `Ran 53 tests … OK`. Red leg (production hunks reverted, test kept)
  `Ran 53 tests … FAILED (failures=62)`, 0 errors, no `_FailedTest`, so the module loads.
  Verdict `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`. 46 of 53 cells
  fail on the red leg. The 6 that stay green are the unchanged-behaviour guards, which
  must pass both ways: clean stub build, the builder's own logs, close-disposition
  bundle, #369 resume, #341 declared dependency, clean command build. Per-fix mutation
  checks (`.cache/pdca-908-mut/mutate.py` in the worktree switches each fix off and runs
  the cells that should catch it, then restores the file byte for byte). Every one goes
  red:
  - M1 nested quarantine names
  - M2 no read permission lent
  - M2b hold not fail-closed
  - M3 permissions not put back
  - M4 v2's token exemption
  - M5 no top-level copy archived
  - M6 harness-suffixed token claimed
  - M7b restore writes in place through a hard link
  - M8 hold marker opened with `O_TRUNC`
  - M9 no bundle-identity check

  The restore guard alone (without M7b's `_write` change) does not go red, because
  `_write`'s rename also blocks it. Each layer is enough on its own.
- **(b) Production path? Yes.** Every behavioural cell calls the real `driver.advance`.
  The command-mode cells run the real `leaves.do_build` → `_do_build_command` →
  `_invoke_leaf_resilient` → a real subprocess builder with real transient retries. §6 is
  read through the real `assemble.collect_needs_human` after real Check beats. The
  iterate cell calls the real `driver._archive_iteration`. Monkeypatched only:
  `rubric._target_root` (a temp rubric), `leaves.time` (no backoff sleep), the sweep's own
  file primitives in the stuck and unreadable cells (as the brief prescribes:
  `_move`/`_grant_write`/`_remove`/`_mark`, plus the new `_open_read`/`_list_dir`), and
  `_HOLD_BYTES_MAX` in one cell.
- **(c) Fixture includes the fault? Yes.** The faults are on disk when the sweep runs: a
  real symlink from `sources` into a real sibling bundle, filed by a real earlier retry
  sweep; a real mode-000 file and directory (uid 1000 here, so the `skipIf(root)` cells
  ran); real hard links to a sibling's `brief.md` and `check-review.md`; the bundle
  directory really renamed and replaced by a link to a real COMPLETE sibling; and a real
  `notes.json` that the field's prose names.

## Suites and checks run (final tree)

- C4 (above): PASS. C5 (`run-prod-path.py`): "1 added driver-suite test(s) import the
  production package 'pdca_harness'".
- T3 (`engine/scripts/run-suite.sh`): root suite `Ran 52 tests … OK`; driver suite
  `Ran 3008 tests … OK (skipped=2)`. `test_check_resume.py`, `test_gate_logs.py` and
  `test_cycle_evidence.py` are unmodified and pass (37 tests run on their own).
- T2 and the CI docs checkers: `lint_docs: OK`, `render_site: link audit OK`,
  `docs_links: 633 relative links … 0 broken`, `adr_index: 15 ADRs, 0 problems`, and the
  checkers' own tests OK.
- Commit hooks: the target configures none (no pre-commit, ruff, flake8 or black config,
  no `core.hooksPath`, only sample hooks). I checked that no added Python line is over 100
  columns, that there is no trailing whitespace, and that there are no unused imports
  (AST scan).

## Residuals (stated, not closed — also in docs 04)

- A driver killed mid-beat after a plant (the hold lives in the driver's memory).
- A background writer the builder leaves running after it exits.
- A builder writing into a sibling bundle, or rewriting files outside its bundle that a
  later beat reads (`pdca.toml`, templates). Both need builder confinement (#710 item 3).
- A builder that moves its bundle directory away or puts something else at its path: the
  sweep touches nothing and the run stops with an error.
- A bundle the driver cannot write at all, not even the hold marker.

## Housekeeping

- The three new files are marked intent-to-add in the worktree index (`git add -N`) so
  `adr_index.py` (which reads `git ls-files`) and `git diff HEAD` see them. Nothing is
  committed.
- Working files are in the worktree's git-ignored `.cache/pdca-908-mut/`: the mutation
  script, gate logs, two site renders and two scratch index files. I left them for the
  harness to reclaim.

No external dependency beyond the base toolchain. Nothing to declare.
