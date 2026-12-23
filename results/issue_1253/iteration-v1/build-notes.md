# Build notes — #1253: a deferred gate row is settled in §6 by a clean pass of that gate

Target: eduralph/pdca-harness @ main. The worktree HEAD is `f6eb946` ("pdca-integrate: issue_1252"),
the integration tip the harness gave me. Line numbers below are on the patched worktree.

## The one shared decision (the Invariant to restore)

The rule that matches a ledger entry to this round's gate rows is written **once**:
`assemble.settled_deferred(ledger, gates)` — `template/src/pdca_harness/assemble.py:726`
(forms at `:723`). Both readers call it:

- **What §6 shows:** `assemble._deferred_needs_human` (`assemble.py:673`) adds its result to the
  `seen` set, so a hidden entry is skipped like a re-raised one. `assemble_summary` passes in the
  `gates` it already parsed (`assemble.py:604`).
- **What a tick may retire:** `driver._retire_cleared_deferrals` (`driver.py:384-385`) calls it on
  `check-gates.json` as it is at the iterate, and passes the result as `hidden=` to
  `autoiterate.retire_cleared` (`autoiterate.py:354`). There, a hidden entry is treated as the
  peer the brief cites treats a `fresh` row: it can be hit (exact or by `_same_finding`) but a hit
  on it never retires (`autoiterate.py:413-415`, `:438-439`). So a word-for-word tick on it, an edit
  that could be of it, and an edit that could be of it *and* a visible entry (two hits) all retire
  nothing. A tick on another visible entry still retires that entry.

