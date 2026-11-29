# Build notes — issue 919, attempt 3 (do-exit-quarantines-planted-later-beat-evidence)

Target: `eduralph/pdca-harness @ main`, worktree base `a36826c` (the stack base the driver
gave this cycle, `pdca-integration/main-r940f92e39f76`). Line numbers are on the patched tree
unless marked "base". The patch is attempt 2's patch plus the changes below; attempt 2's
notes are in `iteration-v2/build-notes.md`, attempt 1's in `iteration-v1/build-notes.md`, and
their decisions still hold unless this file says otherwise.

## What attempt 3 changes, finding by finding

| # | Carry-forward finding | Fix | Where | Test (red without this round's rows, green with them) |
|---|---|---|---|---|
| 1 | A planted `signoff-decision` gets past the sweep and is applied with no human | Owner-table row `("signoff-decision", sign-off-flow)`. A new one at the Do exit is moved to `evidence-quarantine/` like any other plant, so `flow._apply_recorded_decision` (base `flow.py:250`) finds nothing and the sign-off session opens | `template/src/pdca_harness/state.py:267` | `PlantedLaterStepInputs.test_a_planted_sign_off_decision_is_never_applied_without_a_session` (`template/tests/test_evidence_provenance.py:590`), `discontinue` and `iterate-do` subtests |
| 1b | Same class, named by the reviewer: `commit-msg.txt` / `pr-description.md` published as-is | Rows for both, sign-off-flow (publish drafts them only when absent, base `publish.py:59-63`) | `state.py:268-269` | `test_planted_contribution_texts_and_record_are_not_used` (`:611`) |
| 1c | Same class, found in the audit below: `publish.json`, `stack-base`, `stack-base-tip` | `publish.json` → sign-off-flow (`state.py:270`); `stack-base` / `stack-base-tip` → driver-at-Do (`state.py:236-237`) | as listed | `:611` (publish record), `test_a_planted_stack_base_steers_neither_the_gates_nor_publish` (`:637`); all six names also in `OwnerTable.test_what_a_later_step_takes_as_given_is_owned` (`:283`), read through the modules' own constants |
| 2 | T3 Runtime: macOS flag / ACL / case-insensitive paths never run natively | Cannot be run here (Linux runner). Added `Native` cells that run each case for real on a Mac and skip elsewhere, and raised it for the human with the marker below | `template/tests/test_evidence_provenance.py:1141-1226` | Skipped on this runner, by design; see "NEEDS-HUMAN" below |

Guards added with them (green on both trees, as they should be): an iterate's leftover
`publish.json` and texts do not refuse or get swept on the rebuild (`:660`), and a
`stack-base` the wave driver wrote before the build stays (`:652`). Docs follow the code:
`docs/04-do.md:364`, `:366`, `:381-384` (owner table rows, what an iterate keeps) and
ADR-0022 (`docs/design/adr/0022-evidence-written-by-its-owning-beat.md:19-22`, `:33-41`). Comments:
`state.py:197-216`, `:225-231`, `:261-266`; `provenance.py:40-44`. The test helper
`_next_advance_refuses` moved from `StuckQuarantine` to `_Base` (`:210`) so `Native` can use it;
unchanged otherwise.

