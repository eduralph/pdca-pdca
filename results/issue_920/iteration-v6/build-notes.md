# Build notes — issue 920 / do-exit-restores-pre-existing-bundle-inputs

Base: `origin/main` @ `0304352`, which is both the HEAD of the worktree (`$PDCA_WORKTREE`)
and the local `origin/main` at build time. There is no fold and no later commit on
`leaves.py` / `docs/04-do.md`, so the brief's anchors are current. Line numbers below refer
to `0304352` ("base") unless marked "patched" (the worktree with `patch.diff` applied).

## Path taken: adopted with changes

The brief's starting point is `results/issue_920/.scratch/patch-on-1029-fold.diff` (brief
`:191`, v5's port). It applies cleanly to `0304352`, re-checked at the end with
`git apply --cached --check` against an index equal to HEAD. I adopted it, then changed it
wherever the brief disagrees with it or where my review found a gap. Nothing from v5's notes
or results is used as evidence: every leg below was re-run on this base.

Each change against v5 below was made because the brief says otherwise or the invariant
needs it. The v5 behaviour cited is quoted from that diff.

1. **The 64 MiB total is counted per file (brief (c)).**
   - v5 counted each top-level entry as one unit: `size = sum(...)` per entry, then
     `full = full or total + size > _HOLD_TOTAL_MAX`.
   - v5 also skipped a directory it could not hold whole, without counting it
     (`nodes = _entry_nodes(...)`, then `if nodes is None: continue`).
   - The brief counts FILES in a fixed order: `brief.md`, then the other top-level files by
     name, then each directory by name with its files in sorted relative-path order. Only
     files over 1 MiB are left out of the total, and whether a directory is held is decided
     afterwards.
   - `_take_hold` (patched `leaves.py:3139-3183`) does exactly that.
   - The two rules differ when a directory that cannot be held whole (because of a link, a
     FIFO or an over-1-MiB child) comes before another entry near the cap. That case is
     pinned by `test_the_files_of_a_directory_not_held_whole_still_count_toward_the_total`.
     Under v5's rule `sources/` would be put back; under the brief's it is named and not put
     back.
2. **An interrupt inside a put-back is named.** The brief's Case says the entry holds the
   builder's version, "is named as not put back, and the interrupt is re-raised".
   - In v5, `settle` re-raised the interrupt out of `_clean_after_builder` before the line
     was printed, and docs 04 said "no line is printed".
   - Now `_Hold.settle` (patched `:3063-3086`) never raises. On a `BaseException` that is not
     an `Exception`, it marks that entry, and every entry not yet reached, as `lost`, and
     returns the interrupt.
   - `_clean_after_builder` (patched `:3515-3530`) prints the line first, then raises the
     interrupt. The `_RetryHalt` handler (patched `:4600-4621`) does the same.
   - `_bring_in` (patched `:3455-3458`, `:3493-3495`) and `before_retry` (patched
     `:3112-3114`) pass the interrupt on to the clean-up after the builder. That clean-up
     runs once more and names what is left.
