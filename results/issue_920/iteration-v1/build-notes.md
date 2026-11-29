# Build notes — issue 920 — NOT BUILT: the brief depends on #919 parts that do not exist

## Short version

The brief cannot be built as written. Its Success criterion is defined in terms of five
#919 mechanisms: #919's quarantine directory, #919's record, its one stderr line and its
one §6 item, #919's hold marker ("the bundle reads at most BUILT until a human clears
it"), and #919's Do-hold `finally`. The brief also says "#919's §6 reader shows them; no
new `assemble.py` code is expected". None of these exist on the build base, and none of
them ever will on the #919 line: #919 was closed as a split, and #919's own sign-off ruled
those mechanisms out.

So I shipped no code change and no test. `patch.diff` has no hunks. The blocker below is
declared with the builder-contract marker so it reaches SUMMARY §6. A Plan decision is
needed (options at the end). I did not build my own version of the missing #919 parts:
the brief puts them out of scope, and a human ruling forbids them (details below).

## What the brief needs, and what the base has

Build base: `pdca-integration/main-r940f92e39f76` @ `f4df6fb` (the bundle's
`stack-base` / `stack-base-tip`; the worktree `$PDCA_WORKTREE` is at that commit, clean).
`$PDCA_VERIFY_BASE` was empty in this Do.

| The brief relies on | On the base |
|---|---|
| #919's Do hold at `driver.py:69-75`, with a `finally` to extend | `template/src/pdca_harness/driver.py:69-75` is the plain dispatch: `if s == state.PLANNED:` … `leaves.do_build(d, cfg)`. No hold, no `finally`. |
| #919's owner table (Do-owned names) | No `EVIDENCE_OWNERS` anywhere in `template/src` or `template/tests` (grep: 0 source matches). |
| #919's quarantine directory | The only "quarantine" in the tree is `flow._quarantine_summary` (`template/src/pdca_harness/flow.py:95`), which moves a bad `SUMMARY.md` at sign-off. Unrelated. |
| #919's hold marker, read by `state.state` | `state.state` (`template/src/pdca_harness/state.py:348-386`) reads no marker. The only "hold marker" text on the base is a design note against persisted hold markers (`template/src/pdca_harness/plan_policy.py:24`). |
| #919's record + its §6 reader ("no new `assemble.py` code is expected") | `assemble.collect_needs_human` (`template/src/pdca_harness/assemble.py:389-481`) has no such reader. |
| #919's `test_evidence_provenance.py` must "pass unmodified" | Absent: `git cat-file -e pdca-integration/main-r940f92e39f76:template/tests/test_evidence_provenance.py` exits 128. A control file (`test_check_resume.py`) on the same ref exits 0. |

## Why #919's parts are missing, and why they will not arrive

- `results/issue_919/close-disposition` reads `split`. `results/issue_919/split-lineage.json`
  lists children `976` and `977`. Neither child has been built: `results/issue_976/` and
  `results/issue_977/` hold only a brief and its plan review.
- #919's brief, line 33, Out of scope: "quarantine directories, hold markers, chmod
  restoring, §6 items for planted files (all dropped — see Re-plan note)".
- #919's brief, line 66 (Re-plan note): the iteration-v3 sign-off decision was to "keep the
  builder out of the bundle" instead, and "Do NOT reintroduce quarantine moves, hold
  markers, chmod changes, or a directory-mode state signal." The design it dropped had
  reached a 130 KB patch "and still left holes that all came from that root".
- #976 (child 1) keeps that line: the refusal is "the file's presence is the hold", with no
  marker file and no new state input.
- #977 (child 2) names this issue directly. Its goal says the claude builder "can rewrite any
  bundle under `results/`, pre-existing inputs included", and its Ordering note says
  "#920 should be re-pointed at this child and re-checked or closed after it lands".
- Timing: this brief (`results/issue_920/brief.md`) was last written 2026-11-10. #919's
  ruling came at its iteration-v3 sign-off (2026-11-12), and #919 was split on 2026-11-24.
  So the brief describes a #919 design that was dropped two days after it was written.
