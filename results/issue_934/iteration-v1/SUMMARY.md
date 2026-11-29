# Result — issue 934 / check-sites-file-vendor-sandbox-refusal-as-sandbox-empty

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: 
- Success criterion: Offline unit tests replaying fake CLI output through both Check sites. (1) A run that fails with the vendor's refusal, with no Bash tool call, yields a `_FAIL_SANDBOX` error log (`sandbox-empty`) at the reviewer site and the advisory site. Replay the existing `tests/fixtures/claude_sandbox_refused.*` pair three ways — both channels, stderr only (`Error: sandbox required but unavailable: …`), stream only (the `result` event's `errors` entry `Sandbox required but unavailable: …`, as it reaches `err.output` through #506's report, `progress.py:738-751`) — and all three must be `_FAIL_SANDBOX`. A synthetic stderr line `❌ Sandbox Error: <x>` (the CLI's startup-failure form, documented at `leaves.py:4056-4058`, not observed on a host) must also be `_FAIL_SANDBOX`. (2) A run with every Bash call dead at sandbox startup and no artifact yields `_FAIL_SANDBOX`, both when the CLI exits 0 and when it exits non-zero (the Ubuntu 24.04 AppArmor case). "Dead at startup" means the Bash `tool_result` text, as a whole, is: an optional first line `Exit code <N>`, then exactly one line starting `apply-seccomp: ` or `bwrap: `, then nothing but an optional trailing newline (e.g. `\A(?:Exit code \d+\n)?(?:apply-seccomp|bwrap): [^\n]+\n?\Z`). The positive case is the OBSERVED fixture `tests/fixtures/claude_sandbox_cannot_start.stream.jsonl` (its result is `Exit code 1\napply-seccomp: write /proc/self/setgroups …`), replayed at both Check sites. (3) **Not refusals** (filed as on `main`): (a) a run where a Bash call ran and exited 0, then a `result` with `is_error: true` whose text *quotes* the refusal phrase mid-line; (b) a run where a Bash call ran and exited non-zero (`Exit code 1\nFAILED (failures=3)`, `is_error: true`), then the same quoting `result`; (c) a run where a Bash call ran and the project's own test output contains a `bwrap:` line inside a longer result; (d) a retried leaf whose *earlier* attempt carried the refusal or dead-Bash evidence but whose final attempt ran Bash normally, and the reverse (an earlier attempt ran Bash, the final one is dead at startup → `_FAIL_SANDBOX`). The verdict comes from the final attempt's evidence only. (4) **The plan-review site changes too, on purpose:** it uses the same shared account, so the tightened rules above apply there as well. Its existing sandbox tests (`tests/test_plan_advisory.py:264`, `:279`, `:300`, `:316`) stay green on the observed fixtures, and the (3) not-refusal table is also run through the plan-review site. (5) **Per-attempt probe:** a unit test on `_invoke_leaf_resilient` shows a probe passed as `on_event` starts each attempt empty.
- Repo + branch target: eduralph/pdca-harness @ main
- Scope (one logical fix) / out of scope: 

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: likely-fix
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix: pass — C4 PASS — red without the fix, green with it
- C5 added test exercises production, not a copy: pass — patch adds no new test file — nothing to assert

## 4. Conformance (Check — stack)
- T1 Structure: none — (no gate configured)
- T2 shape: docs lint + site render link audit: pass — docs lint clean, site render + link audit clean
- T2 host CI parity: target docs-check.yml on the pushed tree: pass — host CI parity on the patched tree — docs lint clean, site render + link audit clean
- T3 runtime: render/update-compat + offline driver suites: pass — root suite OK, driver suite OK
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

