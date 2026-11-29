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

Review whether Check reviewer/advisory leaves correctly classify vendor sandbox startup failures as `sandbox-empty`, using only the final attempt’s evidence and avoiding quoted-output false positives.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The acceptance boundary distinguishes host startup failure from an executed leaf’s failure, covers all three sites, and requires retry isolation; executable criteria are at `template/tests/test_driver_slice.py:1522`, `:1530`, and `:1537`. |
| C2 Reproduction (red pre-fix) | PASS | Independently stashing only the production fix left the regression tests runnable and produced 34 assertion failures, including Check artifacts incorrectly classified as `human-empty`/`infra-empty`; `template/tests/test_driver_slice.py:1509`, `review-red.log:3`, `review-red.log:673`. |
| C3 Change | PASS | The three affected sites share the same classification boundary without expanding into sandbox policy or delivered-artifact handling; `template/src/pdca_harness/leaves.py:3359`, `:3762`, and `:4290`; the restored target diff exactly matches `patch.diff`. |
| C4 Verification (red→green) | PASS | Independent production-only stash/reapply yielded red assertions then green affected suites: 35 focused tests and subsequently 278 tests passed; `review-red.log:673`, `review-green.log:10`, `review-runtime.log:188`; frozen verification independently records the same transition at `gate-logs/C4-verify.log:121` and `:903`. |
| C5 Causal adequacy | PASS | Host classification now rests on final-attempt startup evidence; executed assistant turns, quoted phrases, and longer command output remain ordinary failures, with independent negative cases exercising each boundary; `template/src/pdca_harness/leaves.py:4069`, `:4148`, `:4221`, `template/tests/test_driver_slice.py:1471`. |
| T1 Structure | PASS | One shared account prevents the Check and plan-review sites from diverging, and attempt state is reset by the existing retry owner; `template/src/pdca_harness/leaves.py:4184` and `:767`. |
| T2 Shape | PASS | Independent docs lint, 70-page render/link audit, and `git diff --check` passed; fixture provenance documents the exact supported evidence shapes; `review-docs.log:2`, `template/tests/fixtures/README.md:336`; frozen docs/parity logs also show clean audits at `gate-logs/T2-docs.log:15` and `gate-logs/host-ci-docs.log:14`. |
| T3 Runtime | PASS | All 278 independently rerun affected/retry/ownership/memory/error suites passed; the broader frozen log reports 52 root tests and 2,958 driver tests passing, with two skips; `review-runtime.log:188`, `gate-logs/T3-suite.log:83`, and `:2068`. |
| T4 Contribution | N/A | Contribution artifacts are intentionally absent at Check; the substantive contribution audit must rerun at publish, as recorded in `gate-logs/T4-contribution.log:10`. |
| T5 Judgment | PASS | Path-based merged and closed/unmerged prior-art inspection found reusable predecessors #563/#585 and no equivalent rejected classification fix; inspected #598/#599/#600 concern placeholder wording; `review-prior-art.log:1`, `template/src/pdca_harness/leaves.py:4184`; the optional observer reset is a protocol hook, with no eager capability side effect to guard. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether offline replay is sufficient for operator-facing host-failure guidance — the actual vendor CLI and restricted-host topology were not exercised, so evidence rests on a subprocess stand-in and recorded/synthetic vendor outputs; `template/tests/test_driver_slice.py:1257`, `template/tests/fixtures/README.md:286` and `:322`. |

Independent runs used the disposable `$PDCA_TARGET` only. The production file was stashed for the red leg and restored before the green regression run; no source fix was authored. The supplied patch and final target diff are byte-identical. No implementation defect was identified.

To reproduce the focused green check from `$PDCA_TARGET/template`, run `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python3 -m unittest tests.test_driver_slice.CheckLeafSandboxRefusal tests.test_plan_advisory`. The stand-in drives the real spawn, stream parsing, retry, and harvest paths; it does not launch Claude or recreate an AppArmor-constrained host. The synthetic `❌ Sandbox Error:` form remains a fixture-level assertion, not an observed host result.

The instance-scoped gate wrappers are absent from this target. Their frozen logs were inspected: C4 contains actual green and red test output; the production-path scanner only says no new test file was added, so it supplies no independent test-path assurance; docs and host parity show clean audits; the full runtime gate shows passing suites. Direct source inspection and the independent site tests supply the production-path assurance. T4 is deferred by design, not a missing verification finding. The available integration template enumerates no additional concrete human-only checks (`template/docs/INTEGRATION.md.jinja:80`).

