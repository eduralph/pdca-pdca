# Build notes — issue 1043 / check-leaves-concurrent

Target: eduralph/pdca-harness @ `main` (`a67a0a1`). All `path:line` below are on the patched
worktree (`$PDCA_WORKTREE`), which is `a67a0a1` + `patch.diff`.

## What the patch does

One knob, one runner, a cancellation path, and a doctor row. This follows the brief's Design
§1–§7 and ports getwyrd/wyrd-pdca `842be33`, adding the two pieces that version lacks: lane and
context propagation (d) and the line prefix (f).

| Piece | Where | Notes |
|---|---|---|
| Knob parse | `template/src/pdca_harness/config.py:64` (`check_leaf_concurrency_value`), field `config.py:477`, load `config.py:790`, ctor `config.py:967` | Accepts exactly a non-bool `int >= 0`, or the string `"all"` (→ 0). Anything else gets one stderr note and becomes 1. Parsed next to `lanes`. No env override. |
| Runner | `leaves.py:9932` `run_check_leaves` | Width 1, or a round collapsed to 1, goes straight to today's two calls: `run_review`, then `run_advisory_leaves` (`leaves.py:9956-9974`). Width > 1: the job list is built on the calling thread and handed to `_run_pooled` (`leaves.py:9977`). |
| Job list / selection | `leaves.py:9857` `_CheckJob`, `:9885` `_advisory_jobs`, `:9866` `_advisory_done`, `:9873` `_run_advisory` | `run_advisory_leaves` (`leaves.py:9838`) now iterates `_advisory_jobs`, so there is a single source of truth for selection. Same order and same lazy `only_missing` check as before. |
| Width + collapse | `leaves.py:9902` `_check_leaf_width` | Width is `min(k, n)`, with `0` meaning all. It collapses to 1 for an interactive leaf or for duplicate ids, with one stderr note each. |
| Pool | `leaves.py:9977-10016` | Before fan-out: rubric snapshot `:9988`, memory-cap decision pre-resolved `:9991`. Each worker runs `lane.set_current(slot)` `:9998` inside `contextvars.copy_context().run` `:10009` and `progress.cancel_scope`. On the first exception or Ctrl-C: `cancel.set()`, cancel pending futures, wait for started ones, re-raise (`:10012-10017`). |
| Driver call sites | `driver.py:118` (BUILT), `driver.py:190` (CHECKED resume) | The BUILT site keeps its "advisory reviewers (N)…" line via `before_advisory`. The `driver.py:120-131` comment and the `_resume_interrupted_check` docstring are updated (brief: Supersedes). |
| Cancel scope | `progress.py:35` `Cancelled(BaseException)`, `:54` `_CANCEL_POLL = 1.0`, `:58` `cancel_scope`, `:75` `current_cancel`, `:81` `raise_if_cancelled` | Thread-local, holding `(event, prefix)`. |
| `run_with_heartbeat` | scope read once on the caller's thread `progress.py:289`; sessionize under scope `:315`; tee prefix `:397`; ≤1 s poll `:444`; heartbeat prefix `:471`; join/close on unwind `:480-489` | Outside a scope `cancel is None` and `prefix == ""`, so every new branch is inert and width 1 stays byte-identical. |
| Retry loop | `leaves.py:1139` (check before each attempt), `leaves.py:1185-1189` (backoff waits on the event) | The no-scope path still calls `time.sleep(delay)` through the `leaves.time` seam that existing tests patch. |
| Doctor row | `doctor.py:490` `_host_ram`, `:501` `_cap_bytes`, `:510` `_check_leaf_budget` (returns None at width 1, `:524`), row `doctor.py:1180` | Counts the command-mode reviewer and every command advisory (or the largest one under vendor-complement). A leaf counts as capped only if `leaves._memory_cap_prefix` is non-empty. |
| Docs | `template/pdca.toml.jinja:326-342` (commented, after `leaf_memory_max`, away from `lanes`); `docs/09-configuration-reference.md:67` | Includes a worked 3 × 16G × 2 example. |

