# Build notes — #1052 builder-gate-input-integrity (iteration 5)

**Base built on:** the lane worktree `$PDCA_WORKTREE` (`pdca-harness.pdca-wt-l0`) at
`23aab39`, which is `main` @ `0304352` plus #920's accepted `patch.diff`. `$PDCA_VERIFY_BASE`
was unset. Every `path:line` below is in the patched file (`23aab39` + this `patch.diff`)
unless marked `base:` (`23aab39`) or `v4:` (`23aab39` + iteration 4's `patch.diff`, the code
the round-4 ruling cites).

`patch.diff` is against `23aab39`. It applies cleanly to a fresh `git archive 23aab39`
export, and the 9 files it gives are byte-identical to the worktree's. The test is in the
bundle at the path the brief names, `template/tests/test_gate_input_integrity.py`, identical
to the patch's copy.

## Read this first — what iteration 5 does about the carry-forward

The round-4 ruling: keep the slice whole, rebuild narrowly for exactly 3 findings, each with
a red cell driven through `driver.advance` / `sweep` as in the existing suite, and touch
nothing else. That is what this iteration does:

| # | Finding | Fix | Cell |
|---|---|---|---|
| 1 | `config.worktree` smudge filter after a killed driver | `_lane_git_dir` refuses it (`worktree.py:224-244`, `:275-276`); Check's reviewer target goes through it too (`leaves.py:5268-5275`) | `test_gate_input_integrity.py:1781-1881` (Check leg `:1852-1874`), guard `:1883-1902` |
| 2 | no lane re-check between builder retries | the lane is checked before each retry (`leaves.py:4895-4906`) | `:542-592` (guard subtest first) |
| 3 | a wrapped command that never starts | an exec probe replaces v4's `shutil.which` preflight (`leaves.py:853-913`, `progress.py:250-261`) | `:1060-1090` |

- **Nothing else is touched.** Against v4, `sweep.py` and `pdca.toml.jinja` are
  byte-identical. The only other changes are this round's wording (the three refusal
  messages in `worktree.py`, docs 04 and 07) and a fixture change in one existing test,
  forced by fix 1 (below).
- **Not done:** the code-review P3 cleanups (a shared base-tree setup helper, passing a
  checked gitdir to `attached` / `head`), as the ruling says.
- **Red cells:** each of the 3 is red on base, red on exact v4 code, and red when its own
  fix alone is taken out (mutation table below).
- **Guards:** the 2 guards pass on base, on v4 and on this patch.

Three points for the human's eye:

- **Fix 1 accepts one thing beyond sparse keys.** The ruling's literal words are "refuse a
  lane whose config.worktree holds any setting other than sparse-checkout's (reuse #1029's
  `_settings` / `_inert` parsing)". `_inert` (`base: leaves.py:4081`) accepts one thing
  more: exactly what `git worktree add` copied there from the checkout it ran in.
  - Since git 2.36, `worktree add` copies the main checkout's own `config.worktree` into
    every lane it makes (`core.worktree`, and a true `core.bare`, taken out).
  - Without that exemption, a main checkout with any per-worktree setting of its own
    would have every lane refused, Do #1 included.
  - So the check calls `_inert` itself (`worktree.py:244`), with nothing recorded at launch,
    since a killed driver held nothing.
  - Mutant 1b and the guard cell pin that exemption. Veto it and mutant 1b is the code.
- **Fix 1 also covers Check's reviewer.** I audited "every lane git call must go through
  it" and found one route outside `worktree.py` that did not.
  - Check's review, and every advisory leaf, takes the lane from `_reviewer_target` and hands
    it to `_reviewer_repo`. That runs `git archive` and `git rev-parse` there, as the driver
    (`leaves.py:5338`, `:5342`).
  - `git archive` runs the smudge filter that the lane's `config.worktree` and
    `core.attributesFile` name. I checked that by experiment; so does the cell's Check leg
    under mutant 1c.
  - `_reviewer_target` now hands the lane on only when `_lane_git_dir` accepts it
    (`leaves.py:5275`). For a refused lane it returns None, so the reviewer grounds on the
    diff alone, as it does when there is no target.
  - Cost: +6/−1 in `leaves.py`, +2/−1 in docs 04, the cell's Check leg (`:1852-1874`) and
    the fixture change below.
  - If you read the ruling as narrower than this, the revert takes out more than mutant 1c's
    one line. It also removes:
    - the docstring paragraph (`leaves.py:5268-5271`);
    - the docs 04 words (`:491-492`, `:515-516`);
    - the Check leg, and the `test_driver_slice` change.
