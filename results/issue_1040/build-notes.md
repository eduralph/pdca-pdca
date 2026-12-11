# build-notes — issue_1040 (settled-round gate rows), iteration 7 — Do

These notes are for the human at sign-off; the reviewer does not see them.

## Target and starting point

- **Target branch:** `eduralph/pdca-harness` `main` @ `f993a9d` (`origin/main`, the worktree HEAD).
  - The brief anchors `ff0cedb`. The 13 commits between the two touch nothing under `template/src` or `template/tests` (`git diff --stat ff0cedb f993a9d -- template/src template/tests` is empty), so the brief's `S/…` anchors still hold.
  - Every `path:line` below is on the patched tree.
- **Starting point:** `iteration-v6/patch.diff` applied cleanly to `f993a9d`. Only the iteration-6 carry-forward items were then changed.
  - The design (pin, not detect), the scope, and round-5 fixes 1 and 3–6 are untouched. No passing leg was reopened.
  - One existing leg changed only how it calls `pdca gates`: leg d′ (other bytes), `test_settled_rounds.py:369`, now goes through the verb handler and asserts exit 1. v6 called `gates.run_gates` directly. Its assertions are otherwise unchanged.
- **Outputs:**
  - `patch.diff`: 145,810 bytes, sha256 `8438f91dc2d185e7…`. `git apply --check` on a clean `f993a9d` returns rc 0.
  - `template/tests/test_settled_rounds.py`: 844 lines, 27 tests.
  - This file.

## Carry-forward → change

### 1. P2 — a non-deferring `pdca gates` over a record with `pending` rows no longer clears the refusal

**Reproduced first.** The new leg (`test_settled_rounds.py:390`) is red on the v6 code. After `pdca gates`, `flow.accept_blockers` was `[]` in both subtests (`[] is not true`), so accept would have gone through on a SUMMARY that still says `pending`.

**Change** (`template/src/pdca_harness/gates.py`, `run_gates`, :214-253):

- **:237** — reads the record being replaced, and the write identity of `patch.diff` and the snapshot, before anything runs.
- **:238** — `pinned`: the bundle is in the settled regime, meaning a `check-settle.patch` exists or the record being replaced carries the `"settle"` pin.
- **:239-241** — at AWAITING_SIGNOFF, `SETTLE_MARKER` is written before any row runs and before the record is replaced.
  - So `unsettled()` (gates.py:388-393) stays true until SUMMARY is re-assembled from the rows on record.
  - Persistence order: a ^C after this point leaves accept refused, and nothing before it touches a record or SUMMARY.
- **Who finishes the marker.** The existing claimed paths, none of them changed this round:
  - the wave's settle step (`flow.py:4213-4226`) and its sign-off filter (`flow.py:4230-4232`);
  - the `pdca run` backstop (`cli.py:590-598`).

  All of them call `driver.settle` (`driver.py:219-249`). With nothing `pending`, `run_settled` returns the record as found (`gates.py:307-308`). SUMMARY is then re-assembled from the rows `pdca gates` recorded (`driver.py:247`), and only then is the marker removed (`driver.py:248`).
- **:246-250** — the round's pin is carried into the new record.
  - Its digest is kept only if `_attests` (`gates.py:816`) shows the rows read exactly those bytes.
  - Otherwise the digest is None ("attests no one patch" → iterate-do), as v6 already did on this path.
- **:251-252** — settled rows re-run here are flagged `settled: true`.
  - So `_settled_review_note` (`assemble.py:764-767`) writes the §5 line "the review above predates the settled-round gate row(s) …" into the re-assembled SUMMARY.
  - The review never saw that verdict either, so the note is as true here as after Pass B.
- **Refusal text** (`gates.py:450-453`): ``check-settle.inprogress: SUMMARY.md is not yet assembled from the gate rows on record (a run settling them did not finish, or `pdca gates` re-ran them) — `pdca run <id>` assembles it``.

**The leg** (`test_settled_rounds.py:390-420`) follows the sign-off's prescription. Its subtests are `run` and `wave`.
1. ^C before `driver.settle`.
2. `pdca gates` (exit 1).
3. Tick every §6 row. Accept is then refused on both paths:
   - `flow.accept_blockers` is non-empty;
   - `cli._signoff --accept --no-publish` returns non-zero;
   - the state is still AWAITING_SIGNOFF.
4. Settle:
   - by `pdca run` (rc 0);
   - or by the next wave, where the stub sign-off receives the bundle only after settling: `(d.name, [], False)` is in `signoff_saw`.
