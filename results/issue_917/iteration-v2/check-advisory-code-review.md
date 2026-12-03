# Advisory code review: #917 reviewer-sandbox-posture-visible

Lenses: correctness bugs the patch introduces, and reuse / simplification / efficiency. I grounded every citation on `$PDCA_TARGET` (the patched tree) and read the patch, the brief and the gate rows. All the gating rows pass (C4, host-ci-docs). T4 is deferred to publish.

**Verdict: no correctness defect that needs a rebuild.** I checked:
- The spawn-time record path, including a refused spawn, a failed write, a directory at the record path, and a stub clearing a stale record.
- The fail-closed reader for the reviewer and for each advisory, now twinned (the iteration-1 finding is addressed at `template/src/pdca_harness/assemble.py:483-519`).
- The stood-in rounds (close and dependency-halt).
- The §5 line's handling of `<!--`.
- The `DOWNSTREAM_OF_BRIEF` / `DOWNSTREAM_GLOBS` archive entries.
- The strict `posture_reason` parse.
- The widened `_sandbox_expected`, which keeps the codex exclusion.

The tests drive the real spawn functions with only `_invoke` faked, read `posture_reason` through `Config.load`, and check the record by file name. They can fail.

Minor findings, advisory only, none blocking:

- `template/src/pdca_harness/leaves.py:5082` vs `template/src/pdca_harness/leaves.py:5141`: doctor and the spawn can disagree on `seeded` for a codex or gemini leaf. Doctor's prediction is `seeded = held or confine.deny_always`, which is False for codex and gemini. The spawn's record reads `seeded` from the written policy file (`bool(denyRead)`). For a codex leaf on a project whose `.claude/settings.json` carries a network grant, `_seed_sandbox_settings` still writes a policy, and `_deny_credentials` puts a `denyRead` in it (`leaves.py:4841`, codex is not `deny_always`, so the grant is read). The record then says `seeded: true`, while the doctor row for the same leaf says "no deny policy seeded" (`state.py:335`). The verdict is the same either way, because `denies_reads` is False in both. Only the gap text differs, which goes against the "the row says before a run what the bundle says after it" contract in `_posture_rows`' docstring. P3. If it is wanted, a fix is to also gate the record's `seeded` on `confine.confined or confine.deny_always`, or to predict the network-grant seed in `sandbox_posture`.
- `template/src/pdca_harness/assemble.py:510` and `:518` (reuse): the reader rebuilds the advisory record name (`check-advisory-{id}.posture.json`) by hand. The writer gets the same name from `leaves.advisory_posture` (`leaves.py:5478`). The reviewer's name is shared through `state.REVIEW_POSTURE`, but the advisory twin has only a glob in `state`. A small `state.advisory_posture_name(leaf_id)` helper used by both sides would keep writer and reader from drifting. P3.
- `template/src/pdca_harness/leaves.py:5050` (reuse): `_leaf_family` repeats the family-key expression at `leaves.py:4670` inside `_check_leaf_confinement`. Calling `_leaf_family(leaf)` there would make "the family a leaf is judged by" one definition. The not-spawned record literal is also built twice, at `leaves.py:5136` and `leaves.py:5166`, and could be one helper. P3, simplification only.

No NEEDS-HUMAN items from this lens.

<!-- pdca:leaf-complete -->
