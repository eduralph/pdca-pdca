# Build notes — issue 1060 / gates-overall-unverifiable-rollup (iteration 4)

Target: `eduralph/pdca-harness @ main` (`7bd3061`), in worktree `pdca-harness.pdca-wt-l0`.
Line numbers are **post-patch** on that tree unless marked "main".

## What this iteration is

- **Starting point.** The iteration-3 patch (`iteration-v3/patch.diff`). Round 3 found no code
  defect: the adversary's verdict was "not refuted", the code review was "clean on both lenses",
  and C4 passed. Every production hunk that carries behaviour is byte-identical to v3: the rollup,
  the CLI exit, the `_fold_lines` scan, both `red` consumers and `revalidate`.
- **The round-3 rebuild item was T3 only.** Both suites failed, on this host and on base alike.
  This round:
  1. **T3 (below).** I re-ran the full T3 runner on base and on the final patch bytes. The
     failure sets are identical. I also named the cause and the runner that can confirm green.
     The confirmation itself stays with the human: this host cannot produce a green T3 for any
     patch.
  2. **Records.** I closed the two round-3 P3 notes about records: an ambiguous "it" in
     `docs/05-check.md`, and the `regate_between_waves` blurbs that named only the red stop
     (5 places). These are comment and doc lines only.
- **Budget.** The auto-iterate budget is spent: `max_auto_iters = 3` (pdca-pdca `pdca.toml:52`)
  and `auto-iterate.json` reads `{"count": 3}`. So this round's Check goes to the human, not to
  another rebuild.

## Carry-forward, iteration 3: T3 runtime

The project's own T3 runner, `./engine/scripts/run-suite.sh`, run from the instance root with
`PDCA_WORKTREE` set, ran both ways on this host this round:

| Tree | Root suite (`tests/`) | Driver suite (`template/tests`) | Failing test |
|---|---|---|---|
| **base** `7bd3061` (patch reverse-applied; `git diff --quiet 7bd3061` held) | 52 tests, `FAILED (failures=1)`: `test_render_then_slice`, because its rendered driver suite (`Ran 3778`, `failures=1, skipped=30`) hit the test in the last column | `Ran 3778 tests`, `FAILED (failures=1, skipped=4)` | `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets` (`family='claude', interactive=True`), `AssertionError: Lists differ: ['PATH'] != []` |
| **patch** (final bytes) | 52 tests, `FAILED (failures=1)`: `test_render_then_slice`, same cause (rendered: `Ran 3809`, `failures=1, skipped=30`) | `Ran 3809 tests`, `FAILED (failures=1, skipped=4)` | the same test, the same assertion |

**Delta: +31 tests (the new module), 0 new failures, 0 failures fixed.** Durations: base 351 s,
patch 355 s. Every module that imports or mocks the changed code is green in both suites:
`gates`, `flow`, `revalidate`, `cli`, `config`, plus the host-CI, progress and deferred modules.

**Root cause.** It is pre-existing and comes from the host. It is not in this slice.
- `leaves.run_publish` asks the leaf's git its version with `leaf_env`
  (`_publisher_git_refusal(leaf_env, workdir)`, `template/src/pdca_harness/leaves.py:10259`).
- `_invoke` later passes a claude leaf's env through `_with_sandbox_bin` (`leaves.py:840`).
  `sandbox_path()` (`leaves.py:716`) then puts `SANDBOX_BIN_DIR`
  (`/usr/local/lib/pdca-harness/sandbox-bin`, `leaves.py:659`) first on `PATH`.
- This only happens when `sandbox_bin_dir()` (`leaves.py:688`) trusts that directory. On this
  host it does: the directory is `root root 755` and holds only `bwrap`, and
  `cmp /usr/local/lib/pdca-harness/sandbox-bin/bwrap /usr/bin/bwrap` succeeds. So the probe's
  `PATH` differs from the leaf's.
- On a runner without the installed sandbox, `sandbox_bin_dir()` is None and the test passes.
  That matches the round-3 reviewer's "passed locally on base and patch".