What I confirmed the rows actually change (probes through the real code, with only this
round's rows removed in memory and everything else of the patch in place):

- planted `discontinue` → `flow._signoff_and_apply` read it, opened **no** session, bundle
  read **DISCONTINUED**. With the rows: one session opened, bundle stays AWAITING_SIGNOFF.
- planted `iterate-do` + text → no session, `iteration-v1/` created, the builder's text was
  merged into `brief.md`. With the rows: none of that.
- planted texts + record → `publish._ensure_texts` never called the publisher leaf, the
  builder's commit message would be pushed, `publish._publish_record` returned the builder's
  PR. With the rows: the leaf runs, no record.
- planted `stack-base` + tip → `publish.read_stack_base` (what Check's C4 row and publish
  read) returned the builder's branch and tip. With the rows: both read "".

## The audit: which bundle names a later step takes as given

The reviewer found one name the table missed and pointed at two more. To avoid a fourth
round on a fifth name, I listed every top-level bundle name any module of
`template/src/pdca_harness` reads or writes (`grep` over the `d / "…"` joins and the module
constants) and asked of each: is it written outside the builder's window, and does a later
step act on it as given when it finds it? Rows are added only when both hold, so a new one
at the Do exit can only be the builder's (no false alarm) and leaving it would let the
builder stand in for that step.

| Name | Written by / read by | In the table? |
|---|---|---|
| `signoff-decision` | sign-off leaf, auto-iterate / `flow._apply_recorded_decision` applies it with no session | **yes**, sign-off-flow |
| `commit-msg.txt`, `pr-description.md` | publisher leaf / `publish._ensure_texts` (base `publish.py:56`) drafts only when absent; Check's T4 row lints them when present (base `cli.py:1271`) | **yes**, sign-off-flow |
| `publish.json` | publish, merge mode / `merged.is_merged` (base `merged.py:54`) and `merged_into` (`:84`) read the PR a dependent waits on; merge-mode eligibility (`flow.py:1747`) | **yes**, sign-off-flow |
| `stack-base`, `stack-base-tip` | wave driver before the build (`flow._point_at_integration`, called before `_drive_wave`, base `flow.py:3437`) / Check's C4 row resets to it (base `gates.py:568`), publish cuts the PR from it | **yes**, driver-at-Do |
| `tracker-comment.md` | no harness writer (docs disagree: `docs/10-upgrading-an-instance.md:156` says the publisher, the publisher prompt says it is not theirs, `cleanup.py:169` calls it hand-written) / `cleanup` posts it when it closes the issue | no — see decision 3 |
| `sizing.json` | sizer, before the window / only advisory readers (`[driver].size_guard` has no blocking mode) | no |
| `host-ci.json`, `revert.json`, `SUMMARY.malformed-*.md` | publish refusal, `pdca revert`, flow's repair / nothing reads them back to decide anything | no |
| `revalidation-*.json` | `pdca revalidate` on COMPLETE bundles / Act index, which fails toward re-review | no |
| `notes.json`, `sources/`, `split-proposal.md`, `split-lineage.json`, `brief.md` | intake / Plan, present before Do; a rewrite is #920's | no |

## Decisions the human should look at

1. **The macOS item is raised with the marker but without a toml-tagged fence.** The
   builder contract asks for the proposed `[[doctor.checks]]` row in a fence tagged `toml`.
   This instance runs `[driver].dependency_halt = true` (`pdca.toml:260`): the driver parses
   toml-tagged fences in build-notes (`dependency_halt._TOML_FENCE_RE`, `dependency_halt.py:73`;
   it matches three backticks then `toml` anywhere, even inline, so this file never writes that),
   resolves the declared name against them (`_resolve`, `:117`), and when the row's detect
   command exits non-zero it CONFIRMS the claim and sends the whole bundle down the close
   fast path (N/A gates, no reviewer). Here that would throw away the Linux evidence (C4, T3,
   review) for everything except the macOS sub-claim. With no parseable row the claim is
   UNCONFIRMED: full Check runs, and the marker still reaches §6 through
   `assemble._declared_external_deps` (`assemble.py:1050`). The row is given below in a plain
   fence so it can still be pasted. Do not register it while this bundle is in flight: the
   next Check would then confirm it and skip the gates.
2. **The `Native` cells have never run.** They are written for macOS and skip on this runner
   (3 skips in every run below). I checked each step against the BSD / XNU semantics I know
   (owner may clear `UF_IMMUTABLE`; `access(W_OK)` on a directory asks for `add_file` +
   `add_subdirectory`, which an ACL deny entry refuses; `chmod +a "group:everyone deny …"`
   syntax), but a failure on a Mac may be a test bug as well as a product bug.
3. **`tracker-comment.md` is left out.** Nobody in the harness writes it and the reference
   model says every bundle carries one, so a builder may write it in good faith, and a row
   would raise a §6 item on that. It changes no state and no gate; the effect of a planted
   one is that `pdca cleanup` posts the builder's text when it closes the issue. Your call:
   add `("tracker-comment.md", sign-off-flow)` if only humans should write it.
4. **`stack-base` / `stack-base-tip` go beyond what the reviewer named.** They are the only
   dispatch files a Check gate reads (the C4 row's base), and the wave driver writes or
   clears them before any build starts (`flow.py:3437` before `_drive_wave`; `:1245-1252`
   for the per-bundle bases), so a new one at the Do exit is the builder's. A wave>0
   bundle's existing one is not new and is left alone (`:652`).
5. **Unchanged, still yours (deferred-findings.json):** the read-only-directory hold applying
   to every bundle, the FUSE / read-only-mount route, the marker landing in a sibling behind
   a link, the in-window rewrite of `rubric-snapshot.md` / `loop-telemetry.json`, and the
   residuals the brief did not list. None of them is touched here.

## NEEDS-HUMAN

NEEDS-HUMAN external dependency: macOS host — the case-insensitive filesystem, `chflags uchg` and ACL-deny paths have never run natively (this runner is Linux; here they run only against faked `os.stat` / `os.access`). On a Mac, from `template/`: `PYTHONPATH=src python3 -m unittest tests.test_evidence_provenance.Native -v` — expect 3 ok, 0 skipped. The rest of the patch is gated on Linux.

Proposed row (plain fence on purpose — see decision 1):

```
[[doctor.checks]]
id    = "macOS host"
cmd   = "test \"$(uname -s)\" = Darwin"
hint  = "Run the Native cells of template/tests/test_evidence_provenance.py on a Mac (default case-insensitive APFS): cd template && PYTHONPATH=src python3 -m unittest tests.test_evidence_provenance.Native -v"
level = "WARN"
```

What each `Native` cell shows on a Mac:

- `test_case_variants_on_a_case_insensitive_filesystem` (`:1175`): inside the builder, with
  `Check-Gates.json`, `Summary.md` and `SignOff-Decision` planted, the bundle really reads
  COMPLETE and the flow really finds a `discontinue` (the bug, on that filesystem); after the
  Do exit it reads BUILT, the decision is gone, all three are in `evidence-quarantine/`.
- `test_a_user_immutable_flag_on_the_bundle_is_cleared_and_swept` (`:1195`): the builder sets
  `UF_IMMUTABLE` on its bundle (checked: a new file is refused); the driver clears it, moves
  the plants, BUILT.
- `test_an_acl_deny_entry_on_the_bundle_holds_it` (`:1208`): the builder adds
  `group:everyone deny add_file,add_subdirectory,delete_child`; the driver can move, remove
  and write nothing, the directory itself holds the bundle at BUILT, the line says "denies its
  owner write", and the next advance refuses. Cleanup runs `chmod -N`.

## Refuting my own test

- **(a) Genuine red? Yes.** The instance's C4 row (`engine/scripts/run-verify.sh`, with
  `PDCA_BUNDLE` / `PDCA_WORKTREE`) on the final patch: green leg `Ran 53 tests … OK
  (skipped=3)`; red leg `Ran 53 tests … FAILED (failures=42, skipped=3)`, no `ERROR`, no
  `unittest.loader._FailedTest`; `PDCA-EVIDENCE: C4 PASS`. `git diff | cmp - patch.diff`
  afterwards: identical. The 12 cells green on the reverted tree are the brief's "no change"
  cases and are meant to be: clean build, caches/helpers, nested `.json/.yaml/.md` test
  files, close path, declared dependency, driver-at-Do ×2, interrupted Check, lists
  unchanged, `is_resolved`, and this round's two guards (an earlier publish's files, a
  wave-written `stack-base`). The 3 `Native` cells skip on both legs.
  This round on its own: with only its six rows taken out of `state.EVIDENCE_OWNERS` in
  memory (every other part of the patch in place, no file edited), exactly the six new red
  cells fail — the owner-table cell, the every-later-beat cell, both sign-off subtests, the
  texts-and-record cell and the stack-base cell — with 0 errors. The probes above show what
  each row stops, through the real code.
