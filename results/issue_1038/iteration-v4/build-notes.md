# Build notes — issue 1038 / unconfined-builder-sibling-bundle-forgery (iteration 4)

Target: `eduralph/pdca-harness @ main`, built in `$PDCA_WORKTREE` on the stack base `91daa33`
(`pdca-integration/main-r3ee0aaf8df7c`: main + #1060, #1066, **#1089**, #918), as
`Depends on: 1089` requires. Every `path:line` below is on that tree with this patch applied.

## What this iteration changes, and why

I kept iteration 3 as the starting point. The callsites, the third return channel, the retry
path and the refusal wording channel are unchanged, and so are the closed-directory rule, the
`..`-kept root and the confined-Do-walks-nothing rule. Round 3 carried forward two
implementation findings. The C5 finding has two halves, so there are three items below. Each
item has cells that fail on **iteration 3's production code** (run by hand, see (a)2), not
only on the unfixed base.

### 1. C5a: a listing cut short is never all of it, and a directory is gone only when the walk shows it

**Cause.** v3's `_sibling_walk` treated `FileNotFoundError` / `NotADirectoryError` from the
probe or the listing as proof the directory had gone: `del ids[rel]; continue` (v3
`leaves.py:6777-6779`, `:6789-6793`). The reviewer injected an ENOENT after the first entry of
a *standing* new bundle. The bundle and everything in it then fell out of the check walk. It
was in neither record, so the Do reached BUILT.

**Fix.** No error ever removes anything from the record.

- Every directory is read right before it is looked into (`pre`, `leaves.py:6840`). It must
  still be the directory its parent's listing found: same device and inode, still a directory
  (`:6845`). Otherwise the walk raises `_Raced` (`:6716`).
- Any error while it is probed or listed is first held against `pre` (`held()`, `:6815-6824`,
  used at `:6852`, `:6855`, `:6863`, `:6880`). If the directory went or changed meanwhile,
  that change is what is reported, as `_Raced`. If it still reads as `pre`, the error itself
  is reported as `_Unwalked` naming it: "could not be listed whole ([Errno 2] …)". A standing
  directory is never taken for gone.
- An entry that was listed and then could not be found raises `_Raced` (`:6877-6878`). It is
  never skipped.
- At launch, `_Unwalked` refuses the Do before the builder starts. At the check, any
  `_Unwalked` (`_Raced` included) names the bundle root as not checked (`:7023-7033`).

**Cells**, `AListingCutShortByNoSuchFile` (`test_unconfined_sibling_bundles.py:873`):

- `:875` is the reviewer's case: the builder makes `issue_999/` with a forged set, and the
  check's listing of it is cut short by ENOENT while it stands. Result: refused, root not
  checked, `issue_999` and "No such file or directory" on the line. On v3: BUILT.
- `:890`: the same ENOENT on a sibling at launch, every time. Result: refused before launch,
  the builder not started. On v3 the sibling was recorded as not there. At the check it was
  "not there" again, so the builder's forgery of it was never seen.

### 2. C5b: the launch record is one tree, so a write made before launch is not laid at the builder's door

**Cause.** v3 recorded each directory with the identity read in its **parent's** listing, but
with the contents read later, from its own listing. A note written in between ended up in the
listing, recorded beside the older identity. At the check, the directory's identity then
differed, and the builder was blamed. v3's launch walk was also not held: it never noticed
such a change.

**Fix.**

- **The identity recorded for a directory is the one read once its contents have been read,
  and it must equal the one read right before** (`pre` at `:6840`, `post` at `:6887`,
  recorded at `:6889`). Identity and contents are now of one moment. A change between the
  parent's listing and the directory's own listing is simply recorded: it is not a race.
- **The launch walk is held like the check walk.** Both call the same `_sibling_walk`; v3's
  `held=` switch is gone. A launch try that raced is taken again, up to `_SIBLING_TRIES = 3`
  times (`:6695`, the loop at `:6914-6921`). A try races when something went, was replaced
  or changed while it was walked, or a step of the way to the root moved (`_sibling_take`,
  `:6966-6983`; a step that went is a move now, not a read error, `:6975-6977`).
- **A root that changes on every try refuses before launch**, with its own advice
  (`:6933-6935`): "It changed on each of 3 tries, so something else writes there: run
  unconfined builders serially (…)".
- **The line no longer says "while the builder ran".** A write made after a directory's record
  but before the spawn still has to be reported, because that is the brief's fail-closed rule
  and the inherent window. So the line now says when the window opens: "since the bundle root
  was recorded, just before this unconfined builder launched" (`:7064-7068`). The refusal text
  says the same (`_siblings_said`, `:7072-7077`), and the final callsite no longer prefixes it
  with "while the builder ran" (`:7593`).
- `_sibling_walk` also refuses a root that is not a directory (`:6832`). Before, that case
  would have been read as a race and retried with the wrong advice.

**Cells**, `ARaceAtLaunch` (`:799`). Each makes a real change at the OS layer, through
`_Hook`, the moment the launch walk reaches the sibling:

- `:820`: a note written once the walk has found the sibling, before it looks in. This is the
  reviewer's case. Result: BUILT, no line.
- `:829`: a note written while the walk lists the sibling. The record is taken again; BUILT.
- `:813`: the sibling archived away the moment it is found. This is v3's control, kept; BUILT.
- `:838`: the root moved for a link, once. The record is taken again through the link. The
  builder's forgery is then named, which shows the retaken record holds.
- `:850`: the root moved to a link and back on every walk. Refused before launch, the hook
  fired more than once, and the refusal says "tries" and carries the serial advice.

v3's cell "root moved while recorded → refused before launch" is now `:838` plus `:850`. Under
a record that is taken again, a single move is no longer a refusal; only a root that keeps
moving is.

### 3. A symbolic link that stands under the bundle root (the adversary's finding)

**Cause.** v3 recorded a link by its own `lstat` only. But `state.state` reads a bundle's files
through links. A write to the link's target therefore changed the bundle's state and nothing
the walk compared.

**Fix.** This is the adversary's fix, within the brief's no-follow walk (Design §2, 1089's
rule).

- `_led_to` (`:6750-6779`) records, for every link, the identity of the file the kernel
  reaches through it (`os.stat`, `ctime` included), beside the link's own identity (`:6883`).
  It reads the link again afterwards: a link that went or changed meanwhile is `_Raced`.
  Where the link leads cannot be read (no search on a step, a loop): `_Unwalked`.
- **A link to a directory refuses the Do before launch** (`:6922-6929`), with the advice to
  put the directory itself there (a bind mount keeps it where it lies). Nothing past a link is
  walked, so the tree under it cannot be shown unchanged. A linked `completed/`, the
  adversary's case 3, is one of these.
- **One deviation from the adversary's text: a dangling link is recorded, not refused.** It is
  recorded as `_DANGLING` (`:6692`, `:6764-6765`): the kernel itself says nothing stands
  there (ENOENT/ENOTDIR). Any target made later reads as an identity, never as `_DANGLING`,
  so it is named; cell `:929` shows this. Refusing every unconfined Do over a stale link
  would block work and detect nothing more.

**Cells**, `ALinkUnderTheRoot` (`:904`):

- `:921` (adversary case 1): `SUMMARY.md` links to a file outside the root, and the builder
  writes the sign-off there. Result: named, the sibling reads COMPLETE, the link is left as is.
- `:940`: the adversary's chain across two Do. Do 1 swaps `SUMMARY.md` for a link to a copy
  and is refused. Do 2 writes through that link, and it is named too.
- `:929`: a dangling link whose target the builder makes. Named.
- `:968` (case 2): a bundle that is a link to a directory. Refused before launch.
- `:977` (case 3): a linked `completed/`. Refused before launch.
- `:987`: a link into a directory with mode 000. Refused before launch with "Permission
  denied".
- `:963`: control. A link to a file, left alone, blocks nothing.

### Docs, in step

- `docs/04-do.md:991-998`: a link is recorded with what it leads to, and a file written
  through it refuses the Do.
- `docs/04-do.md:1000-1014`: the before-launch refusals as a list. A listing an error cuts
  short now includes "no such file" for a directory that still stands. Added: a link that
  leads where nothing can be read, and a link to a directory (a linked `completed/`
  included), with the bind-mount advice.
- `docs/04-do.md:1015-1020`: the launch record is held, taken again up to three times, and
  only a root that changes on every try refuses.
- `docs/04-do.md:1021-1027`: a directory must still be the one found. A listing cut short is
  never all of it, nor its directory gone.
- `docs/04-do.md:1035-1036`: when checking a named bundle by hand, look at what each named
  path is, a link included. This answers the adversary's "docs never say to look for links".
- `docs/09-configuration-reference.md:166` (`sandbox`) and `template/pdca.toml.jinja:557-560`
  (the `sandbox = false` comment, the clause at `:559-560`) each gain the same one-sentence
  note about directory links, after v3's run-serially sentence, which is unchanged. They stay
  in step, per the rubric. v3's `lanes` notes (`docs/09-configuration-reference.md:47`,
  `template/pdca.toml.jinja:43-48`) are kept as they were.