- `leaves.py` is untouched by this patch (`git diff --quiet 7bd3061 -- …/leaves.py`).

**The other half of the finding** is the "installed Bubblewrap trust failure",
`test_leaf_sandbox_install.py:1299` (`test_real_installed_copy_nests`). It did **not** fail on
this host in either run. It is an optional real-host cell (`skipUnless … os.path.exists(_COPY)`)
that the reviewer's nested sandbox fails. That comes from the reviewer's environment and is
unrelated to this patch.

**Why not fixed here.**
- The fix is a `leaves.py` (publisher admission) change, or a test-isolation change in
  `test_leaf_workspace_admission.py`. That is a different invariant.
- The brief's Ordering note keeps this slice out of `leaves.py`, the file the wave-0 siblings
  1066 / 1089 / 918 edit.
- The brief allows no existing-test edit beyond the five pins.
- The rubric settles an out-of-scope real finding with an issue reference, not an in-PR fix.

**Why I raise no external-dependency marker** (the builder's declared-dependency line).
- Nothing is missing. The host has something extra installed, and the fix is fully exercised
  here: C4 is green and every touched suite is green.
- Under `dependency_halt = true` (pdca-pdca `pdca.toml:122-128`), the marker resolves to a doctor
  row. If that row is confirmed, it takes the "fast path to sign-off" and skips the full Check of a
  patch that deserves one. No doctor row would resolve "a representative runner", so the marker
  would only add a "refutation" to §6.
- The reviewer's T3 NEEDS-HUMAN item already carries this to the human.

**For the human at sign-off: how to clear T3.** Use a runner without
`/usr/local/lib/pdca-harness/sandbox-bin` that has full tags.
- The draft PR's own `render-check.yml` job is one: `ubuntu-latest`, `fetch-depth: 0`. It runs
  `python -m tests.run_root_suite tests.test_render_and_run -v`, which renders the template and runs
  the whole rendered driver suite, plus `tests.test_update_compat`.
- Or run INTEGRATION §3's two commands on such a host:
  - `python3 -m unittest discover -s tests`;
  - `cd template && PYTHONPATH=src python3 -m unittest discover -s tests`.
- Expected result: both green.

**Proposed follow-up issue** (carried from v3, still open): "The publisher git check
(`leaves.py:10259`) asks git with a `PATH` that lacks the #950 sandbox-bin dir a claude leaf gets
(`leaves.py:840`). As a result, `test_publisher_git_check_asks_with_the_environment_the_leaf_gets`
fails on every host with the leaf sandbox installed, and T3 is red there for every bundle."

**Act candidate.** Auto-iterate sent a T3 NEEDS-HUMAN that reproduces on base ("confirm on a
representative runner") back to Do three times. No rebuild can satisfy that item.

## Refinements this round (comment and doc lines only)

| Record | Was | Now |
|---|---|---|
| `docs/05-check.md:542-543` | "Any advisory row can fail without touching it." After v3's inserted sentence, "it" read as the flow's re-gate (round-3 adversary, P3). | "… without touching `Overall (gating)`." |
| `template/pdca.toml.jinja:228-229` | The re-gate option "stops the run" on a red combination only (round-3 adversary, P3: "incomplete"). | "…, and so does a re-gate that reaches no verdict (a gating row unverifiable, #1060)". Lines 230-232 are unchanged, so the edit is 3 lines away from the `regate_between_waves =` value line (`:233`). `copier update`'s three-way merge therefore cannot conflict with an instance that flipped that value. |
| `template/src/pdca_harness/config.py:420-422` | same | "…, as does a re-gate that reaches no verdict (#1060)." |
| `template/src/pdca_harness/gates.py:246-248` (`run_integration` docstring) | A red result "means the caller STOPs" | "…, and so does one with no verdict (``overall`` ``unverifiable``, #1060)." |
| `template/PCDA/quality-cycle/08-glossary.md:305-308` (`regate_between_waves`) | a red combination STOPs the run | "…, as does a re-gate that reaches no verdict" |
| `template/PCDA/quality-cycle/09-parallel-lanes.md:73` | same | adds "So does a re-gate that reaches no verdict (a gating row `unverifiable`, #1060): nothing checked that tip, so no wave builds on it." |

**Checked and left as they are.**
- `docs/design/proposals/accepted/0007-moving-main-base-policy.md:103` is immutable: accepted
  proposals are guarded by `docs-immutability.yml`.
- `docs/09-configuration-reference.md:59` says what the option runs, not what stops the run.
- The tests' docstrings `test_regate.py:4` and `test_merge.py:1227` still describe what those
  tests prove.
- The whole v3 sweep still holds:
  - past-tense #329 / #428 history in `gates.py` and `04-validation-tooling.md:67` / `:76`;
  - `run-verify.sh` / `engine/README.md.jinja` "(→ §6 NEEDS-HUMAN, non-gating)". That wording is
    pinned by the existing assertion `template/tests/test_verify_red_leg.py:164` (out of bounds for
    this brief), and `run-verify.sh`'s exit codes are out of scope.
  - `docs/05-check.md:76`'s example, whose `unverifiable` row is non-gating, as the brief notes.

## Round-3 P3 notes I did not take, with the cost shown

- **Carry advice for a no-verdict hold.** `flow.py:2953` uses the `"open"` hint (`flow.py:2354`)
  when the base was not merged in. Sketch of the change:
  ```diff
   _CARRY_HINTS = {
  +    "no_verdict": "find the gating row that reached no verdict (`pdca gates --working-tree` "
  +                  "on {line}), install its tool here or set it `gating = false`, then re-issue",
  @@ _carry_finished
  -                               "line" if took_base else "open") for name in carried})
  +                               "line" if took_base else
  +                               "no_verdict" if red[1] == "unverifiable" else "open")
  +                         for name in carried})
  ```
  That is about 5 production lines and 3 test lines.
  - Cost is not the reason I left it. It is new operator advice the brief does not specify: the
    brief fixes the carry's reason text and keeps the hint selection.
  - The case with the base merged in has no settled answer: is the step to delete the line, to fix
    the tool, or both?
  - The red case already gets the same `"open"` hint on main.
  - The rubric settles a P3 with a follow-up issue. Proposed: "a carry hold whose re-gate reached
    no verdict advises re-opening an already-open PR".
- **A `frozen gating` bit on each revalidation row** (round-3 code review, cosmetic). Sketch:
  ```diff
               "gating": (n or o).get("gating", False),
  +            "old_gating": bool(o and o.get("gating", False)),
  …
  -        "lost_verification": any(r["gating"] and r["old"] == "pass"
  -                                 and r["new"] == "unverifiable"
  -                                 and old_by[k].get("gating", False)
  -                                 for k, r in zip(keys, rows)),
  +        "lost_verification": any(r["gating"] and r["old_gating"] and r["old"] == "pass"
  +                                 and r["new"] == "unverifiable" for r in rows),
  ```
  That is 2 lines fewer in code, but one new key in every row of every `revalidation-<date>.json`
  from now on. That is a persisted-schema change for a gain the reviewer called cosmetic, on
  code it called correct.
- **The `{said}` suffix "… may be red" on a no-verdict hold.** The brief prescribes
  `reached no verdict{said}` verbatim.
- **Exit 77 is automake's SKIP code.** The brief names `gates.UNVERIFIABLE_RC`, the code the
  gates themselves use. GitHub Actions treats 77 as red.

## Items for human judgment (unchanged; not build work)

- **`lost_verification` scope.** Should the row have to be gating when it froze?
  (`revalidate.py:76-84`.)
  - Kept as in v3. It is the only reading that satisfies both iteration 1's C5 finding and leg
    (h)'s fixed line, `**LOST VERIFICATION — a frozen gating PASS is now UNVERIFIABLE.**`. A
    promoted advisory pass froze no gating PASS, so for that row the line would be false.
  - Pinned by `test_a_row_promoted_since_its_advisory_pass_lost_no_gating_pass` and
    `test_a_real_advisory_pass_promoted_then_exiting_77_is_no_lost_gating_pass`.
  - A promoted row still shows as a delta, and `current_overall` says `unverifiable`.
- **T5 prior-art, merged history for `flow.py` / `cli.py`.** Read-only pickaxe on `origin/main`
  (`7bd3061`), for the strings each reader compares on. Each was introduced once and never
  changed since:
  - `flow.py` `.get("overall") == "fail"`: `0a018d8` (2026-06-25, "optional wave integration
    re-gate");
  - `cli.py` `result["overall"] == "fail"`: `36e72c9` (2026-06-04);
  - `gates.py` `"overall": "fail" if gating_fail`: `3ca179a` (2026-06-04, initial);
  - `revalidate.py` `r["old"] == "pass" and r["new"] == "fail"`: `766bacf` (2026-06-12, #11).

  So no merged work already changed the rollup or a reader's comparison. Command:
  `git log --format='%h %ad %s' --date=short origin/main -S'<string>' -- <path>`.
- **Validation, fitness to purpose.** Main only: CI exit 77 makes a repo-scoped gating row that
  cannot run on the runner turn `check-gates.yml` red. This is documented in
  `04-validation-tooling.md:87-97` and `docs/08-command-reference.md:278-282`.

## The whole patch (18 files)

- **`gates.py`**
  - `_finalize` (`:935-951`): the rollup is at `:943-946` (main `:932-933`):
    `fail` if any gating `fail`, else `unverifiable` if any gating `unverifiable`, else `pass`.
    `deferred`, `none`, advisory rows and the empty set are unchanged.
  - `render_md`'s header prints the value as it is (`:1023`).
  - Records reworded:
    - the module docstring (`:49-54`) and its `deferred` paragraph (`:61-65`);
    - the `UNVERIFIABLE_RC` comment (`:85-89`);
    - `run_integration` (`:246-248`);
    - the `_attempt` timeout comment (`:666-669`);
    - the `_finalize` comment (`:936-942`).
- **`cli.py`**
  - `_gates` exits 0 on `pass`, `gates.UNVERIFIABLE_RC` (77, `gates.py:90`) on `unverifiable`,
    and 1 on anything else, so it fails closed (`:1212-1215`; main `:1207`).
  - Docstring `:1188-1193`.
  - `main` returns the value unchanged (`cli.py:479-480`).
- **`flow.py`**
  - `_fold_lines`:
    - annotation `:2205-2207`; the `Returns` paragraph `:2240-2250` (`red` is
      `(target, overall)` or None, and the 3-tuple arity is kept);
    - the ranked scan `:2261-2276`. The first `fail`, or any unreadable value, ends it; the first
      `unverifiable` is remembered and the scan goes on. It runs exactly the re-gates main's
      `next(...)` ran (main `:2252-2256`).
  - Carry (`:2915` → `:2943-2953`): `the re-gate of {line} carrying it reached no verdict{said}`,
    else `… is red{said}`.
  - Wave loop (`:4934` → `:4959-4972`): the brief's exact `UNVERIFIABLE … STOPPING` line, else the
    `FAILED` line as before.
  - Comment and docstring records: `:1165-1168`, `:1375-1377`, `:2759`, `:2765-2768`,
    `:4680-4682`.
- **`revalidate.py`**
  - `lost_verification` `:76-84`.
  - The `render_md` verdict precedence (`:103-107`): REGRESSION, then LOST VERIFICATION, then
    deltas, then no change. The key is read with `.get`.
  - Module docstring `:13-18`.
  - `regression`, `changed` and the exit code are unchanged.
- **`config.py:418-422`, `pdca.toml.jinja:226-232`**: see "Refinements" above.
- **Docs**
  - `docs/05-check.md:536-543`.
  - `docs/08-command-reference.md`: `:23-27` (exit codes), `:278-282` (`pdca gates` 0/1/77; CI
    goes red on 77), `:318-324` (`lost_verification`).
  - `docs/07-crosscutting.md`: `:966-967`, `:1122-1123`, `:1228-1231`, `:1499-1502`.
  - `template/PCDA/quality-cycle/`:
    - `02-cycle-artifacts.md:108`;
    - `04-validation-tooling.md:67`, `:69`, and the new upgrade blockquote at `:87-97`, beside the
      existing one at `:73-85`, as the brief asks;
    - `08-glossary.md:155-157`, `:161-164`, `:305-308`;
    - `09-parallel-lanes.md:73`.
- **Pins** (the brief's five, plus the `GateTimeoutRow` docstring):
  - `test_gates_unverifiable.py:90`, `:97`, `:159` (`:158` on main);
  - `test_host_ci.py:318`;
  - `test_progress.py:414`, docstring `:384-388`.
- **Docstring-only test edits.** No assertion changes, and the brief's limit is on assertions:
  - `test_gates_unverifiable.py:134-136`;
  - `test_gate_deferred.py:22-24`, `:190-191`. These say "the one difference", which this patch
    makes untrue.
- **New test** `template/tests/test_gates_overall_unverifiable.py` (31 tests). Its bundle copy at
  `results/issue_1060/template/tests/` is `cmp`-identical.

## Red → green, through the project's own runner (final bytes)

`PDCA_BUNDLE=… PDCA_WORKTREE=… ./engine/scripts/run-verify.sh`, the gating C4 row, run from the
instance root, printed `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`, rc 0.
Afterwards `git diff 7bd3061 | cmp - patch.diff` held.

| Module | Green | Red (production hunks reverted) |
|---|---|---|
| `test_gate_deferred` (docstrings only) | 19 OK | 19 OK (expected) |
| `test_gates_overall_unverifiable` (new) | 31 OK | `FAILED (failures=22)` |
| `test_gates_unverifiable` | 12 OK | 3 failures (the pins) |
| `test_host_ci` | 22 OK | 1 failure (the pin) |
| `test_progress` | 31 OK | 1 failure (the pin) |

The red leg shows no `ERROR`, no `_FailedTest` and no `KeyError`. Every failure is an assertion.
The legs the brief requires all fail:

| Leg | Failing tests |
|---|---|
| (a) | `test_a_a_…` |
| (e) | `test_e_…` |
| (f) | `test_f_unverifiable_…` (both runners); `test_f_the_ci_re_gate_…_exits_77`, nothing mocked |
| (g) | `test_g_an_unverifiable…`; `test_g_a_failed…`; `test_g_a_later_failure_outranks…`; the real-git `test_g_the_wave_loop_stops…`, which asserts the exact UNVERIFIABLE line with FAILED absent; the real-git `test_g_the_carry_holds…` |
| (h) | `test_h_a_frozen…`; `test_h_a_real_gating_pass…`; `test_h_unverifiable_to_unverifiable…`, whose flag is None on main |

Green on both legs, as controls that pin unchanged behaviour:
- (b), (c), (d), and the none / empty cases;
- fail → 1 and pass → 0;
- re-gate off or dry;
- the FAILED, green and "is red" twins of the consumers.

## Refuting my own test

- **(a) Genuine red? Yes.** `run-verify.sh` reverts the non-test hunks in place and re-runs every
  touched test module. The new module goes `FAILED (failures=22)` on assertions, and every leg the
  brief names fails: (a), (e), (f), (g) including both real-git consumers, and (h). The five pins
  go red too.
- **(b) Production path? Yes.**
  - The tests call the real `gates._finalize` / `gates.render_md`, `cli._gates`,
    `flow._fold_lines`, `flow._drive_and_act`, and `revalidate.revalidate` / `render_md`.
  - Three legs mock nothing: the CI `exit 77` leg and the two real-gate revalidate legs.
  - Mocks sit only at boundaries the brief names: the re-gate verdict, the fold and tip read
    inside the `_fold_lines` unit, `gh`, and the build and publish leaves.
- **(c) Fixture includes the fault? Yes.** Each leg injects a verdict the gate never reached:
  - hand-built gating `unverifiable` rows;
  - a real `exit 77` gate command;
  - a re-gate answering `unverifiable` over a line really folded and pushed with git;
  - a fold mixing `unverifiable` and `fail` across targets;
  - a row really promoted between freeze and revalidation.

  The `pass` / `fail` twins show that no assertion holds vacuously.

## Suites, docs, commit-readiness

- **T3:** see the carry-forward section above. Failure sets are identical on base and patch, and
  every module that imports or mocks the changed code is green.
- **T2** (`./engine/scripts/run-docs-check.sh`): `lint_docs: OK`, 76 pages rendered,
  `link audit OK`, rc 0.
- **Host-CI parity** (`run-host-ci.sh`, cwd = worktree): clean, rc 0.
- **The target's `docs-check.yml` checkers**, run as the workflow runs them, from the base
  commit's copy (`git show 7bd3061:<checker> | python3 -I -`):
  - `docs_links: 669 relative links in 82 Markdown files, 0 broken`;
  - `adr_index: 16 ADRs, 0 problems`.
- **Commit hooks** (the target's `.pre-commit-config.yaml` is a secret guard only; no formatter or
  linter is configured):
  - `gitleaks stdin` 8.21.2: no leaks in `patch.diff` or in any touched file;
  - no touched path matches the machine-local-file pattern;
  - `git diff --check` is clean;
  - no added Python line is over 100 columns;
  - `py_compile` passes on all touched modules.
- **Patch integrity.**
  - `patch.diff` is `git diff 7bd3061` of the worktree, and the new test is a `new file mode`
    hunk. `git apply -R --check` passes.
  - Size: 18 files, 90.5 KB, under `[driver.size_signal]` (125 KB / 25 files). About 5 KB of that
    is unchanged context from `09-parallel-lanes.md`'s single-line paragraphs.
- **Template and rendered output in step.** No workflow pin, `pdca.toml` key or rendered file
  changed. The only `pdca.toml.jinja` change is a comment, kept 3 lines clear of the value line.
  `check-gates.yml.jinja:32` needs no edit: a step fails on any non-zero exit, which is the
  intended, documented change.

## Alternatives ruled out

- **Fix `_finalize` only.** `flow` and `cli` still compare `== "fail"` and stay green: the brief's
  self-test.
- **Fold `pass → unverifiable` into `regression`.** Act reads `regression` as PASS → FAIL
  (`act.py:336,416`). The separate key costs 4 lines (`revalidate.py:81-84`).
- **Map `unverifiable` to `fail` at the consumers** (exit 1, the FAILED wording). It is about
  4 lines smaller, but it erases the distinction #46 / #329 built, and the brief specifies 77 and
  its own messages.
- **Fix the T3 `PATH` test here.** It is a `leaves.py` production change, or an edit to an
  existing test, both outside this brief, and it collides with wave-0 siblings. It belongs in the
  follow-up issue above.
- **Declare an external-dependency marker.** See the T3 section: nothing is missing, and the
  marker would fast-path away a Check this patch needs.

## Out of scope (per the brief)

- `_classify`, and how a row is classified;
- §6 routing;
- rewriting frozen `check-gates.json`;
- `publish.py`'s T4 record;
- `run-verify.sh` exit codes;
- which rows are gating;
- any `release/0.59` backport (the human ruled main only).

## Scratch-file disclosure

I wrote one file outside the harness roots by mistake: `/tmp/.unused`. It came from a stray
`git diff > /tmp/.unused` in a status command, and it holds only that `git diff` output (the
patch text, no secrets). I left it in place, because cleanup is the harness's. Every other run
piped its output and wrote no file of mine. The project's own runners (T2, host-CI, T3) create
and remove their own `mktemp` directories.
