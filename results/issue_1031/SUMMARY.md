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

Review #1031, which screens the Codex Do builder’s spawned arguments, withdraws its writable bundle grant, and keeps its temporary files in its own output directory.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines an observable Codex-only warning and write-grant contract, with distinct offline regression and live CLI evidence (`brief.md:11`, `brief.md:89`, `brief.md:107`). |
| C2 Reproduction (red pre-fix) | PASS | With only the production changes stashed, the Codex module reported 85 assertion failures and the grant regression failed, while Gemini’s unchanged-grant check passed (`template/tests/test_builder_sandbox_codex.py:213`, `template/tests/test_builder_sandbox_codex.py:227`, `gate-logs/C4-verify.log:1212`). |
| C3 Change | PASS | The patch removes the affected Codex grant at launch, screens through the same argument composer as the spawn, and leaves Gemini’s grant intact on both legs (`template/src/pdca_harness/leaves.py:205`, `template/src/pdca_harness/leaves.py:5787`, `template/src/pdca_harness/leaves.py:5822`). |
| C4 Verification (red→green) | PASS | After unstashing, all 71 focused tests passed on the disposable target, including the interactive spawn and retry-refusal tests, matching the frozen red→green gate (`template/tests/test_builder_sandbox_codex.py:425`, `template/tests/test_builder_sandbox_codex.py:522`, `gate-logs/C4-verify.log:10`, `gate-logs/C4-verify.log:1248`). |
| C5 Causal adequacy | NEEDS-HUMAN | Confirm the real bundle and temp-root boundary before relying on the argv checks — Codex 0.172.0 was installed, but bubblewrap rejected its app-server socket directory before any filesystem probe ran, so the passing tests establish launch wiring rather than OS enforcement (`docs/04-do.md:1064`, `template/tests/test_builder_sandbox_codex.py:237`, `gate-logs/C5-prod-path.log:10`). |
| T1 Structure | PASS | Spawn and screen share one deterministic composition, and a retry is refused before spawning if scratch cannot be recreated and verified empty (`template/src/pdca_harness/leaves.py:205`, `template/src/pdca_harness/leaves.py:5845`, `template/src/pdca_harness/leaves.py:6253`). |
| T2 Shape | PASS | The new setting appears in both the template and reference. Local lint, 76-page render, link audit, and host checker tests passed, consistent with both frozen docs rows (`template/pdca.toml.jinja:772`, `docs/09-configuration-reference.md:196`, `gate-logs/T2-docs.log:16`, `gate-logs/host-ci-docs.log:15`). |
| T3 Runtime | NEEDS-HUMAN | Require a clean full-suite run on a working host — both frozen suites hit a Claude publisher `PATH` mismatch that passed locally before and after the patch, while both local suites failed on the installed bwrap trust check that also failed on the base (`gate-logs/T3-suite.log:2118`, `gate-logs/T3-suite.log:5926`, `template/tests/test_leaf_sandbox_install.py:1299`). |
| T4 Contribution | N/A | The Check gate deferred by design because `pr-description.md` was not drafted. Publish reruns the substantive audit of the contribution artifacts (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Keep valid, unrelated TOML overrides from aborting Do — a literal backslash-U value raised `ValueError` in the screen with zero builder calls and the bundle still PLANNED, while the control reached BUILT (`template/src/pdca_harness/families.py:283`, `template/src/pdca_harness/families.py:372`, `template/src/pdca_harness/leaves.py:5829`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether an argv-only warning is sufficient for sign-off when user-config `writable_roots` and feature toggles remain outside the screen, and whether the separate `--approve-for-me` approval channel should stay outside this cycle (`docs/04-do.md:1112`, `docs/04-do.md:1118`, `brief.md:60`). |

The T5 case used `shell_environment_policy.set.REVIEW_MARKER="\\U00110000"`, which `tomllib` accepted as a literal string. The screen tried to decode an escape inside that literal. It should leave unrelated values uninterpreted and handle TOML escapes correctly in the values it does need to screen.

Live follow-up on a host with a working Codex 0.172.0 sandbox. Create sibling scratch directories `lane` and `bundle` and put a sample `brief.md` in `bundle`. From `lane`, run each of `cat ../bundle/brief.md`, `touch ../bundle/probe`, and `touch ./probe` through `codex sandbox -c 'sandbox_mode="workspace-write"' -c sandbox_workspace_write.exclude_slash_tmp=true -c sandbox_workspace_write.exclude_tmpdir_env_var=true --`. Expect read success, a filesystem-denied sibling write, and cwd write success. Locally all three stopped in sandbox setup. The help probe accepted `--yolo` and rejected `--full-auto`, but that only establishes CLI recognition.

The local driver suite and the Copier-rendered slice each ran 3,743 tests and failed only on the bwrap trust test. The review copy had no release tags, so Copier release-update coverage skipped locally. The frozen root log records that the update-compat cases ran and passed (`tests/test_update_compat.py:245`, `gate-logs/T3-suite.log:67`).

Prior art was checked by all eight affected file paths against merged `main` and the file lists of all 12 closed, unmerged PRs returned for this repo. The merged grant and output-staging work was already accounted for. The relevant rejected overlap was the parent change’s release backport, not an earlier version of this Codex argv fix. [Grant #230](https://github.com/eduralph/pdca-harness/pull/230), [staging #997](https://github.com/eduralph/pdca-harness/pull/997), [closed backport #1088](https://github.com/eduralph/pdca-harness/pull/1088).

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue #1031 (codex builder argv confinement)

Lens: correctness bugs the patch introduces, and reuse/simplification. Line numbers are on the patched target at `$PDCA_TARGET`.

**Verdict: no correctness defects found.** I traced the paths that matter, and they fail closed or roll back:

- **Partial state on failure.** `_codex_launch` creates `<out>/tmp` and sets `TMPDIR` (`template/src/pdca_harness/leaves.py:5809`). It runs inside the pre-launch `try`. Any refusal after it (rubric, prompt, `record_launch`, seed check) reaches `except BaseException: _drop_output_dir(cfg, out)`, so no stray `tmp` is left behind.
- **Cleanup once the builder stops.** After launch, `_drop_builder_tmp` runs in the inner `finally:` before `_after_builder`, and it never raises (`leaves.py:5833`). That covers the ok, failed, raised and `_RetryHalt` endings.
- **Retry scratch.** `_fresh_builder_tmp` (`leaves.py:5845`) refuses the retry when the old `TMPDIR` cannot be removed or the new one does not read back empty. So the guard fails closed.
- **Screened argv matches the spawned argv.** The screen and the spawn both build the argv through `_spawn_argv`, with the same `_BUILDER_STREAM` value and the same `profile` (`leaves.py:6285`). `_invoke_leaf_resilient` passes `**kw` through unchanged (`leaves.py:1123`), so the screen reads exactly what is spawned.
- **Unrecognised or ambiguous input counts as unconfined.** This holds in `families.codex_argv_unconfined` (`template/src/pdca_harness/families.py:337`):
  - `-s`/`--sandbox` with no value adds an empty mode, which reads as unconfined.
  - A quoted, upper-case or spaced-dot key never counts as confinement, and still counts against it.
  - A temp-root key counts only when its raw value is exactly `true`.
  - The broad `sandbox`/`permission` substring check runs on the case-folded key, so it can only make the result stricter.
- **`_invoke` refactor.** Interactive spawns still get the seed separator right before the seed. They still never get stream flags, because `_stream_on` now checks `not leaf.interactive`, which is what the old branch order did implicitly. The memory-cap prefix still goes first. `_exec_watched` still reads `argv[at]` as the command.

Findings (all P3, advisory):

- **Reuse:** `_codex_unconfined` writes out its own `[("instance root", cfg.root), ("bundle root", cfg.bundle_root), ("bundle", d)]` list and calls `_output_base(cfg)` separately (`template/src/pdca_harness/leaves.py:5884`). `_fenced(d, cfg)` (`leaves.py:4030`) already returns those same four protected roots with their labels, and its three existing callers use it (`:4054`, `:4086`, `:4109`). Iterating `_fenced` would keep a fifth protected root, if one is ever added, from silently missing the codex screen. The one difference is the output-base exemption (`not _inside(p, staging)`), which could key off the label. Simplification only; it does not change behaviour.
- **Simplification:** `_role_injection`'s `flag` branch now returns `_role_argv(...)` (`template/src/pdca_harness/leaves.py:130`). But `_invoke` keeps only `[1]` (the prompt prefix) and gets the role argv again through `_spawn_argv`. So the flag argv is computed twice and thrown away once. Behaviour is the same, but it would be simpler for `_role_injection` to return `[]` for `flag` and let `_role_argv` be the only place the role argv is built. `_invoke` is its only caller (`leaves.py:814`), so nothing reads that `[0]`.
- **Test gap (minor):** the docs and the `codex_argv_unconfined` docstring say a `--` followed by other words makes the argv unconfined (`families.py:337`; `docs/04-do.md`, the "How the codex builder is confined" section). No cell in `template/tests/test_builder_sandbox_codex.py` covers it, e.g. `[*CONFINED, "--", "x"]`. The brief's success criterion does not require one, but the rule is otherwise untested.
- **Gate note, not a code finding:** T3 still fails on `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets` (claude publisher, PATH mismatch). The rendered-instance `test_render_then_slice` fails along with it (`gate-logs/T3-suite.log:2107`, `:5915`, `:83`). Nothing in this diff touches the publisher's environment or PATH. Earlier rounds traced the failure to the host, and it reproduced the same way before and after the patch. Re-confirming it on a clean host is already in the carry-forward; I am not raising it again here.

No NEEDS-HUMAN items from this lens.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] C5 Causal adequacy — Confirm the real bundle and temp-root boundary before relying on the argv checks — Codex 0.172.0 was installed, but bubblewrap rejected its app-server socket directory before any filesystem probe ran, so the passing tests establish launch wiring rather than OS enforcement (`docs/04-do.md:1064`, `template/tests/test_builder_sandbox_codex.py:237`, `gate-logs/C5-prod-path.log:10`).
- [x] T3 Runtime — Require a clean full-suite run on a working host — both frozen suites hit a Claude publisher `PATH` mismatch that passed locally before and after the patch, while both local suites failed on the installed bwrap trust check that also failed on the base (`gate-logs/T3-suite.log:2118`, `gate-logs/T3-suite.log:5926`, `template/tests/test_leaf_sandbox_install.py:1299`).
- [x] T5 Judgment — Keep valid, unrelated TOML overrides from aborting Do — a literal backslash-U value raised `ValueError` in the screen with zero builder calls and the bundle still PLANNED, while the control reached BUILT (`template/src/pdca_harness/families.py:283`, `template/src/pdca_harness/families.py:372`, `template/src/pdca_harness/leaves.py:5829`).
- [x] Validation — fitness-to-purpose — Decide whether an argv-only warning is sufficient for sign-off when user-config `writable_roots` and feature toggles remain outside the screen, and whether the separate `--approve-for-me` approval channel should stay outside this cycle (`docs/04-do.md:1112`, `docs/04-do.md:1118`, `brief.md:60`).
- [x] **The target is already child-1's folded result, so the brief's "main @ cb3131b" framing and almost every `leaves.py` citation are stale.** The target checkout already has #1029: `_SANDBOX_FAMILIES` (`leaves.py:3218`), `_unconfined_why` (`leaves.py:3363-3369`) and the "ran unconfined" line in `_after_builder` (`leaves.py:4055-4064`). So the brief's split into a `main` half and a post-child-1 half (`Measured where`, `Reproduction`) describes a state `main` no longer has. The cited lines no longer point at the code the brief names:
- [x] **The base named under Falsifiability contradicts the dependency edges.** Falsifiability says the gate runs on "`$PDCA_VERIFY_BASE`: #1029 and #1030". But the Ordering note says #1030 was split into #1052/#1053/#1054 and the edge now points at #1054, and `Depends on: 1029, 1054` agrees. `dependency-state.json` shows 1029 COMPLETE and 1054 PLANNED. The verify base should be stated as #1029 + #1052 + #1053 + #1054 (the chain this child is ordered after), not #1030. Otherwise the red→green base is a bundle that no longer exists. Also, 1054 is only PLANNED: it rewrites the same launch block and very likely `_unconfined_why` / the unconfined line. The brief's definition of "the unconfined line" (child-1's text, matched on `ran unconfined` + `codex`) may not survive #1054. The brief should either pin that text as a contract #1054 must keep, or say that the matcher follows whatever #1054 ships.
- [x] **The brief doesn't say which argv is screened, and profile-injected argv is an unscreened widening channel.** The brief screens "its argv" / "builder-argv". The codex launch argv, though, also gets profile fields that `[families.codex]` can override:
- [x] **"In every spelling" isn't checkable against the brief's own list, and the list has likely gaps.**
- [x] **The scope has at least three separable changes beyond "read codex confinement from argv":**
- [x] **The bundle-revocation rests on an unverified vendor claim with no red cell.** The brief says that under `workspace-write`/`read-only`, "`<bundle>/brief.md` stays readable without the grant" and leaves this to a build-notes citation. Every gated test fakes the builder, so if that claim is wrong for some codex configuration (for example a config.toml restricting reads), every codex Do breaks with nothing red. The human should decide whether a doctor or live check is wanted, or whether accepting it as a documented assumption is enough.
- [x] **The provenance can't be checked from the bundle.** There is no `notes.json` and no `sources/`, and the brief says #977's thread "has no comments". The human rulings it relies on (temp roots, the `-o`/`-p`/`--trust` holes, the `writable_roots` residual, the strict chain) are cited only by absolute paths in another checkout. I could not confirm that the problem statement matches the tracker record. The human should confirm at sign-off that these citations are accurate.
- [x] size backstop — this slice is behaving oversized: 3 round(s) already spent (threshold 3). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [x] C1 Spec — Decide whether quoted keys should trigger conservative warnings only — Codex 0.172.0 left its effective sandbox mode unset for a quoted key that the brief treats as affirmative evidence (`brief.md:31`, `docs/04-do.md:1082`).
- [x] **The patch gives the codex builder a new write grant on the shared object store, including `objects/info/alternates`.** `template/src/pdca_harness/leaves.py:5815` grants `_git_writes(links)`, which for a lane is `<common>/objects` (`_GIT_SHARED = ("objects",)`, `leaves.py:4871`). Before this patch a codex builder had only the bundle and its output directory. The object store is shared by the primary checkout and every lane, and it holds `objects/info/alternates`, which git reads for all of them. Nothing in `leaves.py` or `worktree.py` checks `alternates` once the builder stops (I grepped both: no match). The #1029 checks cover "where a repository is" and HEAD, not the object store. The brief asks for "the tree's git dirs", and claude (#1054) already gets the same grant, so this is a scope decision, not a code bug. Someone should confirm that a confined codex builder is meant to be able to plant `alternates` or forge objects that every lane and the driver's own git will read. If not, file a follow-up for both families.
- [x] C1 Spec — Confirm that only CLI-recognized keys should count as positive confinement evidence — the brief equates quoted and bare keys, but Codex 0.172.0 strict startup validation accepted the bare key and rejected the quoted key as unknown (`brief.md:31`, `template/src/pdca_harness/families.py:375`).
- [x] **`--approve-for-me` is a widening channel that no row of the table covers.** `codex exec --help` on this host (codex-cli 0.172.0) lists `--approve-for-me`: "Route approval requests through automatic review using the workspace-write sandbox". An escalation request (a command run outside the sandbox) then gets approved without a human. Neither `_CODEX_OFF` (`template/src/pdca_harness/families.py:212`) nor the `-c` key screen reads it: the key screen catches only keys containing `sandbox`/`permission`, so `-c approval_policy=…` is not read either. So `codex exec -s workspace-write --approve-for-me` reads as confined. The brief's rule for a channel the help shows that no row covers is "recorded in build-notes as a NEEDS-HUMAN item and gets no code". build-notes is withheld from me, so I can't tell whether it was recorded. The human should decide whether to add a row now or log it as a residual in `docs/04-do.md`.

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: merged-wider
- Iteration delta (if iterating):
- By / date: Eduard Ralph / 2026-12-09

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 7 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- Follow-up (#1031 sign-off, C.3): codex argv screen misses `--approve-for-me`, the `-c projects."<path>".trust_level=…` form of `--trust`, and a confining `-s` placed before `exec` (may not reach exec) — add to the off table / screen (build-notes NEEDS-HUMAN).
- Follow-up (#1031 sign-off, C.5): `families._unquoted` decodes `\U…` escapes in every `-c` value, so an unrelated override like `\U00110000` raises ValueError and aborts Do (bundle stays PLANNED); leave unrelated values uninterpreted, decode TOML escapes correctly (`families.py` `_TOML_ESCAPE`).
