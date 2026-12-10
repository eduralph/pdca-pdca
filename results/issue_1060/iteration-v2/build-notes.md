# Build notes — issue 1060 / gates-overall-unverifiable-rollup (iteration 2)

Target: `eduralph/pdca-harness @ main` (`7bd3061`), in worktree `pdca-harness.pdca-wt-l0`.
Line numbers are **post-patch** on that tree unless marked "main".

This iteration starts from the iteration-1 patch (`iteration-v1/patch.diff`). It keeps what Check
passed and fixes what it rejected. The first section covers the carry-forward. The later sections
describe the whole patch, so this file stands alone.

## Carry-forward: what changed since iteration 1

### 1. C5: `lost_verification` claimed a frozen gating PASS that never existed

**Finding.** A frozen **advisory** `pass` was promoted to gating, and then a real gating `exit 77`
set `lost_verification = true`. That printed the banner "a frozen gating PASS is now
UNVERIFIABLE" for a row that was never gating when it froze. The cause: each revalidation row
carries today's gating bit (`(n or o).get("gating")`, `revalidate.py:60`, unchanged from main
`:58`), and v1 computed the flag from that bit alone.

**Fix** (`template/src/pdca_harness/revalidate.py:76-84`). The flag now also requires the frozen
row to have been gating: `… and old_by[k].get("gating", False) for k, r in zip(keys, rows)`.
`rows` is built in `keys` order (`:50-64`), so the zip lines up. `r["old"] == "pass"` is tested
first, so it short-circuits and `old_by[k]` is only read for a key that is in the frozen record.

**What the flag means now:** a row that was gating and `pass` when it froze, still gates, and
reaches no verdict today.

**Why "gating then AND now", not "gating then" only.** I weighed both options.
- **(A) Frozen bit only.** This matches the banner's words exactly. But a row that was
  **demoted** since its gating pass would then raise LOST VERIFICATION on `pass → unverifiable`.
  The same demoted row going `pass → fail` raises no `regression`, because `regression` reads
  today's bit (`revalidate.py:74`, unchanged). The weaker signal would fire where the stronger
  one doesn't. That inverts the patch's own `fail > unverifiable`. The stamp row would also show
  `Gating: no` under a banner that talks about a gating PASS.
- **(B) Both bits (chosen).** Every row that raises `lost_verification` would raise `regression`
  if it had gone to `fail` instead. The banner is true: the row was gating and passed when it
  froze. The brief's "Non-gating changes → a delta only, as today" also holds, because a row that
  is advisory today stays a delta.
- **Cost.** Neither option costs more code: both add the one `old_by[k]` term. They differ only
  on the demoted case. (B) leaves it a delta, exactly like a demoted `pass → fail`.
- **Pinned by** `test_a_row_demoted_since_its_gating_pass_is_only_a_delta` (`test:521`), which
  also pins the `regression` comparison as a control.

The promoted case is pinned twice:
- mocked: `test_a_row_promoted_since_its_advisory_pass_lost_no_gating_pass` (`test:506`);
- with nothing mocked, the reviewer's exact reproduction:
  `test_a_real_advisory_pass_promoted_then_exiting_77_is_no_lost_gating_pass` (`test:561`). A real
  advisory `true` row is frozen by `gates.run_gates`, then promoted to gating `exit 77`, then put
  through the real `revalidate.revalidate`.

The positive case also has an unmocked twin:
`test_h_a_real_gating_pass_whose_gate_now_cannot_run_lost_verification` (`test:551`).

Docs follow the new rule:
- `revalidate.py:13-18` (module docstring): "on a row that still gates";
- `docs/08-command-reference.md:321-324`: "one that was already gating when it passed and is now
  `unverifiable` is `lost_verification`".

### 2. Adversary: the cross-target scan reported a red combination as "no verdict"

