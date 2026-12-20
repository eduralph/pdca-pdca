# Advisory code review — issue #909 (gate run writes only driver-captured evidence)

Scope: correctness bugs the diff introduces, plus reuse, simplification and efficiency. I did not use `build-notes.md`. Line numbers are from `$PDCA_TARGET` with the patch applied. The gates on this round passed: C4 went red without the fix and green with it, and T3, T2 and host-ci passed (`gate-logs/`). The recorded `check-gates.json` has no `bundle_writes` key, so none of this repo's own gate commands wrote into the bundle.

What I checked and found sound:
- The hold is taken inside `_rows_on`, so it runs under the lane lock.
- `before()` runs before the row reads `brief.md` for its base ladder (`template/src/pdca_harness/gates.py:1329-1330` vs `:1377-1379`), and again before the confirm attempt (`:1403-1404`).
- The host_ci loop is inside `_held_rows`, so its logs are written after both loops.
- A failed run removes `check-gates.json`, so `state._state` reads BUILT (`state.py:544-545`).
- `pdca run`/`flow` and `pdca gates` catch `BundleChanged`, and batch flow isolates it per bundle (`flow.py:72`).
- `run_gates_dry` and the re-gates pass no hold.
- Reuse is good: the patch uses the #920/#976 helpers from `do_safety` (`_fingerprint`, `_put_back_file`, `_scrub_planted`) and does not copy them.

Findings:

- NEEDS-HUMAN [human] — **Planted files are deleted rather than quarantined, and §6 is fed by a new record key rather than #919's quarantine record.** The brief's Success criterion and Scope say planted later-beat files are "moved to the quarantine directory with #919's routine" and the §6 item "comes from #919's quarantine record via `collect_needs_human` — no new `assemble.py` code is expected". The patch does something else:
  - On a run where everything could be put back, it renames each planted entry and deletes it (`template/src/pdca_harness/gates.py:1117`, through `do_safety._scrub_planted`).
  - It adds a new `bundle_writes` key to `check-gates.json` (`gates.py:877`) and new wiring in `assemble.py` (`template/src/pdca_harness/assemble.py:435`).

  The base has no #919 quarantine routine or `EVIDENCE_HOLD` marker for the patch to reuse: grep finds neither under `template/src/pdca_harness/`. So the deviation may be forced, but it changes behaviour a human should agree to. The §6 text tells the human to "find which gate's command … wrote there" (`gates.py:945`), yet the forged bytes they would need for that are already gone. The same applies to the brief's directory case ("`EVIDENCE_HOLD` written"): the patch instead raises `BundleChanged` and moves the record aside. Decide whether deleting plants and adding a new record key is acceptable, or whether plants should be kept (as the failed-run path already does with `.pdca-gate-kept-…`).

- NEEDS-HUMAN [impl] — **An earlier run's `gate-logs/` can be deleted mid-run even when the run later keeps that earlier record.** `restore()` takes out any changed entry the gate run owns that is not held as bytes (`template/src/pdca_harness/gates.py:1015`). That covers a pre-existing `gate-logs/` directory once any row writes into it, and in the not-lost case `_scrub_planted` deletes it (`:1117`). Suppose a later row then raises a non-`BundleChanged` error. `rows()` sweeps and re-raises (`:1149-1160`), and the earlier `check-gates.json`, which is held as bytes, is put back at the bundle path. Its rows' `log` keys now point at files that no longer exist. Before this patch, the stale-log clear also ran before the rows, so this is not a regression in what gets deleted. But docs 05 now say that once anything is lost, the run "deletes nothing" (`docs/05-check.md:30-38` in the patch), and that does not hold for a lost run either: the logs may already be gone before the run notices the loss. Possible fixes: on the first change, move the pre-run `gate-logs/` aside instead of deleting it, or drop the earlier record together with it. P3.

- **Efficiency (advisory):** `restore()` fingerprints every top-level entry before every row, before every confirm attempt and once more at the sweep (`template/src/pdca_harness/gates.py:1008`). That fingerprint hashes the full contents of `sources/`, every `iteration-v*/` tree, and the targets of any links (`do_safety._fingerprint`, `template/src/pdca_harness/do_safety.py:238-262`). The cost is roughly O(rows × bundle bytes). Here it is small next to the slowest row (T3 took 429 s), but it grows with the number of iterations a bundle carries. This is not a correctness problem: content hashing is what lets the run notice an edit that keeps the timestamps. It could become one if bundles get large.

- **Minor:** `_InputHold.take()` raises `OSError` when the bundle cannot be listed (`template/src/pdca_harness/gates.py:977-990`, called from `rows()` at `:1153`). Only `BundleChanged` is caught in `cli._gates` (`template/src/pdca_harness/cli.py:1250-1254`) and in `pdca run` (`cli.py:471`). So an unlistable bundle still ends `pdca gates <id>` with a traceback rather than a clean exit 1. This is close to how the base behaves, so treat it as a P3 at most.

No other correctness bugs found in the diff. The tests cover the brief's cases, including a clean run compared byte for byte against the expected output (`CLEAN_EXPECTED`), host_ci log overwrites, confirm-once, the hold-limit boundary, a replaced or symlinked bundle directory, and the dry re-gate guard. The three existing suites were changed only to write their probe files outside the bundle, which the new contract now requires.

<!-- pdca:leaf-complete -->