Prior-art evidence is recorded in `review-prior-art.log`, using both overlapping newest/oldest closed-PR queries and affected-file filtering across 338 unique PRs. Local history is intentionally one synthetic base commit; remote metadata and inspected rejected diffs supplemented that history. A larger query returned HTTP 502; the overlapping smaller queries succeeded.

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — #934 (Check sites file a vendor sandbox refusal as `sandbox-empty`)

**Verdict:** I could not refute the fix on the brief's terms. The red→green proof holds, the tests run the production path, and every defence has a row that only it decides. Two findings go to a human. Neither is a builder defect inside the brief.

## Evidence re-checked

- C4 red→green is real (`gate-logs/C4-verify.log`). The red leg has 34 failures. At the two Check sites only the refusal rows fail on `main`. Every not-refusal row is green on `main`, which criterion (3) requires. I re-ran the green leg on a scratch copy of `$PDCA_TARGET`: `CheckLeafSandboxRefusal` 3 tests OK, and `tests.test_plan_advisory` 32 tests OK, so criterion (4)'s existing tests stay green.
- The tests run production code, not a copy. `template/tests/test_driver_slice.py:1334-1368` calls the real `leaves._run_review_sandboxed`, `_run_advisory_sandboxed` and `_run_plan_advisory_sandboxed` with a stand-in `claude` binary. So `_invoke`, the stream drain (`progress.py:263-296`), the retry loop and `_LeafHarvest` all run for real.
- Each defence is pinned by a test. I applied 14 single mutations on a scratch copy, and each turned at least one row red:
  - the turn guard dropped (`leaves.py:4221-4222`);
  - `_SANDBOX_REFUSAL_RE` reverted to `^.*(…).*$`;
  - each of `[ \t]*`, `Error: ` and `❌ ` dropped (`leaves.py:4086`);
  - each of `\A`, `\Z`, the `Exit code` line and the trailing `\n?` dropped (`leaves.py:4070`);
  - the `reset()` call dropped (`leaves.py:769-770`), and `reset()` changed to keep `turns`;
  - the dead-Bash check on the failed branch dropped (`leaves.py:4215-4217`);
  - `on_event=bash` dropped at the review site (`leaves.py:3370`).
- Attacks that did not break it:
  - A `system`/`init` event before the refusal is still `sandbox-empty` at all three sites, because only `assistant` events count as turns.
  - A dead Bash result sent as a list of text blocks is still caught: `_tool_result_text` joins the blocks (`leaves.py:4099-4106`).
  - I looked for a retry race where a dead attempt's drain thread feeds the probe after the next attempt's `reset()`. There isn't one: `run_with_heartbeat` sweeps stragglers, joins the reader and closes the pipe before `_invoke` returns (`progress.py:379-392`).

## Findings

