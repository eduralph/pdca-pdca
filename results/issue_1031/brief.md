- **Slug:** builder-sandbox-codex-argv-confinement
- **Defect / goal:** #230 gives the codex builder the bundle as an extra writable root, and nothing reads its confinement from its argv. So a codex builder can write its own bundle, and an off or widened sandbox launches silently.
  - **Measured where.** On `main` @ `0304352`, #1029 (PR #1039) is already merged. Line numbers are on that commit, **pre-#920**; see "Citation pin" below.
    - The launch block (`template/src/pdca_harness/leaves.py:4106-4129`, in `_do_build_command` `:4067`) grants every non-`cwd_discovery` family with a grounding flag the bundle `d` (`:4129`; the #230 comment is at `:4119-4127`), beside its output directory (`:4104`).
    - The only builder-confinement reading is #1029's `_unconfined_why` (`:3363-3369`). It returns `""` for any family in `_SANDBOX_FAMILIES` (`:3218`, which includes codex) whatever its argv says. So `_after_builder` (`:4055-4064`) never prints the "ran unconfined" line for codex.
    - The Check path's `_unconfinable_argv` (`:5495`) is claude-only and Check-only (`_check_leaf_confinement`, `:5565`). Its note at `:5437` takes codex "at their WORD, argv unread".
  - **Goal.** Read codex confinement from the argv it actually launches with, in each enumerated spelling below. Stop granting the codex builder its bundle, and keep it off shared temp roots.
  - **Supersedes** #230 for codex (`template/tests/test_do_confine.py:116`).
- **Success criterion:** In the gated suite, with a faked builder.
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
- **Repo + branch target:** eduralph/pdca-harness @ main (main only; no backport. #1029 is merged on `main`; the other prerequisites fold in through `$PDCA_VERIFY_BASE`)
- **Citation pin:** every `leaves.py` line in this brief is on `main` @ `0304352`, pre-#920. Do builds on the folded base (`main` + #920 + #1052 + #1053 + #1054). #920 and #1054 both rewrite this launch block, and #920 adds several hundred lines before it. Do locates each cited symbol by name and cites the line on the base it actually built on. The `families.py` lines are unchanged by those prerequisites, except where #1054 adds to the claude profile.
- **Provenance (thread):** this bundle has no `notes.json`, and #977's tracker thread has no comments. The human's ruling at #977's v5 sign-off (`/home/eddie/development/pdca-harness/pdca-pdca/results/issue_977/iteration-v5/SUMMARY.md:235`, 2026-12-03) reads, for this child: "codex child: argv-confinement reading, the reversal of #230 bundle writable root, temp roots off, TMPDIR. v5 holes: -p/--profile, -c profile=, and -o/--output-last-message; plus the unruled config-file writable_roots residual." The v5 Check findings are at `:115` (`-p wide`) and `:136` (`writable_roots`). The strict family chain is in `…/issue_977/split-proposal.md:57-71`. Re-checked at Plan on 2026-12-06.
- **Reproduction:** In `template/` on `main` @ `0304352`, monkeypatch `leaves._invoke_leaf_resilient` and advance a codex command-mode builder from PLANNED in a lane.
  - `extra_argv` grants the bundle as a writable root (the #230 half).
  - With `-s danger-full-access`, `--yolo` or `-p wide` in the builder argv, no "ran unconfined" line is printed, because `_unconfined_why` returns `""` for codex (the argv half).
- **Scope (one logical fix) / out of scope:**
  - **In scope:**
    - the codex reading over the composed argv, with the off-spellings and widenings;
    - reversing #230 for codex only (rewrite `test_do_confine.py:116`);
    - temp roots and `TMPDIR`, named in the human's ruling above ("temp roots off, TMPDIR");
    - the new `families.py` profile fields and their validation;
    - the docs 04 residual note;
    - the `pdca.toml.jinja` comments for the new keys.
  - **Reuse:** the codex parts of `/home/eddie/development/pdca-harness/pdca-pdca/results/issue_977/iteration-v5/patch.diff` (an absolute instance path, read-only reference, not in the target checkout): `families.own_sandbox_on`, `_values_split`, `_overrides_normalized`, `argv_dirs`, `argv_widening`, `widening`, `_spelling_list`. Fix the v5 holes (`-p`, `-c profile=`, `-o`), replace any last-value-wins rule with the order-independent rule above, and screen the composed argv, not `leaf.argv` alone.
  - **Out of scope:**
    - #1029's base work;
    - claude (#1054) and gemini (#1032), including gemini's bundle grant;
    - pinning `~/.codex/config.toml` `writable_roots`;
    - screening feature toggles;
    - validating pre-existing `FamilyProfile` keys;
    - `gates.py` (#909);
    - #920;
    - a new ADR.
- **External dependencies:** `codex-cli` (the instance `[[doctor.checks]]` row `id = "codex-cli"`, WARN). It is needed only for build-notes evidence: the codex version line, the codex exec help lines, the alias probe, and the three codex sandbox read/write commands above (all spelled out under Success criterion). Every gated test fakes the builder.
- **Test file:** `template/tests/test_builder_sandbox_codex.py` (new)
- **Difficulty:** medium
- **Falsifiability:** The gating C4 gate (`engine/scripts/run-verify.sh`) reverts only the production hunks and keeps the test. It runs on `$PDCA_VERIFY_BASE`, the folded result of the earlier waves: `main` (with #1029) + #920 + #1052 + #1053 + #1054. The test imports only modules on `main` and reaches new symbols through `getattr`. With the production change reverted, every codex cell is red with an AssertionError:
  - the bundle is granted;
  - no argv is read, so no off-spelling, alias, quoted-key, mixed-channel, no-signal or composed-argv cell prints a line;
  - the argv has no temp-root flags, `TMPDIR` is unset, and so `<out>/tmp` is never created;
  - a malformed new-key override is not rejected.

  The gemini-keeps-its-grant cell is green both before and after. It is a guard against over-reach, not a red cell.
- **Citations expected:** Do must cite `path:line` on the base it built on for every change (see "Citation pin"). Peers, on `0304352`:
  - the #230 grant (`leaves.py:4129`, its comment `:4119-4127`, in the launch block `:4106-4129`);
  - `_unconfined_why` (`:3363`) and `_after_builder` (`:4055`), which the new reading feeds;
  - `_mapped_argv` (`:178`) and `_invoke`'s composition (`:757-761`, `:800-803`), which the screen mirrors;
  - the codex profile (`families.py:110-122`);
  - `families.resolve` (`families.py:138-163`), where the new validation goes;
  - `_unconfinable_argv` (`leaves.py:5495`), as the parsing peer;
  - `_bring_in` / `_drop_output_dir` (`:3059`, `:2693`) and the `finally:` at `:4192-4196`, for the `TMPDIR` lifecycle.
- **Depends on:** 1029, 1054
- **Conflicts with:** 1032
- **Ordering note:** Wave 3 of the #977 split (child-1 = #1029 base, child-2 = #1030 claude, child-3 = this, child-4 = #1032 gemini).
  - #1029 is merged on `main` (`0304352`). The edge is kept for the record.
  - #1030 was split on 2026-12-06 into #1052 (gate-input integrity), #1053 (doctor platform gate) and #1054 (claude confinement). The edge to #1030 now points at #1054, the claude child, which itself depends on #920, #1052 and #1053. So this child is ordered after all four, and its verify base holds all of them (human ruling, #1030 re-plan).
  - It is ordered after #1054 because both rewrite the same builder launch block (`_do_build_command`) and `families.py`. Built on one base, they would collide at the fold. That is the human-confirmed strict chain (`split-proposal.md:57-71`), not a functional need for claude's seed.
  - It also depends on #1054 keeping the unconfined-line contract (`ran unconfined` + family name). #1054's brief states it.
  - #1054 is not in `Conflicts with`, because `Depends on` already puts it in an earlier wave. This child conflicts with #1032 for the same launch-block reason.

Plan-review response (1st pass): (1) provenance now points at the parent bundle's record; (2) the root cause is restated as measured on child-1's folded result, and the repro is split into its `main` half and its post-child-1 half; (3) the Reuse path is now absolute; (4) temp roots stay, because they are part of the human's v5 §9 ruling for this child, and their interaction with #976's output-dir lifecycle is now defined (`<out>/tmp`, not owned, removed before copy-in), with a cell; (5) the trust and `-o` flags stay, because they are the human-named v5 holes and one table-driven parser covers them, but each remains its own cell; (6) the version item is now checkable (pasted `--version` / `--help`, plus a `codex-cli` doctor row), and the `--full-auto` clause is dropped (not in the target); (7) the confined rule is now order-independent across `-s` / `--sandbox[=]` / `-c sandbox_mode=`, with mixed-channel and no-signal cells; (8) the ordering is explained and the redundant `Conflicts with: 1030` is dropped; (9) the validation is defined as new, with its message shape, and the false citation of existing validation is removed. The bundle grant is now explicitly codex-only, so that gemini keeps its read path.

Plan-review response (2nd pass): (1) `main` @ `0304352` already holds #1029, so the defect is measured there, and every `leaves.py` citation is re-pinned to it, pre-#920, with symbol-based re-citing on the folded base; (2) the verify base is now `main` + #920 + #1052 + #1053 + #1054, not #1030. The unconfined line is a contract that #1054's brief now states; (3) the screen now runs over the composed argv (`_mapped_argv`, `stream_argv`, `extra_argv`, the new fields, any `[families.codex]` override), with override-injected red cells. `network_argv` is shown not to reach the builder; (4) "every spelling" is narrowed to the enumerated table plus a recorded alias probe. `--yolo` (a hidden alias, confirmed accepted at Plan), quoted TOML keys, the inline-table form, `exclude_*=false`, and the 0.172.0 flags `--remote` and `--worktree` are added, one cell each; (5) temp roots stay (quoted ruling "temp roots off, TMPDIR"), the validation stays (a string override splits into characters today), and the removal is placed in the `finally:`, with failure and raise cells; (6) the bundle-revocation claim was checked live at Plan with `codex sandbox` (read OK, bundle write refused), and Do re-runs it into build-notes; (7) the ruling is now quoted verbatim, with its location.

## Iteration 1 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 1): rebuilding for the implementation-level findings — C5 Causal adequacy — Count only actual sandbox-mode keys as confinement evidence — the screen accepted a case-mismatched key that Codex ignores, so it can miss the intended warning when no recognized mode is present (`template/src/pdca_harness/families.py:344`).; T3 Runtime — Clear the host-dependent runtime failures before treating the full matrix as green — both frozen suites hit a Claude publisher PATH mismatch that passed here before and after the patch, while both local suite legs rejected this host’s installed bwrap copy, which also failed on the pre-fix tree (`gate-logs/T3-suite.log:2106`, `gate-logs/T3-suite.log:5913`, `template/tests/test_leaf_sandbox_install.py:1299`).; T5 Judgment — Screen the arguments actually spawned for accepted interactive Codex configurations — the driver emitted no warning when a stream-only mode appeared in the screen but not the subprocess argv (`template/src/pdca_harness/leaves.py:5831`, `template/src/pdca_harness/leaves.py:815`).; **The key comparison ignores case, so the check can pass when codex is not confined.** See `families.py` `codex_argv_unconfined` (`folded = key.casefold()`, then `folded == "sandbox_mode"` / `folded in temp`). Codex reads TOML config keys with case. So `-c SANDBOX_MODE=workspace-write` is an unknown key that codex ignores, but the screen counts it as a confining sandbox-mode signal. With no real `-s` / `sandbox_mode`, codex then runs under whatever `~/.codex/config.toml` says, and no "ran unconfined" line is printed. `-c SANDBOX_WORKSPACE_WRITE.EXCLUDE_SLASH_TMP=true` passes the temp-root test in the same way. The rubric says a guard fails closed. The fix: compare `sandbox_mode` and the two temp keys exactly, and keep `casefold()` only for the "sandbox"/"permission" substring check, where matching more keys only makes the result stricter. Add a test cell with `["codex", "exec", "-c", "SANDBOX_MODE=workspace-write"]` that expects one unconfined line.; **One setting is stated twice and could drift.** `leaves.py:5774-5776` adds `_BUILDER_STREAM = True` so the screen knows the builder asks for the stream. But the real call at `leaves.py` `_do_build_launch` still passes a literal `stream_json=True` (the `_invoke_leaf_resilient(..., stream_json=True, ...)` call, about `:6215`). If someone changes one and not the other, the screen reads a different argv from the one that is spawned, and that is the exact gap the "composed argv" criterion closes. Pass `stream_json=_BUILDER_STREAM` at the call site, so there is one source of truth.. Deferred, not addressed here: 8 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Failing gate: T3 runtime: render/update-compat + offline driver suites (advisory) — root suite FAILED (rc 1), driver suite FAILED (rc 1)
- Full previous attempt preserved in `iteration-v1/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 2 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 2): rebuilding for the implementation-level findings — **Two comments still describe the old #230 grant for codex.** The `_builder_launch` docstring ends "any other family: in the tree it edits (#136, #1029), as before." (`template/src/pdca_harness/leaves.py:5730`). It has no bullet for the new `_codex_launch` branch: no bundle grant, temp roots off, a `TMPDIR`, and an argv screen. The `_do_build_launch` comment says "every other family with a grounding flag is granted it beside the bundle" (`leaves.py:6092-6093`), which is now false for codex. Both sit next to code this diff changed. The fix is a comment-only edit, for example "codex: in the tree it edits, granted its output dir and git writes, never the bundle (#1031, `_codex_launch`)".. Deferred, not addressed here: 8 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Failing gate: T3 runtime: render/update-compat + offline driver suites (advisory) — root suite FAILED (rc 1), driver suite FAILED (rc 1)
- Full previous attempt preserved in `iteration-v2/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 3 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 3): rebuilding for the implementation-level findings — T3 Runtime — Confirm a clean full-suite run on a working host — both frozen suites failed on the Claude publisher’s PATH comparison, which passed locally on both trees. Both local suites instead rejected the installed bwrap copy, also reproduced on the pre-fix code. Local release-update coverage skipped on the tagless review copy (`gate-logs/T3-suite.log:2117`, `gate-logs/T3-suite.log:5925`, `template/tests/test_leaf_sandbox_install.py:1299`, `tests/test_update_compat.py:245`).; T5 Judgment — Do not start a retry with stale scratch — an injected cleanup permission error left `left` visible to attempt 2 even though a fresh directory is promised. Require a verified empty directory or refuse the retry (`template/src/pdca_harness/leaves.py:5836`, `template/src/pdca_harness/leaves.py:6230`, `template/tests/test_builder_sandbox_codex.py:488`, `docs/04-do.md:1070`).. Deferred, not addressed here: 9 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Failing gate: T3 runtime: render/update-compat + offline driver suites (advisory) — root suite FAILED (rc 1), driver suite FAILED (rc 1)
- Full previous attempt preserved in `iteration-v3/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).
