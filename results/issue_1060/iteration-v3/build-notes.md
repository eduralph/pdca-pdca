# Build notes — issue 1060 / gates-overall-unverifiable-rollup (iteration 3)

Target: `eduralph/pdca-harness @ main` (`7bd3061`), in worktree `pdca-harness.pdca-wt-l0`.
Line numbers are **post-patch** on that tree unless marked "main".

## How this iteration was built

I started from the iteration-2 patch (`iteration-v2/patch.diff`).
- Check found no code defect in it. Both reviewers re-ran red→green themselves.
- The round-2 rebuild items were two non-code ones:
  - records that still stated the replaced rule;
  - the T3 runtime caveat.
- Production behaviour is unchanged from v2. The `_finalize`, `cli._gates`, `_fold_lines` scan,
  wave-loop / carry and `revalidate` hunks are byte-identical. In flow.py, this iteration edits
  comments and docstrings only.
- The rest of this iteration is the records sweep, and evidence that T3's red is pre-existing.

## Carry-forward, iteration 2

### 1. Records that still stated the replaced rule

**Finding.** The round-2 adversary named two:
- `template/PCDA/quality-cycle/08-glossary.md` (main `:160-161`): "the one difference" from
  `unverifiable`;
- `docs/07-crosscutting.md` (main `:965-966`): a carried prerequisite is clean when its
  re-gate "is not red".

Fixing only those two could have cost a fourth round on the same class, so I swept the whole
tree. I grepped `*.md`, `*.jinja`, `*.toml`, `*.yml`, `*.sh` and `*.py` for:
- `overall`;
- `unverifiable`;
- re-gate + red / green / not red;
- "one difference" / "one deliberate difference";
- "count(s) toward" / "kept out of" / "AND of";
- exit-code wording for `pdca gates`.

Fixed in this iteration (new relative to v2):

| Record | Was | Now |
|---|---|---|
| `08-glossary.md:155-157` (Unverifiable) | routed to §6, nothing on `overall` | plus: a gating one makes `overall` `unverifiable` unless a gating row failed, and `pdca gates` exits 77 |
| `08-glossary.md:158-164` (Deferred) | "the one difference from *unverifiable*: not routed to §6" | unlike *unverifiable*, not routed to §6 **and** never counted toward `overall`, gating or not |
| `docs/07-crosscutting.md:965-967` | clean if "the carried line's re-gate is not red" | "passes: a re-gate that reaches no verdict holds it as a red one does" |
| `docs/07-crosscutting.md:1121-1123` | line not checked if "… or a re-gate was red" | "… or a re-gate was red or reached no verdict" |
| `docs/07-crosscutting.md:1228-1232` | "a red re-gate of a line the carry merged your base into holds …" | "… that is red, or reaches no verdict, holds … with a line that says which …" |
| `docs/07-crosscutting.md:1496-1502` | the option catches a red combination | adds: a re-gate with no verdict stops the run too, under its own `UNVERIFIABLE` line |
| `flow.py:1164-1168` (`_runnable` docstring) | "… a red re-gate" (where no line was judged) | "a re-gate red or with no verdict, #1060" |
| `flow.py:1375-1377` (comment) | same list | same fix |
| `flow.py:2759` (`_carry_finished` docstring) | clean: "re-gate not red" | "re-gate passed" |
| `flow.py:2765-2769` | "A red re-gate of a line the fold put the base on says so …" | a re-gate red or with no verdict holds each carried id, saying which, plus the base note when the fold put the base on the line |
| `flow.py:4680-4682` (comment) | "The loop stopped on a fold error or a red re-gate" | "… or a re-gate red or with no verdict (#1060)" |
| `template/tests/test_gates_unverifiable.py:131-136` (docstring) | present tense: an `unverifiable` row "does not count toward" `overall` | "a gating one now rolls it up to `unverifiable` (#1060)" |
| `template/tests/test_gate_deferred.py:22-24` and `:190-191` (docstrings) | "the one deliberate difference from `unverifiable`", the phrase round 2 flagged in the glossary | "one deliberate difference … (#1060 adds another, in `overall`)" |

