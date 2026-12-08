# Check advisory — adversary (issue #920, iteration 3)

I tried to refute the evidence, the fix and the verdict. The red→green holds up. Four concrete cases still get past the hold, and one ordering problem needs a human decision.

## Evidence

- **C4 reproduced.** I exported the base tree (`git archive HEAD`) into the scratch area and copied `template/tests/test_do_input_hold.py` in. On the base it fails 41 of 47 tests, all on assertions, with 0 errors. On the patched tree it passes 47 of 47. The test reaches the production path: `driver.advance` runs with only `leaves._invoke_leaf_resilient` faked, the retry cells fake only `_invoke`, and the two-lane cell runs real Dos on threads. I found no tautology. The 6 cells that pass on the base are the unchanged-behaviour cells the brief asks for.
- **T3 red is environmental, not this diff.** The only failure in the driver suite is `test_publisher_git_check_asks_with_the_environment_the_leaf_gets` (`gate-logs/T3-suite.log:3483`, a `PATH` mismatch). It fails the same way on the unpatched base on this host, where `/usr/local/lib/pdca-harness/sandbox-bin` exists. The suites named in (f) pass on the patched tree: `test_check_resume`, `test_gate_logs`, `test_cycle_evidence`, `test_evidence_provenance` and `test_do_confine`, 88 OK.
- NEEDS-HUMAN [human] — **The patch was verified on a #976-only base, not on the "#976 + #977 folded result" that `brief.md:15` and `brief.md:26` require.** The target still says the builder is unconfined: `template/src/pdca_harness/leaves.py:2590` reads "The builder is not confined (#977)", and `:3930` reads "the bundle grant stays until #977". `template/pdca.toml.jinja` has no `[leaves.builder] sandbox` key, and #977's `test_builder_sandbox.py` does not exist. `test_do_confine.py` is #136's suite, not #977's. So the C4 PASS says nothing about how the hold interacts with #977's changes to the same `_do_build_command` launch code. The docs line "#977 also closes it for a confined builder" (`docs/04-do.md:417`) cannot be verified either. The wave order is the human's call: accept on this base, or hold the bundle and re-verify once #977 lands.

## Fix — concrete cases that get past the hold

- NEEDS-HUMAN [human] — **A bundle directory the builder creates still makes a dependency read COMPLETE.** `_sibling_bundles` (`template/src/pdca_harness/leaves.py:3635`) lists only directories that exist at launch. `cfg.find_bundle` (`template/src/pdca_harness/config.py:545-549`) falls through to `completed/issue_<id>` when no active bundle exists, and the dependency gate reads it there: `template/src/pdca_harness/cli.py:1141`; `waves.py:111` and `flow.py:1266` resolve dependencies the same way.
  - *Probe:* the fake builder runs `mkdir results/completed/issue_DEP` and writes `brief.md` plus `_forge_set` into it. Do reaches **BUILT** with no line, and `state.state(cfg.find_bundle("DEP"))` reads **COMPLETE**. Any bundle that says `Depends on: DEP` is then unblocked.
  - This is the forged-COMPLETE outcome that (c) exists to close. The builder added it as a residual (`docs/04-do.md:540-541`), but the brief's own residual list in Scope does not include it, and its Cases end with "fail-closed for anything not listed".
  - A cheap fix would refuse, without removing anything: name any new unclaimed `issue_*` directory under the bundle root or `completed/` that reads past PLANNED. A concurrent Plan or a split creates children that read PLANNED or UNPLANNED, so that would rarely refuse a clean builder. The human should accept the residual or ask for that check.