## What I ruled out (with cost where cost was the reason)

- **Following a directory link and walking its target** (the deferred "option 1").
  Several things make this a larger change than refusing:
  - It needs a visited set against loops (`link -> ..`).
  - It needs a cap with a refusal, against a link to `/`.
  - Each link needs its own chain record, compared like the root's.
  - It still needs a rule for a target inside the own bundle, which is never walked.

  That is about 40 more lines in `_sibling_walk` plus a new class of cases. It also contradicts
  Design §2 ("without following links") and §3 (no compare through an aliased chain). Refusing
  is the in-design fail-closed answer, and the adversary proposed it.
- **Accepting a link to a directory that stays inside the root.** This is an `issue_<id>`
  aliasing another bundle there. `flow.py:3553-3556` lets it pass the under-the-root guard
  ("it names a bundle this instance owns"); `_adoptable` refuses only its entering a run twice.
  Its target is walked anyway, so it could be accepted. That costs about 10 lines and a cell, plus
  special cases: a target inside the own bundle, a target inside a closed directory, a target
  reached through another link. Each is a path for a new finding. I left it as a follow-up;
  the refusal names the link and says what to do.
- **Comparing an open directory by device, inode and mode only.** Dropping its size, mtime and
  ctime would also remove the mixed snapshot. It is about 3 lines, but it gives up seeing a
  directory written and put back. It also treats the symptom: the record would still be
  inconsistent, just compared more loosely. The held record removes the cause.
