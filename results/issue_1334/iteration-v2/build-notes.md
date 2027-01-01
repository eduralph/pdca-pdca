# Build notes: issue_1334, iteration 2

For the human at sign-off; the reviewer does not get this file. Paths are under `template/`
unless they start with `docs/` or `README.md`. "base" is `0c5b5d8`; other line numbers are in
the patched tree. This is iteration 1's patch with your five points fixed on top.

## Read this first

- **The policy has still never been run against a real Claude Code.** The live class
  (`RealClaudePublisher`) has never been executed either, so its first run may show a mistake in
  the test itself. I changed its `/proc` step and could not try the change.
- **C4 on the whole patch does not pass in my sandbox.** One cell,
  `test_publisher_gh_finds_no_login_in_the_os_keyring_either`, needs a Unix socket. It fails on
  the untouched base here with the same error, and the brief names it. For the new test file alone
  the same script gives C4 PASS. The gate host has to give the real verdict.
- **The builder has the same argv gap, and I left it.** See "Please decide".

## The five points

| # | What changed | Where | Cells |
|---|---|---|---|
| 1 | A path-scoped `Edit` / `Write` allow that leads outside the instance root refuses the leaf and names the rule, from the tracked settings and from `--allowedTools` / `--allowed-tools` | `src/pdca_harness/leaf_confine.py:1050-1057`, `:1370-1410`, `:1440-1443`; `src/pdca_harness/publisher_confine.py:752-755`, `:776` | `tests/test_publisher_leaf_sandbox.py:679`, `:692`, `:920`, `:929`; doctor `:1098` |
| 2 | docs 03 item 9 names `WebFetch(domain:…)` beside `sandbox.network.allowedDomains` | `docs/03-plan.md:819-822` | docs only |
| 3 | A text that is a link to where the leaf may not write refuses the leaf | `publisher_confine.py:859-866` | `:789`, `:806` |
| 4 | `CLAUDE_CONFIG_DIR` and every `_CREDENTIAL_ENV_PATHS` name are in the cell | test only | `:934`, `:947` |
| 5 | The `/proc/$PPID/environ` step needs an observed denial, or the control has to find the value there | test only | `:1160`, `:1264-1274` |

Doctor needed no code of its own for point 1: it asks `_publisher_refusal`, as publish does.
docs 03, 10 and 11 name the new reasons (`docs/03-plan.md:628`, `:636-640`, `:664-665`;
`docs/10-upgrading-an-instance.md:197-206`; `docs/11-troubleshooting.md:465-474`).

### Choices inside them

- **How a rule's path is read (1).** `//x` is absolute, `~/x` is under each home, anything else is
  under the instance root. Links are followed. What can't be told refuses: `~root/…`, `$HOME/…`,
  a `..` after a wildcard. `Edit`, `Write`, `Edit(*)`, `Edit(src/**)` and an absolute path inside
  the instance pass. `MultiEdit` and `NotebookEdit` are read like `Edit`, which you did not ask for.
- **What the vendor says (1).** The settings schema in 2.1.358 says of `allowWrite`: "Merged with
  paths from Edit(...) allow permission rules". It names only `Edit`. So the message says "may
  let", and `Write` is refused because you asked for it. I found nothing like it in the schema
  about `Read` rules and `allowRead`, so I left `Read(…)` allow rules alone.
- **Any link out of reach refuses (3).** You named a link to a file the policy denies. A link to
  anywhere outside the instance root and the bundle fails the same way, so it refuses too. A link
  to a new name inside them still starts.
- **Either proof for `/proc` (5).** Claude Code has a check of its own for commands that read
  `/proc/*/environ`, so the control may be refused as well. Demanding the value in the control
  every time could turn the live run red for a reason that is not the policy.

## Please decide or look at

- **The claude builder.** Its `--allowedTools` can hold `Edit(~/**)` too, and this screen does not
  refuse it. The brief puts every other leaf out of scope, so the new check is on for the
  publisher only. It is one argument at `src/pdca_harness/leaves.py:3851`, plus a decision on which
  directory counts as the builder's own. I suggest a follow-up issue.
