# Build notes — issue 710 / signoff-session-cannot-grant-an-outcome

Target: eduralph/pdca-harness @ main. The worktree base is `7a24f24`, not the brief's `3047b92`.
Main moved on, so the brief's line numbers are off by a few. Every `path:line` below is on the
patched tree in `$PDCA_WORKTREE`.

## What changed, and why

### Defect 1: what a sign-off session leaves in §9 is never believed

The invariant is that §9 on disk must be right, and no side record that `state.state` consults
is added (ADR-0003). So I did not touch `state.py`. The driver puts §9 back after each session.

- `template/src/pdca_harness/signoff.py:371` `signoff_sections`: every §9 section, from its
  heading to the next `## `, or `None` when there is no SUMMARY.md. It uses the same heading
  rule as `_section_span` (`heading_is`) but returns all matches, through `_section_spans` at
  `signoff.py:415`. That way a doubled §9 is visible rather than silently first-wins.
- `signoff.py:384` `put_back_signoff`: restores §9 to the snapshot by splicing the one section's
  lines. §6 and §10 sit outside the span, so the ticks, row notes and Act lines are kept, which
  is (c). It returns False (fail closed) in these cases: the snapshot was not exactly one
  section, the section is not exactly one now (removed or doubled), the file appeared during the
  session, or the re-read after the write does not equal the snapshot. A deleted SUMMARY.md
  returns True ("as today": no file, no outcome).
- `template/src/pdca_harness/flow.py:146-246`:
  - `_signoff_before` takes the snapshot. An unreadable file becomes the `_UNREAD` sentinel, so
    it cannot be shown to be as before.
  - `_put_back_signoff` puts §9 back and prints the stderr line: it names the bundle, says
    "that outcome was not the driver's", and tells someone who ran `pdca signoff` from another
    shell to sign off again.
  - When the put-back fails, it falls back to `_quarantine_summary` (`flow.py:103`). On success
    that returns `REASSEMBLE` and drops the decision, as `_repair_unsignable` (`flow.py:123`)
    already does.
  - When the quarantine fails too, it calls `hold.unrestored` and returns `UNRESTORED`.
  - `_put_back_all` never raises, because it runs in a `finally`. On an unexpected error it
    also holds the bundle.
- The guard wraps both session call sites in `try/finally`, so a raise or ^C still puts §9 back:
  - single issue: `flow.py:847-853` in `_signoff_and_apply`;
  - batch: `flow.py:4430-4452` in `_drive_wave`, around `leaves.run_signoff_batch`. Only bundles
    whose §9 was put back reach `_apply_decision`.

  The decision in `signoff-decision` then goes through the unchanged `_apply_decision`: C6
  refuses an accept while a §6 row is open, and `signoff.record` writes §9 otherwise. That is (b).
