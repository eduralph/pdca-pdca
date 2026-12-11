# Build notes — issue 1038 / unconfined-builder-sibling-bundle-forgery (iteration 5)

Target: `eduralph/pdca-harness @ main`, built in `$PDCA_WORKTREE` on the stack base `91daa33`
(`pdca-integration/main-r3ee0aaf8df7c`: main + #1060, #1066, **#1089**, #918), as
`Depends on: 1089` requires. Every `path:line` below is on that tree with this patch applied.

## Starting point, and the scope the human set

I applied iteration 4's `patch.diff` unchanged (`git apply --check` clean on `91daa33`) and
changed only what sign-off carried forward. The human's ruling was: "rebuild to fix the
implementation issues only; no new scope or hardening beyond these." So the following are
all as in iteration 4:

- the callsites, the third return channel, the retry path and the refusal wording;
- the closed-directory rule, the link rules, the held launch record with its three tries;
- the `test_builder_sandbox` arity edit and the `test_difficulty_routing` move;
- docs 09 and `template/pdca.toml.jinja`.

Measured against iteration 4's `leaves.py`, this round adds 20 production lines and removes
5, all inside `_sibling_walk` (rebuilt and compared in `.pdca-scratch/`, see Housekeeping).

## 1. C5: the final audit no longer accepts a snapshot that went stale before the walk ended

**Cause.** `_sibling_walk` held each directory only while it was walking that directory:
`pre` before the listing, `post` after it (`template/src/pdca_harness/leaves.py:6844`,
`:6891`). Once it moved on, nothing read that part again. The reviewer's three writes during
the final walk each went unseen, and the Do reached BUILT:

- a note made in a sibling the walk had already finished;
- a file there rewritten in place, which leaves the directory's own ctime unchanged;
- a note made in the root after the root was listed.

The chain check after the walk (`:7036`) compares only device, inode and type (`_dir_id`,
`:4645`), so it does not catch these either.

**Fix: catch it.** Once the walk has ended, everything it recorded is read again
(`leaves.py:6895-6905`):

- the root, against `top` (`:6900`);
- then every entry in `ids`, against the identity recorded for it (`:6901-6903`). For a
  link, what it leads to is read again too (`_led_to`, `:6904-6905`).

Anything that no longer reads the same raises `_Raced`. `held` gained a `when` argument so
the message says which pass found it (`:6819-6828`): "changed while the bundle root was
walked, after the walk had read it" (`:6899`). Nothing else changes, and both walks get the
fix because they share `_sibling_walk`:

- **The check, once the builder stops or before a retry.** `_siblings_changed` already turns
  any `_Unwalked` / `_Raced` into "the bundle root … was not checked …: <path> changed while
  the bundle root was walked …", refusing the Do (`:7038-7048`).
- **The launch record.** `_sibling_record` takes a raced try again, up to `_SIBLING_TRIES`
  (`:6695`, `:6929-6936`). So a write made during the launch walk in a part it had already
  read no longer goes into a mixed record and gets blamed on the builder at the check. That
  was the last case left of round 3's C5b false positive.

**Why this suffices: the double-collect argument.** Each entry's first read happens before
the walk ends (call that moment T1), and its second read after. Identities carry ctime, which
no unprivileged process can set back, and any change to a file changes it. So an entry that
reads the same both times did not change across T1. A directory's identity changes whenever
an entry is made, removed or renamed in it, so its listing held across T1 as well. What is
returned is therefore the tree as it stood at T1. This rests on the same timestamp assumption
the design already makes for "a rewrite that restores size and mtime" (brief, Citations).

**Docs, in step.** `docs/04-do.md:1024-1035` (the "Afterwards" bullet) now says:

- once the walk has read everything, it reads the root and every entry again;
- a change made while the walk runs, in a part already read, is caught;
- what is compared with launch is the tree as it stood when the walk ended;
- a change made after the walk ended can go unseen, "as the gaps below say"
  (`docs/04-do.md:1051-1053`, unchanged).

The old text claimed "moves or changes while it is walked" without the re-read behind it.
That over-claim was the C5 finding (`docs/04-do.md:1021` in round 4). The launch bullet
(`:1018-1023`) needed no change: it said the record "is held … as the check below is", which
is now true for writes to parts already read as well.

**Cells**, `AChangeOnceTheWalkReadIt` (`template/tests/test_unconfined_sibling_bundles.py:779`).
The human asked for "a change after an earlier subtree was scanned":

- `_changed_once_read` (`:786`): `_Hook` is armed by the builder and fires just before the
  check walk lists the sibling's `sources/`. Depth-first order walks that right after the
  sibling itself (`setUp`, `:781-784`), so at that moment the sibling, and the root before
  it, have been read in full. The helper asserts:
  - the Do is refused after the builder ran;
  - `hook.fired`;
  - the root is named as not checked, with the serial advice;
  - the root is in the refusal.
- `:799`, a note made in the sibling: the line names the sibling `… changed`, and the note is
  left in place.
- `:805`, a file rewritten in place (the sibling directory itself reads the same): the line
  names that file.
- `:815`, a file written through the sibling's link to a file outside the root: the line names
  the link, "is a symbolic link to what changed". I added this cell so the link half of the
  re-read can fail (mutation `no-link-again` below). Without it, nothing pins that half.
- `:827`, a note made in the root after it was listed: the line names the root `… changed`.

And at launch, `ARaceAtLaunch` gets `:918`: a note written into the sibling as the launch walk
lists its `sources/` → the record is taken again → BUILT, no line.

## 2. Test gap: the `_closed` fail-closed branch now has a cell

The branch is `template/src/pdca_harness/leaves.py:6744-6746`, a refused search that the
directory's mode does not explain (an access list or a security module). It is unchanged,
and the cell is the round-4 adversary's, verified both ways:
`WhatCannotBeRecordedAtLaunch.test_a_sibling_whose_search_is_refused_though_its_mode_allows_it_refuses_before_launch`
(`test_unconfined_sibling_bundles.py:615`).

- The sibling is set to `0o755`.
- `_Faults` makes the walk's `..` lookup in it raise EACCES. That is exactly the call
  `_closed` makes (`os.lstat(os.path.join(p, os.pardir))`, `leaves.py:6734`).
- Asserted: refused before launch, the builder not started, the sibling and "mode does not"
  in the refusal, the sibling not COMPLETE.
- Under the adversary's mutation (`if False:` at `:6744`) it fails with
  `1 != 0 : the builder was started`.
- It needs no root skip: the fault is injected, and the mode check runs the same as root.

I also added one item to the docs 04 list of what refuses before launch
(`docs/04-do.md:1008-1010`). It describes this existing, now-tested branch in contrast to the
closed-directory bullet. It is a description, not new behaviour.

## What I ruled out (with cost where cost was the reason)

- **"Make the docs claim match", with no code change.** About 6 docs lines and one cell
  asserting BUILT. I rejected it for three reasons:
  - It would accept by definition what the human's ruling says the final audit "must not
    accept".
  - It would keep the launch-side mixed record, so a write during the launch walk in a part
    already read would still refuse the Do in the builder's name.
  - A single pass cannot show the tree identical to launch at any one moment, which the
    brief's fail-closed rule asks for.

  The fix is the smallest one that removes the cause (+20/−5 production lines).
- **A second full walk, compared with the first.** It adds a `scandir` of every directory
  per walk, on top of the `lstat`s. Under the design's timestamp assumption it detects
  nothing more: a directory's identity already changes whenever an entry is made, removed
  or renamed in it.
- **Re-reading directories only.** It misses an in-place rewrite, which leaves the
  directory's ctime unchanged (the reviewer's third case). Mutation `dirs-only-again` below
  fails exactly the in-place and through-a-link cells.
