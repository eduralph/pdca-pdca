# Build notes — issue 1038 / unconfined-builder-sibling-bundle-forgery

Target: `eduralph/pdca-harness @ main`, built in `$PDCA_WORKTREE` on the stack base
`91daa33` (`pdca-integration/main-r3ee0aaf8df7c`: main + #1060, #1066, **#1089**, #918), as
`Depends on: 1089` requires. All `path:line` below are on that tree with the patch applied.
The brief's line numbers are against `7bd3061`; 1089/918 shifted them (e.g. `_after_builder`
`:6079` → `leaves.py:6828`; docs `04-do.md:915-918` → `:983-986`).

## What changed, and why

Design ruling (Plan, 2026-12-10): option A, flag and refuse, no undo. Built to that.

**`template/src/pdca_harness/leaves.py`**

- `_lstat_id(p, *, ctime=False)` (`leaves.py:4622`): the brief says to use `_lstat_id` for
  identities **and** record `st_ctime_ns`. Added as a keyword so the three existing
  `#1029` callers (`:4956`, `:5058`, `:5284`) keep today's 5-tuple. They compare a
  config.worktree's identity at launch against itself, so adding ctime there would change
  their semantics, which is out of scope.
- New section "Every other bundle…" (`leaves.py:6660-6825`):
  - `_Siblings` (`:6681`): root (abspath of `cfg.bundle_root`), `own` (this bundle's path
    under the root, from both realpaths), `chain` (`_dir_id` of each `_steps(root)`, which
    is 1089's identity), `ids` (the walk).
  - `_sibling_walk` (`:6690`): iterative `os.scandir` plus `_lstat_id(..., ctime=True)`. It
    never follows a link (it descends only into `S_ISDIR` from lstat), reads no content, and
    skips `own` and its subtree. A directory it cannot list is recorded as
    `(*identity, "unlisted")`, which covers case (e). It uses a stack rather than recursion
    because `test_evidence_provenance.py:646` plants 600-deep trees, and a sibling can hold
    one too.
  - `_sibling_record` (`:6723`): taken in `_do_build_launch` right after
    `_refuse_unreadable` (`:7147`). That is before `worktree.record_launch` and before
    `_record_loop_attempt`, so a root it cannot list refuses with **no attempt counted**
    and no lane launch record written. The existing `except BaseException` drops the output
    dir, and `_do_build_command`'s handler puts the lane back. It is keyed on
    `launch.unconfined`, so a confined Do gets `watch=None` and never walks (Cases row 1).
    Nothing the driver writes between this record and the spawn lies under the bundle root.
    I checked each write: `_record_loop_attempt` writes `d/loop-telemetry.json`
    (`leaves.py:3176`). `record_launch` writes `<lane>.launch` beside the lane
    (`worktree.py:814-818`). The lane lock is `<lane>.lock` (`worktree.py:923`). Drive
    claims go in `process/.drive-claims` (`drive_claim.py:84-95`). The output dir is
    `<instance>.pdca-do` (`leaves.py:3384-3387`).
  - `_siblings_changed` (`:6753`) first compares the root chain against launch, using
    1089's `_dir_id` per step. If any step differs, it prints one line naming the root as
    not checked and returns `[root]`. A walk exception does the same. Otherwise it diffs
    the two walks (gone / changed / made). An entry whose identity is `None` counts as
    changed, per the brief's fail-closed rule. It then groups by bundle (`_bundle_under`,
    `:6746`: the first path part, or `completed/<x>`) and **prints one line per bundle
    inside the check**, so the line still comes out on the failed and raised paths of
    case (h). It returns the bundle paths. A directory that was made or changed and holds
    named entries is reported through those entries, so `completed/` made to hold a new
    archive does not get a redundant line of its own (comment at `:6794-6795`).
  - `_siblings_said` (`:6820`): the refusal wording, which never reuses the git wording
    (Design §4).
- `_after_builder` (`:6828`) gains `watch=` and a **third** return value (`:6855`),
  computed after 1089's git/lane checks. Sibling findings are never added to `changed`.
