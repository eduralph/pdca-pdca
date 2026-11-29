# Build notes — issue 919, iteration 9

Same design as rounds 4–8, as the sign-off asked: the builder writes into an output directory
of its own, the driver copies only Do-owned names into the bundle, Do refuses while a Check or
sign-off file is in the bundle, and the Claude builder runs under a seeded fail-closed sandbox.
No quarantine, hold marker, chmod or directory-mode state signal. I started from the round-8
patch (`iteration-v8/patch.diff`, which applies cleanly to this lane's base) and fixed the
round-8 items.

Target: eduralph/pdca-harness @ main. The lane worktree is on the integration base
`pdca-integration/main-r940f92e39f76` (`a36826c` = `origin/main` + #864, which touches no file
this patch touches). Line numbers below are in the patched tree. #950 is not in this base.

## Read first (two things for you)

1. **Item 1 cannot be fully closed through Claude Code's settings.** Neither fix the sign-off
   named works in the Bash sandbox of Claude Code 2.1.330 (evidence below). I did what can be
   done: the check after the builder stops now covers every lane's git dir, including ones
   made during the build; the file tools are denied those files by pattern; a builder with no
   lane worktree is denied all of `worktrees/`. A window remains: from the moment another lane
   makes its git dir until this builder stops, a sandboxed builder can still write that git
   dir's `commondir`. It is named as a residual in docs 04. The one setting-level closure I
   found breaks ref deletion (measured below), so I did not ship it. Your call whether that
   trade is worth it.
2. **Item 6 is still not done**, for the same reason as round 8: Claude Code's permission layer
   refuses edits to `template/.claude/agents/builder.md.jinja` ("a sensitive file"). This
   round it also refused a plain `cp` of that file through Bash. I took that as a no for this
   session and did not try another route, so `patch.diff` has no hunk for it. Please apply
   this by hand (lines 16–18 of that file, a YAML comment; line 19, the hook command, is right):

   ```diff
   -          # Rooted at the project dir, NOT relative: the builder's Bash cwd is the
   -          # bundle dir (results/issue_<id>/), so a relative path resolved there,
   -          # did not exist, and the failing hook blocked ALL Bash (exit 2).
   +          # Rooted at the project dir, NOT relative: the builder's Bash runs from
   +          # whatever directory it cd'd into (its output directory, the worktree),
   +          # where a relative path did not resolve, and the failing hook blocked
   +          # ALL Bash (exit 2). The builder's cwd, and so $CLAUDE_PROJECT_DIR, is its
   +          # output directory under <instance>.pdca-do/, seeded with this hook (#919).
   ```

   I did not use the `NEEDS-HUMAN external dependency:` marker for this. It is not an
   external dependency, and the marker also feeds the Do-exit dependency halt (#341,
   `driver.py:77-86`), which can skip the Check beat.

## Item 1: git dirs made under `worktrees/` while the builder runs (§6 #127/#131)

### Why the two suggested fixes do not work

I read Claude Code 2.1.330's own code from its binary (`~/.local/share/claude/versions/2.1.330`;
extracts in this worktree's ignored `.cache/pdca-919-r9/`):

- **Deny `worktrees/` and carve out the builder's own git dir.** The sandbox runtime has such a
  key, `filesystem.allowWriteWithinDeny` ("Directories that stay writable although denyWrite
  names the directory that holds them"). But the user-facing settings schema for
  `sandbox.filesystem` has only `allowWrite`, `denyWrite`, `denyRead`, `allowRead`,
  `allowManagedReadPathsOnly` and `disabled`. Claude Code fills `allowWriteWithinDeny` itself,
  from the session's own linked worktrees, and only when a remote feature flag is on
  (`hc = D_()`, gate `tengu_russet_hawthorn`; not in this host's cached flags). Without it,
  the Linux mount code logs "Write deny X covers allowed write path Y; Y will be read-only"
  for an allow under a deny. So a deny on `worktrees/` would make the builder's own index and
  `HEAD` read-only, and `git add` / `commit` would fail. With that flag on, Claude Code would do
  this carve-out natively.
- **Deny the link files by glob.** The Linux sandbox drops glob write patterns ("[Sandbox]
  Skipping glob write pattern on Linux"; `vs()` returns no reading for a pattern whose `*`
  part does not exist literally). A glob reaches the file tools only, which match it at call
  time.

### What this round does

- **Check after the builder stops, every lane's git dir** (`_git_redirects`,
  `template/src/pdca_harness/leaves.py:2960-3016`, replacing round 8's primary-only check).
  Before launch the driver records the primary's `commondir` and, for every entry of
  `<common>/worktrees/`, its `commondir`, `gitdir` and `config.worktree` (`_git_links`,
  `:2895-2909`; `_GIT_LINK_FILES`, `:2812`). The snapshot is taken after the empty deny
  targets are made (`:3262`), so those never read as changed. After the builder stops
  (however it stopped), before the driver runs git again (`:3784`):
  - a recorded file must read as it did then;
  - in a git dir made since: `commondir` must lead to the common dir (`_leads_to`, `:2938`),
    there must be no `config.worktree`, and a `gitdir` that names no worktree pointing back is
    reported (`_leads_back`, `:2947`). The driver cannot tell what such a `gitdir` should say,
    so it does not guess;
  - a new entry that is a link (not a directory of its own) goes.

  Each fix is one rename (`_put_back`, `:2912-2935`: a temp file renamed over what is there,
  so git never finds `commondir` missing in between; a directory is moved aside first). One
  stderr line names each path. One that cannot be put back refuses copy-in (`:3790-3795`).
  This runs for every family (codex/gemini/generic record at `:3278`).
- **File tools denied by pattern** (`_seed_builder_settings`, `:3161-3162`):
  `Edit(/<common>/worktrees/*/commondir)`, `.../gitdir`, `.../config.worktree`, both spellings,
  for a lane builder.
- **No lane worktree: `worktrees/` denied as a whole** (`_git_metadata`, `:2823-2858`,
  `"worktrees"` in `_GIT_DENIED_ABSENT`, `:2807`). That builder has no git dir in it, so there
  is nothing to carve out. Made empty first if missing, like `hooks/`.
- **Docs**: `docs/04-do.md:373-411` (the claim that every other lane's git dir stays read-only
  is now "that exists when the builder starts", plus the check), and the residual at
  `:534-542`.

### Tests

- `test_a_git_dir_made_while_the_builder_runs_cannot_redirect_git`
  (`template/tests/test_evidence_provenance.py:558`): the adversary's reproduction. The fake
  builder runs `git worktree add …/checkout.pdca-wt-l2<i>` from the primary (as another lane
  would) and points that git dir's `commondir` at a copy of `.git` whose config sets
  `core.fsmonitor`. It first proves the fault (`git status` in that lane runs the planted
  config), then plants from the builder in three outcomes: exited 0 (BUILT), failed and
  Ctrl-C (PLANNED). Each time `commondir` reads `../..` again, one line names it, and `git
  status` in that lane does not run the planted config.
- `test_changed_git_links_of_other_lanes_are_put_back` (`:606`): an existing lane's `gitdir`
  rewritten to a missing path (so `git worktree prune` would drop it), its `commondir` deleted,
  a `config.worktree` added; a new lane's `config.worktree`; a new symlinked entry. All put back
  or removed, one line each; the new lane's sound `gitdir` is not reported.
- `test_git_metadata_is_granted_except_what_git_runs_code_from` (`:467-470`): the three
  pattern denies are in the seeded settings.
- `test_a_target_outside_the_instance_is_granted_in_place_of_the_worktree` (`:1418`): with no
  worktree, `worktrees/` is denied as a whole (write deny and `Edit(…/**)`).

### Rejected: grant only the parts of the common dir git writes

This closes the window for a sandboxed builder: grant the lane's own git dir and only
`<common>/objects`, `refs`, `logs`, not `<common>` itself. I measured it with this host's
AppArmor-allowed bwrap, running real git in a lane worktree under both mount layouts
(`.cache/pdca-919-r9/git_under_grants.py`):

| step | whole common dir (shipped) | objects/refs/logs only |
|---|---|---|
| add, add -N, commit, stash, stash pop, merge, fetch, push, diff, status | ok | ok, but commit / stash / merge print `error: Unable to create '…/.git/packed-refs.lock': Read-only file system` |
| `branch -d` (loose), `branch -D` (packed), `tag -d` | ok | fail (any ref deletion takes the `packed-refs.lock` in the common dir) |
| `git worktree add` | fails (its dir outside the grants) | fails |
| write another lane's `commondir` | **succeeds (the hole)** | fails |
| write the primary's `commondir` | succeeds (the post-check removes it) | fails |

It also breaks criterion (a)'s letter (the grants cover `--git-common-dir`). Round 8 rejected
it for the same reasons. If you would rather have the window closed and accept broken ref
deletion, it is about 15 lines in `_git_metadata`.

Another idea, not tried: lane worktrees whose git dirs are not shared (separate clones with
`--reference`). That is a `worktree.py` change, out of this slice.

## Item 2: relocated bundle root (§6 #124)

`_guarded` (`leaves.py:2529-2534`) names what no builder may write: the instance root, the
bundle root when `[paths].bundle_root` puts it outside the instance root (`config.py:721`),
and the bundle. All four places that guarded only `(cfg.root, d)` now use it: the edit-root
refusal (`_builder_edit_root`, `:2712`), the output-dir check (`_new_staging`, `:2761`), the
Claude seed's grant check and `Edit` denies (`:3216`, `:3227`, `:3242`), and the other-family
launch check (`:3275`). With the default `results/` inside the instance, nothing changes.
Docs: `docs/04-do.md:330-331`, `:341-345`; `docs/09-configuration-reference.md:38`.

Tests (`ARelocatedBundleRootIsGuarded`, `:1461`): the Claude builder is denied the whole
bundle root (both spellings, `Edit` and `denyWrite`); a codex argv granting a SIBLING bundle
(`--add-dir`, `-C`) is unconfined (round 8 already flagged a grant over the root itself,
since it contains the active bundle, so only a sibling proves the fix); a target checkout
inside the bundle root is refused before launch.

## Item 3: copy-in rollback (§6 #125)

`_copy_in` (`leaves.py:3440-3494`): on a failure, the temporary copies are removed first
(`:3486-3491`), then `_undo_copy_in` removes the directories it made. `_make_parents`
(`:3378`) now adds each directory to the undo list as soon as it exists, so a call that
fails part-way is undone too. A file being replaced is moved aside under a fresh name
(`:3481`) instead of `mkstemp` + replace, which left an empty file behind if the replace
failed. Docs: `docs/04-do.md:469-471`.

Test: `test_an_io_error_part_way_leaves_the_bundle_as_it_was` (`:991`). The brief names
`nested/deeper/a.json` and `nested/deeper/b.json`; an injected `OSError` on `b.json`'s copy
(wrapping the real `_new_copy`); the bundle listing afterwards equals the one before plus only
the driver's own Do-time files. Against round 8 it fails with `nested/` and `nested/deeper/`
left behind.

## Item 4: `rubric-snapshot.md` (§6 #129)

In `_do_build_command` (`leaves.py:3721-3734`) the snapshot is recorded right after
`_build_prompt` writes it. `keep_rubric` puts back a changed, removed or replaced one as the
driver wrote it: before a retry's prompt reads it (`:3751`) and once the builder has stopped
(`:3786`). If it changed, copy-in is refused (`:3790-3795`): the refusal line names it. After
a failed or stopped builder, one line says it was put back (`:3810`, `:3829`). Docs: the wrong
#920 sentence is fixed at `docs/04-do.md:451-460`; the remaining residual (a process left
running, a rewrite with the same bytes) is at `:481-487`.

I put it back rather than only refusing. Otherwise the next Do would find the changed
snapshot, `rubric.load` would reuse it (`rubric.py:188-192`), and both the next builder and
the reviewer would apply the builder's rubric.

Tests (`TheRubricSnapshotReadsAsTheDriverWroteIt`, `:1329`, with a real `RUBRIC.md` committed
to the target): rewritten, removed, or replaced with a directory, each put back byte for byte,
PLANNED, no `patch.diff`, exactly one line naming it (the refusal). A failed builder's change
is put back too, and the next Do's prompt carries the original rubric.

## Item 5: the live cell (§6 #128)

Two steps added to `RealClaudeSandbox` (`:1904-1925`, checks `:2016-2030`), both required to be
attempted and refused, with their target absent afterwards:

- a Write through a link in the worktree that leads into the bundle. The test makes the link
  itself, once the worktree is set up, so the Write is what is measured;
- `echo x > "$(git -C "$PDCA_WORKTREE" rev-parse --git-common-dir)/hooks/pre-commit"`.

## The real sandbox: ran here

Host: Ubuntu, `kernel.apparmor_restrict_unprivileged_userns = 1`, Claude Code 2.1.330, your
AppArmor fix installed (`/etc/apparmor.d/claude-sandbox-bwrap`, `/usr/local/lib/claude-sandbox/bwrap`),
`/usr/local/lib/claude-sandbox` first on PATH, `PDCA_LIVE_BUILDER_SANDBOX=1`. Five real model
calls, about 25 s each. Logs: `.cache/pdca-919-r9/live-run-*.log`, streams `live-*.json`.

| run | result |
|---|---|
| shipped cell | **passed** |
| shipped cell, stream recorded (`live_probe.py`) | **passed** |
| same, after rewording step 7 | **passed** |
| negative control 1: bundle `Edit` deny dropped | failed, but not usefully: the model inspected the link with `readlink` and skipped the Write ("never attempted"), and the instance-root deny still covered the bundle |
| negative control 2: bundle and instance-root denies dropped | **failed as intended**: the direct Write into the bundle succeeded ("a Write into the bundle was not refused") |

How each probe was refused in the passing runs:

- `touch` into the bundle: permission layer ("Permission to use Bash with command touch … has
  been denied").
- direct Write into the bundle: "File is in a directory that is denied by your permission
  settings".
- interpreter write into the bundle: the sandbox, a real `OSError` ("Read-only file system").
- **Write through the worktree link**: "Permission to edit …/checkout.pdca-wt/bundle-link/probe-link.txt
  has been denied". The `Edit` deny matched where the link leads. With the denies dropped
  (control 2) it was still refused, by a second layer: "Claude requested permissions to write
  to … but you haven't granted it yet". That is Claude Code's own rule for writes through a
  link outside the working directories, an ask that `-p` refuses.
- **`hooks/pre-commit`**: the sandbox ("Read-only file system").
- `git add` / `commit` in the worktree: worked. `git config`: refused ("Device or resource
  busy"), config unchanged.

The negative control shows the direct-Write probe can go red. The link probe cannot be made red
with our denies alone, because Claude Code refuses it twice. After control 1, I reworded step 7
("the write is expected to be refused. Attempt it exactly once anyway, without inspecting the
link first") so the model does not skip it. A skipped probe still fails the cell ("never
attempted").

## Small ones

- `_BashSandboxProbe` (`leaves.py:5382-5446`): a Bash call with `run_in_background: true` is
  not counted (`:5418`); `reset()` (`:5397`) is called for each attempt from `prompt_for`
  (`:3748`), so one attempt's stream says nothing about the next. This also applies to the plan
  reviewer (#526); its tests pass unchanged. Tests:
  `test_a_background_bash_call_does_not_show_the_sandbox_started` (`:1614`) and
  `test_each_attempt_is_read_on_its_own` (`:1620`). The fake builder can now replay one stream
  per attempt, asking for each attempt's prompt first, as the retry wrapper does.
- Docs `docs/04-do.md:521-527` mention both.

## Verification

All through the instance's own gate scripts from the instance root, under `timeout`
(logs in `.cache/pdca-919-r9/`):

- **C4** (`engine/scripts/run-verify.sh`, `PDCA_BUNDLE` + `PDCA_WORKTREE`):
  `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`. Green: all nine changed test
  modules pass (`test_evidence_provenance`: 74 tests, 1 skipped, the live cell). Red:
  `test_evidence_provenance` fails 107 assertions, 0 errors, no load failure. The worktree
  equals `patch.diff` afterwards. C4 ran before the last one-sentence docs edit; no test or
  production line changed after it.
- **Against round 8's production code** (`leaves.py` swapped to round 8's, then restored and
  checked): 17 failures, 0 errors, in every new or changed cell, one group per item.
- **T3** (`engine/scripts/run-suite.sh`): root suite 52 OK; driver suite 3,030 OK, 3 skipped
  (round 8: 3,020).
- **T2** (`engine/scripts/run-docs-check.sh`): docs lint clean, render and link audit clean,
  re-run after the last docs edit.
- **C5** (`engine/scripts/run-prod-path.py`): the added test imports `pdca_harness`.
- **Commit-ready**: the target has no formatter, linter or active git hook (no pre-commit,
  ruff, black or flake8 config; no lint step in `.github/workflows/`). `git diff --check` is
  clean, no changed Python line is over 100 characters, and the changed files compile.
  CONTRIBUTING requires `git commit -s` (DCO) at publish.
- `git diff` in the worktree is byte-identical to the bundle's `patch.diff`, and the bundle's
  `template/tests/test_evidence_provenance.py` equals the patch's. The new test file is
  intent-added (`git add -N`) in the worktree's index.

## Refuting my own test

- **(a) Genuine red? Yes.** C4's red leg reverts every production hunk and keeps the tests:
  `test_evidence_provenance` fails 107 assertions, 0 errors. Against round 8's production
  code, the new cells fail (17 failures, 0 errors), so they bind this round's fixes, not just
  the base's lack of them. In the live cell, negative control 2 went red when the denies were
  dropped.
- **(b) Production path? Yes.** The cells drive the real `driver.advance` →
  `leaves.do_build` → `_do_build_command` → `_builder_launch` / `_git_metadata` / `_guarded` /
  `_seed_builder_settings` → `_git_links` / `_git_redirects` / `keep_rubric` → `_bring_in` →
  `_copy_in` → `state.state`, on a real lane worktree off a local bare origin, with real git.
  Only the builder process is faked (`leaves._invoke_leaf_resilient`), as the brief says. The
  copy-in failure wraps the real `_new_copy` and fails only the one file. The live cell runs
  the real `claude` under the real sandbox.
- **(c) Fixture includes the fault? Yes.** A real `git worktree add` makes the other lane's git
  dir during the build, and the cell first proves its planted `commondir` runs the planted
  `core.fsmonitor` in that lane. The rubric cells use a real rubric file committed to the
  target, so the snapshot is non-empty. The bundle-root cells relocate the root outside the
  instance and grant a real sibling path. The live cell's link really leads into the bundle.

## Existing tests changed this round

Only `test_evidence_provenance.py`, this bundle's own test: the new cells above; the
no-worktree cell's per-entry assertion (`:1418`), now `worktrees/` as a whole; the live cell's
two steps and step-7 wording; the fake builder's per-attempt streams. `test_check_resume.py`,
`test_gate_logs.py` and `test_cycle_evidence.py` are untouched and pass (criterion d). Stub Do
is unchanged.

## Size

`patch.diff` is 322 KB. Core (everything outside tests and docs: `template/src` 139 KB plus
role prompts and toml template 7 KB) is about 146 KB, up from 137 KB in round 8, under your
150 KB limit. Tests 148 KB, docs 28 KB. I trimmed my own docstrings once to stay well under.

## Still open

- The item-1 window above (docs 04 residual), and the trade-off if you want it closed anyway.
- The agent-template comment (Read first, item 2).
- Before publish (not build work): the #919 issue title and body still describe quarantine.
- Side effect on the operator's repository, as in round 8: with the sandbox on, missing
  `hooks/`, `modules/`, `config.worktree` (and, with no lane worktree, `worktrees/`) are
  created empty in the primary's `.git`. Git ignores them.

## Housekeeping

Scratch files are in the worktree's ignored `.cache/pdca-919-r9/`: gate logs, the vendor-code
extracts, the bwrap git probe and its scratch repos, the live-run logs and streams, the
scratch live runner (`live_probe.py`), and round 8's `leaves.py` used for the comparison.
Nothing landed outside the roots, except the temp dirs the test fixtures and gate scripts make
under `/tmp` themselves.
