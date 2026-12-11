# Build notes — issue 1040 / settled-round-gate-rows

Target: `eduralph/pdca-harness` @ `main` (`origin/main` = `ff0cedb`). `S` = `template/src/pdca_harness`.
All `path:line` below are on `ff0cedb` (the line a hunk attaches to); new functions are named.
Patch: 17 files, +645 −60 tracked, plus the new 505-line test (97 KB `patch.diff`; iteration-v3 was 155 KB).

## What the patch does (by brief section)

**Row key** — `gates._settled_ids` (new, next to `run_gates`, `S/gates.py:194`). Reads `rounds`
trimmed/case-insensitive; `"every"`/absent runs every round; anything else (or a non-string) runs every
round with a stderr line naming the row id, the same safe-side pattern as `confirm_gating_fail`
(`S/config.py:618-624`). A `"settled"` row whose `id` is empty or appears more than once across
`gates_checks` + `host_ci_checks` also runs every round, with a warning (`S/config.py:607` keeps rows raw).
`host_ci` rows are never read for `rounds`.

**Who defers** — only `flow._drive_wave` (`S/flow.py:4124`), only with `cfg.auto_iterate`: it sets the
runtime-only `Config.defer_settled_rows` (`S/config.py:354`, `field(init=False, repr=False,
compare=False)`, so no `pdca.toml` key can set it) around `_build_all` (`S/flow.py:4171`) in a
`try/finally`. `driver.advance`'s BUILT branch (`S/driver.py:105`) passes it as
`gates.run_gates(d, cfg, defer_settled=...)`. Every other path (`flow.flow`, `run_issue`/`pdca run`,
`pdca gates`, `run_gates_dry`, publish/integration re-gates, close gates) reads `False` or never passes
the flag.

**Pass A** — `gates._run_checks` (`S/gates.py:348`): when ≥1 applicable settled row exists (bundle
given, no `worktree_override`) it copies `patch.diff` byte-for-byte to `check-settle.patch`
(`_snapshot_patch`; a copy failure defers nothing), builds the tree from that copy through
`worktree.for_gate(..., patch_file=snapshot, record=pin)`, and records `pin["base"]` — the commit
`rebuild_for_gate`/`_overflow_create` resolved *themselves* (after the create-branch fetch at
`S/worktree.py:1006-1011`, or on the reuse branch at `:1009`), no separate early rev-parse. After the
tree is built and before any row runs it resolves the verifier ladder ref to a commit once
(`worktree.commit_of`, new) when an applicable row `_verifies_base` (`S/gates.py:486`). The ladder is
factored out of `_run_one` (`S/gates.py:568-581`) into `_base_ladder` so the pinned ref IS the one
`_run_one` exports (brief: "do not re-derive it"). `_run_one(..., base_pin=)` exports the commit id in
the same variable; `base_pin=None` → today's symbolic ref, byte for byte. The record
`{"lane_base", "verify_base", "patch_sha256"}` goes into `check-gates.json` under `"settle"`
(`_finalize`, `S/gates.py:935`). Each deferred row is a `pending` row built with `_row(...)` exactly like
the host-CI `unverifiable` row (`S/gates.py:426-436`), keeping its own `rule_id`/`gating`/`element`.
A Pass A that defers nothing: no snapshot, no `"settle"` key, symbolic ref (unchanged path).
`WorktreeError` keeps the #296 fail-closed red (factored into `_mismatch_row`, was inline at
`S/gates.py:385-391`) and removes the snapshot.

**worktree overrides** — `rebuild_for_gate` (`S/worktree.py:943`), `_overflow_create` (`:1406`),
`for_gate` (`:1511`) gain optional `patch_file` / `base_commit` / `record`. `for_gate` passes them on
only when given, so an unpinned call is byte-identical (this also keeps `test_overflow.py`'s
3-positional-arg `_overflow_create` stub working). A pinned `base_commit` skips the create-branch fetch
and is resolved with the same `_commit_id`, so a commit gone from the store fails closed like any base.

