# build-notes — issue_1052 `builder-gate-input-integrity`, iteration 6

Withheld from the reviewer; written for the human at sign-off.

**Base.** `$PDCA_VERIFY_BASE` was unset in this Do. The worktree the driver handed me
(`$PDCA_WORKTREE`) is detached at `23aab39` ("pdca-integrate: issue_920"), which is `main` @
`0304352` plus #920's accepted patch. That is the brief's "main plus #920" base, and the
patch applies there.
- **Line numbers.** Every `path:line` below is on the **patched** tree (`23aab39` +
  `patch.diff`) unless it says "base", meaning `23aab39`.
- **Brief anchors that moved.** The brief's `leaves.py` anchors are on `0304352` and shift
  once #920 is in. On base, `_invoke` is `leaves.py:699`, `_invoke_leaf_resilient` `:837`,
  `_after_builder` `:4488`, `_do_build_command` `:4500`, `_settings` `:4058` and `_inert`
  `:4081`.
- **Brief anchors that did not move.** The `worktree.py` anchors are as the brief cites:
  `rebuild_for_gate` `:245`, `stage` `:323`, `ensure` `:375`, `_overflow_create` `:535`,
  `for_publish` `:566` and `for_gate` `:619`.

**Scope of this iteration.** It follows the round-5 ruling: "keep the slice whole … The
round-4 fixes stand. Rebuild narrowly for exactly these 3 findings … Touch nothing else."
- **Untouched since v5.** Everything in v5 that the three findings do not reach is
  byte-identical: `progress.py`, `sweep.py`, `pdca.toml.jinja` and `test_driver_slice.py`.
  So is every part of `leaves.py`, `worktree.py` and the test that the deltas below do not
  touch.
- **v6 delta against a true v5 build** (base + v5 `patch.diff`, `git diff --no-index`):

  | File | v6 delta (+/−) |
  |---|---|
  | `leaves.py` | +112 −14 |
  | `worktree.py` | +50 −17 |
  | test | +161 −19 |
  | docs 04 | +55 −31 |
  | docs 07 | +13 −10 |

- **Production diff size.** Now 120,712 bytes, against 112,369 at v5, measured the same
  way. The 150 KB threshold you cited is not reached.

## Read this first — the round-5 ruling, finding by finding

| # | Finding (round 5) | What changed | Red cell (via `driver.advance`) |
|---|---|---|---|
| 1 | An interactive Do whose memory wrapper exits before the exec probe left the held lane detached, and the Do reported exit 0 | `_exec_watched`'s `started()` returns `False` when the probe never ran (`leaves.py:918-930`, the `False` at `:925`). `_invoke`'s interactive branch keeps that (`ran`, `:819`) and, once the session ends, raises `LeafError(rc, argv, produced=True, …)` (`:825-831`). Do's `except BaseException` sees `run["spawned"]` still 0, puts the lane back and re-raises (`:4847-4854`). | `test_a_wrapper_that_exits_before_the_probe_puts_it_back` (test `:1168`). The wrapper is `sh -c 'exit 42'`. The interactive leg is the red; the headless leg is a guard. |
| 2 | A `#!/usr/bin/env [flags] X` script with `X` missing counted as started | New `_env_shebang_missing` (`leaves.py:950-1011`). `_invoke` calls it before either spawn, only when `on_spawn` is given (`:788-797`), and raises `FileNotFoundError(ENOENT, …, X)` when `X` is missing. Exit 127 is read nowhere: "127" appears in the added code only in comments and the probe's own `os._exit(127)`. | `test_a_builder_script_whose_env_interpreter_is_not_there_puts_it_back` (test `:1096`): on Linux, 4 lines × {unwrapped, `env --`, real `systemd-run`} × {headless, interactive} = 24 subtests. Guard: `…_is_there_starts` (test `:1138`), 12 subtests. |
| 3 | `_lane_settings_ok` must refuse any non-sparse `config.worktree` setting, whatever git copied | `_lane_settings_ok(gitdir)` is now only `leaves._settings(<lane config.worktree>) == ()` (`worktree.py:224-238`). The copy exception is gone: the `leaves._inert(now, None, (copied,))` leg and the primary `rev-parse` that fed it. New `_added_refused` (`:241-260`) names the file on the three paths that have just run `git worktree add`: `rebuild_for_gate` `:1009`, `stage` `:1095` and `ensure` `:1181`. | `test_a_lane_config_worktree_git_copied_from_the_main_checkout_is_refused` (test `:1987`). It replaces round 5's green guard at the old `:1883`. |

