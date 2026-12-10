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

Review #1031, which removes the Codex Do builder’s writable bundle grant, isolates its temporary files, and warns when its launch arguments do not show confinement.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Decide whether quoted keys should trigger conservative warnings only — Codex 0.172.0 left its effective sandbox mode unset for a quoted key that the brief treats as affirmative evidence (`brief.md:31`, `docs/04-do.md:1082`). |
| C2 Reproduction (red pre-fix) | PASS | With the patch stashed and its tests retained, 66 assertions failed on the pre-fix tree, including the unwanted bundle grant and missing warning (`template/tests/test_builder_sandbox_codex.py:188`, `gate-logs/C4-verify.log:817`). |
| C3 Change | PASS | The grant reversal stays on the Codex Do path, and the Gemini control retains its existing access (`template/src/pdca_harness/leaves.py:5761`, `template/tests/test_builder_sandbox_codex.py:202`). |
| C4 Verification (red→green) | PASS | Both regression modules independently went red with the fix stashed and passed all 17 tests after restoration, matching the frozen gate’s fake-builder evidence (`gate-logs/C4-verify.log:10`, `gate-logs/C4-verify.log:944`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Count only actual sandbox-mode keys as confinement evidence — the screen accepted a case-mismatched key that Codex ignores, so it can miss the intended warning when no recognized mode is present (`template/src/pdca_harness/families.py:344`). |
| T1 Structure | PASS | Launch assessment is deterministic and advisory, the temporary-directory cleanup precedes copy-in, and no new capability probe masks the root cause (`template/src/pdca_harness/leaves.py:5792`, `template/src/pdca_harness/leaves.py:6233`). |
| T2 Shape | PASS | Independent lint, site render, link audit, and host checker runs passed, and the new profile key appears in the shipped template (`template/pdca.toml.jinja:771`, `gate-logs/host-ci-docs.log:10`). |
| T3 Runtime | NEEDS-HUMAN | Clear the host-dependent runtime failures before treating the full matrix as green — both frozen suites hit a Claude publisher PATH mismatch that passed here before and after the patch, while both local suite legs rejected this host’s installed bwrap copy, which also failed on the pre-fix tree (`gate-logs/T3-suite.log:2106`, `gate-logs/T3-suite.log:5913`, `template/tests/test_leaf_sandbox_install.py:1299`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check and the substantive audit runs at publish by design (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Screen the arguments actually spawned for accepted interactive Codex configurations — the driver emitted no warning when a stream-only mode appeared in the screen but not the subprocess argv (`template/src/pdca_harness/leaves.py:5831`, `template/src/pdca_harness/leaves.py:815`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether argv-only evidence and the documented user-config residual meet the threat model — the real CLI was present, but its sandbox could not start here, so bundle write denial and retained edit access still rest on fake-builder tests for this round (`brief.md:107`, `docs/04-do.md:1102`). |

**Independent checks**

- The target matched the patch, and I restored it after the stash test. The production-path scanner confirmed that the added test imports production, and the test drives `driver.advance` while replacing only the builder invocation (`template/tests/test_builder_sandbox_codex.py:161`, `gate-logs/C5-prod-path.log:10`).
- Codex 0.172.0 help and alias probes accepted `--yolo` and rejected `--full-auto`. The real CLI’s local `config/read` returned `workspace-write` for the canonical key and the whitespace variant, but no sandbox mode for either a quoted key or an uppercase key. Strict startup validation rejected both spellings. This was configuration inspection only, with no model or sandboxed command started. Help also lists `--approve-for-me` as a separate automatic approval route using workspace-write. Decide whether that route belongs in the policy table rather than assuming it bypasses confinement.
- In the interactive probe, one Do called the builder and emitted zero warnings. Capturing the argv at `_invoke` showed that the stream-only mode did not reach the subprocess. The shipped template comment also still tells readers the builder writes artifacts in the bundle, contrary to its new grants (`template/pdca.toml.jinja:527`).
- The local 3,737-case offline suite and the Copier-rendered slice each had the single bwrap trust failure. The one-commit reviewer snapshot has no release tags, so the local update cases skipped. The five frozen update-compat cases passed (`gate-logs/T3-suite.log:67`).
- Prior art was checked using main-branch history for all seven affected paths and changed-file lists from related closed PRs. The bundle grant in #230 is the deliberate reversal, #997 already stages output, and #1039 and #1065 establish the base and Claude policies. The closed, unmerged #1088 is a release backport of #1039, not an earlier disposition of this Codex fix. No matching closed replacement surfaced. [#230](https://github.com/eduralph/pdca-harness/pull/230), [#997](https://github.com/eduralph/pdca-harness/pull/997), [#1039](https://github.com/eduralph/pdca-harness/pull/1039), [#1065](https://github.com/eduralph/pdca-harness/pull/1065), [#1088](https://github.com/eduralph/pdca-harness/pull/1088).
- For live sign-off, the three brief probes all exited before the command because the app-server socket directory was unusable. A separate bwrap check also could not create a user namespace. On a host where the nested sandbox starts, run these from a disposable directory under the host’s shared temp root with Codex 0.172.0. The sample read and edit-tree write should succeed. The write next to the sample brief should be denied by the filesystem sandbox, not by a sandbox-startup error.

```bash
review_probe=$(mktemp -d "$PWD/codex-check.XXXXXX")
mkdir "$review_probe/edit" "$review_probe/bundle"
printf 'sample brief\n' > "$review_probe/bundle/brief.md"
(
  cd "$review_probe/edit"
  sandbox=(codex sandbox -c 'sandbox_mode="workspace-write"'
    -c sandbox_workspace_write.exclude_slash_tmp=true
    -c sandbox_workspace_write.exclude_tmpdir_env_var=true)
  "${sandbox[@]}" /usr/bin/cat "$review_probe/bundle/brief.md"
  "${sandbox[@]}" /usr/bin/touch "$review_probe/bundle/marker"
  "${sandbox[@]}" /usr/bin/touch "$review_probe/edit/marker"
)
```

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Check advisory — code review (issue #1031, codex builder argv confinement)

Two things to look at: correctness bugs the patch adds, and places to reuse or simplify code. Line numbers are on the patched target at `$PDCA_TARGET`: `leaves.py` / `families.py` under `template/src/pdca_harness/`. I found nothing that blocks. The fail-closed direction holds for every row in the brief's table. Findings:

- NEEDS-HUMAN [impl] — **The key comparison ignores case, so the check can pass when codex is not confined.** See `families.py` `codex_argv_unconfined` (`folded = key.casefold()`, then `folded == "sandbox_mode"` / `folded in temp`). Codex reads TOML config keys with case. So `-c SANDBOX_MODE=workspace-write` is an unknown key that codex ignores, but the screen counts it as a confining sandbox-mode signal. With no real `-s` / `sandbox_mode`, codex then runs under whatever `~/.codex/config.toml` says, and no "ran unconfined" line is printed. `-c SANDBOX_WORKSPACE_WRITE.EXCLUDE_SLASH_TMP=true` passes the temp-root test in the same way. The rubric says a guard fails closed. The fix: compare `sandbox_mode` and the two temp keys exactly, and keep `casefold()` only for the "sandbox"/"permission" substring check, where matching more keys only makes the result stricter. Add a test cell with `["codex", "exec", "-c", "SANDBOX_MODE=workspace-write"]` that expects one unconfined line.

- NEEDS-HUMAN [impl] — **One setting is stated twice and could drift.** `leaves.py:5774-5776` adds `_BUILDER_STREAM = True` so the screen knows the builder asks for the stream. But the real call at `leaves.py` `_do_build_launch` still passes a literal `stream_json=True` (the `_invoke_leaf_resilient(..., stream_json=True, ...)` call, about `:6215`). If someone changes one and not the other, the screen reads a different argv from the one that is spawned, and that is the exact gap the "composed argv" criterion closes. Pass `stream_json=_BUILDER_STREAM` at the call site, so there is one source of truth.

- **Note — `_codex_unconfined` rebuilds the role argv its own way** (`leaves.py` `_codex_unconfined`, `role = _role_injection(...)[0] if profile.role_injection == "flag" else []`). For an `inline` profile, `_role_injection` already returns `[]` argv. The guard only avoids running it a second time, which would read the role file twice and print its divergence warning twice. That is fine, but it is a second copy of `_invoke`'s composition, beside `_spawn_head` / `_stream_on`, which the patch otherwise shares well. A short comment there saying why it differs would keep a later edit from breaking the match. Not a defect.

- **Note — directory grants are screened on a split argv** (`leaves.py` `_codex_unconfined`: `codex_dirs([*head, *tail, *stream])`, without `granted`). The mode/off screen reads the full composed argv. The dir screen reads one without the driver's own grants, so a trailing valued option in `head` with no value pairs with a different next word in each reading. This only touches malformed argvs that codex itself would reject. No change needed.

- **Note — a config-key route the table may not cover.** `--trust` is screened as an option. Its `-c` form (a `projects.<path>.trust_level` override) has no "sandbox"/"permission" substring, so the `-c` screen does not see it. The brief sends any uncovered channel to build-notes as a NEEDS-HUMAN item, not to code. Check that build-notes records it, or that the help/probe paste shows it is not a channel on 0.172.0. I could not check this, because build-notes is held back from this lens.

- **TMPDIR lifecycle looks correct.** `tmp.mkdir()` (`leaves.py` `_codex_launch`) cannot collide: `_new_output_dir` makes a fresh `mkdtemp` (`leaves.py:2914-2932`). If a pre-launch step fails, `_drop_output_dir(cfg, out)` drops the whole directory, `tmp` included. `_drop_builder_tmp` runs in the `finally:` before `_after_builder`, unlinks a symlinked `tmp` without following it, and `shutil.rmtree` does not follow links inside it. The success, failure and raise test cells match the brief. The `_git_denies` → `_git_writes` refactor (`leaves.py` `_git_writes`) returns the same values as the code it replaces (lane: `[lane, *shared]`; no lane: `[common]`).

- **The T3 failure is outside this diff.** T3 is not a gating check. Its one failing test, `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets` (family `claude`, a `PATH` mismatch), concerns the publisher's environment. That surface is not in this diff. It also fails inside the root suite's `test_render_then_slice`, which runs the rendered driver suite. The C4 check (the gating "red without the fix, green with it" check) passes. I am not raising the T3 failure as a finding of this patch.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — Decide whether quoted keys should trigger conservative warnings only — Codex 0.172.0 left its effective sandbox mode unset for a quoted key that the brief treats as affirmative evidence (`brief.md:31`, `docs/04-do.md:1082`).
- [ ] C5 Causal adequacy — Count only actual sandbox-mode keys as confinement evidence — the screen accepted a case-mismatched key that Codex ignores, so it can miss the intended warning when no recognized mode is present (`template/src/pdca_harness/families.py:344`).
- [ ] T3 Runtime — Clear the host-dependent runtime failures before treating the full matrix as green — both frozen suites hit a Claude publisher PATH mismatch that passed here before and after the patch, while both local suite legs rejected this host’s installed bwrap copy, which also failed on the pre-fix tree (`gate-logs/T3-suite.log:2106`, `gate-logs/T3-suite.log:5913`, `template/tests/test_leaf_sandbox_install.py:1299`).
- [ ] T5 Judgment — Screen the arguments actually spawned for accepted interactive Codex configurations — the driver emitted no warning when a stream-only mode appeared in the screen but not the subprocess argv (`template/src/pdca_harness/leaves.py:5831`, `template/src/pdca_harness/leaves.py:815`).
- [ ] Validation — fitness-to-purpose — Decide whether argv-only evidence and the documented user-config residual meet the threat model — the real CLI was present, but its sandbox could not start here, so bundle write denial and retained edit access still rest on fake-builder tests for this round (`brief.md:107`, `docs/04-do.md:1102`).
- [ ] **The key comparison ignores case, so the check can pass when codex is not confined.** See `families.py` `codex_argv_unconfined` (`folded = key.casefold()`, then `folded == "sandbox_mode"` / `folded in temp`). Codex reads TOML config keys with case. So `-c SANDBOX_MODE=workspace-write` is an unknown key that codex ignores, but the screen counts it as a confining sandbox-mode signal. With no real `-s` / `sandbox_mode`, codex then runs under whatever `~/.codex/config.toml` says, and no "ran unconfined" line is printed. `-c SANDBOX_WORKSPACE_WRITE.EXCLUDE_SLASH_TMP=true` passes the temp-root test in the same way. The rubric says a guard fails closed. The fix: compare `sandbox_mode` and the two temp keys exactly, and keep `casefold()` only for the "sandbox"/"permission" substring check, where matching more keys only makes the result stricter. Add a test cell with `["codex", "exec", "-c", "SANDBOX_MODE=workspace-write"]` that expects one unconfined line.
- [ ] **One setting is stated twice and could drift.** `leaves.py:5774-5776` adds `_BUILDER_STREAM = True` so the screen knows the builder asks for the stream. But the real call at `leaves.py` `_do_build_launch` still passes a literal `stream_json=True` (the `_invoke_leaf_resilient(..., stream_json=True, ...)` call, about `:6215`). If someone changes one and not the other, the screen reads a different argv from the one that is spawned, and that is the exact gap the "composed argv" criterion closes. Pass `stream_json=_BUILDER_STREAM` at the call site, so there is one source of truth.
- [ ] **The target is already child-1's folded result, so the brief's "main @ cb3131b" framing and almost every `leaves.py` citation are stale.** The target checkout already has #1029: `_SANDBOX_FAMILIES` (`leaves.py:3218`), `_unconfined_why` (`leaves.py:3363-3369`) and the "ran unconfined" line in `_after_builder` (`leaves.py:4055-4064`). So the brief's split into a `main` half and a post-child-1 half (`Measured where`, `Reproduction`) describes a state `main` no longer has. The cited lines no longer point at the code the brief names:
- [ ] **The base named under Falsifiability contradicts the dependency edges.** Falsifiability says the gate runs on "`$PDCA_VERIFY_BASE`: #1029 and #1030". But the Ordering note says #1030 was split into #1052/#1053/#1054 and the edge now points at #1054, and `Depends on: 1029, 1054` agrees. `dependency-state.json` shows 1029 COMPLETE and 1054 PLANNED. The verify base should be stated as #1029 + #1052 + #1053 + #1054 (the chain this child is ordered after), not #1030. Otherwise the red→green base is a bundle that no longer exists. Also, 1054 is only PLANNED: it rewrites the same launch block and very likely `_unconfined_why` / the unconfined line. The brief's definition of "the unconfined line" (child-1's text, matched on `ran unconfined` + `codex`) may not survive #1054. The brief should either pin that text as a contract #1054 must keep, or say that the matcher follows whatever #1054 ships.
- [ ] **The brief doesn't say which argv is screened, and profile-injected argv is an unscreened widening channel.** The brief screens "its argv" / "builder-argv". The codex launch argv, though, also gets profile fields that `[families.codex]` can override:
- [ ] **"In every spelling" isn't checkable against the brief's own list, and the list has likely gaps.**
- [ ] **The scope has at least three separable changes beyond "read codex confinement from argv":**
- [ ] **The bundle-revocation rests on an unverified vendor claim with no red cell.** The brief says that under `workspace-write`/`read-only`, "`<bundle>/brief.md` stays readable without the grant" and leaves this to a build-notes citation. Every gated test fakes the builder, so if that claim is wrong for some codex configuration (for example a config.toml restricting reads), every codex Do breaks with nothing red. The human should decide whether a doctor or live check is wanted, or whether accepting it as a documented assumption is enough.
- [ ] **The provenance can't be checked from the bundle.** There is no `notes.json` and no `sources/`, and the brief says #977's thread "has no comments". The human rulings it relies on (temp roots, the `-o`/`-p`/`--trust` holes, the `writable_roots` residual, the strict chain) are cited only by absolute paths in another checkout. I could not confirm that the problem statement matches the tracker record. The human should confirm at sign-off that these citations are accurate.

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
- Iteration delta (if iterating): Auto-iterate (round 1): rebuilding for the implementation-level findings — C5 Causal adequacy — Count only actual sandbox-mode keys as confinement evidence — the screen accepted a case-mismatched key that Codex ignores, so it can miss the intended warning when no recognized mode is present (`template/src/pdca_harness/families.py:344`).; T3 Runtime — Clear the host-dependent runtime failures before treating the full matrix as green — both frozen suites hit a Claude publisher PATH mismatch that passed here before and after the patch, while both local suite legs rejected this host’s installed bwrap copy, which also failed on the pre-fix tree (`gate-logs/T3-suite.log:2106`, `gate-logs/T3-suite.log:5913`, `template/tests/test_leaf_sandbox_install.py:1299`).; T5 Judgment — Screen the arguments actually spawned for accepted interactive Codex configurations — the driver emitted no warning when a stream-only mode appeared in the screen but not the subprocess argv (`template/src/pdca_harness/leaves.py:5831`, `template/src/pdca_harness/leaves.py:815`).; **The key comparison ignores case, so the check can pass when codex is not confined.** See `families.py` `codex_argv_unconfined` (`folded = key.casefold()`, then `folded == "sandbox_mode"` / `folded in temp`). Codex reads TOML config keys with case. So `-c SANDBOX_MODE=workspace-write` is an unknown key that codex ignores, but the screen counts it as a confining sandbox-mode signal. With no real `-s` / `sandbox_mode`, codex then runs under whatever `~/.codex/config.toml` says, and no "ran unconfined" line is printed. `-c SANDBOX_WORKSPACE_WRITE.EXCLUDE_SLASH_TMP=true` passes the temp-root test in the same way. The rubric says a guard fails closed. The fix: compare `sandbox_mode` and the two temp keys exactly, and keep `casefold()` only for the "sandbox"/"permission" substring check, where matching more keys only makes the result stricter. Add a test cell with `["codex", "exec", "-c", "SANDBOX_MODE=workspace-write"]` that expects one unconfined line.; **One setting is stated twice and could drift.** `leaves.py:5774-5776` adds `_BUILDER_STREAM = True` so the screen knows the builder asks for the stream. But the real call at `leaves.py` `_do_build_launch` still passes a literal `stream_json=True` (the `_invoke_leaf_resilient(..., stream_json=True, ...)` call, about `:6215`). If someone changes one and not the other, the screen reads a different argv from the one that is spawned, and that is the exact gap the "composed argv" criterion closes. Pass `stream_json=_BUILDER_STREAM` at the call site, so there is one source of truth.. Deferred, not addressed here: 8 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-09

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 7 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
