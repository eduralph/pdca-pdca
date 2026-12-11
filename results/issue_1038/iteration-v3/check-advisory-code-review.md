# Advisory code review: issue_1038 (unconfined builder, sibling-bundle forgery)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. Every line cited is on the patched target at `$PDCA_TARGET`.

## Verdict

**Clean on correctness.** I found no bug that needs a fix in this PR, and nothing here needs a human. I checked these areas:

- **The driver's own writes don't refuse its own Do.** The Do output directory is `<instance>.pdca-do`, beside the instance root (`template/src/pdca_harness/leaves.py:3384-3387`). Drive claims live under `process_dir` (`template/src/pdca_harness/drive_claim.py:36`, `:85`). The lane's launch record lies beside the lane. The chain check uses `_dir_id`, which has no mtime (`leaves.py:4645-4657`). So with `lanes = 1`, nothing the driver writes lands under the bundle root outside `d` between the record and the final check.
- **Each sibling line names the right bundle and status.** I traced the `parents` / `groups` logic (`leaves.py:6936-6963`) for four cases:
  - a forged file in a PLANNED sibling: named as that bundle, "changed";
  - a new `completed/issue_N/…`: named as the archive, not as `completed`;
  - a removed `completed/`: named;
  - a sibling replaced by a new directory or a link: "was replaced", found through `found.get(key)` even when the directory's own entry is held back from `groups`.
- **Each finding is reported once and the Do is refused on every path.**
  - The check before a retry passes the launch's own `watch` record (`leaves.py:7354-7356`), not the empty `unconfined` argument.
  - `outside` keeps the final callsite from printing the same lines twice (`:7414-7415`).
  - The failed-builder and raised-builder paths still print the lines, because they are printed inside `_siblings_changed`.
  - Sibling findings keep their own refusal text at both callsites (`:7428-7437`, `:7478-7485`), never the git wording.
- **The `_lstat_id` change keeps old behaviour.** It adds two keyword arguments with defaults (`leaves.py:4622-4636`), so existing callers get the same 5-tuple. The one test that unpacks `_after_builder` was updated (`template/tests/test_builder_sandbox.py:1336-1342`).
- **The tests can fail.** In `gate-logs/C4-verify.log`, 28 of the 33 new cells fail with the production change reverted. The 5 that pass are the controls: (e), the listable-but-not-searchable sibling, and the two confined-family cells (`template/tests/test_unconfined_sibling_bundles.py:820`, `:826`), which now pin "confined Do → no walk". T3 ran the full driver suite: 3892 tests, OK.
- **Template and docs change together.** The behaviour change is described in `template/pdca.toml.jinja` (`[driver].lanes` and `sandbox` comments), `docs/09-configuration-reference.md` and `docs/04-do.md`.

## Advisory notes (P3, not gating, no NEEDS-HUMAN)

- `template/src/pdca_harness/leaves.py:7414-7415`: **after a `_RetryHalt` from a cause other than a sibling, the final check walks the whole bundle root again for nothing.**
  - The causes are `between` with no sibling change, `hold.before_retry`, `unseeded` or `unfresh` (`:7360-7374`).
  - The check before the retry (`:7354`) has just walked the root clean, and no builder ran since. Yet `outside` is empty, so `watch=None if outside else watch` passes the record and the root is walked a second time.
  - That costs one full walk. Worse, if another shell writes a sibling between the two walks, its lines are printed, but the refusal text still says "the bundle could not be shown to read as it did at launch".
  - Fix: clear `watch` once the check before a retry has walked clean and raises, for example with a `walked` flag beside `outside`. The Do is refused anyway, so this is cosmetic and efficiency only.
- `template/src/pdca_harness/leaves.py:6720` with `:6776`: **`_closed` adds an `lstat(p/..)` for every directory on every walk.**
  - Each unconfined Do walks at launch, before each retry and at the end. Each walk visits every archived bundle under `completed/` with no bound, and each directory costs an extra `lstat`.
  - The brief accepts a walk proportional to the entry count. This only notes that cost grows with archive history. An `os.access(p, os.X_OK)` pre-check would not be equivalent: it misses the ACL/LSM case that `_Unwalked` must catch. So I propose no change, only a note in case slow Do launches are reported on large instances.

<!-- pdca:leaf-complete -->