Where the docs say so:
- **Finding 1:** docs 04 `:361-372`, the memory-bound paragraph ("A wrapper that fails
  before it runs the probe fails the Do with its own exit, an interactive Do's too…"), and
  docs 07 `:689-697`.
- **Finding 2:** the wording is narrowed.
  - docs 04 `:347`, refused-launch: "a script whose `#!` line names an interpreter that is
    not there, or whose `#!/usr/bin/env` line names a command the builder's `PATH` lacks".
  - docs 04 `:368`, memory-bound: "(the interpreter the kernel itself executes)".
  - docs 04 `:374-382`, a new paragraph ending "An exit status of 127 alone never counts
    as a builder that did not start".
  - docs 07 `:689-697`.
  - The trampolines that remain are in docs 04 "What it still does not cover",
    `:669-677`. That bullet lists `#!/bin/sh` running `exec node …`, a bwrap argv whose
    inner command is missing, and the `env` lines the check does not judge.
- **Finding 3:**
  - docs 04 `:521-526`, "No other repository": "it may set sparse checkout's own keys and
    nothing else. That holds for what `git worktree add` copies there from the main
    checkout's own `config.worktree` too …". This includes the refusal naming the lane's
    `config.worktree` and the way out.
  - The stale v5 bullet "A main checkout whose own `config.worktree` changes…" is gone.

### Two corrections beyond the literal list — please weigh them against "touch nothing else"

Both sit inside this round's own findings, and each fixes a claim of this patch that would
otherwise be false. I flag them so you can decide.

1. **docs/07-crosscutting.md:1290-1294 (the sweep paragraph).** v5 wrote that the sweep
   leaves a lane as is when its `config.worktree` "sets more than sparse checkout's own keys
   and what `git worktree add` copied there". That was v5's rule, and finding 3 made it
   false. It now reads "(what `git worktree add` copied there from the main checkout's own
   included)". This is 2 changed lines plus a reflow of the 5 lines after them (≤ 90
   columns), in a paragraph that is all this slice's own.
2. **Linux `env` lines with no `-S`, in fix 2's own new function.**
   - **The kernel rule.** Linux hands `env` all that follows it on the `#!` line as one
     argument (`binfmt_script`), and only `env -S` splits it.
   - **What that does to two common lines.** `#!/usr/bin/env sh -e` has `env` look for a
     command named `sh -e`, and a CRLF script's `#!/usr/bin/env sh\r` looks for `sh\r`.
     Both exit 127 with "No such file or directory", and the builder never starts. I
     checked both on this host (uutils `env` 0.10.0, Linux 7.0). This is the classic
     "use -[v]S to pass options in shebang lines" failure.
   - **What my first cut did.** It split every line as `env -S` would and looked up `sh`.
     It found it and counted a builder that never started as started, so the lane was not
     put back. Meanwhile docs 04 said the driver "looks `X` up".
   - **The change.** On Linux, unless the rest of the line begins with `-S`, `X` is all
     of it, spaces and all (`leaves.py:988-991`). A rest that begins with another option,
     or holds an `=`, is not judged: `env` parses it as options or as an assignment.
   - **Elsewhere.** Systems that split the line themselves keep the split model.
   - **Test and docs.** The env cell gains the two Linux-only lines (`sh -e`, `sh\r`) and
     now asserts the exact name (`raised.filename`). The docs 04 paragraph (`:374-382`)
     and the residual bullet (`:674-677`) say so.

   The size is +30 −16 within `_env_shebang_missing`, docstring included: the function
   grows from 48 to 62 lines. That covers the Linux branch, the loop restructured around
   it, and the docstring. It also fixes one latent bug in my own new code: the `env` path
   is now checked relative to the spawn's `workdir`, not the driver's cwd.