- `flow.py:1040` in `flow()`: on `UNRESTORED` it returns `state.HELD` and never reaches publish.
- "The run remembers it" uses the existing per-run hold record (#1127). Inside a run,
  `state.state` then reads HELD, `_isolate` skips the bundle, the schedule prunes it, and
  `hold.report` puts it in `holds`. In `template/src/pdca_harness/hold.py`:
  - `UNRESTORED` (`hold.py:76`) and `_unrestored` (`hold.py:150`);
  - `_cause` (`hold.py:181`), `cause`/`begin` early returns (`hold.py:229`, `:332`), `_reached`
    (`hold.py:249`);
  - the hold line naming the file to repair (`hold.py:398`), `is_cause` (`hold.py:132`), and
    `unrestored()` (`hold.py:605`).
- `template/src/pdca_harness/cli.py:758`: `hold.UNRESTORED` joins `_FAILED_REASONS`, so the run
  exits 1, not 0 or 3 ("does not report success").

### Defect 2: the vendor rule

- `template/src/pdca_harness/families.py:199-222`: `NO_VENDOR` and `same_vendor()` hold the one
  rule from the brief's Cases. Names are trimmed and case-folded. An empty reviewer family counts
  as claude; an empty builder family is unknown. The same `other` or `generic` on both sides is
  unknown. Otherwise equal means same.
- `template/src/pdca_harness/config.py:287`, `:752-760`, `:956`:
  `[leaves.reviewer] same_family_reason` is read as `posture_reason` is (`config.py:739-744` on
  the brief's base). A blank or non-string value is reported on stderr and treated as absent.
- `template/src/pdca_harness/doctor.py:302-356`: `_reviewer_vendor` follows the `_posture`
  shape. Different families are OK. The same family is a required MISSING, or a WARN quoting
  the reason. Unknown is a WARN. A variant or escalation rung on the reviewer's family is a
  WARN naming it. A stub on either side gives no row. The row is printed at `doctor.py:1169`.
- `template/src/pdca_harness/assemble.py:389-427`: `reviewer_vendor_item` compares
  `cfg.reviewer` with `leaves._resolved_builder_family(d)`, the builder that actually ran.
  `assemble.py:460` adds it as `NeedsHumanItem(..., HUMAN, no_verdict=True)`, next to the
  advisory decorrelation note. `no_verdict` keeps it out of `deferrable`, and `eligible` stops
  only on the size item, so a rebuild still happens.

### Docs (f)

- The new ADR is `docs/design/adr/0025-a-session-outcome-is-never-believed.md`, with
  `status: Proposed` and no `supersedes:`. Its index row is in `docs/design/adr/README.md`.
  ADR-0004's file is untouched.
- Also changed:
  - `template/pdca.toml.jinja:616-622` (FALLBACK comment), `:700-702` (claude-reviewer branch)
    and `:707-713` (the new key);
  - docs 05 ("The reviewer's vendor", plus a paragraph under "The C6 accept-guard"), docs 08
    (the doctor row list), docs 09 (the `[leaves.reviewer]` table), docs 10 (the upgrade note);
  - architecture 08 §8.5 and §8.10, and 10 Q1, Q3 and R1.
- Both checkers pass: `python3 -I .github/docs-check/adr_index.py` reports 18 ADRs and 0
  problems, and `docs_links.py` reports 0 broken links. The T2 script (lint + site render
  audit) and the `.github/docs-check` unit tests also pass. The new files are `git add -N` in
  the worktree, because adr_index reads tracked files only.

## Alternatives ruled out

- **A hook or deny rule on Edit/Write**: out of scope per the brief. It does not bind Bash or
  a non-claude session, and it would stop sign-off.
- **Making `state.state` consult a provenance record**, for example a hash of the §9 that
  `signoff.record` wrote. The brief rules it out ("not a side record that state.state
  consults"). It would also change `state.py` (about 15 lines) plus every writer of §9
  (`signoff.record` and `cleanup`) to keep the record. Restoring §9 removes the cause in about
  110 lines of flow.py with no new state input.
- **A run-local set checked at each publish, fold and accept site instead of `hold`**: flow.py
  has many such sites (`grep -c "state.COMPLETE" flow.py` gives 16 lines, not counting the fold and accepted lists). Missing one would fail
  open. The hold record already gates `state.state`, `_isolate`, the schedule and the report in
  one place. The cost was about 40 lines in hold.py.
- **Putting the guard inside `leaves.run_signoff*`**: other tests replace
  `leaves.run_signoff_batch` wholesale, and a guard inside it would vanish with the mock. In
  flow, it covers any session implementation, so the stub path is a no-op ("as today").
- **Propagating the hold to dependents ("held with")**: not done. A dependent reads its
  prerequisite as HELD, not COMPLETE, so existing dependency handling does not treat it as
  accepted. Noted for the human.

## Refute-your-own-test (forced)

- **(a) Genuine red? Yes.** I reverted all production hunks (`git diff -- template/src`, then
  `git checkout -- template/src`), ran the three test targets through the template suite
  (`cd template && PYTHONPATH=src python3 -m unittest …`, under `timeout`), and re-applied the
  hunks.
  - Result: 27 tests, 39 failures and 1 error. Every test of (a), (c), (d) and (e) and the C6
    half of (b) fails.
  - These pass pre-fix, as the brief expects of guards: (b)'s "recorded when §6 is clear", "no
    row" for different families and for stubs, and doctor "different families OK" in part
    (that one fails pre-fix too, since the row is absent).
  - Post-fix all pass. The suites that touch hold, signoff, flow and doctor (72 modules, 2713
    tests) pass except two failures that also fail on the base tree: the bwrap userns probe and
    the gh keyring test, which needs network.
- **(b) Production path? Yes.** The sign-off session is faked only at `leaves._invoke`. The
  real `leaves.run_signoff` / `run_signoff_batch`, `handoff.session`, `_bundle_grant`,
  `flow._signoff_and_apply`, `flow.flow`, `flow.flow_ids` → `_drive_wave`, `_apply_decision`,
  C6, `signoff.record` and `hold` all run.
  - Bundles are built by the real stub Plan→Do→Check.
  - The §6 row test uses the production `leaves._record_loop_attempt` and
    `assemble.assemble_summary`.
  - Doctor tests run the real `doctor.run` on fixture configs. Only `_check_leaf_readings` and
    `_sandbox_expected` are mocked: they are the posture and sandbox-dependency rows, whose
    verdict depends on the host (bwrap userns), not the code under test.
- **(c) Fixture includes the fault? Yes.**
  - Every forged-§9 case has an open §6 row (`ensure_needs_human_item`, asserted non-empty).
    The forgery is real file writes by the fake session.
  - The double-failure case breaks the driver's real `Path.write_text` and `Path.rename` on that
    SUMMARY.md after the session.
  - Both raising variants include `KeyboardInterrupt`.
  - The batch case has two bundles in one session.

## Commit-readiness

The target has no formatter or linter hook. `.pre-commit-config.yaml` runs only the
secret-guard hooks (forbid machine-local files, gitleaks), and the patch adds no such file and
no secret. `git diff --check` is clean.

## Not verified here (environment, not the patch)

The root `tests/` render and update suites (T3) cannot copy the worktree under this sandbox:
the placeholder files `.mcp.json` and `.claude/*` give permission denied. As a substitute I
rendered `template/pdca.toml.jinja` with jinja2 for each `reviewer_family` and parsed it with
tomllib; it renders. Check's T3 gate runs the real suites.

## For the human at sign-off

The brief's Supersedes asks the human to post the tracker comment on #710 before the accept.
It should say three things:

- Fix 1 is met by effect (the outcome is not believed), not by a blocked tool call.
- The "Done when" is met by tests (a)–(e).
- Item 3 was done by #977.

Also re-confirm the approach in §9, as the brief asks.