**Finding.** v1's `_fold_lines` loop ended at the first re-gate that was not `pass`. With a fold
over A (`unverifiable`) and B (`fail`), it returned `(A, "unverifiable")` and never re-gated B. The
wave loop then printed "UNVERIFIABLE … reached no verdict" for a combination that is red. That
reverses the patch's own `fail > unverifiable` (`gates.py:942-945`).

**Fix** (`template/src/pdca_harness/flow.py:2258-2274`).
- `pass` → continue.
- Any value other than `unverifiable`, i.e. `fail`, or an unreadable value treated as a fail
  (fail closed), → `red = (tgt, overall)` and **break**. Nothing outranks a failure.
- `unverifiable` → `red = red or (tgt, overall)` and **continue**, so a later failure can still
  replace it.

`red` is therefore the first failed target, else the first target that reached no verdict.

**Cost compared with main.** It runs exactly the re-gates main's `next(...)` ran (main
`:2252-2255`), because main also stopped only at the first `fail`. With `[unverifiable, fail]`,
main re-gated both and returned B. The only difference is a re-gate dict whose `overall` is
neither `pass` nor `unverifiable`. Main scanned past it as green; this patch stops on it as a
failure. That follows the brief's fail-closed rule, and `_finalize` never produces such a value.

The docstring `Returns` paragraph (`:2238-2248`) and the comment (`:2258-2262`) now state the
ranking.

Pinned by four `FoldLinesRed` legs:
- `test_g_a_later_failure_outranks_a_target_that_reached_no_verdict` (`test:256`), the
  adversary's case, which also asserts that both trees were re-gated with `hold_lock=False`;
- `test_the_first_failure_still_ends_the_scan` (`test:267`);
- `test_with_no_failure_the_first_target_that_reached_no_verdict_is_named` (`test:276`);
- `test_a_verdict_it_cannot_read_fails_closed` (`test:283`).

The v1 leg that pinned the wrong order (`…_ends_the_scan`, which asserted `(A, "unverifiable")`
with `call_count == 1`) is gone.

### 3. T3 runtime (advisory): an environment failure, not caused by this patch

The failing gate was `T3-suite` (advisory). Its only red was
`test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets`
(`['PATH'] != []`). The root suite's `test_render_then_slice` failed only because it runs the
same driver suite inside the rendered instance.

Why it is environmental:
- The test (`template/tests/test_leaf_workspace_admission.py:1431-1464`) compares the `PATH` the
  git-version probe gets with the one the claude interactive publisher leaf gets. Both are built
  from the **runner's own** `PATH`, as its comment at `:1453` says.
- It imports and exercises `leaves` / `publish` admission. This patch touches neither.
- The reviewer saw it pass in their sandbox, on base and on the patch. They hit a different
  host failure there instead (`bwrap` trust, `test_leaf_sandbox_install.py:1299`), which also
  reproduced on base.
- The v1 notes record the same `PATH` failure in eight sibling bundles' T3 logs on this host.

**Root cause, found this iteration.** The failure depends on whether the host has the claude
leaf sandbox installed:
- `leaves.sandbox_path()` (`template/src/pdca_harness/leaves.py:716-729`) puts a trusted
  `SANDBOX_BIN_DIR` (`/usr/local/lib/pdca-harness/sandbox-bin`, `:659`) first on a **claude**
  leaf's `PATH`.
- On this host that directory exists and passes every check in `sandbox_bin_dir()`
  (`:688-713`): it is owned by uid 0 with mode 755, holds only `bwrap`, and that `bwrap` is
  byte-identical to `/usr/bin/bwrap`. `sandbox_bin_dir()` returns the directory.
- So the claude publisher leaf gets that directory at the head of `PATH`, while the
  git-version probe the test compares it with does not. That gives `['PATH'] != []`, and only for
  `family='claude'`.
- On a host without the installed sandbox (CI's ubuntu-latest, the reviewer's sandbox),
  `sandbox_bin_dir()` returns None, the two `PATH`s are equal, and the test passes. That matches
  "passed locally on base and patch".