- **One existing test's fixture changed.** `test_driver_slice.py:296-304`
  `test_prefers_worktree_over_sibling` uses a bare directory as the lane. The reviewer check
  now refuses that directory.
  - The test now mocks `worktree._lane_git_dir` too (`:303`, comment `:299`), +3/−1.
  - The real check on a real, clean lane is still covered by an unchanged suite:
    `test_reviewer_target_git.py:170-224` makes a real lane with `rebuild_for_gate` and runs
    the real `_run_review_sandboxed`, and `:224` asserts that the lane is handed on. That
    suite passes on this patch.
  - Because the patch now touches `test_driver_slice.py`, C4 runs it as a bundle test: the
    instance's `engine/scripts/run-verify.sh:131-140` takes every test file the patch
    touches. With the fix it is green (118 OK). On the red leg it gives one ERROR, an
    `AttributeError`, because the mock names `_lane_git_dir`, which this slice adds.
  - That error is not evidence for the fix. C4's red rests on `test_gate_input_integrity`'s
    own 104 assertion failures, with 0 errors.
  - **Rejected:** `create=True` on that mock (+1 line). The test would then be green on base
    too, so C4's red would rest on the brief's test alone. But the flag matters only on a
    tree without this slice, and on the target branch it reads as hiding a missing
    attribute. Say if you want it.

## Fix 1 — a `config.worktree` smudge filter after a killed driver

**What was wrong (v4).** `v4: worktree.py:224-256` `_lane_git_dir` checked the lane's
`.git`, `commondir`, `gitdir`, `HEAD` and `reftable`, then ran git in the lane
(`v4: :249`). Every lane git after it ran under whatever the lane's
`<common>/worktrees/<lane>/config.worktree` names; git applies that file when
`extensions.worktreeConfig` is on.
- #1029 puts that file back only from `_after_builder`, which needs a live driver.
- The next Do's #1029 launch scan (`base: leaves.py:4199` `_scan_git`) refuses only a
  `core.worktree` that moves the work tree (`base: :4095` `_moves_work_tree`).
- So after a killed driver, the next Do's `reset --hard`, the gate read, `pdca try`, the
  sweep and a put-back all ran a builder-named `filter.x.smudge` as the driver.
- And Check: `v4: leaves.py:5192-5207` `_reviewer_target` handed on any lane
  `worktree.path` named, and `_reviewer_repo` ran `git archive` there (`v4: :5270`).

**The change.**
- `worktree.py:224-244` `_lane_settings_ok(wt, gitdir)`:
  1. It reads the lane's `config.worktree` with v4's own reader (`_small_file`, 64 KiB cap
     `leaves._CONFIG_READ_MAX`, no link followed, no FIFO waited on).
  2. If that reads as nothing but sparse checkout's keys (`_settings(now) == ()`,
     `:238-239`), the lane passes and no git is run.
  3. Otherwise it reads the main checkout's own `config.worktree` (`:240-243`, its git dir
     asked of git in the **main checkout**, never the lane).
  4. It answers with #1029's own rule: `leaves._inert(now, None, (copied,))` (`:244`).
- **Fail closed:** an unreadable or oversized file reads as `None` in `_settings`, and
  `_inert` returns False.
- **The call:** `worktree.py:275-276`, in `_lane_git_dir` after the `HEAD` and `reftable`
  checks and before the first git there (`:277`).
- **Check's reviewer:** `leaves.py:5268-5275`. `_reviewer_target` returns the lane only
  `if worktree._lane_git_dir(wt) is not None`, else None. There is no fallback to the
  sibling checkout: a refused lane is not swapped for another tree.
  - Both callers of `_reviewer_repo` take their target from it: the review (`:6809-6810`)
    and every advisory leaf (`:7232-7233`).
  - With the target None, `grounded` is None (`:6811`). So no `PDCA_TARGET` is set
    (`:6812`), and no grounding flag names the lane (`:6817-6818`).