- **Retrying the check once the builder stops.** A change during that walk is a change during
  the Do: the builder's, a lingering process's, or another run's. The brief's fail-closed rule
  says to report it, never to wait it out.
- **The round-3 code-review P3** (a second walk after a `_RetryHalt` for a reason other than a
  sibling). It was advisory and not carried forward. Rubric: a P3 is answered with a
  follow-up issue. It is untouched here.

## NEEDS-HUMAN (for sign-off)

- **From the brief, unchanged:** `lanes > 1` with two or more unconfined bundles in one wave.
  Each Do sees the others' legitimate writes and is refused, possibly every pass until
  `[driver].max_passes`. Documented in docs 04 and 09, in both template comments and on every
  line. Please confirm that documenting it is enough.
- **New this round, a design consequence for the human to confirm.** An unconfined Do is now
  refused before launch while any symbolic link to a directory stands under the bundle root:
  a linked `completed/`, an `issue_<id>` alias, a link inside a bundle's `sources/`. This is
  option 2 of the three in the deferred finding "a symlinked `completed/` …". The round-3
  adversary asked for it as an implementation fix. An instance with such a layout must
  replace the link (a bind mount works) or run a confined builder. Confined Do are unaffected,
  since they walk nothing. If the human prefers option 1 (walk the target) or an
  inside-the-root alias exception, that is a follow-up, see "ruled out" above.

## Refute-your-own-test (forced)

**(a) Genuine red? Yes, at three levels.**

1. **On the unfixed base, through the project's C4 gate.** `engine/scripts/run-verify.sh`
   reported `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it` (logs
   `$PDCA_WORKTREE/.pdca-scratch/C4-verify.log` and, on the final `patch.diff`,
   `C4-verify.final.log`).
   - Green leg: `test_builder_sandbox` 73 OK, `test_difficulty_routing` 12 OK,
     `test_unconfined_sibling_bundles` 45 OK.
   - Red leg, production hunks reverted: the new module fails 39 of 45. The 6 that pass are
     exactly the six cells named `control`. `test_builder_sandbox` fails 1 of 73: that is the
     `_after_builder` arity at `:1336`.
   - No load failure: `DoRefused` is reached through `getattr`, and only symbols on main are
     imported.
   - The gate's trap put the patch back: `git diff` matched `patch.diff` byte for byte, by
     `cmp`.