- NEEDS-HUMAN [impl] — **Swapping a symlinked sibling's link for a real directory gets past the hold.** The watch is keyed and read by the link's target. `_sibling_bundles` takes `realpath` (`template/src/pdca_harness/leaves.py:3648`), and `_watch_others` copies `Path(realpath(sib))` (`:3764-3770`). Every reader uses `cfg.bundle_root / issue_X` (`config.py:531`). `drive_claim.py:38-40` treats a symlinked bundle as a supported shape.
  - *Probe:* `results/issue_LINK -> elsewhere/issue_LINK`, at PLANNED. The fake runs `alias.unlink(); alias.mkdir()` and writes the brief plus a forged set. `_changes` reads the untouched target and finds no change. Do reaches **BUILT** with no line, and `state.state(results/issue_LINK)` reads **COMPLETE**.
  - *Fix:* at launch, also record each sibling's own path (its `lstat`, and its link text if it is a link). At exit, treat a changed path as a change: put the link back, or refuse and name it. Add a test for this case.
- NEEDS-HUMAN [impl] — **One sibling budget is spent bundle by bundle, so on a large instance a later bundle's `SUMMARY.md` is held by its hash only.** `_watch_others` passes one `budget` through every sibling in name order (`template/src/pdca_harness/leaves.py:3755-3770`). `_keep_tree`'s promise that "the budget goes to the top-level files first" (`:3449`) holds only inside one bundle. An earlier bundle's `patch.diff` and `gate-logs/*` are held in full, while a later bundle's few-KB state files get only a SHA-256.
  - *Probe:* 160 sibling bundles sized like this round's own artifacts (`patch.diff` 135,954 B; gate logs of 716, 39,058, 243,830 and 800 B), plus `issue_999` at AWAITING_SIGNOFF with a 12 KB `SUMMARY.md`. The builder rewrites it to `Outcome: accepted`. The line says `["issue_999/SUMMARY.md"] changed, not restorable` and Do refuses once. A plain re-run then reaches **BUILT** with no line, and `issue_999` reads **COMPLETE**.
  - That is the forged-COMPLETE outcome again, on any instance past about 150 bundles; issue numbers here are near 977.
  - *Fix:* spend the sibling budget on the small state-deciding top-level files of every sibling first (`brief.md`, `notes.json`, `check-gates.json`, `SUMMARY.md`, `signoff-decision`, the close marker, `publish.json`), and only then on `patch.diff`, `gate-logs/` and Check logs. Add a test with many siblings.
- NEEDS-HUMAN [impl] — **An "unknown" sibling claim already decides the refusal at launch, yet the builder still runs.** `_watch_others` notes `"unknown"` and moves on (`template/src/pdca_harness/leaves.py:3760-3763`), and nothing later clears that note. So the Do will refuse whatever the builder does, but it launches anyway (`:4014`).
  - *Probe:* a clean fake builder, and `act._lock_exclusive` raising `ENOLCK` for one sibling's claim file. Two Dos give 2 builder launches and 2 `DoRefused`, and the bundle stays PLANNED.
  - The unknown state can last. For example, a claim file another user created makes `open("a+")` fail with `EACCES`. Then every Do in the instance, every `pdca flow` round included, pays for a full builder run and throws it away.
  - *Fix:* refuse before launch, with the fake's call count at 0, the way (d) already handles an unreadable protected file. Have the existing unknown-claim test assert the call count.

## Tried and could not refute

- **Round-2 findings, now closed:**
  - A kept directory swapped for a link is now treated as changed along with everything under it, and all of it is put back. `test_a_kept_directory_swapped_for_a_link_is_put_back_whole` covers it.
  - `notes.json` is now in the sibling set (`leaves.py:3260-3261`).
  - Each put-back uses its own `O_EXCL` temporary name.
  - `./brief.md` no longer exempts anything: the `len(parts) > 1` check plus `_mine`.
  - A retry whose inputs cannot all be put back is stopped (`_RetryStopped`).
- **Lanes of one process:** I checked whether lanes in one process could see each other's claims as free. They cannot. `act._lock_exclusive` is `flock`, which locks per open file description, so a lane's `claim_state` is contended by the `Run`'s own handle.
- **Own-bundle attacks the hold absorbs:** FIFO, directory or mode-000 swaps of a kept file, a renamed kept directory with a new one in its place, a deleted bundle, and new top-level Plan-named files (#976 scrubs those). Each is put back, or refused fail-closed.

<!-- pdca:leaf-complete -->
