# Build notes — issue 1127, iteration 7 (`flow-hold-publish-of-do-named-sibling`)

Target: `eduralph/pdca-harness@main`, base `bb9d9ec` (worktree HEAD). All `path:line` refs are
on the patched tree (base + `patch.diff`) unless marked `main:`. The patch is the v6 patch
(kept: the carry-forward rejects none of its design) plus this round's changes. Interdiff on
top of v6: `flow.py` +76/−30 (docstrings included), the test +189/−10, `docs/04-do.md` and
`docs/09-configuration-reference.md` reworded, and `template/pdca.toml.jinja` comment reworded.

Whole patch: 9 files. `flow.py` +568/−56, `leaves.py` +25, `waves.py` +20/−1, `queue.py`
+9/−2, `config.py` +9, `docs/04-do.md` +30/−2, `docs/09-configuration-reference.md` ±1,
`template/pdca.toml.jinja` ±3, and the new test module
`template/tests/test_flow_forged_sibling_publish.py` (1280 lines, 46 cells).

## 1. The iteration-6 carry-forward: what each finding needed, what changed, and what binds it

### F1 — with `lanes = 1` the run relaunched A's forging builder, which wrote into B again

**Cause.** The run held only what A's Do named and what builds on it. It never stopped A
itself. A's refused Do leaves A in its pre-Do state (PLANNED), because a naming always ends
in a refusal or a builder failure:

- copy-in refused: `_bring_in(..., refuse_with=why)` at `leaves.py:7639`;
- `_RetryHalt` at `leaves.py:7508-7522`;
- the builder's own failure.

So every later sweep round and wave pass started A's unconfined builder again. That builder
had already written outside its bundle once.

**Fix:**

- `_Holding.has_named(d)` (`flow.py:4417-4442`) says whether a Do of `d` itself named
  anything in this run. The first time it is asked about such a `d`, it prints one line of
  its own: `flow: <d> — driven no further in this run: …`, which closes with the resume
  advice `pdca flow <id>` once the run has ended. It fails closed: an error answers yes.
- `_held_now` (`flow.py:4492-4498`) is now `holds(d) or has_named(d)`. Its callers:
  - `_advance_one` (`flow.py:957`);
  - the serial sweep (`flow.py:999`);
  - the pooled sweep's `eligible` (`flow.py:1020`) and its slot check (`flow.py:1050`);
  - `_drive_wave.live()` (`flow.py:4555-4562`), newly switched from `holding.live(wave)`.

  So A gets no further beat, and every step of its wave leaves it out from then on.
- The steps after a wave still ask `holds` alone. A stays unbuilt, so it is never accepted,
  folded or published. Its results entry reads its own state (PLANNED), so the run exits 1.
  Its dependents are unmet in `_runnable` as before.

**Why the suite missed it.** As the adversary found, the fake builder rewrote the same
bytes on every spawn, so `_unchanged` could not fail.

- Test fixture: `_planted_again` (`test:223-234`, called at `test:214`) makes each later
  spawn of a planting builder write a `planted-again.txt` naming its spawn count into every
  watched bundle. Any relaunch now changes what `_unchanged` compares.
- New cell `HowTheNamingDoEnded.test_the_naming_do_is_not_run_again` (`test:542-561`).
  A, B and D are in one wave, A forges B, and D keeps the wave going. It asserts:
  - `spawned.count("issue_10") == 1`;
  - D reaches COMPLETE;
  - exactly one "driven no further" line for A, with the resume advice;
  - no `flow:   issue_10 [` abandon line;
  - B held and byte-identical.

### F2 — a hold line was never upgraded (a dependent later forged directly kept its dependent line)

**Fix:**

- `_said` is now `dict[name → reason last said]` (`flow.py:4225`).
- `_now` prints again when a bundle's reason differs from the one it last printed
  (`flow.py:4327-4333`).
- `_line(..., again=True)` (`flow.py:4347-4365`) adds: "The hold line this run printed
  for it earlier, and what that line told you to do, no longer stand."
- A reason only moves toward a naming: edge → not checked → do-named. `named` outranks
  `resting` at `flow.py:4323-4326`, and a naming is never removed. So a bundle gets at most
  three lines (docstring, `flow.py:4307-4313`).