- NEEDS-HUMAN [human] — An ANSI-coloured refusal that arrives only on stderr is missed at all three sites. `leaves.py:4086` lets only spaces/tabs, `Error: ` or `❌ ` come before the phrase. I replayed it through the test class's own `_run_site`: stderr `"\x1b[31mError: sandbox required but unavailable: bwrap not installed\x1b[39m\n"`, rc 1, no stream. Result: `infra-empty` after 3 attempts at review, advisory and plan-review. `"\x1b[31m❌ Sandbox Error: init failed\x1b[39m\n"` gives the same result. At the plan-review site this is a regression: `main`'s `^.*(…).*$` matched it. The child inherits the operator's environment (`leaves.py:644`), so a `FORCE_COLOR=1` there could colour the CLI's stderr. This shape is not observed: the pinned stderr fixture has no escape codes. The observed both-channels refusal still lands through the stream report, which carries none. A human should decide whether to guard against this unobserved shape. If yes, the fix is small: strip `\x1b\[[0-9;]*m` before matching in `_sandbox_refusal` (`leaves.py:4177-4181`), and add a row.
- NEEDS-HUMAN [human] — At the Check sites, the `sandbox-empty` text can misstate how the harness set up the sandbox. The placeholder says "The harness runs this leaf under a sandbox that must refuse rather than run unconfined (`failIfUnavailable`)" (`leaves.py:3492-3494`). The SUMMARY label says "the vendor sandbox it was seeded with" (`assemble.py:191-192`). Plan review always seeds that setting (`leaves.py:3277-3278`). The Check sites seed `enabled`/`failIfUnavailable` only when `[leaves.sandbox] unsandboxed_commands` is set (`leaves.py:3179-3194`); otherwise the leaf runs under the operator's own sandbox settings.
  - Concrete case: the operator's `~/.claude/settings.json` has `sandbox.enabled: true`, `unsandboxed_commands` is unset, and the host is Ubuntu 24.04 with the AppArmor restriction. Every Bash call returns `Exit code 1\napply-seccomp: …`. With this patch the Check reviewer is filed `sandbox-empty`, with text claiming a harness-seeded `failIfUnavailable` sandbox that was never seeded.
  - Only the wording is wrong: the remedy it gives ("fix the host") is still right. Seeding is out of scope here (#935/#936), and the posture record is #917. A human should confirm that one of those fixes it, not this bundle.
- For the record, not NEEDS-HUMAN: the whole-result shape (`leaves.py:4070`) cannot tell the sandbox failing apart from the leaf running `bwrap` itself. Example: a stream whose only Bash call is `bwrap --bogus` returns `Exit code 1\nbwrap: Unknown option --bogus`, and the leaf files no artifact. That run is now `sandbox-empty` at the Check sites; on `main` it was `human-empty`. This is the brief's own rule (criterion 2). It only fires when every Bash call fails that way, and plan review already did this on `main`. Likewise, a dead result ending in two newlines is not matched (`\n?\Z`). That also follows the brief's definition, and the shape was never observed.

## Where the reviewer may have trusted a weak signal

- `check-gates.json` row C5 says "pass", but its evidence is "patch adds no new test file — nothing to assert". The test class was appended to an existing file, so C5 never looked at it. The claim that the test exercises production rests on reading the test (above), not on C5. Nothing else in `check-gates.json` looks unwarranted: C4 is backed by the frozen log and my re-run, and T3's 2958-test driver suite passed.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue #934

Lens: bugs this patch adds, plus reuse and simplification. I found no correctness bug in the diff and nothing that needs a human. The gates agree: C4 shows the new tests red before the fix and green after (`gate-logs/C4-verify.log`, 34 failures pre-fix), and T3 runs the full driver suite green (`gate-logs/T3-suite.log`, 2958 tests OK), so the plan-review site's existing #526 tests in `tests/test_plan_advisory.py` still pass.

What I checked, all of it fine:

- `template/src/pdca_harness/leaves.py:767-770`: the per-attempt `reset()` runs before every attempt, including the first. When `on_event` is absent, `getattr(None, "reset", None)` safely gives `None`. The only other retry caller, Do (`leaves.py:2557`), passes no `on_event`, so its behaviour does not change. The harvest's `explain` runs after the loop (`leaves.py:926-937`), so the probe it reads holds the final attempt's events only. That is what the brief asks for.
- `leaves.py:4208-4228`: the order is dead-Bash first, then the turn guard, then the refusal regex. This matches the brief: dead Bash wins whatever the exit code, and a failed run with any `assistant` event is never read as a refusal. The turn guard also closes the round-2 hole (a leaf's own `result` text that opens with the refusal phrase). The test rows at `tests/test_driver_slice.py:542-545` pin that case for both a Read-only run and a text-only run.
- `leaves.py:4102-4103` / `:4174`: `group(1)` drops the `Exit code N` line from the quoted evidence. `\A…\n?\Z` used with `.search` matches the whole-result rule exactly. `_tool_result_text` (`leaves.py:4099-4106`) joins list-shaped content with `\n`, so the regex still sees the same shape.
- The plan-review site (`leaves.py:4278-4299`) now shares the one account, and its post-harvest `_note_bash_unavailable` reads the reset probe, so it too sees the final attempt only. That is consistent.
- Tests: every leg runs the real site entry point with a stand-in CLI. Each defence (turn rule, line anchor, start and end anchors of the whole-result shape, `Exit code` line present or absent, `bwrap:` vs `apply-seccomp:`) has a row that only it decides. That answers the round-1 finding. The criterion-5 test (`tests/test_driver_slice.py:600-624`) mocks `_invoke` and checks that the probe is empty at the start of each of the three attempts.

Minor notes. None of these blocks anything, and none needs a human:

- `leaves.py:4221` (low): the turn guard only works for claude-shaped streams. A codex Check reviewer or advisory leaf never emits `type: "assistant"`, so `bash.turns` stays 0, and every failed codex run goes on to the refusal regex over its stderr tail. On `main` the Check sites never read that regex for any family. The risk is small, because the anchor demands the phrase open a line and codex has no `_terminal_error` report (`progress.py:663-664`), so only codex's own stderr is read. Still, the "never on the leaf's own words" protection does not hold for non-claude families. If someone wants it tight, they could skip the refusal read when `families.resolve(leaf.family).stream_format != "claude-stream-json"`. I am noting this, not routing it back to Do: the brief scopes the defect to claude leaves.
- `leaves.py:4211-4217` (simplification): the two `dead` branches build almost the same message, and only the opening clause differs (`empty_reason` vs "the leaf failed"). One branch with a chosen prefix would remove the duplicated sentence. Cosmetic.
- `leaves.py:767` (style): the reset is duck-typed (any `on_event` with a `reset` attribute gets it called). Today only `_BashSandboxProbe` is passed, so this is correct. The comment at `:764-766` says what the hook is for.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] Validation — fitness-to-purpose — Decide whether offline replay is sufficient for operator-facing host-failure guidance — the actual vendor CLI and restricted-host topology were not exercised, so evidence rests on a subprocess stand-in and recorded/synthetic vendor outputs; `template/tests/test_driver_slice.py:1257`, `template/tests/fixtures/README.md:286` and `:322`.
- [x] An ANSI-coloured refusal that arrives only on stderr is missed at all three sites. `leaves.py:4086` lets only spaces/tabs, `Error: ` or `❌ ` come before the phrase. I replayed it through the test class's own `_run_site`: stderr `"\x1b[31mError: sandbox required but unavailable: bwrap not installed\x1b[39m\n"`, rc 1, no stream. Result: `infra-empty` after 3 attempts at review, advisory and plan-review. `"\x1b[31m❌ Sandbox Error: init failed\x1b[39m\n"` gives the same result. At the plan-review site this is a regression: `main`'s `^.*(…).*$` matched it. The child inherits the operator's environment (`leaves.py:644`), so a `FORCE_COLOR=1` there could colour the CLI's stderr. This shape is not observed: the pinned stderr fixture has no escape codes. The observed both-channels refusal still lands through the stream report, which carries none. A human should decide whether to guard against this unobserved shape. If yes, the fix is small: strip `\x1b\[[0-9;]*m` before matching in `_sandbox_refusal` (`leaves.py:4177-4181`), and add a row.
- [x] At the Check sites, the `sandbox-empty` text can misstate how the harness set up the sandbox. The placeholder says "The harness runs this leaf under a sandbox that must refuse rather than run unconfined (`failIfUnavailable`)" (`leaves.py:3492-3494`). The SUMMARY label says "the vendor sandbox it was seeded with" (`assemble.py:191-192`). Plan review always seeds that setting (`leaves.py:3277-3278`). The Check sites seed `enabled`/`failIfUnavailable` only when `[leaves.sandbox] unsandboxed_commands` is set (`leaves.py:3179-3194`); otherwise the leaf runs under the operator's own sandbox settings.
- [x] **The `\A` "whole result" rule would stop the real observed failure from being detected.** The brief's scope says: "count a `bwrap:` / `apply-seccomp:` result only when it is the whole result (the `_SANDBOX_HELPER_ERROR_RE` `\A` form)". But the vendor's own observed Bash result is not the bare helper line. It is `"Exit code 1\napply-seccomp: write /proc/self/setgroups …"` (`template/tests/fixtures/claude_sandbox_cannot_start.stream.jsonl:2`, and the comment at `template/src/pdca_harness/leaves.py:4043-4046`; this very run's Bash error has the same shape). A `\A(?:apply-seccomp|bwrap): …` anchor does not match that string. So the change would turn the plan-review site's existing `claude_sandbox_cannot_start` tests red (`test_plan_advisory.py:264,300,316`) and break criterion (2) on real hosts. Criterion (2) also describes the fixture as "helper error as the whole result", which is a shape the CLI was never seen to produce. The brief should say exactly which grammar is allowed, e.g. an optional `Exit code N\n` line followed by one helper line and nothing else, and should require the existing observed fixture as the positive case.
- [x] **The scope contradicts itself about the plan-review site.** The brief puts "the plan-review site's own classification" out of scope, and criterion (4) says the plan-review site's "behaviour is unchanged". Yet every classification edge in scope edits code that site already uses:
- [x] **"Judge only the final attempt's output" (case 3d) is a second change to the shared probe, and the brief doesn't name the mechanism.** The plan-review site creates one `_BashSandboxProbe` (`leaves.py:4178`) and passes it as `on_event` through `_LeafHarvest.run` → `_invoke_leaf_resilient`. That loop re-invokes the leaf up to `attempts=3` times (`:714`, `:764-766`) and never resets the probe. `ran`/`errors` (`:4095-4096`) therefore pile up across attempts. Meeting (3d) needs a per-attempt reset hook in the retry loop or in `_LeafHarvest`, which is a change to the retry/harvest owner (#541) on top of "pass `explain=`", and it changes plan-review behaviour again. The brief should name that change and its test. Otherwise Do will find it mid-build and Check will have no criterion for it.
- [x] **Anchoring the refusal regex at line start drops a refusal form the code already documents.** The comment at `leaves.py:4056-4058` records the CLI's startup-failure text as `❌ Sandbox Error: ${…}`. That text starts with an emoji, so "anchor … to the CLI's own line start" would no longer match it. The brief neither keeps that form nor drops it on purpose, and none of its criteria test it. Its own observed refusal `result` event (`claude_sandbox_refused.stream.jsonl:1`) also carries the phrase inside a JSON `errors` array. Whether that still matches at a line start depends on how #506's stream report renders it. The brief should say which channels (stderr line, rendered `errors`) must match after anchoring, and pin both with the existing fixture.
- [x] **Wiring `explain=` alone cannot satisfy criterion (2).** The brief's in-scope line is "pass the shared sandbox account as `explain=` at both Check sites". But neither Check site passes a probe: `_run_review_sandboxed` calls `.run(…)` with no `on_event` (`leaves.py:3349-3360`), and neither does `_run_advisory_sandboxed` (`:3749-3755`). Without one, `sandbox_start_failure()` can never fire. The brief should list "create a `_BashSandboxProbe` per site and pass it as `on_event`" as part of the fix. Separately, the plan-review site's post-harvest `_note_bash_unavailable` (`:4215-4217`) has no Check-site equivalent. The brief should say explicitly whether that is out of scope, so it doesn't get added as a quiet extra.
- [x] **The tracker record isn't in the bundle, so the problem statement can't be checked against the thread.** This sandbox has no `notes.json`, no `sources/` and no `dependency-state.json`; only `brief.md` was supplied. The brief leans on thread history it doesn't quote ("classification edges found in #916 rounds 1–4", "#935 appends there", "#936 conflicts … at the two Check spawn sites"). It also points Do at prior attempts under `/home/eddie/pdca/pdca-pdca-0.59/results/issue_916/…`, which is outside the target and probably outside what a sandboxed Do/Check leaf is granted. The edge cases those rounds found should be copied into the brief (they are the basis of criterion 3), not left behind a path. Also, the #936 conflict at both spawn sites is mentioned only as an ordering note, not as a `Depends on`/`Stacks on`. Someone needs to decide which of the two lands first at `leaves.py:3343` and `:3744`.
- [x] T5 Judgment — Confirm prior-art coverage by all three affected file paths across merged history and closed/rejected work — the supplied target has one synthetic base and no remote, so the brief's #563/#585 and no-closed-unmerged claims remain unconfirmed; review-prior-art.log:1, brief.md:12.
- [x] **At the Check sites, the `sandbox-empty` placeholder can claim a seed the harness never wrote.** This patch is what sends Check-site runs into the `_FAIL_SANDBOX` prose (`leaves.py:3491-3499`: "The harness runs this leaf under a sandbox that must refuse rather than run unconfined (`failIfUnavailable`)") and the §6 label (`assemble.py:191`: "the vendor sandbox it was seeded with"). At the Check sites, `_seed_sandbox_settings` writes `enabled` / `failIfUnavailable` only when `[leaves.sandbox] unsandboxed_commands` is set (`leaves.py:3179-3194`). That setting defaults to empty (`config.py:233`). Concrete case:
- [x] T5 Judgment — Confirm prior art by all three affected paths across merged history and closed/rejected work — the target has one synthetic base commit and no remote, so the brief’s claims about #563/#585 and closed-unmerged work cannot be independently established from this bundle (`review-evidence/target-audit.log:4`, `brief.md:12`; `template/src/pdca_harness/leaves.py:4170`, `template/tests/test_driver_slice.py:1242`, `template/tests/fixtures/README.md:334`).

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
- By / date: Eduard Ralph / 2026-11-09

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 6 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- Follow-up (human, sign-off #934): if the sandbox-failure check recognises nothing (vendor wording changed, colour codes, new helper prefix), the leaf must still surface an explicit error with the raw vendor output, not fall back silently to infra-empty/human-empty.
- Follow-up (human, sign-off #934, §6 item B): strip ANSI colour codes (e.g. `\x1b\[[0-9;]*m`) before matching in `_sandbox_refusal` (leaves.py:4177-4181) and add a test row; a coloured stderr-only refusal is missed at all three sites and regressed at plan-review vs main.
- Follow-up (human, sign-off #934, §6 item C): the Check-site sandbox-empty text (leaves.py:3492-3494, assemble.py:191-192) claims a harness-seeded `failIfUnavailable` sandbox that the Check sites only seed when `unsandboxed_commands` is set; fix the wording with #935/#936 seeding or the #917 posture record.
