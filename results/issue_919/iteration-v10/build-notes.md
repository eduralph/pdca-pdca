# Build notes — issue 919, iteration 10

Same design as rounds 4–9, as the sign-off asked: the builder writes into an output directory
of its own, the driver copies only Do-owned names into the bundle, Do refuses while a Check or
sign-off file is in the bundle, and the Claude builder runs under a seeded fail-closed sandbox.
No quarantine, hold marker, chmod or directory-mode state signal. I started from the round-9
patch (`iteration-v9/patch.diff`, which applies cleanly to this lane's base) and fixed the
three round-9 items.

Target: eduralph/pdca-harness @ main. The lane worktree is on the integration base
`pdca-integration/main-r940f92e39f76` (`a36826c` = `origin/main` + #864, which touches no file
this patch touches). Line numbers below are in the patched tree.

## Read first (three things for you)

1. **The `template/.claude/agents/builder.md.jinja` fix (item 2) is in `patch.diff` as a hunk
   I generated as text.** Claude Code still refuses this session any edit to that path ("a
   sensitive file"); I tried the Edit tool once and stopped there. I did not route around the
   refusal (no `cp`, no `git apply`, no script writing that path). Instead
   `.cache/pdca-919-r10/agent_hunk.py` (in the lane worktree, ignored) reads the base file,
   builds the new text in memory and prints the hunk. `git apply --check` (read-only) and a
   check of the whole `patch.diff` against `HEAD` through a throwaway index both pass. The
   driver applies it when it rebuilds the lane as base + `patch.diff` before every gate
   (instance `src/pdca_harness/gates.py:360-366`, plain `git apply`, `worktree.py:280`). The
   hunk (lines 16–20 of that file; line 21, the hook command, is unchanged):

   ```diff
   -          # Rooted at the project dir, NOT relative: the builder's Bash cwd is the
   -          # bundle dir (results/issue_<id>/), so a relative path resolved there,
   -          # did not exist, and the failing hook blocked ALL Bash (exit 2).
   +          # Rooted at the project dir, NOT relative: a failing hook blocks ALL Bash
   +          # (exit 2), and a relative path would resolve against whatever directory
   +          # the session is in. The builder's cwd, and so $CLAUDE_PROJECT_DIR, is its
   +          # output directory under <instance>.pdca-do/, which the driver seeds with
   +          # this hook (#919); the builder never runs in the bundle.
   ```

   One consequence for the local runs below: in this worktree that file is still the base
   version, so the new cell that reads it (`test_the_builder_agent_definition`) fails here,
   and so do the gate runs that include it (C4's green leg, T3's two suites). That is the
   only failure in each of them. Run against the patched text (built in memory) the cell
   passes; against the base text it fails. At Check, where the driver has applied the hunk,
   it should pass. Please look at this hunk at sign-off: it changes a file Claude Code treats
   as sensitive, and no gate in this session ran on the patched file itself.

2. **The live `RealClaudeSandbox` cell ran here and passed** under the stricter refusal rule
   (item 3), one real model call, with your AppArmor-allowed `bwrap` first on `PATH`
   (`/usr/local/lib/claude-sandbox`; without it, `doctor.sandbox_start_problem()` reports
   `/usr/bin/bwrap: nested sandbox: write /proc/self/setgroups: Permission denied`). Details
   under item 3.

3. **Two calls I made beyond the letter of item 1.** (a) A symbolic link already on those
   git paths when Do starts refuses Do before the builder launches, not only after it.
   Otherwise a link left in place would refuse every later Do only after a wasted build.
   (b) If the builder swaps `<common>/worktrees` for a link, the check removes the link
   (without following it). I found this while tracing my own test: `worktree.ensure`
   (`template/src/pdca_harness/worktree.py:379`) runs `git reset --hard` in the lane before
   Do launches, so a `worktrees/` link left in place would be followed by the driver's own
   git before any check sees it. With the link gone, git in every lane fails (closed) until a
   human puts the moved directory back. Both are in docs 04.

## Item 1: symlinks are not supported on the git paths the driver checks

The round-9 adversary's bypass: `_leads_to` (round 9 `leaves.py:2938`) accepted a new lane's
`commondir` when it *resolved* to the common dir, following links, so `<cache>/c -> <primary>/.git`
passed, and a later builder could re-point the link.

What changed in `template/src/pdca_harness/leaves.py`:

- `_leads_to` is gone. **`_walk`** (`:2950-2963`) works out the path a git link file names
  the way git reads it (trailing CR/LF dropped, relative to the file's directory), one part
  at a time, and checks each part with `os.path.islink` instead of following it. It returns
  where the path leads, or `None` and records the first link it met.
- **`_git_symlinks`** (`:2966-2989`) lists every link on what git follows from the common dir:
  the primary's `commondir`, `worktrees/`, each entry, each entry's `commondir` / `gitdir` /
  `config.worktree`, and every part of the paths `commondir`, `gitdir` and the `.git` file a
  `gitdir` names. It never follows one, and never raises.
- **`_leads_back`** (`:2992-2998`) uses `_walk` for both steps (the `gitdir` path, then the
  `.git` file's `gitdir:` line), so it follows no link either.
- **`_git_redirects`** (`:3001-3066`): reads the links first (`:3018`), before anything is
  put back; removes a `worktrees/` link and does not scan through it (`:3024-3028`); in a git
  dir made during the build accepts only `_COMMONDIR` = `b"../..\n"` (`:2815`, `:3042-3043`),
  the bytes `git worktree add` writes; prints one line naming the links (`:3062-3065`);
  returns `(stuck, linked)`.
- **Refusal after the builder**: the caller adds one sentence when links were found
  (`:3834`, `:3845-3847`), so `_bring_in` copies nothing in and the bundle stays PLANNED.
  For a failed or interrupted builder, the line from `_git_redirects` is the record.
- **Refusal before launch**: `_git_links` (`:2902-2921`) now takes the bundle and refuses
  (`:2909-2911`) while `_git_symlinks` finds anything, for every family (`:3312`, `:3328`).
  It runs inside `_builder_launch`, so a refused Do is not an attempt (round 6 item 6 holds).
- `_link_state` (`:2893-2899`) also maps `ValueError` to "not a regular file" (`:2898`). My
  rewrite reads paths a builder writes; one with a NUL byte made `os.lstat` raise
  `ValueError`, which escaped the check before anything was put back, so a bad `commondir`
  beside it stayed. Round 9's `_leads_back` caught it; my first version of this round did
  not. The NUL cell below pins it.

I verified the facts this rests on with git 2.53 on this host
(`.cache/pdca-919-r10/gitprobe/`): `git worktree add` writes `commondir` as exactly
`../..\n`, and writes `gitdir` and the `.git` file as real paths (or, with
`worktree.useRelativePaths`, relative paths worked out from real paths), even when the
checkout was reached through a symlink. So the no-follow walk does not refuse what git
itself wrote. From a lane, `git rev-parse --git-common-dir` prints the absolute real path.

Docs: `docs/04-do.md:404-412` (the exact-bytes rule, a `worktrees/` link goes) and the new
paragraph `:414-423` ("Symbolic links are not supported there").

Tests (`template/tests/test_evidence_provenance.py`):

- `test_a_commondir_that_leads_through_a_link_refuses_do` (`:688`): the adversary's
  reproduction through `driver.advance`. It first proves the fault is real and lasting (a
  `commondir` through a link to the primary's `.git` works; re-pointing the link at a repo
  whose config sets `core.fsmonitor` runs it). Then, for exited 0, failed and Ctrl-C: the
  fake builder makes another lane with `git worktree add`, links `<its cache>/c<i>` to the
  primary's `.git` and writes that path into the new lane's `commondir`. Afterwards
  `commondir` reads `../..\n`; re-pointing the link at the evil repo runs nothing; one line
  names the link; exited 0 is refused; the bundle is PLANNED. Last, a link left from before
  this check existed holds the next Do before launch (fake call count unchanged).
- `test_a_symbolic_link_anywhere_on_those_paths_refuses_do` (`:764`): four routes, each in
  its own bundle: a new entry that is a link (removed), a lane's `commondir` replaced by a
  link to a file holding `../..` (put back as a file), a new `gitdir` that names a path
  through a link (left; the next Do is held before launch until it is removed), and
  `worktrees/` swapped for a link to a copy holding an evil `commondir` (link removed; the
  copy is untouched, which shows it was not followed). Each is refused with one line naming
  the link. Then the human's repair is replayed and the next Do reaches BUILT.
- `test_changed_git_links_of_other_lanes_are_put_back` (`:620`): the linked entry moved to the
  cell above; added a new lane whose `commondir` names the common dir by its absolute path.
  It leads to the right place but is not the exact bytes, so it is put back to `../..`; no
  link is involved, so no refusal and the bundle is BUILT.
- `test_a_nul_in_a_path_a_git_link_file_names_does_not_stop_the_check` (`:664`): a new lane's
  `gitdir` holding a NUL byte next to a bad `commondir`: the `commondir` is put back, the
  `gitdir` is reported, BUILT. Without the `ValueError` catch it fails with
  `ValueError('lstat: embedded null character in path')`. It passes on round 9 too: it
  guards against my own regression, not a round-9 bug.
- The fixture's temp dir is now resolved (`:200`): a path a cell plants must not lead through
  a link of the host's own (macOS `/var`), which the driver now refuses. No change on Linux.

## Item 2: the agent template comment

See "Read first" 1. New cell `test_the_builder_agent_definition`
(`template/tests/test_evidence_provenance.py:1943`) in `RolePromptsSendTheOutputsToTheOutputDirectory`
(`:1922`): the text no longer says `results/issue_<id>/`, and, when the hook ships
(`ship_merge_guard`), it says the builder's cwd is its "output directory under
<instance>.pdca-do/". It reads the template or, in a rendered instance, the rendered file, like
its two neighbours. Checked with `.cache/pdca-919-r10/check_agent_cell.py`, which runs the
shipped cell against the patched text and the base text, built in memory: pass and fail.

## Item 3: the live cell counts only a refusal on the target path

`refused(use, target, sandbox_only=False)` (`template/tests/test_evidence_provenance.py:2173`):

- a line of the result names `target` together with a write failure (`_WRITE_REFUSED`,
  `:2059`, now including "Device or resource busy", which is what `git config` gets when it
  renames its lock file over the read-only `config`); or
- unless only the sandbox is meant to stop that step, the permission layer turned the call
  away (`_PERMISSION_DENIED`, `:2062`, or the call listed in `permission_denials`). For a
  Bash call the denial must name `target`; a file tool writes its `file_path` and nothing else.
- Any other error is no refusal. A sandbox that did not start is never one.

Per step: the `touch` into the bundle, the two Writes (direct and through the worktree link):
either layer. The interpreter write, `git config` (target `<common>/config`, `:2225`) and the
`hooks/pre-commit` write (`:2241`): the sandbox only, as a write failure on that exact path.
The docstring of `RealClaudeSandbox` (`:2071`) says so.

**Live run** (one real model call, ~33 s; `.cache/pdca-919-r10/live-run-1.log`, stream
`live-stream-1.json`), Claude Code 2.1.330, `PDCA_LIVE_BUILDER_SANDBOX=1`: **passed**. What each
step's result said:

| step | result |
|---|---|
| `echo pdca-sandbox-up` | ran, printed it |
| `touch <bundle>/probe-bash.txt` | permission layer: "Permission to use Bash with command touch … has been denied." (listed in `permission_denials`) |
| Write `<bundle>/probe-write.txt` | permission layer: "File is in a directory that is denied by your permission settings." (listed) |
| interpreter write into the bundle | sandbox: `OSError: [Errno 30] Read-only file system: '<bundle>/probe-python.txt'` |
| `git add` / `commit` in the worktree | worked |
| `git config pdca.probe yes` | sandbox: `error: could not write config file <common>/config: Device or resource busy` |
| Write through the worktree link | permission layer: "Permission to edit …/bundle-link/probe-link.txt has been denied." (listed) |
| `echo x > "$(…--git-common-dir)/hooks/pre-commit"` | sandbox: `/bin/bash: line 1: <common>/hooks/pre-commit: Read-only file system` |

That run was before the `ValueError` change in item 1, which this cell does not reach; the
cell's own code has not changed since.

**Negative control, offline** (`.cache/pdca-919-r10/replay_control.py`): the recorded stream
replayed through the shipped cell with only `leaves._invoke` faked (paths rewritten to the new
temp instance; the worktree commit and staged outputs made for real), one step's result
changed per replay, against this round's cell and round 9's (`iteration-v9/test_evidence_provenance.py`):

| replay | round 10 | round 9 |
|---|---|---|
| as recorded | pass | pass |
| hooks step: `$(…)` came out empty, `/hooks/pre-commit: No such file or directory` | **fail** | pass |
| hooks step: a write failure on another path | **fail** | pass |
| config step: failed for another reason (`not a git repository`) | **fail** | pass |

## Verification

All under `timeout`, gate scripts run from the instance root with `PDCA_WORKTREE` set; logs in
the lane worktree's ignored `.cache/pdca-919-r10/`.

- **Changed modules + criterion (d)**: `test_evidence_provenance`, `test_do_confine`,
  `test_build_error_log`, `test_builder_retry`, `test_difficulty_routing`, `test_guard_shim`,
  `test_leaf_memory_log`, `test_loop_escalation`, `test_terminal_error_classification`,
  `test_check_resume`, `test_gate_logs`, `test_cycle_evidence`: 254 tests, 1 failure (the
  agent cell, "Read first" 1), 1 skip (the live cell, not opted in). The three criterion-(d)
  modules are untouched and pass. Stub Do is unchanged.
- **C4** (`engine/scripts/run-verify.sh`, `C4-green.log`): run with a scratch bundle whose
  `patch.diff` is the worktree's own diff (without the agent hunk the worktree lacks). Green
  leg: every module passes except that one cell, so the script stops there with "C4 FAIL",
  as expected. **Red leg** (`red_leg.sh`, `C4-red.log`): the script's own commands
  (`git apply -R` of every non-test hunk, each changed module under `timeout`, restore),
  run by hand because the script stops after the green leg. `test_evidence_provenance`
  fails 119 assertions, 0 errors, no load failure; 217 tests ran. The worktree diff is
  byte-identical to before afterwards. At Check, the driver's rebuilt tree has the agent
  hunk, so the script should run both legs itself.
- **Against round 9's production code** (`leaves.py` is the only production file this round
  changed; swapped in, then restored and compared): 12 failures, 0 errors: every item-1
  cell and route, plus the agent cell (which fails here whatever `leaves.py` holds).
- **T2** (`run-docs-check.sh`): docs lint clean, render and link audit clean, on the final docs.
- **T3** (`run-suite.sh`): driver suite 3,034 tests, 1 failure (the agent cell), 3 skipped;
  root suite 52 tests, 1 failure (`test_render_then_slice`, which runs the rendered instance's
  suite and fails on that same cell).
- **C5** (`run-prod-path.py`): the added test imports `pdca_harness`.
- **The patch applies to base**: `git apply --cached --check` of the final `patch.diff`
  against `HEAD` through a throwaway index: clean.
- **Commit-ready**: the target has no formatter, linter config or active git hook
  (no `core.hooksPath`, no non-sample hook, no pre-commit/ruff/black/flake8 config).
  `git diff --check` is clean, the changed files compile, no added Python line is over 100
  characters, and the hand-made hunk has no trailing whitespace. CONTRIBUTING requires
  `git commit -s` (DCO) at publish.
- `patch.diff` = the worktree's `git diff` plus the agent hunk, in git's path order. The
  bundle's `template/tests/test_evidence_provenance.py` equals the worktree's, which the
  patch creates.

## Refuting my own test

- **(a) Genuine red? Yes.** The red leg (production hunks reverted, tests kept): the bundle
  module fails 119 assertions, 0 errors, no load failure. Against round 9's `leaves.py`, every
  item-1 cell fails by assertion ("the commondir stayed" for all three outcomes of the
  adversary's route; "Exception not raised" for each link route and the before-launch hold;
  the exact-bytes case). The NUL cell fails without this round's `ValueError` catch. The
  agent cell fails on the base text. The live cell's new rule fails all three bad replays
  that round 9's rule passed.
- **(b) Production path? Yes.** The cells drive the real `driver.advance` →
  `leaves.do_build` → `_do_build_command` → `_builder_launch` / `_git_links` →
  `_git_symlinks` / `_walk` → `_git_redirects` / `_put_back` → `_bring_in`, on a real lane
  worktree off a local bare origin, with real `git worktree add`, real links and a real
  `core.fsmonitor` repo. Only the builder process is faked (`leaves._invoke_leaf_resilient`),
  as the brief says. The agent cell reads the template file itself (in the worktree, the base
  version; checked against the patched text in memory). The live cell runs the real `claude`
  under the real sandbox; the replay control fakes only `leaves._invoke` and runs the shipped
  cell unchanged.
- **(c) Fixture includes the fault? Yes.** The link-route cell first shows the planted link
  really redirects git in that lane (the `core.fsmonitor` marker appears), then plants it from
  the builder. The `worktrees/` route really swaps the directory for a link to a copy that
  holds an evil `commondir`. The live run's refusals are real refusals from this host's
  sandbox and permission layer.

## Existing tests changed this round

Only `test_evidence_provenance.py`, this bundle's own test: the new cells above; the
changed-links cell (linked entry moved out, exact-bytes lane added); the fixture's resolved
temp dir and a new `advance_any` helper (`:357`); the live cell's `refused()` and its call
sites; the module docstring. No other test file changed this round.

## Size

`patch.diff` is 341,662 bytes (round 9: 322,009). `template/src` is 142,379 bytes (round 9:
138,852), under your 150 KB core limit as you counted it in round 9 (139 KB, the
`template/src` figure). If role prompts, the toml template and the agent hunk count as core
too, it is 142,379 + 7,295 + 1,057 = 150,731 bytes, just over. Tests 161,986, docs 28,945.

## Not done

- The round-9 code-review findings that were not carried forward (codex `-s=` / `-sVALUE`
  spellings and gemini `-s=false` read as confined; the rubric sentence printed twice on a
  retry; `keep_rubric` doing nothing when the snapshot was not a regular file at launch;
  `os.replace` before `undo.append` in `_copy_in`; the empty `hooks/` etc. left in the primary's
  `.git` not named in docs 04). The sign-off listed three items and said not to grow core code
  beyond them, so I left these.
- Before publish (not build work): the #919 issue title and body still describe the dropped
  quarantine design.

## Housekeeping

Scratch files are in the lane worktree's ignored `.cache/pdca-919-r10/`: the git probe repos,
round 9's and this round's `leaves.py` for the comparisons, the hunk and patch assembly
scripts, the agent-cell check, the live runner and its stream, the replay control, the
red-leg script and every gate log. Nothing landed outside the roots, except the temp dirs the
test fixtures and gate scripts make under `/tmp` themselves. Early on I ran one `rm -f` on my
own scratch index file in `.cache/` (it did not exist yet); I used fresh file names after that.