## Things tried and ruled out

1. **The sequential path iterated the pre-built job list.** My first cut ran collapsed and
   width-1 rounds by looping over `_CheckJob`s. The full driver suite caught it:
   `test_autoiterate.DefersHumanFindings.test_a_review_or_gate_that_recovered_needs_no_clearing_at_handover`
   failed in 4 subcases. That test patches `leaves.run_advisory_leaves`
   (`template/tests/test_autoiterate.py:749-750`) as the driver's advisory seam, and the job
   loop bypassed it, so the stub advisory ran. Fix: every sequential round goes through
   `run_review` + `run_advisory_leaves` (`leaves.py:9969-9974`), which is today's call
   sequence. That makes width 1 byte-identical by construction.
   Cost of the fix: in a round that is opted in but collapsed (interactive reviewer, duplicate
   ids, a single selected leaf), `_advisory_applies` + `_select_advisory` run twice: once
   to count the jobs, once inside `run_advisory_leaves`. Selection is a pure function of
   `brief.md`, `loop-telemetry.json` and the config. Its one side effect is the decorrelation
   note, which gets unlinked and rewritten with the same bytes, so the leaves selected are the
   same. The only visible difference is that an invalid advisory `memory_max` prints its
   config note twice in that collapsed round. The alternative, two sequential code paths (the
   job loop for collapsed rounds and the legacy calls for width 1), is about 7 more lines and leaves
   two places that must agree on order and the `before_advisory` timing.
2. **Downstream's sessionize rule.** wyrd-pdca adds `tee_stderr` to the sessionize condition
   unconditionally (842be33 `progress.py:265`). I rejected that because the brief says
   "At width 1, the sessionize rule is unchanged". It would move `generic`/`gemini` leaves
   out of the terminal's foreground group even in sequential mode, which changes today's
   Ctrl-C behaviour. Here, sessionizing is tied to `cancel is not None` (`progress.py:315`).
3. **Downstream's knob parse.** It uses `int(driver_cfg.get(...))`, which accepts `true` (→1),
   `false` (→0, meaning all) and `"2"`. The brief explicitly rejects bools and `"2"`, so
   `check_leaf_concurrency_value` type-checks instead (`config.py:64-81`).
4. **Thread safety of the `_MEMORY_CAP_DECISION` cache.** Two workers probing one bound at
   the same time could get different answers, leaving one leaf bounded and its sibling not.
   That is the unattributable state that #420's per-run cache exists to rule out. I rejected
   adding a lock in `_memory_cap_prefix`: about 4 lines (a module `threading.Lock` plus a
   `with` around the check-and-set), and it touches the memory-cap code, which the brief puts
   out of scope. Instead I pre-resolve on the calling thread before fan-out (3 lines,
   `leaves.py:9989-9991`). The decision is then made once, as before, and
   `_memory_cap_prefix` is unchanged.
5. **Where the cancel check sits in `_invoke_leaf_resilient`.** It runs at the top of each
   attempt, after the stale-log unlink. If it ran before the unlink, a stale SETTLED log from
   an earlier round could survive a leaf cancelled before it spawned, and that leaf would read
   as "ran and failed", breaking the invariant. Unlinking first means a pre-spawn cancel
   leaves "no artifact, no settled log", so #369 re-runs the leaf.
6. **Doctor at width 1.** Initially the row's helper read every advisory spec (via
   `_advisory_leaf`, which can print a `memory_max` note) before deciding it had no row to
   print. Moving the `requested == 1` early return first (`doctor.py:524`) keeps both stdout
   and stderr byte-identical for instances that never opted in.
7. **Doctor counting simplifications, all conservative upper bounds.** It does not model the
   interactive-reviewer or duplicate-id collapse; those leaves are counted as if concurrent.
   An `"infinity"` bound counts as uncapped.

## Width-1 byte-identity argument

