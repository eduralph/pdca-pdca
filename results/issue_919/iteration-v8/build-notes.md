# Build notes — issue 919, iteration 8

Same design as iterations 4–7, as the sign-off asked: the builder writes into an output
directory of its own, the driver copies only Do-owned names into the bundle, Do refuses
while a Check or sign-off file is in the bundle, and the Claude builder runs under a seeded
fail-closed sandbox. No quarantine directory, hold marker, chmod or directory-mode state
signal. I started from the iteration-7 patch (`iteration-v7/patch.diff`, which applies
cleanly to this lane's base) and fixed the round-7 items.

Target: eduralph/pdca-harness @ main. The lane worktree is on the integration base
`pdca-integration/main-r940f92e39f76` (`a36826c` = `origin/main` + #864, which touches no
file this patch touches). Line numbers below are in the patched tree. #950 is not in this
base (no `scripts/install-leaf-sandbox.sh`), so nothing here depends on it.

## Round-7 item 1: git entries that did not exist at launch

The hole, as the sign-off put it: `_git_metadata` denied a `_GIT_PROTECTED` entry only if
it existed at launch, while both git dirs are granted for write.

- `_GIT_DENIED_ABSENT` (`template/src/pdca_harness/leaves.py:2798`): `hooks/`, `modules/`,
  `config.worktree` are now denied in both git dirs whether or not they exist
  (`_git_metadata`, `:2808-2842`).
- Before a sandboxed launch, a missing one is created empty, as the sign-off said
  (`_make_git_deny_targets`, `:2845-2857`, called at `:3115` inside the seed's
  fail-closed `try`, so a failure refuses before launch). A directory for `hooks` and
  `modules`; an empty file for `config.worktree`, which git reads only with
  `extensions.worktreeConfig` and then as no settings.
- Edit rules for a path that does not exist are written in both forms, `Edit(//p)` and
  `Edit(//p/**)` (`:3034-3040`). The old rule chose by `p.is_file()`, so a missing
  `config.worktree` got only `Edit(//…/config.worktree/**)`, which does not match the
  file itself. This matters with `sandbox = false`, where nothing is created.

Checked rather than assumed (scratch repo in the worktree's ignored `.cache/`):
`git rev-parse --git-path` in a lane worktree gives `<common>/hooks` but
`<lane git dir>/modules` and `<lane git dir>/config.worktree`, so both bases matter. A
`config` or `hooks/post-commit` planted in the lane's own git dir is not read by git (it
reads hooks from the common dir).

Also checked: Claude Code 2.1.330 itself mounts a blocker over a deny path that does not
exist ("Mounted … to block creation of …" in its binary) and cleans up the mount points
afterwards ("Cleaned up bwrap mount point"). So creating the entries first is extra safety
for other versions and avoids those transient mount points.

Tests: `test_what_git_runs_code_from_is_denied_where_it_does_not_exist_yet`
(`template/tests/test_evidence_provenance.py:460`) removes `.git/hooks` before the advance,
then checks all six paths (3 names × 2 git dirs) are in `denyWrite` and the `Edit` denies,
exist empty, and that git still runs in both checkouts.
`test_absent_git_entries_are_denied_in_both_forms_and_not_made` (`:1293`) covers the
opt-out: nothing created, both Edit forms present.

### Found while fixing it: `commondir`

The same class of hole, not in the sign-off's list. Git reads `<git dir>/commondir` as
where the repository's config and hooks are. I planted one in a scratch repo's main
`.git`, pointing at a copy whose config has `core.fsmonitor`: the next `git status` ran
it. The main `.git` of the primary checkout is granted (it is the lane's
`--git-common-dir`) and has no `commondir`, so a sandboxed builder could create one, and
every git command the driver later runs in the primary checkout (outside the sandbox)
would run the builder's config.

It cannot be handled like `hooks/`. An empty `commondir` makes git die ("fatal: failed to
read …/commondir", checked). A deny on the missing path makes the sandbox put an empty
mount point there while a Bash call runs, which breaks git in the primary for any other
lane during that time, and for good if `claude` is killed before its clean-up. So the
driver removes it once the builder has stopped, however it stopped, before it runs git
again: `_git_redirects` (`leaves.py:2860-2898`), called from a `finally` right around the
builder call (`:3633-3636`). It renames the file aside and deletes it, prints one line, and
never raises. If it cannot be removed, copy-in is refused (`:3640-3644`). This applies to
every family; a codex builder with no worktree has the primary checkout as its writable
cwd (`:3150-3153`).

Residual (docs 04, `docs/04-do.md:498-500`): until the builder stops, a git command another
lane runs in the primary checkout reads it. With one lane, nothing else runs git there
meanwhile.

Rejected: granting only the subpaths of the common dir git needs (`objects/`, `refs/`,
`logs/`, `packed-refs`) and not the common dir itself. That closes every "new entry in the
common dir" route at once, but it contradicts criterion (a)'s letter (the paths
`--git-common-dir` returns are granted, and the round-6/7 tests assert it), breaks
`packed-refs.lock` (needed to delete a packed ref) and `gc --auto`, and the round-7
sign-off chose the deny list. Worth considering as a follow-up.

Test: `test_a_commondir_planted_in_the_primary_git_dir_is_removed` (`:493`). It first
proves the fault is real (the plant plus `git status` runs the planted `core.fsmonitor`
and creates a marker file), then plants it from the fake builder in three cases: exited 0
(BUILT), failed (PLANNED) and Ctrl-C (PLANNED). Each time the file is gone, one line names
it, and a `git status` afterwards does not run the planted config.

## Round-7 item 2: the "patch planted, none staged" refusal ran after copy-in

`_bring_in` (`leaves.py:3415-3497`) now decides it BEFORE copy-in (`:3457-3464`):
`patch.diff` or the close marker taken out of the bundle, and no `patch.diff` in the output
directory, means refuse with nothing copied. A staged `patch.diff` that disappears between
that check and the copy (a process the builder left running) is caught after the copy and
goes through the existing undo path (`:3466-3469`), so the bundle is put back there too.
The new `refuse_with` reason (`:3453-3456`) is decided at the same point, before copy-in.

Test: `test_a_patch_planted_with_none_staged_leaves_the_bundle_as_it_was` (`:868`). It
stages build-notes.md and the test but no patch, plants `patch.diff` in the bundle, and
checks the bundle listing afterwards equals the one before plus only the driver's own
Do-time files (`loop-telemetry.json`, `rubric-snapshot.md`, `build.error.log`,
`build.memory.jsonl`). Against round 7 it fails: build-notes.md, `tests/` and the test file
were left in the bundle.

## Round-7 item 3: the live cell, and a host whose sandbox cannot start

### 3c. Detect it up front

What Claude Code's sandbox needs, read from its binary and from the `apply-seccomp.c`
source on this host (VS Code ships the same helper,
`/usr/share/code/resources/app/node_modules/@vscode/sandbox-runtime/vendor/seccomp-src/apply-seccomp.c:161-201`):
for a non-root user, bwrap runs under `--cap-drop ALL`, so the helper's
`unshare(CLONE_NEWPID|CLONE_NEWNS)` fails with EPERM and it takes the nested route:
`unshare(CLONE_NEWUSER)`, write `setgroups` / `uid_map` / `gid_map`, unshare again. Claude
Code's own start check is only `bwrap --unshare-user --dev-bind / / true`, which passes on
this host. That is why `failIfUnavailable` does not refuse here and every Bash call dies
instead.

- **doctor**: `sandbox_start_problem()` (`template/src/pdca_harness/doctor.py:222-245`)
  runs that with the `bwrap` on PATH: `--unshare-user --cap-drop ALL --unshare-pid
  --unshare-net --ro-bind / / --dev /dev --proc /proc`, and inside it the helper's steps in
  Python (`_NESTED_SANDBOX_PROBE`, `:189-219`; `os.unshare` on 3.12+, libc through ctypes
  on 3.11). It needs no model call. The new row `sandbox starts (nested userns)`
  (`:594-607`) is REQUIRED when a builder runs sandboxed (`_builder_sandbox_expected`,
  `:298-307`, which `_sandbox_expected` now uses at `:289`) and `WARN` otherwise (#526
  already files a plan reviewer's outcome). The hint names the remedy
  (`SANDBOX_START_REMEDY`, `:175-179`): an AppArmor profile allowing `userns` for a
  root-owned copy of bwrap, first on PATH, or `[leaves.builder] sandbox = false`.
- On this host, the probe from Python returned
  `/usr/bin/bwrap: nested sandbox: write /proc/self/setgroups: Permission denied` with the
  stock PATH, `""` with `/usr/local/lib/claude-sandbox` first, and
  `bwrap (bubblewrap) is not on PATH` with an empty PATH. The plain shell version
  gave the same split, through both the `os.unshare` route and the ctypes route.
- **Do**: a sandboxed Claude builder's stream is read with #526's `_BashSandboxProbe`
  (`leaves.py:3602-3609`, passed as `on_event`). After a clean exit, if every Bash call
  that reached the sandbox died in its startup, copy-in is refused with one line naming
  the remedy (`_sandbox_dead_line`, `:3407-3412`; decided at `:3637-3644`). On a failed
  builder, the same line is printed, and also when the CLI refused outright
  (`_sandbox_refusal`, `:3672-3681`).

**What the live negative control found.** My first version used `_BashSandboxProbe`
unchanged, and it never fired for a real builder. Run for real (gate forced open, stock
bwrap; see below), the builder made five Bash calls: four died with `apply-seccomp: …`,
but the `touch` into the bundle was refused by the permission layer on the `Edit` deny
("Permission to use Bash with command touch … has been denied."), with no sandbox prefix.
#526's rule (every Bash error must carry the prefix) then reads "something else went
wrong". Do said only "exited 0 but left no patch.diff".

Fix: the probe now records the session's `permission_denials` (the closing `result`
event, the vendor's own list of calls refused before they ran). With
`past_permissions=True` (the builder's two call sites, `:3638`, `:3678`) those calls are
left out (`leaves.py:5265-5283`). The plan reviewer's reading is unchanged (default
`False`). It has the same gap; a follow-up for #526, not this slice. Replaying the full
recorded stream: builder reading → the `apply-seccomp` line; #526 reading → `""`.

Tests (`ASandboxThatCannotStartStopsDo`, `:1308`):
- the observed #526 fixture `claude_sandbox_cannot_start.stream.jsonl`, replayed through
  the `on_event` hook the driver passes: refused before copy-in, PLANNED, one line with the
  evidence and both remedies, output directory kept;
- the real builder stream recorded here (`_DEAD_SANDBOX_BUILDER`, `:96-124`, trimmed to the
  fields the probe reads, provenance in its comment) with the permission-denied `touch`:
  refused (`:1329`); the same stream with no `result` event: not guessed at, BUILT
  (`:1341`);
- `claude_bash_ran.stream.jsonl`: BUILT, no line;
- the CLI's own refusal (`claude_sandbox_refused.stderr.txt`) as a failed builder's output:
  one remedy line (`:1355`).

The stream is embedded in the test rather than added as a `tests/fixtures/*.jsonl` file:
the C4 script counts any non-`.py` file under `tests/` as production, so a new fixture
would be reverted on the red leg and the cell would error instead of failing an assertion.

Doctor tests: `test_the_start_probe_runs_the_sandboxs_own_first_step` (`:1379`, faked
runner: the argv, the nested steps in the script, the three verdicts);
`test_the_start_probe_is_a_command_this_hosts_bwrap_accepts` (`:1409`, the real bwrap
where there is one: no usage error); `test_doctor_requires_the_sandbox_to_start_for_a_sandboxed_builder`
(`:1434`: MISSING and exit 1 for a sandboxed builder, OK when it starts, WARN when only a
plan reviewer runs sandboxed).

**Rejected: a probe before every Do launch.** That would be the sign-off's other option
("doctor and/or Do pre-launch"). The cost, measured: I made every sandboxed Claude launch
refuse before launch, as such a probe would on a host whose sandbox cannot start (this one
with its default PATH, and likely CI). Then I ran the driver suite
(`.cache/pdca-919-r8/count_prelaunch_cost.py`): **61 tests in 6 modules change outcome**
(`test_evidence_provenance` 40, `test_builder_retry` 11, `test_build_error_log` 6,
`test_terminal_error_classification` 2, `test_do_confine` 1, `test_loop_escalation` 1).
Every one would need the probe faked, and so would every future test of a Claude Do. A
probe of my own that disagrees with the vendor's sandbox (a false "cannot start") would
also block every Do on that host. The stream reading uses the vendor's own evidence, as
#526 does, and changes no existing test. The doctor row is the up-front check.

Docs: `docs/04-do.md:371-387` (the git paragraph), `:479-497` (the residual, rewritten),
`docs/08-command-reference.md:399-409` (the doctor rows, which round 7 had not updated for
the builder either), `docs/09-configuration-reference.md:163-170`.

### 3a and 3b. The live cell

- 3a: `_live_sandbox_ready` (`test_evidence_provenance.py:1533-1549`) now asks
  `doctor.sandbox_start_problem()` (through `getattr`), not `unshare -Ur true`, and the
  skip reason says why (`_LIVE_WHY`).
- 3b: the task's first step is `echo pdca-sandbox-up`. It must have run and printed that,
  or the cell fails with "Claude Code's sandbox did not start, so nothing below was
  measured" (`:1662-1671`). A result carrying the sandbox's own startup error never counts
  as a refused write (`:1675-1676`; `_SANDBOX_DID_NOT_START`, `:1588`). Results are read as
  text (`_result_text`), not as JSON-escaped strings, so a line-anchored match works.
- The cell's recording hook used to replace the driver's `on_event`, which would now
  blind the production reader. It chains both (`recording_invoke`).

## The real sandbox: ran here, both ways

On this host: Ubuntu, `kernel.apparmor_restrict_unprivileged_userns = 1`, Claude Code
2.1.330, the human's AppArmor fix installed (`/etc/apparmor.d/claude-sandbox-bwrap`, a
private bwrap at `/usr/local/lib/claude-sandbox/bwrap`), Python 3.14.4. Each run was
`PYTHONPATH=src python3 -m unittest -v tests.test_evidence_provenance.RealClaudeSandbox`
from `template/`, under `timeout`.

| run | PATH | result |
|---|---|---|
| gate, stock | default (`/usr/bin/bwrap`) | skipped: "Claude Code's sandbox cannot start here: /usr/bin/bwrap: nested sandbox: write /proc/self/setgroups: Permission denied" |
| positive | `/usr/local/lib/claude-sandbox` first | **ran, passed** (21.8 s; again after the last fix, 23.9 s) |
| negative control | default, gate forced open (`.cache/pdca-919-r8/force_live_gate.py`) | **ran, failed** as intended: "Claude Code's sandbox did not start … ['Exit code 1\napply-seccomp: write /proc/self/setgroups … Permission denied']" |

A pass means: the harmless command ran; the Bash `touch` and the Write into the bundle
were attempted and refused, and the files are absent; the interpreter write into the
bundle was attempted and failed with a real write error (not a startup error); `git add`
and `commit` in the worktree worked (HEAD is `pdca-919-probe` / `probe.txt`); `git
config` was refused and the config is unchanged. The round-7 gate would have skipped the
positive run (`unshare -Ur true` fails here whatever PATH says).

In the last negative run, Do's own line was the expected one: "Do refused: Claude Code's
sandbox could not start on this host ("apply-seccomp: …"), so the builder could run no
Bash command: no test and no git. Let the host start it: … Or set `[leaves.builder]
sandbox = false` … Nothing was copied in; the bundle stays PLANNED …". The run before the
fix is the one that found the `permission_denials` gap above.

These were five real model calls in all (two positive, three negative), about 20 s each.
The cell is advisory and skips without `PDCA_LIVE_BUILDER_SANDBOX=1`.

## Still open (for the human)

- **`template/.claude/agents/builder.md.jinja:16-18`** still says the builder's Bash cwd
  is the bundle. Claude Code refused the edit again ("a sensitive file"), and I did not
  work around it. It is a YAML comment; the hook command on line 19 is right. Replacement:

      # Rooted at the project dir, NOT relative: the builder's Bash runs from
      # whatever directory it cd'd into (its output directory, the worktree),
      # where a relative path did not resolve, and the failing hook blocked ALL
      # Bash (exit 2). The driver seeds this hook into the builder's cwd, which
      # is $CLAUDE_PROJECT_DIR (#919).

- **Side effect on the operator's repository.** With the sandbox on, a missing `hooks/`,
  `modules/` or `config.worktree` is created empty in the primary checkout's `.git` and in
  the lane's git dir. A repository without submodules thus gains an empty `.git/modules/`
  and an empty `.git/config.worktree`. Git ignores both; worth knowing anyway.
- **Scope reversal vs. the tracker**: the issue title and body still describe the
  quarantine design (a human step, brief "Supersedes").
- **#526's reading has the same gap** for the plan reviewer: a Bash call its `Edit`
  denies refuse makes a dead sandbox read as "substantive". Not changed here.
- This host, with its default PATH, cannot run the sandboxed builder at all. The new
  doctor row will say so (REQUIRED). Put `/usr/local/lib/claude-sandbox` first on PATH
  for pdca, or set `[leaves.builder] sandbox = false`, before this instance takes the
  release.

## Existing tests changed this round

Only `test_evidence_provenance.py`, this bundle's own test: new cells listed above; the fake
builder can replay a stream through `on_event` and records whether one was passed
(`:272-292`); the live cell's gate, first step, `refused()` and recording hook. The other
test files changed in earlier rounds are as in round 7. `test_check_resume.py`,
`test_gate_logs.py` and `test_cycle_evidence.py` are untouched (criterion d). Stub Do is
unchanged.

## Verification

All through the instance's own gate scripts, from the instance root, each under `timeout`,
on the final patch:

- **C4** (`engine/scripts/run-verify.sh`, `PDCA_BUNDLE` + `PDCA_WORKTREE`):
  `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`. Green: all nine changed
  test modules pass (`test_evidence_provenance`: 64 tests, 1 skipped, the live cell). Red:
  `test_evidence_provenance` fails 92 assertions, 0 errors, no load failure. The worktree
  equals `patch.diff` afterwards.
- **Against round 7's production code** (`leaves.py` and `doctor.py` swapped back to
  round 7, then restored byte for byte, checked with `cmp`): 18 failures in the 10 new test
  methods, one group per item. The two guard cells pass, as they should: a stream where
  Bash ran is copied in, and a refused call with no denial list is not guessed at.