Review task: classify vendor sandbox startup failures as `sandbox-empty` at both Check sites, share the plan-review account, and prevent false positives or evidence leaking across retries.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The operator-facing distinction between host sandbox failure and a failed review is explicit, with falsifiable positive, negative, and final-attempt cases; brief.md:3 and brief.md:6. |
| C2 Reproduction (red pre-fix) | PASS | Independently retaining the tests and stashing only production changes produced 22 assertion failures, including both Check sites misclassifying vendor refusals; review-red.log:1 and review-red.log:436; template/tests/test_driver_slice.py:1457. |
| C3 Change | PASS | The three changed files stay within the authorized classification, retry-state, and regression-test scope; the parallel wave's plan-advisory test file is untouched; template/src/pdca_harness/leaves.py:3352, template/src/pdca_harness/leaves.py:3756, template/tests/test_driver_slice.py:1242. |
| C4 Verification (red→green) | PASS | Restoring the identical patch turns the regression class green within 119 passing driver-slice/plan-advisory tests; the red leg failed assertions rather than imports; review-red.log:436, review-green.log:118; template/tests/test_driver_slice.py:1444. |
| C5 Causal adequacy | PASS | Host-failure attribution depends on the live attempt's vendor evidence, with successful or ordinary failing Bash results preventing refusal misclassification; actual spawn/stream/retry/harvest paths are exercised; template/src/pdca_harness/leaves.py:767, template/src/pdca_harness/leaves.py:4189, template/tests/test_driver_slice.py:1350. |
| T1 Structure | PASS | One shared account preserves a single classification policy across all three harvest sites, avoiding site-specific drift; template/src/pdca_harness/leaves.py:3359, template/src/pdca_harness/leaves.py:3762, template/src/pdca_harness/leaves.py:4268. |
| T2 Shape | PASS | Independent docs lint and 70-page render/link audit pass, as does diff whitespace checking; frozen docs and host-parity logs show the same successful checks; review-docs.log:2, gate-logs/T2-docs.log:11, gate-logs/host-ci-docs.log:11; template/tests/fixtures/README.md:334. |
| T3 Runtime | PASS | An additional 159 retry, ownership, error-log, memory, and stream-classification tests pass; frozen evidence also records 52 root tests and 2,958 driver tests passing (two skips), without claiming those full suites were independently rerun; review-retry-regressions.log:73, gate-logs/T3-suite.log:83, gate-logs/T3-suite.log:2068. |
| T4 Contribution | N/A | Contribution artifacts are intentionally drafted after Check; the captured gate defers their substantive audit to publish, where it must rerun; gate-logs/T4-contribution.log:10. |
| T5 Judgment | NEEDS-HUMAN | Confirm prior-art coverage by all three affected file paths across merged history and closed/rejected work — the supplied target has one synthetic base and no remote, so the brief's #563/#585 and no-closed-unmerged claims remain unconfirmed; review-prior-art.log:1, brief.md:12. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the observed-fixture and synthetic-edge coverage is sufficient for the intended operator diagnosis — offline classification is demonstrated, while current live vendor/host behavior was not exercised; template/tests/fixtures/README.md:315, template/tests/fixtures/README.md:322, template/tests/test_driver_slice.py:1383. |

Source citations beginning `template/` refer to the supplied `$PDCA_TARGET` (`target/`); brief and evidence citations refer to the review cwd. The restored target's full diff is byte-for-byte identical to `patch.diff`; there is no target-state caveat. No implementation defect was established.

Independent red→green: `git stash push -- template/src/pdca_harness/leaves.py` retained the regression tests while removing the production fix. From `target/template`, `PYTHONPATH=src python3 -m unittest tests.test_driver_slice.CheckLeafSandboxRefusal` failed with 22 assertion failures across three test methods. After `git stash pop`, `PYTHONPATH=src python3 -m unittest tests.test_driver_slice tests.test_plan_advisory` passed all 119 tests. Eight additional suites touching the shared retry/probe surface passed all 159 tests: `test_reviewer_target_git`, `test_build_error_log`, `test_builder_retry`, `test_leaf_memory_log`, `test_leaf_resilience`, `test_terminal_error_retention`, `test_attempt_ownership`, and `test_terminal_error_classification`. Each test invocation used the review cwd's `review-tmp/` as `TMPDIR` and disabled bytecode writes.