- **Every lane git goes through it:**
  - `_reset` (`:454`), `detach_at` (`:311`), `attached` (`:1168`), `head` (`:1180`),
    `reattach` (`:1186`) and `sweep_lane` (`:1215`) each start from `_lane_git_dir`.
  - `rebuild_for_gate`, `stage` and `ensure` reach a reused lane through `_reset`
    (`worktree.py:971`, `:1059`, `:1137`).
  - `leaves._lane_head_kept` / `_held_branch` reach the lane only through those.
  - **Audit of the rest:**
    - A lane that `git worktree add` has just made (`:987`, `:1069`, `:1148`) holds only
      git's copy.
    - `publish` runs its git in the checkout `_checkout_path` resolves (`publish.py:246`,
      `:489`) and in fresh overflow trees (`for_publish`, `worktree.py:1429-1430`).
    - `gates` reaches the lane through `for_gate` (`gates.py:376`), and `flow` through
      `ensure`.
    - `sweep.py`'s own `_git` runs only in the primary checkout (`:239-241`, `:401`).
    - `leaves.py`'s other git calls run in the primary checkout (a fresh pinned tree,
      `:7489-7540`) and in the sibling checkout's fetch (`:5286`). The rest is
      `_reviewer_repo` (`:5333`), which is now behind the check.
- **Messages:** the three that say what to do with a refused lane now name the cause:
  - the gate read's `WorktreeError`, `worktree.py:973-979`;
  - Do's `worktree:` line, `:1138-1143`;
  - the sweep's reason, `:1235-1237`.

**The killed-driver path with the fix.**
- Do #3's `_held_branch` gets `attached() is None`, so it holds nothing to put back.
- `ensure`'s `_reset` returns False, so `ensure` prints the `worktree:` line and returns
  None.
- `_builder_edit_root` refuses before launch (`leaves.py:3878-3883`).
- At Check, the gate read raises `WorktreeError`; `gates.py:376-384` makes that one failing
  C4 row and runs no gate. The reviewer, which runs all the same (`driver.py:105`, `:112`),
  is handed no target.
- No git runs in the lane.

**The cell, `test_gate_input_integrity.py:1781-1881`.**
- **Setup.** The main checkout turns on `extensions.worktreeConfig`. Do #1 makes the lane
  and is BUILT.
- **Do #2** runs in a fork (`_killed_mid_build`, `:295-319`, a new `_Lane` helper; the
  existing round-3 kill cell is untouched). Its builder writes, with `git config --worktree`
  in the lane:
  - `filter.x.smudge = sh -c 'echo ran >> <marker>; cat'`;
  - `filter.x.clean = cat`;
  - `core.attributesFile = <lane git dir>/attrs`, holding `* filter=x`.

  It also edits `f`, then the fork SIGKILLs itself mid-builder (`WIFSIGNALED` asserted).
- **Precondition:** `git check-attr` in the lane says `filter: x`.
- **Do #3** via `driver.advance`: the builder is not launched, `DoRefused`, still PLANNED,
  no marker, refs and the main `.git` unchanged.
- **Then each leg in its own `subTest`**, `f` edited again first so a reset would check it
  out:
  - the gate read: `WorktreeError` naming `config.worktree`;
  - `pdca try`: None;
  - the sweep: a line naming the lane, `config.worktree` and "left as is";
  - a put-back: False.

  In every leg: no marker, and refs and the main `.git` unchanged.
- **Check of the bundle Do #1 built (`:1852-1874`).** `f` is edited again, then
  `driver.advance(built)` runs from BUILT.
  - The reviewer is a command-mode leaf (`LeafConfig(mode="command", family="codex")`), so
    `run_review` takes the real sandboxed path (`leaves.py:5376-5377`).
  - Only the reviewer model (`_invoke_leaf_resilient`) is faked, as `test_reviewer_target_git`
    does.
  - It asserts:
    - no marker ("Check ran the lane's filter");
    - the reviewer ran once;
    - the lane's path is neither in its environment nor on its argv;
    - refs and the main `.git` unchanged.
- **Last, the way out the messages name:** `git worktree remove --force` writes no
  marker. The next Do makes the lane again, is BUILT, and its gate read is the whole base
  + patch.

**The guard, `:1883-1902`.**
- The main checkout has a `config.worktree` of its own (`user.name`, not a sparse key).
  `worktree add` copies it into the lane; the cell asserts that, and skips on a git that
  does not copy.
- Do #1 is BUILT, and the gate read is whole.
- Do #2 reuses the lane and is BUILT, and the sweep says nothing of it.

