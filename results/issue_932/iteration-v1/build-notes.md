# Build notes — issue 932 (publisher grounded on a no-remote copy)

## Build base

- `$PDCA_WORKTREE` HEAD = `6e3dc01`, which equals `origin/main`. `$PDCA_VERIFY_BASE` is
  unset. The brief was written against `43b112c` with 931 "not on main yet". Since then,
  931 has merged (`8d0a447`, PR #995) and #915 has merged (`c6700fe`). So `main` is a
  superset of the brief's intended base (931's accepted patch on `43b112c`), and the
  "held if 931 is not accepted" condition doesn't apply. Every `path:line` below is on
  that worktree (`6e3dc01` + this patch).
- **`publish.py` is not touched.** #915's hunks are already on `main` byte for byte:
  `publish.py:262-263` calls `_checkout_base`, `_checkout_base` is `:769-778`, `cut_base`
  is `:781-800`. I compared them against `results/issue_897/sources/pr915-publish-hunks.diff`
  and they are identical. The brief's "copy #915's hunks" step is therefore a no-op.
  `_publish_stacked` is unchanged.

## What changed (path:line on the patched worktree)

- `template/src/pdca_harness/leaves.py`
  - `:6436-6437` `PUBLISH_COPY_INFIX` / `PUBLISH_COPY_MARKER`, with a comment that
    single-sources them for the sweep.
  - `:6502-6626` `_publisher_copy(d, cfg, env)`. Steps:
    - Needs a non-empty patch and a resolved checkout (`_primary_checkout`, `:1276`),
      else returns None silently.
    - `publish.cut_base` gives the ref (None → note). `rev-parse --verify --quiet
      --end-of-options <ref>^{commit}` resolves it in the primary (fails → note).
    - `mkdtemp(prefix=f"{primary.name}.pdca-publish-{pid}-", dir=primary.parent)`
      (`:6578`). The marker is written before the clone.
    - `clone --no-checkout <primary>` (hardlinked). Every remote is removed.
    - If the commit is absent (shallow primary), fetch it by hash from the primary with
      `--update-shallow` (`:6593`).
    - **Partial-clone refusal** (`:6596-6601`): `rev-list --objects --no-walk
      --missing=print <sha>`; any `?<id>` → note, no copy.
    - `checkout --detach`. Identity pinned as `_reviewer_repo` pins it (`:3556-3558` →
      `:6603-6606`).
    - `apply --index` + `reset -q --intent-to-add` (`:6611-6612`).
    - `finally` removes the holder unless the copy was returned, so KeyboardInterrupt is
      covered.
    - Every git step runs under the leaf's own scrubbed env, with
      `GIT_ALLOW_PROTOCOL=file` added for the build only.
  - `run_publish` `:6743-6773`. The copy is built first, then
    `merged["PDCA_TARGET"] = copy` through 931's overlay (`:6746`). Then 931's old-git
    refusal runs, then the grant `_grant_argv([copy] or [])` (`:6767`; `_grant_argv` is
    `:1342`). A `finally` removes `copy.parent` (`:6773`). The #494 comment was rewritten
    (`:6762-6764`).
  - `_publish_prompt(d, cfg, copy=None)` `:6778-6791`, and the sentence at `:6827`. It
    cites `$PDCA_TARGET`, says git has no remote there, and says HEAD is the base as last
    fetched with the patch uncommitted. With no copy it says `$PDCA_TARGET` is unset and
    to cite only the bundle's files.
  - Comments updated where they said "publish" is admitted to the checkout or "the
    checkout it is granted":
    - the grant table, `:1264-1270`
    - the `_bundle_grant` docstring, `:1358-1360`
    - the publisher section header, `:6376-6390`
    - `_PUBLISHER_DROP_NAMES`, `:6395-6396`
    - the `GIT_ALLOW_PROTOCOL` comment, `:6492-6497`
- `template/src/pdca_harness/sweep.py`
  - `:98-137` `_publisher_copies` (from v6). Two hardenings beyond v6:
    - `glob.escape` on the prefix.
    - The pid group is ASCII `[1-9][0-9]{0,9}` and bounded at `0x7FFFFFFF` (`:122`).
      Without the bound, a hand-made `repo.pdca-publish-99999999999-x` makes
      `os.kill(pid, 0)` raise `OverflowError` (checked: `os.kill(10**30, 0)` →
      `OverflowError`). `worktree._pid_alive` (`worktree.py:457`) does not catch that, so
      the whole primary's sweep would end in the "skipped" arm.
  - `:280-296` is the call. Module docstring updated. `from . import integrate, leaves,
    worktree` (`:42`): no cycle, because `integrate` already imports `publish`, which
    imports `leaves`.
