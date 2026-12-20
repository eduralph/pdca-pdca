# Adversarial review — issue #909 (gate run writes only driver-captured evidence)

**The evidence holds up.** I re-ran the proof on a copy of `$PDCA_TARGET`. On the patched tree, `tests.test_evidence_provenance` gives 74 OK. With the `gates.py`, `assemble.py` and `cli.py` hunks reverted to HEAD, it gives `FAILED (failures=27)`, the same 27 cells as `gate-logs/C4-verify.log:986-1302`. The cells call the production entry points (`gates.run_gates`, `cli._gates`, `cli.main`, `gates.run_gates_dry`), not a copy. The `C5-prod-path` "pass" is empty: it says "patch adds no new test file — nothing to assert", because the file already existed. So C5 is no evidence either way; I checked by hand instead.

**The fix does not hold.** These inputs break it:

- NEEDS-HUMAN [impl] — **On a case-insensitive filesystem, a case-only rename makes the hold delete a held entry, and the run records CHECKED.**
  - **Where:** `template/src/pdca_harness/gates.py:1027` finds changed entries by looking up each pre-run name. On APFS or NTFS that lookup still finds a renamed entry. `gates.py:1039` then treats every listed name not exactly equal to a pre-run name as a plant. `gates.py:1160` removes it with `_scrub_planted`, which renames and deletes it. Nothing checks the held entries again after that removal.
  - **How I tested it:** I emulated a case-insensitive filesystem by mocking `gates.os.listdir` and `do_safety.os.rename` (probes in `work/probes/`).
    - (a) A gate runs `mv "$PDCA_BUNDLE/sources" "$PDCA_BUNDLE/Sources"`. `run_gates` returns a record and the bundle reads **CHECKED**. `sources/`, the only copy of the tracker thread, is **deleted**, and nothing is kept aside. The `gates:` line says "Each row started on the bundle as it was before the run" (`gates.py:1229`). This breaks brief Case "Gate edits a file under `iteration-v1/` or `sources/` → … bundle reads at most BUILT". `iteration-v1/` fails the same way.
    - (b) Row 1 runs `mv patch.diff Patch.diff`. The C4 row after it reads **no `patch.diff`**: my probe recorded `MISSING`. The record is still CHECKED.
    - (c) The same rename in the last row: after `run_gates` returns, `patch.diff` is **gone**, although its bytes were held. The bundle reads PLANNED.
  - **Why it matters here:** the repo treats case-insensitive filesystems as real. `state.evidence_owners` casefolds for exactly this reason (`state.py:315-321`).
  - **Fix:** match listed names to pre-run names by `casefold()`, or by `(st_dev, st_ino)`. Alternatively, repeat the changed/put-back pass after `_take_out` until nothing changes.
  - **Test:** add a cell that emulates the alias with the same mocks. Linux CI is case-sensitive, so it will never go red there otherwise.
  - P2.

- NEEDS-HUMAN [human] — **A change the hold cannot put back is laundered by the next Check; nothing lasting records it.**
  - **Concrete case:** `patch.diff` is 1 MiB + 1 byte, so it is held by hash only. A gate rewrites it to `forged\n` once, using a marker file outside the bundle.
    - Run 1 raises `BundleChanged`. The bundle reads BUILT. The forged bytes stay at `patch.diff`, and the original cannot be recovered.
    - Run 2 records **CHECKED**. C4 read `forged\n`. `bundle_writes` is `None`, so §6 is silent.
    - `flow._isolate` (`flow.py:72-80`) only skips the bundle on run 1, so the next `pdca flow` does run 2 unattended. Publish would then ship the rewritten patch.
  - **Against the brief:** brief Scope (`brief.md:6`) requires that such a change "writes `EVIDENCE_HOLD`, names it, and the verdict is not recorded as CHECKED".
  - **On the base:** `template/src` has no `EVIDENCE_HOLD` at all. The brief said to stop and report in that case. Instead the patch:
    - documents the laundering as a residual (`docs/05-check.md:652-653`);
    - adds "a bundle in which nothing can be moved … reads what the gate command made it" (`docs/05-check.md:653-656`);
    - asserts **CHECKED** for that case (`template/tests/test_evidence_provenance.py:1764`). The brief's fail-closed rule says "must not read past BUILT" (`brief.md:6`, `:27`, `:34`).
  - **Decision needed:** a human chooses between waiting for #919's marker to land and accepting these residuals beyond the three in `brief.md:7`.

- NEEDS-HUMAN [human] — **The settled round can still forge the C4 log that the driver's record cites.**
  - **Where:** `run_settled` runs its rows through `_rows_on` with no `before` hook (`gates.py:340`). It writes logs with `clear=False` (`gates.py:369`).
  - **Concrete case:** a `rounds = "settled"` T3 row writes `gate-logs/C4-verify.log` = `PDCA-EVIDENCE: forged green`. After `driver.settle`, the record's C4 **`fail`** row cites that forged log, and §6 says nothing.
  - A bare `gates.run_settled` also leaves a planted accepted `SUMMARY.md` in place, and the bundle reads **COMPLETE**. On the driver path, `driver.settle` re-assembles SUMMARY over the plant, so only the forged log survives there.
  - **Scope:** this was already true on the base. The patch edits `run_settled` but calls it a residual (`docs/05-check.md:656-657`). That residual is not one of the three the brief accepts (`brief.md:7`).
  - **Decision needed:** a follow-up issue reference, or extend the hold to `run_settled`.

**What I tried and could not break:**
- **Confirm-once:** each attempt starts from the held bytes (`gates.py:1525-1526`).
- **Verify base:** the brief and base-marker read comes after `before()` (`gates.py:1451` vs `:1499`).
- **`host_ci` rows:** they also go through `before()` (`gates.py:739`).
- **Plants at owned paths:** a planted record or log is replaced, and no §6 item is raised for it.
- **Settled-round pin:** `_attests` after a put-back fails toward attesting nothing, because the put-back gives the file a new inode (`gates.py:838-850`).
- **Driver writes during rows:** no driver code writes into the bundle while rows run (`progress`/`lane` write nothing; the #1127 hold is in memory).
- **Moved-aside bundle copies:** `.pdca-gate-kept-issue_*` does not match the `issue_*` bundle globs.
- **Batch flow:** `flow._isolate` contains `BundleChanged` to the one bundle.
<!-- pdca:leaf-complete -->