**Cell.** `WhatBuildsOnIt.test_f_a_dependent_a_later_do_names_gets_a_named_bundles_line`
(`test:685-711`). C has `Depends on: B` (wave 1). A forges B, then D, later in wave 0,
forges C. The cell asserts:

- `holds[C] == "do-named"`;
- exactly one `flow: issue_30 held — ` line, which carries every element of a named
  bundle's line (`_says_all`) and "printed for it earlier";
- C is not spawned, drafted or published;
- B and C are byte-identical.

### F3 — five `live()` hunks in `_drive_wave` had no test that could fail

- **`flow.py:4564`** `_same_wave_starts(...)`: reverted to main's `wave`. The code reviewer
  is right that it is unreachable: `_drive_and_act` hands `_drive_wave` `holding.live(wave)`
  (`flow.py:5177`), and nothing names a bundle before `_drive_wave`'s first statement. The
  `live()` comment (`flow.py:4556-4561`) now says why the refusal records are readied for
  the whole wave. That hunk is gone, not kept as defence in depth.
- **`flow.py:4647`, `:4685`, `:4697`** (`_report_same_wave(live())` at the no-progress,
  all-terminal and budget exits) and **`flow.py:4693`** (the budget `_warn_abandoned`) are
  now bound by three cells in `DrivenNoFurtherInItsWave`. In each, A's builder also plants
  a same-wave refusal record and a §6 row into B (`_parked_refusal`, `test:1061-1073`).
  The cell asserts that the planted `why` never reaches stderr (`_wave_end`, `test:1075`):
  - `test_h_a_wave_that_stops_making_progress_reads_no_refusal_planted_in_it`
    (`test:1083`): binds `:4647`;
  - `test_h_a_wave_that_finishes_reads_no_refusal_planted_in_it` (`test:1087`): binds
    `:4685`;
  - `test_h_a_wave_whose_pass_budget_runs_out_reads_no_refusal_planted_in_it`
    (`test:1091-1103`): `max_passes = 2`, and D's sign-off sessions decide nothing. It binds
    `:4693` and `:4697`, and also the pass loop's `before` and `_build_all` over `live()`
    (`flow.py:4571`, `:4579`). Those two were green under single-hunk revert until this cell
    ran a second pass after the naming.
- The same sweep found three more behaviour hunks green. Each now has a cell that fails
  without it:
  - `_apply_recorded_decision(..., same_wave=checked)` (`flow.py:4663-4665`):
    `test_h6_a_recorded_accept_is_checked_against_no_named_bundle` (`test:1027-1058`). D
    already holds a recorded `accept`, and the pre-apply's sibling check must not count B.
  - The adoption claim release `for d in dropped + refused_on: claims.release(d)`
    (`flow.py:4148`, `main:flow.py:4100` `for d in dropped:`): this cell now runs under a
    real `drive_claim.run`. It asserts that the claim of the child refused for resting on a
    held bundle is released (`claims.holds(issue_60)` false) and the adopted one's is kept
    (`test:1146-1162`). The cell is
    `test_h7_a_child_that_builds_on_a_named_bundle_is_not_adopted`.

### The adversary's P3 — `and n not in done` (`flow.py:4325`) had no failing test

New cell `WhatBuildsOnIt.test_k_a_dependent_accepted_before_the_naming_is_not_held`
(`test:812-834`). With a live publisher, B is in wave 0, C (`Depends on: B`) in wave 1 and
A (`Depends on: C`) in wave 2; A plants into B. It asserts:

- C stays COMPLETE, is not in `holds` and gets no hold line;
- B's line says its push stands;
- B's carried branch is "unchecked";
- B is byte-identical.

Side effect, kept: A itself is held `do-named-edge` through C → B, because edges propagate
through a done bundle without holding it.

`_live_publisher` now records a `pr_url` (`test:396`). Without it the no-PR check held the
accepted C as "no-pr", which is what a real publish never leaves.

### The code reviewer's P3s, not changed

- **Efficiency.** `_now()` recomputed per query. Nothing is spent until a Do names
  something (`if not self._named` short-circuits). A cache would be keyed on four live
  collections the run mutates in place: `members` (adoption grows it), `done`, `pushed` and
  `edges`. That invalidation logic is new state with its own staleness class (a defect class
  the rubric names). It is not worth taking on for an O(bundles × names) cost at today's
  batch sizes. It is left for a follow-up if large resume batches show it.