Independent shape checks: from `target/`, `python3 docs/publishing/tools/lint_docs.py`, `python3 docs/publishing/tools/render_site.py --check --out /tmp/pdca-review-hhrhso7j/review-site`, and `git diff --check` all exited zero. The instance-scoped gate wrappers are not supplied here; their captured logs were inspected. C4 records 87 tests green and 22 failures with production reverted (gate-logs/C4-verify.log:669). The production-path scanner performed no substantive assertion because no new test file was added (gate-logs/C5-prod-path.log:10); production coverage was independently established by the real entry-point calls at template/tests/test_driver_slice.py:1350 and their rerun above. T3's full-suite conclusions come from the frozen log, with independent coverage limited to the 278 tests reported here.

The C5 symptom-guard check found no probe masking an eager capability-dependent side effect. The optional `reset` hook at template/src/pdca_harness/leaves.py:767 supports callbacks that need no reset; the sandbox probe diagnoses observed vendor failures rather than bypassing a missing capability. The brief declares no external dependency (brief.md:7); its requested fake-CLI replays exercise the relevant byte-classification failures and are not evidence that a real host sandbox starts.

Prior-art investigation was run by affected file path, with the exact commands and results in review-prior-art.log:1. It returned only the synthetic base and no remote. The supplied INTEGRATION template contains a TODO rather than enumerated additional human-only checks (template/docs/INTEGRATION.md.jinja:80). Human sign-off therefore retains the two decisions identified in the table: prior-art sufficiency and fitness for the intended operational use.

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue #934 (Check sites file a vendor sandbox refusal as `sandbox-empty`)

Short version: I could not break the shipped behaviour. The red→green proof is real, but two of
the new rules (and one anchor) can each be undone without any test noticing. One prose issue
needs a human call.

## Findings

- NEEDS-HUMAN [impl] — **Each of the two refusal defences is untested on its own, so either one can regress silently.** These are the refusal-line anchor in `_SANDBOX_REFUSAL_RE` (`template/src/pdca_harness/leaves.py:4083-4085`) and the "a failed run with any Bash result is not a refusal" guard (`leaves.py:4199-4200`). I ran mutation tests on a scratch copy against `CheckLeafSandboxRefusal`:
  - Put the old unanchored `^.*(…).*$` regex back: all 3 tests still pass.
  - Delete the guard: all 3 still pass.
  - Only removing both makes rows (a)/(b) fail.

  The cause is the two quoting rows (`template/tests/test_driver_slice.py:1413-1420`). Both contain a Bash call, so the guard answers them before the regex is read. And `_QUOTING_RESULT` (`test_driver_slice.py:1324`) quotes the phrase mid-line, so the anchor answers them even without the guard. Dropping `\A` from `_SANDBOX_HELPER_ERROR_RE` (`leaves.py:4069-4070`) also survives, because row (c) puts the `bwrap:` line in the middle of the result and never at the end.

  Three rows would close this. I ran each one against the shipped code: every one is `human-empty` at all three sites, and each mutation above turns its row into `sandbox-empty`:
  1. A failed run (rc 1) with only a Read call and no Bash call, then `_QUOTING_RESULT`. This pins the anchor.
  2. A Bash call that ran (exit 0), then an `is_error` result whose `errors[0]` *opens* with `Sandbox required but unavailable: …`. This pins the guard.
  3. A Bash result `Exit code 1\nrunning test_box\nbwrap: setting up uid map: Permission denied`, with the helper line last. This pins `\A`.

  Each belongs in `_not_refusals` (`test_driver_slice.py:1395`).

- NEEDS-HUMAN [human] — **At the Check sites, the `sandbox-empty` placeholder can claim a seed the harness never wrote.** This patch is what sends Check-site runs into the `_FAIL_SANDBOX` prose (`leaves.py:3491-3499`: "The harness runs this leaf under a sandbox that must refuse rather than run unconfined (`failIfUnavailable`)") and the §6 label (`assemble.py:191`: "the vendor sandbox it was seeded with"). At the Check sites, `_seed_sandbox_settings` writes `enabled` / `failIfUnavailable` only when `[leaves.sandbox] unsandboxed_commands` is set (`leaves.py:3179-3194`). That setting defaults to empty (`config.py:233`). Concrete case:
  - default `pdca.toml`;
  - the operator's own `~/.claude/settings.json` has `sandbox.enabled: true`;
  - an Ubuntu 24.04 AppArmor host.

  Every Check-reviewer Bash call dies with `apply-seccomp: …` and the run is filed `sandbox-empty` (correct). But the text says the harness seeded a fail-closed sandbox, and it did not; the sandbox came from the operator's ambient settings. The brief leaves seeding to #935/#936, so it's a human call whether this wording is acceptable until #936 lands, or whether the Check-site prose should change now.

