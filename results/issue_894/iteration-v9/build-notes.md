# Build notes — issue 894 (stack-refresh-strict-line-level-work-guard), iteration 9

Target: `eduralph/pdca-harness @ main`, built on child-1's folded base
`8268424` (`results/issue_894/stack-base-tip`; `publish.json` `host_ci_base`). Line numbers are
`base:NNNN` on `8268424` and `new:NNNN` on `8268424` + this `patch.diff`.

This round starts from iteration 8 (`iteration-v8/patch.diff`, applied unchanged to `8268424`)
and fixes only the two findings the sign-off carried forward. Everything else in iteration 8
stands (§3).

## 0. Read first: which base, and why the harness's gates will not rebuild this tree

**What I found.** The Do worktree was handed to me at `3abc3af`, not at `8268424`. `3abc3af` is
the current tip of `origin/pdca-integration/main-r779a4b382b38`, and since Plan that line has
moved on. It now holds **this bundle's iteration 8** (fold `3db1eca` merges `64e9c75`; `git
diff 8268424 64e9c75` is byte for byte `iteration-v8/patch.diff`), then #921 (`ef54eff`) and
#922 (`3abc3af`). `signoff --iterate-do` left `stack-base` / `stack-base-tip` as they were.
Only the flow's wave driver rewrites them (pdca-pdca `src/pdca_harness/flow.py:788`). So the
driver reads two different bases:

- Do's worktree and the gate's rebuild reset to `origin/<stack-base>` as it is **now**
  (pdca-pdca `src/pdca_harness/worktree.py:94-99`, `:260`, `:280`): `3abc3af`.
- Publish cuts the PR branch from the recorded tip, `8268424`, applies `patch.diff`, and
  force-pushes PR #966 (pdca-pdca `src/pdca_harness/publish.py:261-265`, `:298-319`).

**What I chose.** `patch.diff` is a full patch against `8268424`. That base is the one the brief
names ("on the folded base … `8268424`", "Do cites path:line on the folded base"), the recorded
`stack-base-tip`, and the base publish applies to. I checked it with a scratch index: it
**applies on `8268424`** and **does not apply on `3abc3af`** (`docs/07-crosscutting.md:989`,
`integrate.py:635` already carry iteration 8's text there).

**What that means at Check.** The gate rebuild fails closed: "patch.diff did not apply onto
'origin/pdca-integration/main-r779a4b382b38'" (pdca-pdca `src/pdca_harness/gates.py:377-384`).
No gate runs. **That is the stale line, not a defect in this patch.** Auto-iterate cannot loop
on it: `auto-iterate.json` is at 3 and `max_auto_iters = 3`. In its place, I ran the project's
own gate scripts on `8268424` + `patch.diff` (§4): C4 PASS, T3 OK (52 + 3007 tests), T2 clean.

**Ways to get the harness's own gate evidence (human's call):**

1. Re-gate after the line is cut again. That is due anyway, because #893 is being rebuilt.
   Its sixth attempt, built on `cce6652`, was archived to `results/issue_893/iteration-v6/` at
   03:00 while I worked, and #893 is being run again. I checked: with `git apply --3way`, this
   `patch.diff` applies cleanly on `cce6652` + `results/issue_893/iteration-v6/patch.diff`
   (rc 0, no unmerged paths). So moving 894 onto 893's next fold should be mechanical.
   `origin/main` has since moved to `10f2ae2`, a descendant of `cce6652`.
2. To gate on the current line now: the iteration 8 → 9 change on its own (`git diff 64e9c75`
   over this patch's four paths, +167 / −28) applies on `3abc3af` (checked). Publish still needs
   the full patch, which is this `patch.diff`.

Act candidate (harness, not this bundle): an iterate-do of a wave > 0 bundle whose previous
attempt is already folded onto its line builds and gates on the line's current tip, which
holds that attempt, while publish applies to the recorded tip. I did not use the `NEEDS-HUMAN
external dependency` marker for this. It is not an external dependency, and the gate row
itself will say what failed.

## 1. The carry-forward, item 1: the refresh's merge raises on a non-UTF-8 name (#966 review)

**Root cause.** Two strict text reads in `_merge`, which the refresh calls (base:1856):

- `_git` (base:207-210) runs every git step with `text=True`, so it decodes output it then
  throws away. `git merge` prints file names: in its summary of the files it changed (raw bytes
  when `core.quotePath` is off; this is Codex's repro), in "Auto-merging <name>", and in
  "CONFLICT … in <name>". Git prints those last two with the raw bytes **under its default
  settings too**: leg (vii-e) raises there with `core.quotePath` at its default.
- `_merge`'s list of conflicting paths (base:2187-2189, `git diff --name-only`, text) holds the
  raw bytes when `core.quotePath` is off.

**Fix.**

- `_git` (new:207-211) drops the output unread and never decodes it. It returned only the exit
  code anyway.
- `_merge` (new:2353-2374) reads the conflict list with `-z` as bytes (new:2369-2372) and
  decodes each name with `"replace"` for messages. `-z` is the repo's own rule for changed paths
  ("parse changed paths without Git's filename quoting (`-z`)", AGENTS.md:91).

**Each half is needed.** I put the conflict read back to text with only the `_git` half in
place. Then (vii-c) and (vii-e) pass, and (vii-d) still raises `UnicodeDecodeError` in
`_merge`'s `subprocess.run` (new:2369). I restored it afterwards, and the tree is identical to
`patch.diff` (`cmp`).

**Effect on the other callers** (`_take_in_base`, `_merge_published`, `_trial`, `_merge_over`,
resets, checkouts, pushes): they lose a crash and nothing else. No message changes for an ASCII
name. The two (viii) tests still pin `_take_in_base`'s and `_keep_merge`'s refusals byte for
byte. One visible difference: a conflicting name git used to C-quote (non-ASCII, `"`, `\`, a
control character) is now printed as itself. A UTF-8 name such as `café.txt` now also gets its
bundle named in the refresh's conflict warning: `_last_changed` hands it to `rev-list --
:(literal)<name>`, and the quoted form never matched.

**Left alone, per the brief's scope (viii, Decoding):** `_out` / `_changed` / `_undone_paths`
(strict). A refreshed line holding such a name can still stop the next bundle merge in
`_keep_merge`; this is documented. Also left alone: `_merge_over`'s `ls-files -u -z` read
(new:2395). It runs in trial merges only, never in the refresh.

**Known gap, documented in the docs limits:** in a refresh conflict on a non-UTF-8 name, the
warning names the file with U+FFFD and no bundle, because the replaced name does not round-trip
to git. The warning still gives the right step. I rejected `surrogateescape` decoding (which
would round-trip): `_merge`'s names also flow into `_Conflict.paths` (new:1626-1629, which
the carry names, #694), `_take_in_base`'s error (new:1814) and `_trial`'s result (new:2759).
A lone surrogate raises in any strict UTF-8 encode downstream (a print to a UTF-8 stream, a
`write_text(encoding="utf-8")`).

## 2. The carry-forward, item 2: a folded mode change is lost silently (#975 review)

**Root cause.** `_lost_work` counted line texts only. A commit that only changes a file's mode
adds and removes no text. A base edit of the same file keeps it off its cut-point content. So
a base that merged W, took the executable bit off and edited the file kept the refresh with
nothing said. That is Codex's repro, and leg (xvi-a) without the fix.

**Fix** (`_lost_work`, new:2243-2265; docstring new:2189-2190 and new:2196-2197): the mode a folded commit gave
a file is that commit's work. A commit gives a mode when it creates the file, or when the
file's mode differs from every parent's. Under the "every parent" rule a merge claims neither
side's mode, so an "Update branch" merge never claims the base's chmod. That work is lost when
the line as found still has the mode and the merge result does not (another mode, or no file).
A lost mode adds a `"mode"` entry for the path, named by the commits that lost it, as lines
are. Its sentence is `_LOST["mode"]` (new:1898): "the file mode a bundle gave {paths} would be
lost or changed". A path can carry a line clause and a mode clause. The cut-point check still
comes first, so a base that reverts only the mode gets the "would go back to how … before the
line changed it" wording. Symlink and submodule type changes are modes in git, so they are
covered.

**Why not a pseudo-line for the mode in `_line_texts`** (rejected, about the same size, ~4
lines): a uniform "mode text" would also count as *removed* when a bundle **deletes** a file.
A base that later adds a file of that name back, with none of its old lines, would then be
refused with the mode sentence ("the file mode a bundle gave gone.txt would be lost or
changed"), which is the wrong sentence. Fixing that needs a special case on the commit's
side, or a new "back" wording for whole files that changes (ix-b)'s asserted text. The rule I
chose has no "removed" direction for modes. A mode change from m to m' is already covered by
the m' check (m coming back means m' is gone), and a deleted file stays judged by its lines
and the cut-point check, as in iteration 8.

**Refusals this adds, by policy (refuse more often):** the base changing the mode of a file a
bundle created, or of a file whose mode a bundle changed. Both are drops "even on purpose",
like (iv). The base changing the mode of a file a bundle only edited is the base's own change
and is kept (leg xvi-c). The docs say both (new docs:1000-1008).

## 3. Kept from iteration 8, unchanged (summary; full reasoning in `iteration-v8/build-notes.md`)

- `_refresh_line` (base:1840-1898) calls `_lost_work` in place of `_undone_paths`
  (base:1867-1874 → new:1868-1877). The base-only refusal (base:1879-1885) is gone, because it
  can no longer be reached. `_lost_step` (new:1901-1920) keeps child-1's warning shape and the
  three ways out. A failed read keeps `_step_failed` (base:1901-1905), and
  `IntegrationTreeError` / `_LineBroken` still stop the fold.
- Folded work is `_own_commits(before, since, base) − chain` (new:2212-2213), reusing
  `_own_commits` (base:2019-2037) with `since` and the stop set as at base:2094-2095 and
  base:2102-2103. Naming goes through `_bundle_commits` (new:2144-2167), moved out of `_owned`
  (base:2120-2137) unchanged except that its `unread` branch (base:2128-2129) is gone. The
  `unread` parameter of `_undone_paths` / `_owned` is gone too (only the removed refusal used
  it).
- `_raw`, `_tree_diff`, `_line_texts` (new:2273-2326) are the byte readers.
- child-1's module (`template/tests/test_flow_continued_line_refresh.py`). As the brief asks,
  each changed test is listed here; all are unchanged since iteration 8:
  1. `test_a_base_that_would_remove_work_drops_the_refresh_and_keeps_the_work` (:351):
     asserts the new step wording.
  2. `test_a_file_the_base_added_then_deleted_is_said_to_come_from_the_base` (:372) is renamed
     `…_does_not_cost_the_next_refresh` (new:373): the refresh is now kept with no warning.
  3. `test_a_path_whose_bundle_the_host_cannot_name_keeps_the_revert_steps` (:402): asserts
     `g.txt (folded work)` and the new steps.
  4. `test_a_failed_check_for_removed_work_puts_the_line_back` (:619): not on the brief's list.
     It patched `_undone_paths`, which the refresh no longer calls, so it now fails `_cut_point`
     for the line tip instead. That read happens in both the old and the new code.
  5. The module docstring (:13-14).

## 4. Tests and red → green (the project's own scripts)

New legs in `template/tests/test_flow_continued_line_refresh_guard.py` (26 tests; iteration 8
had 20). All drive `flow._drive_and_act` on `StackFoldGit` through child-1's helpers, as
before:

- (vii-c) `core.quotePath=false` in the fold's checkout; main adds `caf\xe9.txt` as raw bytes →
  kept, no raise. Codex's #966 repro.
- (vii-d) W and main change the same line of `caf\xe9.txt`, with `core.quotePath=false` → one
  conflict warning naming `caf�.txt`; the line as found is kept; carried W and X.
- (vii-e) git defaults; W and main change different lines of `n\xff.txt` (auto-merge) → kept,
  merged content `w1 n2 n3 n4 m5`.
- (xvi-a) W makes `run.sh` executable (a mode-only commit); main merges W, takes the bit off
  and adds a line → dropped, naming `run.sh (issue_W)` with the mode sentence; the tip keeps
  `100755`. Codex's #975 repro.
- (xvi-b) W creates `new.sh` as executable; main merges W, takes the bit off and adds a line →
  dropped; the tip keeps `100755`.
- (xvi-c) W edits `run.sh`; main makes it executable → kept (no over-refusal; green both ways).

Before writing the fix, I ran the six new legs against iteration 8's tree. Results: (vii-c),
(vii-d) and (vii-e) raise `UnicodeDecodeError` at `_git` ← `_merge` ← `_refresh_line`.
(xvi-a) and (xvi-b) fail `0 != 1` (refresh kept). (xvi-c) passes.

**C4**: `PDCA_BUNDLE=results/issue_894 PDCA_WORKTREE=<wt> engine/scripts/run-verify.sh`, from
the instance root, on `8268424` + `patch.diff`:

- Green leg: child-1's module `Ran 34 … OK`; guard `Ran 26 … OK`.
- Red leg (production hunks reverted by the script, both test files kept): child-1's module
  `failures=3` (items 1-3 above). Guard `failures=15, errors=5`, every one an assertion or the
  decode error, with no `_FailedTest`:
  - Failures: (i)×2, (ii), (ii-b), (iii), (iv), (vi), (ix-b), (x), (xi), (xiii), (xiv), (xv),
    (xvi-a), (xvi-b).
  - Errors: (vii-a) and (vii-b) at `_out` ← `_changed` ← `_undone_paths` ← `_refresh_line`
    (base:1987, :2014, :2098, :1869), Defect (c). (vii-c), (vii-d) and (vii-e) at `_git` ←
    `_merge` ← `_refresh_line` (base:209, :2184, :1856).
  - Green both ways, by design: (v), (viii)×2, (ix), (xii), (xvi-c).
- `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`.

**T3** (`engine/scripts/run-suite.sh`): root suite `Ran 52 tests … OK`; driver suite
`Ran 3007 tests … OK (skipped=2)`. The driver suite covers every suite that spies on or
patches `integrate._git` (`test_integrate_bundle_base`, `test_flow_slice`,
`test_integrate_carried_rewrite_late`, `test_integrate_stack_bases`, …).

**T2** (`engine/scripts/run-docs-check.sh`, re-run after the last edit): `lint_docs: OK`,
`render_site: wrote 70 page(s)`, `render_site: link audit OK`, `PDCA-EVIDENCE: docs lint
clean, site render + link audit clean`.

**Commit hooks.** The target's only hook is the secret guard: gitleaks plus a machine-local-file
filter (`.git/hooks/pre-commit` → `secret-guard-run`). `gitleaks stdin` with the guard's own
config over `patch.diff`: "no leaks found". No path matches the machine-local filter. No Python
formatter or linter is configured in the target. New lines stay within the file's 100-column
maximum, and `git diff --check` is clean. Publish adds the DCO sign-off (`commit -s`).

## 5. Refute your own test

- **(a) Genuine red?** Yes. The C4 script reverted the production hunks itself (`git apply -R
  --exclude=…tests/*`): 20 of the 26 guard tests and 3 of child-1's changed tests fail, each
  for the predicted reason (§4). Separately, against iteration 8's code, the five new
  carry-forward legs that bind the fix go red: three raise, two are kept with no warning. With
  only the `_git` half of fix 1, (vii-d) still raises (§1). So each production change is bound
  by at least one test that fails without it.
- **(b) Production path?** Yes. Every leg except (viii) runs `flow._drive_and_act` → the carry
  → `integrate.fold` → `_refresh_line` → `_merge` / `_lost_work` on real git: a bare origin, the
  primary checkout, and the fold's own integration worktree. The stubs are child-1's own
  (`template/tests/test_flow_continued_line_refresh.py:196-225`):
  - `gh`, through a stub in front of `subprocess.run` that runs every other command for real;
  - `flow._drive_wave`, the build and sign-off leaves;
  - `flow._publish_bundle`, which still cuts and pushes the PR branch on real git;
  - `publish.draft_texts`.

  `integrate.fold` is only wrapped, and the real fold runs. (viii) calls `integrate.fold`
  directly on real git.
- **(c) Fixture includes the fault?** Yes. (vii-c/d) set `core.quotePath false` in the fold's
  checkout config, the config the integration worktree shares. File names go to git as raw
  bytes (`hash-object` / `update-index`; iteration 8's `_on_main_raw`). (xvi-a/b) commit the
  real mode changes with `git update-index --chmod=±x` on W's branch and on main. The test reads
  the result back from origin's tree (`ls-tree` → `100755`). (vii-e) runs on git's default
  settings, so the auto-merge message really carries the raw name.

## 6. Rejected alternatives (with cost)

- **Fix only the refresh's own merge call** (a byte-safe runner inside `_refresh_line`).
  Same size, about 3 lines. It leaves `_take_in_base` / `_merge_published` / `_trial` raising on
  the same output, and the sign-off asked to "make _merge byte-safe". `_git` returns only an
  exit code, so not decoding is the whole change (1 line plus the docstring).
- **Keep the textual conflict read and add `errors="replace"`** (1 line). It removes the crash
  and keeps C-quoted names under default settings, which never round-trip to `_last_changed`.
  The repo's rubric asks for `-z`. Mine is 3 lines.
- **Mode as a pseudo-line in `_line_texts`**: see §2 (wrong sentence for a deleted file that
  comes back).
- **Name a non-UTF-8 conflicting file's bundle by `surrogateescape`**: see §1 (lone surrogates
  downstream).

## 7. Remaining limits / follow-ups (not built here)

- `_out` / `_changed` stay strict: a non-UTF-8 name a kept refresh puts on the line can still
  stop the next bundle-branch merge (`_keep_merge`). This is the brief's documented limit;
  fixing it is a change to every `_out` caller.
- `_merge_over`'s `ls-files -u -z` text read (new:2395): a trial merge (#694) on a non-UTF-8
  conflicting name can still raise. Not reachable from the refresh; same class as the line
  above.
- Iteration 8's sign-off follow-up stands (`iteration-v8/SUMMARY.md:123`): a path with a
  newline (`break\nname.txt`) splits the refusal across two output lines.
- Sign-off reminder from the brief (Supersedes 1): the re-plan comment on #894. Iteration 8's
  reviewer saw it posted (`issuecomment-6963894637`).

## 8. Environment notes and my slips

- `/home/eddie/development/pdca-harness/pdca-harness.pdca-wt` was moved to a detached
  `8268424` (it was at `3abc3af`), and iteration 8's patch was applied, then this round's edits.
  The worktree index has an intent-to-add entry for the new test file (`git add -N`), so that
  `git diff` writes it into `patch.diff`.
- My slips: I wrote three scratch files in the worktree root (`.git-suite-run.log`,
  `.git-c4-run.log`, and the scratch index `.git-tmp-index`). They are untracked, not in
  `patch.diff`, and the gate's `git clean -ffdxq` reclaims them. One stderr redirect created
  `/tmp/null-<pid>`, outside the harness roots. All are left for the harness; I deleted none.
  (The project's T2 script renders the site into its own `mktemp` directory under `/tmp`;
  that is the script's doing, not mine.) For the 3-way check in §0 I reused the scratch
  index `.git-tmp-index` (`GIT_INDEX_FILE`); the worktree's real index was not touched.
- No external dependency beyond git, gitleaks (already installed) and the instance venv.
