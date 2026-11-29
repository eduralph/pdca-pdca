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