5. SUMMARY shows `- T2 slow audit: fail` and the §5 note, and the marker is gone.

**How the leg produces "^C before `driver.settle`".**
- The wave runs with `gates._run_one` raising for the settled row's id only (`_settled_row_raises`, `test_settled_rounds.py:205-216`). This is the existing attribute leg (j) patches.
- So Pass B dies inside `driver.settle`, with the row still `pending`. The test then deletes the marker that `settle` had written.
- What remains is exactly the state a ^C between Pass A's SUMMARY and `driver.settle` leaves: rows `pending`, SUMMARY from Pass A, snapshot and pin, no marker. The leg asserts that state (`_pending == [SETTLED_ID]`) before running `pdca gates`.

### 2. C5 — torn or pin-less record, `patch.diff` changed, then a red `pdca gates`

**Reproduced first.** `test_settled_rounds.py:422-447` is red on v6 in both subtests:
- **torn:** `False is not true : []` (no iterate-do blocker after `pdca gates`);
- **pinless:** `[] is not true` (no blocker even before `pdca gates`).

On v6, the red `pdca gates` rewrote the record without a pin. `signoff --accept --no-publish` could then reach COMPLETE on the stale SUMMARY.

**Change:**
- **gates.py:238** — a surviving snapshot alone puts the bundle in the settled regime.
  - `pdca gates` then writes the marker (at AWAITING_SIGNOFF) and carries a pin even when the record it replaces is unreadable or pin-less.
  - That pin is `{"patch_sha256": None}` (`gates.py:247-250`, `old = {}`). A pin-less record is never written.
- **gates.py:415** (`_mismatch`) — a record without a pin beside a surviving `check-settle.patch` is no longer read as "no round pinned it".
  - It becomes digest None, which never matches (`merged._is_this_patch`).
  - The refusal says the rows "attest no one patch.diff … or the round's record of it was lost or cannot be read — `pdca signoff <id> --iterate-do`" (`gates.py:423-426`).
  - The torn-record refusal (`gates.py:443-447`) was already in v6.
- **gates.py:234-236** — a fresh Check (no `check-gates.json` and no SUMMARY) drops a snapshot that no record or SUMMARY used.
  - Without this, line :238 would mistreat a deferring Pass A that died after writing its snapshot but before its record (state BUILT). The resume (`pdca run`) would read that as "attests no one patch" and force an iterate-do for nothing.
  - Guard leg `test_settled_rounds.py:449-463` pins it (mutant M2 is killed).
- **Deliberately fail-closed case.** A hand-deleted `check-gates.json` with SUMMARY present is not "fresh": the snapshot is kept, and accept stays refused until iterate-do.

### 3. Docs match behaviour

- **`docs/05-check.md:637-644`** now reads:

  > A `pdca gates` run afterwards cannot clear a refusal. It writes `check-gates.json` but not SUMMARY, so on a bundle awaiting sign-off it first writes `check-settle.inprogress`: accept is refused until `pdca run <id>`, or the wave before it offers you the bundle, re-assembles SUMMARY from the rows it ran. It keeps the round's pin; if its rows ran on other bytes, accept stays refused until iterate-do, even once the snapshot is copied back. Accept is refused the same way while the snapshot outlives the pin, in a record that lost it or that cannot be read.

  Each sentence has a leg: `test_settled_rounds.py:390`, `:369` (other bytes, copied back) and `:422`.
- **`docs/05-check.md:650-652`** — the marker parenthetical now reads "(SUMMARY not yet re-assembled from the rows on record)".
- **`docs/08-command-reference.md`** — narrowed to the same behaviour:
  - `pdca gates`, :288-292;
  - `pdca run`, :117-119.
- **`docs/05-check.md:93` and `docs/08-command-reference.md:279-280`** said `pdca gates <id>` records nothing.
  - That was already untrue on `main`: `run_gates` → `_finalize(write_to=d)` writes `check-gates.json`/`.md` (`gates.py:253` → `gates.py:1339-1346`).
  - It also contradicted the new sentences on the same pages, so both are narrowed: "printed; SUMMARY untouched" and "written to its `check-gates.json`, never to SUMMARY".
- **`template/PCDA/quality-cycle/04-validation-tooling.md:115`** — `pending` added to the vocabulary: `pass` / `fail` / `unverifiable` / `deferred` / `pending` / `none`.
- **`04-validation-tooling.md:121`** — a new `pending` paragraph beside the `deferred` one. It covers:
  - the `rounds = "settled"` opt-in;
  - that a gating `pending` row rolls up as `unverifiable`, never `pass`, while an advisory one leaves `overall` as it is;
  - that it is routed to §6, but the §6 item is not what refuses: accept is refused on both accept paths while any row is `pending`, so ticking clears nothing;
  - that `pdca run <id>` settles a row a run left behind.