With the default, `check_leaf_concurrency_value(1) != 1` is False (`leaves.py:9957-9958`),
so `run_check_leaves` runs `run_review(d, cfg)` and then, iff `cfg.advisory_leaves`, the
driver's `_say` line and `run_advisory_leaves(d, cfg, only_missing=resume)`. That is exactly
the old `driver.py:115-118` and `:185-187` sequence. No thread is created and no scope is set,
so in `run_with_heartbeat` `cancel is None` and `prefix == ""`. Every added branch is either
skipped or concatenates `""`. In the retry loop, `raise_if_cancelled` is a no-op and the
backoff is the same `time.sleep(delay)`.

## Evidence

- **C4 (instance gate, `pdca-pdca/engine/scripts/run-verify.sh`, run with
  `PDCA_BUNDLE=<this output dir>`):** `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`.
  - Green: `Ran 19 tests … OK`.
  - Red: `Ran 19 tests … FAILED (failures=23)`, with **no ERRORs and no load failure**. Every
    red is an assertion with a named reason. Examples:
    - leg a: "leaf 'reviewer' waited 5s at the rendezvous alone: the Check leaves never overlapped"
    - leg e: "leaf 'sleeper' never started beside 'boom'"
    - leg g: "want one check_leaf_concurrency row, got []"
    - leg f: `'x\n' != '[reviewer] x\n'`
  - I re-ran it after each of the last two edits; the final patch is what was verified.
- **Repeat runs:** the module passed 3/3 consecutive runs (about 3.9 s each).
- **Full offline driver suite** (`cd template && PYTHONPATH=src python3 -m unittest discover -s tests`):
  `Ran 4052`, 1 FAIL + 1 ERROR. Both fail the same way on the unpatched base; I checked by
  reverse-applying the production hunks the way run-verify does:
  - `test_leaf_workspace_admission…test_publisher_gh_finds_no_login_in_the_os_keyring_either`:
    `PermissionError` creating an AF_UNIX socket. The builder sandbox forbids it.
  - `test_leaf_sandbox_install…test_real_installed_copy_nests`: the host-installed bwrap is not
    trusted under the sandbox.
- **Root suite** (render + update-compat, instance venv with copier 9.17.0). Inside the worktree
  it cannot run here: the sandbox puts unreadable placeholder files (`.mcp.json`, `.claude/*`)
  in the worktree root, and the render tests' `copytree` fails on them. I ran it from a clean
  copy of the tree (`git ls-files` + the new test) under `$TMPDIR`:
  - `test_update_compat`: passed.
  - `test_render_cli_name`: **caught a real defect**. My `pdca.toml.jinja` text said a bare
    "`pdca doctor`". Fixed to "`{{ cli_name }} doctor`" (`pdca.toml.jinja:339`); it passes now.
  - `test_render_then_slice`: fails, **identically on an untouched `git archive HEAD` copy of
    base**. The inner suite shows the same two environmental failures as above, plus
    `test_flow_slice.CliSurface.test_no_pdca_toml_is_clean_error_not_traceback` (rc 0 ≠ 2 when
    run inside the rendered tree under `$TMPDIR`). Base ran 4033 tests and the patch 4052; the
    difference is exactly my 19.
  - Check's T3 gate runs outside my sandbox and should see the render suite as it really is.
- **T2 docs** (`engine/scripts/run-docs-check.sh`): `docs lint clean, site render + link audit clean`.
- **Commit hooks:** the target's `.pre-commit-config.yaml` holds only the secret guard
  (gitleaks + forbid machine-local files). The patch has no credentials and no machine-local
  files. No formatter or linter is configured. Added lines stay ≤ 100 columns, except one
  Markdown table row in `docs/09`; every row in that table is one long line.

## Refuting my own test

- **(a) Genuine red? Yes.** The red leg is `run-verify.sh`'s own reverse-apply of the
  production hunks, with the tests kept: 23 failures, 0 errors, module loaded. The test
  imports only pre-existing modules (`doctor, driver, lane, leaves, progress, state`,
  `config.Config/LeafConfig`). It sets the knob with `setattr`, or through `Config.load` from
  a `pdca.toml`.