- **`_report_late_rewrites` intersection** (`flow.py:5594`). Kept. `takers[name]` indexes a
  dict keyed by carried names, and the intersection is what makes that lookup safe for any
  `held` a future caller passes. It costs one set expression.
- **`if e.bundle.name in names` repeating `only=names`** (`flow.py:4620`). This is main's
  own line (`main:flow.py:4231`). Removing it is an unrelated cleanup, so the line is left
  as it is.

## 2. Docs and template, kept in step

- `docs/04-do.md:1058-1061`: one hold line per bundle, and a new line when its reason
  changes.
- `docs/04-do.md:1066-1068`: new bullet. The run runs no further Do of the bundle whose Do
  named another, and that bundle gets a line of its own.
- `docs/04-do.md:1076-1079`: the `lanes > 1` paragraph now says what a flow run does.
- `docs/09-configuration-reference.md:47` and `template/pdca.toml.jinja:44-48`: both
  carried "a wave of them can be refused on every pass until `max_passes`". With F1 fixed
  that is no longer true: a flow run drives neither bundle further, so the wave ends with
  none built rather than spinning. Both are reworded, and a repo-wide grep finds no other
  copy of the old wording. The template is a comment-only change. I rendered main's and the
  patched `pdca.toml.jinja` with jinja2 under `StrictUndefined` and parsed both with
  `tomllib`; both render and parse (`[driver].lanes = 1`). The render tests that would show
  this in T3 cannot run in this sandbox (§5).

## 3. Alternatives ruled out for F1, with their costs

- **S — leave A out only in the beat sweeps, keep `_drive_wave.live()` as v6
  (`holding.live(wave)`).** It is the same size: one line of `live()` differs. I ran it as
  mutation M3 (below), and it costs:
  - one extra pass per wave that holds a namer plus any other bundle;
  - `_warn_abandoned` then prints a second, contradictory account of A. Verbatim from the
    M3 run of `test_the_naming_do_is_not_run_again`: `flow: a full pass made no progress — 1
    bundle(s) left un-terminal and NOT published:` / `flow:   issue_10 [PLANNED] — resume
    with `pdca flow 10` once this run has ended (it still holds this bundle)`. That sits
    beside A's own "driven no further" line;
  - the all-terminal exit (`flow.py:4684`) can never be reached for such a wave.
  
  Rejected on behaviour, not size.
- **H — put the namer into the hold itself.** That means `_held_name` returns true for
  `by` of any naming, roughly
  `if name in self._now() or any(by == name for by, _ in self._named): return True`, plus a
  `_now` reason and a `_line` for it. Costs:
  - Every `holds`/`live` reader after the wave (17 call sites: `flow.py:4090`, `4104`,
    `4769`, `5177`, `5182-5197`, `5309`, `5315`, `5404`, `5422`, `5464`, `5504`, `5518`,
    `5521`) would then treat A's own files as untrusted. They are not: A's bundle is the one
    place its builder may write.
  - The edge closure in `_held()` would hold every dependent of A as `do-named-edge`, with
    a line telling the operator to "check issue_10 by hand" (`flow.py:4386-4390`). That
    advice is wrong.
  - `holds` would grow an entry whose state is fine. Every hold line says of its bundle
    that "the state of … must not be trusted" (`_why`, `flow.py:4338-4345`), so that line
    would be false for A.
- **A in `holds` with a new reason only, no driving change.** Cosmetic: A is PLANNED, so
  `cli._results_rc` already exits 1 for it. It would need a new constant, a `reasons()` case
  and a docs row, and it still relaunches A. It does not fix F1.

## 4. Mutation evidence (the rubric's "a test must be able to fail")

Scripts are under the worktree's `.pdca-scratch/` and are not part of the patch. Each
reverts one `-U0` hunk of the production diff, runs the module, and restores the tree. The
`git diff -- template/src` sha256 is `a73e41ad…` before and after.

**Per-hunk revert, 73 hunks: 57 red, 16 green.**

