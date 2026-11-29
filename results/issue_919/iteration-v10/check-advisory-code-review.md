# Advisory code review — issue 919 (round 10)

Scope: the round-9 changes (link-free walk of git redirects, strict `commondir` rule, builder
agent comment, stricter live-cell `refused()`), plus a pass over the Do flow they plug into.
All gates in `check-gates.json` pass. C4 is red without the fix and green with it, and T3 ran
3034 tests, all OK. Nothing below blocks. Two small items and one fitness note.

## Findings

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/leaves.py:3625-3626` together with `:3851-3852`: when the builder both plants a Check/sign-off file **and** changes `rubric-snapshot.md`, `_bring_in` raises on the hold (step 1) before it reads `refuse_with`. The rubric text collected in `rubric_moved` (`leaves.py:3782`, passed at `:3848`) is then never printed, because the `except DoRefused: raise` branch skips the `late` print that only the generic branch does (`:3863-3864`). Usually that just drops a note. When `_put_back` failed, though, it drops the only instruction to move the changed snapshot out, and the next Do would hand the reviewer the builder's rubric. Fix: add `rubric_moved` (and the git-stuck text) to the hold line, or print `late` before re-raising `DoRefused`.

- NEEDS-HUMAN [human] — `template/src/pdca_harness/leaves.py:2950-2963` / `:2985-2988` / `:2909-2911`: `_walk` checks every path component from `/` down for a symlink, including the absolute path inside each `worktrees/<entry>/gitdir` and its `.git` file. Current git writes real paths there (checked on git 2.53: `gitdir` and `.git` hold the resolved path even when the worktree was added through a symlinked directory), so the shipped lanes are fine. But a worktree a human made with an older git, or by hand, through a symlinked parent (a symlinked home, `/var` → `/private/var` on macOS) makes **every** Do on that repository refuse before launch. The refusal at `:2910` then says "Remove them" and names an ancestor such as `/home`, which is the wrong advice. This is the strict rule the round-9 sign-off asked for ("links there are not supported"), so it is a fitness call, not a bug. Decide whether to accept it. If not, compare only the components below the common dir / worktree root, or at least change the message so it does not tell the operator to delete a system directory.

- `template/src/pdca_harness/driver.py:483`: `state.later_beat_evidence(d)` raises `OSError` on an unlistable bundle, where the `d.glob` calls just above return nothing. An iterate on such a bundle now fails inside `_archive_iteration`, not at the next step. That is fail-closed and probably fine; noted only because it changes how this path fails.

## Checked, no finding

- `_put_back` (`leaves.py:2924-2947`): the and/or precedence at `:2933` is correct for file, link, directory and absent cases; a file goes in by one `os.replace`; the temp file is cleaned up on failure.
- `_git_redirects` (`leaves.py:3001-3066`): recorded files are pinned to their launch bytes; new entries get exactly `b"../..\n"` (matches what `git worktree add` writes; checked on git 2.53); a non-directory entry that is new is removed; links are collected before anything is put back, so a fix cannot hide them.
- `_copy_in` / `_undo_copy_in` (`leaves.py:3490-3544`, `:3440-3458`): temp files are removed before the directories, `patch.diff` is undone first, and the mode comes from `os.open(..., mode)` under the umask, as asked in round 5.
- `template/.claude/agents/builder.md.jinja:16-20`: the comment now names the output directory under `<instance>.pdca-do/`, and `RolePromptsSendTheOutputsToTheOutputDirectory.test_the_builder_agent_definition` (`tests/test_evidence_provenance.py:1943-1950`) pins it.
- Live cell `refused()` (`tests/test_evidence_provenance.py:2173-2190`): sandbox-only steps (interpreter, git config, hooks) now need a write-failure line that names the target path; a sandbox that did not start never counts as a refusal. `hook` is resolved (`_git_dir`, `:168-172`). If the fixture path ever runs through a symlink, a correct refusal could fail to match. That would be a false fail, never a false pass, so it is acceptable for an advisory cell.
- Reuse: `_put_back` serves both the git redirects and the rubric snapshot; `_link_state` / `_walk` are shared between the before-launch and after-exit checks. I saw no duplicate helper that an existing one already covers.

<!-- pdca:leaf-complete -->
