# Adversarial review — #919 Do-exit evidence quarantine

**Summary:** the red→green proof holds. I could not refute the main fix: a builder that plants `check-gates.json` and an accepted `SUMMARY.md` now leaves the bundle at BUILT. I found five gaps around the edges, each with a probe that runs. Probe scripts are in `scratch/probes/` in this sandbox. They drive the real `driver.advance` / `run_issue` and stub only `leaves.do_build`, the same way the new tests do.

## Evidence (attempted, could not refute)

- **The red→green claim checks out.** I re-ran C4 myself on `template/tests/test_evidence_provenance.py`:
  - Fixed tree: 53 ran, OK, 3 skipped.
  - Production hunks reverted in a scratch copy: 42 failures. Every one is an `AssertionError`; none is an import error.
  - The core cell, `test_the_reproduction_reads_built_not_complete`, fails on behaviour (`'COMPLETE' != 'BUILT'`), not on a missing symbol.
  - The tests call the real `driver.advance` / `run_issue` / `flow._signoff_and_apply` and stub only `leaves.do_build` (`template/tests/test_evidence_provenance.py:174-187`), so they exercise the production path.
- **Attempted and failed to refute:**
  - Forging §9 or hiding §6 rows through a planted name. `signoff._section_span` (`template/src/pdca_harness/signoff.py:369-387`) parses line by line, and `provenance.quote` (`template/src/pdca_harness/provenance.py:79-83`) escapes every line break.
  - `__pycache__/`, `.pytest_cache/` and nested test files being swept by mistake.
  - A builder that swaps its bundle directory for a link.
  - A planted `evidence-quarantine/`.
  - False Do refusals at PLANNED from Plan's `plan-advisory-*.error.log` (`template/src/pdca_harness/leaves.py:4186`) or from `size-signal.json`. That file is written only at Check (`template/src/pdca_harness/driver.py:117`, `:319`).

## Findings

- NEEDS-HUMAN [human] — **A read-only bundle directory now caps every bundle at BUILT, including ones a human already accepted. No builder has to be involved.** `state.state` now returns BUILT whenever `held(d)` (`template/src/pdca_harness/state.py:530`). `held` is true when the directory lacks owner write (`state.py:310`, `:334`).
  - Probe: an accepted (`merged-wider`) bundle reads COMPLETE. After `chmod 555` on its directory it reads **BUILT**. On the base tree it still reads COMPLETE.
  - `run_issue` then returns BUILT and reports the bundle as held. Its message tells the human to "move any later beat's files out BEFORE restoring its write permission" (`provenance.py:161-166`). For a genuinely accepted bundle, that means moving `SUMMARY.md` and `check-gates.json` out of it.
  - Every reader that waits for COMPLETE now sees a non-COMPLETE prerequisite: dependency waits (`cli.py:1140`, `flow.py:816`, `waves.py:112`), `publish.py:97`, `merge.py:773`, `act.py:93`. So a human who makes finished cycles read-only blocks their dependents.
  - Choices: accept the trade-off and document it in ADR-0022, limit the directory-mode signal to bundles below COMPLETE, or drop it in favour of the brief's own rule (the PLANNED refusal of a stuck path).

- NEEDS-HUMAN [impl] — **The docs say other users' bundles and read-only media are not held. The code holds them when the directory mode is 0555.** docs 04 and ADR-0022 say those bundles "still read as their files say". But the mode-bit and flag test at `template/src/pdca_harness/state.py:310` runs before the owner check (`:313`) and the read-only-mount check (`:315`). Concrete case: another user's bundle, or a tree on read-only media whose directories are stored as 0555, reads BUILT, and the driver refuses it. Either apply the same owner and mount scoping to the mode test at `:310`, or correct the docs. Add a test that patches `os.getuid` to a different uid.