- **Not looked at:** a path rule in the `tools:` of an agent file or the `allowed-tools:` of a
  skill. The brief lets any agent start as today.
- **Two small findings of the last code review, left as they were** because they are not among your
  five: on native Windows doctor's `publisher sandbox` row reads `OK` (the `bwrap` / `socat` rows
  fail there), and `publisher_confine.py:780-783` repeats a loop the builder has.
- **From iteration 1, unchanged:** the macOS doctor row stays `OK` with "unproven", and two files
  beyond the brief's list had one false clause each
  (`docs/design/proposals/draft/0008-per-role-os-users.md:358`,
  `PCDA/quality-cycle/03-cycle-automation.md:168`).

## Owed at this sign-off

1. With a logged-in CLI, from `template/`:
   `PDCA_TEST_LIVE_SANDBOX=1 PYTHONPATH=src python3 -m unittest tests.test_publisher_leaf_sandbox.RealClaudePublisher`
   It makes two model sessions, the probe and its control. A skip is no evidence.
2. One interactive publish on this instance, with its real number of bundles: login works, both
   texts written, a large saved output opens in the Read tool, `/handoff` passes, `gh pr ready` is
   still blocked. This instance's tracked settings hold only bare `Edit` and `Write`, so point 1
   does not stop it.

Shown nowhere: macOS, a cloud login route, a secret the shell profile exports again.

## Results

`engine/scripts/run-verify.sh`, new test file with the production change: 81 run, 0 failed, 1
skipped (the live class); with the change reverted, 258 assertion failures, no error and no failed
import. **C4 PASS.** On the whole patch the green leg is red for the keyring cell alone, so the red
leg does not run.

`engine/scripts/run-suite.sh`, on a clean clone of the base plus the patch:

- driver suite: 4863 run, 2 not passing, both named in the brief: the keyring cell and
  `test_real_installed_copy_nests`;
- root suite: 62 run, 1 failed, `test_render_then_slice`, which runs a rendered instance's own
  suite. Three cells fail in it: those two and `test_no_pdca_toml_is_clean_error_not_traceback`. I
  ran the same test on the untouched base: the same three fail there, so none is from this patch.

After that run I changed one line break in a message, one variable name and a docstring in
`leaf_confine.py`. After the rename I ran the publisher, builder, doctor and publish-slice test
files again, and they pass. The last docstring line break came after that, with only the new test
file run on it.

`run-docs-check.sh`, `docs_links.py`, `adr_index.py`, their tests and
`test_docs_permission_mode.py`: clean. gitleaks finds nothing in the added lines; I ran it by
itself, not through pre-commit. The repo configures no code formatter.

### Each new rule broken on its own

On the base nearly every cell is red for one reason, no `--settings` file, which says little about
a single cell. So I broke one rule at a time in the patched code. Each time the matching cell
went red, and the files were put back.