## Things checked that did not lead to findings

- **Red→green evidence holds.** The C4 red leg (`gate-logs/C4-verify.log:234-668`) fails 22 subtests, all on `assertEqual(leaf_status, …)`, none on imports. I re-ran the patched tree: `CheckLeafSandboxRefusal` plus `tests.test_plan_advisory` gave 35 tests OK, so the plan-review site's own #526 tests stay green. The stderr-only row expects lowercase `sandbox required…` and the errors-only row expects capital `Sandbox required…` (`test_driver_slice.py:1376-1382`), so each channel row really is answered by its own channel.
- **The tests run the production path.** They call the real `_run_review_sandboxed`, `_run_advisory_sandboxed` and `_run_plan_advisory_sandboxed` (`test_driver_slice.py:1350-1359`), with only the `claude` binary (a fake CLI that replays bytes) and `time.sleep` replaced. One gate result is weak, though: the C5 row in `check-gates.json` says `pass`, but its own evidence is "patch adds no new test file — nothing to assert". That gate checked nothing; my manual reading is what supports the claim.
- **The per-attempt reset is real and pinned.** Removing the `reset()` call at `leaves.py:768-770` makes 7 subtests fail, including the criterion (5) test at `test_driver_slice.py:1472`. Every caller that passes `on_event` passes a `_BashSandboxProbe` (`leaves.py:3370`, `:3769`, `:4274`), so the `getattr(…, "reset")` lookup can't hit some unrelated observer. I also looked for stale events reaching the next attempt after `reset()`. That can't happen: the drain thread is joined after the CLI exits (`progress.py:379-389`), and a CLI that has exited writes no more events.
- **Checking dead Bash first on the failed branch** (`leaves.py:4196-4198`) is pinned by the "CLI exits 1 (Ubuntu 24.04 AppArmor)" rows, which fail on `main` at all three sites.
- **Residual risk, not a defect.** The whole-result rule (`leaves.py:4069-4070`) is built from one observed fixture (`tests/fixtures/claude_sandbox_cannot_start.stream.jsonl`, CLI 2.1.277). Some vendor variants now fall back to `human-empty` at the plan-review site, where `main` filed `sandbox-empty`. Examples: two trailing newlines, or a second line after the helper line. The brief's criterion (2) asks for exactly this shape, so I'm not filing it.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — #934 (correctness + reuse lenses)

I found no correctness bugs that block the patch. It covers the brief's criteria (1)–(5). The gates agree: C4 is red without the fix and green with it (22 failures pre-fix), and T3 passes (2958 tests OK). Below are a few small notes. None needs a human decision.

**Correctness**

- `template/src/pdca_harness/leaves.py:767-771`: the reset is right. `reset` is looked up once, from `kw["on_event"]`, and called before every attempt, attempt 1 included (harmless there). The only stateful `on_event` in the tree is `_BashSandboxProbe` (I grepped every `on_event` use), so no other caller's behaviour changes. A side effect that helps: the plan-review site's post-harvest `_note_bash_unavailable` check (`leaves.py:4275`) now also reads only the final attempt. That matches the brief's "final attempt only" rule.
- `template/src/pdca_harness/leaves.py:4188-4207`: the order is right. On a failed run, `sandbox_start_failure()` is checked first. Then `bash.ran or bash.errors` returns `None`. Only after that is the refusal text read. That is the order the brief's scope asks for. At the plan-review site, a failed run with every Bash call dead used to return `None`; it now returns `_FAIL_SANDBOX`. That change is intended (criteria 2 and 4).
- `template/src/pdca_harness/leaves.py:4083-4085` with `progress.py:402` and `progress.py:753`: the anchored refusal regex still matches the `result` channel. That works only because `_report_line` flattens whitespace and the report is written on its own line under `_TERMINAL_REPORT_HEADER`, so the line starts with the `errors` entry. One edge is left open: a failed run that made no Bash call, has no `errors` list, and whose `result` string *starts* with the refusal phrase would still count as a refusal. That needs a leaf that never ran Bash and opens its closing message with the vendor's exact words. I judge it unlikely and within the brief's rules, so this is a note, not a finding.
- `template/tests/test_driver_slice.py:1472-1493`: the criterion (5) test is real. It mocks `_invoke`, records the probe's state when each attempt starts, and checks that all three attempts start at `(0, [])` and that only the last attempt's error is left. A broken reset would fail this test.

