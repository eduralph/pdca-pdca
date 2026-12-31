## Summary
**User impact:** if your reviewer or advisory runs on a tool the harness cannot sandbox (Gemini, or many custom ones), it re-ran a contribution's untrusted tests with access to everything you can read, including your logins. Nothing in the review record told you, so you could sign off without knowing.

This PR stops such a reviewer or advisory from running unless you have written down why you accept that. When you have, every review says at sign-off that it ran unconfined, and quotes your reason.

**Before you upgrade:**
- With no recorded reason, a Gemini (or similar) reviewer or advisory **no longer runs**.
- If you already recorded a reason for something else, such as network access, it **now also accepts** the unconfined reviewer or advisory. Nothing is refused; the new sign-off item is the only sign.

Reported in [#982](https://github.com/eduralph/pdca-harness/issues/982).

## What to look at
The question to judge is "refuse unless accepted" rather than "warn only". A warning read at sign-off comes after the untrusted code has already run.

The acceptance reuses the existing `[leaves.sandbox] posture_reason` setting. There is one reason for the whole instance.

To try it, configure a Gemini reviewer in command mode:
- Without `posture_reason`: the reviewer is not started, the sign-off list says it did not run, and `pdca doctor` says Check will not run it.
- With `posture_reason`: it runs, and the sign-off list holds one open item naming it and quoting the reason.

Claude and Codex reviewers behave as before. A recorded reason does not let through a Claude or Codex one that the harness refuses.

## Root cause
The sandbox decision in `leaf_confine.py` returned "not confined" for every family it had no policy for, and the leaf was started anyway. Only `pdca doctor` reported this, and a run neither consults it nor records its finding in the bundle.

## Fix
Paths are under `template/src/pdca_harness/`.

- **Refusal:** `leaf_confine.py` refuses an unconfined leaf when no reason is recorded. The spawn and `doctor` read the reason through the same function.
- **Record:** `leaves.py` writes `check-unconfined-*.json` before starting an accepted leaf, then marks it started. If the record cannot be written, the leaf is not started. A command that could not be started leaves no item behind.
- **Sign-off item:** `assemble.py` builds it from that record, not from the current configuration. It is for a human only, and neither triggers nor blocks an automatic rebuild.
- **Lifecycle:** an iterate archives the records with the attempt, and a fresh Check removes earlier ones before its first gate.
- **Docs:** includes a per-family confinement table and an upgrade note.

One change in how a leaf is started: an accepted unconfined leaf **under a memory limit** is now launched through the harness's existing start probe, so a command that never ran is not reported as having run. The leaf's own command line is unchanged.

## Verification
- **Claim:** with no reason, the reviewer and advisories the harness cannot confine are not started.
  - **Checked:** `template/src/pdca_harness/leaf_confine.py:1315-1359`
  - **Test:** `template/tests/test_unconfined_check_leaf.py:231-285`
- **Claim:** an accepted leaf runs and gets its own sign-off item, including several leaves at once or sharing an id.
  - **Checked:** `template/src/pdca_harness/assemble.py:463` and `:537`
  - **Test:** same file, `:308-367` and `:516-560`
- **Claim:** the item reflects how the leaf was actually started, also after a kill, a resume or a configuration change.
  - **Checked:** `template/src/pdca_harness/leaves.py:1431-1437` and `:6544`; `template/src/pdca_harness/state.py:366-397`
  - **Test:** same file, `:414-499` and `:567-699`
- **Claim:** `pdca doctor` agrees with what Check does.
  - **Checked:** `template/src/pdca_harness/doctor.py:272` and `:390`
  - **Test:** same file, `:833`
- **Red to green:** `template/tests/test_unconfined_check_leaf.py` passes with the change. With the source change reverted, it fails on assertions, not on import.
- **Suites and docs:** the root and offline driver test suites, the docs lint and the site link audit pass.
- **Existing tests:** `test_driver_slice.py` and `test_leaf_memory_cap.py` now set a reason. Three memory-limit assertions also expect the start probe.

## Known limits
- An unconfined leaf can write to the bundle, its record included. Check rewrites the entry when the leaf finishes, but nothing protects the file after that (#1289).
- If an earlier record cannot be removed and `pdca gates` runs before `pdca run` (or the driver dies after the gates), that leaf is not refused as intended. The sign-off list can then carry a stale item.
- If the bundle directory cannot be listed, Check raises an error instead of recording the leaf as not run. No leaf is started.
- Under a memory limit, if the limiting wrapper fails before the leaf starts, the item still says the leaf "may have run unconfined".
- `template/PCDA/quality-cycle/03-cycle-automation.md` still describes the old Gemini behaviour.

## Not included from the issue
- No Antigravity support; research on that tool is tracked in #1097. Until then it is refused or accepted like any other unsupported tool.
- No per-family setting to declare a leaf confined, because the harness could not verify it.
- Other custom-family findings raised in the issue's comments are tracked in #1290.

Fixes #982