**Pass B** — `gates.run_settled` (new). Runs only the `pending` ids, `confirm=True`, no `gate-logs/`
clearing, on the pin: lane mode (`lane_base` set) rebuilds from `lane_base` + `check-settle.patch`
(no ref read); no-tree mode (`lane_base` null) runs in the primary checkout with `wt=None`, as every
round does there. Lane tree that cannot be built (missing snapshot, `WorktreeError`, busy lane,
`for_gate` returning no tree, an unreadable pin) → `worktree-mismatch` gating red + each pending row
`unverifiable` with the reason. Id no longer configured → `unverifiable` "row no longer configured"
(now-shared id → `unverifiable` too). Target skip → row dropped, `_assemble_matrix` re-adds the `none`
placeholder. One `_finalize` write, all-or-nothing (a raise leaves every row `pending`). Spliced rows
carry `settled: true`; the recorded `"settle"` value is written back as it was, so the accept guard
keeps comparing against it.

**`overall`** — `_finalize` (`S/gates.py:943-946`): gating `pending` rolls up `unverifiable`; advisory
`pending` has no effect. `render_md` (`S/gates.py:1017`) shows `NOT RUN — scheduled for the settled
round (expected; not a finding)`.

**Settle + marker** — `driver.settle` (new, after `held`, `S/driver.py:207`): only at
AWAITING_SIGNOFF and only if unsettled: write `check-settle.inprogress` → `gates.run_settled` →
`assemble.assemble_summary` → unlink marker. Each step idempotent; a death anywhere leaves the marker
(or the pending rows) and accept refused. Both names are in `state.DOWNSTREAM_OF_BRIEF`
(`S/state.py:143`) and owned by Check in `EVIDENCE_OWNERS` (`S/state.py:228`;
`test_evidence_provenance.py:835-848` requires exactly one owner).

**Wave** — `_drive_wave` (`S/flow.py:4177-4186`): decision 1 unchanged inside `if cfg.auto_iterate:`;
then, outside it, the settle step per wave bundle at AWAITING_SIGNOFF with pending rows / marker,
under `_isolate` (`S/flow.py:54`); on success and only with `cfg.auto_iterate`, one more
`_maybe_auto_iterate(apply_now=False)` (`S/flow.py:726`). A settle that raises → run-scoped
`settle_failed` set (never retried this run) + stderr naming the bundle and `pdca run <id>`. The
`pending` sign-off list (`S/flow.py:4185-4186`) drops every bundle still unsettled. The existing
no-progress exit (`:4187-4205`) ends the wave; `_warn_abandoned` names it.

**Accept guard** — `flow.accept_blockers` (`S/flow.py:257-280`), the one C6 read both accept paths take:
`gates.settle_blockers` (pending rows, marker, `patch.diff` ≠ snapshot via
`merged._is_this_patch(d, settle["patch_sha256"])` (`S/merged.py:296`), unreadable `check-gates.json`
while `check-settle.patch` exists) computed from files, before §6. Each is also put into §6 with
`signoff.ensure_needs_human_item` exactly as the unreadable-ledger row (`S/flow.py:276-279`). The
pending blocker uses the same wording as the assembled §6 row (`gates.pending_item`), so it is not
duplicated; returned list shows each blocker once (as its open §6 row, or bare once ticked). Bundles
with no settle artifacts return exactly what they did (existing exact-equality tests at
`test_autoiterate.py:764,991,2353,2551` still pass). `merged.patch_hash` (`S/merged.py:264`) gained a
`name` parameter so the snapshot digest is the same digest — no third helper.

**§6 / §5** — `assemble.collect_needs_human` (`S/assemble.py:425`): one
`NeedsHumanItem(t, HUMAN, no_verdict=True)` per `pending` row (new `_pending_items`);
`_unverifiable_items` (`:728`) and `_failed_gating_items` (`:796`, `fail` only) untouched. §5 gets one
`> Note:` line only when a `settled: true` row is not green (`_settled_review_note`); otherwise no line,
so every other SUMMARY is byte-identical.

