# Build notes: issue 929, publisher-commands-hold-no-operator-secret

Base `0c5b5d8`. Line numbers are on the patched tree. Paths are under
`template/src/pdca_harness/` unless they say otherwise.

## What the change does

A claude publisher now runs under a Claude Code settings file that the driver writes for the
session, reads back, and hands over with `--settings`. If any of that fails, or something could
undo the policy, the leaf is not started. The CLI's own process keeps its environment.

| Part of the criterion | Where |
|---|---|
| (a) sandbox on, fail-closed, flags | `publisher_confine.py:600`, `:899`, `:957` |
| (b), (c) names withheld, keep-list | `publisher_confine.py:587-594`, `:899`; names that are no identifier: `:660`, `leaves.py:8322` ff. |
| (d) credential files, own `projects` folder | `leaf_confine.py:641`, `:650` (`own_cwd`), `:840`, `:965` (`project`) |
| (f) refusals | `publisher_confine.py:734` (argv, environment, tracked settings), `:754` (platform), `:876` (a deny that covers what the leaf reads), `:763` (the line); `leaves.py:8364`, `:8401` |
| (g) opt-out | `config.py:300`, `:779` |
| (h) write denies | `publisher_confine.py:774` |
| (i) unconfined families named | `publisher_confine.py:646` |
| (j) doctor | `doctor.py:499`, `:507` |
| Tracked settings allow-list | `publisher_confine.py:613`, `:696` |

`leaves.py` only gets the call (`:8309`), as the brief's ordering note asks. Moved out of it into
`leaf_confine.py`, because the publisher needs them and `publisher_confine` may not import
`leaves`: `_UNHOOKED_ENV`, `_BUILDER_PERMISSION_MODES`, `_MCP_TOOL`, `_option_values`,
`_edit_rules`, the screen shared with the builder (`_seed_undoing_argv`, `:1345`) and the
settings-file reader (`_settings_object`, `:763`). All are still importable from `leaves`.

## Decisions to look at at sign-off

These go beyond the brief's text, or read it one way where another was possible.