- `template/src/pdca_harness/cli.py:374-376`: the sweep help line.
- `template/agents/publisher.md.jinja:65-75`: the wrapper body cites `$PDCA_TARGET`, with
  the same three facts as the prompt.
- `docs/03-plan.md`
  - `:527-528`: the transport bullet says the copy is built with local paths allowed.
  - `:529-547`: a new bullet for the copy (shape, no-copy cases, holder, marker, Ctrl-C,
    sweep). It ends by saying the copy does **not** stop the leaf reaching the real
    checkout by path ("see 6 below").
  - `:591-596`: residual 6 is rewritten. The leaf is granted the copy but keeps Bash and
    can reach the real checkout by path, so neither "no transport" nor the copy protects
    it (#933). Per the Threat grade, it does not present the copy as closing anything.
  - `:597-603`: residual 7 is corrected. A checkout owned by another user now gets no
    copy at all, because the driver builds the copy under the same empty config; it no
    longer gets a copy whose reads fail.
- `docs/07-crosscutting.md:1250-1253, :1262-1280` and `docs/08-command-reference.md:448-449`:
  the sweep's new sibling kind.

## Decisions and what I ruled out

- **Copy before the old-git refusal**, not after. 931's
  `test_publisher_git_check_asks_with_the_environment_the_leaf_gets` requires that
  `git --version` be asked with exactly the leaf's env, and that env now includes
  `PDCA_TARGET`. Checking first would ask without `PDCA_TARGET`, and that cell would fail
  on key sets. The cost is one hardlinked local clone that gets thrown away when git is
  older than 2.32; the fixture repos clone in milliseconds. The `finally` removes it.
- **Hardlinked clone kept** (no `--no-hardlinks`). `--no-hardlinks` would copy the whole
  object store on every publish: 34 MB for this target's `.git/objects` (`du -sh`). Shared
  inodes widen nothing the Threat grade doesn't already concede: the leaf can reach the
  real checkout by path anyway.
- **Partial clone: refuse, don't repair.** The primary itself lacks the blob. Getting it
  means a fetch from the promisor remote, i.e. the network, which breaks "without a
  fetch" and the no-transport rule. I reproduced the v6 hole while building:
  `checkout --detach` printed `error: unable to read sha1 file of y.txt` and **exited 0**.
  The test fixture shows the same thing before accepting either outcome.
- I did not use `_reviewer_repo`'s `git archive` recipe (forbidden by the brief: it drops
  history) or `drift._resolve_base` (also ruled out by the brief).
- `--end-of-options` on the primary's `rev-parse`: the ref is built from brief text. A
  base starting with `-` must not be read as an option.
- Note wording when `cut_base` is None: there is no ref to name, so the note says "the
  base publish cuts from" plus the reason, and names the checkout. The cell asserts one
  note naming the checkout (`test_no_base_to_cut_from_gets_no_copy`, `:2062`).

## Tests (`template/tests/test_leaf_workspace_admission.py`)

- Module helpers:
  - `_seed_checkout` (`:126`): `main` with two commits, an `origin` remote and
    `origin/main`. `_checkout` uses it.
  - `_is_a_copy_of` (`:141`).
  - `_PATCH` moved to the top; 931's duplicate was removed.
  - `_bundle` writes `_PATCH`. `_frozen` keeps its own non-applying patch; the only
    publisher spawn on a frozen bundle (`:430`) names an absent target, so it gets no copy
    anyway.
- (f), in the existing fake-`_invoke` class:
  - `test_publish_admits_the_bundles_own_checkout` (`:291`) asserts the copy (= the env's
    `PDCA_TARGET`), not the checkout, and that the copy is gone afterwards.
  - `test_no_spawn_admits_a_directory_nobody_named` (`:482`): the publisher admits
    "nothing, or one copy of a named checkout".
  - Docstring (i) (`:26-32`) rewritten.
  - Other `_admitted`/`_admits_nothing` callers on a publisher spawn, each checked:
    - `:465` lane worktree: green because the copy path holds no `.pdca-wt`.
    - `:430` never-widens: absent target → nothing.
    - `:521` generic: no flag → nothing.
    - `_drive_all_six`: still six spawns.
- 931's class: `_REMOVED` (`:659`) drops `PDCA_TARGET`. `_assert_holds_no_forge_key`
  (`:1029`) now accepts `PDCA_TARGET` absent, or naming the copy, never with the inherited
  value. The (g) cell (`:1503`) also asserts that the leaf held a copy that was gone
  before the driver pushed. All of child-1's cells stay green.
