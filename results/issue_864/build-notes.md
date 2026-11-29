# Build notes — issue 864 / merge-wave-holds-unpushed-republish

Target: eduralph/pdca-harness @ main, worktree base `43b112c`. Line numbers below are on
the patched tree unless marked "base".

## What changed

1. **The hold at the merge-mode wave boundary** — `template/src/pdca_harness/flow.py:3502-3523`
   (base `:3472-3474`). Before `merge.merge_wave`, outside a dry-run, every COMPLETE member
   of the wave whose name is not in `pushed` and that has a patch is added to the same
   `held_unpushed` set the stack branch fills (base `flow.py:3484-3493`). It gets one stderr
   line, and only the rest (`attempt`) goes to `merge_wave`. Patterned on the stack hold:
   `if not dry`, `if d.name not in held_unpushed`, one `print(..., file=sys.stderr)`.
   - Predicate: `d.name in pushed or merged.has_patch(d) is False` → attempt; anything else
     → hold. The brief named `integrate._has_patch`. I used `merged.has_patch`
     (`merged.py:228-238`), its sibling that never raises: `True` = patched, `False` =
     close/no-fix, `None` = unreadable. `integrate._has_patch` does `read_text` with no
     try, so a non-text `patch.diff` would raise in the middle of the wave loop.
     `merged.has_patch` makes an unreadable patch count as patched, so it is held (the
     brief's fail-closed rule). A close/no-fix member still goes to `merge_wave`, which
     returns 0 for it as before (`merge.py:771-773` base), so it holds nobody.
   - Not `integrate.unpublished`: the brief's Cases section explains it drops a no-target
     bundle (`integrate.py:264`).
   - "Pass only the non-held members, or let `merge_wave` skip them — Do's call." I chose to
     filter in `flow`. Making `merge_wave` skip unpushed members would break the dry-run:
     `pushed` is empty there (the stub pushes nothing), so `merge_wave` would skip every
     member and print no plan, against the brief's dry-run case. Skipping in `merge_wave`
     only when not dry would need a second flag for the same thing. So `merge_wave`'s code
     is unchanged; only its docstring is updated (`merge.py:163-173`).
   - With nothing else changed, `_runnable` (next wave) gets P through `held=` and
     `unpushed=` (`flow.py:3352-3358`). So an in-batch `Depends on: P` dependent takes the
     `unmet` branch (`flow.py:877-882`) and prints the existing `skipped — prerequisite(s)
     not ready (P)` line (`flow.py:953-955`). A `Conflicts with` partner takes the `partners` branch. The
     `holds` collector reports P as `"unpushed"` (`flow.py:3617`, unchanged).

2. **The way out** — new `flow._unpushed_way_out` (`flow.py:1663-1680`), worded like
   `_merge_way_out` (`flow.py:1594-1660`). Three cases:
   - no usable target → "its brief names no usable `Repo + branch target`; fix the brief,
     publish it (`pdca publish P`), merge the PR by hand, then re-run"
   - no PR on record → "it has no PR on record; publish it (`pdca publish P`), merge the PR
     by hand, then re-run" (the same wording `_merge_way_out` uses)
   - a PR on record → "its PR on record is an earlier attempt's, so its head may not hold
     this patch; close it, re-publish (`pdca publish P`) and merge the new PR by hand, or
     merge that PR by hand as it stands, then re-run". This is the "different patch.diff"
     wording, never a bare "fix and `pdca publish`".
   It reads only the brief target and `publish.json`, with no `gh` call. `_merge_way_out`
   asks `gh` for the PR state, and this line does not need it.

3. **The partner line in merge mode** — `flow.py:959-970`. An `if in_merge_mode` branch
   says "no PR of this run carries that work … publish them (`pdca publish <id>` for …) and
   let a merge-mode run merge them, or merge by hand into main (org/repo), then re-run".
   The stack-mode wording is unchanged.

4. **Docstrings and docs** — `_runnable`'s `held` paragraph (`flow.py:701-704`); the
   `holds` `"unpushed"` description (`flow.py:3184-3185`); `cli._results_rc` rule 3
   (`cli.py:722-723`); the `merge_wave` docstring (`merge.py:163-173`, which the brief lists
   under "Supersedes"); one paragraph in `docs/07-crosscutting.md:969-973` under the
   `"merge"` bullet. "fails closed if a PR turns out non-mergeable" (`:967`) is unchanged.

## Tests — `template/tests/test_merge_resume_stranded_prereq.py`

- Re-pointed `_rebuilt_and_its_publish_failed` (`:1378-1395`): the docstring now describes
  the hold. The "wave 0 did not merge; STOPPING" assertion is replaced by "pushed no branch
  this run", plus no STOP and no `ready issue_P`. Its two callers' marker assertions are
  unchanged and pass (#839's marker behaviour is unchanged).
- New helpers: `_selective` (`:2188`, a selective publisher over the real `_publish_bundle`:
  `fails` → rc 1 before any push, `skips` → rc 0 with no record, everyone else really pushed
  with an open, draft, green PR; it keeps the brief because `fx._publish` rewrites it),
  `_p_q_e_f` (`:2207`), and `_boundary_held` (`:2218`). `_boundary_held` checks all the
  success-criterion facts: no ready or merge of P (events and raw `gh` calls), P's PR still
  draft, P not on main, exactly one hold line with the way out, no STOP, Q merged and on
  main, `merge issue_Q` before `build issue_F`, F COMPLETE, E not built and PLANNED, and
  exactly one `flow: issue_E …` line, equal to the `skipped` line.
- Cases (`:2248-2330`): green old PR (the bug), red old PR (no STOP), texts failed draft/T4,
  first-time publish failed (no record), no target (no `_merge_one` refusal, brief way out),
  dry-run holds nothing, `_cli(["P","Q","F"])` → 3, `_cli(["P","E"])` → 1, and the partner
  line (partner named `X` because `waves.py:264-276` builds the lower name first, so it
  lands after P) with "no PR of this run" and none of `_held_line`'s forbidden phrases.
- Only existing modules are imported. Nothing the patch adds is referenced.

## Refute the test (forced)

- **(a) Genuine red?** Yes. `engine/scripts/run-verify.sh` (the C4 gate) reverts the
  production hunks and keeps the test file. The red leg ran 137 tests with 10 failures:
  the 8 new `test_864_*` cases other than the dry-run one, plus the two re-pointed callers
  of `_rebuilt_and_its_publish_failed`. Examples: on the green case, `ready issue_P` /
  `merge issue_P` show up in events (P's old head is merged); `_cli(["P","Q","F"])`
  returns 0, not 3; the red-rollup case prints "wave 0 did not merge; STOPPING". Green leg:
  137 tests OK. Verdict line: `PDCA-EVIDENCE: C4 PASS — red without the fix, green with
  it`. The dry-run test passes on both legs, which is expected: it guards the case the fix
  must not change.
- **(b) Production path?** Yes. `flow.flow_ids` / `cli._flow`, the real
  `flow._publish_bundle` (it decides `pushed` from the record mtime), the real
  `merge.merge_wave` / `_merge_one`, and the real `_runnable` all run. The stubs are the
  same ones the file already uses: `gh` (stands in for the host, and really merges the
  branch on a bare `origin`), the build leaf `_drive_wave`, and `publish.publish` /
  `draft_texts` (to control which member pushes).
- **(c) Fixture includes the fault?** Yes. P has a real earlier PR (`_opened`: a branch
  pushed to origin, a record), goes through the real iterate (`_iterated`: record kept,
  attempt archived), and has a GREEN rollup, so without the fix the boundary really readies
  and merges the old head onto `main` (the red leg shows it). Q is a real pushed sibling, so
  "the run went on" is checked against real git.

## Gates run

- C4 `engine/scripts/run-verify.sh`: PASS (above).
- T3 `engine/scripts/run-suite.sh`: root suite 47 OK (3 skipped), driver suite OK, exit 0.
- T2 `engine/scripts/run-docs-check.sh`: lint OK, render and link audit OK.
- Formatter/hooks: the target has no pre-commit config and no Python formatter or linter in
  CI (workflows: dco, docs-check, render-check, …). Every added line is ≤ 100 characters,
  matching the file style. The DCO sign-off is added at publish.

## Ruled out

- Holding inside `merge_wave` — breaks the dry-run plan (see 1).
- `integrate.unpublished` as the predicate — drops no-target members (brief Cases).
- `integrate._has_patch` — raises on a non-text patch; `merged.has_patch` fails closed.
- Calling `_merge_way_out(cfg, name, dependent, repo, base)` for the line — its signature
  is about a dependent and a base, its "not marked" / "marked" branches point at a later
  merge-mode run, and it calls `gh`. The new helper reuses its wording for the three
  records that can reach this line.

## Not done / for the human

- The brief's success criterion asks sign-off to confirm the hold-not-STOP decision. The
  patch implements HOLD for every unpushed shape, as the brief decides.
- No backport to `release/0.59` (out of scope per the brief).