- The sizer agrees the slice is not buildable as one unit: `results/issue_920/sizing.json`
  rates it `oversized`, proposes three cuts, and its cut 3 says it "uses only the existing
  hold marker from #919" — which does not exist.

## What I ruled out, and why

**Building the missing #919 parts myself, inside this patch.** Ruled out on scope and on
authority, not on cost. The brief's Out of scope lists "the planted-file sweep, owner
table, name escaping and hold marker (#919)". A human sign-off on #919 forbids
quarantine moves and hold markers. Building them under #920's name would reverse that
ruling without the human.

For scale, so this can be checked rather than taken on trust, these are the touch points
that approach would have needed beyond the brief's own scope:

- `state.py`: a hold-marker constant, plus a cap in `state()` so a marked bundle reads at
  most BUILT (a new state input).
- `driver.py`: refuse `advance` at BUILT while the marker exists, and some way for a human
  to clear it (a CLI path or a documented manual step).
- `assemble.py`: a new reader in `collect_needs_human` for a tampering record. The brief
  says no new `assemble.py` code is expected.
- A quarantine-directory naming and move routine.
- An owner table subset for the Do-owned names.

Then the brief's own work on top: the in-memory copy and put-back, the retry seam in
`leaves._do_build_command` (`template/src/pdca_harness/leaves.py:2495` loop-telemetry
write, `:2548` `prompt_for`, `:2557` the `_invoke_leaf_resilient` call, `:2602` the rubric
write), the UNPLANNED reset through `driver._archive_iteration` (`driver.py:457`), and 17
test cases. The last time this design was built (#919 iterations 1-3), the patch reached
130 KB (#919 brief line 66).

**Re-designing #920 to fit #976's refusal model.** This is option B below. It changes the
brief's stated outcome: a tampered bundle would stay PLANNED and Do would raise, where the
brief says BUILT plus a §6 item. That outcome is the Plan beat's call, not the builder's.

**Shipping no `patch.diff` at all.** Ruled out. With no `patch.diff` the bundle stays
PLANNED after a builder that exits 0 (`state.py:368-386`). `driver.run_issue`
(`driver.py:183-198`) would then start Do again and again. The flow sweep would drop the
bundle without saying why (`flow._advance_one`, `flow.py:511-516`). A `patch.diff` with no
hunks moves the bundle to BUILT. There `[driver].dependency_halt = true` (`pdca.toml:260`)
checks the declaration below. If the check confirms it, the bundle takes the close fast
path to AWAITING_SIGNOFF (`driver.py:85-102`): no gate subprocess, no reviewer spend on an
empty patch, and the blocker in §6. A text-only `patch.diff` is safe for the readers on
that path (`size_signal.py:400-409`, `waves.py:490-498`).

## The blocker (lifted into §6)

NEEDS-HUMAN external dependency: issue-919-accepted-result — this brief's Success criterion is defined by #919's quarantine directory, record, stderr line, §6 item and hold marker, and by #919's test_evidence_provenance.py; none exist on the build base (pdca-integration/main-r940f92e39f76 @ f4df6fb), #919 was closed as a split (#976, #977, unbuilt), and #919's iteration-v3 sign-off forbids quarantine moves and hold markers. Nothing was built; #920 needs a re-plan or a close (options in build-notes.md).

The check row that would have caught this before Do. It runs from the instance root, as
`doctor.probe` runs every row (`doctor.py:306-312`). It exits 0 only when #919 is not
closed as a split AND the build base holds #919's test file:

```toml
[[doctor.checks]]
id    = "issue-919-accepted-result"
cmd   = "test ! -e results/issue_919/close-disposition && git -C ../pdca-harness-0.59 cat-file -e \"$(cat results/issue_920/stack-base):template/tests/test_evidence_provenance.py\""
hint  = "#920 builds on #919's accepted result (quarantine, record, hold marker). #919 was split into #976/#977, which drop those parts. Re-plan #920 against #976/#977, or close it once #977 lands."
level = "MISSING"
```

I ran it from `/home/eddie/pdca/pdca-pdca-0.59` with `sh -c`. Each part, so the failure is
for the right reason:

- `git -C ../pdca-harness-0.59 rev-parse --verify "$(cat results/issue_920/stack-base)^{commit}"` → `f4df6fbd0cad…`, rc 0 (the ref resolves).
- the same `cat-file -e` on `template/tests/test_check_resume.py` → rc 0 (the probe can see files on that ref).
- `cat-file -e` on `template/tests/test_evidence_provenance.py` → rc 128 (#919's test file is absent).
- `test ! -e results/issue_919/close-disposition` → rc 1 (#919 is split-closed).
- the combined row → rc 1, so the #341 adjudication should read it as CONFIRMED.

A caveat for later: once #976 lands it will probably add `test_evidence_provenance.py` (#909 is
to append to it). The first clause keeps the row red even then, because #919 itself stays
split-closed. That is intended: even with #976 on the base, the hold marker and quarantine
this brief needs still do not exist.

## Self-refutation (forced questions)

- **(a) Genuine red?** No. There is no test and no fix, so there is nothing to revert and
  nothing that goes red→green. The item is NOT done, and I am not claiming it is.
- **(b) Production path?** Not applicable to a test, because none was shipped. The only
  thing I checked is the blocker itself: the probe, run as `doctor.probe` runs it (shell,
  cwd = instance root), plus the parse of this file through the production
  `dependency_halt` and `assemble` parsers (recorded below).
- **(c) Fixture includes the fault?** Not applicable. No fixture was built.

All three are "no / not applicable". That is why this is a NEEDS-HUMAN, not a pass.

## Commit-readiness

No target file was touched. `git -C $PDCA_WORKTREE status --short` is empty, so there is
nothing for the target's formatter or hooks to reject. On an accept there would be no
commit to publish, and an accept would be the wrong outcome here anyway.

## Options for the human (a Plan decision)

- **A. Close #920 after #977 lands** (what #977's Ordering note suggests). A confined builder
  cannot write into the bundle, so pre-existing inputs are protected by construction. The
  remaining gap: the `[leaves.builder] sandbox = false` opt-out and families with no
  sandbox. Name it as a residual in docs 04, or keep a narrow follow-up for that case only.
- **B. Re-plan #920 on #976's model, `Depends on: 976`.** Copy small top-level inputs into
  memory before the builder, and hash `notes.json`, `sources/` and `iteration-v*/`. After
  the builder exits (on success or on a raise) and before each retry prompt
  (`leaves.py:2548`), put back changed or missing top-level files. Then refuse Do the way
  #976 does: one escaped stderr line, `patch.diff` scrubbed, the bundle stays PLANNED. No
  quarantine directory, no hold marker, no record, no new `assemble.py` code. This fits the
  iteration-v3 ruling. It changes the brief's stated outcome (PLANNED + refusal instead of
  BUILT + §6 item), and the human needs to accept that change. The sizer's three cuts
  (`sizing.json`) still apply if it is too large.
- **C. Keep the brief's outcome (put back, continue to Check, §6 item, hold marker).**
  This needs an explicit human decision to override #919's iteration-v3 ruling for this
  issue, and a brief that owns the record, the §6 reader and the hold marker (all now
  out of scope). The sizer rates it oversized.

## What I read beyond the brief, and why

The brief said to cite "#919's quarantine routine, record and hold marker … on the #919
base". They were not on the build base, so I had to find out why before declaring a
blocker. I read: `results/issue_919/close-disposition`, `split-lineage.json`, `brief.md`
(lines 5, 22, 33, 64-66, plus a grep for "920"), the head of `split-proposal.md` (its
"Wave sketch" paragraph); a grep of `results/issue_976/brief.md` and
`results/issue_977/brief.md` for "920" and their Slug / Depends-on lines;
`results/issue_920/sizing.json`; `pdca.toml:260` and its `[[doctor.checks]]` rows. In the
target I read only the code the brief cites, plus `dependency_halt.py`, `doctor.probe`,
`size_signal.measure` and `waves.diff_files`, to make sure the no-change hand-off routes
safely. I did not read the conformance ruleset, #908's iteration archives or any other
prior cycle.