Rule (in `settled_deferred`): an entry is hidden iff it opens with `<check> <form> — ` (forms
`FLAKY`, `FAILED (gating)`, `unverifiable`; compared after `autoiterate._norm`) for at least one
`check` in this record, and every row of every such `check` has `result == "pass"` and a falsy
`flaky`. No such `check` (renamed or removed gate) → shown. Rows without a `result` → not clean →
shown. Two gates named by the entry (one `check` contains another's name and a form word) → both
must be clean.

Unreadable record / no `rows` list:
- At the iterate: `collect_needs_human` already raises first (`gates["rows"]`), and so does
  `settled_deferred` (`ValueError`). The driver's existing broad `except` (`driver.py:386-390`)
  catches it, so nothing is retired and the iterate goes on. I did **not** catch it earlier as
  "nothing hidden", as the brief requires.
- At assembly: `assemble_summary` would already have crashed on such a record before this code
  runs. For a direct `_deferred_needs_human(d, fresh)` call with an unreadable or missing record,
  the `except (OSError, ValueError)` makes `hidden = []`, so every entry is listed. That is the
  fail-closed direction for what §6 shows.
- I read "has no `rows`" as the key missing or not a list. `{"rows": []}` can be read: nothing is
  hidden, because no row has the entry's check, so retirement works as before. A reviewer could
  read "no rows" as "empty list" instead. Under that reading my implementation still fails closed
  on what §6 *shows*, but a tick on a visible entry would retire it. That is a judgment call; I
  went with the brief's Cases wording, "without `rows`".

## Supersedes: the statements I rewrote

1. `assemble.py:431-437`, the flaky comment now says a later clean pass settles a deferred copy.
2. `_flaky_items` docstring, `assemble.py:853-858`.
3. `autoiterate.py:16-21`, the module docstring.
Docs: `docs/07-crosscutting.md:519-526` is a new paragraph. "The ledger is only emptied by you" is
kept unchanged at `:505`. `:545-547` replaces "every deferred finding in §6 — never dropped".
`docs/05-check.md:586-588` replaces "so you still see the red sample before accepting". The
§8.4 sentence is at `docs/design/architecture/08-crosscutting-concepts.md:85-86`.
`docs/design/architecture/` is not under the docs-immutability workflow's immutable globs
(`.github/workflows/docs-immutability.yml:137-140`).

## Alternatives ruled out

- **Pass gates into `retire_cleared` and let it decide.** That would put a second call site of the
  rule inside `autoiterate`. Instead, the driver computes `hidden` from the one rule and hands it
  over. `retire_cleared`'s default `hidden=()` keeps the existing direct-call tests
  (`test_autoiterate.py` from `:1129`) unchanged, as the brief requires: no gate record means it
  retires as before.
- **Remove a settled entry from the ledger.** Out of scope. It also breaks "nothing a human has not
  cleared leaves the ledger".
- **Treat a hidden entry as "not rendered" (drop it from `rendered`).** That would let an edited
  tick that resembles both a hidden entry and a visible one retire the visible one (a single hit).
  The brief says such an edit retires nothing. Keeping the hidden entry in `rendered` and refusing
  to retire it is the same 1-line shape the `fresh` rows use (`autoiterate.py:438-439`).

## Test — `template/tests/test_deferred_gate_rows.py` (14 tests, many subtests)

It runs through the production beats: a real `gates.run_gates` record whose configured-gate row is
rewritten for each case, then `assemble.assemble_summary`, then `signoff.record` and
`driver.advance` (both `iterate-do` and `iterate-plan`).

### Refutation (forced)

- **(a) Genuine red?** Yes. I reverted the production hunks (`git checkout -- template/src`) and ran
  `PYTHONPATH=src python3 -m unittest tests.test_deferred_gate_rows`: `FAILED (failures=23,
  errors=1)`. Red cases: every hidden form in (a) (9 subtests), the two-gate "both clean" case, the
  author case, the "none line" case, (b) (its hidden precondition), the word-for-word tick on both
  iterates for all 3 forms (6), the edited tick (2), and the re-run-before-iterate case (2). The
  error is `settled_deferred` missing. With the patch re-applied, all 14 pass. Guard-only legs that
  pass on both trees, as the brief expects: (d), the unreadable-record leg of (c), the "tick on
  another row" leg, and the edit that matches both a hidden and a visible entry. The two
  `(c)` tests that first passed vacuously before the fix were made binding: an open sibling row
  protected the entry. Now the edited tick replaces the row in place, and the re-run case ticks
  both red rows.
- **(b) Production path?** Yes. §6 comes from `assemble.assemble_summary`, and ticks are retired by
  `driver.advance` → `_retire_cleared_deferrals` → `autoiterate.retire_cleared`. Only the
  no-`result` row case calls `assemble.settled_deferred` directly, because assembly cannot render
  such a row (`_gate_lines` reads `r['result']`). That is still the production function, not a
  copy.
- **(c) Fixture includes the fault?** Yes. Ledger entries are the real gate-row shapes (`FLAKY`,
  `FAILED (gating)`, `unverifiable`) beside a real gate record whose configured gate is clean. The
  other 10 placeholder rows (`result: none`) that a real run writes stay in the record, so "every
  row with that check" is exercised against a realistic record.

### Runs

- Named suites: `tests.test_deferred_gate_rows tests.test_autoiterate tests.test_signoff_verbatim`
  → OK.
- Full offline suite (`cd template && PYTHONPATH=src python3 -m unittest discover -s tests`, the
  command `docs/INTEGRATION.md` names): 4212 tests, 2 not green:
  `test_leaf_workspace_admission…test_publisher_gh_finds_no_login_in_the_os_keyring_either` and
  `test_leaf_sandbox_install…test_real_installed_copy_nests`. Both fail the same way with the
  production hunks reverted, so they predate this change. They come from the builder sandbox
  (keyring / nested user namespaces / a denied loopback connection), not from this patch.
- Docs: `python3 docs/publishing/tools/lint_docs.py` → OK; `render_site.py --check` → link audit OK.
- Commit hooks: the repo's `.pre-commit-config.yaml` runs only a machine-local-file guard and
  gitleaks. The patch touches neither kind of file and carries no secrets. No Python formatter is
  configured. Every added line is ≤ 100 columns.

## Housekeeping

While probing the gate record shape, I ran a one-off script that created an untracked directory
`template/tmpttzx3nay/` in the worktree (`tempfile.mkdtemp(dir='.')`). It is not in `patch.diff`.
I left it for the harness to reclaim, per the no-`rm` rule.
