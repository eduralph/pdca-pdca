# Build notes — issue 642 / deferred-items-rechecked-and-grouped

Target: eduralph/pdca-harness @ main (`3047b92`). Line numbers below are on the patched tree
in `$PDCA_WORKTREE`, unless they are marked "base".

## What changed and why

The invariant to restore is that every open §6 row is a question that is still open, asked
once, and that what §6 renders and what a tick retires come from **one** reading of the
ledger. The patch therefore replaces the ad-hoc `_deferred_needs_human` (base
`assemble.py:671-700`) with one reader, `assemble.section6`, that `assemble_summary` renders
from and `autoiterate.retire_cleared` maps ticks back through.

- `template/src/pdca_harness/assemble.py:673-835`: new `Section6Row` / `Section6`,
  `_settled_gate_row` (:702), `_group_label` (:721), `_grouped_row_text` (:732), `read_gates`
  (:740), `section6` (:750), `section6_rows` (:826, which handles an unreadable ledger as
  before: this round's rows plus `UNREADABLE_LEDGER_ITEM`).
  - **Fault 1 (gate rows):** an entry `<check> FLAKY — `, `<check> FAILED (gating) — ` or
    `<check> unverifiable — ` is hidden when this round's `check-gates.json` has at least one
    row with that exact `check` and every such row is `result == "pass"` and not `flaky`
    (:702-718). It is never removed from the ledger: rendering writes nothing, and it is in
    `Section6.hidden`, which retirement excludes.
  - **Fault 3 (one question, many rows):** an entry that opens with a `_CANONICAL_LABELS`
    label followed by ` — ` and has at least 8 whitespace tokens (`_GROUP_MIN_WORDS`, the same
    tokenisation as `act._norm`, `act.py:871`) is grouped. Joining it are this round's rows
    with the same label that are HUMAN and not `no_verdict` (the same predicate as
    `autoiterate.deferrable`). IMPL and STANDING rows never join. A group renders only if it
    holds at least one ledger entry and more than one distinct wording. Otherwise every row
    renders as today, which is what keeps (f) byte-identical. The group is rendered at its
    first member's position as `<first wording> (raised N×; also: "<w2>"; "<w3>")` (:732-737).
    The first wording is this round's, if there is one, else the oldest entry.
  - `assemble_summary` now renders `section6_rows(...)` (:601-604).
  - Supersedes (1): the flaky comment is rewritten at :431-437. Supersedes (2): the old
    "never deduplicated fuzzily" docstring is gone. `section6`'s docstring states the new
    rule (grouped by label, never by similar wording, every wording shown in full, a tick is
    consent for all of them).
- **Fault 2 (prose becomes an item):** `assemble._declared_external_deps` now requires
  `_DECLARED_DEP_RE` (:1208-1209), which is the marker, then `external dependency`, then a
  separator (`:`, `—`, `–`, `-`, `--`), then a declaration that is not empty, `.` or `none`
  (any case, with or without a final period). The item text is unchanged
  (`external dependency: <dep> — …`), so `dependency_halt._AFTER_MARKER_RE` and
  `declared_dependencies` (`dependency_halt.py:76-96`) needed no change. They read the same
  parser, so the Do halt follows automatically.
- `template/src/pdca_harness/autoiterate.py:351-460`: `retire_cleared` rebuilds the rendered
  rows with `assemble.section6(d, items, assemble.read_gates(d))` (:418). Each row stands for a
  set of ledger entries: none for a fresh row, one for an entry, all of them for a group.
  - An exact tick on a row retires the row's entries.
  - Otherwise an exact tick on one entry's own text retires that entry. This is the "older
    attempts" case: a SUMMARY rendered one row per entry.
  - Otherwise the tick is an edit. It is matched with `_same_finding` against the rendered
    rows, and it retires only on a unique hit.
  - Protection keeps the two #335 tiers. An exact open row protects only what it stands for.
    An edited open row protects every row or entry it matches.
  - Hidden entries are neither rows nor own-text candidates, so they are never retired.
  - Bare strings in `fresh` (the existing tests' call shape) are treated as items of unknown
    kind, which never join a group.
- `template/src/pdca_harness/driver.py:376-378`: `_retire_cleared_deferrals` now passes
  `assemble.collect_needs_human(d, cfg)` items, not just their texts. Grouping depends on
  kind, so the texts alone would rebuild a different §6. Docstring at :362-370.
- `docs/07-crosscutting.md:505-527`: ledger paragraphs. This adds the hiding rule, the grouping
  rule, the consent ruling (3) in user words, and the retirement of grouped and legacy rows.
- `template/tests/test_autoiterate.py:2433`: comment only. It named the removed
  `_deferred_needs_human`. No behaviour cell is restated.

## Alternatives ruled out

- **Grouping by `path:line` or fuzzy text:** the brief rules it out, because unrelated
  findings got merged.
- **Keeping `_deferred_needs_human` and adding a separate grouping pass in `retire_cleared`:**
  that would be two readings of the ledger, which is exactly #335. One function serves both.
- **Making a group's edited-tick matching also consider each member's own text:** an edit of
  a grouped row always contains its first wording, so that would always give two hits and
  make an edited tick on a group retire nothing. The brief says "today's `_same_finding`
  rules, applied to the row as rendered", so edits match rendered rows only. Own-text
  matching is exact-only, for legacy SUMMARYs.

## Residuals for the human

- An edited tick in a **legacy** SUMMARY (one row per entry) is matched against the new
  grouped row. Say the human edited and ticked one wording and **deleted** its sibling's row,
  then iterated after the update. The edit can uniquely match the group and retire the
  sibling too. If the sibling's row was left open, it protects the sibling (an exact own-text
  match). This needs a legacy SUMMARY, an edit and a deleted row together. I left it, because
  the brief prescribes rendered-row matching for edits.
- A plan-advisory finding that joins a group (HUMAN, canonical label, ≥8 words, and a ledger
  entry of that label) no longer has its own row. `carry_plan_advisory_ticks` matches ticks
  by exact text, so a tick on the group does not record it in `plan-advisory-cleared.json`.
  It fails safe: it renders again next round. Not covered by the brief's cases.
- `raised N×` counts distinct wordings (normalised), not rounds. The ledger does not record
  rounds, and the brief keeps the ledger format unchanged.
- Run artifact: I wrote the T3 log to `$PDCA_WORKTREE/.t3.log` (untracked, not in the patch).
  The harness reclaims the worktree.

## Test — `template/tests/test_deferred_rows_section6.py` (new, 20 tests)

It drives `assemble.assemble_summary` on real bundle files (`brief.md`, `check-gates.json`,
`check-review.md` with a real verdict table plus the standing V row, and
`deferred-findings.json`). It drives the iterate call site `driver._retire_cleared_deferrals`,
`assemble._declared_external_deps` and `dependency_halt.declared_dependencies`. Coverage:
(a) all three forms are hidden on a clean pass and shown on pass+flaky, fail, unverifiable,
pending, deferred, none, no row, and a shared `check` with one unclean row. (b) A later red
round shows the row again, the ledger bytes are unchanged, and the entry is not retired by
absence or by a resembling edited tick. (c) Ten prose/none/empty shapes, and four documented
shapes in either case, bulleted or not. (d) Order, count, full wordings, one physical line,
and `act._norm` equality; short wordings, unlabelled, leaf-status and IMPL rows stay apart.
(e) Ticked, open, edited and legacy SUMMARYs. (f) No ledger gives §6 equal to
`collect_needs_human` rendered one row per item.

Runs, all through the project's runners:

- C4 `engine/scripts/run-verify.sh` (with `PDCA_BUNDLE` set to this output dir and
  `PDCA_WORKTREE`): `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`. Red leg:
  `FAILED (failures=21)` (subtests counted), 0 errors, 0 load failures. Green: `Ran 20 tests …
  OK`.
- Named suites (`test_autoiterate`, `test_external_dependency_section6`,
  `test_builder_dependency_halt`, `test_evidence_provenance`): 236 tests OK.
- T3 `engine/scripts/run-suite.sh`: driver suite 4203 tests, with 1 failure and 1 error. Both
  are sandbox-environmental and in files this patch does not touch:
  - `test_leaf_sandbox_install…test_real_installed_copy_nests`: the bwrap copy is not
    trusted.
  - `test_leaf_workspace_admission…keyring`: network denied.

  The root suite had 3 errors (`test_render_and_run`, `test_render_cli_name`,
  `test_update_compat` setUpClass), all `PermissionError: Operation not permitted` from the
  copier render copy in this sandbox. None of these import `assemble` or `autoiterate`
  behaviour that changed.

## Refuting my own test

- **(a) Genuine red? Yes.** `run-verify.sh` reverted the production hunks (`assemble.py`,
  `autoiterate.py`, `driver.py`) and the module failed 21 assertions with no errors. The
  checks that stay green on the base are the intended guards: (f), short wordings, a single
  entry, unlabelled/leaf-status entries, and the canonical-check gate row never grouped.
  Every (a), (c), (d) and (e) case is red.
- **(b) Production path? Yes.** It calls `assemble.assemble_summary`,
  `driver._retire_cleared_deferrals` (which calls `collect_needs_human` and
  `autoiterate.retire_cleared`), and the real parsers. Nothing is mocked or copied.
- **(c) Fixture includes the fault? Yes.** The ledger holds the actual faulty shapes: the
  three gate-row forms with a passing `C4 x` row, three T5 wordings plus a real reviewer
  table row of the same label, and the wrapped `No\nNEEDS-HUMAN external dependency.` prose
  from issue_776. The unclean-gate cases inject each non-clean result, and duplicate `check`
  rows are included.

## Commit-readiness

The target has no Python formatter or linter configured: no ruff/black/flake8 in
`.github/`, `template/pyproject.toml.jinja` or CONTRIBUTING. Its pre-commit hooks are the
secret guard (gitleaks plus a forbidden-file check), and this patch touches none of those
paths or secrets. All files compile, added lines stay within the repo's ~100-column style, and
`docs/publishing/tools/lint_docs.py` prints `lint_docs: OK`.