- **(b) Production path? Yes.** Every leg except (g) and the knob test drives
  `driver.advance` from a real BUILT bundle (toy brief + `patch.diff`, real
  `gates.run_gates`) through the production `run_check_leaves` and `_run_pooled`. Only the
  model-spawn seams `leaves._run_review_sandboxed` / `_run_advisory_sandboxed` are patched.
  Leg (e)'s sleeper goes through the real `leaves._invoke_leaf_resilient` → `_invoke` →
  `progress.run_with_heartbeat`, with
  `LeafConfig(mode="command", family="generic", argv=["sh","-c","sleep 30"])` and
  `error_log=leaves.advisory_error_log(d, "sleeper")`. Leg (f) calls the real
  `progress.run_with_heartbeat`. Leg (g) calls the real `doctor.run`, with only the host
  probe `leaves._resolve_memory_cap` patched and `_MEMORY_CAP_DECISION` cleared around it.
  The resume half of (e) runs the real CHECKED `advance`, including `assemble_summary`.
- **(c) Does the fixture include the fault? Yes.**
  - Leg (e) spawns a real stream-less child. Its pid is captured by wrapping
    `subprocess.Popen` for that exact argv. A real sibling raises once that child exists.
  - The leg then asserts four things: the child was reaped; its process **group** is gone
    (`os.killpg(pid, 0)` → `ProcessLookupError`); `advance` re-raised the original
    `RuntimeError("boom")` < 5 s after the raise; and no leaf's error log is SETTLED.
  - The resume half re-runs exactly `{boom, sleeper}`.
  - Leg (a) uses a real N-party `threading.Barrier`, which only passes if all leaves are in
    flight together.
  - Leg (b) uses a 2-party barrier with an in-flight counter, so both "≤ k" and "k reached"
    are measured.
  - Order note: in leg (e) "boom" is configured before "sleeper", so run in order, boom waits
    5 s for a sleeper that never starts. The red therefore costs about 5 s, not 30.

## Not done, by design (brief: out of scope)

Plan-beat advisory leaves; concurrency between gates and leaves; the close and
dependency-halt paths; a run-wide Ctrl-C cancel across lane threads when `lanes > 1` (today's
lane behaviour is kept); an env override; this instance's own `pdca.toml`.

## For the human at sign-off

- Open question carried from the brief: the `[<id>] ` prefix is width > 1 only, so default
  output is unchanged. You may want it always on.
- Hands-on check worth doing once (not headless-testable against a real vendor CLI). On an
  instance with a command reviewer and ≥ 2 command advisories, set
  `[driver] check_leaf_concurrency = 0` and `lanes = 1`, then `pdca run <id>` from BUILT:
  1. Confirm the `leaves: … running N Check leaves, N at a time` line and `[<id>]`-prefixed
     heartbeats.
  2. Press Ctrl-C mid-round. Confirm no leaf child survives (`pgrep -f claude`) and no
     `check-*.error.log` reads SETTLED.
  3. `pdca run <id>` again. Only the unfinished leaves should re-run.
  4. `pdca doctor` should show the "Check leaf memory budget" row.
- Housekeeping, so nothing surprises you:
  - Early on I ran a `mkdir` that left an **empty** directory `.pdca-scratch/` in the worktree
    root. Git does not track empty directories, so it is not in the patch, and I did not
    remove it (cleanup is the harness's).
  - My scratch logs and the two clean tree copies used for the root suite are under the
    sandbox `$TMPDIR` (`/tmp/claude-1000/{suite-green*.log,c4*.log,render*.log,rootcopy,basecopy}`).
  - One command I ran contained a stray `rm -f /dev/null 2>/dev/null`. I verified afterwards
    that `/dev/null` is still the character device (the sandbox denies unlinking in `/dev`),
    so it had no effect. Recording it for honesty.