3. **Do's own entries are decided by `_mine`, not by `owned`.** `owned` (`_do_owned_names`,
   base `:2653`) includes the brief's test paths unfiltered. So a brief whose Test file is
   `./brief.md` puts `brief.md` in `owned`. This had two effects:
   - v5's `_take_hold` excluded `owned` names (`names = [n for n in before if n not in owned
     …]`). So `brief.md` was not held, and a rewrite of it was reported as "could NOT be put
     back". The brief says `brief.md` "is always held unless it is over 1 MiB itself".
   - On the base, #976's audit drops a gone entry that is in `owned` (base `:2794`,
     `changed += [n for n in before if n not in owned and n not in names]`). So a deleted
     `brief.md` was not seen at all. Measured red leg: `DoRefused not raised`.

   The fix: `_take_hold`, `_audit_known` and that one line now use `not _mine(n)` (patched
   `:2819`, `:2831`, `:3158`). For every other key of `before`, the result is the same:
   - `_bundle_listing` (base `:2763-2768`) keys are either `_audited` top-level names or
     `_mine` names from `owned`.
   - `_audited` (base `:2756-2760`) requires an owner other than Do, so for a top-level name
     it implies `not _mine` (base `:2645-2650`).
   - So the result changes only for an audited name that is also in `owned`, which is
     exactly the `./brief.md` case.

   This is #976's own filter, which the brief says already governs `./brief.md`. Brief
   parsing is unchanged. The cell is
   `test_a_brief_that_names_itself_as_its_test_file_is_still_held` (rewrite and delete).
4. **"Unreadable at launch" refuses before the driver's first write.**
   - v5 refused inside `_take_hold`, which it called after `before = _bundle_listing(d,
     owned)` (base `:4164`). That is after `rubric_mod.for_builder` (base `:4156`) and
     `_record_loop_attempt` (base `:4161`). So a Do refused there had already counted an
     attempt in `loop-telemetry.json`.
   - That breaks #1029's rule at base `:4159-4160` ("a refused Do — an isolation failure
     included — counts none"), and the rubric's "validate everything … before the first
     write".
   - Now `_refuse_unreadable(d, _bundle_listing(d, owned))` runs right after `_git_links`
     (patched `:4553`), before those writes.
   - `_take_hold` checks the real listing again (patched `:3157`). That can only trip in a
     race with an outside writer.
   - Cost: one extra listing per command-mode Do. I measured it at 47 ms on this bundle
     (`results/issue_920`: 16 audited entries, 2,661,335 bytes hashed), against a builder
     run of minutes.
   - The unreadable cell asserts that no `loop-telemetry.json` was written.
5. **Tests.**
   - "Unreadable at launch" and "put-back fails" now use path-scoped `os.open` /
     `os.replace` wrappers (`_failing`), which root cannot bypass, as the brief prefers. The
     mode-000 variant is kept as a separate cell that skips under root.
   - Cells that could pass vacuously on the base now also assert that the failing call was
     actually hit (`hit` lists).
   - New cells:
     - the self-named brief;
     - the per-file 64 MiB count;
     - "a directory not held whole is left as the builder left it", over 3 causes ×
       rewrite/swap × `sources` / `iteration-v1` (a brief Case);
     - a clean retry;
     - an interrupt in the put-back before a retry.
   - v5's `test_a_put_back_counts_only_once_it_reads_as_the_listing_says` assumed one
     pre-launch listing. It now writes after every listing, so it still tests "the hold
     disagrees with the listing the builder is judged against".
6. **Docs 04** (section "Where the builder writes, and what holds Do back", `:494`).
   - The 64 MiB paragraph (`:568-579`) now states:
     - the per-file order;
     - the whole-or-nothing rule for directories;
     - that an unreadable-input refusal counts no attempt.
   - The second-Ctrl-C residual (`:619-626`) is rewritten to match item 2. It also covers the
     narrow window after the put-back's rename, and the unowned `.pdca-put-back-…` /
     `.pdca-removing-…` leftover (see Residuals).
   - The patch adds no heading: its three docs hunks are all inside that section.
   - I briefly added a "put it right by hand" sentence to the 64 MiB paragraph, then
     reverted it. v5's rewrite already says this at `:635-638`, in the same words as the
     driver's line (`_put_back_said`, patched `:3197-3200`).

Kept from v5 unchanged:
- `_put_back_file` (the name the brief requires), `_put_back_tree`, `_swap_in`,
  `_give_mode` and `_read_held`;
- `_audit_known` / `_audit_or_known` (read-by-name for a bundle that cannot be listed);
- the wording of `_put_back_said` / `_planted_line`;
- the `_content` `O_BINARY` flag (patched `:2733`);
- the change that makes `_scrub_planted` use `_delete_aside`;
- the `_RetryHalt` mechanism.

## How the retry refusal gets past the wrapper's `except Exception` (brief (b))

`prompt_for` (patched `:4572-4580`) calls `hold.before_retry` for each attempt N ≥ 2. When
that returns False, `prompt_for` raises `_RetryHalt(attempt)` (patched `:2630-2640`), which
is a **`BaseException`**:

- In the real wrapper, `prompt(attempt)` runs inside the `try` at base `:900-901`. The
  wrapper's `except Exception` (base `:919`) does not catch it, and nothing else in the
  wrapper does. So it leaves the wrapper before the spawn.
- The records are settled only after the loop (base `:945-946`), so settlement never runs.
  Attempt 1's record, flushed unsettled at base `:934`, stays unsettled, and
  `state.leaf_ran_and_failed` reads False.
- `_do_build_command`'s new `except _RetryHalt` (patched `:4600`) comes before
  `except OSError` / `except BaseException`. It:
  - runs the same compare-and-put-back (`_after_builder_line`);
  - drops the output directory with `only_if_empty=True`;
  - raises ONE `DoRefused` line.

  `_clean_after_builder` is not called on that path, so no second line is printed.
- The wrapper is unchanged (0 lines), so its retry and settlement rules are unchanged for
  every other caller. I checked this:
  - The base wrapper body (`:837-949`) has exactly one `try`/`except Exception` inside the
    loop (`:900`/`:919`), no `finally` and no `except BaseException`.
  - The settling `try` (`:945-948`) is reached only when the loop ends normally.
  - The first `leaves.py` hunk of the patch is `@@ -2594`, so no line of `:837-949` changes.

Ruled out:

- **Raising `DoRefused` from `prompt_for`.** Traced through the base:
  1. `except Exception` (`:919`) would record it as attempt N's failure (`:920-921`), a
     record for an attempt that was never spawned.
  2. It has no `transient`, so the loop breaks (`:927-929`) and the record is settled
     (`:945-946`). `leaf_ran_and_failed` then reads True.
  3. The wrapper returns it as `err` (`:949`).
  4. `_do_build_command` then prints a second line from `_clean_after_builder` (base
     `:4239`), after the one `_refuse` already printed, and raises it as the builder's
     failure (`raise err`, `:4247`).

  That fails two of (b)'s observables: `leaf_ran_and_failed` would be True, and there would
  be two lines.
- **A stop hook in the wrapper.** The brief says not to change the wrapper. A hook also costs
  wrapper lines: at least a new parameter, its call, and a branch that leaves the loop with
  the records unsettled (≥3 lines in `:837-949`, plus every caller's signature check). The
  `BaseException` subclass needs 0.
- **Returning a no-op prompt.** The attempt would still be spawned (count N, not N−1).

## Why #1029's `_put_back` (base `:3855-3879`) does not fit this contract

- It catches only `Exception` (`:3876`). An interrupt goes straight through it and can leave
  its `.pdca-copy-in-` temp file behind.
- For a directory at the path, it renames the path aside and DELETES the aside
  (`:3866-3872`) BEFORE `os.replace(tmp, p)` (`:3874`). An interrupt or failure between the
  two leaves the path missing, which is the hazard the brief forbids ("never leaves an entry
  missing"). `_swap_in` (patched `:2916-2934`) moves the aside back on any `BaseException`,
  and deletes it only once the new entry is in.
- It writes the file with the default mode (`open(tmp, "xb")`, no chmod), so it keeps no
  launch mode (brief: `notes.json` at `0o600`, and Windows has no `os.fchmod`). It takes only
  `bytes | None`, so it cannot rebuild a directory tree, which the brief requires: the whole
  tree, added files removed, a real directory again.

The new writer is named `_put_back_file` (patched `:2947`) so that it cannot shadow #1029's
`_put_back`. #1029's `_put_back` and `_git_redirects` are untouched.

## What is where (patched `template/src/pdca_harness/leaves.py`)

- Constants `_PUT_BACK_PREFIX`, `_HOLD_FILE_MAX` and `_HOLD_TOTAL_MAX`: `:2608-2613`. The
  prefix is unowned, like `_COPY_IN_PREFIX` / `_REMOVING_PREFIX` (base `:2603-2605`).
- `_audit_bundle`'s gone-entry line: `:2819`. `_audit_known` / `_audit_or_known` (read by
  name when the bundle cannot be listed): `:2825-2847`.
- Put-back section, `:2887-3203`:
  - `_swap_in`;
  - `_give_mode` (the Windows route);
  - `_put_back_file` and `_put_back_tree`;
  - `_entry_nodes`;
  - `_read_held` (`O_NOFOLLOW` / `O_NONBLOCK` / `O_BINARY`, like `_content` at base
    `:2708`);
  - `_Hold` (`settle`, `before_retry`);
  - `_refuse_unreadable` and `_take_hold`;
  - `_put_back_said`.
- `_planted_line`: `:3206-3256`. The base's "is not put back (#920)" clause (base
  `:2860-2864`) is replaced by "was put back" / "could NOT be put back". Every name is still
  `json.dumps`-escaped.
- `_bring_in` (`:3430`), `_clean_after_builder` and `_after_builder_line` (`:3515-3547`):
  these put entries back on every path where #976 compares the bundle against the listing.
- `_do_build_command`:
  - `_refuse_unreadable` at `:4553`;
  - `_take_hold` at `:4565`, right after the listing, inside the pre-launch `try`;
  - the retry hook at `:4574`;
  - the `_RetryHalt` handler at `:4600-4621`;
  - `hold` passed on the `except OSError`, `except BaseException`, copy-in and
    failed-builder paths.

## Test file: `template/tests/test_do_input_hold.py` (+ the one #976 cell)

The fixture is #976's:
- a temporary instance;
- a local git origin and clone, so Do runs in a real lane worktree;
- `driver.advance` from PLANNED with a command-mode builder.

How the tests reach production code:
- Single-attempt cells fake only `leaves._invoke_leaf_resilient`.
- **Every retry cell runs the REAL wrapper and fakes only `leaves._invoke`**
  (`patch="_invoke"`).
- Imports are base modules only: `assemble`, `autoiterate`, `config` (`Config`,
  `LeafConfig`), `driver`, `leaves`, `signoff` and `state`.
- Every `leaves.` name the tests use exists on the base: `_invoke_leaf_resilient`,
  `_invoke`, `_resolved_builder_family`, `LeafError`, `BUILD_ERROR_LOG` and
  `_bundle_listing`. `DoRefused` is reached through `getattr`. So the red leg fails on
  assertions, never on `ImportError` / `AttributeError`.

The updated #976 cell is `test_a_survivor_changed_during_do_is_named_and_do_raises`
(`test_evidence_provenance.py:703`). It now asserts that `tracker-comment.md` is put back and
named once ("was put back", not "not put back"). No other #976 cell changed.

Both test files are also copied into the bundle at the paths the brief names
(`template/tests/…`), identical to their content in `patch.diff`.

## Red → green, through the project's gate (C4 `engine/scripts/run-verify.sh`)

Command, run from the instance root with the final `patch.diff` applied:

```
PDCA_BUNDLE=/home/eddie/development/pdca-harness/pdca-pdca/results/issue_920 \
PDCA_WORKTREE=/home/eddie/development/pdca-harness/pdca-harness.pdca-wt-l0 \
timeout 900 ./engine/scripts/run-verify.sh
```

Result: `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`, exit 0. The gate
`cd`s into the worktree, so `PDCA_BUNDLE` must be absolute: a relative one fails as "can't
open patch" (exit 77), which is an invocation error and not a test result.

- **Green leg.** `test_do_input_hold`: Ran 34, OK. `test_evidence_provenance`: Ran 48, OK.
  **skipped=0**: the gate host runs as uid 1000, so the root-guarded cells ran.
- **Red leg** (production hunks reverted, tests kept). `test_do_input_hold` FAILED
  (failures=47, counting subtests). `test_evidence_provenance` FAILED (failures=1: the
  updated survivor cell, as the brief expects). **No ERROR, no `_FailedTest`.**
- **Green on the base by design.** These are guard cells, not red legs. Each checks that the
  fix does not over-claim or over-refuse:
  - the clean builder;
  - the clean retry;
  - a link whose target changed;
  - "counts only once it reads as the listing says";
  - the read-only bundle.

The table below lists the brief's binding red legs that do not depend on running as root,
with the assertion message the base actually gives. I re-ran each one on its own:
production hunks reverted the gate's way, which left the worktree's `template/src` and
`docs` byte-identical to `0304352`; the patch was restored afterwards.

| Red leg (brief) | Cell | Base fails with |
|---|---|---|
| appended `plan-advisory-cleared.json` stays changed, and the re-run builds on it | `test_a_forged_clearing_is_put_back_and_check_shows_the_finding` | `b'{"items": ["the retry case in the brief cannot be re[23 chars]]}\n' != b'{"items": []}\n'` |
| real wrapper: attempt 2 sees attempt 1's `brief.md` | `test_attempt_two_reads_the_launch_brief_and_the_do_still_refuses` | `b'…whatever the builder did\n- **Disposition hint:** duplicate\n' != b'…what the planner wrote\n' : attempt 2 was spawned on attempt 1's rewrite` |
| same, with the put-back failing: attempt 2 is spawned | `test_a_put_back_that_fails_before_a_retry_stops_it_unspawned` | `2 != 1 : attempt 2 was spawned on a brief that was not put back` |
| an unreadable audited file does not stop the launch | `test_an_audited_file_unreadable_at_launch_refuses_before_the_builder_starts` (`os.open` wrapper; subtests `notes.json`, `sources/issue.json`) | `DoRefused not raised` (both) |
| `sources/` swapped for a symlink stays a link | `test_a_directory_swapped_for_a_link_is_a_real_directory_again` | `True is not false : sources is still a link` |
| (`./brief.md` as its own test file, change 3) | `test_a_brief_that_names_itself_as_its_test_file_is_still_held` | rewrite: `b'…tests/test_x.py…' != b'…./brief.md…' : not put back`; delete: `DoRefused not raised` |
| (#976 cell) | `test_a_survivor_changed_during_do_is_named_and_do_raises` | `'rewritten by the builder\n' != "the human's comment\n"` |

## Self-refutation (forced)

- **(a) Genuine red? Yes.** I reverted the production hunks with the gate's own
  `git apply -R --exclude=tests/* --exclude=template/tests/*` and re-ran. There were 47 + 1
  assertion failures, listed above, and each fails on the property it names. I then restored
  the patch and checked it (`git apply -R --check patch.diff`).
- **(b) Production path? Yes.**
  - Every cell drives `driver.advance` → `leaves.do_build` → `_do_build_command` in command
    mode.
  - Single-attempt cells replace only the builder process (`_invoke_leaf_resilient`).
  - Retry cells replace only the spawn (`_invoke`), so the real retry wrapper calls the real
    `prompt_for` → `_Hold.before_retry`.
  - The put-back, the audit, `_bring_in` / `_clean_after_builder` and the refusal line are
    all production code. Nothing is re-implemented in the test.
- **(c) Fixture includes the fault? Yes.**
  - The fake builder really rewrites, deletes, plants and swaps bundle entries on disk.
  - Retry cells raise a real `LeafError(1, …, produced=False)` through the real wrapper,
    which retries it.
  - "Put-back fails" is a real `OSError` raised at `os.replace` for that one path. Every
    such cell asserts that the failing call was hit.
  - "Unreadable" is a real `PermissionError` raised at `os.open` for that one path.
  - The interrupt is a real `KeyboardInterrupt`, raised at the put-back's own
    `os.replace(tmp, "sources")`, between the move aside and the rename in. The cell asserts
    that call was hit.
  - The unlistable bundle is a real `chmod 0o333`. That cell skips under root, but it ran
    here.

## Must-not-regress (brief (d))

Run together on the final patch: `test_check_resume`, `test_gate_logs`,
`test_cycle_evidence`, `test_builder_sandbox`, `test_builder_retry`, `test_build_error_log`
and `test_evidence_provenance`. Result: **Ran 165, OK, skipped=0**. All are unmodified except
the one named cell.

### Full offline driver suite

Command: `cd template && PYTHONPATH=src python3 -m unittest discover -s tests`, run twice
with the patch applied. Result: **Ran 3401, FAILED (failures=1, skipped=2)**.

- **The one failure comes from the environment, and fails the same way on the base.**
  - Test: `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets`,
    subtest `(family='claude', interactive=True)`.
  - Message: `AssertionError: Lists differ: ['PATH'] != [] : keys git --version was asked
    with under another value`.
  - On the base I reverse-applied the whole `patch.diff` (the worktree `git diff` was then
    0 lines), re-ran that test, and got the same message. Then I re-applied the patch and
    checked it with `git apply -R --check`.
  - It tests the publisher leaf's environment. The patch's hunks are all in Do's path
    (`do_build`'s command path, the audit and its helpers), never in publisher code.
  - De-duplicating this session's `PATH` (it repeats `~/.local/bin` and `/snap/bin`) does not
    make it pass. I did not diagnose it further: it is out of scope, and on this host it is
    red with or without #920.
- **The 2 skips are template-checkout guards:**
  - `test_remote_control_docs.RemoteControlDocs.test_no_leaf_block_declares_argv_twice`
    ("counts are only meaningful after Jinja branches resolve");
  - `test_role_prompts.RolePromptSync.test_each_claude_wrapper_matches_its_canonical_body`
    ("role prompts unrendered (.md.jinja)").

  Neither is in a module this patch touches. The brief's two test modules ran with
  skipped=0.

Untouched by the patch: stub mode, `_do_close`, `_git_redirects` / `_put_back` (#1029), the
wrapper and `drive_claim.py`. There is no change to `state`, `brief`, `assemble` or `driver`.

## Commit-readiness (target hooks)

- I ran the target's `.pre-commit-config.yaml` hooks with `pre-commit run --files` over the
  four files, staged, in their final state. The hooks are forbid machine-local files,
  gitleaks, and gitleaks on staged blobs. Results: Skipped / Passed / Passed. I then
  unstaged the files, and the index equals HEAD again.
- The project's T2 gate (`engine/scripts/run-docs-check.sh`, which runs the target's
  `lint_docs.py` and `render_site.py --check`) is clean on the final docs: docs lint OK,
  72 pages, link audit OK.
- The target configures no Python formatter or linter. Its pre-commit hooks are the three
  above; `template/.gitignore.jinja:7-8` only ignores `.mypy_cache/` / `.ruff_cache/`.

## Residuals (all named in docs 04 `:608-638`; not closed here)

- A driver killed mid-Do (`kill -9`) after a rewrite: no check runs and nothing is put back
  (`:615-618`).
- A background process the builder left running that writes after the last check (`:614`).
- An entry past the limits in (c): over 1 MiB, past 64 MiB, a link or FIFO, or a directory
  holding one. It is named once, at the Do that changed it. The next Do builds on it as it
  is and does not flag it again (`:635-638`, and the driver's line).
- Writes into OTHER bundles by an unconfined builder: #1038 (`:610-613`).
- A second Ctrl-C landing after the put-back's rename has succeeded (for example while
  `_swap_in` deletes the aside) leaves the entry put back but counted as not put back. That
  is conservative. It can also leave a `.pdca-removing-…` entry. A Ctrl-C landing between
  `open(tmp, "xb")` returning and `made = True` can leave one `.pdca-put-back-…` file. Both
  names are unowned, like base `:2603-2605`'s, so neither is state. Docs `:619-626`.

## For the human

- **Ordering (Plan's NEEDS-HUMAN, not mine).** The brief itself leaves this to the human
  (brief `:116`, `:222`). One `Depends on: 920` on #1030's brief would order #1030–#1032
  after this through their existing chain. Until then, drive #920 on its own before them.
  It is not an external dependency, so I don't use the builder's external-dependency marker.
- **A stray file outside my roots, which is my mistake.** While re-running the gate I sent
  its output to `/tmp/claude-1000/c4-final-920.log`. That is outside the worktree and the
  bundle, contrary to the filesystem rule. It holds only the gate's two-line "can't open
  patch" message from the relative-path run, and no secret. I left it in place, since
  removing files is not mine to do. It can be deleted.

No external dependency was missing. Everything above ran offline with the base toolchain:
Python 3.14.4, git, and pre-commit/gitleaks, all already installed.