- All 16 green hunks are non-behavioural:
  - 13 are docstring- or comment-only: [001] [003] [005] [010] [034] [041] [047] [049] [051]
    [055] [057] [058] [065];
  - 2 are annotation-only imports under `from __future__ import annotations`
    (`queue.py:13`, `config.py:14`): [068] [071];
  - 1 is [072], the `Config.do_named` field declaration (`config.py:363-370`). It is
    behaviour-neutral by construction. `Config` is a plain (unslotted) dataclass, and both
    readers use `getattr(cfg, "do_named", None)`: the decorator (`flow.py:4506`) and
    `leaves._tell_run` (`leaves.py:7106`). It is kept, as `defer_settled_rows`
    (`config.py:362`) is, to declare the runtime-only attribute where `Config`'s fields are
    listed (`init=False`, so `pdca.toml` can never set it).
- The previously green behaviour hunks are now red:
  - [014] claim release: h7 cell;
  - [017] `before` over `live()`: budget cell;
  - [018] `_build_all` over `live()`: budget cell;
  - [026] recorded-decision `same_wave=checked`: recorded-accept h6 cell.
- [000] (`import functools`) and [015] (the `_Holding` block) are red because `flow.py` no
  longer imports.

**Targeted mutations of this round's code:**

| Mutation | Result | Cells that fail |
|---|---|---|
| M1 `_held_now` without `has_named` | red, 8 | `test_the_naming_do_is_not_run_again`; the wave-end cells "finishes" and "budget"; h1 two lanes; h6 ×2; h7 ×2 (child builds on a named bundle, named split child) |
| M2 `_said` back to `if n not in self._said` | red | `test_f_a_dependent_a_later_do_names_…` |
| M3 `_drive_wave.live()` holds only (alternative S) | red | `test_the_naming_do_is_not_run_again` |
| M4 `has_named` prints no line | red | `test_the_naming_do_is_not_run_again` |
| M6 re-said line without "no longer stand" | red | `test_f_a_dependent_a_later_do_names_…` |
| M5 `has_named` fails open on error | **green** | — |
| M7 / M8 `holds_name` / `covers` fail open (v6 code) | **green** | — |

M5, M7 and M8 are the `except Exception` branches that make `_Holding` "never raise". No
real input reaches them: each reads `Path.name` and tuples that `__call__` built from
`str()`. The module's design is that every cell drives behaviour through `flow_ids`,
"only symbols that exist on `main` are imported" (module docstring). So I did not add a
unit test that hands `_Holding` a fake path to force the branch: it would ERROR rather than
FAIL on the red leg and break that design. The branches stay fail-closed: a raise there
would escape the beat sweep, because `_held_now` runs outside `_isolate`. They are listed
here so the human can weigh them.

## 5. Gates run (all through the project's own scripts, from the instance root)

| Gate | Result |
|---|---|
| C4 `engine/scripts/run-verify.sh` (`PDCA_BUNDLE` = this output dir, `PDCA_WORKTREE` = the worktree) | **`PDCA-EVIDENCE: C4 PASS`**. Green leg 46/46 OK. Red leg (production hunks reverted) `FAILED (failures=43)`, 0 errors: every cell loads and fails on an assertion. Still green on the red leg, by design: (g) and the two `wave_mode = "none"` (i) cells. The tree was restored afterwards (same sha256). |
| T2 `engine/scripts/run-docs-check.sh` | `docs lint clean, site render + link audit clean` |
| host CI `engine/scripts/run-host-ci.sh` (cwd = worktree) | clean |
| `docs-check.yml` remaining steps | `.github/docs-check` tests 6/6 OK; `test_docs_permission_mode.py` 6/6 OK; `docs_links.py` (base copy) 0 broken of 720; `adr_index.py` (base copy) 0 problems |
| C5 `engine/scripts/run-prod-path.py` | `1 added driver-suite test(s) import the production package 'pdca_harness'` |
| T3 `engine/scripts/run-suite.sh` | see the T3 line below |
| commit hooks (`.pre-commit-config.yaml`: forbid-machine-local-files and gitleaks; the repo configures no formatter or linter) | gitleaks 8.21.2 `stdin --redact --ignore-gitleaks-allow` over `patch.diff` and each changed file: no leaks. No machine-local file is in the patch. Every added line is ≤ 100 columns except one Markdown table row in `docs/09-configuration-reference.md:47`, which was already longer on main. |

T3 (`run-suite.sh`, exit 1) failed only in ways this sandbox causes; none is in code the
patch touches:

