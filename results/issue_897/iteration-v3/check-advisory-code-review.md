# Advisory code review — issue_897 (publisher spawn holds no host credential)

Lenses: correctness bugs the patch adds, and reuse / simplification. Grounded on the
patched tree at `$PDCA_TARGET`. Overall the diff is clean. The base-ref refactor gives
the same result as before. The env drop and the copy build behave as the brief asks, and
the tests cover the brief's cases, including the add/rename and push-by-path cells from
earlier rounds. Two small items and one note:

- NEEDS-HUMAN [impl] — A failed run can leave a publish copy behind, and nothing cleans
  it up. `_publisher_copy` only catches `Exception` (`template/src/pdca_harness/leaves.py:4772`).
  If Ctrl-C (`KeyboardInterrupt`) lands between the `mkdtemp` beside the primary
  (`leaves.py:4755`) and the `return`, a full checkout named `<primary>.pdca-publish-*`
  stays next to the human's checkout. The `finally` in `run_publish` (`leaves.py:4813`)
  only covers the time after the copy is returned. A SIGKILLed publisher session leaks
  the copy the same way. `sweep.py:1-20` knows how to reclaim `.pdca-wt*`,
  `.pdca-integ-*` and `.pdca-wt-ovf-*` siblings but not `.pdca-publish-*`, so these pile
  up. Cheap fix: change the handler to `except BaseException` and re-raise anything that
  isn't an `Exception` after the `rmtree`, and teach `sweep` the new suffix (it can
  remove the whole tree, since nothing reuses it).
- Minor simplification, not blocking: `publish.publish` still works out `wave_base` /
  `stack_branch` itself (`template/src/pdca_harness/publish.py:236-238`), and then
  `commit_base_ref` (`publish.py:262`, body at `:766-770`) reads the same stack-base files
  and `Stacks on` record a second time. Today both reads give the same answer, so this is
  not a bug. But the brief's "one place it is decided" really means "one formula,
  evaluated twice". If the extra read ever matters, have the helper return its inputs
  too, or pass them in.
- NEEDS-HUMAN [human] — The suite gate reports `OK (skipped=2)` (`gate-logs/T3-suite.log:2070`)
  but doesn't say which tests were skipped. The patch's real-CLI login tests skip
  themselves when `claude` / `codex` aren't on PATH, or when claude doesn't log in from
  the kept keys (`test_real_spawn_claude_still_logs_in_with_what_the_scrub_keeps`,
  `test_real_spawn_codex_still_finds_its_stored_login` in
  `template/tests/test_leaf_workspace_admission.py`). If those were the two skips, the
  round-2 item "the vendor CLI still logs in after the scrub" is still unproven on this
  run. Run those two tests once on a machine that has the CLIs before sign-off.

No other correctness problems found. I checked: the `_invoke` change leaves every other
caller exactly as before (`run_env` stays `None` when there's no overlay and no drop).
`git apply --index` followed by `reset -N` leaves the change uncommitted and shows added
and renamed paths in `git diff`. The forge and git prefixes are checked before `auth_env`,
so an override can't keep a forge credential. The copy's git steps run with
`GIT_ALLOW_PROTOCOL=file` only while the copy is built; the leaf itself gets `none`.
`ignore_cleanup_errors` needs Python 3.10, and the floor is 3.11 (`README.md:54`).

<!-- pdca:leaf-complete -->