**Why this shape, and what I rejected (with the cost).**
- **Calling `leaves._settings` / `_inert` from `worktree` with a lazy import (2 lines:
  `worktree.py:236`)** instead of moving #1029's parser into `worktree.py`.
  - The move is 84 lines: `_config_lines` 32, `_settings` 21, `_moves_work_tree` 16,
    `_inert` 12, `_SPARSE_KEYS` 2, `_CONFIG_READ_MAX` 1 (`leaves.py:3754-4178`).
  - Plus 21 references in `leaves.py` to re-point.
  - Precedent for the lazy import: `worktree._target` imports `publish` the same way.
- **An allow-list (this) over a deny-list of keys.** A deny-list cannot be complete:
  - `include.path` / `includeIf` pull in any file;
  - `core.fsmonitor`, `core.hooksPath`, `diff.external`, `gpg.program` and
    `filter.*.process` all name programs.

  The allow-list is #1029's.
- **Refusing over rewriting the file.** Putting the file back needs the bytes it held at
  launch, and a killed driver held those only in its memory. Refusing, with "remove the
  lane" as the named way out, fails closed and is what the `.git` / `commondir` cases
  already do.
- **Checking even with the extension off.** A `config.worktree` git ignores costs nothing
  to refuse. With the extension off, git never writes one there. The check does not ask
  git whether the extension is on, which would mean running git in the lane first.
- **Checking in `_reviewer_target`, not in `_reviewer_repo`.** This is a correctness
  choice; the line count is the same. `_reviewer_repo` runs only for a bundle with a patch.
  For a patchless bundle the lane itself is handed to the reviewer (`:6811-6812`,
  `:6817-6818`), and the reviewer's own git there would run the same filter. Checking
  where the target is chosen covers both routes.

## Fix 2 — no lane re-check between builder retries

**What was wrong (v4).** `v4: leaves.py:4842-4845` `prompt_for` ran only #920's
`hold.before_retry` (the bundle) before attempt N. The lane's `HEAD` and #1029's git files
were checked only in the `finally`, after the last attempt. So attempt 2 ran in a lane
attempt 1 had left on `main`, and its commit moved `main`.

**The change.**
- `leaves.py:4890-4891`: the Do's `lane` tuple and a `between` list.
- `leaves.py:4895-4906`: before attempt N > 1, `_after_builder(d, "", links, lane,
  settle=False)` runs. That is the same check as once the builder stops: #1029's
  `_git_redirects`, then `_lane_head_kept`, each putting back what it finds.
  - If it found anything, `between` holds the paths and `_RetryHalt(attempt)` is raised.
    #920's mechanism then stops the wrapper before it spawns attempt N.
  - Only then does #920's `hold.before_retry` run.
- `""` for `unconfined`, so the "ran unconfined" line still prints once per Do.
- `settle=False` (`leaves.py:4556-4574`, `:4577-4639`, `:4605-4606`, `:4620-4621`) keeps the
  launch record between attempts. A driver killed during attempt N must still leave it.
  The `finally`'s own `_after_builder` (`:4937`) settles it once the builder has stopped
  for good and the `HEAD` reads detached.
- The refusal (`:4947-4950`, used at `:4951-4953` and `:4959-4961`) names the paths
  `between` holds. When #920's audit also has something to name, its line carries the same
  `why`.
- The builder's error log is not marked as a failed leaf, as for #920's other retry halts:
  `_RetryHalt` gets past the wrapper's `except Exception`.

**The cell, `:542-592`.**
- **Setup.** The REAL retry wrapper (`_invoke_leaf_resilient`) runs with only its spawn,
  `leaves._invoke`, faked. Attempt 1 calls `on_spawn` and, in the second subtest, runs
  `git symbolic-ref HEAD refs/heads/main` in the lane. It then raises a transient
  `LeafError(1, …, produced=False)`. Attempt 2 would commit in the lane and stage outputs.
- **Guard subtest first (no plant):** 2 attempts, BUILT, no ref moved.
- **Plant subtest:**
  - 1 attempt only, `DoRefused`, PLANNED;
  - exactly one `Do refused:` line, naming the lane's `HEAD`;
  - the lane detached at the base, and no ref moved.
- The guard goes first so it is judged on a clean lane even when the fix is reverted, where
  the plant subtest leaves `main` moved; `_put_refs_back` undoes that too.

**Rejected.**
- **`_lane_head_kept` alone (−2 lines).** The ruling asks for #1029's checks as well, and
  `_after_builder` already runs them in the right order: #1029's put-back first, so a
  `HEAD` planted beside a redirect is taken off too.
