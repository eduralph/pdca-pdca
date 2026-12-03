# Build notes — issue 917 (reviewer-sandbox-posture-visible)

Target: `eduralph/pdca-harness @ main`, built on the folded wave base
`0eb56756d522105695103d92358d179c962acea1` (holds #934, #935, #936, #950 and #932).
Line numbers below are for the patched tree in `$PDCA_WORKTREE`.

## What the change does

One record, three readers. The spawn writes the record. `doctor` predicts the same
record before a run. `assemble` reads the record after the run. All three judge
it with one function, `state.posture_gap`, so the doctor row and the bundle use
the same words.

### (a) The posture record: `leaves.py`

- `_confine_and_seed` (`leaves.py:5133`) is the one place both Check sites spawn
  through (#936). It now takes a `posture` path and writes the record in both
  branches. A spawned leaf gets `_seeded_posture` (`:5065`). A refused leaf
  (`_LeafNotSpawned`, which is #936 (e)'s seed failure or an argv it cannot
  confine) gets `spawned: false`.
- `_seeded_posture` reads the `settings.json` that `_seed_sandbox_settings`
  actually left in the sandbox. It does not re-derive anything from config.
  `seeded` means `denyRead` landed in that file. `denies_reads` and `scrubs_env`
  also require `confine.confined`: a family the harness does not confine (codex,
  gemini, an unconfined generic) may never load that file. `widened_by` lists
  `unsandboxed_commands` when the seeded file carries `excludedCommands`. It
  lists `network_access` when `_network_widened` holds (`:4731`), which is the
  same predicate `_sandbox_argv` uses to add the codex flag. I extracted it so
  the two cannot drift.
- Call sites: the reviewer at `:5203` (`d / state.REVIEW_POSTURE`) and the
  advisory at `:5639` (`advisory_posture(d, leaf_id)`, `:5465`). Both sit just
  before the `$PDCA_TARGET` setup, which is the brief's cited peer.
- Stub leaves: `run_review` (`:3686`) and the stub branch of
  `run_advisory_leaves` (`:5614`) unlink a stale record.
- `_write_posture` (`:5092`): if the write fails, it unlinks any stale record.
  No record reads as weaker (fail closed). A stale clean record would not.
- `sandbox_posture` (`:5104`) gives doctor the same shape with nothing written.
  It calls `_check_leaf_confinement`, the spawn's own reading, so a leaf #936
  would refuse shows as `spawned: false` plus `not_spawned`. `plan=True` covers
  `_seed_plan_sandbox_settings`: seeded iff the profile has a scope flag, and
  never widened.

### (b) `posture_reason`: `config.py`

- Field at `config.py:258`. The strict parse at `:686-697` mirrors
  `network_access` (`:672-677`). A non-string, empty or whitespace value prints
  a `config: [leaves.sandbox] posture_reason …ABSENT…` line and reads as `""`.
- Passed to the constructor at `:877`. The template comment is in
  `template/pdca.toml.jinja` (the `[leaves.sandbox]` block).

### (c) doctor: `doctor.py`

- `_sandbox_expected` (`:226`) keeps its unconditional plan-advisory branch.
  For Check leaves it drops the exemption gate. It is now true when any
  command-mode reviewer or advisory has `settings_scope_argv` (codex stays
  excluded) or is confined per `sandbox_posture`. The second clause covers a
  generic/other-family leaf in a claude shape, which #936 confines and seeds
  with `failIfUnavailable`.
- #950's `nested user namespaces (bwrap)` row is unchanged (`:867-869`). It now
  shows in more instances, as the brief intends. The bwrap/socat rows keep
  today's platform behaviour. Only their hint text changed (`:861-863`),
  because "silently does NOT engage" stopped being true once #936 seeded
  `failIfUnavailable`.
- `_posture_rows` (`:278`) and the `== reviewer sandbox posture ==` section
  (`:871-875`) give one row per command-mode reviewer, advisory and
  plan-advisory leaf:
  - OK: "named-minimum deny of credential reads" (`state.POSTURE_CLEAN`). It
    never says "read-denying".
  - MISSING, required: any gap.
  - WARN quoting `posture_reason`: when a reason is set.
  - MISSING regardless of the reason: a leaf the harness will not spawn.
- `_check_postures(quiet=True)` stops `_sandbox_expected` from printing
  `_check_leaf_confinement`'s stderr notes twice.

### (d) SUMMARY: `assemble.py`

- `collect_needs_human` (`:421-425`) adds `_posture_items` (`:535`) as HUMAN with
  `no_verdict=True`. Same reasoning as an unverifiable gate: a rebuild cannot
  change a sandbox, and every Check records it again.
- `_weaker_posture` (`:491`) reads only the record. An unreadable record is a
  gap with no reason.
- `_reviewer_spawned_unrecorded` (`:518`) covers "spawned but no record". Live
  `cfg.reviewer.mode` decides only whether a record was expected, because a stub
  writes none. The posture itself always comes from the record.
- `_ran_nothing` (`:505`): a `startup-empty` or `sandbox-empty` placeholder
  means nothing ran under that posture. That placeholder is the §6 report, so
  no posture item and no §5 line. This covers the #934 case. The refused-spawn
  case is covered twice: `spawned: false` gives `posture_gap` `""`, and its
  placeholder is `startup-empty`.
- `_posture_line` (`:548`) prefixes the reviewer block and each advisory block
  in §5 (`:687-697`) with one line when a reason was recorded. It never adds a
  tick, and it neutralises `<!--` so an operator string cannot open an HTML
  comment over the rest of SUMMARY.

### `state.py`

- `REVIEW_POSTURE` / `ADVISORY_POSTURE_GLOB` (`:104-105`). `REVIEW_POSTURE` is
  in `DOWNSTREAM_OF_BRIEF` (`:162`) and the advisory glob is in
  `DOWNSTREAM_GLOBS` (`:201`). The advisory twin goes in the glob list because
  its name depends on the leaf id. That list is the one `_archive_iteration`
  and `is_resolved` both read, so an iterate archives it.
- Both are in `EVIDENCE_OWNERS` as Check-owned (`:279-280`), so the #976
  Do-hold and the bundle audit classify them. Leaving them unowned would make
  them "no state".
- `POSTURE_CLEAN` and `posture_gap` (`:319-350`) are the shared judgement.
  Only a positive `true` or an empty list counts, so a missing field is a gap.

### Docs

- docs 09 `[leaves.sandbox]` row: adds `posture_reason`.
- docs 05: a paragraph right after the claude/codex posture table (the "two
  grants" table) points to the doctor row, the record files, and §6/§5.
- docs 08: the doctor-rows list said the bwrap/socat rows ride on an exemption,
  which this change makes false. I corrected it and added the posture row. This
  is outside the brief's listed docs, but it was a doc this change made
  inaccurate.
- `engine/scripts/run-docs-check.sh`: lint clean, render + link audit clean.

## Things I decided and why

- **Record field names follow the brief** (`denies_reads`, `scrubs_env`),
  not the #855 iteration-2 hunks (`reads_denied`, `env_scrubbed`, `posture`).
  There is no `masks` field, per the 2026-11-09 decision.
- **The record is written before `_invoke`**, beside the target setup, not
  after the leaf returns. If the leaf dies, the bundle still says what posture
  it ran under. A test asserts the record is on disk when `_invoke` is called.
- **Binary-absent startup** (`FileNotFoundError` at spawn) writes a
  `spawned: true` record, because the leaf was attempted. `_ran_nothing`
  suppresses the posture item through the `startup-empty` marker. Without that,
  a codex leaf with a missing binary would raise a "tests could read your
  credentials" item for a leaf that never ran.
- **A refused leaf in doctor is MISSING even with a reason.** It is not a
  posture anyone can accept, because every review it should give would be a
  placeholder. This follows the brief's fail-closed catch-all.
- **Rejected: reading live config in `assemble`** (the brief forbids it).
  **Rejected: copying #855's `leaves.py` hunk** (it carries the mask).
- **Rejected: a new `posture.py` module** for `posture_gap`. `state.py` is
  already imported by leaves, assemble and doctor (lazily), and it already owns
  `REVIEW_POSTURE`. A new module adds a file and an import in three places for
  a function of about 30 lines.

## Tests

- `template/tests/test_doctor.py`:
  - Rewritten as the brief lists:
    - `test_project_sandbox_enabled_alone_says_nothing_about_a_leaf` became
      `test_a_claude_reviewer_needs_the_sandbox_deps_with_or_without_a_project_sandbox`
      (`:354`).
    - `test_a_family_that_cannot_be_bounded_needs_none_of_this` became
      `…_needs_no_claude_deps_but_is_reported` (`:369`).
    - `test_an_instance_with_no_sandbox_is_not_nagged` became
      `test_an_instance_with_no_exemption_still_gets_the_sandbox_rows` (`:428`),
      including #950's row with the probe mocked.
  - Also adjusted, not weakened:
    - `test_present_deps_pass` (`:342`) now uses a clean claude reviewer. With
      the exemption, the posture row is a required MISSING.
    - `test_a_codex_plan_advisory_leaf_needs_no_claude_deps` (`:400`) now
      asserts its MISSING posture row.
    - `test_a_stub_leaf_spawns_nothing_to_sandbox` also asserts there is no
      posture row.
  - New tests from `:460`: OK / named-minimum; exemption MISSING; reason WARN
    (plus `--strict`); codex with and without `network_access`, each with a
    reason; gemini; refused-to-spawn; one row per advisory; claude
    plan-advisory OK beside an exemption; five bad `posture_reason` values.
- `template/tests/test_external_dependency_section6.py`, `ReviewerSandboxPostureSection6`
  (`:279`). Config comes from `Config.load` on a written `pdca.toml`. The real
  `_run_review_sandboxed` / `_run_advisory_sandboxed` run with only `_invoke`
  faked, and HOME is isolated as `CheckLeafSandboxRefusal` does it. Covers:
  - the exact record
  - clean → nothing
  - widened claude → one item
  - codex + network → one item naming both, which blocks C6 and is HUMAN with
    no verdict
  - codex without network → one item
  - reason → one §5 line before the review and an empty §6
  - the record wins over moved config
  - no record or a torn record → item
  - per-advisory record
  - refused seed (ENOSPC on `settings.json`, with and without a reason) →
    placeholder only
  - `sandbox-empty` placeholder → no item
  - stub removes a stale record
- `template/tests/test_driver_slice.py`, `CheckLeafPostureRecord` (`:2757`):
  record on disk at `_invoke` time with exact content; codex advisory record;
  stub reviewer and stub advisory both remove stale records; iterate archives
  both records.
- Each record or doctor test reads files by literal name and asserts existence
  first, so the red leg fails on assertions, never on errors.

### Runs, all through the project's runner command (`cd template && PYTHONPATH=src python3 -m unittest …`, under `timeout`)

- Full offline driver suite with the patch: `Ran 3310 tests … OK (skipped=3)`
  (before the test-only literal-name edit). The three touched modules after
  that edit: `Ran 221 … OK`.
- Root template-repo suite, with copier from the pdca-pdca venv: `Ran 52 … OK`.
- Docs check: clean.

## Refute-your-own-test (forced)

- **(a) Genuine red? Yes.** I reverted every production hunk
  (`git checkout -- template/src`) and kept the tests. The three modules then
  gave `FAILED (failures=35)` and **0 errors**: every failure is an
  `AssertionError`, none is an import or attribute error. I re-applied the
  production diff and got `Ran 221 … OK`. Each part fails on its own
  assertions:
  - record: "the spawn wrote no posture record", `Lists differ`
  - `posture_reason`: "'config: [leaves.sandbox] posture_reason' not found"
  - doctor rows: `_row(...).startswith("OK"/"MISSING")` and "'leaf sandbox' not found"
  - §6/§5: "0 != 1"
  - The namespaces row is #950's and is not part of this bundle.
- **(b) Production path? Yes.**
  - The record tests run the real `_run_review_sandboxed` /
    `_run_advisory_sandboxed`, the real `_check_leaf_confinement`,
    `_seed_sandbox_settings` and `_deny_credentials`, with only the vendor CLI
    (`_invoke`) replaced.
  - The doctor tests run the real `doctor.run`. Only `_have` for bwrap/socat
    and `_nested_userns_probe` are patched, and that patch only stops the real
    host's AppArmor answering.
  - The §6 tests run the real `assemble_summary`, `collect_needs_human` and
    `cli._signoff`.
  - `posture_reason` is read through `Config.load`.
- **(c) Fixture includes the fault? Yes.**
  - The weaker postures are real configurations: a codex reviewer with
    `network_access = true` (this instance's own shape), a claude reviewer with
    `unsandboxed_commands`, and gemini.
  - The refused spawn really fails the seed write (ENOSPC on `settings.json`
    only).
  - The `sandbox-empty` case uses production `_review_unavailable(…, _FAIL_SANDBOX)`.
  - Torn and missing records are real files.
  - Nothing curates the weak leaf out.

## Housekeeping

`results/issue_917/.prod-only.diff.tmp` is a scratch copy of the production-only
diff, used to revert and re-apply for the red leg. The harness owns cleanup, so
I left it in place. It matches no `EVIDENCE_OWNERS` pattern, so it is not state.
No commit, push or PR was made.

## Commit-readiness

The target's only pre-commit hooks are the secret guard (forbid machine-local
files, gitleaks), and nothing touched matches them. There is no Python formatter
or linter in the repo config. Added lines stay within the file's existing
~100-column style.