- **Docstrings and comments kept in step:**
  - `gates.py:223-232` (`run_gates`), `:388-392` (`unsettled`), `:409-414` (`_mismatch`), `:434-439` (`settle_blockers`);
  - `driver.py:227-229`, `cli.py:580-581`, `state.py:140-142`, `assemble.py:764-767`.
- The T2 docs gate is clean on the final docs (see Gates run).

### 4. T5 — leg (h) asserts the patched contents the Pass B row reads

- `test_settled_rounds.py:763` — the settled row's cmd also records `cat "$PDCA_WORKTREE/added.txt"`. Only the round's patch creates that file.
- `:777` — asserts the row read `settled`.
- Building the Pass B lane from a missing patch (mutant M6: `patch_file` → `d / "no-such.patch"` at `gates.py:327`) now goes red. On v6 it did not.

### Optional P3s — both done

- **`gates.py:662-678`** — the `verify_pin` resolution and the `gate-logs/` rmtree are now inside `with rows_on:` (`gates.py:664`). A raise there now releases the lane and the overflow tree.
- **`driver.py:237`** — `driver.settle` decides on one read of `check-gates.json`.
  - The new `gates.settle_due` (`gates.py:402-406`) returns `(unsettled, snapshot_mismatch)` from one `_gates_record` read.
  - v6's guard made two reads on every path: `unsettled` twice on the early return, or `unsettled` plus `snapshot_mismatch`.
  - `run_settled` still reads the record once more; that read is the operation itself, under the claim. The final `unsettled` (`driver.py:249`) re-reads after the writes, by design.
  - `cli._settle_backstop` (`cli.py:590`) keeps its two reads. It only decides whether to take the claim, and `driver.settle` re-decides on one read once the claim is held.
  - Behaviour is unchanged: the module stays 27/27 and C4 still passes.

## Ruled out

1. **Carry the pin only when the replaced record had one** (no refusal for "snapshot survives, pin gone"). This fails item 2 outright.
   - With a torn or pin-less record there is nothing to carry, so `pdca gates` writes a pin-less record.
   - `_mismatch` then returns None, and accept passes on the stale SUMMARY.
   - Mutant M4 is exactly this change, and both subtests of the C5 leg kill it.
2. **Detect staleness by mtime** (refuse when `check-gates.json` is newer than `SUMMARY.md`).
   - mtimes are not the state: `cp` without `-p`, restores and coarse filesystem timestamps all break it.
   - It would also refuse on every bundle, including ones no round deferred, against the brief's "nothing changes until a row opts in".
   - The marker reuses the existing settle machinery instead. Item 1's production change is 3 lines (`gates.py:239-241`) on top of the pin carry already there.
3. **Make `pdca gates` re-assemble SUMMARY itself.**
   - `pdca gates` takes no drive claim, so it would assemble SUMMARY beside a live `flow` settling the same bundle.
   - Doing it safely would need the claim-take block `cli._settle_backstop` has (`cli.py:590-598`, 9 lines), plus a state check and `assemble.assemble_summary`.
   - It would also change the verb's documented contract (never writes SUMMARY).
   - The sign-off prescribed the marker route: "write SETTLE_MARKER (or equivalent) … the wave filter and the `pdca run` backstop re-assemble SUMMARY".
4. **Refuse `pdca gates <id>` on a settled-regime bundle at AWAITING_SIGNOFF.** This removes a diagnostic the operator uses on a parked bundle. The sign-off asked that it not *clear* the refusal, not that the verb be refused.
5. **Defer only while auto-iterate budget remains.** Explicitly out of scope per the sign-off.
6. **Trim the patch under the size threshold** (for example with `-U1` context). Not done; see Size.

## Size

`patch.diff` is 145,810 bytes, against v6's 125,258 (+20,552). Growth by file:

| File | Growth (bytes) | Why |
|---|---|---|
| `04-validation-tooling.md` | +10,313 | The file keeps each paragraph on one line. Line 115 alone is about 2.6 KB and appears as both `-` and `+`, and its context lines are 2–2.6 KB each. The added paragraph itself is about 1 KB. |
| test file | +5,554 | Three legs and two helpers. |
| `gates.py` | +2,525 | |
| docs | +1,831 | |
| driver/cli/state/assemble | +329 | |