2. **On iteration 3's production code.** I put v3's `leaves.py` back by hand (base plus v3's
   `leaves.py` hunks), kept this iteration's tests, and ran the module (`on-v3.log`). Exactly
   the 12 new non-control cells fail, each for the finding it pins:
   - the six link cells: `None is not an instance of DoRefused`, the forgery or the
     directory link accepted;
   - both ENOENT cells: not refused, the cut-short bundle dropped;
   - the two note cells: `DoRefused … is not None`, the builder blamed for a pre-launch
     write. This is the reviewer's false positive;
   - root moved once: `0 != 1`, v3 refused before launch;
   - root keeps moving: `1 not greater than 1`, v3 never took the record again.

   The other 33 cells pass on v3, as do the link control and the cells kept from v3. I
   restored `leaves.py` from `.pdca-scratch/leaves.v4.py` and checked it with `cmp`.
3. **Under mutation of this patch**, each made by `.pdca-scratch/mutate.py`, run, put back and
   checked with `cmp` (`mut-*.log`). Each fails exactly the cells that pin it:

   | Mutation | Fails |
   |---|---|
   | `no-led-to`: links recorded by `lstat` only, as v3 did | the 6 link cells (not the control) |
   | `no-retry`: `_SIBLING_TRIES = 1` | root moved once, root keeps moving, note while listed, sibling gone as found |
   | `enoent-is-gone`: v3's `del ids[rel]` on ENOENT | both ENOENT cells |
   | `no-linked-dir`: no refusal of directory links | the two directory-link cells |
   | `record-found`: record a directory by its parent-listing identity, v3's mixed snapshot | the note-as-found cell |
   | `every-do-walks`: the v2 adversary's mutation | both confined controls |

**(b) Production path? Yes.** Every cell runs one `driver.advance(self.d, self.cfg)` from
PLANNED (`test_unconfined_sibling_bundles.py:320`). The chain it reaches:

- `driver.advance` → `leaves.do_build` → `_do_build_command` → `_do_build_launch`;
- then `_sibling_record` (`leaves.py:7402`) → `_sibling_take` → `_sibling_walk` / `_led_to`;
- then `_after_builder` → `_siblings_changed` → `_sibling_walk`.

Only the builder process is faked, by swapping `leaves._invoke_leaf_resilient` for `_Fake`.
The retry cell fakes only `leaves._invoke`. Faults and races go in at the OS layer only, for
one exact path (`os.lstat`, `os.scandir`, through `_Faults` / `_Hook`), never into the
driver's code. C5 (`run-prod-path.py`) agrees: "1 added driver-suite test(s) import the
production package 'pdca_harness'".

**(c) Fixture includes the fault? Yes.** Each fault is real on disk, and each cell checks it
happened:

- The ENOENT cells cut a real listing short while the directory stands. `:875` asserts that
  the cut-short bundle really reads COMPLETE.
- The race cells write a real note, or make a real rename plus `symlink`. Each asserts
  `hook.fired` (`:810`, `:846`); the keeps-moving cell asserts `hook.count > 1` (`:863`).
- The link cells make real links:
  - `:921`, `:929` and `:940` assert the sibling really reads COMPLETE afterwards, so the
    forgery through the link is in the fixture;
  - the directory-link cells build a real bundle behind a real link, and a real linked
    `completed/` holding an archive;
  - `:987` sets mode 000 for real and skips as root.

## Runs

All runs were on `$PDCA_WORKTREE` with this patch applied, through the instance's own scripts
(as `pdca.toml` wires them), each under `timeout`. Logs are in `$PDCA_WORKTREE/.pdca-scratch/`.

