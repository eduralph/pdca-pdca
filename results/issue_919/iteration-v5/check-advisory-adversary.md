# Adversarial review — issue 919 (builder staging + copy-in + refusal)

**Short version:** I re-ran the proof and it holds for the driver-side logic. But I broke the refusal (criterion c) with one concrete input: a builder that runs unconfined takes the bundle from PLANNED to COMPLETE in one `driver.advance` without making the bundle unwritable. Under `sandbox = false`, which this host needs, that builder is the real one.

## Evidence re-check

- **Red→green is real for what it tests.** In `gate-logs/C4-verify.log`, the new file fails on the red leg with assertions only ("FAILED (failures=37, skipped=1)", no import errors). I re-ran it on the patched target at `$PDCA_TARGET`: 33 tests, OK, 1 skipped. It drives the real `driver.advance` / `leaves.do_build` and fakes only `_invoke_leaf_resilient`. So C5's "exercises production" claim holds.
- NEEDS-HUMAN [human] — **The headline property ("the builder cannot write into the bundle") is shown only by settings-shape checks.** The one skipped test is `RealClaudeSandbox` (`template/tests/test_evidence_provenance.py:859-861`). It cannot run here: I ran `unshare -Ur true` and got "write failed /proc/self/uid_map: Operation not permitted". So the C4 PASS row proves that `_builder_launch` / `_seed_builder_settings` (`template/src/pdca_harness/leaves.py:2855`, `:2803`) write the right JSON and argv. It does not prove Claude Code enforces them. Three things are still untested:
  - whether `sandbox.filesystem.allowWrite` from a project-scope file actually grants the worktree's git dirs (the `git commit` leg);
  - whether the `Edit(//…/**)` / `denyWrite` pair stops Bash;
  - what a fresh `PRE_COMMIT_HOME` plus a sandbox with no network does to a target's commit hooks.

  The brief (Falsifiability) asks sign-off to decide whether that is enough for a `sev:critical` fix. My verdict on this point is provisional: the missing toolchain is a gap in the evidence, not a refutation.

## Refutations

- NEEDS-HUMAN [impl] — **A directory-shaped `patch.diff` gets past the scrub, and the bundle reads COMPLETE.** `_scrub_past_plan` (`template/src/pdca_harness/leaves.py:2922-2940`) removes a planted directory with `shutil.rmtree(p)` (`:2936`). It runs unguarded on the success path (`:3116`) and inside `contextlib.suppress(OSError)` on the failure path (`:3271-3272`). It also runs before the hold check.

  The failing case: the builder does `mkdir -p <bundle>/patch.diff/x && touch <bundle>/patch.diff/x/y && chmod 555 <bundle>/patch.diff/x`, plants `check-gates.json` and an accepted `SUMMARY.md`, and exits 0 (or 1). The bundle directory itself stays writable. I ran this through the test's own fixture with `[leaves.builder] sandbox = false`:
  - On exit 0, `rmtree` raises PermissionError and Do raises. `state.state(d)` is `COMPLETE`. No "Do refused" line names the planted files, and the report ends with "the bundle reads COMPLETE".
  - On exit 1 the result is the same `COMPLETE`, and the error is swallowed by the `suppress`.

  This breaks criterion (c) ("leaves `state.state(d)` = PLANNED"), the brief case "never left to make the bundle read past PLANNED without copy-in", and the fail-closed rule. It also falsifies `docs/04-do.md:372-374` ("the bundle never reads past `PLANNED` without the copy-in").

  The named residual at `docs/04-do.md:389` only covers a builder that "makes the bundle unwritable". This case doesn't do that. The close marker can be planted the same way.

  Suggested fix (no chmod, no quarantine): `os.rename` the planted entry to an unowned `.pdca-…` name first. That only needs write access on the bundle. Then remove it best-effort. Also run the `later_beat_evidence` hold check before the scrub, so the one naming line is always printed. Add a regression test for the read-only-subdirectory case.

- NEEDS-HUMAN [impl] — **The role prompt still tells the builder to write into the bundle.** `template/agents/builder.md.jinja:45-47` (not changed by the patch) says to write "the bundle directory the driver prompt names for your three artifacts". The driver prompt now names the bundle only as the place it must NOT write. `template/AGENTS.md.jinja:20` says the same for every role. The comment at `template/.claude/agents/builder.md.jinja:16-17` ("the builder's Bash cwd is the bundle dir") is now wrong as well.
  - For a builder that runs unconfined (opt-out or `generic`), following its role file leads to `_bring_in` raising "wrote patch.diff straight into the bundle and none into its output directory". That wastes the whole Do.
  - For a sandboxed builder, it is told to do something the sandbox then denies.

  Point both files at `$PDCA_DO_OUTPUT`.

- NEEDS-HUMAN [impl] — **A refused re-run deletes the failed builder's error record.** `do_build` unlinks `build.error.log` / `build.memory.jsonl` (`template/src/pdca_harness/leaves.py:2402-2403`) before `_do_build_command` reaches `_hold_before_do` (`:3178`). Failing case:
  1. A builder plants `check-gates.json` and dies, so `build.error.log` holds its stderr.
  2. The next `pdca run` is refused before any launch.
  3. That refused run has already deleted the log and written a one-line "Do refused" record in its place.

  I confirmed this with the fixture. The record of the builder that planted the file is gone after the first re-run, which is when the human needs it. Run the hold check before the unlink in command mode.

## Attempted, could not refute

These all held:
- the `t -> .` symlink route, including a brief rewritten after launch (the list of owned names is captured before launch, and `_dest_refusal` walks every part of the destination path);
- Check evidence that appears during copy-in (it is read back and the copy is undone);
- planted names containing `\n` or ESC (escaped with `json.dumps`);
- `plan-advisory-*` logs not holding Do;
- `iteration-v*` / CYCLE_EVIDENCE_ONLY not holding Do;
- an iterate-do archiving `tracker-comment.md` and the publish artifacts. `_archive_iteration` tolerates the duplicate names, and `flow._apply_decision` unlinks `signoff-decision` before `run_issue`;
- the codex staging directory sitting outside `/tmp` and `$TMPDIR`;
- a staging directory inside the edited tree (refused);
- symlinks or FIFOs on the copy-in source side (refused);
- stub mode and `_do_close` being left untouched.

<!-- pdca:leaf-complete -->