| Broken | Cell that went red |
|---|---|
| tracked allow rules not read; argv rules not read | `:920`; `:679` (and doctor's, both times) |
| only `Edit` read; `..` after a wildcard let through; `~user` and `$VAR` let through | `:679`, `:920` |
| links not followed | `:679`, `:692`, `:920`, `:929` |
| the argv list not split into rules | `:679` |
| rules inside the instance refused | `:692`, `:929` |
| linked texts not looked at; outside not looked at; denies not looked at | `:789` |
| every linked text refused | `:806` |
| `CLAUDE_CONFIG_DIR` taken out; `_CREDENTIAL_ENV_PATHS` taken out | `:934` |

Iteration 1's table for the cells the brief asks about by name ((c), (d), (h), (i), (j), (k)) is in
`iteration-v1/build-notes.md`. I did not repeat those breaks. The cells are still in the file: red
on the base and green with the patch in this run too.

## Refuting my own test

- **(a) Genuine red?** Yes. With the production change reverted, 258 assertions fail and nothing
  fails to import. The breaks above show it for each new rule.
- **(b) Production path?** Yes for the harness's half. Each cell loads a real `pdca.toml` and calls
  `leaves.run_publish`, which starts a real process, or would have. That process is a script named
  `claude`, so no offline cell says anything about enforcement.
- **(c) Fixture includes the fault?** Yes: the refusal cells hold the actual rule, link or
  variable, and the script that would have run. The vendor ignoring the policy is only in the live
  class.

## Ruled out

- **Denying the path of such a rule for writing instead of refusing**, as `additionalDirectories`
  is. It needs the same reading of the path, so it saves no code. `Edit(~/**)` would need a write
  deny on your whole home, and a path with a wildcard can't be denied on Linux. You asked for a
  refusal.
- **Refusing every rule with a path.** It would save `_leads_inside`, 26 lines, but `Edit(src/**)`
  opens nothing, and an instance that has one would stop publishing for no gain.
- What iteration 1 ruled out (a longer drop list, ignoring an operator's deny, one deny on the
  whole root) is in `iteration-v1/build-notes.md` and still holds.

## Every change

New in this iteration: the table above. The whole patch, by file (where each change starts):

- `src/pdca_harness/publisher_confine.py`: `:2-59`, `:78`, `:120-182` (base `:116-131`), and the
  policy `:581-1061` (base: after `:554`).
- `src/pdca_harness/leaf_confine.py`: `:282`, `:552`, `:644`, `:661-712`, `:754-801` (`_edit_rules`
  moved from base `leaves.py:4011`, `_settings_object` split out of base `leaves.py:4199`), `:851`,
  `:860`, `:982`, `:1031-1058` (constants, base `leaves.py:3782-3797`), `:1309`, `:1354` (base
  `leaves.py:3846`), `:1370-1455` (`_seed_undoing_argv` split out of base `leaves.py:3862`),
  `:1465`, `:1521`.
- `src/pdca_harness/leaves.py`: `:111-155`, `:3841-3851`, `:4144-4147`, `run_publish` `:8307-8412`.
- `src/pdca_harness/config.py:295-301`, `:774-780`, `:969`; `src/pdca_harness/doctor.py:14`,
  `:468-477`, `:499-529`, `:1255-1260`; `src/pdca_harness/checkout_baseline.py:4-7` (docstring).
- `pdca.toml.jinja:808-818`; `README.md.jinja:33`; `PCDA/quality-cycle/03-cycle-automation.md:168`.
- `tests/test_leaf_workspace_admission.py:90-111`, `:212-312`, `:1002`, `:1063`, `:1784-1895`,
  `:2628-2742`; `tests/test_publish_slice.py:1072-1083`; the new test file.
- `README.md:203`; `docs/00-introduction.md:86`; `docs/01-render-and-integrate.md:251`, `:592`;
  `docs/03-plan.md:509`, `:587-678`, `:700`, `:762`, `:813-846`; `docs/04-do.md:1340`;
  `docs/05-check.md:1773`; `docs/08-command-reference.md:46`, `:484`, `:492`;
  `docs/09-configuration-reference.md:171`; `docs/10-upgrading-an-instance.md:184-212`;
  `docs/11-troubleshooting.md:465-479`; `docs/README.md:139`;
  `docs/design/adr/0020-bug-track.md:38`; `docs/design/adr/0021-bug-track-runner.md:29`, `:192`;
  `docs/design/architecture/`: `03`:51, `04`:41, `06`:69 and :76, `08`:236 and :252, `09`:75 and :140,
  `10`:50; `docs/design/proposals/draft/0008-per-role-os-users.md:358`;
  `docs/publishing/tools/test_docs_permission_mode.py:116`, `:238`.

## Left behind

A small script in the session's temp directory, which my role says should not be used, and logs
and two clones under `.pdca-tool-cache/` in the output directory. I removed none of it, as cleanup
is the harness's.