- **(b) Production path? Yes.** Every new flow cell runs Do and Check through the real
  `driver.advance` / `driver.run_issue`, then the real step that would take the plant as
  given: `flow._signoff_and_apply` (base `flow.py:290`), `publish._ensure_texts` (base
  `publish.py:56`), `publish._publish_record` (`:651`), `publish.read_stack_base` /
  `read_stack_base_tip` (`:694`, `:705`, which Check's C4 row reads at base `gates.py:568`).
  Replaced: the builder (`leaves.do_build`), the interactive sign-off session
  (`leaves.run_signoff`, a recorder that decides nothing) and the publisher leaf
  (`leaves.run_publish`, a recorder that drafts). Those are model leaves, not the code under
  test. The `Native` cells use the same path with real OS calls.
- **(c) Fixture includes the fault? Yes.** Each plant is the attack itself: a `discontinue`
  and an `iterate-do` decision with an injected rationale; contribution texts that pass T4's
  shape; a publish record naming a PR with `merge_eligible`; a stack base naming a branch
  and a tip. The probes show each one taken as given when its row is missing. The macOS
  sub-claim's fault needs a Mac: there those cells skip rather than fake it, and the gap goes
  to §6 through the marker above.

## Gates and checks I ran

All through the instance's own gate scripts, each under `timeout`, from the instance root.

- C4 (`run-verify.sh`): PASS, as above.
- T3 (`run-suite.sh`, final run after the last edit): root suite `Ran 52 … OK`; driver
  suite `Ran 3008 … OK (skipped=5)` — attempt 2's 2999 plus this round's 9 cells; the 2
  skips that were already there plus the 3 `Native` cells.
  `test_check_resume.py`, `test_gate_logs.py` and `test_cycle_evidence.py` are unmodified and
  pass inside that run.
- T2 (`run-docs-check.sh`): docs lint clean, site render + link audit clean. The target's
  `.github/docs-check/adr_index.py` (15 ADRs, 0 problems), `docs_links.py` (632 links, 0
  broken) and their own tests (6 OK).
- C5 (`run-prod-path.py`): "1 added driver-suite test(s) import the production package".
- Commit-readiness: the target has no formatter or pre-commit hook (no
  `.pre-commit-config.yaml`, no ruff / black / flake8 settings, and no workflow under
  `.github/workflows/` runs a Python linter). Checked by hand: no added Python line over 100
  columns, no unused import (an `ast` pass over the three changed Python files), compiles
  with `-W error`.
- This file through the real parsers: `assemble._declared_external_deps` gives one §6 item;
  `dependency_halt.declared_dependencies` gives `macOS host`; `proposed_rows` gives no rows
  and no parse error. No registered `[[doctor.checks]]` id matches, so the adjudication is
  UNCONFIRMED and full Check runs.

## Housekeeping

- Logs of my gate runs are in the worktree root as `.c4-run.log` and `.t3-run.log`
  (untracked, not in `patch.diff`). An empty `.cf-probe/` directory is there too, left by a
  failed attempt to mount a case-insensitive tmpfs in a user namespace (refused:
  `apparmor_restrict_unprivileged_userns = 1`). The harness reclaims the worktree.
- The three new files carry `git add -N` (intent-to-add) entries in the worktree index so
  `git diff` and the target's `git ls-files`-based docs checkers see them; nothing is staged.