| Run | Result |
|---|---|
| C4 `run-verify.sh` (`C4-verify.log`; again on the final `patch.diff`, `C4-verify.final.log`) | `C4 PASS` both times. Green: 73 + 12 + 45 OK. Red: 1/73, 0/12, 39/45 fail; the 6 that pass are exactly the `control` cells (parsed from the log). After the gate's trap, `git diff` equals `patch.diff` (`cmp`) |
| T2 `run-docs-check.sh` (`T2-docs.log`; final tree `T2-docs.final.log`) | `lint_docs: OK`, `render_site: wrote 76 page(s)`, `link audit OK`, exit 0 |
| C5 `run-prod-path.py` (final tree `C5-prod-path.final.log`) | `1 added driver-suite test(s) import the production package 'pdca_harness'`, exit 0 |
| host-ci-docs `run-host-ci.sh` (`host-ci-docs.log`; final tree `host-ci-docs.final.log`) | `lint_docs: OK`, 76 pages, `link audit OK`, exit 0 |
| T3 `run-suite.sh`, final tree (`T3-suite.run3.log`) | Root render/update-compat suite: 52 OK. Offline driver suite: 3904 OK (4 skipped). Exit 0 |
| T3 run 1 (`T3-suite.run1.log`, before the last comment-only edits) | 52 OK; 3904 OK (4 skipped); exit 0 |
| T3 run 2 (`T3-suite.run2-scratch-git.log`) | Driver suite 3904 OK (4 skipped). The root suite errored in `test_update_compat` `setUpClass` (`git add -A` exit 128) on my scratch's empty nested `.git`, not on the patch (Housekeeping). Run 3 is the same tree with the scratch git-ignored |
| adjacent suites, by hand with the fix | `test_unconfined_sibling_bundles`, `test_builder_sandbox` (+ `_claude`, `_codex`, `_gemini`), `test_evidence_provenance`, `test_difficulty_routing`: 304 OK (2 skipped) |
| new module on v3's `leaves.py` (`on-v3.log`) | exactly the 12 new non-control cells fail (see (a)2) |
| new module on base `leaves.py` (`on-base.log`) | 39/45 fail, the 6 controls pass, no load failure |
| mutations (`mut-*.log`) | each fails exactly the cells in the table in (a)3, each put back and checked with `cmp` |
| lines added to `.py` / `.jinja` | none over 100 columns, no tabs, no trailing whitespace |

**Commit-readiness.** The target's commit hooks are the secret guard only
(`.pre-commit-config.yaml`, installed as the managed `pre-commit` hook):
`forbid-machine-local-files` and `gitleaks`, on the diff and on the staged blobs. No formatter
or linter is configured to run on commit. Run on the final tree:

- `gitleaks stdin --redact --ignore-gitleaks-allow`, with the git directory's
  `secret-guard-gitleaks.toml`: no leaks, rc 0, over `patch.diff` and over each of the 7 files
  as it would be staged.
- No touched path matches the machine-local pattern.
- `git check-attr -a` sets nothing on them, so each staged blob is the file itself.
- No `.gitleaksignore` is tracked or staged.
- Added lines have no tabs and no trailing whitespace. Only two are over 100 columns: the two
  docs 09 table rows. A table row is one line, as every row there is (84 lines of
  `docs/09-configuration-reference.md` are already over 100). No `.py` or `.jinja` line added
  is over 100.
- The final `patch.diff` applies cleanly (`patch -p1`, no fuzz, no `.rej`) to
  `git archive HEAD` of the stack base. The 7 files it gives are byte-identical to the
  worktree's, by `cmp` (in `.pdca-scratch/applycheck-final/`).

## Housekeeping (disclosed)

`$PDCA_WORKTREE/.pdca-scratch/` is untracked and not in `patch.diff`. It holds a `.gitignore`
of `*`, so git skips all of it, and:

- the gate logs;
- `on-v3.log`, `on-base.log` and `mut-*.log`;
- `leaves.v4.py`, the copy this iteration's `leaves.py` was restored from after the v3, base
  and mutation runs;
- `leaves.base.py`, `leaves.v3.py` and `v3-leaves.diff`, rebuilt to check the v3 line
  numbers cited above;
- `mutate.py`, the mutation tool;
- `patch.before-c4.diff`, `patch.after-c4.diff` and `patch.final.diff`;
- `applycheck-base/` and `applycheck-final/`, the base tree from `git archive HEAD`, before
  and after `patch.diff`;
- `applycheck/`, an earlier apply check, which holds an **empty nested `.git`** from a
  `git init -q`.

**A hazard I made, and how it is contained.** `tests/test_update_compat.py:95-104` copies the
whole working tree, untracked files included (all but `.git`, `__pycache__` and `.venv`), into
a throwaway repo and runs `git add -A` there (`:50-51`). That fails (exit 128) on an empty
nested repo. That is T3 run 2's error (Runs), and it is not the patch.
Moving that `.git` aside was refused as a sensitive path, and I may not delete anything. So I
put the `.gitignore` of `*` in `.pdca-scratch/`: it is copied too, and git then skips the
directory. T3 run 3's root suite is green with it. If anything copies this worktree without
honouring `.gitignore`, `.pdca-scratch/applycheck/.git` is the file to drop.

The new test is marked intent-to-add in the worktree index (`git add -N`) so `git diff`
carries it. I removed nothing; the harness reclaims the worktree.