Whether the probe *should* see the sandbox `PATH` is a question about `leaves.py`. #1060 doesn't
touch it, so it is a follow-up candidate, not part of this patch.

**Same runner, base against patch** (`./engine/scripts/run-suite.sh` on this host):

| Tree | Driver suite | Root suite | Failures |
|---|---|---|---|
| base `7bd3061`, the whole patch reverted in the worktree | 3778 tests, 1 failure | 52 tests, 1 failure | `test_publisher_git_check_asks_with_the_environment_the_leaf_gets (family='claude')`, plus `test_render_then_slice`, which fails only on that same inner test |
| the patch | 3809 tests (+31: the new module, all green), 1 failure | 52 tests, 1 failure | identical to base |

The failure sets are identical, so the patch introduces no new failure. After the base run I
re-applied the patch and checked `git diff | cmp - patch.diff`. I can't change the runner the
gate uses, so "confirm on a representative runner" stays for the human. The upstream CI
(`render-check.yml`, ubuntu-latest, no installed sandbox) is that runner, and the draft PR's CI
exercises it.

### 4. Also fixed: one more record of the superseded rule

`gates.py:664-668`, the `_attempt` timeout comment, said a timed-out gate is "kept out of the
gating verdict". It now says a gating one rolls `overall` up to `unverifiable` (#1060). I found it
by grepping `template/src` for "gating verdict / kept out of / toward overall". Nothing else in
`template/src`, `docs/` or `tools/` restates the old rule. The remaining matches are history
(`gates.py:877-887` and `:889-897`, the #329/#428 narratives, both past tense) or `deferred`
(`gates.py:61-63`, `04-validation-tooling.md:69`).

### Not addressed (P3 / outside Do's allowed edits), for a follow-up issue

- **Adversary P3:** when the carry's re-gate reaches no verdict, the hold uses the `"open"` hint
  ("get issue_P's PR open …", `flow.py:2352` and `:2950`). That remedy doesn't fit. On main the
  red case gets the same unfitting hint, so this is existing debt. The brief specifies only the
  reason text.
- **Code-review P3:** the docstring at `template/tests/test_gates_unverifiable.py:131-135` still
  says a relayed-marker `unverifiable` "does not count toward" `overall`. The brief limits Do's
  test edits to the five pins plus the `GateTimeoutRow` docstring, and the code reviewer read it
  the same way ("not routing this back"), so I left it alone.

## The whole patch

**Invariant restored:** a gate verdict the gate did not reach is never reported as green.
`overall` is the conjunction over the gating rows of `fail` > `unverifiable` > `pass`. Every
consumer treats `unverifiable` as not green.

### `template/src/pdca_harness/gates.py`

- `_finalize` (`:934-951`): `gating = {r["result"] for r in rows if r["gating"]}`. The rollup is
  `fail` if `"fail"` is in it, else `unverifiable` if `"unverifiable"` is in it, else `pass`
  (`:942-945`). The `deferred` / `none` / advisory / empty cases are unchanged. Main had
  `:932-933`.
- `render_md` (`:1016`, header `:1022`) is unchanged and already prints the new value.
- Records of the superseded rule, reworded:
  - the module docstring (`:49-54`);
  - the `deferred` paragraph (`:61-65`), which said "like `unverifiable`" and now says "unlike";
  - the `UNVERIFIABLE_RC` comment (`:85-89`);
  - the `_attempt` timeout comment (`:664-668`);
  - the `_finalize` comment (`:935-941`).

### `template/src/pdca_harness/cli.py`

`_gates` (`:1187-1215`) exits 0 on `pass`, `gates.UNVERIFIABLE_RC` (77, `gates.py:90`) on
`unverifiable`, and 1 on anything else (fail closed), at `:1212-1215`. Main had `:1207`,
`1 if == "fail" else 0`. The docstring at `:1188-1193` is updated.
`template/.github/workflows/check-gates.yml.jinja:32` needs no edit: a step fails on any non-zero
exit, which is the intended change, and it is documented.

### `template/src/pdca_harness/flow.py`

- `_fold_lines` (`:2188`):
  - return annotation `:2203-2205`;
  - `Returns` paragraph `:2238-2248`;
  - ranked scan `:2263-2274`, as in section 2 above;
  - the 3-tuple arity is kept. `red` is `(target, overall)` or None.
- Carry (`_carry_finished`):
  - unpacked at `:2912`; `:2918` is the IntegrationError path, still None;
  - `if red:` at `:2940`, and `verdict` at `:2948` chooses "reached no verdict" for
    `unverifiable`, else "is red";
  - one fold per target (`clean` ids of `tgt`), so `red[0] == tgt`.
- Wave loop (`_drive_and_act`):
  - unpacked at `:4930`, `if red:` at `:4958`;
  - the UNVERIFIABLE line at `:4959-4962`; the FAILED line is kept for anything else
    (`:4963-4966`).
- Both consumers still test `red` for truthiness, and a pair is always truthy. Existing mocks are
  unaffected: `test_flow_conflict_partner_hold.py:154-155` returns `red=None`,
  `test_stack_squash_merge.py:2051-2068` wraps the real function, and
  `test_flow_wave_mode_none.py:127` spies. All three are green in the full suite.

### `template/src/pdca_harness/revalidate.py`

- `lost_verification` (`:76-84`), as in section 1 above.
- `render_md` precedence (`:103-107`): REGRESSION, then LOST VERIFICATION, then deltas, then no
  change. The key is read with `.get`, so older stamps still render. `regression`, `changed` and
  the `pdca revalidate` exit code (`cli.py:1379`) are unchanged.

### Docs

- `docs/05-check.md:537-543`: the three-valued rule. The example at `:76` is still valid (its
  `unverifiable` row is non-gating).
- `docs/08-command-reference.md`:
  - `:23-27`: the exit-code contract adds 77;
  - `:278-282`: `pdca gates` exits 0/1/77, and the CI step goes red on 77;
  - `:321-324`: `pdca revalidate` names `lost_verification`.
- `template/PCDA/quality-cycle/04-validation-tooling.md`:
  - `:67`: the closing sentence is rewritten. The historical clause earlier on the line stays,
    as the brief directs.
  - `:69`: the `deferred` paragraph's "Like `unverifiable`" now reads "unlike a gating
    `unverifiable` row".
  - `:87-96`: the new "Upgrading an existing instance — `unverifiable` in `overall`" blockquote,
    next to the existing one at `:73-85`.
- `template/PCDA/quality-cycle/02-cycle-artifacts.md:108`: the "*also* outside `overall`" record.

### Test pins (only the brief's five, plus the `GateTimeoutRow` docstring)

- `test_gates_unverifiable.py`: `:90`, `:97` and `:158` changed from `"pass"` to
  `"unverifiable"`.
- `test_host_ci.py:318`: likewise.
- `test_progress.py:414`: likewise, and the `GateTimeoutRow` docstring at `:384-388` is reworded.
- No other existing assertion is touched.

## The test: `template/tests/test_gates_overall_unverifiable.py`

31 tests. They use only symbols that exist on main, and the new key is read with `.get`.

| Class | Legs | What it drives |
|---|---|---|
| `Rollup` (`:108`) | (a)–(e) | the real `_finalize` / `render_md` |
| `GatesExitCode` (`:155`) | (f) | real `cli._gates`, with `run_gates` / `run_working_tree` mocked, plus one leg with nothing mocked: a real `exit 77` row through `--working-tree` |
| `FoldLinesRed` (`:210`) | (g) pair and cross-target ranking | real `_fold_lines`, with `integrate.fold` / `pushed_tip` / `run_integration` mocked |
| `FlowRegateStops` (`:303`) | (g) consumers | real `flow._drive_and_act` over real git (the `StackFoldGit` fixture): the wave loop's exact UNVERIFIABLE line with FAILED absent, the FAILED twin, the green twin, the carry's "reached no verdict", and the carry's "is red" twin |
| `RevalidateLostVerification` (`:445`) | (h) | real `revalidate`, mocked and end to end: (h); unverifiable → unverifiable; pass→fail wins; non-gating; promoted; demoted; the two real-gate legs |

## Red → green, through the project's own runner

**Final state.**
`PDCA_BUNDLE=… PDCA_WORKTREE=… ./engine/scripts/run-verify.sh` (the gating C4 row) reports
`PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`.

| Module | Green leg | Red leg (production hunks reverted) |
|---|---|---|
| `test_gates_overall_unverifiable` | 31 OK | FAILED, 22 failures (21 tests; one fails in both subtests) |
| `test_gates_unverifiable` | 12 OK | 3 failures (the pins) |
| `test_host_ci` | 22 OK | 1 failure (the pin) |
| `test_progress` | 31 OK | 1 failure (the pin) |

Every red leg is an assertion failure. Nothing failed to import, and there is no `KeyError`. The
legs that must be red on main are:
- (a) `test_a_a_…`;
- (e) `test_e_…`;
- (f) `test_f_unverifiable_…` (both runners) and `test_f_the_ci_re_gate_…_exits_77`;
- (g) `test_g_an_unverifiable…`, `test_g_a_failed…`, `test_g_a_later_failure_outranks…`, and the
  real-git `test_g_the_wave_loop_stops…` and `test_g_the_carry_holds…`;
- (h) `test_h_a_frozen…`, `test_h_a_real_gating_pass…` and `test_h_unverifiable_to_unverifiable…`.

On main:
- The wave loop printed no stop line. stderr held only the end-of-run sweep.
- The carry built D: `'issue_D' unexpectedly found in ['issue_D']`.
- `red` was a bare target.
- The flag was None.

Ten legs are green on main, as controls for unchanged behaviour: (b), (c), (d), none/empty,
fail→1 / pass→0, pass→None, re-gate off or dry, and the FAILED, green and "is red" consumer twins.

**The tests also bind the approach rejected in iteration 1.** I temporarily restored v1's two
production blocks (the first-non-pass `break`, and the flag on today's gating bit alone) and
re-ran `run-verify.sh`. Its green leg failed on exactly the six new legs and reported
`C4 FAIL — bundle test red WITH the fix applied`:
- the four ranking legs, e.g. `(('org/repo','main'),'unverifiable') != (('org/other','main'),'fail')`;
- the two promoted-row legs, mocked and real (`True is not False`).

I then restored the v2 code. `git diff | cmp - patch.diff` confirmed the worktree is
byte-identical to the shipped patch.

## Refuting my own test

- **(a) Genuine red? Yes.** `run-verify.sh` reverts the patch's non-test hunks in place
  (`git apply -R --exclude=tests/* --exclude=template/tests/*`) and re-runs the four touched
  modules. Every leg the brief requires failed on an assertion: (a), (e), (f), (g) including both
  real-git consumers, and (h). The legs this iteration adds also fail against iteration 1's
  rejected code, as shown above, so they bind the two findings and not just the defect on main.
- **(b) Production path? Yes.**
  - `_finalize` / `render_md`, `cli._gates`, `flow._fold_lines`, `flow._drive_and_act` and
    `revalidate.revalidate` are the real functions.
  - Three legs mock nothing: the CI `exit 77` leg and the two real-gate revalidate legs (real
    `run_gates` freeze, real `run_gates_dry` re-gate).
  - The mocks sit only at boundaries the brief names: the gate runner's verdict, the fold inside
    the `_fold_lines` unit, `gh`, and the build and publish leaves. None of them copies the
    changed code.
- **(c) Fixture includes the fault? Yes.** Each leg injects the failing element itself:
  - a gating row or re-gate that reached no verdict (hand-built rows, a re-gate answering
    `unverifiable` over a really folded and pushed line, a real `exit 77` command);
  - for the two findings, a fold of several targets mixing `unverifiable` and `fail`, and a row
    really promoted from advisory between freeze and revalidation.

  The `pass` / `fail` twins show that no assertion is vacuous.

## Suites, docs, and commit-readiness

- **T3** (`./engine/scripts/run-suite.sh`): the patched tree has the same single host-caused
  failure as base. See section 3 for the base-against-patch table and the root cause. Every
  suite that imports or mocks the changed code is green, including the full driver suite apart
  from that one test. That covers `test_stack_squash_merge`, `test_flow_continued_line_refresh`,
  `test_flow_resume_stack_prereqs`, `test_flow_conflict_partner_hold`,
  `test_flow_wave_mode_none`, `test_regate`, `test_revalidate`, `test_gate_deferred`,
  `test_gate_confirm`, `test_gate_logs`, `test_host_ci`, `test_progress` and
  `test_gates_unverifiable`.
- **T2** (`./engine/scripts/run-docs-check.sh`): `lint_docs: OK`, and `render_site` wrote 76
  pages with `link audit OK`.
- **Host-CI parity** (the target's `docs-check.yml` steps, each checker from the base `7bd3061`
  copy as the workflow runs it): `docs_links: 669 relative links in 82 Markdown files, 0 broken`;
  `adr_index: 16 ADRs, 0 problems`. `run-host-ci.sh` runs the same lint and render as T2, which
  is clean.
- **Commit hooks.** The target's `.pre-commit-config.yaml` is the secret guard only:
  forbid-machine-local-files plus gitleaks.
  - No touched path matches the forbidden pattern.
  - `gitleaks stdin` (8.21.2) over `patch.diff` found no leaks.
  - The repo configures no formatter or linter. Added Python lines are at most 99 columns,
    within the touched files' existing width (106 in `flow.py` / `gates.py`).
  - `git diff --check` is clean.
- **Patch integrity.** `patch.diff` equals `git diff --binary` of the worktree against `7bd3061`.
  The new test is a `new file mode 100644` hunk (intent-to-add). A copy sits at
  `results/issue_1060/template/tests/test_gates_overall_unverifiable.py`.
- **Template/rendered sync.** No workflow pin and no `pdca.toml` key changed. The `docs/` pages
  are the harness's own site, and `template/PCDA/…` has no rendered copy in the repo.
- **Scratch-file note.** My first C4 run wrote its log to `/tmp/claude-1060-c4.log`, which is
  outside the harness roots. I didn't intend that. Later runs piped their output and wrote no
  file. The file holds only test output, and cleanup is the harness's.

## Alternatives considered and ruled out

- **Fix `_finalize` only.** The brief's self-test rules this out: `flow` and `cli` compare
  `== "fail"`, and `revalidate` derives its signal per row, so all three would still read green.
- **Fold `pass → unverifiable` into `regression`.** Act reads `regression` as PASS→FAIL
  (`act.py:336,416`). A separate key costs 4 lines.
- **Map `unverifiable` to `fail` at the consumers** (exit 1, today's FAILED message). This is
  about 4 lines smaller, but it erases the distinction #46/#329 built, and the brief specifies
  77 and its own messages.
- **Keep v1's "first non-pass" scan and only reword the message.** That still reports a red
  combination as "no verdict" whenever one appears earlier in the fold. The adversary's finding
  is about which verdict is reported, not about the wording.
- **Carry every non-green target in `red`** (a list). This changes the shape the brief fixes
  (`(target, overall)` or None) and both consumers, and their messages don't name targets anyway.
- **Use only the frozen gating bit for `lost_verification`.** See option (A) in section 1: same
  code cost, but it inverts `fail > unverifiable` for a demoted row.

## Out of scope (per the brief)

- `_classify` and how a row is classified;
- §6 routing (`assemble._unverifiable_items`);
- rewriting frozen `check-gates.json` files;
- `publish.py`'s own T4 record;
- `run-verify.sh` exit codes;
- which rows are gating;
- any `release/0.59` backport (the human ruled main only, 2026-12-10).