- **Walking until two walks agree.** Under steady writes this does not end without a cap,
  and with a cap it detects what one re-read detects, at two or more times the cost.
- **A check-time `_closed` cell as well.** Under the `if False:` mutation the check still
  refuses: the sibling would read "was closed to this user", where the code gives "not
  checked". So that cell would pin only wording. The launch cell pins the behaviour (the
  builder started or not), which is what the mutation broke.

## NEEDS-HUMAN (for sign-off), carried, nothing new

- **From the brief, unchanged:** with `lanes > 1` and two or more unconfined bundles in one
  wave, each Do sees the others' legitimate writes and is refused, possibly on every pass
  until `[driver].max_passes`. This is documented in docs 04 and 09, in both template
  comments, and on every line. Confirm that documenting it is enough. The re-read widens
  each check's window a little: one more `lstat` per entry. It does not change this.
- **Iteration 4's design consequence, still open:** an unconfined Do is refused before launch
  while any symbolic link to a directory stands under the bundle root (a linked
  `completed/`). The round-4 adversary raised it as NEEDS-HUMAN [human]
  (`iteration-v4/check-advisory-adversary.md`). The human's ruling for this round ("no new
  scope or hardening") leaves it as it is, and this patch does not touch it.

## Refute-your-own-test (forced)

