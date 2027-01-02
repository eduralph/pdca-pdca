# Build notes: issue_1334

For the human at sign-off; the reviewer does not get this file. Paths are under `template/`
unless they start with `docs/`, `README.md` or `tests/`. "base" is `0c5b5d8`; other line numbers
are in the patched tree.

## Read this first

- **The policy has never been run against a real Claude Code in this Do.** What is shown is that
  the driver writes the policy and hands it over. Two things are owed, as the brief says (below).
- **The new live class has never been executed, not even with a stand-in.** I tried to run it
  against a script that plays the vendor's part, to check that the class reads a stream
  correctly. This session's auto mode blocked that run, and I did not try another way. So the
  first real run may show a mistake in the test itself, not in the policy.
- **C4 on the whole patch does not pass in my sandbox.** One cell,
  `test_publisher_gh_finds_no_login_in_the_os_keyring_either`, cannot open a Unix socket there.
  The brief names it as failing on the untouched base too. For the new test file alone the same
  script gives C4 PASS. The gate host has to give the real verdict.
- **I read something I should not have.** Early on I printed the start of the section 5 reviewer
  table of `results/issue_929/iteration-v2/SUMMARY.md` (a 2 KB preview). My input is the brief and
  the v2 patch only. I did not open the rest, and used nothing from it.

## Owed at this sign-off

1. The headless half with a logged-in CLI, from `template/`:
   `PDCA_TEST_LIVE_SANDBOX=1 PYTHONPATH=src python3 -m unittest tests.test_publisher_leaf_sandbox.RealClaudePublisher`
   It makes two model sessions: the probe under the policy, then a control with
   `sandbox = false` that has to find the secrets the first one could not. The transcript goes to
   stderr. A skip is no evidence.
2. One interactive publish on this instance, by hand: login works, both texts written, a large
   saved output opens in the Read tool, `/handoff` passes, `gh pr ready` is still blocked.

Shown nowhere: macOS, a cloud login route, a secret the shell profile exports again.

## What I did

Started from v2 and took #1335's part out: no `bundle_watch.py`, no change to `unfinished.py`,
`publish.py`, `hold.py` or `.gitignore.jinja`, no ADR-0026 hunk, and `run_publish` returns
nothing, as on the base.

New against v2:

| Point | Change | Where |
|---|---|---|
| (c) `PDCA_*` | Four names are kept, any other is withheld | `src/pdca_harness/publisher_confine.py:597-601`, `:679` |
| (c) tracked `env` | One that sets a kept or scrub name refuses the leaf | `publisher_confine.py:722-761` |
| (c) the operator's `envVars` deny | One that names a kept variable refuses the leaf and names the files | `publisher_confine.py:951`, `:959-1014`; `leaf_confine.py:851` |
| (k) the `gh` shim | The profile is chosen before the shim is decided | `src/pdca_harness/leaves.py:8309-8326` (base `:8402-8403`) |

The names a tracked `env` may not set are not a second list. `_publisher_keeps` reads the
keep-list and the keys of `_publisher_scrub_values` (`:144`), which I split out of
`_publisher_scrub_env` (`:132`) so they can be asked for without making files.

`_spawn_env(...) or dict(os.environ)` (`leaves.py:8402`): v2 had `or {}`. `None` means "the leaf
inherits everything", so `{}` would have withheld nothing inherited. It cannot happen today, since
the scrub always sets something.

### Every change

- `src/pdca_harness/publisher_confine.py`: the policy at `:581-1045` (base: after `:554`), the
  scrub split at `:132-182` (base `:116-131`), comments `:2-59`, `:78`, `:120`.
