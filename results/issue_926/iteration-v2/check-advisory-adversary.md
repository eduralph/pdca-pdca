# Adversarial review — issue_926 (no-PR hold)

The red→green evidence holds up. I found one real hole in how the fix behaves (a hold the operator cannot clear) and one small conformance slip. Probes live in this sandbox under `scratch/probes/` and run on the patched tree at `$PDCA_TARGET`, reusing the bundle test's `NoPrHold` fixture: real `git` against a bare `origin`, `gh` stubbed.

- **Evidence: could not refute.** I re-ran `template/tests/test_flow_no_pr_hold.py` on the patched tree: 19/19 pass. `gate-logs/C4-verify.log:224-578` shows 11 of those 19 failing with the production change reverted. Every failure is an assertion (`0 != 3`, a missing `patch_digest`), not an import error. The 8 that pass before the fix are the brief's GUARD legs (g), (h2), (i), plus the two iteration-1 regressions. The tests go through `cli._flow` with the real `publish.publish` (`template/tests/test_flow_no_pr_hold.py:840-874`). Only `_drive_wave`, `draft_texts` and `gh` are stubbed, so the production path is the one under test, not a copy. The full driver suite is green (`gate-logs/T3-suite.log:2254-2256`, 3048 tests).

- NEEDS-HUMAN [human] — **When a PR for the branch is already open, the hold can never be cleared, and the step it gives cannot work.** `_no_pr` holds any record with an empty `pr_url` and says only "Publish it with `pdca publish <id>`" (`template/src/pdca_harness/flow.py:2747-2749`). Two common cases leave exactly that record while a PR already exists on the branch:
  1. An iterated bundle whose old draft PR is still open. Re-publishing force-pushes the same branch (so the open PR now holds the accepted patch), then `gh pr create` fails because a PR for that head already exists. `_publish_bundle`'s own docstring names this case (`flow.py:1074-1075`).
  2. The operator follows publish's advice after a failed create, "Open the draft PR by hand" (`publish.py:430-433`).

  In both, `pdca publish <id>` fails again the same way and rewrites `pr_url: ""` (`publish.py:439-444`), so every re-run exits 3. No harness command records an existing PR's URL.

  **Probe P3 (iterate case):** the old PR is `/pull/100`, on the same branch. After the rebuild, `origin/fix/I-fix` holds the rebuilt file, but the record has `pr_url ''`. The run exits 3, `pdca publish I` returns 1, and the re-run exits 3 with the same line. **Probe P1 (opened by hand)** gives the same loop.

  The hold matches the brief's binding definition (empty `pr_url` → hold), and adopting an open PR is #928, out of scope. So what to tell the operator is a scope decision. One option: for an empty `pr_url` whose record names a pushed `branch`, give the real way out (close that PR and re-publish, or put its URL in `publish.json`), and say it in `docs/11-troubleshooting.md:106-113`. Today the docs say "close an older attempt's PR first if the line says so", and this line never says so. Before this change these runs exited 0 with a PR in place. Now they exit 3 for good.

- NEEDS-HUMAN [impl] — **A record with no digest gets two `flow: note` lines in one run when it is also a merged prerequisite.** `docs/07-crosscutting.md:888` promises "one `flow: note` line", and the iteration-1 carry-forward asked for one read per bundle. **Probe P2:** L is COMPLETE with a pre-digest record that has a PR, and X has `Depends on (merged): L` (`gh pr view` stubbed to MERGED). `pdca flow L X` exits 0 and prints two notes about issue_L's missing digest: one from the new check (`flow.py:2777-2780`), and one from #865's `_note_no_digest` (`flow.py:1481`, reached through `_released`, `flow.py:1446`). The two dedupe through different stores: the `no_pr` map and the `noted` set (`flow.py:4050`). Fix: when `_no_pr` prints its note, add the bundle to the run's `noted` set (or pass that set in), so `_note_no_digest` skips it. Low severity: stderr only, exit code correct.

- **Stale docstrings, not blocking.** `template/src/pdca_harness/merged.py:106-108` and `:288-289` still say publish writes no digest for an `Onto branch` record. That stopped being true with `publish.py:573`. The brief bars editing `merged.py`, so this needs a follow-up, not a rebuild.

- **Tried and could not break:**
  - **Archived parent:** `pr_target` uses `find_bundle` (`publish.py:844`). The archived-parent guard test passes.
  - **Leftover marker after a `wave_mode` switch:** the target comes from the marker and brief only (`publish.py:843`). The switch-to-merge guard test passes.
  - **Legacy record with a stale merge marker:** held through `for_this_patch` (`flow.py:2762`).
  - **Read-once across the terminal filter and adoption:** one shared map (`flow.py:3989`, `:4699`).
  - **Fail-closed reads:** an unreadable brief or record, or a non-dict record, is held (`flow.py:2732-2746`).
  - **Merge mode, final wave:** the end-of-run check does not depend on wave mode (`flow.py:4324-4327`).
  - **A bundle already held `"unpushed"`:** skipped, so it keeps one hold (`flow.py:4326`).
  - **No-target and no-patch bundles:** return clean before the `pushed` check (`flow.py:2733-2739`).
  - **Record fields match what publish writes:** for `Onto branch` (`publish.py:571` vs `:841`), for `Stacks on` (`publish.py:280` vs `:843-846`), and for new-pr (`counts_into`).

  I found nothing in `check-gates.json` that overclaims. T4 is honestly marked `deferred`.

<!-- pdca:leaf-complete -->
