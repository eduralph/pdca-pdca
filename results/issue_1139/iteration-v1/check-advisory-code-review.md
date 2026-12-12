# Advisory code review — issue 1139 / template-secret-guard-v11

Lens: correctness bugs the patch introduces, plus reuse/simplification/efficiency. Grounded on `$PDCA_TARGET` (patched working tree over `479b82f`).

## Correctness — clean

- `template/.secret-guard/activate.sh:61` and `template/.pre-commit-config.yaml:21-22`: `cmp` against `.secret-guard/activate.sh` and `.pre-commit-config.yaml` on the target shows both pairs are byte-identical. The git index mode is `100755` on both `activate.sh` copies, so the executable bit is unchanged too. No `managed hook v10` literal is left anywhere in the tree. `grep` finds only the v11 marks and the generic `^# secret-guard managed hook` matchers at `:215`/`:263`, which accept any version.
- `.github/workflows/render-check.yml:53-55`: the new step runs plain `python -m unittest`, and that is right here. The module has no copier-dependent skip, so the vacuous "0 tests ran / OK" risk that `tests/run_root_suite.py` exists for (`render-check.yml:36-41`) does not apply. The workflow has no `paths:` filter (`render-check.yml:10-13`), so a PR that touches only a root guard file still runs the sync test. The invariant "a root change not carried to the template fails CI" holds.
- `tests/test_secret_guard_sync.py:45-59` (`drift`) fails closed. An unreadable or missing file on either side returns a failure string and never `None`. The pair list is literal (`:28-31`), so a renamed file fails. This matches the brief's Cases.
- The test can fail: the C4 log (`gate-logs/C4-verify.log`) shows the red leg failing both subtests. The message names the template path, the root path and `template v10, root v11` for `activate.sh`. The green leg passes all 7 tests. T3 also picks up the module in the root suite (3910 tests OK).

## Reuse / simplification — nits only, not blocking

- `tests/test_secret_guard_sync.py:63-67` (`test_pairs_exist_in_repo`) repeats a check that `drift()` already makes at `:49-53`: a missing file is reported by both tests. This is harmless and gives a clearer per-file message, so I'm noting it only. It is not worth a round.
- `tests/test_secret_guard_sync.py:70-72`: an `EXCEPTIONS` entry `continue`s silently inside its `subTest`. That is fine while the dict is empty, and `test_exceptions_name_a_listed_pair_with_a_reason` (`:78-83`) keeps entries honest. Nothing to change.

No NEEDS-HUMAN findings: both lenses found nothing in this diff that needs a human decision or a builder iteration.

<!-- pdca:leaf-complete -->