The instance's `[driver.size_signal]` (`patch_kb = 125`, `rounds = 3`) fires on this round twice over:
- on bytes: about 142 KB;
- on the round count: v4–v6 since the iteration-v3 re-plan.

It only adds an advisory §6 item recommending iterate-plan and never blocks. Trimming context would not change that routing. The sign-off's "if this class reopens again next round, it goes to iterate-plan" stands.

## Tests

File: `template/tests/test_settled_rounds.py`, 27 tests.

**New helpers:**
- `:189` `_gates_cli` — the `pdca gates <id>` handler, `cli._gates` (`cli.py:1221`).
- `:196` `_accept_cli` — `cli._signoff` with accept and `no_publish`. This is the `signoff --accept --no-publish` path the sign-off cites (`cli.py:1574-1590`).

**New legs:**
- `:390` — item 1;
- `:422` — item 2;
- `:449` — guard for `gates.py:234-236`;
- `:763` and `:777` — item 4.

**Import with the fix reverted.** The module still imports only pre-existing names and spells the new values as literals. It imports with the fix reverted: C4's red leg ran all 27 tests.

## Forced refutation (the three questions)

**(a) Genuine red? Yes.**
- **C4 gate** (`engine/scripts/run-verify.sh`, run on the final patch). It reverts only the production hunks, in place, and keeps the test.
  - Green leg: Ran 27, OK.
  - Red leg: Ran 27, FAILED (failures=29, errors=1). The single error is the v6 put-back leg's `FileNotFoundError` on the absent snapshot: a test that ran and failed, not an import error.
  - Verdict: `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`.
- **New legs against base:**
  - `:390`: `None != ['T2-slow']`;
  - `:422`: `[] is not true`;
  - `:449`: `False is not true` (no snapshot);
  - leg (h): `['run', 'run'] != ['run']`.
