## Summary
**User impact:** On a host where the vendor's sandbox can't start (for example bubblewrap
is missing, or Ubuntu 24.04 blocks the user namespaces it needs), the Check review and the
Check advisory reviews are reported as failed reviews. The operator is pointed at the
review, or told to retry, when the real fix is on the host. Only the plan review already
said "the sandbox could not start".

This PR makes the Check reviewer and every Check advisory leaf report that case the same
way the plan review does, as `sandbox-empty`. It also tightens the shared rules, so a
healthy run whose output only mentions the sandbox error is not misreported as one.

Reported in [#934](https://github.com/eduralph/pdca-harness/issues/934).

## What to look at
- One shared rule now decides "the sandbox could not start" for all three sandboxed
  reviews (plan review, Check review, Check advisory). Before, the plan review had its own
  copy and the two Check reviews had none.
- The rule only trusts the vendor's own evidence: the CLI refusing before it ever reached
  the model, or every shell command dying in the sandbox's startup. A run that got as far as
  a model reply is never filed as a sandbox failure, whatever its text says.
- Retries: only the last attempt counts. An earlier dead attempt no longer decides how a
  later, healthy one is filed, and the other way round.
- To try it: from `template/`, run
  `PYTHONPATH=src python3 -m unittest tests.test_driver_slice.CheckLeafSandboxRefusal`.
  It replays the recorded vendor output (CLI refused; sandbox could not start) through all
  three review entry points, plus a table of look-alike runs that must not be filed as
  sandbox failures.

**Behaviour change at the plan review, on purpose.** It now uses the same stricter rule. On
`main` it filed some healthy-but-failed runs as `sandbox-empty` (for example a failed run
whose closing text quotes the refusal phrase, or a project test that prints a `bwrap:` line).
Those now keep their normal class.

## Root cause
The sandbox-startup reading lived inside `_run_plan_advisory_sandboxed` as a local closure,
and the two Check spawn sites passed no `explain=` to `_LeafHarvest` and no stream observer
as `on_event`, so they could never see the evidence. The reading was also loose: both regexes
matched their phrase anywhere on any line, and the Bash observer kept its counts across the
up-to-3 retries in `_invoke_leaf_resilient`.

## Fix
`template/src/pdca_harness/leaves.py` (all line numbers on `main` with this patch applied;
the touched files are unchanged on `main` since the base this was built on):
- `_sandbox_account(bash, empty_reason)` (`:4184-4229`) is the closure lifted out to module
  level. Order on a failed run: every Bash call dead at sandbox startup → `sandbox-empty`;
  else any turn in the stream → keep the generic class (`:4221-4222`); else read the output
  for the CLI's refusal line.
- `_run_review_sandboxed` and `_run_advisory_sandboxed` create a `_BashSandboxProbe`, pass
  it as `on_event`, and pass `_sandbox_account(...)` as `explain=` (`:3359`, `:3370`,
  `:3762`, `:3769`). The plan-review site uses the same helper (`:4290`).
- `_BashSandboxProbe` counts `turns` (`assistant` events, `:4148-4149`) and gains `reset()`
  (`:4136-4145`). `_invoke_leaf_resilient` calls `reset()` on its `on_event` hook, when it
  has one, before each attempt (`:764-771`).
- `_SANDBOX_HELPER_ERROR_RE` (`:4069-4070`) now has to match the whole Bash result: an
  optional `Exit code N` line, then one `bwrap:` / `apply-seccomp:` line, then at most a
  newline. `_SANDBOX_REFUSAL_RE` (`:4086-4089`) needs the phrase to open a line, after
  optional whitespace, `Error: ` or `❌ `.
- `template/tests/fixtures/README.md:336-343` describes the exact shapes. No fixture files
  were added.

## Verification
- **Claim:** a CLI that refuses to start without its sandbox is filed `sandbox-empty` at the
  Check reviewer and the Check advisory, from stderr alone, from the stream alone, or both.
  The startup-failure form `❌ Sandbox Error: …` counts too.
  - **Checked:** `leaves.py:4086-4089` (anchor), `:4223-4227` (the read), wired at `:3359`
    and `:3762`. Rows in `_refusals`, `template/tests/test_driver_slice.py:1370`, replay
    `tests/fixtures/claude_sandbox_refused.*` three ways.
- **Claim:** every Bash call dying at sandbox startup is `sandbox-empty`, whether the CLI
  exits 0 or non-zero.
  - **Checked:** `leaves.py:4069-4070`, `:4209-4217`. Replays the recorded
    `tests/fixtures/claude_sandbox_cannot_start.stream.jsonl` at both Check sites.
- **Claim:** look-alike runs keep the class they have on `main`. These are a Bash call that
  ran and was followed by a result quoting the phrase, a failing test run, a `bwrap:` line
  inside longer output, a run with only a Read or only text whose closing text opens with
  the phrase, and retries in either order.
  - **Checked:** `_not_refusals`, `test_driver_slice.py:1417`. All 15 rows pass at both
    Check sites before and after the fix.
- **Claim:** the plan review reads the same rule, and its existing sandbox tests stay green.
  - **Checked:** `test_driver_slice.py:1530` runs both tables through the plan-review site.
    `tests/test_plan_advisory.py` is unchanged and passes.
- **Claim:** a probe passed as `on_event` starts each retry empty.
  - **Checked:** `test_driver_slice.py:1537`, a unit test on `_invoke_leaf_resilient`.
- **Test:** `template/tests/test_driver_slice.py`, class `CheckLeafSandboxRefusal` (`:1242`).
  With the `leaves.py` changes reverted and the tests kept: 87 tests, 34 failures, 0 errors
  (the defect at both Check sites, the retry state piling up, and the plan-review rows `main`
  gets wrong). With the fix: 87 tests OK. Full offline suite
  (`PYTHONPATH=src python3 -m unittest discover -s tests` from `template/`): 2958 tests OK,
  2 skipped. Removing each rule on its own (refusal anchor, turn rule, whole-result rule,
  per-attempt reset, each site's wiring) makes at least one row fail.

**Not covered, known and left for follow-ups:**
- A refusal that arrives only on stderr *and* wrapped in ANSI colour codes is not
  recognised. This form has not been seen: the recorded output has no colour codes, and the
  stream copy of the refusal has none either. At the plan review, `main`'s looser rule did
  match it.
- At the Check sites, the `sandbox-empty` text says the harness set the sandbox to refuse
  rather than run unconfined. The Check sites only write that setting when
  `[leaves.sandbox] unsandboxed_commands` is set. The class is right, but the wording can
  claim a setting that was never written. That belongs with the sandbox-seeding work.
- Testing replays recorded and hand-built vendor output through a stand-in CLI. It was not
  run against a live restricted host.

Fixes #934