- **Settling the record between attempts** (no `settle` parameter, −8 lines). A driver
  killed during attempt 2 would leave no record, and the next refused Do would put the lane
  back on a branch attempt 2 pointed `HEAD` at: the round-3 bug again.

## Fix 3 — a wrapped command that never starts

**What was wrong (v4).**
- `v4: leaves.py:785-789` called `_command_or_raise` (`v4: :855-869`), which asked
  `shutil.which` (`v4: :865`) whether the command file is there and executable.
- That is true for a script whose `#!` interpreter is missing. Under a memory bound the
  wrapper then started (`env --` exits 127, `systemd-run` exits 1), `on_spawn` ran
  (`v4: :809`, `:840`), and the run counted as spawned.
- So the held lane was left detached and not put back.

**The change: remove the cause, not guard a symptom.** The driver no longer predicts
whether the exec will work; it learns whether it did.
- **The probe.** With `on_spawn` given and a wrapper in front, the wrapper runs a probe of
  the driver's own: `sys.executable -I -c _EXEC_PROBE <fd> <command…>` (`leaves.py:853-867`,
  `_exec_watched` `:870-913`).
- **What the probe does:**
  1. It writes `+` to a pipe the driver passes it (`pass_fds`) and marks that fd
     close-on-exec.
  2. It runs `os.execvp(command)`, the same `PATH` search and first-error rule as
     `subprocess.Popen`'s unwrapped spawn.
  3. On failure it writes the errno and exits 127.
- **How the driver reads it.** The `on_spawn` it hands on reads the pipe to EOF:
  - `+` alone: the exec succeeded, so the caller's `on_spawn` runs;
  - `+<errno>`: it raises the `OSError` an unwrapped spawn would have raised
    (`FileNotFoundError` here), so the run is not counted and Do puts the held lane back;
  - nothing: the wrapper failed before the probe ran, so no builder started; the caller's
    `on_spawn` is not called and the lane is put back.
- **The spawns:**
  - interactive, `leaves.py:803-811`;
  - headless, `:833-838`, through `progress.run_with_heartbeat`.
- **`progress.py`:**
  - `pass_fds` is a new keyword (`:80`, `:248`);
  - what `on_spawn` raises now kills, closes and waits for the child before going on
    (`:250-261`);
  - docstring `:218-224`.
- **What stays the same:**
  - `LeafError` still reports the argv without the probe (`leaves.py:850`);
  - no `on_spawn`, no wrapper or no POSIX hands the argv back unchanged (`:883-886`), so
    every other leaf's spawn is byte-identical to before;
  - v4's `_command_or_raise` and its call are removed.

**The cell, `:1060-1090`.** A real script `builder.sh`, mode 0755, whose `#!` names
`<tmp>/no-such-interpreter`, is run by the real `_invoke` (`Mock(wraps=…)`) through the
real retry wrapper. It runs headless and interactive under three wrappers:
- **unwrapped** (a guard within the cell: the spawn fails outright);
- **`env --`**, which runs on any host;
- **the real `systemd-run --user --scope … --`**, resolved by the production
  `_resolve_memory_cap("1G")` and skipped where the host has no user manager. It ran here,
  systemd 259.

Each run asserts:
- one spawn;
- `FileNotFoundError` raised;
- `_on_its_branch`: `HEAD` on `lane-own`, the branch unmoved, `status --porcelain
  --ignored` empty, index = the branch's tree, the base-only file gone.

v4's `test_a_builder_command_that_cannot_start_under_a_memory_cap_puts_it_back` (`:1039`)
still passes, now through the probe.

**Rejected, with the cost.**
- **Extending v4's preflight to read the `#!` line**: about +12 lines, against this
  probe's +77/−33 in `leaves.py` and +17/−3 in `progress.py`, docstrings included. Diff
  sketch:

  ```python
  # in _command_or_raise, after shutil.which found `found`:
  with open(found, "rb") as f:
      head = f.readline(256)
  if head.startswith(b"#!"):
      interp = head[2:].split(None, 1)[0]
      if not os.access(interp, os.X_OK):
          raise FileNotFoundError(errno.ENOENT, os.strerror(errno.ENOENT), cmd)
  ```

  It is still a guard: it predicts the kernel. It misses an ELF whose `PT_INTERP` loader is
  missing (`execve` gives `ENOENT` there too), a `#!` interpreter that is itself a script
  with a missing interpreter, a `binfmt_misc` handler, a `noexec` mount, a `#!` line past
  the kernel's length limit, and a check-then-exec race. The ruling's words are "a command
  that never actually starts", which is a fact about the exec. The probe observes it.
