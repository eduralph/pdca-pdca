# Advisory code review: issue 977 / confine-do-builder-to-staging-sandbox

Lens: correctness bugs the patch introduces, plus reuse and simplification. Line numbers are on the patched target tree (`$PDCA_TARGET`). I have not read build-notes.md.

## Findings

- NEEDS-HUMAN [impl] — **Carry-forward item 5 is fixed only for the sandboxed claude builder. A codex or generic builder still rolls back another lane's legitimate git change and refuses this Do.**
  - `template/src/pdca_harness/leaves.py:4244` passes `_shut_entries(git)` to `_git_links` only `if sandboxed`.
  - The non-cwd-discovery branch at `leaves.py:4256` calls `_git_links(d, git.common, gitfile)` with no `shut`. So the skip at `leaves.py:3816` never applies to those families.
  - Example: a codex builder confined with `--sandbox workspace-write` runs in its lane. Meanwhile another lane runs `git sparse-checkout set --no-cone` on its existing worktree, which rewrites `<common>/worktrees/<other>/config.worktree` to bytes that are not inert. The loop at `leaves.py:3822-3825` then runs `fix(f, was)`. It puts back the other lane's file and refuses copy-in for this Do. Codex cannot have made that change: its writable roots are its cwd and its output directory, not the primary checkout's `.git`.
  - The same path also restores the `gitdir`/`commondir` of an entry that another lane is removing mid-build, which leaves a stale admin entry behind.
  - The sign-off rationale states item 5 without restricting it to one family. The only cell for it, `test_another_lanes_change_to_its_existing_worktree_is_left_alone` (`template/tests/test_builder_sandbox.py:1314`), drives only the claude builder.
  - Suggested fix: decide per family whether the builder could have written the sibling's git dir. For example, apply `shut` to a codex builder that `own_sandbox_on` reports as confined and whose argv grants no directory under the common dir. Keep the put-back for generic and unconfined builders. Add a codex subtest to that cell.

- **Duplicated path-containment and argv-value logic** (P3 simplification; not a defect).
  - `families._covers` (`template/src/pdca_harness/families.py:314`) uses string-prefix matching on abspath/realpath. `leaves._inside`/`_plain` (`leaves.py:3236-3247`) use `Path.is_relative_to` on abspath/realpath. Both answer "covers, in either spelling", and argv grants and `_fenced` use them separately.
  - `leaves._option_values` (`leaves.py:5777`) re-parses `--opt V…` / `--opt=V`, which `families.argv_dirs` (`families.py:287`) already handles for `sandbox_widen_flags`.
  - One shared helper each would stop the two from drifting the way the `../` spelling bug did in v3. This can go in a follow-up issue.

- **The T3 failures do not come from this diff** (for information; no action on this patch).
  - Both legs of `gate-logs/T3-suite.log` fail on the same cell: `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets` (claude). The probe's and the leaf's `PATH` differ. The root suite's `test_render_then_slice` fails only because the rendered instance's driver suite contains that same cell (`T3-suite.log:1460-1483`).
  - The patch does not touch the publisher environment, `sandbox_path` or `_with_sandbox_bin` (`leaves.py:669-701`).
  - The divergence fits #950's trusted `bwrap` directory being prepended to a claude leaf's `PATH` now that the installer has run on this host (2026-12-03). The probe is not given that `PATH`. So this is pre-existing #950 publisher-path debt that this host has newly exposed.
  - I could not run the base tree here to confirm, so whoever triages T3 should confirm it on base `0eb5675`.

## Checked and found clean

- Fail-closed paths:
  - A seed failure, unreadable instance settings or lane git metadata that cannot be read refuses before launch. The output directory is dropped (`leaves.py:4124-4246` and the `try/except BaseException` around `_builder_launch`).
  - The post-build `_git_redirects` never raises, and an unfinished check counts as a refusal.
  - `_bring_in` still takes out anything the builder planted before honouring `refuse_with`.
- Capped reads: `_link_state` checks `fstat` size and reads at most `_LINK_READ_MAX+1` from one `O_NOFOLLOW|O_NONBLOCK` descriptor, so a FIFO or link reads as `"?"`.
- `_drop_output_dir(only_if_empty=True)` removes only the seeded `.claude/`, and only when nothing else is there.
- `worktree._git` now sends every lane git call through `_NO_HOOKS` (`worktree.py:70-83`); `worktree.py` has no other git call outside `_git`.
- `config.builder_sandbox` is a strict boolean that fails toward ON. It is present in `template/pdca.toml.jinja` and docs 09, as the template-in-step convention requires.
- Codex's `-s` / `--sandbox` value is parsed in its separate, `=`-attached and directly attached forms, and only the last one counts (`families.own_sandbox_on`). The `../` bundle-root spelling is normalised (`_plain`).

<!-- pdca:leaf-complete -->