1. **`env` of the tracked settings.** A name there is withheld even if it is on the keep-list
   (the brief's formula, taken literally). A name the driver itself reads to find credential
   files or to check the policy (`HOME`, `CLAUDE_CONFIG_DIR`, `KUBECONFIG`, `NODE_OPTIONS`, …) or
   one that is no identifier refuses the leaf. The brief does not list this. Reason: Claude Code
   applies that `env` after the driver has looked, so the policy could name the wrong files.
2. **Denies in `.claude/settings.local.json`.** The brief says "their denies are carried over"
   of this file and of `~/.claude/settings.json`. `_carry_operator_denies` read only the second,
   so I gave it an optional `project`. Only what denies *reading* is carried, as for the user
   file. A `Bash(...)` or `Edit(...)` deny in either file no longer reaches this leaf. If the
   local file can't be read, one line says so and the leaf still starts, as for the user file.
3. **Links in the instance root or bundle root** that lead to one of the two texts, or above one,
   are not denied for writing, because Claude Code applies a rule where the link leads. What they
   lead to is denied under its own name.
4. **A name that differs from a text only by case** (`Commit-Msg.txt`) refuses the leaf: rules
   match case aside, so no deny can take one and leave the other.

## What the brief did not foresee

- `template/tests/test_publish_slice.py`, `PublisherGuard`: a claude publisher with an empty
  `argv` and no bundle on disk, which is now refused. I changed the fixture (real argv, bundle
  made, host check patched). The assertions are unchanged, and the cells also pass on the base.
- `docs/publishing/tools/test_docs_permission_mode.py` reads `_BUILDER_PERMISSION_MODES` out of
  the source by path, and `docs/04-do.md` tells an operator where to edit it. Both now name
  `leaf_confine.py`. Only the docs-check CI job runs that test.

## Ruled out

- **A copy of the builder's argv screen in `publisher_confine`.** About 45 lines twice, and the
  two could drift apart on what counts as undoing a policy. Moved instead.
- **Taking names out of the process, or a temporary cwd.** Ruled out in the brief.
- **Denying the bundle root whole and granting this bundle back.** A deny wins over any allow, so
  the denies go by name.

## Refuting my own test

- **(a) Red without the fix? Yes.** The project's C4 script, with the production hunks reverted:
  57 cells ran, 106 assertion failures counting subtests, no import error. Three cells pass on
  the base by design: the CLI keeps every key (e), the old-git refusal comes first, a stub
  publisher spawns nothing. To see whether each part is pinned, I also broke the production code
  in 44 single places (one deny, one check, one flag at a time): all 44 made the suite fail.
- **(b) Production path? Yes.** Every spawn cell goes through `leaves.run_publish` on a config
  loaded from a real `pdca.toml` and starts a real process. One cell goes through
  `publish.publish`. Patched: the host check, the home the password database gives, and in the
  fault cells the one step that has to fail. The doctor cells call `doctor.run` with its host
  probes patched.
- **(c) Fault in the fixture? Yes.** The secrets are exported in the parent and arrive in the
  CLI's process, so the cells show them withheld, not absent. The recorder is Python because `sh`
  drops names that are no identifier by itself and would hide a miss. `.venv`, `src`, `.git`,
  another bundle and `patch.diff` are on disk.

**What this does not show:** that Claude Code enforces the policy. The test proves only what is
written and handed over.

## Results

All runs were inside my sandbox, which blocks `AF_UNIX` sockets and hides the host's own `bwrap`
copy. **I could not get a fully green run here.** What failed also fails on the untouched base:

| Run (project scripts, final patch) | Result |
|---|---|
| `run-verify.sh` on `patch.diff` | **FAIL here**: the green leg has 1 error in 187 cells, `test_publisher_gh_finds_no_login_in_the_os_keyring_either` (socket not permitted, before any leaf is spawned). The script then stops, so its red leg did not run |
| The same script on the patch without `test_leaf_workspace_admission.py` | PASS: green 67 + 57 cells, red with 106 failures |
| Driver suite, in a clean clone with the patch | 4839 cells, 1 failure, 1 error: the socket cell and `test_real_installed_copy_nests` (the hidden `bwrap`) |
| Root suite, same clone | 62 cells, 1 failure: `test_render_then_slice`, which runs the driver suite in a rendered instance. In there, the same two and `test_no_pdca_toml_is_clean_error_not_traceback`, because temporary directories land inside the instance when `/tmp` can't be written |
| `run-docs-check.sh`, `test_docs_permission_mode.py` | pass |

**So Check has to show the socket cell green.** I changed that class's fixture (its script is now
named `claude`), and this cell is the only one there I have not seen run with it.

Formatter and hooks: the target configures no formatter. `gitleaks` (the commit hook's scan) finds
nothing in the changed files. I did not run `pre-commit` itself.

## Not checked

- **More than 400 sibling bundles against the real CLI.** Plan showed 400. Building the policy
  for 5,000 takes 0.36 s, but it is then 816 KiB, and as far as I know every denied path goes
  to the sandbox wrapper of every command. Whether that hits an operating-system limit is unknown. If it does,
  commands should fail, not run unconfined. This instance has 232 entries in `results/`.
- **The name of a `projects` folder for a cwd longer than 200 characters.** I believe the CLI cuts
  and hashes it, but did not confirm that. Such a folder stays denied, so the leaf could not read
  its own saved outputs there.
- macOS and native Windows. The Windows refusal is tested with the platform name patched.

## For the human at sign-off (from the brief)

1. One real headless publish on this instance: both texts are written.
2. One interactive session with a tool output large enough to be saved to a file: the leaf can
   read that file, and `/handoff` passes.
3. In that session `gh pr ready` is still blocked by the guard hook.
4. File the follow-up issue for codex, gemini and generic publishers before the PR closes #929.
   The two ADRs and docs 03 now speak of a follow-up without a number.

## Left behind

Untracked working files in the worktree, none of them in the patch: `.mut929/`, `.mutate929.py`,
`.probe929.py`, `.run929.sh`, `.docs929*.py` and `.*929*.log`. An earlier part of this session also
left edit scripts and a copy of the base in `$TMPDIR`, outside the harness's roots.