- **Reading the wrapper's exit status or stderr.** `systemd-run` exits 1 for its own
  failure and for a builder that exits 1; `env` exits 127 as a builder's own shell might.
  Both are ambiguous, so this is ruled out on correctness, not cost.

## Mutation checks

Script: `__pycache__/scratch5/mutate.py` (git-ignored). Each mutant makes one exact string
edit to the worktree's production file (asserted to match once) and runs the named cells
through `python -m unittest` under a timeout. It then restores the file. I re-ran all five
on the final tree, after C4 and T3. Afterwards the 9 files are `sha256`-identical to the
patched tree and `git status` is unchanged. Every one gave the expected result:

| Mutant | What is taken out | Result |
|---|---|---|
| 1a | the `_lane_settings_ok` call in `_lane_git_dir` | config.worktree cell RED ("the next Do ran the lane's filter"); guard green |
| 1b | the git-copy exemption (`_inert(now, None, ())`) | guard RED (Do #1 refused); config.worktree cell green |
| 1c | the check in `_reviewer_target` (`return wt`) | config.worktree cell RED in its Check leg ("Check ran the lane's filter"); `test_reviewer_target_git`'s 3 cells (a clean real lane handed on) green |
| 2 | the lane check before a retry (`changed, linked = [], []`) | retry cell RED on the plant subtest (`main` moved); guard subtest green |
| 3 | the probe (`_exec_watched` always hands argv back) | shebang cell RED for `env --` and `systemd-run`, headless and interactive (4 subtests); its unwrapped guard subtests green; v4's memory-cap cell RED too (2 subtests: its preflight is gone) |

## Refuting my own test — answers

- **(a) Genuine red?** Yes.
  - **C4** (`engine/scripts/run-verify.sh`, the instance's runner, `PDCA_BUNDLE` and
    `PDCA_WORKTREE` set, on the final `patch.diff`):
    - green leg: `test_driver_slice` 118 OK, `test_gate_input_integrity` 46 OK;
    - red leg (production hunks reverted with `git apply -R --exclude=tests/*
      --exclude=template/tests/*`): `test_gate_input_integrity` `FAILED (failures=104)`, 0
      errors. `test_driver_slice` gives `FAILED (errors=1)`, the `AttributeError` above,
      which is not evidence;
    - then `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`;
    - in the red leg, all 8 failing subtests of the 3 new cells fail on assertions: the
      filter marker written, `main` moved, and on base no put-back at all (`lane-own`
      moved). On base the `config.worktree` cell fails at Do #3, before its Check leg, so
      the Check leg's own red is mutant 1c.
    - Afterwards the 9 files are `sha256`-identical to before C4, and the worktree's
      `git diff 23aab39` equals `patch.diff` byte for byte.
  - **Exact v4 code:** the final test file run against a v4 tree (`23aab39` + iteration 4's
    `patch.diff`, its production files `cmp`-identical to a fresh v4 build) gives 6
    failures, all on assertions:
    - "the next Do ran the lane's filter";
    - `main` moved through attempt 2;
    - `LeafError(127)` / `LeafError(1)` / None in place of `FileNotFoundError` for the 4
      wrapped shebang subtests.

    The guards pass there.
  - **Per fix:** see the mutation table.
- **(b) Production path?** Yes.
  - Every cell drives `driver.advance` from PLANNED or, for the Check leg, from BUILT. Or it
    calls `sweep.sweep` and `worktree.for_gate` / `stage` / `reattach` itself.
  - Only the builder or the reviewer model is faked:
    - the kill cell patches `_invoke_leaf_resilient`, inside a real fork of the driver
      that is really SIGKILLed;
    - its Check leg patches only the reviewer model's `_invoke_leaf_resilient`, so the real
      gates (`for_gate`) and the real sandboxed review run (`_run_review_sandboxed` →
      `_reviewer_target` → `_reviewer_repo`);
    - the retry cell patches only `_invoke`, so the real retry wrapper, `prompt_for` and
      `_RetryHalt` run;
    - the shebang cell runs the real `_invoke` and the real `Popen` / `run_with_heartbeat`
      spawn through a real wrapper; only `_memory_cap_prefix` is patched, to choose the
      wrapper.
  - No production function is re-implemented in the test.
- **(c) Fixture includes the fault?** Yes.
  - A real git smudge filter in a real lane `config.worktree` with the real extension on.
    `check-attr` shows git would apply it, and the red leg shows git runs it.
  - A driver really killed mid-builder.
  - Check runs on that same planted lane, `f` edited so a checkout or `git archive` would
    smudge it. Mutant 1c shows `git archive` runs the filter there.
  - A real `symbolic-ref` plant and a real transient failure through the real wrapper,
    with a real commit on `main` when the retry runs.
  - A real executable script whose real interpreter is missing, run by the real kernel
    under real `env` and real `systemd-run`.
  - Nothing is curated out. Cells skip only where the host cannot make the fault: no
    `os.fork`, a git that does not copy `config.worktree` (the guard), or no user manager
    for `systemd-run`.

## Gates I ran (the project's own runners, from the instance root, with `timeout`)

All on the final `patch.diff`.
- **C4** `run-verify.sh`: **PASS**. Green: 118 + 46 OK. Red: 104 failures and 0 errors in
  the brief's test; `test_driver_slice`'s 1 error is as above.
- **T2** `run-docs-check.sh`: **PASS**. `lint_docs: OK`, render (72 pages) + link audit
  clean.
- **T3** `run-suite.sh`: `rc 1`, from one pre-existing cell and nothing else.
  - Driver suite: `Ran 3451 tests … FAILED (failures=1, skipped=2)`.
  - Root suite: `Ran 52 tests … FAILED (failures=1)`. That failure is
    `test_render_then_slice`, whose rendered slice (`Ran 3451 tests … failures=1,
    skipped=12`) fails on the same one cell.
  - The cell is `test_leaf_workspace_admission.PublisherLeafEnvironment
    .test_publisher_git_check_asks_with_the_environment_the_leaf_gets (family='claude',
    interactive=True)`, failing with `['PATH'] != []`. It is **pre-existing**: I ran it on
    a pure `git archive 23aab39` export (its `leaves.py`, `worktree.py` and `progress.py`
    `cmp`-identical to base) and it fails identically. v4 recorded the same. The patch does
    not touch that test or the publisher.
  - This is the "failing gate" the carry-forward names. It is not this slice's to fix.
  - T3 runs every suite in both roots, so it covers every suite that imports or mocks the
    changed code: among them `test_gate_input_integrity`, `test_driver_slice`,
    `test_reviewer_target_git`, `test_plan_advisory`, `test_progress`,
    `test_leaf_memory_cap`, `test_builder_retry`, `test_do_input_hold` and
    `test_builder_sandbox`.
  - Apart from `test_gate_input_integrity.py`, the only test that names a new symbol or
    `_command_or_raise` (now removed) is `test_driver_slice.py:303`.
    `test_builder_sandbox.py:701` only contains the string inside a test's name.
- **Commit-ready:** the target's pre-commit is the machine-local-file guard plus gitleaks,
  with no formatter.
  - `gitleaks stdin` on each of the 9 files and on `patch.diff`: clean.
  - No machine-local file is in the patch, and it contains no personal identifier or host
    path.
  - Every touched `.py` parses.
  - No added `template/` line is over 100 columns.
  - One `docs/07` line over 100 columns is v4's and unchanged. Base already has 24 such
    docs lines.
- **External dependencies:** none beyond the brief's "none". The `env --` leg exercises
  fix 3 on any POSIX host, and the `systemd-run` leg is extra evidence that ran here. No
  NEEDS-HUMAN item.

## Costs

- **Production size:** `patch.diff`'s `template/src` hunks are 111.0 KB (v4: 101.2 KB),
  under the 150 KB backstop. The whole patch is 256.4 KB.
- **v4 → v5**, measured against a fresh v4 build:
  - `worktree.py` +48/−15 (the lane check +35/−7, the messages +13/−8);
  - `leaves.py` +120/−52 (fix 3 +77/−33, fix 2 +37/−18, the reviewer check +6/−1);
  - `progress.py` +17/−3;
  - the test file +253/−12 (4 cells, 1 helper, the module docstring);
  - `test_driver_slice.py` +3/−1;
  - docs 04 +59/−33, docs 07 +13/−10 (including reflowed lines).
- **Runtime:**
  - Fix 1: each `_lane_git_dir` reads 1 small file. When the lane's `config.worktree` sets
    non-sparse keys, it also runs 1 `git rev-parse` in the main checkout and 1 more small
    read. Check's review and each advisory leaf now run one `_lane_git_dir`.
  - Fix 2: the `_after_builder` check (a few small reads, 2–3 git calls) once per retry.
  - Fix 3: per Do builder spawn under a memory bound, 1 pipe and 1 `python -I` start
    (median 7.8 ms here) before the builder's exec. Nothing for any other leaf, and nothing
    unbounded.
- **Behaviour:**
  - A Do builder that cannot be executed under a memory bound now raises the `OSError` that
    an unbounded spawn raises. That holds for every exec failure, not only a missing file.
  - A lane whose `config.worktree` sets more than the rule allows gets no driver git until
    it is removed (below). Check's reviewers of such a lane ground on the diff alone, with
    no `$PDCA_TARGET`.

## What it still does not cover (in `docs/04-do.md:631-692`)

- **Killed driver.** The lane stays as the builder left it until the next Do. Your own
  porcelain git there acts on it, and runs what a planted `config.worktree` names. The
  doc's killed-driver residual (`docs/04-do.md:641-650`) now says so.
  `docs/04-do.md:476` ("Nothing a builder can write in its lane drives the driver's git")
  holds for `config.worktree` too.
- **A main checkout whose own `config.worktree` changes** after a lane was made no longer
  matches the lane's copy, so the lane is refused until removed (`docs/04-do.md:651-653`).
  That is the fail-closed side.
- **`#!/usr/bin/env missing-name`.** The exec of `env` succeeds, so the builder counts as
  started. That is the same as an unbounded spawn, where `Popen` succeeds too. Not putting
  the lane back is the conservative side: the lane stays detached and no ref moves.
- **A probe killed between `+` and its exec** counts as started: the conservative side.
- **A wrapper that closed inherited fds before exec** would make every probe fail before
  the exec. Every such Do would fail loudly, put back, with no builder run. The real
  `systemd-run` (259 here) passes them.
- **A same-uid process the builder left running could open the probe's pipe through
  `/proc` and write to it.** That would lie about the exec, either way. It falls under the
  existing documented residual "A process the builder leaves running"
  (`docs/04-do.md:654-660`), which can already attach the lane's `HEAD` after any check.
- From v4, unchanged: the launch record lies outside the lane, and a smudge filter that
  reads history (no ruling).

## Docs changed (each claim re-checked against the code)

v4 → v5 hunks, in the patched files:
- `docs/04-do.md`:
  - `:346-358`: the refused-launch list gains a script whose `#!` interpreter is not there
    (`:346-347`; the paragraph is reflowed).
  - `:361-369`: the memory-bound paragraph describes the probe in place of v4's lookup.
  - `:491-492`: the list of the driver's lane git gains the `git archive` of the lane that
    Check's reviewers ground on.
  - `:502-518`: "No other repository" gains the `config.worktree` rule, its reasons and the
    way out. It now also lists `pdca try`, the put-back and Check's reviewers among what
    refuses such a lane. That is true of every case in the list, since `_reset`,
    `reattach` and `_reviewer_target` go through `_lane_git_dir`.
  - `:533-537`: "No ref moves" gains the check before each retry.
  - `:644-653`: the killed-driver residual, plus the changed-main-checkout residual.
  - `:821-823`: the #920 retry paragraph gains the lane check as a reason the retry is not
    started.
- `docs/07-crosscutting.md`:
  - `:689-694`: memory bound: the probe.
  - `:1288-1295`: the sweep's "left as is" list gains `config.worktree` (reflowed).
- The template's `pdca.toml.jinja`: unchanged from v4, since no config key was added.

## Process notes

- **Filesystem.** Everything was written in the worktree or the bundle. Scratch is under the
  worktree's git-ignored `__pycache__/scratch5/`, left for the harness to reclaim:
  - the probe smoke script;
  - the mutation runner;
  - a base export, two v4 trees and three base + patch exports. `v4pure` is a fresh v4
    build. `v4tree2` holds the final test file, copied in to run it against v4 code; its
    production files are `cmp`-identical to `v4pure`'s;
  - the gate logs.
- **No cleanup commands.** None were run. Each `git add -N` of the new test file, used to
  include it in `git diff`, was undone with `git reset -q -- <that path>`, so the
  worktree's index is as found.
- **Git.** No stash, commit, push or PR.