**(a) Genuine red? Yes, at three levels.**

1. **On the unfixed base, through the project's C4 gate.** `engine/scripts/run-verify.sh`
   printed `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`
   (`.pdca-scratch/C4-verify.log`).
   - Green leg: `test_builder_sandbox` 73 OK, `test_difficulty_routing` 12 OK,
     `test_unconfined_sibling_bundles` 51 OK.
   - Red leg, production hunks reverted: the new module fails 45 of 51, 0 errors and no
     `_FailedTest`. The 6 that pass are exactly the six `test_control_*` cells (compared with
     `comm`). All six new cells are among the 45.
   - `test_builder_sandbox` fails 1 of 73: the `_after_builder` arity cell, as in round 4.
   - After the gate's trap, `git diff` equals `patch.diff` byte for byte (`cmp`).
2. **On iteration 4's production code.** I rebuilt v4's `leaves.py` from the base plus v4's
   `leaves.py` hunks (`.pdca-scratch/leaves.v4.py`). `diff` against this round's shows only
   this round's change. Run with this round's tests (`on-v4.log`), exactly the four new
   stale-snapshot cells that existed then fail, each for the reported defect:
   - the three check-time cells (note in a sibling, in-place rewrite, note in the root):
     `None is not an instance of DoRefused`, because v4 accepted them, BUILT;
   - the launch cell: `DoRefused(...) is not None`, because v4 blamed the builder for a write
     made during its own launch walk.

   The `_closed` cell passes on v4, as it should: it pins a branch v4 already has. The
   through-a-link cell was added after this run. Mutation `no-again` (v4's walk exactly)
   fails it along with the other four.
3. **Under mutation of this patch.** Each mutation was written by `.pdca-scratch/mutate.py`
   from `leaves.v5.py`, run, and put back, then checked with `cmp` (`mut-*.log`). Each fails
   exactly the cells that pin it:

   | Mutation | Fails |
   |---|---|
   | `closed-if-false`: the adversary's `if False:` at `:6744` | the `_closed` cell (`the builder was started`) |
   | `no-root-again`: the root not read again | the note-in-the-root cell |
   | `dirs-only-again`: files not read again | the in-place cell and the through-a-link cell |
   | `no-link-again`: where a link leads not read again | the through-a-link cell |
   | `no-again`: no re-read at all (v4's walk) | all five stale-snapshot cells |

**(b) Production path? Yes.** Every cell runs one `driver.advance(self.d, self.cfg)` from
PLANNED (`test_unconfined_sibling_bundles.py:322`). It reaches:

- `leaves.do_build` → `_do_build_command` → `_do_build_launch`;
- `_sibling_record` → `_sibling_take` → `_sibling_walk` (re-read pass at `leaves.py:6895-6905`);
- after the builder, `_after_builder` → `_siblings_changed` → `_sibling_walk`.

Only the builder process is faked, by swapping `leaves._invoke_leaf_resilient` for `_Fake`.
Changes and faults go in at the OS layer only, on one exact path (`os.scandir`, `os.lstat`
through `_Hook` / `_Faults`), never in the driver's code. C5 (`run-prod-path.py`) agrees: "1
added driver-suite test(s) import the production package 'pdca_harness'".

**(c) Fixture includes the fault? Yes.** In each of the five stale-snapshot cells the change
is real on disk, made by the hook while the real walk runs. Each asserts `hook.fired`, then
checks that the change stands afterwards:

- the note exists (in the sibling, in the root, or in the sibling at launch);
- `notes.json` reads "resolved";
- the link's target reads ACCEPTED.

The `_closed` cell's fault is a real `PermissionError` from the `lstat` that `_closed` itself
calls, on a sibling whose mode really allows search (`0o755`, set by the cell).

## Runs

All runs were on `$PDCA_WORKTREE` with this patch applied, through the instance's own gate
scripts as `pdca.toml` wires them, each under `timeout`. Logs are in `.pdca-scratch/`.

| Run | Result |
|---|---|
| C4 `run-verify.sh` (`C4-verify.log`) | `C4 PASS`. Green: 73 + 12 + 51 OK. Red: 1/73, 0/12, 45/51 fail; the 6 passing are exactly the `test_control_*` cells; 0 errors, no load failure. After the trap, `git diff` equals `patch.diff` (`cmp`) |
| T2 `run-docs-check.sh` (`T2-docs.log`) | `lint_docs: OK`, `render_site: wrote 76 page(s)`, `link audit OK`, rc 0 |
| C5 `run-prod-path.py` (`C5-prod-path.log`) | `1 added driver-suite test(s) import the production package 'pdca_harness'`, rc 0 |
| host-ci-docs `run-host-ci.sh`, from the worktree as the row runs it (`host-ci-docs.log`) | docs lint clean, 76 pages, link audit clean, rc 0. My first try ran it from the instance root, where it rightly returns 77 ("not in this tree"); the row's cwd is the patched tree |
| T3 `run-suite.sh` (`T3-suite.log`) | Root render/update-compat suite: 52 OK. Offline driver suite: 3910 OK (4 skipped; round 4 had 3904, plus this round's 6 cells, none of which skip). `PDCA-EVIDENCE: root suite OK, driver suite OK`, rc 0. This covers the brief's (g): `test_builder_sandbox`, `test_evidence_provenance` and the confined-family suites |
| new module on v4's `leaves.py` (`on-v4.log`) | 50 cells then: exactly the 4 new stale-snapshot cells fail (see (a)2) |
| mutations (`mut-*.log`) | each fails exactly the cells in the table in (a)3; put back, checked with `cmp` |
| lines added | no tab, no trailing whitespace, no `.py` / `.jinja` line over 100 columns. Only the two docs 09 table rows from round 4 are longer; a table row is one line |
| apply check (`applycheck/`) | the final `patch.diff` applies to `git archive HEAD` of `91daa33` with no fuzz and no `.rej`; the 7 files are byte-identical to the worktree's |

**Commit-readiness.** The target's commit hooks are the secret guard only
(`.pre-commit-config.yaml`): `forbid-machine-local-files` and `gitleaks`, run on the diff and
on the staged blobs. No formatter or linter runs on commit. Run on the final tree:

- `gitleaks stdin --redact --ignore-gitleaks-allow`, with the repository's
  `secret-guard-gitleaks.toml` (git common dir): no leaks, rc 0, over `patch.diff` and over
  each of the 7 touched files;
- no touched path matches the machine-local pattern;
- `git check-attr -a` sets nothing on them;
- no `.gitleaksignore` is tracked.

## Housekeeping (disclosed)

`$PDCA_WORKTREE/.pdca-scratch/` is untracked and not in `patch.diff`. It holds a `.gitignore`
of `*`, so git (and `tests/test_update_compat.py`'s `git add -A` on its copy of the tree)
skips all of it. It holds no nested `.git`. Contents:

- the gate and run logs;
- `leaves.base.py`, `leaves.v4.py` (rebuilt from `v4-leaves.diff`, the `leaves.py` section of
  round 4's patch) and `leaves.v5.py`, the copy this round's `leaves.py` was restored from
  after each v4 or mutation run (checked with `cmp`);
- `mutate.py`;
- `v4tree/`, an aborted first attempt to rebuild v4's `leaves.py` with `patch` and an
  explicit file name. It left `.rej` files there and nothing outside it. Its first step,
  `git apply` run inside the worktree, skipped the out-of-directory path and touched nothing.
  I checked the real `leaves.py` with `cmp` right after.
- `applycheck/`, a `git archive HEAD` extract of the stack base (no `.git` in it), with the
  final `patch.diff` applied by `patch -p1`: no fuzz, no `.rej`, and the 7 files it gives
  are byte-identical to the worktree's (`cmp`).

The new test is marked intent-to-add (`git add -N`) so `git diff` carries it. It is also in
the bundle at the path the brief names, `template/tests/test_unconfined_sibling_bundles.py`,
byte-identical to the worktree's (`cmp`). I removed nothing; the harness reclaims the
worktree.