**`pdca run` backstop** — `cli._run` (`S/cli.py:550-570`) → `_settle_backstop` (new): unsettled →
`drive_claim.run(cfg)` + `.take(d)` as `_flow_claimed` does (`S/cli.py:613-626`); refused → print reason,
nothing runs, return 1; else `driver.settle`, return 1 if still unsettled. Mismatch with nothing pending
and no marker → print mismatch + remedy, return 1, no claim. `driver.run_issue` gained nothing, so
`pdca signoff`/`cleanup` never pay.

**Reviewer prompt** — one sentence after the `deferred` sentence (`S/leaves.py:7833-7837`).

**Docs / template** — `docs/09-configuration-reference.md:228` (`rounds` row after `timeout_secs`);
`docs/05-check.md` new `#### Settled rows` after the per-row properties list (`:584`): two passes,
pinned tree incl. the verifier's commit id vs `<remote>/<branch>` and the unresolvable-ref caveat,
no-patched-tree mode, SUMMARY not final until Pass B (edits overwritten), review predates settled
evidence, accept refusal + remedy, `pdca run <id>`; the instance-verify-script note.
`template/pdca.toml.jinja:1149` commented SETTLED ROUNDS paragraph (rubric: a new key appears in
`pdca.toml.jinja`; no row opts in). Two statements the change made false were corrected:
`docs/07-crosscutting.md:602-603` and `S/drive_claim.py:43-47` said `pdca run` takes no claim;
`docs/08-command-reference.md:113-117` now says `pdca run` settles leftover pending rows and when it exits
non-zero.

## Rejected alternatives (with cost)

- **Threading a `defer_settled` parameter** `_drive_wave → _build_all → _beat_sweep_serial /
  _beat_sweep_pooled → _advance_one → driver.advance → run_gates` instead of the runtime Config field:
  6 signatures, plus `driver.advance` is called 59× and `_build_all` 9× in tests; the pooled sweep's
  worker closure would need it too. The field costs 1 declaration + 5 lines in `_drive_wave` + 1 read in
  `driver.advance`, and the brief allows it ("a runtime-only Config attribute scoped with try/finally").
  `dataclasses.replace(cfg…)`/`copy(cfg)` occur nowhere in `S/` (checked), so the flag cannot be dropped
  by a copy.
- **A `settling` flag through `assemble_summary`/`collect_needs_human` to render the marker §6 item at
  assembly**: 2 signatures, 2 + 3 src callers, 42 + 34 test call sites; and it cannot work for the case
  that matters — the marker only exists after the SUMMARY on disk was assembled (a run that died
  mid-settle). Only the post-assembly write in `accept_blockers` can carry it, exactly like the mismatch.
- **In-place splice instead of re-running `_assemble_matrix`**: would need its own "element emptied →
  add placeholder" rule (~8 lines duplicating `S/gates.py:991-1014`) for the target-skip case.
- **Taking the drive claim before `run_issue` in `cli._run`**: every `pdca run` would take a claim
  (changes the documented "single-step verbs take no claim" for all runs); the brief places it after
  `run_issue` returns AWAITING_SIGNOFF with pending/marker.
- **Settling in `driver.run_issue`, drift detection between passes, a SUMMARY-edit hold, a phased
  marker, a reviewer re-run, `_size_backstop` in Pass B**: all excluded by the brief's re-plan delta;
  not attempted.