**Reuse / simplification**

- `template/src/pdca_harness/leaves.py:4170`: the default `empty_reason="produced no artifact"` on `_sandbox_account` is never used, because all three callers (`:3359`, `:3762`, `:4268`) pass it. Making the argument required would stop a future site from quietly getting the wrong wording. This is a small nit and does not need a round trip.
- `template/src/pdca_harness/leaves.py:4170-4209`: the plan-review closure was moved into one shared helper, not copied, as the brief asked. All three sites now build `_BashSandboxProbe()` + `_sandbox_account(bash, empty)` + `on_event=bash` the same way. I found nothing else to factor out.
- `template/tests/fixtures/README.md:336-341`: no fixture was added. The new cases use synthetic events built inside the test, and the README says so. That matches the brief's "add rows for any new fixture" rule.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] T5 Judgment — Confirm prior-art coverage by all three affected file paths across merged history and closed/rejected work — the supplied target has one synthetic base and no remote, so the brief's #563/#585 and no-closed-unmerged claims remain unconfirmed; review-prior-art.log:1, brief.md:12.
- [ ] Validation — fitness-to-purpose — Decide whether the observed-fixture and synthetic-edge coverage is sufficient for the intended operator diagnosis — offline classification is demonstrated, while current live vendor/host behavior was not exercised; template/tests/fixtures/README.md:315, template/tests/fixtures/README.md:322, template/tests/test_driver_slice.py:1383.
- [ ] **Each of the two refusal defences is untested on its own, so either one can regress silently.** These are the refusal-line anchor in `_SANDBOX_REFUSAL_RE` (`template/src/pdca_harness/leaves.py:4083-4085`) and the "a failed run with any Bash result is not a refusal" guard (`leaves.py:4199-4200`). I ran mutation tests on a scratch copy against `CheckLeafSandboxRefusal`:
- [ ] **At the Check sites, the `sandbox-empty` placeholder can claim a seed the harness never wrote.** This patch is what sends Check-site runs into the `_FAIL_SANDBOX` prose (`leaves.py:3491-3499`: "The harness runs this leaf under a sandbox that must refuse rather than run unconfined (`failIfUnavailable`)") and the §6 label (`assemble.py:191`: "the vendor sandbox it was seeded with"). At the Check sites, `_seed_sandbox_settings` writes `enabled` / `failIfUnavailable` only when `[leaves.sandbox] unsandboxed_commands` is set (`leaves.py:3179-3194`). That setting defaults to empty (`config.py:233`). Concrete case:
- [ ] **The `\A` "whole result" rule would stop the real observed failure from being detected.** The brief's scope says: "count a `bwrap:` / `apply-seccomp:` result only when it is the whole result (the `_SANDBOX_HELPER_ERROR_RE` `\A` form)". But the vendor's own observed Bash result is not the bare helper line. It is `"Exit code 1\napply-seccomp: write /proc/self/setgroups …"` (`template/tests/fixtures/claude_sandbox_cannot_start.stream.jsonl:2`, and the comment at `template/src/pdca_harness/leaves.py:4043-4046`; this very run's Bash error has the same shape). A `\A(?:apply-seccomp|bwrap): …` anchor does not match that string. So the change would turn the plan-review site's existing `claude_sandbox_cannot_start` tests red (`test_plan_advisory.py:264,300,316`) and break criterion (2) on real hosts. Criterion (2) also describes the fixture as "helper error as the whole result", which is a shape the CLI was never seen to produce. The brief should say exactly which grammar is allowed, e.g. an optional `Exit code N\n` line followed by one helper line and nothing else, and should require the existing observed fixture as the positive case.
- [ ] **The scope contradicts itself about the plan-review site.** The brief puts "the plan-review site's own classification" out of scope, and criterion (4) says the plan-review site's "behaviour is unchanged". Yet every classification edge in scope edits code that site already uses:
- [ ] **"Judge only the final attempt's output" (case 3d) is a second change to the shared probe, and the brief doesn't name the mechanism.** The plan-review site creates one `_BashSandboxProbe` (`leaves.py:4178`) and passes it as `on_event` through `_LeafHarvest.run` → `_invoke_leaf_resilient`. That loop re-invokes the leaf up to `attempts=3` times (`:714`, `:764-766`) and never resets the probe. `ran`/`errors` (`:4095-4096`) therefore pile up across attempts. Meeting (3d) needs a per-attempt reset hook in the retry loop or in `_LeafHarvest`, which is a change to the retry/harvest owner (#541) on top of "pass `explain=`", and it changes plan-review behaviour again. The brief should name that change and its test. Otherwise Do will find it mid-build and Check will have no criterion for it.
- [ ] **Anchoring the refusal regex at line start drops a refusal form the code already documents.** The comment at `leaves.py:4056-4058` records the CLI's startup-failure text as `❌ Sandbox Error: ${…}`. That text starts with an emoji, so "anchor … to the CLI's own line start" would no longer match it. The brief neither keeps that form nor drops it on purpose, and none of its criteria test it. Its own observed refusal `result` event (`claude_sandbox_refused.stream.jsonl:1`) also carries the phrase inside a JSON `errors` array. Whether that still matches at a line start depends on how #506's stream report renders it. The brief should say which channels (stderr line, rendered `errors`) must match after anchoring, and pin both with the existing fixture.
- [ ] **Wiring `explain=` alone cannot satisfy criterion (2).** The brief's in-scope line is "pass the shared sandbox account as `explain=` at both Check sites". But neither Check site passes a probe: `_run_review_sandboxed` calls `.run(…)` with no `on_event` (`leaves.py:3349-3360`), and neither does `_run_advisory_sandboxed` (`:3749-3755`). Without one, `sandbox_start_failure()` can never fire. The brief should list "create a `_BashSandboxProbe` per site and pass it as `on_event`" as part of the fix. Separately, the plan-review site's post-harvest `_note_bash_unavailable` (`:4215-4217`) has no Check-site equivalent. The brief should say explicitly whether that is out of scope, so it doesn't get added as a quiet extra.
- [ ] **The tracker record isn't in the bundle, so the problem statement can't be checked against the thread.** This sandbox has no `notes.json`, no `sources/` and no `dependency-state.json`; only `brief.md` was supplied. The brief leans on thread history it doesn't quote ("classification edges found in #916 rounds 1–4", "#935 appends there", "#936 conflicts … at the two Check spawn sites"). It also points Do at prior attempts under `/home/eddie/pdca/pdca-pdca-0.59/results/issue_916/…`, which is outside the target and probably outside what a sandboxed Do/Check leaf is granted. The edge cases those rounds found should be copied into the brief (they are the basis of criterion 3), not left behind a path. Also, the #936 conflict at both spawn sites is mentioned only as an ordering note, not as a `Depends on`/`Stacks on`. Someone needs to decide which of the two lands first at `leaves.py:3343` and `:3744`.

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
- Iteration delta (if iterating): Auto-iterate (round 1): rebuilding for the implementation-level findings — **Each of the two refusal defences is untested on its own, so either one can regress silently.** These are the refusal-line anchor in `_SANDBOX_REFUSAL_RE` (`template/src/pdca_harness/leaves.py:4083-4085`) and the "a failed run with any Bash result is not a refusal" guard (`leaves.py:4199-4200`). I ran mutation tests on a scratch copy against `CheckLeafSandboxRefusal`:. Deferred, not addressed here: 8 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-11-09

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 6 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