- Callsites:
  - Between retries (`:7207-7212`): it passes `watch=watch`, the launch's own record,
    because that callsite still passes `unconfined=""` (brief Cases row). On any finding
    it fills `outside` and raises `_RetryHalt`. The `_RetryHalt` handler's `why`
    (`:7281-7290`) now joins the git text and `_siblings_said(outside)` and keeps the
    existing fallback chain unchanged.
  - Final (`:7267-7268`): `watch=None if outside else watch`. This way the `finally` that
    runs after a `_RetryHalt` does not print the sibling lines a second time; cell (f)
    asserts they appear exactly once.
  - Copy-in (`:7331-7338`): `refuse_with` is the git text and/or `while the builder ran,
    <_siblings_said>`, joined with `; `.
- Comments and docstrings: the #976 section header (`:3282-3283`, which used to say "other
  bundles are #1038's") and `_RetryHalt` (`:3317-3322`).

**`docs/04-do.md`**: `:961-963` (the closing sentence of "What this does not cover yet")
and `:984-1009`, which replaces the old bullet (the Supersedes text). The new bullets say
what is detected (every entry under the root, identities only, at each check and however
the builder ended), what is not undone (a forged sibling may still read COMPLETE, so check
it by hand), the false positive from concurrent runs including `lanes > 1` up to
`[driver].max_passes`, the advice to run unconfined builders serially (`[driver].lanes =
1`), and that the two residuals below apply to siblings too.

**`template/tests/test_builder_sandbox.py:1336,1341`**: the only change outside the new
test. The brief says `_after_builder` "has no test that patches it", which is true, but
1089 added a test that **calls** it directly and unpacks two values
(`test_a_link_on_the_way_there_at_launch_is_gone_through_as_before`). Those two lines now
expect or unpack three values. Nothing else in that test changes.

## What I ruled out

- **Leaving `_after_builder` a 2-tuple** and calling `_siblings_changed` separately at the
  two callsites. The cost would be about the same: +2 lines at the callsites against +1
  signature line, +1 return line and the 2 test lines. I did not take it because the brief
  (Design §4, Citations) names `_after_builder` as the one place that runs "however it
  ended" and asks for a third return value. Deviating would split one "after the builder"
  check into two places for no gain.
