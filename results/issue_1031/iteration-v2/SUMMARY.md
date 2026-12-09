# Result — issue 1031 / builder-sandbox-codex-argv-confinement

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: 
- Success criterion: In the gated suite, with a faked builder.
  - **The fixture is restated here** so the brief does not strand on another child's: `leaves._invoke_leaf_resilient` is monkeypatched to record `workdir`, `extra_argv`, `env`, its `**kw` (`drop_env` included) and a call count, and `driver.advance` runs from PLANNED in a lane.
  - **"The unconfined line"** means exactly one stderr line per Do containing `ran unconfined` and `codex`. That is `_after_builder`'s line (`leaves.py:4055`). #1054's brief makes those two substrings a contract, and the test matches on them only. So the "why" this child passes for codex must name the family.

  For a codex-family command builder:
  - **The argv that is screened is the composed one.** It is what `_invoke` builds (`leaves.py:757-761`, `:800-803`), in that order:
    - `builder.argv` plus the role argv from `_role_injection`;
    - `_mapped_argv(...)` (`:178`);
    - the driver's `extra_argv`, the new temp-root fields included;
    - `profile.stream_argv` when the stream format is known (codex's `codex-stream-json` is; the builder launches with `stream_json=True`). The fake replaces `_invoke_leaf_resilient`, so the screen runs in `_do_build_command` before the launch, over that composition. Every field may come from a `[families.codex]` override. (`network_argv` is not part of it: only Check leaves get it, through `_sandbox_argv`, `:5604`.)
    - Cells, each printing the unconfined line:
      - `[families.codex] effort_argv = ["-c", "sandbox_mode=danger-full-access"]` with the builder's `effort` set;
      - `[families.codex] stream_argv = ["--json", "--yolo"]`;
      - an override of a new temp-root field that carries `-s danger-full-access`.
  - **Grants.**
    - `extra_argv` grants no bundle path. The builder keeps its edited tree as cwd (#1029), its output directory, and the tree's git dirs.
    - This is codex-only. The shared grant keeps the bundle for gemini, and a cell pins that a gemini builder's `extra_argv` is unchanged.
    - Codex still reads its brief. On codex-cli 0.172.0 `workspace-write` restricts writes, not reads. It was checked at Plan with `codex sandbox -c 'sandbox_mode="workspace-write"' -c sandbox_workspace_write.exclude_slash_tmp=true -c sandbox_workspace_write.exclude_tmpdir_env_var=true`, from a cwd outside the bundle dir. `cat <bundle>/brief.md` printed the brief (rc 0), `touch <bundle>/x` failed with "Read-only file system", and a `touch` in cwd succeeded. Do re-runs those three commands and pastes them in build-notes; see External dependencies.
  - **Confined.** The builder reads as confined only when its composed argv carries at least one sandbox-mode signal AND every sandbox-mode signal in it is `workspace-write` or `read-only`. The signals:
    - `--sandbox <v>`, `--sandbox=<v>`, `-s <v>`, `-s=<v>`, `-s<v>`;
    - `-c sandbox_mode=<v>`, `-csandbox_mode=<v>`, `--config sandbox_mode=<v>`, `--config=sandbox_mode=<v>`.

    The value may be bare or TOML-quoted. A `-c` key is compared after TOML dotted-key normalisation: quoted segments are unquoted, and whitespace around `=` and `.` is dropped. So `-c '"sandbox_mode"=…'` and `-c ' sandbox_mode = …'` are the same signal (`-c` parses its value as TOML, per `codex exec --help`).

    The rule is order-independent and does not rely on which channel codex gives precedence to. One off value in either channel, before or after a confined one, makes the argv read as unconfined. Cells:
      - `-s workspace-write -c sandbox_mode=danger-full-access`, and the reverse order;
      - `--sandbox=danger-full-access`;
      - `-s danger-full-access -s workspace-write`;
      - `-c '"sandbox_mode"="danger-full-access"'` (a quoted key);
      - an argv with no sandbox signal at all.

    Each prints the unconfined line. `--sandbox=workspace-write` alone, and `-c sandbox_mode=read-only` alone, print none.
  - **Off or widened.** Each of these prints the unconfined line, in each spelling listed (#976's refusal still applies):
    - `-s danger-full-access`, in every signal spelling above;
    - `-c sandbox_mode=danger-full-access`;
    - `-c default_permissions=…`;
    - `-c sandbox_permissions=…` (the help's own example is `["disk-full-read-access"]`);
    - `-c sandbox_workspace_write.writable_roots=…`, the argv spelling of the config-file residual below;
    - `-c sandbox_workspace_write={…}`: the whole table, in inline-table form, whatever it holds;
    - `-c sandbox_workspace_write.exclude_slash_tmp=false` and `….exclude_tmpdir_env_var=false`, which undo the temp-root flags below;
    - `--dangerously-bypass-approvals-and-sandbox`, and its hidden alias `--yolo` (accepted by codex-cli 0.172.0, absent from `--help`);
    - `--trust`;
    - `--dangerously-bypass-hook-trust`;
    - `-p` / `--profile`;
    - `-c profile=…`;
    - `-o` / `--output-last-message`;
    - `--remote <addr>`, where commands run under another server's policy;
    - `--worktree`, which moves the working root to a tree the driver did not name;
    - a builder-argv `--add-dir` / `-C` / `--cd` that covers `cfg.root`, a bundle, or the output base `<instance>.pdca-do` beyond this Do's own output directory.

    One cell per row. The `-c` rows use the key normalisation above.
  - **What "every spelling" means here.** The claim is the enumerated table, not every string codex might accept.
    - build-notes pastes `codex --version` (0.172.0 or later; this host has 0.172.0) and the `codex exec --help` line for every flag in the table.
    - It also pastes the result of probing each long flag's known aliases with `codex exec <alias> --help`. Accepted means an alias, rejected means "unexpected argument". At Plan, `--yolo` was accepted and `--full-auto` was rejected.
    - An accepted alias of a row in the table, found by that probe, is added to that row with its own cell.
    - A different channel that the help or the probe shows, and that no row covers, is recorded in build-notes as a NEEDS-HUMAN item and gets no code.
    - The Check reviewer compares the table against the pasted help and probe output.
  - **Temp roots.**
    - A confined argv carries `-c sandbox_workspace_write.exclude_slash_tmp=true` and `-c sandbox_workspace_write.exclude_tmpdir_env_var=true`. At Plan, without them a sandboxed `touch` under `/tmp` outside cwd succeeded; with them it was refused.
    - The launch env's `TMPDIR` is `<output dir>/tmp`, created before launch. It is inside the granted output directory and is not a Do-owned name, so copy-in never brings it into the bundle (`_bring_in`, `leaves.py:3059`, copies only owned names).
    - The driver removes `<output dir>/tmp` once the builder has stopped, on every path: in the same `finally:` that calls `_after_builder` (`leaves.py:4192-4196`). That is before copy-in and before any `_drop_output_dir` (`:2693`), so the drop and the kept-for-report output directory behave as they would without the write.
    - Cells. In each, a faked builder writes `$TMPDIR/scratch`:
      - it then succeeds: BUILT, with no `tmp` in the bundle, and the output directory is dropped as without the write;
      - it then returns a failure (the `err is not None` path, `:4237-4240`): no `<out>/tmp` remains, and the output directory is dropped when otherwise empty;
      - it then raises (the `except BaseException` path, `:4208-4215`): the same.
  - **Profile fields.**
    - The temp-root flags come from new `FamilyProfile` fields, overridable through `[families.codex]`. An override is still screened as part of the composed argv.
    - `families.resolve` (`families.py:138-163`) validates nothing today. A string override of a tuple field becomes a string that `list()` splits into characters. So the validation is new, and it covers the new keys only. Existing keys keep their pass-through, and unknown keys are still ignored.
    - A new key whose override is not a list of strings raises `ValueError` from `resolve` with `families: [families.<name>] <key> must be a list of strings, got <type>`. Cells: a bare string, and a list holding a non-string.
  - **Residuals** (documented in `docs/04-do.md`, not pinned):
    - `writable_roots` in `~/.codex/config.toml` widens codex without any argv (human ruling);
    - feature toggles (`--enable` / `--disable`, `-c features.*`) are not screened.
  - **Version pin.** The profile comment `Verified on codex-cli 0.142.3` (`families.py:120`) is re-pinned to the version build-notes pastes.
  - **Old-contract tests.** `test_do_confine.py:116` is rewritten to the new contract.
- Repo + branch target: eduralph/pdca-harness @ main (main only; no backport. #1029 is merged on `main`; the other prerequisites fold in through `$PDCA_VERIFY_BASE`)
- Scope (one logical fix) / out of scope: 

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: Fixed
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix: pass — C4 PASS — red without the fix, green with it
- C5 added test exercises production, not a copy: pass — 1 added driver-suite test(s) import the production package 'pdca_harness'

## 4. Conformance (Check — stack)
- T1 Structure: none — (no gate configured)
- T2 shape: docs lint + site render link audit: pass — docs lint clean, site render + link audit clean
- T2 host CI parity: target docs-check.yml on the pushed tree: pass — host CI parity on the patched tree — docs lint clean, site render + link audit clean
- T3 runtime: render/update-compat + offline driver suites: fail — root suite FAILED (rc 1), driver suite FAILED (rc 1)
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

# Advisory review — NOT COMPLETED

The reviewer did not produce a verdict table (reviewer leaf failed: Command '['systemd-run', '--user', '--scope', '--quiet', '--collect', '--property', 'MemoryMax=16G', '--property', 'MemorySwapMax=0', '--property', 'ManagedOOMMemoryPressure=kill', '--', 'codex', 'exec', '--sandbox', 'workspace-write', '--skip-git-repo-check', '-c', 'model_reasoning_effort=high', '-c', 'sandbox_workspace_write.network_access=true', '--json']' returned non-zero exit status 1.).

<!-- pdca:leaf-status human-empty -->

Failure class: **substantive — needs a human.** The leaf ran but did not yield a usable verdict; do not assume an infra blip. See `check-review.error.log` in this bundle for the captured error.

- NEEDS-HUMAN — re-run the Check reviewer; this bundle has no advisory review and must not be accepted until one exists.

### Advisory — code-review

# Advisory code review — #1031 codex builder argv confinement

Lenses: correctness bugs the patch introduces, plus reuse, simplification and efficiency. All line numbers are on the patched target at `$PDCA_TARGET`.

## Summary

No blocking correctness bug was found in the new screen. Each fix requested in the round-1 carry-forward is in the patch:

- `sandbox_mode` and the two temp-root keys are now compared exactly as codex reads them (`codex_config_as_read`). The `casefold()` reading only makes the result stricter.
- The missing cell, `-c SANDBOX_MODE=workspace-write` alone, is in the tests and expects one unconfined line.
- `_BUILDER_STREAM` now feeds both the screen and the `_invoke_leaf_resilient(... stream_json=...)` call (`template/src/pdca_harness/leaves.py:6243`).
- The screen and the spawn build the argv in one place, `_spawn_argv` (`leaves.py:202ff`). `CodexSpawnedArgv` checks the screen against what is really spawned, including interactive builders.

What I checked and found sound:

- **TMPDIR lifecycle.** Before the builder is spawned, a raise in the pre-launch `try` drops the whole output directory, `<out>/tmp` included (`leaves.py:6187-6189`). After the builder stops, the TMPDIR removal sits in the `finally:` before `_after_builder` (`leaves.py:6254-6256`). So it runs on the success path, the `err is not None` path, the raise path and the `_RetryHalt` path.
- **Refactors keep behaviour.** `_git_denies` → `_git_writes` and `_role_injection` → `_role_argv` keep their behaviour. The seed separator moved into `_spawn_argv` but stays in the same place relative to the memory-cap prefix and `_exec_watched`.

Gate context: the T3 failures do not come from this diff. One is `test_render_then_slice`, which hit a live `overloaded_error 529` (`gate-logs/T3-suite.log:83-99`). The other is the claude publisher `PATH` mismatch (`gate-logs/T3-suite.log:2106`, `:5913`). The carry-forward already records that one as host-dependent, and it touches no codex code.

## Findings

- NEEDS-HUMAN [human] — **The patch gives the codex builder a new write grant on the shared object store, including `objects/info/alternates`.** `template/src/pdca_harness/leaves.py:5815` grants `_git_writes(links)`, which for a lane is `<common>/objects` (`_GIT_SHARED = ("objects",)`, `leaves.py:4871`). Before this patch a codex builder had only the bundle and its output directory. The object store is shared by the primary checkout and every lane, and it holds `objects/info/alternates`, which git reads for all of them. Nothing in `leaves.py` or `worktree.py` checks `alternates` once the builder stops (I grepped both: no match). The #1029 checks cover "where a repository is" and HEAD, not the object store. The brief asks for "the tree's git dirs", and claude (#1054) already gets the same grant, so this is a scope decision, not a code bug. Someone should confirm that a confined codex builder is meant to be able to plant `alternates` or forge objects that every lane and the driver's own git will read. If not, file a follow-up for both families.
- **The `[families.codex] temp_roots_off_argv` check runs lazily, not when the config loads.** `template/src/pdca_harness/families.py:184-189` raises inside `resolve`. That runs on every `cfg.profile(...)` call (`config.py:539`): `doctor.py:349`, the planner grants (`leaves.py:1767`), and Do's `_do_build_launch` (`leaves.py:6085`, after `worktree.ensure` has already made the lane). So a bad override shows up as a `ValueError` traceback wherever a codex profile is first resolved, which could be mid-run or inside `pdca doctor`. Elsewhere in the config, a ValueError raised at load stops the run before any work (`config.py:773-779`). This fails closed and the brief puts the check in `resolve`, so I am not flagging it for a human. A follow-up could move it to config load (P3).
- NEEDS-HUMAN [impl] — **Two comments still describe the old #230 grant for codex.** The `_builder_launch` docstring ends "any other family: in the tree it edits (#136, #1029), as before." (`template/src/pdca_harness/leaves.py:5730`). It has no bullet for the new `_codex_launch` branch: no bundle grant, temp roots off, a `TMPDIR`, and an argv screen. The `_do_build_launch` comment says "every other family with a grounding flag is granted it beside the bundle" (`leaves.py:6092-6093`), which is now false for codex. Both sit next to code this diff changed. The fix is a comment-only edit, for example "codex: in the tree it edits, granted its output dir and git writes, never the bundle (#1031, `_codex_launch`)".
- **A retry can start with a missing `TMPDIR`.** `<out>/tmp` is made once, at launch (`template/src/pdca_harness/leaves.py:5819`, `tmp.mkdir()`). The output directory is shared by retries. If a dead attempt deletes or replaces `<out>/tmp`, the retry still gets `TMPDIR` pointing at it, and its `mkstemp`-style tools fail. That failure looks like a builder failure rather than the driver's own setup. A fix would be to re-create the directory (`mkdir(exist_ok=True)`, not following a link) in `prompt_for` for `attempt > 1`. This is P3, an edge case: nothing becomes unconfined and the `finally:` still cleans up.
- **Small simplification: `_role_argv` repeats a guard.** `_role_injection` already returns early on `not leaf.agent or cfg is None` before it calls `_role_argv` (`template/src/pdca_harness/leaves.py:140-143`), and `_role_argv` checks both again (`leaves.py:177-182`). This is harmless, and the second check is needed when `_spawn_argv` calls `_role_argv` directly. No change is needed; noted only so a later reader doesn't take it for a behaviour difference.

There is no reuse problem beyond these. The parser is new because the only existing peer, `_unconfinable_argv`, handles claude only. The path checks in `_codex_unconfined` reuse `_inside`, `_output_base` and `_git_writes` rather than writing their own.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] leaf produced no usable verdict (needs a human) — re-run the Check reviewer; this bundle has no advisory review and must not be accepted until one exists.
- [ ] **The patch gives the codex builder a new write grant on the shared object store, including `objects/info/alternates`.** `template/src/pdca_harness/leaves.py:5815` grants `_git_writes(links)`, which for a lane is `<common>/objects` (`_GIT_SHARED = ("objects",)`, `leaves.py:4871`). Before this patch a codex builder had only the bundle and its output directory. The object store is shared by the primary checkout and every lane, and it holds `objects/info/alternates`, which git reads for all of them. Nothing in `leaves.py` or `worktree.py` checks `alternates` once the builder stops (I grepped both: no match). The #1029 checks cover "where a repository is" and HEAD, not the object store. The brief asks for "the tree's git dirs", and claude (#1054) already gets the same grant, so this is a scope decision, not a code bug. Someone should confirm that a confined codex builder is meant to be able to plant `alternates` or forge objects that every lane and the driver's own git will read. If not, file a follow-up for both families.
- [ ] **Two comments still describe the old #230 grant for codex.** The `_builder_launch` docstring ends "any other family: in the tree it edits (#136, #1029), as before." (`template/src/pdca_harness/leaves.py:5730`). It has no bullet for the new `_codex_launch` branch: no bundle grant, temp roots off, a `TMPDIR`, and an argv screen. The `_do_build_launch` comment says "every other family with a grounding flag is granted it beside the bundle" (`leaves.py:6092-6093`), which is now false for codex. Both sit next to code this diff changed. The fix is a comment-only edit, for example "codex: in the tree it edits, granted its output dir and git writes, never the bundle (#1031, `_codex_launch`)".
- [ ] **The target is already child-1's folded result, so the brief's "main @ cb3131b" framing and almost every `leaves.py` citation are stale.** The target checkout already has #1029: `_SANDBOX_FAMILIES` (`leaves.py:3218`), `_unconfined_why` (`leaves.py:3363-3369`) and the "ran unconfined" line in `_after_builder` (`leaves.py:4055-4064`). So the brief's split into a `main` half and a post-child-1 half (`Measured where`, `Reproduction`) describes a state `main` no longer has. The cited lines no longer point at the code the brief names:
- [ ] **The base named under Falsifiability contradicts the dependency edges.** Falsifiability says the gate runs on "`$PDCA_VERIFY_BASE`: #1029 and #1030". But the Ordering note says #1030 was split into #1052/#1053/#1054 and the edge now points at #1054, and `Depends on: 1029, 1054` agrees. `dependency-state.json` shows 1029 COMPLETE and 1054 PLANNED. The verify base should be stated as #1029 + #1052 + #1053 + #1054 (the chain this child is ordered after), not #1030. Otherwise the red→green base is a bundle that no longer exists. Also, 1054 is only PLANNED: it rewrites the same launch block and very likely `_unconfined_why` / the unconfined line. The brief's definition of "the unconfined line" (child-1's text, matched on `ran unconfined` + `codex`) may not survive #1054. The brief should either pin that text as a contract #1054 must keep, or say that the matcher follows whatever #1054 ships.
- [ ] **The brief doesn't say which argv is screened, and profile-injected argv is an unscreened widening channel.** The brief screens "its argv" / "builder-argv". The codex launch argv, though, also gets profile fields that `[families.codex]` can override:
- [ ] **"In every spelling" isn't checkable against the brief's own list, and the list has likely gaps.**
- [ ] **The scope has at least three separable changes beyond "read codex confinement from argv":**
- [ ] **The bundle-revocation rests on an unverified vendor claim with no red cell.** The brief says that under `workspace-write`/`read-only`, "`<bundle>/brief.md` stays readable without the grant" and leaves this to a build-notes citation. Every gated test fakes the builder, so if that claim is wrong for some codex configuration (for example a config.toml restricting reads), every codex Do breaks with nothing red. The human should decide whether a doctor or live check is wanted, or whether accepting it as a documented assumption is enough.
- [ ] **The provenance can't be checked from the bundle.** There is no `notes.json` and no `sources/`, and the brief says #977's thread "has no comments". The human rulings it relies on (temp roots, the `-o`/`-p`/`--trust` holes, the `writable_roots` residual, the strict chain) are cited only by absolute paths in another checkout. I could not confirm that the problem statement matches the tracker record. The human should confirm at sign-off that these citations are accurate.
- [ ] C1 Spec — Decide whether quoted keys should trigger conservative warnings only — Codex 0.172.0 left its effective sandbox mode unset for a quoted key that the brief treats as affirmative evidence (`brief.md:31`, `docs/04-do.md:1082`).

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: iterated-to-Do
- Iteration delta (if iterating): Auto-iterate (round 2): rebuilding for the implementation-level findings — **Two comments still describe the old #230 grant for codex.** The `_builder_launch` docstring ends "any other family: in the tree it edits (#136, #1029), as before." (`template/src/pdca_harness/leaves.py:5730`). It has no bullet for the new `_codex_launch` branch: no bundle grant, temp roots off, a `TMPDIR`, and an argv screen. The `_do_build_launch` comment says "every other family with a grounding flag is granted it beside the bundle" (`leaves.py:6092-6093`), which is now false for codex. Both sit next to code this diff changed. The fix is a comment-only edit, for example "codex: in the tree it edits, granted its output dir and git writes, never the bundle (#1031, `_codex_launch`)".. Deferred, not addressed here: 8 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-09

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 7 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