- **Against the v6 production code** (only this round's fix reverted), the four new subtests for items 1–2 fail:
  - `:390` run and wave: `[] is not true`;
  - `:422` torn: `False is not true : []`;
  - `:422` pinless: `[] is not true`.
- **Mutants of this round's changes:** see the table below. Each was applied to a copy of `src`, and the module was run against the final code.

**(b) Production path? Yes.**
- The legs call the real entry points:
  - `cli._gates`, the verb handler, which calls `gates.run_gates`;
  - `cli._signoff`;
  - `flow.accept_blockers`;
  - `flow._drive_wave`;
  - `cli._run`;
  - and `driver.settle` through them.
- The gate rows are real shell commands run by `gates._run_one`.
- Only the model leaves (stub builder and reviewer) and the human sign-off (a `run_signoff_batch` stub that records what it is given) are stubbed, as `test_autoiterate.py` does.
- The ^C in `:390` is produced by patching the existing `gates._run_one` for the settled id only, not by a stand-in for `settle`.
- The C5 production-path check (`engine/scripts/run-prod-path.py`) reports "1 added driver-suite test(s) import the production package 'pdca_harness'", rc 0.

**(c) Fixture includes the fault? Yes.**
- **`:390`** — the gating settled row is really `pending` in the record Pass A wrote, and the leg asserts it. The real `pdca gates` then really fails the row (rc 1), and the settled SUMMARY says `fail`.
- **`:422`** — the record is really torn or stripped on disk, and `patch.diff` is really changed before the real red `pdca gates`.
- **`:449`** — Pass A is really interrupted between snapshot and record (`_finalize` raises `KeyboardInterrupt`). The leg asserts the dead round's snapshot is on disk before the resume.
- **Leg (h)** — runs on a real git target, with a real lane rebuilt from the snapshot.

## Mutation table (final code; `.pdca-scratch/mutate.py`, log `mut-r7.log`)

| # | Mutant | Result |
|---|---|---|
| M1 | marker not written on a `pdca gates` re-run | KILLED (`:390`, both subtests) |
| M2 | no fresh-Check snapshot drop | KILLED (`:449`) |
| M3 | a pin-less record beside a snapshot is not refused | KILLED (`:422` pinless) |
| M4 | pin carried only when the replaced record had one | KILLED (`:422`, both subtests) |
| M5 | no `settled: true` on rows re-run by `pdca gates` | KILLED (`:390`, the §5 note) |
| M6 | Pass B lane built from a nonexistent patch | KILLED (leg (h), `:777`) |
| M7 | marker written in any state, not only AWAITING_SIGNOFF | SURVIVED — equivalent (below) |
| M8 | `driver.settle`'s guard ignores the mismatch | SURVIVED — defence in depth (below) |

**Why M7 is equivalent.** Outside AWAITING_SIGNOFF, either a §9 is already recorded and accept is no longer decided, or SUMMARY does not exist yet and will be assembled from the very record `pdca gates` writes. Either way, accept and settle behave the same with or without the marker. The state check only keeps a stray marker out of a frozen or CHECKED bundle.

**Why M8 is defence in depth.**
- `run_settled` re-checks the mismatch on its own read and runs nothing (`gates.py:307`).
- The `pdca run` backstop checks it before calling `settle` (`cli.py:590`).
- Accept stays refused either way: the rows are still `pending` and the mismatch is still there.
- What the guard alone spares is a marker write and an idempotent SUMMARY re-assembly. The guard existed in v6 and was not reopened.

## Gates run (project runners, instance venv)

- **Module.** `cd template && PYTHONPATH=src python3 -m unittest tests.test_settled_rounds` → Ran 27, OK.
- **C4.** PASS, as above.
- **T3.** `engine/scripts/run-suite.sh` on a clean clone of `f993a9d` plus the final patch:
  - Root suite: Ran 52, 1 failure: `test_render_then_slice`, which is environmental (see below).
  - Driver suite: Ran 3937, FAILED (failures=1, errors=1, skipped=18). Both are environmental; see below.
  - Neither suite has any other failure.
- **T2.** `engine/scripts/run-docs-check.sh` (with `MERMAID_JS` pointing at the offline mermaid 11.4.1) on the final docs: "docs lint clean, site render + link audit clean" (76 pages), rc 0.
- **C5 production path.** As above.

## Environmental failures (same on unpatched `f993a9d`; not this patch)

**Driver suite.** Both of these fail identically on an unpatched clone of `f993a9d` (Ran 2, failures=1, errors=1):
- `test_leaf_sandbox_install.DoctorNestedUserns.test_real_installed_copy_nests` — `/usr/local/lib/pdca-harness/sandbox-bin/bwrap exists but the leaf rule does not trust it` (this host's install).
- `test_leaf_workspace_admission.…test_publisher_gh_finds_no_login_in_the_os_keyring_either` — creating an `AF_UNIX` socket raises `PermissionError` in this sandbox.

**Root suite, `test_render_then_slice`.** It renders the template and runs the rendered suite with only `PATH` and `PYTHONPATH` set (`tests/test_render_and_run.py:79-86`). The nested run fails on three tests: the two above, plus `test_flow_slice.CliSurface.test_no_pdca_toml_is_clean_error_not_traceback` (`0 != 2`).
- The third failure is caused by `TMPDIR` being dropped. This sandbox makes `/tmp` and `/var/tmp` unwritable, so `tempfile.mkdtemp()` falls back to the cwd: the rendered project, which has a `pdca.toml`.
- Checked directly: with `TMPDIR` unset, `tempfile.gettempdir()` returned the cwd.
- On the unpatched base clone, the same root test fails with the same three nested failures (nested Ran 3910 there, against 3937 with the patch's 27 new tests).

## Commit-ready

The target's hooks are in `.pre-commit-config.yaml`:
- **forbid-machine-local-files** — no touched path matches.
- **gitleaks** — pinned v8.30.1, both pre-commit-cached builds, plus local 8.21.2. `stdin --no-banner --redact --ignore-gitleaks-allow` over all 20 touched files found 0 findings.
- **Formatter** — none is configured.

Also checked:
- `git diff --check` is clean.
- No added Python line exceeds 100 characters.
- There are no machine-local paths in the patch.

## Residuals (known, out of this slice)

- **`pdca gates` takes no drive claim** (it is a single-step verb), so a run beside a live Pass B can still interleave. This was already true of every single-step verb. What changed is that the marker it now writes means its result cannot be accepted without a claimed re-assembly.
- **A §9 outcome hand-written into SUMMARY bypasses both accept paths.** This was already true and is out of scope (brief, Goal).

## Worktree state

- **Scratch.** There is untracked scratch under `.pdca-scratch/` in the worktree: clones `clean2` and `base`, logs, mutation copies and a scratch bundle. None of it is in the patch.
- **Test file.** `template/tests/test_settled_rounds.py` is marked intent-to-add (`git add -N`) in the worktree index, so `git diff HEAD` includes it.
- **Git.** Nothing else is staged. Nothing is committed or pushed, and no PR was opened.
- **Dependencies.** No NEEDS-HUMAN external dependency: everything ran offline in the instance venv, with git and the offline mermaid bundle present.