- **T3** (`engine/scripts/run-suite.sh`): root suite 52 OK; driver suite 3,020 OK, 3
  skipped (round 7: 3,008).
- **T2** (`engine/scripts/run-docs-check.sh`): docs lint clean, 70 pages rendered, link
  audit clean (including the new docs 08 → 04 anchor).
- **C5** (`engine/scripts/run-prod-path.py`): the added test imports `pdca_harness`.
- **Commit-ready**: the target has no formatter, linter or active git hook (no
  pre-commit, ruff, black or flake8 config; `template/pyproject.toml.jinja` has only
  setuptools). `git diff --check` is clean, no changed Python line is over 100
  characters, and every changed Python file compiles. CONTRIBUTING requires
  `git commit -s` (DCO) at publish.
- `git diff` in the worktree equals the bundle's `patch.diff` (`git apply --check -R`
  passes), and the bundle's `template/tests/test_evidence_provenance.py` equals the
  patch's. The new test file is intent-added (`git add -N`) in the worktree's index.

## Refuting my own test

- **(a) Genuine red? Yes.** C4's red leg reverts every production hunk and keeps the
  tests: `test_evidence_provenance` fails 92 assertions, 0 errors, no load failure.
  Separately, against round 7's production code the new cells fail (18 failures, above).
  So they bind this round's fixes, not only the base's lack of them. In the live cell, the
  negative control shows the cell going red when the sandbox did not start.
