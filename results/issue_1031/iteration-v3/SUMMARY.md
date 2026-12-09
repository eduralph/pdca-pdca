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

Review of #1031, which removes the Codex Do builder’s default bundle write grant, screens the arguments it actually launches with, and isolates its temporary files.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm that only CLI-recognized keys should count as positive confinement evidence — the brief equates quoted and bare keys, but Codex 0.172.0 strict startup validation accepted the bare key and rejected the quoted key as unknown (`brief.md:31`, `template/src/pdca_harness/families.py:375`). |
| C2 Reproduction (red pre-fix) | PASS | With production stashed and all three test files retained, 84 assertions failed without import errors, including the unexpected bundle grant and missing warning (`template/tests/test_builder_sandbox_codex.py:205`, `template/tests/test_builder_sandbox_codex.py:272`, `gate-logs/C4-verify.log:1184`). |
| C3 Change | PASS | The change stays focused on Codex Do confinement, preserves Gemini’s bundle access, and documents the new override in the shipped template (`template/src/pdca_harness/leaves.py:5786`, `template/tests/test_builder_sandbox_codex.py:216`, `template/pdca.toml.jinja:772`). |
| C4 Verification (red→green) | PASS | Restoring production made all 70 focused tests pass after 84 pre-fix assertion failures, corroborating the frozen gate for driver behavior with stand-ins (`gate-logs/C4-verify.log:10`, `gate-logs/C4-verify.log:1220`). |
| C5 Causal adequacy | PASS | Revoking the grant removes the original access path, and sharing argv construction removes the source of screen/spawn drift. The new tests import production and check both headless and interactive subprocess argv (`template/src/pdca_harness/leaves.py:5821`, `template/src/pdca_harness/leaves.py:817`, `template/tests/test_builder_sandbox_codex.py:429`, `gate-logs/C5-prod-path.log:10`). |
| T1 Structure | PASS | The regressions use real Git commits and lanes, are discovered by the rendered-instance CI suite, and retain the Gemini control that passes on both legs (`template/tests/test_builder_sandbox_codex.py:138`, `tests/test_render_and_run.py:81`, `template/tests/test_builder_sandbox_codex.py:216`). |
| T2 Shape | PASS | Docs lint, the 76-page render and internal-link audit, all six checker tests, and both base-commit checkers passed locally, consistent with the frozen docs gates (`.github/workflows/docs-check.yml:34`, `gate-logs/T2-docs.log:15`, `gate-logs/host-ci-docs.log:14`). |
| T3 Runtime | NEEDS-HUMAN | Confirm a clean full-suite run on a working host — both frozen suites failed on the Claude publisher’s PATH comparison, which passed locally on both trees. Both local suites instead rejected the installed bwrap copy, also reproduced on the pre-fix code. Local release-update coverage skipped on the tagless review copy (`gate-logs/T3-suite.log:2117`, `gate-logs/T3-suite.log:5925`, `template/tests/test_leaf_sandbox_install.py:1299`, `tests/test_update_compat.py:245`). |
| T4 Contribution | N/A | The contribution artifacts are absent by design at Check. The substantive T4 audit is required at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Do not start a retry with stale scratch — an injected cleanup permission error left `left` visible to attempt 2 even though a fresh directory is promised. Require a verified empty directory or refuse the retry (`template/src/pdca_harness/leaves.py:5836`, `template/src/pdca_harness/leaves.py:6230`, `template/tests/test_builder_sandbox_codex.py:488`, `docs/04-do.md:1070`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm real CLI write isolation and decide whether the unpinned user-config residual is acceptable — Codex 0.172.0 was present, but its bubblewrap setup failed before any probe command ran, so the file-access evidence for this round is from stand-ins (`brief.md:107`, `docs/04-do.md:1061`, `docs/04-do.md:1112`). |

Prior art checked by affected file path against `main` and by matching closed PR file lists. The history confirms the original #230 grant and separate lane and Claude work. The overlapping closed-unmerged #1088 targeted `release/0.59`, and the brief records the rejected #977 v5 approach. The checked candidates did not show an earlier equivalent Codex change on `main`. [Original grant](https://github.com/eduralph/pdca-harness/pull/230), [lane isolation](https://github.com/eduralph/pdca-harness/pull/1039), [Claude work](https://github.com/eduralph/pdca-harness/pull/1065), [closed backport](https://github.com/eduralph/pdca-harness/pull/1088).

The local CLI help accepted `--yolo` and rejected `--full-auto`. Strict startup validation also rejected the upper-case sandbox-mode key. The live read/write probe stopped at the app-server socket-directory check. On a working host with Codex 0.172.0 and a clean profile, run the following against throwaway paths. Expect the brief read and cwd write to succeed and both outside writes to be denied.

```sh
probe=$(mktemp -d /tmp/pdca-codex-review.XXXXXX)
mkdir "$probe/edit" "$probe/bundle" "$probe/shared"
printf '%s\n' 'review fixture' > "$probe/bundle/brief.md"
TMPDIR="$probe/shared" codex sandbox -C "$probe/edit" \
  -c 'sandbox_mode="workspace-write"' \
  -c sandbox_workspace_write.exclude_slash_tmp=true \
  -c sandbox_workspace_write.exclude_tmpdir_env_var=true \
  -- sh -c '
    cat "$1/bundle/brief.md" || exit 1
    touch "$1/edit/cwd-write" || exit 1
    if touch "$1/bundle/bundle-write"; then exit 1; fi
    if touch "$1/shared/shared-write"; then exit 1; fi
  ' sh "$probe"
```

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue #1031 (codex builder: argv confinement)

Lenses: correctness bugs the patch introduces, and reuse/simplification. All citations are on the patched target at `$PDCA_TARGET`.

## Findings

- NEEDS-HUMAN [human] — **`--approve-for-me` is a widening channel that no row of the table covers.** `codex exec --help` on this host (codex-cli 0.172.0) lists `--approve-for-me`: "Route approval requests through automatic review using the workspace-write sandbox". An escalation request (a command run outside the sandbox) then gets approved without a human. Neither `_CODEX_OFF` (`template/src/pdca_harness/families.py:212`) nor the `-c` key screen reads it: the key screen catches only keys containing `sandbox`/`permission`, so `-c approval_policy=…` is not read either. So `codex exec -s workspace-write --approve-for-me` reads as confined. The brief's rule for a channel the help shows that no row covers is "recorded in build-notes as a NEEDS-HUMAN item and gets no code". build-notes is withheld from me, so I can't tell whether it was recorded. The human should decide whether to add a row now or log it as a residual in `docs/04-do.md`.
- **Reuse (P3, cleanup only):** in `_codex_unconfined`, the `fixed` list at `template/src/pdca_harness/leaves.py:5860` restates the instance root, bundle root and bundle triple that `_fenced` already returns (`template/src/pdca_harness/leaves.py:4029`). `_fenced` also returns the output base, which `_codex_unconfined` handles separately through `_output_base`. Taking the first three entries of `_fenced(d, cfg)` would leave one list of fenced paths, so the two can't drift apart. Not a defect.

## Checked and found sound (no finding)

- **The `_invoke` refactor keeps the spawned argv the same.** `_spawn_argv` and `_stream_on` (`leaves.py:205-235`) keep the old order: cap, then argv, role, mapping, extra and stream. An interactive spawn now carries the seed separator inside `argv` instead of adding it next to the seed. `_exec_watched` (`leaves.py:926`) inserts only at `at = len(cap)`, so the words reach the child in the same order. `_role_argv` matches the old `flag` branch.
- **The `_git_denies` → `_git_writes` extraction changes nothing.** It returns the same lists for both the lane and no-lane cases. The codex grant at `leaves.py:5821` matches the brief ("the tree's git dirs"). `_GIT_SHARED` is just `objects` (`leaves.py:4871`).
- **TMPDIR lifecycle.**
  - It is made at `leaves.py:5825` inside the pre-launch `try`, whose `except BaseException` drops the output directory.
  - It is removed in the builder `finally:` before `_after_builder`.
  - On a retry it is made again at `leaves.py:6232`. If a leftover non-directory can't be removed, `mkdir(exist_ok=True)` raises inside `prompt_for`. `_invoke_leaf_resilient` (`leaves.py:1141`) then records a failed leaf rather than a retry on a stale TMPDIR, so it fails closed.
  - Tests cover success, failure, raise and four retry residues.
- **The parser fails closed on the edge cases I tried:** a valued option with no value (`-s` at the end gives mode `""`, read as unconfined), `--` followed by words, quoted or case-changed keys (they count against confinement, never for it), and a temp-root key set to anything but a raw `true`. The variadic `-i/--image` can't hide an option: a word after it that starts with `-` is still parsed as an option.
- **Validation:** `resolve` (`families.py:213-218`) checks only the new key and gives the message shape the brief asks for. Existing keys still pass through.
- **The T3 runtime failures don't come from this diff.**
  - `test_render_then_slice` hit a live `overloaded_error 529` (`gate-logs/T3-suite.log:83-93`).
  - `PublisherLeafEnvironment` failed on a `PATH` mismatch for the claude publisher (`gate-logs/T3-suite.log:2106`, `:5914`). The patch doesn't touch leaf env or PATH handling, and earlier rounds recorded this failure as host-dependent.

Apart from the one NEEDS-HUMAN scope item above, the diff is clean on both lenses.
<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — Confirm that only CLI-recognized keys should count as positive confinement evidence — the brief equates quoted and bare keys, but Codex 0.172.0 strict startup validation accepted the bare key and rejected the quoted key as unknown (`brief.md:31`, `template/src/pdca_harness/families.py:375`).
- [ ] T3 Runtime — Confirm a clean full-suite run on a working host — both frozen suites failed on the Claude publisher’s PATH comparison, which passed locally on both trees. Both local suites instead rejected the installed bwrap copy, also reproduced on the pre-fix code. Local release-update coverage skipped on the tagless review copy (`gate-logs/T3-suite.log:2117`, `gate-logs/T3-suite.log:5925`, `template/tests/test_leaf_sandbox_install.py:1299`, `tests/test_update_compat.py:245`).
- [ ] T5 Judgment — Do not start a retry with stale scratch — an injected cleanup permission error left `left` visible to attempt 2 even though a fresh directory is promised. Require a verified empty directory or refuse the retry (`template/src/pdca_harness/leaves.py:5836`, `template/src/pdca_harness/leaves.py:6230`, `template/tests/test_builder_sandbox_codex.py:488`, `docs/04-do.md:1070`).
- [ ] Validation — fitness-to-purpose — Confirm real CLI write isolation and decide whether the unpinned user-config residual is acceptable — Codex 0.172.0 was present, but its bubblewrap setup failed before any probe command ran, so the file-access evidence for this round is from stand-ins (`brief.md:107`, `docs/04-do.md:1061`, `docs/04-do.md:1112`).
- [ ] **`--approve-for-me` is a widening channel that no row of the table covers.** `codex exec --help` on this host (codex-cli 0.172.0) lists `--approve-for-me`: "Route approval requests through automatic review using the workspace-write sandbox". An escalation request (a command run outside the sandbox) then gets approved without a human. Neither `_CODEX_OFF` (`template/src/pdca_harness/families.py:212`) nor the `-c` key screen reads it: the key screen catches only keys containing `sandbox`/`permission`, so `-c approval_policy=…` is not read either. So `codex exec -s workspace-write --approve-for-me` reads as confined. The brief's rule for a channel the help shows that no row covers is "recorded in build-notes as a NEEDS-HUMAN item and gets no code". build-notes is withheld from me, so I can't tell whether it was recorded. The human should decide whether to add a row now or log it as a residual in `docs/04-do.md`.
- [ ] **The target is already child-1's folded result, so the brief's "main @ cb3131b" framing and almost every `leaves.py` citation are stale.** The target checkout already has #1029: `_SANDBOX_FAMILIES` (`leaves.py:3218`), `_unconfined_why` (`leaves.py:3363-3369`) and the "ran unconfined" line in `_after_builder` (`leaves.py:4055-4064`). So the brief's split into a `main` half and a post-child-1 half (`Measured where`, `Reproduction`) describes a state `main` no longer has. The cited lines no longer point at the code the brief names:
- [ ] **The base named under Falsifiability contradicts the dependency edges.** Falsifiability says the gate runs on "`$PDCA_VERIFY_BASE`: #1029 and #1030". But the Ordering note says #1030 was split into #1052/#1053/#1054 and the edge now points at #1054, and `Depends on: 1029, 1054` agrees. `dependency-state.json` shows 1029 COMPLETE and 1054 PLANNED. The verify base should be stated as #1029 + #1052 + #1053 + #1054 (the chain this child is ordered after), not #1030. Otherwise the red→green base is a bundle that no longer exists. Also, 1054 is only PLANNED: it rewrites the same launch block and very likely `_unconfined_why` / the unconfined line. The brief's definition of "the unconfined line" (child-1's text, matched on `ran unconfined` + `codex`) may not survive #1054. The brief should either pin that text as a contract #1054 must keep, or say that the matcher follows whatever #1054 ships.
- [ ] **The brief doesn't say which argv is screened, and profile-injected argv is an unscreened widening channel.** The brief screens "its argv" / "builder-argv". The codex launch argv, though, also gets profile fields that `[families.codex]` can override:
- [ ] **"In every spelling" isn't checkable against the brief's own list, and the list has likely gaps.**
- [ ] **The scope has at least three separable changes beyond "read codex confinement from argv":**
- [ ] **The bundle-revocation rests on an unverified vendor claim with no red cell.** The brief says that under `workspace-write`/`read-only`, "`<bundle>/brief.md` stays readable without the grant" and leaves this to a build-notes citation. Every gated test fakes the builder, so if that claim is wrong for some codex configuration (for example a config.toml restricting reads), every codex Do breaks with nothing red. The human should decide whether a doctor or live check is wanted, or whether accepting it as a documented assumption is enough.
- [ ] **The provenance can't be checked from the bundle.** There is no `notes.json` and no `sources/`, and the brief says #977's thread "has no comments". The human rulings it relies on (temp roots, the `-o`/`-p`/`--trust` holes, the `writable_roots` residual, the strict chain) are cited only by absolute paths in another checkout. I could not confirm that the problem statement matches the tracker record. The human should confirm at sign-off that these citations are accurate.
- [ ] C1 Spec — Decide whether quoted keys should trigger conservative warnings only — Codex 0.172.0 left its effective sandbox mode unset for a quoted key that the brief treats as affirmative evidence (`brief.md:31`, `docs/04-do.md:1082`).
- [ ] **The patch gives the codex builder a new write grant on the shared object store, including `objects/info/alternates`.** `template/src/pdca_harness/leaves.py:5815` grants `_git_writes(links)`, which for a lane is `<common>/objects` (`_GIT_SHARED = ("objects",)`, `leaves.py:4871`). Before this patch a codex builder had only the bundle and its output directory. The object store is shared by the primary checkout and every lane, and it holds `objects/info/alternates`, which git reads for all of them. Nothing in `leaves.py` or `worktree.py` checks `alternates` once the builder stops (I grepped both: no match). The #1029 checks cover "where a repository is" and HEAD, not the object store. The brief asks for "the tree's git dirs", and claude (#1054) already gets the same grant, so this is a scope decision, not a code bug. Someone should confirm that a confined codex builder is meant to be able to plant `alternates` or forge objects that every lane and the driver's own git will read. If not, file a follow-up for both families.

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
- Iteration delta (if iterating): Auto-iterate (round 3): rebuilding for the implementation-level findings — T3 Runtime — Confirm a clean full-suite run on a working host — both frozen suites failed on the Claude publisher’s PATH comparison, which passed locally on both trees. Both local suites instead rejected the installed bwrap copy, also reproduced on the pre-fix code. Local release-update coverage skipped on the tagless review copy (`gate-logs/T3-suite.log:2117`, `gate-logs/T3-suite.log:5925`, `template/tests/test_leaf_sandbox_install.py:1299`, `tests/test_update_compat.py:245`).; T5 Judgment — Do not start a retry with stale scratch — an injected cleanup permission error left `left` visible to attempt 2 even though a fresh directory is promised. Require a verified empty directory or refuse the retry (`template/src/pdca_harness/leaves.py:5836`, `template/src/pdca_harness/leaves.py:6230`, `template/tests/test_builder_sandbox_codex.py:488`, `docs/04-do.md:1070`).. Deferred, not addressed here: 9 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-09

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 7 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
