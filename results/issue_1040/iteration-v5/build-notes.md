# Build notes — issue 1040 / settled-round-gate-rows (iteration 5)

Target: `eduralph/pdca-harness` @ `main` (`origin/main` = `ff0cedb`, the worktree's HEAD). `S` =
`template/src/pdca_harness`. Every `path:line` below is on `ff0cedb`: for an added function it is the
line its hunk attaches to. Planning artifact: the brief is itself the design proposal (no separate
ADR). Patch: 18 tracked files plus the new 675-line test (19 files, +1392 −66), a 115,762-byte
`patch.diff`. The previous attempt was 97 KB and the size backstop is at 125 KB.

## Starting point and what this round changes

The carry-forward names the previous attempt (`iteration-v4/`), whose design is the brief's (pin,
don't detect). Its findings are implementation-level, so this round starts from that patch, which
applies cleanly to `ff0cedb`. It re-ran 16/16 green before any change. Every finding is fixed below.
For each code fix, some leg turns red when that one fix is reverted (the mutation table in Forced
refutation), and the legs for what v4 lacked are red on v4's code too. The P3 contract-text fix is
prose, so no leg covers it.

### C5 / adversary P2 / code-review #1: the bytes both passes consume are bound to the record

The rows read `$PDCA_BUNDLE/patch.diff` themselves (the per-fix verifier re-applies it, by the
shipped contract), and in lane mode the tree is built from `check-settle.patch`. The invariant is
now: every row of both passes ran while `patch.diff` hashed to the digest the round recorded, and a
lane was built only from a snapshot hashing to that digest.

- **Pass B, before anything runs.** `gates.run_settled` returns the record untouched (rows stay
  `pending`) while `gates.snapshot_mismatch(d)` is set. `driver.settle` checks the same before it
  writes the marker, so a refused settle touches no file (`S/driver.py:215`, `settle`). This is the
  adversary's fix, placed where both callers get it.
- **Pass B, lane rebuild.** The `snapshot.is_file()` check was replaced by
  `merged.patch_hash(d, SETTLE_PATCH) != pin["patch_sha256"]` → `WorktreeError`. That is the
  brief's "missing or unreadable snapshot" (tree cannot be built): the `worktree-mismatch` row plus
  `unverifiable` rows (`S/gates.py:380-391` pattern). It is lane-only, because in no-tree mode the
  brief forbids turning pending rows `unverifiable` and nothing reads the snapshot there. This is
  code-review #1, as suggested.
- **Pass B, after the rows ran.** If `patch.diff` changed while they ran, their results are
  discarded unspliced and the rows stay `pending` (a stderr line says so). This keeps the brief's
  all-or-nothing splice.
- **Pass A, after the rows ran.** `run_gates` (`S/gates.py:194-203`) compares `patch.diff` with the
  recorded digest once `_run_checks` returns. On a mismatch it records `patch_sha256: null`, so the
  round attests no one patch. `snapshot_mismatch` then never matches (`merged._is_this_patch(d,
  None)` is False, `S/merged.py:296`), and its message offers iterate-do only. Copying the snapshot
  back cannot clear it, because some row may have read the other bytes.
- **`snapshot_mismatch` wording.** It offers "copy `check-settle.patch` back" only while the snapshot
  still hashes to the recorded digest. Otherwise copying it would not help, so only iterate-do is
  offered.
- **`cli._settle_backstop`** (after `S/cli.py:572`). It no longer settles before checking the bytes:
  `unsettled and snapshot_mismatch is None` gates the claim and the settle. With a mismatch it takes
  no claim and runs nothing, as the brief's (d′) rule already did for the nothing-pending case. It
  then prints every `gates.settle_blockers(d)` entry, each with its remedy. If any remain it returns
  False, and `pdca run` exits 1 (`S/cli.py:564`). The wave's settle step (after `S/flow.py:4182`)
  prints the same blockers when a bundle is not settled.

### T5: a torn splice cannot strand the bundle

- `gates._finalize` (`S/gates.py:949-950`) writes `check-gates.md`, then `check-gates.json`, each
  through a temp sibling and `os.replace`. The temp file is removed if anything raises. This mirrors
  `autoiterate._write_ledger` (`S/autoiterate.py:292-299`), so a write that dies leaves the previous
  record whole. JSON goes last so it is the commit point. A death between the two leaves a newer
  `.md` beside an older JSON with the rows still `pending`, and the resume rewrites both.
- `driver.settle` does not assemble when `run_settled` returns `None` (unreadable record). Before,
  this was the `JSONDecodeError` the reviewer hit at `assemble.py:577`. That line number is on the
  patched file. On `ff0cedb` it is `S/assemble.py:572`, the `json.loads` of `check-gates.json` in
  `assemble_summary`. Now `settle` returns False and keeps the marker. The "cannot be read" blocker
  in `settle_blockers` now names its remedy (iterate-do).
- The change applies to every `_finalize` writer (one helper, not a Pass-B-only path). The bytes are
  unchanged, so "a Pass A that defers nothing is byte-for-byte today's path" still holds for the
  record's content.

### P3: the base-ref contract text

The brief requires that, in a deferring round, every `verifies_base` row (the every-round C4 row
too) gets a commit id. These texts said otherwise:

- `template/engine/scripts/run-verify.sh:19-21` (skeleton contract);
- `template/PCDA/quality-cycle/10-adapting.md:79` (template-native, "re-edit here");
- docs/05's "The shipped `run-verify.sh` resets to either" (false: the skeleton resets nothing);
- `docs/08-command-reference.md:518` (the base-ladder paragraph).

Each now says a ref, or the commit id in a deferring round, used as-is. The only skeleton-wording
assertion (`template/tests/test_verify_base.py:421-424`, the "Resolve as:" ladder line) is untouched.
That assertion binds the template checkout only (#507).

### P3: the post-Pass-B re-decision has a leg that can fail

`test_a_a_settled_gating_fail_is_decided_again_before_any_session` makes the settled row GATING
(`confirm_fail = false`), failing while no attempt is archived. Expected: one rebuild, runs `0, 1`,
the archived row `fail`, and every sign-off session sees the row `pass`. With the re-decision
replaced by `elif False and …` (the adversary's mutant), the first session sees `fail` and the leg
is red.

### Code-review #2: a bad `rounds` value is named on every Check

`run_gates` calls `_settled_ids(cfg)` on every call and passes its result only when deferring. This
covers `pdca run`, `pdca gates` (`S/cli.py:1210`, in `_gates`) and an auto-iterate-off wave. Leg (g)
now also asserts the warning under `driver.run_issue`. `docs/09-configuration-reference.md` ("with a
warning") is now true as written.

## The patch as a whole (unchanged from iteration-v4 except where noted above)

- **Row key.** `gates._settled_ids` (after `S/gates.py:203`) reads `rounds` trimmed and
  case-insensitively. Absent or `"every"` means every round. Anything else, a non-string, or a
  `"settled"` row whose `id` is empty or shared also runs every round, with a stderr line naming the
  row (the `confirm_gating_fail` pattern, `S/config.py:620-624`). `host_ci` rows are never read.
- **Who defers.** Only `flow._drive_wave` with `cfg.auto_iterate`. It does so through the
  runtime-only `Config.defer_settled_rows` (`S/config.py:354`, `field(init=False, …)`, so no TOML
  key reaches it), set around `_build_all` (`S/flow.py:4171`) in `try/finally` and read once by
  `driver.advance` (`S/driver.py:105`). No path in `S/` copies `cfg`.
- **Pass A pin.** `_run_checks` (`S/gates.py:348-449`) snapshots `patch.diff` to
  `check-settle.patch` and builds the tree from it via `worktree.for_gate(..., patch_file=,
  record=)`. The recorded lane base is the commit `rebuild_for_gate` / `_overflow_create` resolved
  themselves, after their own fetch (`S/worktree.py:943-1053`, `:1406-1441`, `:1511-1563`). The
  verifier ladder ref is resolved once, after the tree is built (`_base_ladder` factored out of
  `S/gates.py:568-581`, plus the new `worktree.commit_of`), and exported as the commit id in both
  passes. `pending` rows are built with `_row(...)` as the host-CI row is (`S/gates.py:426-436`).
- **Pass B.** `gates.run_settled` runs only the pending ids, with `confirm=True` and without
  clearing `gate-logs/`, and splices them in one `_finalize`. It then applies the binding above.
- **Roll-up / render / prompt.** A gating `pending` row makes `overall` `unverifiable`
  (`S/gates.py:942-946`). `render_md` (`S/gates.py:1035-1037`) shows `NOT RUN — scheduled …`. The
  prompt sentence sits beside the `deferred` one (`S/leaves.py:7837`).
- **Settle + marker.** `driver.settle`, described above. Both files are in
  `state.DOWNSTREAM_OF_BRIEF` (`S/state.py:181`) and owned by Check (`S/state.py:260,269`).
- **Wave.** Decision 1 is unchanged. The settle step sits outside `if cfg.auto_iterate:`, under
  `_isolate`. A re-decision follows only with auto-iterate on. The bundle goes into a run-scoped
  no-retry set, and unsettled bundles are filtered out of the sign-off list (`S/flow.py:4183-4186`).
- **Accept guard.** `flow.accept_blockers` (`S/flow.py:257-280`; the change replaces its return at
  `:280`) writes each `gates.settle_blockers` entry into §6 with `signoff.ensure_needs_human_item`,
  as the ledger row does at `:276-279`. It returns each entry as a blocker whether its §6 row is
  open or ticked, so no tick waives one.
- **§6 / §5.** `assemble._pending_items`: one no-verdict HUMAN item per `pending` row
  (`S/assemble.py:425`). `_unverifiable_items` and `_failed_gating_items` are untouched. §5 gets one
  note line only when a settled row is not green.
- **Docs.**
  - `docs/05-check.md:584`: the Settled rows section, now with the byte-binding paragraph;
  - `docs/07-crosscutting.md:603`;
  - `docs/08-command-reference.md:117`, `:518`;
  - `docs/09-configuration-reference.md:228`;
  - the `template/pdca.toml.jinja:1150` comment (no row opts in);
  - `S/drive_claim.py:46-47`.

## Rejected alternatives (with cost)

- **Point rows at the snapshot instead of verifying `patch.diff`** (e.g. a new `$PDCA_PATCH`
  export). This would change the row contract every instance's verify script was written against
  (`template/engine/scripts/run-verify.sh` reads `$PDCA_BUNDLE/patch.diff`). Every instance would
  have to edit its gate scripts before the guarantee held. Verifying costs 3 digest compares and
  about 12 lines.
- **Treat a tampered snapshot as "tree cannot be built" in no-tree mode too.** Rejected: the brief
  says no-tree mode "never turns pending rows `unverifiable`", and nothing reads the snapshot there.
  The accept guard compares `patch.diff` with the recorded digest, not with the snapshot file, so a
  tampered snapshot cannot open accept.
- **Atomic write only in Pass B's splice.** This needs a second writer next to `_finalize` (about
  10 duplicated lines), and Pass A's torn record (unreadable while `check-settle.patch` exists)
  would still refuse accept with no resume. One helper fixes both.
- **Code-review P3 (reuse): share the tree set-up of `_run_checks` and `run_settled`** through a
  context manager. Not done: it re-indents `_run_checks`' row loop (`S/gates.py:393-447`, about 55
  existing lines) inside a `with` to remove about 12 lines from `run_settled`. That is net more
  churn in pre-existing code. Follow-up candidate.
- **Code-review efficiency note (do not defer once the bundle's auto-iterate budget is spent).** Not
  done. The brief's "Who defers" keys deferral on `cfg.auto_iterate` alone, and with
  `max_auto_iters` reached the handed-over round would carry no `check-settle.patch`, against
  leg (c). Parallel Pass B is out of scope per the brief. Follow-up candidate.
- **Settling in `run_issue`, drift detection, a SUMMARY hold, a phased marker, a reviewer re-run,
  `_size_backstop` in Pass B.** All excluded by the brief's re-plan delta, and not attempted.

## Verification (the project's runners, each under `timeout`)

I ran the instance's gate rows (`pdca.toml:760-798`) through their own wrappers. `PDCA_WORKTREE`
was the worktree. `PDCA_BUNDLE` was a scratch bundle under the worktree's untracked
`.pdca-scratch/`, holding exactly this `patch.diff` (`cmp`-checked) and the brief.

The last edit was test-only (guard (e), see the mutation note under (a)). These were re-run after
it: C4, C5, the module, T3's driver leg, the root leg's `tests.test_render_and_run` and the hook
checks. The docs gates ran after the last docs edit.

- **C4-verify** (`engine/scripts/run-verify.sh`, gating):
  - green leg: `Ran 21 … OK`;
  - red leg (production hunks reverted, the test kept): `Ran 21 … FAILED (failures=21)`, which is
    18 of the 21 methods; the 3 guards are green by design, see (a) below;
  - `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`, with no `_FailedTest`;
  - the worktree's `git diff` had the same sha256 before and after.
- **C5-prod-path** (`run-prod-path.py`): `1 added driver-suite test(s) import the production
  package 'pdca_harness'`.
- **T2-docs** (`run-docs-check.sh`) and **host-ci-docs** (`run-host-ci.sh`, cwd = the patched
  worktree): docs lint clean; site render (76 pages) and link audit clean. The target CI's own
  checkers, run from `ff0cedb`'s copies the way `.github/workflows/docs-check.yml:53-78` runs them,
  agree: `docs_links: 674 relative links in 82 Markdown files, 0 broken` and `adr_index: 16 ADRs,
  0 problems`.
- **T3-suite, driver leg** (`cd template && PYTHONPATH=src python -m unittest discover -s tests`,
  the command `run-suite.sh` runs, with the instance `.venv` python): `Ran 3931`,
  `FAILED (failures=1, errors=1, skipped=18)`. Both non-passing tests are environmental. The patch
  changes neither test file, and both fail the same way with `PYTHONPATH` pointed at `ff0cedb`'s src:
  - `test_leaf_workspace_admission…test_publisher_gh_finds_no_login_in_the_os_keyring_either`:
    `PermissionError: [Errno 1] Operation not permitted` (a socket, in this sandbox);
  - `test_leaf_sandbox_install…test_real_installed_copy_nests`: the installed
    `/usr/local/lib/pdca-harness/sandbox-bin/bwrap` "exists but the leaf rule does not trust it".
- **T3-suite, root leg.** Its render tests copy the working tree. This worktree also holds my
  untracked `.pdca-scratch/` and the sandbox's placeholder files (`.mcp.json`, `.claude/*`), so I
  ran this leg in a clean clone of `ff0cedb` with the patch applied and tags fetched. That is the
  tree the lane builds at Check.
  - `python -m tests.run_root_suite` (`discover -s tests` plus the evidence check that
    `render-check.yml:44-47` uses): 52 ran, 1 FAIL (`test_render_then_slice`).
    `test_update_compat` passed. This run predates the last two edits, both to the test file only.
  - `tests.test_render_and_run`, re-run on the final files: the rendered project's suite ran 3931
    tests, `FAILED (failures=2, errors=1, skipped=30)`.
  - The same command on an unpatched clone of `ff0cedb` ran 3910 tests and failed with the same
    three ids: the two above plus `test_flow_slice…test_no_pdca_toml_is_clean_error_not_traceback`.
    That one is environmental too: in that subprocess, with `/tmp` unwritable and no `TMPDIR`,
    `tempfile` falls back to the rendered project root, which holds a `pdca.toml`.
  - So the 21 new tests run and pass in the rendered project, and nothing else changes.
- **T4-contribution**: not applicable at Do. It lints the publisher's artifacts and declares
  `PDCA-DEFERRED` at Check.
- **The module alone** (`cd template && PYTHONPATH=src timeout 600 python3 -m unittest
  tests.test_settled_rounds`): `Ran 21 … OK`.
- **Commit hooks** (`.pre-commit-config.yaml`). The target configures no formatter or linter.
  - `forbid-machine-local-files`: none of the 19 paths matches its pattern.
  - gitleaks: I used the hook's pinned build (rev `83d9cd6…` = v8.30.1, already built in the
    pre-commit cache), run as `gitleaks stdin --no-banner --redact --ignore-gitleaks-allow`. It
    scanned every touched file's full final content (what the staged-blobs hook scans) and the
    diff, with no finding.
  - Also checked: no added `.py` line is over 100 chars; no added line has trailing whitespace;
    all 12 touched Python files parse; `bash -n` passes on `run-verify.sh`; the patch holds no
    absolute home path.
  - `patch.diff` applies to `ff0cedb` (`git apply --cached --check`). It is byte-identical to the
    worktree's diff plus the new test file.
- **Not built:** nothing was committed, pushed or opened as a PR. No external dependency beyond
  the brief's was needed.

## Forced refutation

**(a) Genuine red? Yes.** There are three independent reverts, all run on the final test file:

- **The fix reverted (C4's red leg).** Only the production hunks are removed, and the module runs
  on `ff0cedb`'s code: `FAILED (failures=21)`. Subtests count separately, so that is 21 failure
  records across 18 of the 21 test methods.
  - The legs import only names that exist on `ff0cedb`. New values are spelled as literals
    (`"pending"`, `"settled"`, `"check-settle.patch"`, `"check-settle.inprogress"`), so a leg
    fails on its assertions, not at import.
  - The 3 methods green there are the brief's guards, each asserting a path must NOT defer:
    - (a′) the single-bundle `flow.flow` loop;
    - (e) `pdca run`, now also right after a deferring wave in the same process;
    - (e′) a wave with auto-iterate off.
  - `ff0cedb` already behaves that way, so those 3 are green with and without the fix by design.
    What binds them is that a fix deferring on those paths turns them red: mutants G1–G3 below.
- **The previous attempt's production code** (`iteration-v4/patch.diff` applied, this test in place
  of its own): `Ran 21, FAILED (failures=5, errors=1)`. The red legs are exactly the ones this
  round added for its findings:
  - `test_i1_pdca_run_resumes_a_run_that_died_writing_its_record` (error: the `JSONDecodeError`);
  - `test_h_a_snapshot_that_is_not_the_recorded_bytes_is_never_built`;
  - `test_d_prime_bytes_that_change_while_the_rows_run_are_attested_by_none`, both `pass_='A'` and
    `pass_='B'`;
  - `test_d_prime_rows_still_owed_never_settle_on_other_bytes`;
  - `test_g_a_rounds_value_that_cannot_be_read_runs_every_round` (its `driver.run_issue` half).

  The other 16 methods are green there: the 15 inherited legs v4's own test had (all but (g)) and
  `test_a_a`, because v4 already re-decided after Pass B. Mutant R below binds `test_a_a`.
- **One mechanism at a time (mutation).** The mutation harness is scratch, not in the patch. It
  copies the patched src, disables one mechanism by an exact textual replacement (asserted to occur
  exactly once), and runs the module. Each mutant turns red only the legs that bind it:

  | Mutant | Mechanism disabled | Legs red |
  |---|---|---|
  | R | post-Pass-B re-decision (`elif False and _isolate(…)`) | `test_a_a` |
  | A | Pass A post-check in `run_gates` | `test_d_prime_bytes…` (`pass_='A'`) |
  | B | Pass B post-check in `run_settled` | `test_d_prime_bytes…` (`pass_='B'`) |
  | C | lane rebuild checks the snapshot exists, not its digest | `test_h_a` |
  | D | pre-checks in `driver.settle` and `run_settled` | `test_d_prime_rows_still_owed`, `test_d_prime_bytes…` (`pass_='A'`) |
  | E | `_finalize` writes the record in place, not atomically | `test_i1_…died_writing…` (error) |
  | F | `_settled_ids` read only when deferring | `test_g` |
  | G1 | who defers: `driver.advance` defers on `cfg.auto_iterate`, so on every Check | `test_a_prime`, `test_e` |
  | G2 | who defers: the wave defers with auto-iterate off too | `test_e_prime` |
  | G3 | no stale state: the wave's `finally` no longer clears `defer_settled_rows` | `test_e` |
  | H | `settle` assembles after `run_settled` returned `None` | `test_i1_…died_writing…` (error) |

  G3 survived until the last edit, because no leg ran a Check after a wave with the same `cfg`.
  Guard (e) now runs a deferring wave over another bundle before `driver.run_issue`, and G3 turns
  it red. The edit touched the test only, and every gate above was re-run after it.

**(b) Production path? Yes.**

- Every leg enters through a production entry point (mapped from the test's AST):
  - `flow._drive_wave`, the wave that defers, settles and decides again: every leg except (a′)
    and (f);
  - `flow.flow`, the single-bundle loop: (a′);
  - `driver.run_issue`: (e), (g);
  - `cli._run`, which is `pdca run` and its backstop: the three (d′), (i1)–(i3), (h_a);
  - `flow.accept_blockers`, the accept guard both accept paths read: (d), the three (d′);
  - `gates._finalize`, the roll-up: (f).
- Only model leaves are stubbed. Do is the harness's own offline stub builder
  (`LeafConfig(mode="stub")`, the mode `--rehearse` uses). In the lane legs `leaves.do_build` is
  patched to write a `patch.diff` that applies to the git target. `leaves.run_review`,
  `run_signoff_batch` and `run_signoff` (the reviewer and the sign-off session) record what they
  were handed and decide nothing.
- Everything between those is the real code:
  - `gates.run_gates` / `_run_checks` / `run_settled` / `_run_one`, so every row is a real shell
    command run by the real runner;
  - `driver.advance` / `settle`, `assemble.assemble_summary`, `state`, `merged`;
  - `worktree.for_gate` / `rebuild_for_gate`, `drive_claim`.
- Fault injection wraps the real attribute and calls through to it. `gates._run_one` raises for one
  row id. `assemble.assemble_summary` raises while the marker exists. `Path.write_text` cuts the
  settling run's record at 30 characters and raises. No function under test is replaced by a copy.
- C5 confirms the test imports the production package `pdca_harness`.

**(c) Fixture includes the fault? Yes.** Every fault is real on disk or in git. None is curated
out or mocked as a verdict.

- **Deferral and settling.** The settled row is a real shell row that appends the archive count it
  ran at to a file. So "ran once, on the round that is handed over" is read from disk, not inferred.
- **Base move (h).** There is a real bare origin and a clone, with `cfg.worktree = True`.
  - While the round runs, the gating row pushes an unrelated commit to origin and fetches it into
    the shared primary.
  - The test asserts the base really moved (`before != advanced`).
  - It also asserts that the settled row still got the pinned `HEAD` and the pinned base commit,
    exported as a 40/64-hex id, not as a ref.
- **Snapshot tamper (h_a).** The real `check-settle.patch` is overwritten with another patch that
  still applies. The real lane rebuild then runs in the real git checkout. Its row never ran (no
  `seen` file), and the matrix has a real `worktree-mismatch` fail.
- **Bytes changing (d′).**
  - Within a pass: the gating row (Pass A) or the settled row (Pass B) appends to the real
    `$PDCA_BUNDLE/patch.diff` while its pass is running.
  - Between passes: another leg overwrites `patch.diff`, then copies the snapshot back.
- **Torn record (i1).**
  - The real write is cut mid-record. It is the injected `Path.write_text` over the real one, so
    whichever file the writer targets gets 30 characters.
  - A record torn on disk by hand is fed to `pdca run`. It is refused by name, with the marker kept.
- **Live claim (i3).** A real `drive_claim.run(cfg)` claim on the bundle is held while `pdca run`
  runs.
- **Interrupted runs (i1, i2, j).** The real wave dies in the settled row's run (marker left,
  rows owed) or after the splice. The backstop then resumes from those real files.

## For the human at sign-off

- The deferred findings in `deferred-findings.json` (9) are human judgment, not build work, and
  were not acted on. Most concern earlier iterations' machinery that the re-plan removed.
- Legs (a)–(g), (i), (j) run in the brief's no-patched-tree mode. Only the two `PinnedBaseLane`
  legs drive a real git lane. The reviewer's second lane-mode probe (the verifier re-applying an
  edited `patch.diff` between passes) is closed by the same mode-independent check at the top of
  `driver.settle` / `run_settled` that the no-tree leg `test_d_prime_rows_still_owed…` exercises.
  It has no separate lane-mode leg.
- A `patch.diff` changed and changed back while one pass's rows run (A→B→A) is not detected. The
  binding compares before and after each pass. Closing that window means pointing the rows at a
  copy, which is the rejected `$PDCA_PATCH` contract change above.
- The overflow-tree pin (`_overflow_create` with `base_commit` / `patch_file`) remains
  reviewer-only surface, as the brief lists.
