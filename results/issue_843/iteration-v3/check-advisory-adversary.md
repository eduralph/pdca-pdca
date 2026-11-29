# Adversarial review — issue_843 (wave_mode = "none")

## Refutations

- NEEDS-HUMAN [impl] — The re-run check passes a PR into the wrong base. `template/src/pdca_harness/flow.py:2733-2749` (`_no_pr_why`) trusts any record that has a `pr_url` and a matching `patch_digest`. It never compares the record's `repo`/`base` with the brief's current target, even though it computes that target at `flow.py:2727`. Iteration 1 fixed this same gap for the (f) look-up (`publish.py:449`), but not here. I reproduced it with a scratch test on the real `StackFoldGit` fixture, through `cli.main`:
  - Run 1: `pdca flow A` with A `@ main` opens a PR into `main`.
  - Iterate A, retarget its brief to `@ develop`, rebuild to a byte-identical `patch.diff`, and fail its texts. Run 2 exits **3**, which is correct.
  - Run 3: the same `pdca flow A` exits **0** and prints `To redo it: rm -rf …/issue_A`. Its record is still `base: main` with the `main` PR, while the target is `develop`, so no PR into the target exists.
  
  So the run holds A, but re-running the same command calls it clean. That breaks the brief's goal ("never reported as a clean run by … that command re-run") and puts the `rm -rf` hint back. Cheap fix: for a non-`stacked` record, also require `merged.counts_into(rec, repo_spec, base)` (`merged.py:155`), and hold otherwise. One caveat: the brief's binding definition of "no PR" is digest-only, so the human may decide this is out of scope. The fix is still in the builder's hands.

- NEEDS-HUMAN [human] — When (f) records an existing PR, that PR keeps the earlier attempt's title and body. `template/src/pdca_harness/publish.py:449-455` records the PR and returns 0, with no `gh pr edit`. The commit subject and the `pr-description.md` drafted and T4-gated (T4 is the contribution-text gate) for this rebuild never reach it. Concrete case: iterated bundle A has old draft PR #7, whose title and body describe approach 1. The rebuild uses approach 2 and is force-pushed to `fix/A`. `gh pr create` is refused, the look-up records #7, the run exits 0, and #7 now shows approach-2 code under approach-1 text. The one stderr line does not mention this. Before this patch the same case failed loudly (rc 1). The brief rules (f) without asking for the text to be updated, so whether to edit the PR's title and body, or at least say on stderr that they are stale, is a scope decision.

- `docs/07-crosscutting.md:1187` says that under `"none"`, `$PDCA_VERIFY_BASE` uses the target base. In fact `gates.py:570-575` leaves `$PDCA_VERIFY_BASE` unset and exports `$PDCA_BRIEF_BASE`. The test pins exactly that (`template/tests/test_flow_wave_mode_none.py:699-700`: `UNSET, UNSET, origin/main`). A verifier that reads only `$PDCA_VERIFY_BASE` would take the doc at its word. Also, `docs/07-crosscutting.md:1185` says a `--from-csv` sweep exits "0 when every bundle it drove finished". A sweep whose driven bundle is held as "no-pr" exits 3 (`cli.py:755`). Both are doc nits, not gating, and can ride along with any rebuild.

## Attacks that did not land

- **Red→green proof.** I re-ran `tests.test_flow_wave_mode_none` and `tests.test_config_wave_mode` on the patched target: 28 tests, OK. `gate-logs/C4-verify.log:771-773` shows the red leg on 842's base: 22 failures and 3 errors across the 25 new tests. The four guard tests ((e2), (e3), (h), and stack mode keeping a refused `gh pr create`) pass on both sides, as the brief says they should. The tests drive the real `cli.main` → `flow.flow_ids` → `publish.publish` with real git. Only `_drive_wave` and `draft_texts` are stubbed, and the stub records `same_wave`. That is the production path, not a copy.
- **Missed marker readers.** Every reader that takes `cfg` goes through `_wave_marker` or the `gates.py:570` gate. `integrate.py:1313` reads the marker directly, but it is only reached in stack mode. `_point_at_integration` (`flow.py:4108`) also clears the marker under `"none"`.
- **(f) exception safety and base match.** `_open_pr_holding` (`publish.py:627-639`) catches the raise, and the record is still written at `publish.py:481`. A PR into another base is rejected (`publish.py:663`).
- **In-run check bypassed.** Act runs before the end-of-run check (`flow.py:4254` vs `:4281`), but it does not move bundle directories. Every bundle accepted in the run goes through `pushed` first (`flow.py:2730`).
- **Refusal side effects.** `check_dep_graph` raises at the top under `"none"` (`waves.py:102-107`), before any build or `gh` call.

<!-- pdca:leaf-complete -->
