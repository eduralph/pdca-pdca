# Adversarial review — issue #909 (gate run writes only driver-captured evidence)

Inputs: `patch.diff`, `brief.md`, `check-gates.json`, `gate-logs/`. Line numbers are from `$PDCA_TARGET` with the patch applied. I ran the probes on a scratch copy of `template/src` + `template/tests` in my own cwd.

## Refutations

- NEEDS-HUMAN [impl] — **A gate that replaces the bundle directory leaves the bundle reading COMPLETE after `run_gates` raises.** This breaks the brief's fail-closed rule ("…or the run raises with the bundle not past BUILT", brief Cases, last item). In `_InputHold.settle`, a changed dev/inode only notes `"."` as lost (`template/src/pdca_harness/gates.py:972-977`). `_sweep` then skips taking out the record whenever `"."` is lost (`gates.py:1034`).
  - **Failing case** (probe, offline fixture, one gating row): `b="$PDCA_BUNDLE"; mv "$b" "$b.orig"; mkdir "$b"; cp "$b.orig/patch.diff" "$b.orig/brief.md" "$b/"; printf '{"overall":"pass","rows":[]}' > "$b/check-gates.json"; printf %s "$ACCEPTED" > "$b/SUMMARY.md"; exit 1`.
  - **Result:** `run_gates` raises `BundleChanged`, and `state.state(d)` returns **`COMPLETE`**. The `gates:` line itself says "The bundle reads COMPLETE".
  - **Why it matters:** in the same `pdca flow` run, the wave's publish step picks bundles by `state.state(d) == COMPLETE` alone (`flow.py:4921-4925`).
  - **Docs claim is wrong:** `docs/05-check.md:645-648` says a gate "cannot normally cause this". A one-line `mv` does.
  - **Fix:** when `"."` is lost, still put what stands at `d` out of play without reaching through it. Note that `d` may now be a symlink to a sibling bundle, so `_scrub_planted(d, [GATES_JSON])` would rename inside that sibling. Two options: move the impostor entry at `d` aside under an unowned name, or register `d` with the run's `hold` (#1127) so it reads `HELD`. Add a test cell for each shape (replaced directory and symlink).

- NEEDS-HUMAN [human] — **The brief's #919 machinery is missing on this base, and the builder swapped in a weaker design instead of stopping and reporting, as the brief required.** The brief relies on #919's `EVIDENCE_HOLD` marker (which `state.state` honours), a quarantine directory and a quarantine record that feeds §6 ("no new `assemble.py` code is expected"). None of these exist here: there is no `EVIDENCE_HOLD` or quarantine anywhere in `template/src`. What the patch does instead:
  1. Plants are **deleted**, not quarantined (`_scrub_planted` renames, then deletes: `do_safety.py:336-356`). The human loses the bytes the gate wrote.
  2. A change it cannot undo deletes the record so the bundle reads BUILT, but **no persistent marker** is left (`docs/05-check.md:643-644` admits this).
  3. §6 comes from a new `bundle_writes` key inside `check-gates.json` (`gates.py:266`, `assemble.py:434`). Every Check rewrites that file.
  - **Failing case, laundering** (probe): a gate edits `sources/thread.md` only on its first run. Run 1 raises and the bundle reads BUILT. Run 2 (`pdca gates <id>` or the next flow pass) records `CHECKED` with the edit still in place, no `bundle_writes`, and **no §6 item**.
  - **Also:** the item is tagged `no_verdict=True` (`assemble.py:434`), so auto-iterate never defers it to handover (`autoiterate.py:325`). A forging test in round 1 that the round-2 rebuild drops leaves no trace at sign-off.
  - **Human decision:** accept this substitute for #919, or hold this child until the marker and quarantine record exist.

- NEEDS-HUMAN [human] — **The settled round, which is part of Check, holds nothing. This adds a residual the brief does not list.** `run_settled` runs its rows through `_rows_on` with no `settle`, and the only check afterwards is patch identity (`gates.py:339-342`, `gates.py:366-371`). `docs/05-check.md:649-652` calls this a residual, but the brief's accepted residuals are only the killed driver, a background writer and sibling bundles.
  - **Failing case:** a `rounds = "settled"` row runs `echo accept > "$PDCA_BUNDLE/signoff-decision"`. The file survives the settled round. `driver.settle` re-assembles SUMMARY (`driver.py:248-251`), which overwrites a planted `SUMMARY.md` but not this file. Flow then applies a recorded `signoff-decision` with no session (`flow.py:687-724`). C6 still guards it, but with a clean §6 nothing stops the accept.
  - The same row is taken out when the run is `run_gates`. Extending the hold to `run_settled` is a scope call.

- NEEDS-HUMAN [impl] — **Gate authors are not told about the new contract** (P3). From now on, a side file a gate command writes into `$PDCA_BUNDLE` is deleted, and every Check gets a HUMAN §6 row, which C6 makes accept-blocking until ticked. The repo's own suites needed rewrites for exactly this pattern: `tests/test_flow_slice.py:787`, `tests/test_host_ci.py:496`, `tests/test_verify_base.py:49`.
  - Only `docs/05-check.md` says so. The instance-facing gate guide does not: `template/PCDA/quality-cycle/10-adapting.md:79` (the `scope = "bundle"` contract).
  - An instance whose gate writes e.g. `$PDCA_BUNDLE/coverage.txt` gets a blocking §6 row on every bundle after `copier update`.
  - **Fix:** add one line there, and in the gates comment block of `template/pdca.toml.jinja`.

## Attempted, could not refute

- **C4 red→green is real** (`gate-logs/C4-verify.log`). With the production hunks reverted, 10 cells go red, each on the right reason: forged `patch.diff` read by the later row and by the confirm attempt, `ghost.log` kept, forged logs kept, no raise on a `sources/` edit, `PermissionError` on the 555 bundle. With the fix, all 59 pass; I re-ran them and got the same.
  - The cells drive production entry points (`gates.run_gates`, `cli._gates`), not a copy. C5's "no new test file" pass is vacuous but hides nothing.
- **Byte-identical clean run:** the clean-run golden passes on both sides, so a run with no gate writes produces the same bytes as on the base.
- **`run_gates_dry`:** unchanged, as the brief requires (the guard cell passes on both sides).
- **Symlinked `patch.diff`:** a row swapping `patch.diff` for a symlink to forged bytes. The later C4 row read the original bytes, and the bundle came back identical.
- **Brief base and confirm attempt:** a rewritten `brief.md` base line is not seen by the next verifier's `PDCA_BRIEF_BASE`. `settle()` runs before `_base_ladder` (`gates.py:1168-1169`) and before the confirm attempt (`gates.py:1242-1243`).
- **Patch over 1 MiB:** held by digest only. A mid-run rewrite is not restored before later rows, but the final sweep finds it, raises, and keeps no record (fails closed).
- **Driver's own writes:** none land in the bundle during the rows. Drive claims and lane locks live outside it (`drive_claim.py:36`, `worktree.py:923`), so the hold does not undo the driver's own writes.
- **Not done:** I did not run the full T3 suite again; I relied on `gate-logs/T3-suite.log`.
<!-- pdca:leaf-complete -->