- NEEDS-HUMAN [impl] — **A stuck `signoff-decision` gets past the PLANNED refusal and is applied with no human.** The brief's rule: Do refuses at PLANNED when "a path owned by Check or sign-off-flow already exists". `_blocks_do` (`template/src/pdca_harness/provenance.py:194-197`) narrows that to `_ARCHIVED` entries (`:50`), which leaves `signoff-decision` out. That file is never legitimately present at PLANNED: the flow deletes it before any rebuild (`flow.py:125`, `:165`, `:205`).
  - Probe: the builder plants `signoff-decision` = `discontinue`, and the quarantine move and `write_hold` both fail.
  - `_hold` deletes `patch.diff`, and the line honestly says "NOTHING on disk holds it". The next `advance` runs the builder again (not refused). The plant is now in `before`, so this sweep does not touch it.
  - Check then runs, and `flow._signoff_and_apply` opens **0** sessions. The bundle ends **DISCONTINUED**.
  - A full disk or quota (ENOSPC / EDQUOT) produces this pattern naturally: the `mkdir` and the hold file's create fail while the unlink of `patch.diff` succeeds.
  - Fix: add `signoff-decision` to the PLANNED refusal set, plus a cell modelled on `test_a_failed_hold_write_still_refuses_on_the_next_advance` (`template/tests/test_evidence_provenance.py:929`) that uses this name.

- NEEDS-HUMAN [impl] — **`tracker-comment.md` is missing from the owner table, yet it is the same kind of file as `commit-msg.txt` and `pr-description.md`.** The fix added those two because a later step uses them as-is when present (`template/src/pdca_harness/state.py:262-270`). `cleanup._close_issue` does the same with `tracker-comment.md`: when the file exists, it posts it verbatim as the public close comment on the issue (`template/src/pdca_harness/cleanup.py:171`, `:191`). Nothing in the harness writes it before Check.
  - Probe: a builder writes `tracker-comment.md`. `state.evidence_entry` returns `None`, so it is not quarantined and no line is printed. `cleanup._bundle_comment(d)` then returns the builder's text.
  - Fix: add a `("tracker-comment.md", OWNER_SIGNOFF_FLOW)` row, plus a cell in `PlantedLaterStepInputs`.

- NEEDS-HUMAN [human] — **A builder can overwrite `rubric-snapshot.md`, and neither this child nor #920 covers it.** The order of events:
  - The driver writes the snapshot inside the window but after the `before` listing: `_build_prompt` → `rubric.for_builder` → `rubric.load` (`template/src/pdca_harness/leaves.py:2604`, `rubric.py:187-200`).
  - The sweep exempts that name outright (`provenance.py:44`, `:321`).
  - The reviewer reads whatever snapshot is there (`rubric.py:188-191`).

  Probe: the driver pins the rubric inside the window, then the builder overwrites the file with "every finding here is noise". After Do nothing is quarantined, and `rubric.load` returns the builder's text. That is the rubric the reviewer is judged against (ADR-0006/#314). The same hole exists on main, but this diff now names the file as driver-owned and exempt. #920's scope ("files that existed before Do") also misses it, because the file did not exist when the listing was taken. Decide whether #920 takes it on (for example, the driver records a digest when it writes the snapshot), or name it in the docs 04 / ADR-0022 residuals list.

- NEEDS-HUMAN [human] — **The macOS claims are still untested on a real host.** That makes this part of the verdict provisional; it is not a refutation. Three cells skip on this Linux runner: case-insensitive filesystem, BSD `chflags`, and ACL deny (`template/tests/test_evidence_provenance.py:1175`, `:1195`, `:1208`). The T3 log shows the same: 3008 tests, `skipped=5`. The case-blind owner lookup and the directory-hold logic for flags and ACLs are proven only through mocks. This is the same gap round 2 flagged, and it is still open.

## Gate verdicts

The `check-gates.json` rows are accurate as far as they go: C4 is really red→green, and C5 really imports `pdca_harness`. The over-reach is in coverage. The PLANNED refusal and the owner table are narrower than the brief's own rules, as the `signoff-decision` and `tracker-comment.md` findings show. The directory-mode hold also changes `state.state` for bundles no builder ever touched. Green gates do not show either problem.

Housekeeping: one of my probes ran `python3 -I`, which ignores `PYTHONDONTWRITEBYTECODE`. It left four git-ignored `.pyc` files under `target/template/src/pdca_harness/__pycache__/` in this sandbox copy. No source file was changed.
<!-- pdca:leaf-complete -->
