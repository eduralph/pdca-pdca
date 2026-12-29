# Advisory code review: issue_1297 (every command respects an unfinished beat)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. Every line cited is on the patched tree at `$PDCA_TARGET`. The gates I cannot re-run are green in `gate-logs/` (C4 red→green, T3 suites OK, host-ci-docs clean).

## Findings

- NEEDS-HUMAN [impl] — **`in_the_way` reads like a question but writes, and the run-level check calls it on every published bundle** (`template/src/pdca_harness/unfinished.py:1095`, `template/src/pdca_harness/flow.py:5338`).
  - **What it does:** `in_the_way(d)` is `bool(settle(d, only=()))`. On a bundle with a leftover record, that takes `_GUARD` and the `.settling` lock (waiting up to `_PATIENCE`). It creates the `.settling`/`.lock` sidecars and rewrites the record (`_settle_all`, `unfinished.py:1049`). That is fine where a command is about to act. Here it is used only to ask "did publish stop for a record?".
  - **flow.py:1220 and flow.py:1403:** these call sites are behind `rc != 0`.
  - **flow.py:5338:** this call site runs it on every bundle in `to_publish`, including ones whose publish returned 0.
  - **Effect:** another command settling the same record at that moment raises `BlockingIOError` in `_claim` (`unfinished.py:627`). That makes the bundle "stuck", and it lands in `unsettled`. So a wave whose publish succeeded can still end in exit 1. Each such bundle also pays the lock round-trip for nothing.
  - **Suggested fix:** limit the 5338 set to bundles whose publish did not succeed (for example `d.name not in pushed`, or the rc that `_publish_bundle` already has). Or answer from a check with no side effect (`unfinished.found(d) is not None`) where "stuck" is not needed.
  - **Severity:** P3, a narrow race. It does not cause a wrong publish.

- **Simplification: `pdca waves` judges each named id twice** (`template/src/pdca_harness/cli.py:1178`). It filters on `state.state(...) == state.HELD`, then calls `unfinished.stopped(...)` per id, and each call reads the record again. If the two reads disagree, the command returns 1 without printing any line. Use one pass instead: `held = [i for i in dict.fromkeys(ids) if unfinished.stopped(cfg.bundle(i), "waves")]`. It gives the same output, with one judgement per id, and the line always comes with the exit 1. This is a nit, not a defect.

- **Efficiency note, no action asked:** `publish.held_base_refusal` now calls `unfinished.under(cfg.bundle_root)` (`template/src/pdca_harness/publish.py:1202`) on every base-guard call. That means `_batch_branch_producer` and `_branch_producer`, so one call per bundle per wave in merge mode (`merge._target_base`). Each call lists the root and `completed/`, and judges every bundle that has a record. This is acceptable for realistic bundle roots. Note it if roots grow large.

## Checked and clean

- **Intake before any read, settle only before the first write:**
  - `publish` asks at `publish.py:187`, before its not-`COMPLETE` guard.
  - `revert` asks at `revert.py:41`, before `_publish_record`.
  - `revalidate`, `try` and `init-issue` ask before anything else.
  - `split` asks at `cli.py:944`, covering both halves. `split.accept` uses `settle_all` over the parent and its children before `.split-staging`.
  - `merge._merge_one` asks first. Its writes to `MERGE_REMARKS`, `merge_eligible` and `base` each settle for themselves. The `MERGE_REMARKS` unlink now settles only when the file exists, so an attempt that finds nothing to do leaves the record.
- **Before each step on the host that cannot be undone:** `may_act`, or `settle(only=())`, runs before every such step: publish's push in both the new-PR and stacked paths, revert's push and PR close, merge's ready-mark and the merge itself, the retarget in `_target_base`, and the first `issue create` in `split.file_children`.
- **Writing the step's own record (g):** `record_step` writes the file whatever `_settle_all` found, and returns False with the "done" line. `publish` and `revert` turn that into rc 1. `flow._publish_bundle` still counts the push through the `publish.json` mtime.
- **cleanup:** a HELD row reads nothing and asks the host nothing. `_close_issue` asks again right before `gh issue close`. `Unsettled` raised by the existing writers (`signoff.record`, `sources.clear_resolved_marker`) is caught per row. A held bundle that was named makes the exit code 1; one the sweep only came across does not.
- **`hold`:** `hold.scheduled()` keeps the run-only semantics: the inlined `run.cause(d) is None` replaces the old `unheld` call, so a bundle held only on disk stays scheduled. `hold.unheld` now delegates to `held()`, so the root scans in `leaves._known_targets` and `_brief_snapshot` leave a bundle held on disk out, outside a run too.
- **`flow`:**
  - `unfinished_named` refuses a named held bundle before the `--from-briefs` seeding.
  - `flow_ids` asks again for library callers.
  - An unnamed one is kept out in `_admit` and named in `_adoptable` and in the stranded-children line, where `ids` and the names are kept apart correctly.
- **`_normalize_tracker_refs`:** its return type changed from None to bool. The only production caller checks it. The existing tests ignore the value, which is still fine.
- **Rubric classes I checked:**
  - Partial state: split checks every bundle before its first write. `settle_all` is all-or-none.
  - Stale state: each command reads the bundle again before each step on the host.
  - Persistence order: merge writes `base` into `publish.json` before the ready-mark.

  I found no regression in any of them.

<!-- pdca:leaf-complete -->