- **Reusing 1089's `_moved()` for the root chain.** `_moved(links, p)` reads
  `links.dirs`, so reusing it means changing its signature (about 3 lines in 1089's code).
  Its rule also treats a step recorded as `None` as moved. For the bundle root that would
  refuse every Do whose root was absent at launch, even though nothing can have been
  forged there. I used 1089's primitives (`_steps`, `_dir_id`) with plain per-step
  equality instead (`leaves.py:6768`). Fail-closed still holds: a step that cannot be read
  both times leaves a root the walk cannot list, and that names the root.
- **Watching only state-deciding names, or only active bundles.** The brief rules this out
  (its Self-test). The walk covers everything under the root.
- **Undo, a hold marker, refusing by default, excluding own-lane bundles, forcing
  `lanes = 1`.** All ruled out at Plan.
- **A cap on walk size.** I added none. Memory is one tuple and one path string per entry.
  The brief allows a cap but requires one to refuse when exceeded, and that would add a
  new failure mode with no test asking for it.

## Judgement calls a reviewer may question

- An entry `lstat` cannot read at launch (`None`) counts as **changed** at the check even
  if it is still `None`, which is the brief's fail-closed rule taken literally. The only
  realistic cause is a sibling directory with `r` but no `x` permission, which lists names
  but cannot `lstat` them. Such a directory refuses every unconfined Do and is named
  (`can no longer be read`) until its mode is fixed. A mode-000 directory is fine, as
  (e) requires: its own identity is readable and it is recorded as `"unlisted"`.
- The root being **absent** both at launch and at the check gives no finding
  (`_sibling_walk` returns `{}`, and the chain compares `None == None`). Nothing stood
  there, so nothing can have been forged. If the root appears later, its chain step
  differs and the root is named.
- `d` outside `cfg.bundle_root` (only seen in tests) gives `own=None`. The whole root is
  watched, and `d`'s own writes are not under it.

## Refute-your-own-test (forced)

- **(a) Genuine red?** Yes. I reverted the production hunks and re-ran through the project's own C4 gate
  (`engine/scripts/run-verify.sh`, with `PDCA_BUNDLE`/`PDCA_WORKTREE` set). Its red leg
  runs `git apply -R` on everything except `tests/*` and `template/tests/*`. Red leg:
  `test_unconfined_sibling_bundles` ran 16 and FAILED 14. Those are exactly the
  non-control cells: (a)×2, (b)×3, (c)×2, (d)×3, the unreadable sibling made readable,
  (f) and (h)×2. Every one is an assertion failure (`None is not an instance of
  DoRefused`, `2 != 1 : attempt 2 was spawned`, `no line names … as not to be
  trusted`), never a load error: `DoRefused` is reached through `getattr`, and no
  symbol the fix adds is imported. The two (e) controls pass both ways, as designed.
  `test_builder_sandbox` also goes red on one cell (its `_after_builder` 3-tuple
  assertion). Before writing any production code, I saw the same 14 failures on the
  unfixed tree.
- **(b) Production path?** Yes. Every cell drives `driver.advance(d, cfg)` from PLANNED on
  a real command-mode `generic` builder config. Only the builder's process is faked:
  `leaves._invoke_leaf_resilient` for most cells, and only `leaves._invoke` for cell (f),
  so the **real** retry wrapper and its `prompt_for(2)` run. The launch record, the
  `_after_builder` check, the `_RetryHalt` handler, `_bring_in(refuse_with=…)` and
  `state.state` are all the production code. Nothing is mocked except `time.sleep`.
- **(c) Fixture includes the fault?** Yes. The fake builder writes into a real sibling
  bundle under the real `cfg.bundle_root`. Cell (a) asserts
  `state.state(sib) == COMPLETE` after the Do, so the forgery took. The control cells
  (e) keep a forged-COMPLETE sibling, or a mode-000 one, present and untouched, so they
  show the walk does not refuse merely because siblings exist.

## Runs

All runs are on the final patch unless noted.

- C4 (`./engine/scripts/run-verify.sh`, the gating per-fix row): green leg 73 + 16 OK;
  red leg 73 (1 failure) + 16 (14 failures); `PDCA-EVIDENCE: C4 PASS — red without the
  fix, green with it`. Afterwards the tree is byte-identical to `patch.diff`.
- T3 (`./engine/scripts/run-suite.sh`): root suite (render + update-compat) 52 OK;
  offline driver suite 3875 OK (4 skipped). `PDCA-EVIDENCE: root suite OK, driver suite
  OK`. This covers (g): `test_builder_sandbox`, `test_evidence_provenance` and every
  confined-family suite (claude / codex / gemini builder suites) are green. It ran
  before two edits that cannot affect it: one more docs sentence at `04-do.md:996-998`,
  and a shortened docstring line in the new test. C4 was re-run after both.
- T2 docs (`lint_docs.py`, `render_site.py --check`, as `run-docs-check.sh`): clean on
  the final docs.
- Root-suite tests reference none of the changed symbols (`grep` over `tests/` for
  `_after_builder|_lstat_id|_do_build_launch|leaves._|04-do`: no hits).

## Housekeeping

- I ran the docs checkers (`lint_docs.py`, `render_site.py --check`) the same way
  `engine/scripts/run-docs-check.sh` does, and both are clean. The render output went to
  an untracked `.docs-render-*` directory in the worktree. It is not part of the patch,
  and the harness reclaims the worktree. The suite and gate logs (`driver-suite.log`,
  `c4.log`, `c4-final.log`, `t3.log`) are in the same directory. I first wrote the
  driver-suite log into this bundle as `.driver-suite.log` and then moved it out to
  that directory. I also wrote one stray `git diff` copy to
  `/tmp/claude-1000/now.diff` (the harness's temp dir) by mistake. It is harmless, and
  I left it rather than remove it.
- The target's commit hooks (`.pre-commit-config.yaml`) are the machine-local-file guard
  and gitleaks. The patch adds no such file and no secret. The target configures no
  formatter or linter, and CI has no lint step for `template/src`.

## NEEDS-HUMAN (from the brief)

- `lanes > 1` with two or more unconfined bundles in one wave: each Do sees the other's
  legitimate writes and is refused, which can repeat every pass until
  `[driver].max_passes`. This is the ruling's accepted false positive. It is documented in
  docs 04 and named in every refusal line ("run unconfined builders serially
  (`[driver].lanes = 1`)"). The driver neither forces `lanes = 1` nor excludes its own
  lanes. Please confirm at sign-off that documenting it is enough.