## Fix 1 — interactive wrapper that exits before the probe

- **Why it was wrong.** An interactive leaf's non-zero exit is not an error, because it is
  how a human leaves the session. So when the memory wrapper died before running
  `_EXEC_PROBE`, `_invoke` returned normally. `run["spawned"]` stayed 0, but
  `_do_build_command` puts the lane back only in its `except BaseException` (`:4847-4854`),
  so nothing put it back. Do went on to `_after_builder` and reported exit 0.
- **Why the raise is in `_invoke`.** That is the one place that knows the probe never ran.
  The interactive branch already uses `_exec_watched` (`:816-818`). `started()` now
  returns `False` when the pipe never got the probe's `+`, instead of silently returning
  `None`. `_invoke` then raises `LeafError(rc, argv, produced=True, output="the memory
  bound's wrapper exited {rc} before it ran the leaf's command, so the leaf never
  started")`.
- **No retry.** `produced=True` makes it not transient, so `_invoke_leaf_resilient`
  does not retry it. That matches how a stream-less headless failure is classed
  (`produced or not use_stream`, `:870`). The failure is the wrapper's, before any leaf
  existed, and retrying it would just wrap again.
- **The error log.** The raise reaches `build.error.log` through the resilient wrapper as
  any `LeafError` does.
- **Headless is unchanged.** The wrapper's own non-zero exit already raised (`:859-870`)
  with `spawned` at 0, so the lane was put back. That is the guard leg of the cell.
- **Rejected: option A.** This was the ruling's literal phrasing: in `_do_build_command`,
  treat a *normal return* with `run["spawned"] == 0` as a refused launch.
  - **Cost.** Every faked builder in the suite returns normally without calling
    `on_spawn`. `grep -l _invoke_leaf_resilient template/tests/*.py` lists 14 files.
    Thirteen of them, holding 41 `_invoke_leaf_resilient` sites, never call `on_spawn`.
    Only this test's `_Fake` does (test `:141-142`, `:561-562`).
  - **What would break.** Under option A, each faked Do in those 13 files would turn into
    a refused launch. Every fake would need an `on_spawn()` call added, which means edits
    in 13 test files outside this slice.
  - **What it gains.** Option B (`:819`, `:825-831`, and `started()` returning a bool:
    +10 lines) reaches the same end result. A Do whose builder never started fails, and
    its held lane goes back whole. Option B also keeps "the builder started" decided in
    exactly one place, the probe.
- **Not coded: headless, wrapper exits 0 without running the probe.** In production this
  cannot happen. `_memory_cap_prefix` builds only `systemd-run … --` argv
  (`_resolve_memory_cap`, `leaves.py:338`), and `systemd-run` exits 1 when it runs
  nothing. The `_exec_watched` docstring states that assumption (`:902-904`). Coding it
  would take about 5 lines: wrap `started` to keep its result, then raise when it was
  `False` and `rc == 0`. I left it out under "touch nothing else".

## Fix 2 — `#!/usr/bin/env [flags] X`

- **When it runs.** Only when `on_spawn` is given, which only Do's builder passes. Every
  other leaf spawn is byte-identical to before. It runs before the interactive and the
  headless spawn alike, so it covers unwrapped, `env --` and `systemd-run` the same way.
