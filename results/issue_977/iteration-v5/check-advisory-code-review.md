# Advisory code review — issue 977 (confine-do-builder-to-staging-sandbox)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. Every line cited is on the patched target at `$PDCA_TARGET`. This review is advisory and does not gate.

## Findings

- NEEDS-HUMAN [human] — **T3 is red, but this diff did not cause it.** Both T3 failures are the same test. `test_render_then_slice` fails only because the inner driver suite it runs hits that test's failure (`gate-logs/T3-suite.log:83-89`, `:1460-1477`). The failing test is `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets`, with a mismatch on `PATH` for `family='claude'`.
  - On this host `leaves.sandbox_bin_dir()` now resolves to `/usr/local/lib/pdca-harness/sandbox-bin`, because #950's installer ran on 2026-12-03.
  - So `_with_sandbox_bin` (`template/src/pdca_harness/leaves.py:688-701`, applied at `:779`) puts that directory first on the claude leaf's `PATH`. The publisher's pre-spawn `git --version` probe is asked without it.
  - The patch touches neither the publisher nor `sandbox_path` (no hunk in `publish.py`, and none in `leaves.py:660-800`). This is the #950 × #932 interaction, and it shows only on a host where the trusted copy is installed.
  - Under the rubric's out-of-scope rule it needs a follow-up issue reference, not a fix here. The human should not read this T3 red as a regression from #977.

- NEEDS-HUMAN [human] — **`_make_git_deny_targets` writes into the operator's primary `.git` and never removes what it made.** The function is at `template/src/pdca_harness/leaves.py:3404-3425`, called at `:4284`.
  - For a lane worktree, the common dir is the primary checkout's `.git`. Each sandboxed Do creates `<primary>/.git/hooks/`, `modules/` and an empty `config.worktree` there if they are missing. A builder with no worktree also gets `<primary>/.git/worktrees/`.
  - None of these is removed afterwards, and nothing is undone when a later step in `_builder_launch` refuses. The refusal path at `:4442-4446` drops only the output directory.
  - The empty files and directories add no git setting, so in practice they are harmless. They do run against the "primary checkout is never mutated" wording (#94, `leaves.py:4424-4427`) and the rubric's "partial state on failure" class.
  - The brief asks for these paths to be denied "whether or not they exist". Creating them first is one way to do that; denying them by both spellings, as `_edit_denies` already does for missing paths (`:4001-4004`), is another. Choosing between the two is a design call. Docs 04 should name it either way.

- NEEDS-HUMAN [impl] — **A `config.worktree` larger than the 4 KiB read cap is never checked again after launch.** In `_git_redirects` (`template/src/pdca_harness/leaves.py:3826-3829`), a link file recorded at launch as `"?"` is skipped: `if now != was and was != "?"`.
  - `_git_hold_before_do` refuses a `"?"` `commondir` (`:3616`) and a `"?"` `gitdir` (`:3618`), but not a `"?"` `config.worktree`.
  - So if an existing entry's `config.worktree` is over `_LINK_READ_MAX` (`:3342`) or unreadable at launch, a builder that can write it can replace it with anything after launch, and it is neither put back nor refused. Builders that can write it include an argv-confined builder that was not walled off, and an unconfined builder.
  - Fix: treat `was == "?"` as "must still read `\"?\"`", or refuse a `"?"` `config.worktree` in `_git_hold_before_do` as is done for `gitdir`. Add a cell for it. This is unlikely in practice, but the check fails open there.

- **Minor, not tagged:** `_git_redirects` reads the primary's own `config.worktree` after the builder has stopped (`template/src/pdca_harness/leaves.py:3808`) and uses it as the inert reference (`:3810-3811`).
  - For a builder that could write `<common>/config.worktree` (the unconfined or opt-out path), writing the same bytes into the primary's file and into a lane's `config.worktree` passes as "inert".
  - Recording `primary_cw` in `_git_links` at launch would close this. Under the sandbox, `<common>/config.worktree` is already protected (`:3389-3391`), so this only weakens the post-hoc check on paths that are already declared unconfined.

- **Simplification, not tagged:** `_builder_fence` (`template/src/pdca_harness/leaves.py:4146-4148`) and the inline `fenced = [p for _label, p in named]` (`:4224-4225`) compute the same list. `_builder_launch` could call `_builder_fence`, or `_builder_fence` could be dropped.
  - Separately, `_instance_permission_rules` (`:3910-3939`) and `_instance_hooks` (`:3942-3965`) each re-read and re-parse the same two settings files.
  - Neither is a correctness issue.

## Checked and clean

- `worktree._git` (`template/src/pdca_harness/worktree.py:79-83`) is the only git call in that module, so `_NO_HOOKS` covers every lane git command the driver runs there.
- `_link_state` (`template/src/pdca_harness/leaves.py:3428-3449`) opens with `O_NOFOLLOW` and `O_NONBLOCK`, reads under the cap via `fstat` and one bounded `read`, and closes the descriptor on every path.
- `_put_back` (`template/src/pdca_harness/leaves.py:3720-3744`) replaces a file in one rename, removes its temp file on failure, and does not follow a link.
- `own_sandbox_on` and `_values_split` (`template/src/pdca_harness/families.py:385-453`) read the last `-s`/`--sandbox` value in its separate, `=`-attached and directly attached spellings, so `-sdanger-full-access` and `-s=danger-full-access` read as off.
- The config override parse (`template/src/pdca_harness/families.py:279-303`) normalises the `-c k=v`, `-ck=v`, `--config k=v` and `--config=k=v` forms.
- `[leaves.builder] sandbox` is read so that only the boolean `false` turns the sandbox off (`template/src/pdca_harness/config.py:689-697`).
- `pdca.toml.jinja` documents the `sandbox` key and the new family-profile keys.
- The doctor's `_builder_sandbox_expected` (`template/src/pdca_harness/doctor.py:266-279`) reads confinement the same way `leaves._claude_sandbox_on` does (`leaves.py:4090-4093`). Its rows are now Linux-only (`doctor.py:836-848`).
- The pre-launch probe reuses `doctor._nested_userns_probe` (`leaves.py:4362-4373`), as the brief asks, with no second probe.

<!-- pdca:leaf-complete -->
