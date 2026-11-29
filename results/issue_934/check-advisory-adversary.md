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