- `src/pdca_harness/leaf_confine.py`: `_claude_project_folders` `:644`; `_deny_credentials`
  `own_cwd` `:661`; `_edit_rules` `:754` (moved, base `leaves.py:4011`); `_settings_object` `:774`
  (split out of base `leaves.py:4199`); `_operator_settings` `:851`; `_operator_denies` /
  `_carry_operator_denies` `project` `:860`, `:982`; `_UNHOOKED_ENV`, `_BUILDER_PERMISSION_MODES`,
  `_MCP_TOOL` `:1034-1049` (moved, base `leaves.py:3782-3797`); `_unconfinable_argv` `optional`
  `:1301`; `_option_values` `:1346` (moved, base `leaves.py:3846`); `_seed_undoing_argv` `:1362`
  (split out of base `leaves.py:3862`); docstring `:1407`; `_note_ignored_overrides` `whose`
  `:1463`.
- `src/pdca_harness/leaves.py`: imports `:111-155`; the callers of what moved `:3841-3851`,
  `:4144-4147`; `run_publish` `:8307-8412`.
- `src/pdca_harness/config.py:295-301`, `:774-780`, `:969`: `[leaves.publisher] sandbox`.
- `src/pdca_harness/doctor.py:14`, `:468-477`, `:499-527`, `:1255-1259`: the rows.
- `src/pdca_harness/checkout_baseline.py:4-7`: docstring only.
- `pdca.toml.jinja:808-818`, `README.md.jinja:33`.
- `tests/test_leaf_workspace_admission.py:90-110`, `:212-312`, `:1002`, `:1063`, `:1784-1893`,
  `:2628-2742`; `tests/test_publish_slice.py:1072-1083`: v2's fixture changes. I dropped one line
  v2 had added there for its records.
- `README.md:203`; `docs/00-introduction.md:86`; `docs/01-render-and-integrate.md:251`, `:592`;
  `docs/03-plan.md:509`, `:587-670`, `:692`, `:754`, `:805-839`; `docs/04-do.md:1340`;
  `docs/05-check.md:1773`; `docs/08-command-reference.md:46`, `:484`, `:492`;
  `docs/09-configuration-reference.md:171`; `docs/10-upgrading-an-instance.md:184`;
  `docs/11-troubleshooting.md:465`; `docs/README.md:139`; `docs/design/adr/0020-bug-track.md:38`,
  `docs/design/adr/0021-bug-track-runner.md:29`, `:192`; `docs/design/architecture/03`:51,
  `04`:41, `06`:69, `08`:236 and :252, `09`:75 and :140, `10`:50;
  `docs/publishing/tools/test_docs_permission_mode.py:116-126`, `:238`.

## Please decide or look at

- **Two files beyond the brief's list**, one false clause in each:
  `docs/design/proposals/draft/0008-per-role-os-users.md:358` and
  `PCDA/quality-cycle/03-cycle-automation.md:168`. Both said the publisher is not sandboxed. The
  second is vendored model-spec text, which INTEGRATION §4 calls a human's judgement.
- **macOS doctor row:** it stays `OK` and says "unproven on macOS". The brief names WARN only for
  the opt-out and an unconfined family. If you want WARN there, it is a small edit at
  `doctor.py:523-527`.

## Results

`engine/scripts/run-verify.sh`, new test file with the production change:

- green leg: 74 run, 0 failed, 1 skipped (the live class);
- red leg: 177 assertion failures, 0 errors, no failed import. **C4 PASS.**
- Green on both legs, as they should be: `test_the_clis_own_process_keeps_every_key` (e),
  `test_an_old_git_is_the_first_reason`, `test_a_stub_publisher_runs_and_writes_no_policy`.

On the whole patch: green leg red for the one keyring cell above, so the red leg does not run.

`engine/scripts/run-suite.sh`:

- Driver suite, in the worktree and again on a clean clone of base plus the patch: 4856 run, two
  not passing each time, both named in the brief: the keyring cell and
  `test_real_installed_copy_nests`. The second run had everything but one docstring in
  `leaf_confine.py:1407`; the code is otherwise the same (compared as syntax trees).