- **Driver suite:** 4015 tests, `failures=1, errors=1, skipped=19`. The two are:
  - `test_leaf_workspace_admission…test_publisher_gh_finds_no_login_in_the_os_keyring_either`:
    `socket.socket(AF_UNIX)` raises EPERM in the sandbox;
  - `test_leaf_sandbox_install…test_real_installed_copy_nests`: the host's installed
    `/usr/local/lib/pdca-harness/sandbox-bin/bwrap` is not trusted by the leaf rule.

  I ran both again on the base, with the production change reverted through the same
  `git apply -R --exclude=…tests…` as C4, then restored the tree (same sha256). They fail
  identically there, so the cause is the environment, not this patch.
- **Root suite:** 56 tests, `errors=3`: `test_render_then_slice`,
  `test_namespaced_cli_name_reaches_every_rendered_command` and
  `test_update_compat.setUpClass`. Each copies the whole repo and hits the sandbox's
  read-denied `.mcp.json` placeholder in the worktree root (`[Errno 13] Permission denied`).
  This is the same as in v6. These are the tests that would render the changed
  `pdca.toml.jinja`; §2 records the direct render-and-parse check that stands in for them
  here.
- Every other driver-suite module, including all 46 cells of the new module, passes.

## 6. Self-refutation (forced)

- **(a) Genuine red?** Yes. C4's red leg reverts exactly the production hunks with
  `git apply -R --exclude=tests/* --exclude=template/tests/*`, and 43 of 46 cells FAIL on
  their own assertions. Every finding cell of this round is among them:
  - `test_the_naming_do_is_not_run_again`;
  - `test_f_a_dependent_a_later_do_names_gets_a_named_bundles_line`;
  - `test_k_a_dependent_accepted_before_the_naming_is_not_held`;
  - the three `test_h_a_wave_…` cells;
  - `test_h6_a_recorded_accept_…`.

  Beyond the whole-patch revert, each of this round's behaviour changes goes red on its
  own: M1-M4 and M6, and hunks [014], [017], [018] and [026] (§4).
- **(b) Production path?** Yes. Every cell drives the real `flow.flow_ids` →
  `_drive_and_act` → `_drive_wave` → beat sweeps → the real `leaves` Do. That Do has the
  real #1038 sibling check, `_tell_run`, copy-in refusal and retry wrapper. Check runs for
  real with empty gates and the stub reviewer. Faked are:
  - the builder spawn (`leaves._invoke_leaf_resilient`, or `leaves._invoke` for the retry
    cell);
  - the sign-off session and Act;
  - in the live-publisher cells, `publish.publish`, the text pre-pass, the fold, the
    same-wave check and a bundle's own base, each recorded as the module docstring says.

  They are faked at the agent or host boundary only. The hold logic under test (`_Holding`,
  `_held_now`, every `live()`/`holds` filter, `_tell_run`, `waves` edges, `queue only=`) is
  never faked. The new cells use only the faking the v6 module already used, plus
  `run_signoff_batch` routed through the same fake table. The h7 claims cell uses the real
  `drive_claim.run`.
- **(c) Fixture includes the fault?** Yes. The forging builder really writes into B and C
  (`sib._forge`). The real #1038 check names it, and the real refusal follows. Since this
  round, each relaunch of a planting builder also writes new bytes into every watched bundle
  (`_planted_again`). A relaunch therefore shows up in `_unchanged` as well as in
  `spawned.count`, closing the hole the adversary found (identical bytes per spawn). The
  wave-end cells plant a real `same-wave-refusal.json` and §6 row into B, which an unfiltered
  `_report_same_wave` would read and print. The recorded-accept cell gives D a real §6 and
  `signoff-decision`, so the real `_apply_recorded_decision` path runs. I fixed it after a
  first version whose D had no §6 and was routed into `_repair_unsignable` instead.

## 7. Not done / for the human

- The five carry-forward findings that need human judgment are not build work.
  They are in `deferred-findings.json`.
- Scope remains as the brief and its plan-review response set it:
  - the byte-identical clause holds under `lanes = 1` only;
  - no persistence across runs;
  - a later `pdca act` still reads a held bundle through `act.frozen_bundles`.
- No NEEDS-HUMAN external dependency: everything ran offline with the instance venv
  (Python 3.14.4), git and gitleaks.
- Not pushed, and no PR was opened.