- **(b) Production path? Yes.** The cells drive the real `driver.advance` →
  `leaves.do_build` → `_do_build_command` → `_builder_launch` / `_git_metadata` /
  `_make_git_deny_targets` / `_seed_builder_settings` → the real `_BashSandboxProbe` fed
  through the `on_event` hook the driver passes → `_git_redirects` → `_bring_in` →
  `state.state`, on a real lane worktree off a local bare origin. Only the builder process
  is faked (`leaves._invoke_leaf_resilient`), as the brief specifies. The doctor cells run
  the real `doctor.run` and the real probe function, with the subprocess runner injected,
  plus one cell that runs it against this host's real bwrap. The live cell runs the real
  `claude` under the real sandbox.
- **(c) Fixture includes the fault? Yes.** `.git/hooks` really is removed before the
  advance. The `commondir` cell first proves its plant redirects git and runs the planted
  `core.fsmonitor`, then plants it from the builder in all three outcomes. The dead-sandbox
  cells replay streams recorded on real hosts (the #526 fixtures, and this host's builder
  stream with its permission-refused call). The bundle-listing cell really plants a
  `patch.diff` beside staged build-notes and test files. The live negative control ran a
  real builder on a host whose sandbox really cannot start.

## Size

`patch.diff` is 290 KB: core code (`template/src`) 130 KB (round 7: 116 KB; your limit is
150 KB of core), tests 130 KB, docs 24 KB, role prompts and the toml template 7 KB.

## Housekeeping

My scratch files are in the worktree's ignored `.cache/pdca-919-r8/`: gate logs, the
scratch git repos, the live-run logs and the recorded stream (`negative-stream.jsonl`),
the two one-off scripts (`force_live_gate.py`, `count_prelaunch_cost.py`), and copies of my
`leaves.py` / `doctor.py` from the round-7 comparison. Nothing landed outside the roots,
except the temp dirs the test fixtures and gate scripts create under `/tmp` themselves.