- **Editing the shipped `template/engine/scripts/run-verify.sh` contract comment** ("each is already a
  fully-qualified remote-tracking ref", `:19-21`), which is untrue in a deferring round: left unchanged —
  the brief scopes that note to docs, no shipped row opts in, and a fill-in file change flows to every
  instance's `copier update`. docs/05 carries the note. **P3 follow-up candidate for the human.**

## Verification run (all through the project's runner, with timeouts)

- New module: `cd template && PYTHONPATH=src python3 -m unittest tests.test_settled_rounds` → 16/16 OK.
- **C4 gate itself**: `engine/scripts/run-verify.sh` run from the instance root with
  `PDCA_BUNDLE` = a scratch dir holding this `patch.diff` + the brief, `PDCA_WORKTREE` = the worktree →
  `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it` (green 16 ran / OK; red 16 ran /
  `FAILED (failures=15)`, no `_FailedTest`). Worktree diff byte-identical afterwards.
- Full offline driver suite (`cd template && PYTHONPATH=src python3 -m unittest discover -s tests`):
  3926 tests, 2 non-passing: `test_leaf_workspace_admission…test_publisher_gh_finds_no_login_in_the_os_keyring_either`
  (`PermissionError` creating a socket — sandbox) and `test_leaf_sandbox_install…test_real_installed_copy_nests`
  (host's installed `/usr/local/lib/pdca-harness/sandbox-bin/bwrap` not trusted). Both fail identically
  with the production change reverted → pre-existing, environmental.
- Root suite (render + update-compat, instance `.venv` python): run in the worktree it errors on the
  sandbox's unreadable placeholder files (`.mcp.json`, `.claude/*`) that `copytree` reaches — an
  artefact of this sandbox. Re-run on a clean `git archive ff0cedb` export with the patch applied:
  47 ran; 45 ok, 1 skipped, 1 FAIL = `test_render_and_run…test_render_then_slice`. Its rendered-project
  suite ran 3926 tests (3910 + the 16 new ones) → `failures=2, errors=1, skipped=30`: the two
  environmental ones above plus `test_flow_slice…CliSurface.test_no_pdca_toml_is_clean_error_not_traceback`
  (`rc 0 != 2`). **A/B on an unpatched `ff0cedb` export** (`tests.test_render_and_run`, same python):
  the same three, same counts (3910 ran, `failures=2, errors=1, skipped=30`) → pre-existing, not this
  patch. Cause of the third, shown directly: `tests/test_render_and_run.py:79` runs the rendered suite
  with `env = {"PYTHONPATH": "src", "PATH": "/usr/bin:/bin"}` (no `TMPDIR`); this sandbox makes `/tmp`
  and `/var/tmp` unwritable, so `tempfile.gettempdir()` falls back to the cwd (probed: it returns the
  cwd without `TMPDIR`, `$TMPDIR` with it). That cwd is the rendered project root, which holds
  `pdca.toml`, so `config._find_root` (`template/src/pdca_harness/config.py:1005-1013`) finds it from the
  test's `mkdtemp()` dir and `status` succeeds. On CI `/tmp` is writable and the test is unaffected.
  The 16 new tests ran green inside that rendered project too (TMPDIR-less, a `pdca.toml` above every
  temp dir): no new FAIL/ERROR, skip count unchanged at 30 (the inner run is not `-v`, so the counts
  are the evidence). The skip is `test_update_compat` (`setUpClass`: no `vX.Y.Z` tags in an archive
  export); the patch's only rendered-template change is a commented-out block in
  `template/pdca.toml.jinja`, and CI runs that test with full history.
- Scratch for these runs lives in the sandbox `$TMPDIR` (`/tmp/claude-1000/`, shared with earlier Do
  attempts): `clean-root/`, `km1od8-base-ff0cedb/`, `c4bundle/`, `mut/`, `site/`, `s`, and the
  `*.log` / `prod.*` / `patch.diff` files dated 10:39–11:24, plus the suites' own `tmp*` /
  `pdca-guard-*` leftovers. Nothing was deleted (cleanup is the harness's); none of it is an input to
  the three artefacts.
- Docs: `docs/publishing/tools/lint_docs.py` OK; `render_site.py --check` link audit OK; the new
  `05-check.html#settled-rows` anchor renders and both links to it resolve.
- Commit hooks (`.pre-commit-config.yaml`: gitleaks + machine-local-file block; no formatter is
  configured, and no ruff/flake8 in CI or `pyproject`): `gitleaks stdin` over `patch.diff` → no leaks;
  no forbidden paths. All added Python lines ≤ 100 chars; `py_compile` clean. `git apply --cached
  --check` → the patch applies to `ff0cedb`.

## Forced refutation

**(a) Genuine red? — yes.** Reverted every production hunk (`git apply -R` of the whole diff, test kept
— the same shape `run-verify.sh` uses) and ran the module: 13 legs FAIL (15 failures counting (i1)'s two
subtests), all assertion failures, module imported; the 3 guard legs (a′), (e), (e′) pass, as the brief
says they must. Pre-fix reasons match the brief's predictions: (a) runs `['0','1','2']`; (h) 2 runs and
the symbolic ref; (b) `pass`; (c) no `check-settle.patch`; (f) `pass`; (g) no warning line; (j) no
`check-gates.json` (the raise lands in Pass A under `_build_all`'s isolation); (d′) no blocker after
ticking. (d), (i1)–(i4) go red at their precondition — "AWAITING_SIGNOFF with a `pending` row / the
marker, left by an interrupted deferring flow" cannot exist pre-fix (it is BUILT). To show those legs
also bind their own mechanism and not just "deferral exists", I disabled one mechanism at a time with
the rest of the fix in place:

| mutation (rest of fix kept) | legs that go red |
|---|---|
| M1 `cli._run` backstop removed | d′, i1, i2, i3 |
| M2 settle blockers removed from `accept_blockers` | d, d′ |
| M3 wave settle step skipped | a, c, d, d′, h, i1, i2, i3, i4, j |
| M4 sign-off filter removed | i4, j |
| M5 Pass B ignores the verifier pin | h |
| M6 Pass B ignores the lane-base pin | h |
| M7 `_finalize` ignores gating `pending` | f |
| M8 marker never removed | a, c, d′, i1, i2, i4 |

Source restored byte-identical after each (diff compared).

**(b) Production path? — yes.** The legs enter only through production entry points: `flow._drive_wave`,
`flow.flow`, `driver.run_issue`, `cli._run`, `flow.accept_blockers`, `gates._finalize`. Gate rows are
real shell commands run by the production gate runner (`_run_one` → `progress.run_with_heartbeat`).
Only the model leaves are stubbed (`leaves.run_review`, `leaves.run_signoff_batch`/`run_signoff`, and
`leaves.do_build` in (h) to emit a diff that applies), as `test_autoiterate.py:607-645` does. The two
fault injections wrap the real function and raise only for the settled id / only while the marker
exists (`gates._run_one`, `assemble.assemble_summary` — existing attributes, per the brief). No module
under test is re-implemented; the test imports only pre-existing names and spells new values as
literals (red-leg constraint).

**(c) Fixture includes the fault? — yes.** (h) uses a real bare origin + clone, a real lane built by
`for_gate`, and the base really moves mid-round: the gating row pushes an unrelated commit from a second
clone and fetches it into the shared primary during Pass A, between the passes; the settled row's HEAD
and base export are read from the real lane/env. (d)/(i)/(j) get their interrupted state from a real
raise inside a real wave run (not a hand-edited `check-gates.json`); (d′) really overwrites
`patch.diff` after the hand-over; (i3) holds a real `drive_claim` lock on the claim file.

No external dependency beyond git (already required, brief "External dependencies: none"); nothing
needed a NEEDS-HUMAN marker.

## Things for the human at sign-off

- Legs (a)–(g), (i), (j) run in the brief's "no patched tree" mode (stub non-git target); only (h)
  exercises lane mode. The overflow-tree pin (`_overflow_create` with `base_commit`/`patch_file`) is
  reviewer-only surface (as the brief lists).
- `_settled_ids` warns only in a deferring Check (the only place the declaration is consulted); a typo
  in a non-deferring run is harmless (runs every round) and silent.
- `_settle_backstop` also returns 1 if, after settling, `patch.diff` ≠ the snapshot (consistent with
  the accept guard; the brief only spelled out the nothing-pending case).
- The sandbox's clock reports implausibly short durations (50 `git --version` spawns "took" 19 ms), so
  the test timings in logs (0.36 s) are not meaningful; the assertions on recorded commit ids in (h)
  can only pass if the git commands ran.
- `template/agents/reviewer.md.jinja:68-75` (role body) was not changed — the brief scopes one sentence
  in `_REVIEW_PROMPT`.
