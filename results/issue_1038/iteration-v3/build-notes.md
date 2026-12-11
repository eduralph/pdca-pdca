# Build notes — issue 1038 / unconfined-builder-sibling-bundle-forgery (iteration 3)

Target: `eduralph/pdca-harness @ main`, built in `$PDCA_WORKTREE` on the stack base `91daa33`
(`pdca-integration/main-r3ee0aaf8df7c`: main + #1060, #1066, **#1089**, #918), as
`Depends on: 1089` requires. Every `path:line` below is on that tree with this patch applied.

## What this iteration changes, and why

Iteration 2's design is kept: the callsites, the third return channel, the retry path, the
own refusal wording, the closed-directory rule and the fail-closed launch refusals. Round 2's
carry-forward named five implementation findings. Each is addressed below. Each has a cell
that fails on **iteration 2's production code** (run by hand, see "Refute-your-own-test"
(a)2), not only on the unfixed base.

### 1. C5: the audit must refuse when directory identity changes during a walk

**Cause.** `_siblings_changed` read the chain to the bundle root once, before the walk
(v2 `leaves.py:6843`). It then walked by path (v2 `:6767`) and never read the chain, or
any directory's identity, again. A tree that moved under the walk was therefore taken as
checked.

**Fix, three parts:**

- **The chain is read again once the walk is done.** `_siblings_changed`
  (`leaves.py:6888`; `moved()` at `:6907`; the post-walk branch at `:6916-6917`): a step
  that no longer stands as it did at launch names the root as "not checked", and the Do is
  refused.
- **The check walk is held.** `_sibling_walk(..., held=True)` (`:6736`, called at `:6914`)
  reads every directory again once what is in it has been read (`:6815`). The root is read
  with `os.stat`, as the walk began (`root_id`, `:6760`), and every other directory with
  `lstat`. Each must equal the identity it was found with: for the root, the one at the
  walk's start; for any other directory, the one from its parent's listing. A difference
  raises `_Unwalked(here, "changed while it was walked")` (`:6820-6821`), which names the
  root as not checked. A closed directory is verified the same way, because its probe and
  listing are now one step (`:6776-6800`).