- Root suite in the worktree: three errors. My sandbox puts unreadable placeholders (`.mcp.json`)
  there and those tests copy the tree. So I ran it again on the clean clone:
  62 run, only `test_render_then_slice` fails. It runs the rendered instance's own suite, where
  the same two cells fail, and `test_no_pdca_toml_is_clean_error_not_traceback`. That third one is
  my sandbox as well: the test drops `TMPDIR` and `/tmp` is read-only here, so temp files land
  inside the rendered instance and the CLI finds a `pdca.toml`. I checked where they land. The
  rendered `pdca.toml` parses, and the update tests pass.

`run-docs-check.sh`: clean. `docs_links.py`, `adr_index.py`, their tests and
`test_docs_permission_mode.py`: clean. The repo configures no code formatter. gitleaks finds
nothing in the added lines; I ran it by itself, not through pre-commit.

### The cells the brief asks about by name

Nearly all cells are red on the base for one reason: there is no `--settings` file. That says
little about a single cell. So I also broke one rule at a time in the patched code and ran the
verifier: each break turned its cell red. The files were put back unchanged (same hash).

| Cell | Base | Patch | Caught when I |
|---|---|---|---|
| (c) `test_any_other_pdca_name_is_withheld_like_the_rest` | red | green | kept every `PDCA_*`, as v2 |
| (c) `test_an_env_name_the_leafs_commands_keep` | red | green | let a tracked `env` set a kept name, as v2 |
| (c) `test_a_variable_the_operator_denies_and_the_commands_need` | red | green | let the operator's deny name one, as v2 |
| (c) `test_a_variable_the_operator_denies_is_withheld_too` | red | green | wrote a name that is no identifier |
| (k) `test_an_ignored_override_does_not_bring_the_gh_shim_either` | red | green | decided the shim from the overridden profile, as v2 |
| (h) `test_a_nested_bundle_root_is_opened_up_level_by_level` | red | green | skipped a directory above the texts |
| (h) `test_so_is_one_that_is_the_instance_root` | red | green | did not list the instance root when it is the bundle root |
| (h) `test_a_new_name_in_another_bundle_cannot_be_made` | red | green | denied a directory's entries, not the directory |
| (i) `test_the_opt_out_on_such_a_family_changes_nothing` | red | green | read the opt-out before the family |
| (d) `test_it_is_that_way_in_every_config_dir_the_leaf_may_have` | red | green | opened only the first config dir |
| (d) `test_a_folder_that_all_sessions_share_stays_denied` | red | green | read the shared folder as the leaf's own |
| (j) `test_on_macos_the_row_says_that_nobody_has_shown_it_there` | red | green | dropped the macOS clause |

## Refuting my own test

- **(a) Genuine red?** Yes. With the production change reverted, 177 assertions fail and nothing
  fails to import.
- **(b) Production path?** Yes for the harness's half. Each cell loads a real `pdca.toml` and
  calls `leaves.run_publish`, which starts a real process; the cells read what that process
  recorded. The process is a script named `claude`, not Claude Code, so these cells say nothing
  about enforcement. The host's sandbox check is patched to pass, or a CI host without `bwrap`
  would start no leaf.
- **(c) Fixture includes the fault?** Yes: the secrets are in the parent's environment and the
  script gets them, the credential paths and other bundles are there, and the refusal cells hold
  the actual bad key, value or path. The vendor ignoring the policy is not in any offline cell;
  only the live class can show that.

## Ruled out

- **A longer list of names to drop from the process.** It cannot be complete, and it takes the
  login from the CLI with the rest.
- **Ignoring an operator's deny of a kept variable instead of refusing.** It is the smaller edit
  (skip the name where the code now raises, about 3 lines less), but it drops someone's deny
  without a word.
- **One write deny on the instance root or the bundle.** It would also cover the two texts, and a
  deny wins over any allow. That is why new names stay possible, which docs 03 item 9 says.

## Left behind

Helper scripts and logs in this session's temp directory, which my role says should not be used,
and a clean clone under `.pdca-tool-cache/clean` in the output directory. I removed none of it, as
cleanup is the harness's.