**The test-file edits are docstrings only.** The brief says "Do may edit these five pins and that
docstring, and no other existing test **assertion**", and no other assertion changed.
- The `test_gates_unverifiable.py:131-136` docstring was raised as P3 by the round-2 code
  review. The v2 builder left it, reading the limit as covering docstrings too.
- Round 2's rebuild then made the brief's "no reader finds the patch contradicting them" a
  build item, so I closed the class.
- `test_gate_deferred.py` therefore joins C4's module set. It is 19 tests, green on both legs,
  as it should be.

Checked and left as they are, with the reason:
- **Past-tense history.**
  - `gates.py:877-887` (#329) and `:889-897` (#428), both in `_classify`'s docstring.
  - `04-validation-tooling.md:67`'s historical clause; the brief keeps it as history.
  - `04-validation-tooling.md:75-76`: "it used to record `unverifiable` and pass `overall`",
    the #329 upgrade note.
- **Immutable by repo rule.** `docs/design/README.md` (class table) makes accepted proposals and
  ADRs immutable, and `.github/workflows/docs-immutability.yml` fails a PR that edits them. This
  covers `docs/design/proposals/accepted/0001-approach-review-2026-10.md:60` ("Only a gating
  `fail` blocks") and `docs/design/adr/0006-red-green-is-the-blocking-evidence.md:24`. Every doc
  this patch edits is `status: active` or a walkthrough page, outside that check's
  `docs/design/**` scope.
- **Still accurate after the patch.**
  - `docs/design/architecture/08-crosscutting-concepts.md:31` makes no rollup claim.
  - `06-quality-cycle-guidelines.md` §C5a (`:226`) is about the gate's duty to declare. Its
    routing is still §6/C6.
  - `docs/05-check.md:76`: the example's `unverifiable` row is non-gating, as the brief notes.
  - `docs/05-check.md:520-525` and `:554`; `docs/11-troubleshooting.md:220`;
    `pdca.toml.jinja:1122` and `:1204`.
  - The option blurbs (`config.py:418-421`, `pdca.toml.jinja:226-228`, `09-parallel-lanes.md:73`,
    `08-glossary.md:305-307`) name the red-combination stop and don't claim it is the only stop.
- **Wording pinned by a test.** `template/engine/scripts/run-verify.sh:76-77` / `:83-84` and
  `template/engine/README.md.jinja:39-40` / `:67` say "(→ §6 NEEDS-HUMAN, non-gating)".
  - `template/tests/test_verify_red_leg.py:160-164` asserts that wording, so changing it means
    changing an existing assertion.
  - It also still holds for what it describes. A bundle-scoped C4 row's `unverifiable` is not a
    gating `fail`, and §6/C6 still decides it at Check, as before.

### 2. T3 runtime (advisory): host-caused, pre-existing, not changed by this patch

**This run** (`./engine/scripts/run-suite.sh`, the T3 gate's own script):
- Driver suite: `Ran 3809 tests … FAILED (failures=1, skipped=4)`.
- Root suite: `test_render_then_slice` failed. Its rendered copy's driver suite
  (`Ran 3809 tests … FAILED (failures=1, skipped=30)`) hit the same test.
- The one failing test, in both:
  `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets`
  (`family='claude', interactive=True`): `AssertionError: Lists differ: ['PATH'] != []`
  (`template/tests/test_leaf_workspace_admission.py:1462`).
- Every other test passed, including the 31 new ones and every flow, revalidate, gates, host-CI
  and progress module.
- Timing caveat: the docstring-only edits to `test_gate_deferred.py` / `test_gates_unverifiable.py`
  landed while this run was in progress. The final C4 run re-ran both modules green on the
  shipped bytes.

**On base** (`7bd3061`), with this whole patch reverse-applied in the worktree
(`git diff -- template/src` empty):
- the same single test, run with the project's reproduction command (INTEGRATION §3,
  `cd template && PYTHONPATH=src … -m unittest …`) under `timeout 600`, gave
  `FAIL … (family='claude', interactive=True)`, `AssertionError: Lists differ: ['PATH'] != []`,
  `Ran 1 test`, `FAILED (failures=1)`;
- I then re-applied the patch and checked `git diff | cmp - patch.diff`.

The iteration-2 notes carry the full-suite base-against-patch table: identical failure sets.

**Root cause** (iteration 2 found it; I re-checked it this round):
- `leaves.run_publish` asks the leaf's git its version with `leaf_env`, via
  `_publisher_git_refusal(leaf_env, workdir)` (`template/src/pdca_harness/leaves.py:10259`).
- `_invoke` later applies `_with_sandbox_bin` (`leaves.py:840`) to a **claude** leaf's env.
  `sandbox_path()` (`leaves.py:716-729`) then puts the trusted `SANDBOX_BIN_DIR`
  (`/usr/local/lib/pdca-harness/sandbox-bin`, `leaves.py:659`) first on `PATH`.
- On this host that directory passes `sandbox_bin_dir()` (`leaves.py:688-713`): it is root-owned,
  mode 755, and holds only `bwrap` (`ls -la` shows `root root … bwrap`). So the probe's `PATH`
  differs from the leaf's.
- Where the sandbox is not installed (CI ubuntu-latest, the reviewer's sandbox),
  `sandbox_bin_dir()` returns None and the test passes. That matches the review's "passed
  locally on base and patch".

**Why I did not fix it here.**
- It lives in `leaves.py`, publisher admission, which is a different invariant.
- The brief's Ordering note says this slice touches `gates.py`, `flow.py`, `revalidate.py`,
  `cli.py` and docs, "not `leaves.py`", the file the wave-0 siblings 1066 / 1089 / 918 edit.
- It is not an external dependency Plan missed: T3 is advisory and nothing is uninstalled. So I
  raise no `NEEDS-HUMAN external dependency` marker; that would wrongly trigger
  `dependency_halt`.

"Confirm on a representative runner" remains the human's call. The draft PR's own CI
(`render-check.yml`, ubuntu-latest, no installed sandbox) is such a runner.

**Proposed follow-up issue:** "publisher git check (`leaves.py:10259`) asks git with a `PATH` that
lacks the #950 sandbox-bin dir a claude leaf gets (`leaves.py:840`), so
`test_publisher_git_check_asks_with_the_environment_the_leaf_gets` fails on every host with the
leaf sandbox installed."

### 3. Deferred items (not build work): unchanged, for the human

- **`lost_verification` scope** (round-2 adversary, human-tagged).
  - The flag requires that the row was gating when it froze **and** gates now
    (`revalidate.py:76-84`). That was iteration 1's C5 fix: a promoted advisory pass must not get
    the "frozen gating PASS" banner.
  - The adversary's alternative is to flag on today's bit only, symmetric with `regression`, and
    reword the line.
  - Rewording would break leg (h), which fixes the verdict line verbatim:
    `**LOST VERIFICATION — a frozen gating PASS is now UNVERIFIABLE.**`. Without the reword, that
    line is false for a promoted row.
  - So keeping v2's rule is the only reading that satisfies (h)'s text and the iteration-1
    finding together. Pinned by `test_a_row_promoted_since_its_advisory_pass_lost_no_gating_pass`
    (`test:507`) and `test_a_real_advisory_pass_promoted_then_exiting_77_is_no_lost_gating_pass`
    (`test:562`).
- **T5 prior-art** (merged history for `flow.py` / `cli.py`): a human item.

**P3 follow-ups, not in this patch.**
- When the carry's re-gate reaches no verdict, the hold uses the `"open"` hint
  (`flow.py:2353-2354`), which doesn't fit. The red case gets the same hint on main, so this is
  existing debt.
- The `{said}` suffix "… may be red" also appears on a no-verdict hold. The brief prescribes it
  for both verdicts.

## The whole patch

**Invariant restored:** a gate verdict the gate did not reach is never reported as green.
`overall` is the conjunction over gating rows of `fail` > `unverifiable` > `pass`. Every consumer
treats `unverifiable` as not green.

- **`gates.py`**
  - `_finalize` (`:934-951`) does the rollup at `:942-945`. Main had `:932-933`.
    `deferred`, `none`, advisory and empty-set cases are unchanged.
  - `render_md` is unchanged: its header (`:1022`) prints the value.
  - Records of the replaced rule, reworded: the module docstring (`:49-54`), the `deferred`
    paragraph (`:59-65`), the `UNVERIFIABLE_RC` comment (`:85-89`), the `_attempt` timeout
    comment (`:664-668`) and the `_finalize` comment (`:935-941`).
- **`cli.py`**
  - `_gates` (`:1187-1215`) exits 0 on `pass`, `gates.UNVERIFIABLE_RC` (77, `gates.py:90`) on
    `unverifiable`, and 1 on anything else (fail closed, `:1212-1215`). Main `:1207` was
    `1 if == "fail" else 0`.
  - Docstring `:1188-1193`.
- **`flow.py`**
  - `_fold_lines`: annotation `:2205-2207`, `Returns` paragraph `:2240-2250`, ranked scan
    `:2260-2276`.
    - The first `fail` (or any unreadable value, fail closed) ends the scan. `unverifiable` is
      remembered and the scan goes on.
    - It runs exactly the re-gates main's `next(...)` ran.
    - The 3-tuple arity is kept: `red` is `(target, overall)` or None.
  - Carry: `if red:` at `:2943`, verdict wording at `:2951`.
  - Wave loop: `if red:` at `:4962`, the UNVERIFIABLE line first, then the FAILED line kept for
    anything else.
  - Plus the comment and docstring records above.
- **`revalidate.py`**
  - `lost_verification` at `:76-84`.
  - `render_md` precedence (`:102-108`): REGRESSION, then LOST VERIFICATION, then deltas, then no
    change. The key is read with `.get`.
  - Module docstring `:13-18`.
  - `regression`, `changed` and the exit code are unchanged.
- **Docs**
  - `docs/05-check.md:537-543`.
  - `docs/08-command-reference.md:23-27` (exit codes), `:278-282` (`pdca gates` 0/1/77, CI goes
    red on 77), `:321-324` (`lost_verification`).
  - `04-validation-tooling.md:67` and `:69`, plus the new upgrade blockquote at `:87-96`, beside
    the existing one at `:73-85`.
  - `02-cycle-artifacts.md:108`.
  - The glossary and `07-crosscutting.md` items above.
- **Pins** (the brief's five, plus the `GateTimeoutRow` docstring):
  - `test_gates_unverifiable.py:90`, `:97`, `:159` (`:158` on main);
  - `test_host_ci.py:318`;
  - `test_progress.py:414`, and its docstring `:384-388`.

## Red → green, through the project's own runner (final bytes)

`PDCA_BUNDLE=… PDCA_WORKTREE=… ./engine/scripts/run-verify.sh` (the gating C4 row) reported
`PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`, rc 0. Afterwards the worktree is
restored and byte-identical to `patch.diff`.

| Module | Green | Red (production hunks reverted) |
|---|---|---|
| `test_gate_deferred` (docstrings only) | 19 OK | 19 OK (expected) |
| `test_gates_overall_unverifiable` (new) | 31 OK | 22 failures |
| `test_gates_unverifiable` | 12 OK | 3 failures (the pins) |
| `test_host_ci` | 22 OK | 1 failure (the pin) |
| `test_progress` | 31 OK | 1 failure (the pin) |

**Red-leg legs**, all assertion failures. No `ERROR`, no `_FailedTest`, no `KeyError`.

| Leg | Failing tests |
|---|---|
| (a) | `test_a_a_…` |
| (e) | `test_e_…` |
| (f) | `test_f_unverifiable_…`, both runners; `test_f_the_ci_re_gate_…_exits_77`, with nothing mocked |
| (g) | `test_g_an_unverifiable…`, `test_g_a_failed…`, `test_g_a_later_failure_outranks…`; real-git `test_g_the_wave_loop_stops…`, which asserts the exact UNVERIFIABLE line with FAILED absent; real-git `test_g_the_carry_holds…` |
| (h) | `test_h_a_frozen…`, `test_h_a_real_gating_pass…`, `test_h_unverifiable_to_unverifiable…` (the flag is None on main) |

Green on both legs, as controls for unchanged behaviour:
- (b), (c), (d), none/empty;
- fail→1 and pass→0;
- re-gate off or dry;
- the FAILED, green and "is red" consumer twins.

Iteration 2 also showed the ranking and promotion legs going red against iteration 1's rejected
code. Those production hunks and tests are unchanged since.

## Refuting my own test

- **(a) Genuine red? Yes.** `run-verify.sh` reverts the non-test hunks in place
  (`git apply -R --exclude=tests/* --exclude=template/tests/*`). Every leg the brief requires
  then fails on an assertion: (a), (e), (f), (g) including both real-git consumers, and (h). See
  the table above.
- **(b) Production path? Yes.**
  - The tests call the real `gates._finalize` / `render_md`, `cli._gates`, `flow._fold_lines`,
    `flow._drive_and_act` and `revalidate.revalidate`.
  - Three legs mock nothing: the CI `exit 77` leg and the two real-gate revalidate legs.
  - Mocks sit only at the boundaries the brief names: the re-gate verdict, the fold inside the
    `_fold_lines` unit, `gh`, and the build and publish leaves.
- **(c) Fixture includes the fault? Yes.** Each leg injects it:
  - a gating row or re-gate that reached no verdict: hand-built rows, a re-gate answering
    `unverifiable` over a really folded and pushed line, and a real `exit 77` command;
  - for the iteration-1 findings, a fold mixing `unverifiable` and `fail` across targets, and a
    row really promoted between freeze and revalidation.

  The `pass` / `fail` twins show no assertion is vacuous.

## Suites, docs, commit-readiness

- **T3:** see section 2. The only red is pre-existing and host-caused. All suites that import or
  mock the changed code are green.
- **T2** (`./engine/scripts/run-docs-check.sh`, on the final bytes): `docs lint clean, site
  render + link audit clean`, 76 pages.
- **The target's `docs-check.yml` checkers:**
  - `docs_links: 669 relative links in 82 Markdown files, 0 broken`;
  - `adr_index: 16 ADRs, 0 problems`.
  - Host-CI parity (`run-host-ci.sh`) runs the same lint and render as T2.
- **Commit hooks.** The target's `.pre-commit-config.yaml` is a secret guard only (no formatter or
  linter is configured).
  - No touched path matches the machine-local-file pattern.
  - `gitleaks stdin` 8.21.2 found no leaks in `patch.diff` or in any of the 15 touched files.
  - `git diff --check` is clean, and no added Python line is over 100 columns.
- **Patch integrity.**
  - `patch.diff` is `git diff` of the worktree against `7bd3061`. The new test is a
    `new file mode 100644` hunk (intent-to-add). `git apply -R --check` passes.
  - Size: 15 files, 84.3 KB, under `[driver.size_signal]` (125 KB / 25 files).
  - The bundle copy `results/issue_1060/template/tests/test_gates_overall_unverifiable.py` is
    `cmp`-identical to the worktree file.
- **Template and rendered output in step.** No workflow pin, `pdca.toml` key or
  rendered-instance file changed. `check-gates.yml.jinja:32` needs no edit: a step fails on any
  non-zero exit, which is the intended, documented change.

## Alternatives ruled out

- **Fix `_finalize` only.** `flow` / `cli` still compare `== "fail"`, so they stay green. This is
  the brief's self-test.
- **Fold `pass → unverifiable` into `regression`.** Act reads `regression` as PASS→FAIL
  (`act.py:336,416`). A separate key costs 4 lines.
- **Map `unverifiable` to `fail` at the consumers** (exit 1, the FAILED text). About 4 lines
  smaller, but it erases the distinction #46/#329 built, and the brief specifies 77 and its own
  messages.
- **Fix only the two flagged records.** The sweep found 11 more instances of the same class: 4
  docs, 5 flow.py comments, 2 test docstrings. Leaving them invites the same finding a third time.
- **Fix the T3 `PATH` test here.** That is a production change in `leaves.py` (publisher
  admission). It is out of this slice by the brief's Ordering note, and it collides with the
  wave-0 siblings that edit `leaves.py`.

## Out of scope (per the brief)

- `_classify` and how a row is classified;
- §6 routing;
- rewriting frozen `check-gates.json`;
- `publish.py`'s own T4 record;
- `run-verify.sh` exit codes;
- which rows are gating;
- any `release/0.59` backport (the human ruled main only).

## Scratch-file disclosure

This iteration's first C4 run wrote its log to `/tmp/c4-iter3.log`, outside the harness roots.
I didn't intend that. Every later run piped its output and wrote no file. The file holds only
test output; I left it in place because cleanup is the harness's. The project's own gate scripts
(`run-docs-check.sh`, the suites) also use `mktemp` under `/tmp` and remove what they create.