- **The launch record re-reads the chain after its walk** (`_sibling_record`,
  `:6856-6869`). A step that moved refuses the Do before launch with its own wording ("moved
  while what stands under the bundle root was read … Re-run once nothing else moves it").
  A step that cannot be read is refused with the actual error (`:6859-6864`).

**Both walks descend only into the directory found** (`:6822-6823`): the same device and
inode, still a directory. So neither walk ever goes on through a link swapped in mid-walk.

**Why the launch walk is not held.** The launch record S0 only needs each identity in it to
be a true observation from some time before launch. An inconsistent S0 can only produce
findings later, never hide one: ctime moves on every change to an inode, a rename included,
and no unprivileged process can set it back. Holding the launch walk would refuse the Do on
any harmless concurrent write during the roughly 40 ms walk. That is the class of refusal
the code review's P3 objected to (item 4).

**Cells**, in `AWalkHeldToWhatItFound` (`test_unconfined_sibling_bundles.py:709`). Each
move is a real `rename`, plus a `symlink` where the cell names one, made by `_Hook`
(`:177`) at the OS layer the moment the walk reaches the sibling. The builder arms it, so
it fires in the check, not in the record. Every path still reaches the same files, so the
walk reads every entry as it was at launch, which is how v2 returned `[]`.

- `:721`: the bundle root replaced by a link while the check walks.
- `:726`: the root's parent (the instance root) replaced by a link while the check walks.
- `:732`: a sibling moved away and back while the check walks. It is caught only by the
  per-directory hold.
- `:740`: the root replaced by a link while the launch record walks. Refused before launch.

**Proof that each part is pinned.** I ran a scratch mutation of each part on top of this
patch:

- Deleting the post-walk chain re-check fails exactly `:721` and `:726`.
- Disabling `if held and now != found` fails exactly `:732`.

I also printed the stack where each hook fires. The check-walk cells fire in
`_siblings_changed → _sibling_walk` (via the final `_after_builder`, `leaves.py:7414`),
and the record cell fires in `_sibling_record → _sibling_walk` (`:7294`).

### 2. A `bundle_root` with `..` after a symlink

**Cause.** `os.path.abspath` dropped `..` as text before the kernel resolved the link. The
walked path did not exist, `_sibling_walk` returned `None`, the v2 record accepted `None`,
and the check compared `None == None`.

**Fix:**

- **The root keeps its `..`.** It is `Path(cfg.bundle_root).absolute()` (`leaves.py:6841`).
  pathlib never collapses `..`, so the kernel resolves the walked path exactly as every
  other reader of `cfg.bundle_root` does. `config.py:741-744` joins the configured value
  onto the instance root unresolved.
- **The two premises the check rests on now refuse at launch, as the adversary asked:**
  - nothing stands at the root (`:6848-6851`);
  - `d` does not lie under the root, by both real paths (`:6852-6855`).

  This is fail-closed beyond the `..` case: any other way the walked root and the root the
  bundle lies under could disagree now refuses instead of passing.

**Cells**, in `TheRootTheBundleLiesUnder` (`:754`):

- `:756`: a `..` after a link. The cell first asserts that `abspath` names a directory
  that is not there, so the fixture holds the fault.
- `:773`: a root that does not stand.
- `:778`: a bundle outside the root.

The `..` cell also stays red with `abspath` put back. The does-not-stand refusal then
catches the misread root before launch, and the cell expects a refusal after the build.
Both layers have to be wrong for a forgery to pass.

**Side effect: one existing fixture moved.** In `test_difficulty_routing.py:50-54`, the
bundle sat directly under the temp dir while the fixture's `bundle_root` was
`<tmp>/results`, which does not exist. That test's `frontier` variant is a generic-profile
command builder, so it is unconfined, and its Do is now refused. That was the only failure
in the full offline driver suite: 1 error in 3882 tests before the fixture change.

I moved the bundle under `bundle_root` (`:53`), which is where `Config.bundle()` and
`find_bundle` (`config.py:546-562`) put every bundle. The test still asserts what it was
written for: that `do_build` dispatches to the routed command backend. No CLI path builds a
bundle outside the bundle root, so the refusal costs a real run nothing.

### 3. "Confined Do → no walk" is now pinned

The cells are in `AConfinedDoWalksNothing` (`:813`). They use a codex builder under its own
sandbox (`CODEX_CONFINED`, the argv `test_builder_sandbox_codex.py:57` calls `CONFINED`),
and each asserts that no "ran unconfined" line appears, which proves the fixture is
confined:

- `:820`: a sibling forged meanwhile (another run's write) → BUILT, and no "must not be
  trusted" line.
- `:826`: a `-wx` sibling, which refuses an unconfined Do before launch → BUILT, and no
  refusal.

**The adversary's exact mutation fails both cells.** That mutation is `watch =
_sibling_record(d, cfg)` at `leaves.py:7294`, so that every Do walks. Both cells are
controls on the base.

**Why codex and not claude:** the claude fixture needs the host-probe and doctor patches
of `test_builder_sandbox_claude.py:381-398`. The codex launch confines offline with nothing
patched but the builder.

### 4. A harmless race at launch refused with misleading advice (code-review P3)

**Fix.** A directory that is gone, or no longer a directory, by the time the walk looks
into it is dropped and compared as not there. This applies to both walks:

- the probe: `leaves.py:6777-6779`;
- the listing: `:6789-6793`.

**Advice now follows its cause.** The `chmod u+r` advice now rides only with the
"searched but not listed" `_Unwalked` (`:6794-6798`). The record's refusal ends with
"Fix what the error names" (`:6873-6877`), so no refusal carries advice meant for another
cause.

**Cell.** `ARaceAtLaunch` (`:790`): `_Hook` renames the sibling away right after the
launch walk's `lstat` of it, which is the code review's window (between listing and
probe). The Do reaches BUILT with no line. v2 refused it with `… "…/issue_SIB1" could not
be searched ([Errno 2] No such file or directory …)`, which is exactly the P3. On the base
the cell is red only because no walk reaches the sibling there, and its last assertion
says so.

### 5. Template config comments, and docs in step

- `template/pdca.toml.jinja:43-48` (the `lanes` comment) and `:556-559` (the
  `sandbox = false` opt-out) now say three things:
  - an unconfined Do is refused when anything else writes the bundle root while it runs;
  - a wave can be refused on every pass until `max_passes`;
  - run such builders serially, `PDCA_LANES` / `--lanes` included.
- `docs/09-configuration-reference.md:47` (`lanes`) and `:166` (`sandbox`) carry the same
  note. That is the config reference those keys point to, kept in step with the template
  per the rubric.
- `docs/04-do.md:983-1030`:
  - a confined Do walks nothing (`:987`);
  - the kernel-read root, the two launch refusals and the benign launch race (`:998-1005`);
  - the held walk (`:1006-1010`);
  - the closed-directory rule as before, split into its own bullet (`:1011`).

## What I ruled out (with cost where cost was the reason)

- **An fd-relative walk** (`os.open(..., O_DIRECTORY | O_NOFOLLOW, dir_fd=…)`, `fstat`,
  `os.scandir(fd)`). It would make the hold structural, because each listing would be of
  the verified inode itself. I rejected it for two reasons:
  - `dir_fd` and `scandir(fd)` do not exist on Windows (`os.supports_dir_fd`), and the
    driver is documented there, so a path-based branch is still needed.
  - The fd branch is about 35 more lines: open each directory against its parent's fd,
    `fstat` and compare, keep each fd alive while its directory waits on the stack, and
    close everything in `finally`.

  The path walk with a read-back finds the same swaps, because a rename sets the moved
  inode's ctime on Linux (`simple_rename_timestamp`, ext4's rename). A swap and back is
  therefore still a different identity; cell `:732` is that case.
- **Re-reading every directory once more at the end of the walk** (a whole-snapshot
  check). It costs one more `lstat` per directory and is still racy after the last
  re-read. What is left after the last read of a path is the named residual (a process the
  builder leaves running).
- **Not refusing a root that does not stand, or `d` outside the root.** Once `..` is kept,
  both are sound to accept, because the walk then covers the whole root. But the
  adversary asked for the refusal, and it closes any other spelling mismatch fail-closed.
  The cost is the one fixture moved (item 2).
- **Undo, a hold marker, refusing unconfined Do by default, excluding own-lane bundles,
  forcing `lanes = 1`.** All were ruled out at Plan, and they stay out.

## Deferred, not touched here

These are held in `deferred-findings.json` for the human:

- the symlinked `completed/`, or a sibling that is a link to outside the root. It is
  compared as a link, by `lstat`, and its target is not walked, per Design §2 "without
  following links". The human picks among the adversary's three options.
- `lanes > 1`;
- C3: Windows ctime semantics, and a builder that can override file modes;
- whether reporting without undo is enough.

## NEEDS-HUMAN (from the brief, unchanged)

- `lanes > 1` with two or more unconfined bundles in one wave: each Do sees the others'
  legitimate writes and is refused, possibly on every pass until `[driver].max_passes`.
  Docs 04, docs 09, both template comments and every refusal line now document this. They
  also name the `PDCA_LANES` and `--lanes` overrides. The driver neither forces
  `lanes = 1` nor excludes its own lanes. Please confirm at sign-off that documenting it is
  enough.

## Refute-your-own-test (forced)

**(a) Genuine red? Yes, at three levels.**

1. **On the unfixed base (the C4 gate).** I ran `engine/scripts/run-verify.sh`, the
   project's own red/green runner. Result: `PDCA-EVIDENCE: C4 PASS — red without the fix,
   green with it`. Log: `$PDCA_WORKTREE/.pdca-scratch/C4-verify.log`.
   - **Green leg:** `test_builder_sandbox` 73 OK, `test_difficulty_routing` 12 OK,
     `test_unconfined_sibling_bundles` 33 OK.
   - **Red leg (production hunks reverted):** `test_unconfined_sibling_bundles` fails 28 of
     33. These are exactly the 28 cells not named "control". The 5 controls (`:515`, `:520`,
     `:530`, `:820`, `:826`) pass, as controls must. `test_builder_sandbox` fails 1 of 73:
     `:1336`, `_after_builder`'s third return channel. `test_difficulty_routing` passes 12
     of 12 either way; its change only moves a fixture under the bundle root (item 2).
   - The race cell `:792` is red on the base only because no walk reaches the sibling
     there, and its `hook.fired` assertion (`:804`) is what says so. Its binding red is v2,
     in (a)2.
   - The gate's `trap` put the patch back. Afterwards `git diff` regenerated byte-for-byte
     into `patch.diff`, and `leaves.py` matched `.pdca-scratch/leaves.v3.py` by `cmp`.
2. **On iteration 2's production code.** I put v2's `leaves.py` back by hand (`git show
   HEAD:…` plus v2's `leaves.py` hunks), kept this iteration's tests, and ran the module.
   Exactly the 8 new non-control cells fail, and the 25 others pass:
   - `:792` (the launch race): v2 refused it with `"…/issue_SIB1" could not be searched
     ([Errno 2] No such file or directory …)`, the P3;
   - `:721`, `:726`, `:732` (moved while the check walks): v2 raised no refusal (`None is
     not an instance of DoRefused`), which is the `[]` the adversary saw;
   - `:740` (moved while the record walks): v2 started the builder (`1 != 0 : the builder
     was started`);
   - `:756` (`..` after a link): v2 raised no refusal, so the forgery went unnamed;
   - `:773` (a root that does not stand): v2 raised no refusal at all;
   - `:778` (a bundle outside the root): v2 refused only after the builder had run (`1 !=
     0 : the builder was started`).

   The two `AConfinedDoWalksNothing` cells pass on v2, as they must: v2 also walked only
   for an unconfined Do. They are controls; what makes them bind is (a)3. I restored this
   iteration's `leaves.py` from `.pdca-scratch/leaves.v3.py` afterwards and checked it with
   `cmp`. Log: `.pdca-scratch/v2-run-2.log`.
3. **Under mutation, on this patch.** Each mutation was made by hand, run, and put back
   (checked with `cmp`):
   - The adversary's own, `watch = _sibling_record(d, cfg)` at `leaves.py:7294` (every Do
     walks): both `AConfinedDoWalksNothing` cells fail with `DoRefused`
     (`mutation-run-2.log`).
   - The post-walk chain re-check deleted from `_siblings_changed` (`:6916-6917`): exactly
     `:721` and `:726` fail (`mut-chain.log`).
   - `if held and now != found` (`:6820`) disabled: exactly `:732` fails (`mut-held.log`).

**(b) Production path? Yes.** Every cell runs one `driver.advance(self.d, self.cfg)` from
PLANNED (`test_unconfined_sibling_bundles.py:306`). That reaches the real production chain:
`driver.py:75` `leaves.do_build` (`leaves.py:3202`) → `_do_build_command` (`:3251`, `:7163`)
→ `_do_build_launch` (`:7195`, `:7206`) → `_sibling_record` (`:7294`) and `_after_builder`
(`:7355`, `:7414`) → `_siblings_changed` (`:7001`) → `_sibling_walk`.

Only the builder process is faked: `leaves._invoke_leaf_resilient` is swapped for `_Fake`
(`:221`, `:299`), which writes where an unconfined builder could write. The retry cell
(`:643`) fakes only `leaves._invoke`, so the real retry wrapper runs. Faults go in at the OS layer only (`os.lstat`, `os.scandir`,
for one exact path, `:127`, `:177`), never into the driver's code. The stack trace each
`_Hook` fires in (`.pdca-scratch/where_hook_fires.py`) shows it fires inside the
production walk:

- the race in `_lstat_id:4630 ← _sibling_walk:6807 ← _sibling_record:6847 ←
  _do_build_launch:7294`;
- the check-walk move in `_sibling_walk:6787 ← _siblings_changed:6914 ←
  _after_builder:7001 ← _do_build_launch:7414`;
- the record move in `_sibling_walk:6787 ← _sibling_record:6847 ← _do_build_launch:7294`.

C5 agrees: "1 added driver-suite test(s) import the production package 'pdca_harness'".

**(c) Fixture includes the fault? Yes.** Each fault is real on disk, and each cell checks
that it happened:

- **The moves** are real `os.rename` calls, plus a `symlink` where the cell names a link
  (`_to_link`, `:214`), made the moment the walk reaches the path. Each cell asserts
  `hook.fired` (`:714`, `:746`). `:721` and `:726` also assert that the moved directory is
  still a link afterwards (`:724`, `:730`), so the driver did not quietly make it again.
- **The `..` cell** builds a real link `alias → <tmp>/real/inst` and sets `bundle_root`
  to `alias/../results`. It asserts that the sibling's real path lies under
  `<tmp>/real/results` and that what `abspath` names does not exist. So the misread is in
  the fixture, not assumed.
- **The does-not-stand and outside-root cells** use a real absent directory and a real
  bundle under another real root.
- **The race cell** renames the sibling away for real, right after the launch walk's
  `lstat` of it, and asserts the moved directory exists.
- **The confined cells** go through the real launch path for a codex builder whose argv
  is `codex exec -s workspace-write` (`:69`, `:817`). As in every cell, the builder
  process itself is faked. The production launch code decides that the builder is
  confined, and each cell asserts that no "ran unconfined" line appears (`:822`, `:831`),
  so the fixture really is confined. The `-wx` cell sets the mode for real, and skips as
  root, where modes do not bind.

## Runs

All runs were on `$PDCA_WORKTREE` with this patch applied, through the instance's own gate
scripts (`engine/scripts/…`, as `pdca.toml` wires them), each under `timeout`. Logs are in
`$PDCA_WORKTREE/.pdca-scratch/`.

| Run | Result |
|---|---|
| T3 `run-suite.sh` (`T3-suite.log`) | root suite: 52 tests OK. Offline driver suite: 3892 tests OK (skipped=4). `PDCA-EVIDENCE: root suite OK, driver suite OK`, exit 0 |
| C4 `run-verify.sh` (`C4-verify.log`) | `C4 PASS`. Green 73 + 12 + 33 OK. Red: 28/33 + 1/73 fail, 12/12 pass (see (a)1) |
| C5 `run-prod-path.py` | `1 added driver-suite test(s) import the production package 'pdca_harness'`, exit 0 |
| T2 `run-docs-check.sh` (`T2-docs.log`) | `lint_docs: OK`, `render_site: wrote 76 page(s)`, `link audit OK`, exit 0. The new `docs 09` → `04` anchor resolves |
| host CI parity `run-host-ci.sh` (`host-ci-docs.log`) | docs lint clean, site render + link audit clean, exit 0 |
| sibling module, by hand with the fix | 33/33 OK. The verbose listing shows every cell ran, none skipped. With `test_difficulty_routing`: 45 OK |
| sibling module on v2's `leaves.py` | exactly the 8 new non-control cells fail (see (a)2) |
| mutations (adversary's, post-walk chain, held read-back) | each fails exactly the cells named in (a)3. All put back, checked with `cmp` |
| full driver suite, before the `test_difficulty_routing` fixture move | 3882 tests, 1 error: that test's `frontier` Do refused, "`…/results` does not stand" (item 2) |
| `gitleaks stdin --no-banner --redact --ignore-gitleaks-allow` under the hook's own policy (`GITLEAKS_CONFIG=<git-common-dir>/secret-guard-gitleaks.toml`), over `patch.diff` and over each of the 7 changed files | no leaks found, rc 0 for all 8 |
| `git apply --check` of `patch.diff` onto base copies | applies cleanly. All 7 files byte-identical to the worktree |
| lines added to `.py` / `.jinja` | none over 100 columns, no tabs |

**Commit-readiness.** The target configures no formatter or Python linter. Its commit hook
is the secret guard (`.pre-commit-config.yaml`), which runs three hooks through
`<git-common-dir>/secret-guard-run`, with `GITLEAKS_CONFIG` set to the reviewed policy
(`[extend] useDefault = true`). I checked each one without staging anything:

- **`forbid-machine-local-files`.** None of the 7 paths matches its `files` pattern.
- **`gitleaks`, on the staged diff.** The `patch.diff` scan above is a superset of the
  lines it reads.
- **`gitleaks-staged-blobs`.** That hook pipes each staged blob through the same `gitleaks
  stdin` command. No git attribute applies to any of the 7 files (`git check-attr -a`
  printed nothing), so each blob is the file's bytes, which is exactly what I scanned.

There is no `.gitleaksignore` in the checkout, which the runner would refuse. CI runs only
the docs lint (`.github/workflows/docs-check.yml:41`), which T2 and the host-CI parity gate
reproduce.

## Housekeeping (disclosed)

`$PDCA_WORKTREE/.pdca-scratch/` is untracked and not in `patch.diff`. It holds:

- the suite and gate logs: `T3-suite.log`, `C4-verify.log`, `T2-docs.log`,
  `host-ci-docs.log`, and `driver-suite-1.log`, the run before the fixture move;
- the v2 and mutation logs;
- `leaves.v3.py`, a copy of this iteration's `leaves.py`, used to restore it after the v2
  and mutation runs. Each restore was checked with `cmp`;
- `patch.now.diff` and `patch.after-c4.diff`, `patch.diff` regenerated before and after C4
  to confirm the worktree still matches it;
- `applycheck/`, the base copies `patch.diff` was applied onto;
- `where_hook_fires.py`, which prints the stack each `_Hook` fires in.

I removed nothing. The harness reclaims the worktree.