- **How it reads the script.**
  - The command is found as the spawn finds it: on the run's `PATH`, from `run_env`, with
    relative entries resolved against `workdir`, or from `workdir` when it has a `/`.
  - At most 256 bytes are read (`_SHEBANG_MAX`, Linux's `BINPRM_BUF_SIZE`), with
    `O_NONBLOCK` and only from a regular file, so a FIFO never blocks the driver.
  - The line is judged only when it ends inside those 256 bytes, its interpreter's
    basename is `env`, and that interpreter is executable.
- **How it reads the line.**
  - Linux with no leading `-S`: the whole rest of the line is `X`. A rest that starts with
    `-` or holds an `=` is not judged.
  - Split lines, cut at spaces and tabs: `-S`, `-v`, `--split-string`, `--debug` and
    `NAME=VALUE` words are passed over. `PATH=…` is not judged. Any other option (`-i`,
    `-u`, `-C`, `-P`) is not judged. An `X` with a quote, `$` or backslash is not judged
    either, since `env -S` would rewrite it.
- **Never raises.** On `OSError`/`ValueError` it returns `None`, and `None` means the old
  behaviour: the builder counts as started.
- **Option c, as ruled, is not used.** Nothing reads exit 127. A builder that ran and
  exited 127 still counts as started.
- **Checked against the real kernel and `env`.** For each of 16 `#!` lines, a scratch
  script was run for real; its body writes a marker. A check that names a missing command
  must never be one whose script starts. There were 0 such false refusals:

  | `#!` line | check says | really ran / rc |
  |---|---|---|
  | `/usr/bin/env no-such-interp` | `no-such-interp` | no / 127 |
  | `/usr/bin/env -S no-such-interp --flag` | `no-such-interp` | no / 127 |
  | `/usr/bin/env -Sno-such-interp` | `no-such-interp` | no / 127 |
  | `/usr/bin/env -S FOO=1 no-such-interp` | `no-such-interp` | no / 127 |
  | `/usr/bin/env sh -e` (no `-S`) | `sh -e` | no / 127 |
  | `/usr/bin/env sh\r` (CRLF) | `sh\r` | no / 127 |
  | `/usr/bin/env "sh"` | `"sh"` | no / 127 |
  | `/usr/bin/env -v sh` (no `-S`) | not judged | no / 125 (residual) |
  | `/usr/bin/env A=1 sh` (no `-S`) | not judged | no / exec loop (residual) |
  | `/usr/bin/env sh`, `-S sh -e`, `-S -v sh`, `-S A=1 sh`, `-Ssh -e`, tab, extra spaces | not judged / there | yes / 0 |

  A scratch smoke run called `_env_shebang_missing` directly on 26 `#!` lines and 4 lookups.
  - The lines include a relative `./x`, `#!` alone, `#!/usr/bin/env` alone, a relative
    `#!env`, a missing `env`, `-S PATH=…` and `-S -i`.
  - The lookups were a script found only on `run_env`'s `PATH`, the same script off it, a
    FIFO as the command, and an interpreter found only on `run_env`'s `PATH`.
  - All 30 matched what I expected.
- **Cost per Do spawn:** one `which` for the command, one `open`, one read of ≤ 256 bytes,
  and at most one `which` for `X`.

## Fix 3 — no `config.worktree` exception

- **The check.** `_lane_settings_ok(gitdir)` (`worktree.py:224-238`) reads the lane's
  `config.worktree` with `_small_file(…, leaves._CONFIG_READ_MAX)` and #1029's
  `leaves._settings`. The lane passes only on `()`: the file is absent or sets
  sparse-checkout keys only. A file that is unreadable, over the cap, or not plain
  settings gives `None` and fails, which is fail-closed. Deleted from v5's version, which
  took `(wt, gitdir)`:
  - the `_git_out(primary, "rev-parse", "--absolute-git-dir")` call in the main checkout;
  - the read of that checkout's `config.worktree`;
  - `return leaves._inert(now, None, (copied,))`.
- **Why `_added_refused` and the three fresh-add checks were needed.** With the exception
  gone, a lane that `git worktree add` has just made, from a main checkout with
  `user.name` in its `config.worktree`, already fails `_lane_git_dir`.
  - **Before this fix.** `ensure`, `rebuild_for_gate` and `stage` then went on to
    `_not_base`, `_reset` and similar, which run no git there. They refused with
    messages that did not name the file. The cell's Do #1 shows it: mutant 3b's failure
    says "… not found in '…Do refu…'".
  - **What the ruling asks.** "a refusal naming the file".
  - **What `_added_refused` (`:241-260`) returns.** `""` when `_lane_git_dir` accepts the
    lane. When the lane's settings are the reason, a reason naming
    `<gitdir>/config.worktree` and the way out. Otherwise the existing generic reason.
  - **Where it is called.** Right after each successful `worktree add`. Each call site
    has the same shape as the `_not_base` refusal right below it, owner-stamp unlink
    included: `rebuild_for_gate` `:1009-1013` raises `WorktreeError`; `stage`
    `:1095-1099` prints the reason and returns `None`; `ensure` `:1181-1185` does the
    same.
- **Unchanged paths.**
  - **The found-lane paths keep their messages.** They already name `config.worktree`;
    see `ensure` `:1163-1170`. The cell asserts that for the found lane.
  - **Overflow and publish trees.** `_overflow_create` and `for_publish` are not lanes,
    and no builder ever had them. They are made after the builder stopped and never go
    through `_lane_git_dir`. The call sites are `:248`, `:332`, `:481`, `:1205`, `:1216`,
    `:1234`, `:1266` and `leaves.py:5373`.
- **What you accepted in the ruling.** A main checkout with any per-worktree setting of its
  own now gets no lane at all, a freshly made one included. Do #1 and every later Do
  refuse, the gate read raises, `pdca try` has nothing to try, and the sweep leaves the
  lane as is. Each refusal names the lane's `config.worktree`. The way out is documented
  and exercised by the cell: `git config --worktree --unset …` in the main checkout, then
  `git worktree remove --force <lane>`.

## The cells (test `template/tests/test_gate_input_integrity.py`, 2109 lines)

Every cell runs `driver.advance` from PLANNED, as in the rest of the suite. Fix 3's cell
also runs `worktree.for_gate`, `worktree.stage` and `sweep.sweep`.

- **`ARefusedLaunchLeavesAHeldLaneWhole.test_a_wrapper_that_exits_before_the_probe_puts_it_back`** (`:1168`)
  - Setup: `_memory_cap_prefix` patched to `["sh", "-c", "exit 42", "wrapper"]`. The real
    `_invoke` is wrapped in `mock.Mock(wraps=…)` only to count calls.
  - The builder is `[sys.executable, "-c", "open(<ran>, 'w').close()"]`, so it would leave
    a marker if it ran.
  - For interactive (red) and headless (guard), it asserts: exactly one spawn; no marker;
    `LeafError` with `returncode == 42`; state PLANNED; `_on_its_branch` (`:877`), meaning
    HEAD names the held branch, index and files are that branch's tree, and
    `git status --porcelain --ignored` is empty.
- **`…test_a_builder_script_whose_env_interpreter_is_not_there_puts_it_back`** (`:1096`)
  - Cases: `#!/usr/bin/env no-such-interp` and `#!/usr/bin/env -S no-such-interp --flag`.
    On Linux it adds `#!/usr/bin/env sh -e` and `#!/usr/bin/env sh\r`.
  - Each runs × {unwrapped, `env --`, the real `systemd-run --user --scope … --` from
    `_resolve_memory_cap("1G")`} × {headless, interactive}.
  - Asserts: one spawn, `FileNotFoundError`, `raised.filename` equal to the missing name,
    and `_on_its_branch`.
  - Skips: the systemd-run legs skip on a host with no user manager. On this host they
    ran in the direct suite; they skip inside the root suite's rendered slice.
- **`…test_a_builder_script_whose_env_interpreter_is_there_starts`** (`:1138`), the guard.
  - Cases: `#!/usr/bin/env sh` and `#!/usr/bin/env -S sh -e`. The script writes a marker
    and exits 3.
  - Asserts: one spawn, no `FileNotFoundError`, and the marker exists. It is green on
    base by design, and it keeps fix 2 from refusing builders that do start.
- **`NoLaneStateIsHonoured.test_a_lane_config_worktree_git_copied_from_the_main_checkout_is_refused`** (`:1987`)
  - Setup: `extensions.worktreeConfig=true` and `user.name` in the main checkout's own
    `config.worktree`.
  - Do #1 makes the lane. If git did not copy the file, the cell skips (git < 2.36). Here,
    with git 2.53, it copies, and the cell ran: see the red evidence below.
  - Do #1 refuses with 0 builder calls and PLANNED, and stderr names the full path of
    `<gitdir>/config.worktree`. Do #2, which finds the lane, refuses naming
    `config.worktree`.
  - For the lane found and for one made afresh, the gate read raises `WorktreeError`
    naming it, and `pdca try` returns `None`.
  - The sweep line names the lane, `config.worktree` and "left as is".
  - Primary refs and `.git` are unchanged.
  - The way out (unset, remove) gives a built bundle whose gate read is whole
    (`_gated_whole`).

## Mutation table — each v6 fix reverted alone, on top of the full patch

Run: `__pycache__/scratch6/mutate.py`, git-ignored scratch inside the worktree.
- **How it works.** For each mutant it makes one exact string edit to a production file,
  runs the named cells under `timeout 900` with a fresh `PYTHONPYCACHEPREFIX`, then
  restores the file and checks the restore by sha256.
- **Why the fresh `PYTHONPYCACHEPREFIX`.** Same-size mutants written in the same second
  otherwise reused stale `.pyc`. That happened to me once.

| Mutant | Edit | Result |
|---|---|---|
| 1 | `if not ran:` → `if False:` (`leaves.py:825`) | wrapper cell red, interactive only: `None is not an instance of LeafError` |
| 2 | the env preflight off (`:788`) | env cell red in 24/24 subtests: headless `LeafError(127, …)`, interactive `None`. Guard green. |
| 2b | only the Linux whole-rest branch off (`:988`) | env cell red in 12/24: exactly the `sh -e` and `sh\r` lines. Guard green. |
| 3a | v5's copy exception put back in `_lane_settings_ok` | copied cell red: `1 != 0 : the builder was launched`. The killed-driver filter cell (`:1886`) stays green. |
| 3b | `ensure`'s `_added_refused` check off (`:1181`) | red: Do #1's refusal does not name `<gitdir>/config.worktree` |
| 3c | `rebuild_for_gate`'s check off (`:1009`) | red: `the gate read went ahead` (lane made afresh) |
| 3d | `stage`'s check off (`:1095`) | red: `pdca try went ahead` (lane made afresh) |

## Refutation — answered, with evidence

- **(a) Genuine red with the fix reverted? Yes.**
  - **C4 on the final patch.** `engine/scripts/run-verify.sh` reverts all production
    hunks and keeps the test. It reported `C4 PASS — red without the fix, green with it`.
    - Green leg: `test_driver_slice` 118 OK and `test_gate_input_integrity` 49 OK.
    - Red leg: `test_gate_input_integrity` FAILED (failures=131, errors=0). That is 12
      more than before the Linux lines were added, which are those 12 subtests.
      `test_driver_slice` has errors=1, the known v5 `mock.patch.object(…,
      "_lane_git_dir")` AttributeError on base; it is not evidence either way.
  - **The v6 cells on base:**
    - wrapper cell: interactive `None is not an instance of LeafError`; headless `lane-own
      moved`, because base neither detaches nor puts back;
    - env cell: 24 subtests red;
    - copied cell: `1 != 0 : the builder was launched`;
    - guard: green, as designed.
  - **Narrower evidence that each v6 change binds.** The mutation table above reverts each
    change alone on the full patch.
- **(b) Production path? Yes.**
  - **The Do path is real.** Do goes through `driver.advance` → `leaves.do_build` →
    `_do_build_command` → `_do_build_launch` → `_invoke_leaf_resilient` → the real
    `_invoke`.
  - **The spawns are real.** Real subprocess spawns of a real script. The real
    `/usr/bin/env` and the real `systemd-run --user --scope`, so a real exec probe over a
    real pipe. A real `sh` as the failing wrapper.
  - **The stand-ins, all named.**
    - The wrapper argv, through `_memory_cap_prefix`. It is only the `argv` prefix; the
      probe and pipe in `_exec_watched` are production.
    - The call counter, `mock.Mock(wraps=leaves._invoke)`.
    - In the fix-3 cell, the brief's `_Fake` builder, which the cell asserts is never
      reached.
  - **Fix 3 runs real git and the shipped functions.** Real git 2.53, real
    `extensions.worktreeConfig`, real `git worktree add` copying, and the production
    `worktree.for_gate`, `stage` and `sweep.sweep`.
- **(c) Fixture includes the fault? Yes.**
  - **The missing interpreter really is missing.** The table above shows those lines
    exiting 127 with no marker.
  - **The wrapper really exits before the probe.** The builder's marker is asserted
    absent.
  - **The main checkout really holds a per-worktree setting, and git really copies it.**
    The cell reads the lane's file and skips if git did not copy it. The red legs above
    prove it ran here.

## Gates and hooks, on the final tree

- **C4 PASS**, as above. After C4 the worktree's diff is byte-identical to `patch.diff`
  (`cmp`).
- **T2 PASS** (`engine/scripts/run-docs-check.sh`): lint OK, 72 pages, link audit OK.
- **T3, advisory** (`engine/scripts/run-suite.sh`, final tree): rc 1.
  - Root suite: 52 tests, failures=1. The one failure is `test_render_then_slice`, whose
    rendered slice ran 3454 tests with failures=1, skipped=24.
  - Driver suite: 3454 tests, failures=1, skipped=2.
  - Every failure is the same cell, named below. There are no others.
  - The rendered slice's skips went from 20 to 24, my previous T3 run of this iteration
    being the 20. The 4 extra are the systemd-run sub-cases of the two new Linux env lines
    (2 lines × 2 modes). They skip where `systemd-run --user --scope` cannot run, which
    is so inside the rendered slice. The direct driver suite's skipped=2 is unchanged, so
    the systemd-run legs ran there.
  - **Out of scope.** The one failing cell is the brief's out-of-scope "T3's pre-existing
    publisher PATH red":
    `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets
    (family='claude', interactive=True)`, `['PATH'] != []`.
  - **Base fails it too.** I re-ran it on a pure export of base `23aab39` in this
    session, and it fails the same way (`FAILED (failures=1)`, the same `['PATH']` diff).
    It is the cause of the "Failing gate: T3" line in rounds 4 and 5 too.
  - **Two places, one cell.** It fails in the driver suite and again inside the root
    suite's `test_render_then_slice`.
- **gitleaks** (`gitleaks stdin`): clean on `patch.diff` and on each of the 9 files. The
  patch has 0 personal or host paths.
- **Formatting.** The target's commit hooks are the machine-local-file guard and gitleaks;
  there is no formatter and no Python lint config. Added production lines are ≤ 98
  columns. v6-added test lines are ≤ 96; the five 99–100-column test lines are v5's and
  untouched. Docs lines are ≤ 90.
- **Targeted.** `ARefusedLaunchLeavesAHeldLaneWhole`: 14 OK, with the systemd-run legs
  running on this host.

## Residuals (what this still does not do)

- **Launchers that start although the builder they run does not.** Listed in docs 04
  `:669-677`, so a reused lane is not put back:
  - `#!/bin/sh` running `exec node …`;
  - a bwrap argv whose inner command is missing;
  - the `env` lines not judged: `-i`, `-u`, `-C`, `-P`, `PATH=`, and a quoted or
    `$`-expanded command after `-S`. On Linux, also a line with no leading `-S` that
    begins with another option or holds an `=` (rc 125 or an exec loop, per the table
    above).
  - In each case the lane is left detached at the base, and no ref moves.
- **Headless wrapper that exits 0 without the probe.** Not coded; see Fix 1. It is
  unreachable with the one wrapper the driver makes.
- **Main checkouts with per-worktree settings get no lane.** Accepted in the round-5
  ruling, with the way out documented.

## Process notes

- **Scratch.** All of it lives in the worktree's git-ignored `__pycache__/scratch6/`:
  - the v5 build and a base export;
  - the mutation runner and smoke scripts;
  - gate logs: `C4-verify-v3.log`, `T2-docs-v3.log`, `T3-suite-v2.log` and
    `mutants-final2.log` / `mutant2.log`.

  I ran no cleanup, `rm` or `git stash`.
- **The test file in the patch.** It entered the patch through `git add -N` and
  `git diff HEAD`; `git reset -q --` then undid the intent-to-add.
- **No commit, push or PR.**
- **No external dependency missing.** Python 3.14.4, git 2.53.0, systemd 259 and uutils
  `env` were all present. No NEEDS-HUMAN.