- New real-spawn class `PublisherLeafCopy` (`:1659`). It never replaces `_invoke`. The
  leaf script `_COPY_SCRIPT` (`:1623`) runs `git -C "$PDCA_TARGET" remote`,
  `log --oneline -3`, `diff --stat`, `rev-parse`, `symbolic-ref`, `status`, `config` and
  `cat-file -e`, and lists the holder.
  - (a): `:1836` (claude / codex / generic), `:1859` (adds and renames, intent-to-add),
    `:1881` (Ctrl-C during the clone; the marker is already there when the clone starts),
    `:1916` (Ctrl-C during the session), `:1925` (stub).
  - (b): `:1935` plain/remote-tracking, `:1947` no fetch (a real local upstream that moved
    on), `:1967` tip, `:1980` no tip, `:1989` merge mode, `:2000` Stacks on, `:2011` Onto,
    `:2019` unrelated checked-out branch.
  - (c): `:2033` shallow.
  - (d): `:2062` cut None, `:2074` unresolved ref, `:2081` patch doesn't apply, `:2093`
    partial clone (the recipe proof first, then either outcome), `:2134` target not on
    disk, `:2142` empty or missing patch.
  - (e): `:2182` (live / killed / stranger / symlink / empty-dead / live-building) and
    `:2245` (driver killed mid-clone). Each runs the real `run_publish` in its own process
    (`_DRIVER`, `:1650`).
  - Every (d) cell has a control spawn, or a fixture check, showing the same fixture can
    produce the forbidden outcome.
- Imports only existing API. The new symbols are not named in any assertion. Skip count
  in this module: 0.

## Refute-your-own-test (forced)

- **(a) Genuine red? Yes.** The project's own C4 gate (`engine/scripts/run-verify.sh`, run
  under `timeout`) gave `PDCA-EVIDENCE: C4 PASS`:
  - Green leg: 56 tests, OK.
  - Red leg (production hunks reverted): 27 FAILs, all assertion failures, no load errors.
  - I also mutated single production pieces:
    - Completeness check disabled → the partial-clone cell goes red. The leaf's
      `git diff --stat` dies with `fatal: unable to read <blob>`.
    - `sweep.py` reverted alone → both sweep cells go red ("owner process still alive"
      never reported).
    - The holder cleanup in `_publisher_copy`'s `finally` disabled → the Ctrl-C-in-clone
      cell goes red (`['repo.pdca-publish-<pid>-…'] != []`).
  - The tree was byte-compared against `patch.diff` after each mutation.
- **(b) Production path? Yes.** Every new cell calls the real `leaves.run_publish`, with
  the real `_invoke` spawning a real command-mode leaf script, the real `publish.cut_base`
  and real git. The sweep cells call the real `sweep.sweep` on what a SIGKILLed real
  driver process left behind. Nothing is mocked except PATH wrappers around the real
  `git` that inject the interrupt or slowness.
- **(c) Fixture includes the fault? Yes.**
  - Every checkout has a push-capable `origin`.
  - The parent env carries an inherited `PDCA_TARGET` naming the real checkout.
  - The partial clone really misses the blob, proven with the v6 recipe.
  - The shallow primary's plain clone really lacks the commit.
  - The "no fetch" cell has a reachable upstream that moved on.
  - The patch-doesn't-apply cell's checked-out HEAD does take the patch.
  - The sweep cells use a real SIGKILLed driver.

## Other runs

- Offline driver suite (`cd template && PYTHONPATH=src … unittest discover -s tests`,
  under `timeout`): 3218 tests, OK (`skipped=2`; both pre-existing, not in this module).
- Root render/update-compat suite: 52 tests, OK.
- T2 docs gate (`engine/scripts/run-docs-check.sh`): lint clean, render and link audit
  clean.
- Commit hooks: the target's pre-commit is the secret guard (gitleaks). `gitleaks stdin`
  over each touched file and over the diff: no leaks. The target configures no formatter
  or linter. I kept new code at the surrounding style. A few added lines are 93-97
  columns, as many existing lines are; there is no line-length rule.

## For the human

- **The worktree changed under me once.** Partway through, the test file reverted to HEAD:
  my first partial header edits (left by an earlier attempt) vanished, while my
  `leaves.py` edits stayed. The only processes with cwd in the worktree were my own
  shells. I re-applied everything, and the final tree equals `patch.diff` (byte compare).
  Worth a look if it recurs.
- Untracked scratch files I left in the worktree root, none of them in the patch:
  `.leaves.py.keep`, `.sweep-only.diff`, `.driver-suite.log`, `.root-suite.log`,
  `.verify.log`. They were left there because cleanup belongs to the harness.
- The prompt says "`pdca publish`" literally, as the existing prompt text already does at
  `leaves.py:6841`. The wrapper uses `{{ cli_name }}`.
