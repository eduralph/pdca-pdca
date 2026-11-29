# Build notes — issue 935, round 6: every seeded sandbox policy denies credential reads and env

Target: `eduralph/pdca-harness` @ `main`. The worktree sits on
`pdca-integration/main-r940f92e39f76` (a36826c = main 43b112c + #864). The four files this
patch touches are byte-identical on `origin/main` (2024ac5) and on that base (`git diff --stat
origin/main HEAD -- <the four files>` prints nothing), so `patch.diff` applies to `main`
unchanged and the line numbers below hold on both. Line numbers are post-patch.
`patch.diff` = `git diff` of the worktree (md5 `6b5aac2c…`, re-checked after every gate run
and every experiment).

This round starts from round 5's patch (`iteration-v5/patch.diff`, applied unchanged, md5
`3049c714…`) and fixes the four items of the round-5 carry-forward. Rounds 1–5's fixes are
kept. Size of this round's change against round 5: `leaves.py` +123 −52,
`test_driver_slice.py` +176 −15, `test_plan_advisory.py` +25 −4, `docs/05-check.md` +25 −10.
The deferred findings (`deferred-findings.json`) are held for the human and were not worked
on.

## Item 1: a credential variable holding a literal `~` or `$VAR` was denied at the wrong path

**The defect.** `_credential_locations` turned each variable's value straight into a path,
so `AWS_SHARED_CREDENTIALS_FILE='~/work/aws-creds'` was denied at
`<harness cwd>/~/work/aws-creds`. botocore expands `$VAR` and then `~` in its file paths, npm
expands a leading `~/`, so `aws` in the re-run read the real `<home>/work/aws-creds`, and
`AWS_SHARED_CREDENTIALS_FILE` is not a scrubbed variable.

**The fix** (`template/src/pdca_harness/leaves.py`):

- New `_as_named` `:3339-3349`: the value as written AND
  `os.path.expanduser(os.path.expandvars(value))` (the carry-forward's exact form, `$VAR`
  first, as botocore does), deduplicated.
- `_credential_locations` `:3352-3366` runs every `_CREDENTIAL_ENV_PATHS` value (`:3360`)
  and every `$KUBECONFIG` entry (`:3361-3363`) through it. Each path then goes through
  `deny()` and so through `_spellings` (`:3560`), as the carry-forward asked: both the given
  and the resolved spelling of the expanded path are denied.
- Comment at `_CREDENTIAL_ENV_PATHS` `:3043-3044`; `_deny_credentials` docstring
  `:3519-3520`. Docs: `docs/05-check.md:714-718`.

**Not changed: `$CLAUDE_CONFIG_DIR`.** The brief lists it apart from the variable-named
paths, and the installed CLI (2.1.325) carries the message "the configuration home
(CLAUDE_CONFIG_DIR) is not an absolute path", so a value with a literal `~` is not one the
CLI uses as its config dir. Expanding it would add a second config dir to every walk for no
reader.

**Alternatives ruled out.** *Expand only, drop the value as written* (−1 term in
`_as_named`): the brief's (b) asks for the given spelling, and the carry-forward says "also".
*`expanduser` only*: the carry-forward names `expandvars` too, and
`GOOGLE_APPLICATION_CREDENTIALS='$HOME/keys/sa.json'` is one of its two examples.

**Edge, fail closed:** a directory variable whose value is a bare `~` (`GH_CONFIG_DIR='~'`)
now also names the home, so the home is denied to the commands and opened up for the Read
tool, as round 5 already did for `GH_CONFIG_DIR=/home/u`. A tool that takes such a value
literally reads `<its cwd>/~`, so it is a broken setup anyway; named here so sign-off sees
it.

## Item 2: a rule or link target that resolves to `/`

**The defect.** `_reaches` split `/` into `["", ""]`, so a rule for `/` (or whose physical
twin is `/`) reached nothing. Two reproduced layouts: `~/.ssh/r → /` put `/` into
`denyRead` and `Read(///**)` into the rules (`_linked_out`), refusing the leaf's commands and
its Read tool every file; `~/.claude/r → /` kept `Read(//…/.claude/r/**)`, whose twin is
`/**`. The code review also named `~/.ssh/h → ~`, which put the whole home into `denyRead`.

**The fix** (`leaves.py`):

- `_reaches` `:3246-3257`: drops a trailing `/` from the rule and the path before splitting
  (`:3254`), so a rule for `/` is `[""]` and reaches every path.
- `_physical_twin` `:3260-3273`: a head that resolves to `/` gives `/` plus the rest, `/`
  alone with no rest, never `//…` (`:3273`).
- New `_holds` `:3241-3243`: whether a directory is one of some paths or holds one.
- `_linked_out` `:3276-3314` takes the homes (each spelling) and leaves out, with a warning,
  a target that is `/` or holds a home (`:3307-3312`). All three call sites pass
  `kept.homes` (`:3563`, `:3574`, `:3581`).
- `_Kept` gains `homes` (`:3410-3417`), filled with each home's two spellings at `:3547-3550`.
- `_read_rules_around` `:3420-3469`: once a rule reaches a kept `projects`, an entry met on
  the way (`seen` non-empty) gets no rule when it resolves to a directory the walk is inside
  OR ABOVE ONE, or to a directory holding a home (`:3463-3465`). Round 5 stopped only at a
  directory the walk is inside (`physical in seen`). A path named outright (`seen` empty) is
  still opened up, as before. Docstring `:3443-3457`.
- Comments: `_CLAUDE_CONFIG_ENTRIES` `:3138-3140`, `_deny_credentials` docstring
  `:3519-3531`, `_Kept` docstring. Docs: `docs/05-check.md:666-670` (the `/`-or-home
  exception for links), `:794-802` (the walk).

**Why the walk needed more than the two root fixes.** With `_reaches` fixed alone, the rule
for `~/.claude/r` reaches the leaf's `projects`, so round 5's walk opens `r` up: it lists
`/`, writes a rule for each root entry (`Read(//…/.claude/r/usr/**)`, whose twin is
`/usr/**`, and `/tmp/**` with the leaf's own cwd under it), and descends through `/tmp`
toward the fake home. Mutation M5 below shows it: with round 5's stop rule the
`~/.claude/r → /` seed was still running after 10 s on this host. Stopping at a link to `/`
or above a directory the walk is inside is the same rule round 5 used for a link back to
that directory, widened to its ancestors: what such a link leads to is denied under its own
names, and the Read tool checks the resolved spelling too (round 5's quote of the 2.1.323
Read check). The home term covers the same shape from a config dir outside the home
(`$CLAUDE_CONFIG_DIR/h → ~`), where the walk would otherwise write a rule for every entry of
the home, each applied again where it resolves.

**Why the named location keeps round 5's behaviour.** `$GH_CONFIG_DIR` set to the home means
`gh` keeps `hosts.yml` directly in it; with no rule for the home, the Read tool could read it.
So a path named outright (`seen` empty) is still opened up whatever it holds. New test
`test_seed_still_denies_a_variable_that_names_the_home_entry_by_entry` pins that (M7).

**Deviation from the sign-off's wording: "an ancestor of a home/config dir".** I skip a link
target that is `/` or holds a HOME. A target that holds a config dir is skipped only when it
holds a home too. The reason, in one layout:
`~/.claude/p → /data/profiles` with `CLAUDE_CONFIG_DIR=/data/profiles/work` (round 1's
"linked out" rule, pinned by `test_seed_leaves_a_config_dir_inside_another_to_its_own_rules`,
"profiles linked out"). There `/data/profiles` holds a config dir. Skipping it takes it out
of `denyRead`, and nothing else hides `/data/profiles/personal/.credentials.json` from the
re-run's commands: the leaf reads another profile's login. Mutation M10 below checks it: with
config dirs added to the guard, that test fails on `/data/profiles` missing from `denyRead`.
For a config dir under a home, the two readings agree: every directory holding it is the
home, above the home, or between the home and the config dir, and the last kind is inside
`~/.claude`, already hidden from the commands. Cost of my reading: a link to a directory that
holds an out-of-home config dir and ALSO the target or the toolchain (`~/.ssh/d → /data`
with the checkout in `/data/src` and `CLAUDE_CONFIG_DIR=/data/cc`) still fails closed: the
leaf cannot read `/data/src`. Rare, and it errs on the side of the boundary. Sign-off should
confirm this reading.

**Alternatives ruled out.** *The sign-off's wording as written*: one more term in the guard
(`[*homes, *configs]`), and the leak above. *Open up a skipped target for the commands too*
(deny each entry of `/` except the path to the home): that denies `/usr` and `/tmp`, the dead
leaf again. *A depth or time cap*: ruled out in round 5 (it either denies the rest whole or
loses denies).

**Not observable offline: the `_physical_twin` fix.** Its `//…` case needs a rule with a
wildcard component directly under a link to `/`. The walk now stops at such a link, and a
named path only differs when a directory with a glob character in its name exists directly
under `/` (`/t?p` matching `tmp`), which an unprivileged test cannot make. Mutation M3 (the old
`_physical_twin`) leaves all 144 tests green. The fix is kept because the sign-off asked for
it and the old form was wrong by its own definition; no test pins it.

**Still fail-closed, not changed:** a `projects` that is itself a link to `/` or to a home
(`~/.claude/projects → /`): it is left out of `denyRead` by the guard, but the Read tool's
folder-by-folder handling of `projects` would deny each entry of `/` by name and pattern.
Absurd layout; the leaf's Read tool would be dead, nothing leaks.

## Item 3: the seeds caught only OSError

**Decision: widen the catch, on purpose.** Both seeds now catch `Exception` around building
and writing (`leaves.py:3824`, `:3901`), with the codebase's own marker
(`# noqa: BLE001 — deliberately broad: …`; the package has 51 `except Exception … # noqa:
BLE001` lines on the base), and print the exception's type (`:3840-3843`, `:3902-3904`).
Docstrings: Check seed `:3710-3712`, plan seed `:3882-3884`; comment at `:3825-3828`.

**Why not narrow the docstring instead** (2 docstring lines, no code): an error escaping
`_seed_sandbox_settings` is caught neither at its two call sites (`:3932`, `:4345`) nor by
their callers `run_review` (`:2898-2904`) and `run_advisory_leaves` (`:4301-4326`), and one
escaping `_seed_plan_sandbox_settings` (`:4788`) is not caught by `run_plan_advisory_batch`
(`:4962`). So a `RecursionError` from a deep walk would raise out of the reviewer or the
plan review instead of degrading, against the Check seed's own "never an aborted Check"
docstring. A
named tuple `(OSError, ValueError, RuntimeError)` is the same size and still lets a bug's
`TypeError` end the run. The fallback is unchanged: no file, no `--setting-sources`, the
operator's ambient sandbox (refusing on a failed seed is #936's).

**Test helper changed with it.** `_seed_in_bounded_time`'s alarm exception was an
`Exception`, which the wider catch would swallow (the seed would "fail" instead of the test
reporting a hang). It is a `BaseException` now (`test_driver_slice.py:1284`), and the helper
returns the whole policy (`:1277`) so the new config-dir test can read `denyRead` too; the
two round-5 callers wrap it in `_deny_rules`.

## Item 4: the `/proc` claim

`_PROC_READ_DENY`'s comment (`leaves.py:3108-3114`) and `docs/05-check.md:682-688` no longer
say the commands keep `/proc`. They say the rule is written to `permissions.deny` only (the
brief's (b)), that Claude Code merges `Read(...)` deny rules into the sandbox's own read deny
(schema text checked in 2.1.325, below), and that whether the commands still run with `/proc`
hidden is not settled offline. The test comment that said "commands need /proc"
(`test_driver_slice.py:771-773`, `:787`) now says only what the seed writes.
`MANUAL-VERIFICATION.md` (round 6) adds command 13 (`readlink /proc/self/exe`,
`head -1 /proc/self/status`) and command 14 (`cargo test --offline` on a crate made with
`cargo new --lib` in step 3), with 14 BLOCKING: if `/proc` is denied to the commands and
that breaks a compile, the brief's premise for `Read(//proc/**)` needs a decision.

## Behaviour changes sign-off should see

- **`gh` no longer authenticates inside a claude leaf's sandbox where the seed binds** (the
  exemption seed always; the network-only seed when the operator's own settings enable the
  sandbox). Its credential (`~/.config/gh`, `$GH_CONFIG_DIR`, `GH_TOKEN`, `GITHUB_TOKEN`) is
  denied by design, so the #277 opt-in no longer settles the closed-PR half of prior art for
  a claude reviewer; it stays NEEDS-HUMAN until #913. Accepted at #855's sign-off
  (`sources/parent-855-SUMMARY.md` §6) and written into #916's tracker body. Docs:
  `docs/05-check.md` "`gh` does not authenticate…" paragraph. Codex leaves are unaffected.
  Unchanged from rounds 1–5.
- The network-only seed carries `permissions.deny` `Read(...)` rules; the project scope still
  loads without `--setting-sources project`, so they bind the Read tool even where the sandbox
  is off. Unchanged from rounds 1–5.
- New: a credential variable's value is also denied with `~` and `$VAR` expanded.
- New: a link in a denied directory to `/` or to a directory holding a home is no longer
  denied where it points; the harness warns on stderr instead. A link met in the config-dir
  walk that resolves to `/`, above a directory the walk is inside, or to a directory holding a
  home gets no rule.
- New: any failure while building the deny (not only an OSError) is a failed seed: the Check
  and the plan review go on under the operator's ambient sandbox, with the error's type in
  the warning.
- On a host with none of these layouts, the seed is byte-identical to round 5's (this host:
  below).

## Claude Code version the shape was checked against

Rounds 1–4: **2.1.322**; round 5: **2.1.323**; this round: **2.1.325** (`claude --version` →
`2.1.325 (Claude Code)`, installed on this host on 2026-11-13 after round 5). Checked in the
2.1.325 binary: `denyRead` is still "Additional paths to deny reading within the sandbox.
Merged with paths from Read(...) deny permission rules."; `sandbox.credentials.envVars`
entries are still `{name, mode}` with "`deny` unsets the variable for sandboxed commands"; the
physical twin ("Could not resolve the physical twin of …") is still there. Only leg (h) can
show the CLI enforces any of it.

## Tests

`template/tests/test_driver_slice.py`, class `AdvisoryReviewResilience`, all through the real
`_run_review_sandboxed` → `_seed_sandbox_settings` → `_deny_credentials` (only `leaves._invoke`
is replaced, by a capture of the file the seed wrote):

- New `test_seed_denies_a_variable_path_with_a_tilde_or_a_variable_where_it_expands` `:812`
  (item 1): `~/…`, `$HOME/…`, `${HOME}/…`, a `$VAR` with a path under it (`DOCKER_CONFIG`)
  and two `$KUBECONFIG` entries; each expanded path denied in both home spellings, and the
  values as written still denied.
- New `test_seed_still_denies_a_variable_that_names_the_home_entry_by_entry` `:838` (item 2,
  the fail-closed side): `$GH_CONFIG_DIR` = the home.
- New `_ordinary` `:939` (a tool, the leaf's cwd inputs, a home file: no rule may cover them)
  and `test_seed_does_not_deny_a_link_to_root_or_to_a_home_where_it_points` `:943` (item 2):
  `~/.ssh/r → /`, `~/.ssh/h → ~`, `~/.ssh/up` → the directory holding the home, plus an
  ordinary key link that is still followed; the warning names each.
- New `test_seed_writes_no_rule_for_a_link_in_a_config_dir_to_root_or_to_a_home` `:1373`
  (item 2): `~/.claude/r → /` and `$CLAUDE_CONFIG_DIR/h → ~`, run under the 10 s bound; no
  rule names either link, `/` and the home are not in `denyRead`, no rule covers the ordinary
  paths or the leaf's own output, and what each link leads to (the login, another session's
  transcript, a key) is covered where it resolves.
- New `test_a_seed_that_fails_while_building_the_deny_takes_the_same_fallback` `:1755`
  (item 3): `leaves._entries`, which the deny's config-dir walk calls, raises
  `RecursionError`; asserts no file, no `--setting-sources`, the warning, and that the error
  did not escape. `create=True` so the C4 red leg (base, no `_entries`) fails on an assertion,
  not on a patch error.
- Changed `_rule_covers` `:734-753` (the test's model of the CLI's matcher): a rule for `/`,
  or one whose twin is `/`, covers every path, as the vendor would apply it. Without that, it
  called `Read(///**)` a match for nothing. Every older test that uses it passes unchanged.
- Changed `_seed_in_bounded_time` (item 3, above).

`template/tests/test_plan_advisory.py`: `_plan_seed` gains `fail_build` (`:377-386`,
`:427-429`), and new `test_a_plan_seed_that_fails_while_building_the_deny_takes_the_same_fallback`
`:488` (item 3, plan side).

## Red → green (the project's runner)

All runs through the instance's own scripts (`engine/scripts/run-verify.sh`, `run-suite.sh`,
`run-docs-check.sh`, with `PDCA_BUNDLE` / `PDCA_WORKTREE` set and a `timeout`), or, for the
partial runs, the exact command `run-verify.sh` uses (`cd template && PYTHONPATH=src
<instance>/.venv/bin/python3 -m unittest tests.<module>`) under `timeout`. Logs are in this
bundle.

- **C4 gate on the final patch** (`build-c4-local-run.log`): green leg `test_driver_slice`
  Ran 109, OK; `test_plan_advisory` Ran 35, OK. Red leg (production hunks reverted to the
  base): Ran 109, FAILED (failures=161, subtests counted separately); Ran 35, FAILED
  (failures=2). No import failure, no ERROR. All six new tests are among the red failures.
  `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`.
- **The new tests against round 5's production code** (`build-c4-round5-code-run.log`;
  round 5's `leaves.py`, md5 `e60eb4be…`, rebuilt from `iteration-v5/patch.diff` and equal to
  round 5's own copy): the five tests for the four items, Ran 5, FAILED (failures=33): every
  expanded path missing (12); `/`, the home and its parent in `denyRead` and `Read(///**)`
  covering `/usr/bin/env`, the leaf's cwd and a home file; `Read(//…/.claude/r/**)` and
  `Read(//…/claude-config/h/.ssh/**)` written, and the leaf's own outputs covered through
  `Read(///**)`; both seeds letting `RecursionError` escape. Then `leaves.py` was restored and
  md5-checked. The sixth new test
  (`…names_the_home_entry_by_entry`) is a guard: it passes on round 5's code, which
  already behaved that way (appended to the same log), and fails only under M7 and on
  the base.
- **Mutation checks** (`build-c4-mutation-run.log`, script `build-scratch-mutate-r6.py`),
  each applied to this round's `leaves.py`, both modules run, then restored and md5-checked:
  M1 no expansion → the item-1 test fails (12); M2 `_reaches` without the root case → the
  config-dir test fails (8); M3 `_physical_twin` without the root case → all green (see item
  2); M4 no `_linked_out` guard → both link tests fail (12); M5 round 5's stop rule → the
  config-dir seed "was still running after 10s"; M6 no home term in the stop → the
  `$CLAUDE_CONFIG_DIR/h` subtest fails; M7 the stop applied to a named path too → the
  `$GH_CONFIG_DIR`-is-the-home test fails (2); M8 / M9 `except OSError` again → the Check /
  plan item-3 test fails. M10 (the sign-off's wording, config dirs in the guard, script
  `build-scratch-mutate-r6-m10.py`) → round 2's
  `test_seed_leaves_a_config_dir_inside_another_to_its_own_rules` fails: `/data/profiles`
  is missing from `denyRead`, so the other profile's login is readable to the commands.
  The log records the md5 of the `leaves.py` each run started from and restored to
  (`84396a73…`).
- **Full suites** (`build-suite-run.log`): root suite Ran 52, OK; driver suite Ran 2983,
  OK (skipped=2) — round 5's 2977 plus this round's six new tests.
  `PDCA-EVIDENCE: root suite OK, driver suite OK`.
- **Docs** (`build-docs-check-run.log`): `lint_docs: OK`; `render_site: link audit OK`
  (70 pages).

## Refuting my own test

- **(a) Genuine red?** Yes. The C4 gate reverted the production hunks and both modules went
  red with assertion failures (161 + 2), no import error and no ERROR; the six new tests
  are among them. Against round 5's production code the five tests for the four items fail
  for exactly the reported defects (33 failures). Each piece of this round's fix but one is
  pinned by a mutation that turns a named test red (M1, M2, M4–M9); M3 is not, and why is
  stated under item 2.
- **(b) Production path?** Yes. The tests drive `leaves._run_review_sandboxed` and
  `leaves.run_plan_advisory`, which call the real seeds and the real `_deny_credentials`;
  only the subprocess spawn is replaced, by a capture that reads the `.claude/settings.json`
  the production seed wrote. The item-3 tests inject one fault (`_entries` raises) inside the
  real walk, the way the existing ENOSPC test injects one into `Path.write_text`; the catch
  under test is the production one. `_rule_covers` / `_js_units` are a test-side model of how
  the vendor reads a rule; they read what production wrote.
- **(c) Fixture includes the fault?** Yes. The fixtures have the reported layouts themselves:
  `~/.ssh/r → /`, `~/.ssh/h → ~`, `~/.claude/r → /`, a config dir outside the home linking
  to the home, and the two reported variable values (`~/work/aws-creds`,
  `$HOME/keys/sa.json`). What no offline fixture can include is the CLI resolving a path or
  merging `Read(//proc/**)` into the commands' deny; leg (h) checks those live.

## Leg (h) — BLOCKING, not run by me

Not run: it spends a live credentialed `claude -p` session against the operator's real home,
and the brief makes it the human's check. `MANUAL-VERIFICATION.md` in this bundle carries
round 5's procedure and boxes forward, with round-6 additions: the `/proc` commands 13 and
14 (the `cargo test` box is BLOCKING), a literal-`~` `AWS_SHARED_CREDENTIALS_FILE` canary
(step 2, command 15, Read probe j, step-3 seed check, removed in step 6), and the version line
now says 2.1.325. This host meets the prerequisite with only `/usr/local/lib/crpdca/bwrap`
first on PATH; do not put `/usr/local/lib/crpdca` itself first (it also holds an older
`claude`, 2.1.316).

## Seed on this host

Counts only, built in memory with `build-scratch-measure.py`, nothing written: 28 `denyRead`
paths, 33 `envVars` entries, 892 `permissions.deny` rules, 77 KB as written, built in 6.8 ms
(best of 5; round 5's code: 6.7 ms); 0 rules written with `?`; no warning printed.
Byte-identical to round 5's seed on this host (sha256 prefix `1f94e40ce59ce76f` for both):
no credential variable here holds a `~` or `$VAR`, and no denied directory holds a link to
`/` or to a home. (Round 5 counted 1063 rules here; `~/.claude/projects` has fewer folders
now.)

## Commit-readiness

No formatter, linter or commit hook is configured in the target: no
`.pre-commit-config.yaml`, no ruff/black/flake8/pylint config, no `pyproject.toml`, no active
hook in the common git dir's `hooks/`, no `core.hooksPath` (unchanged since round 5). CI runs
DCO, docs-check (= the T2 run above, clean), render-check, require-linked-issue and
docs-immutability (which guards only ADRs, proposals and specs, not `docs/05-check.md`).
Longest added Python line: 99 characters (the files keep to 99). `git diff --check` is clean.

## Housekeeping

Written only inside the worktree and this bundle. Scratch files in this bundle, none part of
the patch: `build-scratch-leaves-round6.py` (this round's `leaves.py`, used to restore after
each experiment), `build-scratch-leaves-r5-from-patch.py` (round 5's, rebuilt from its patch;
equal to `build-scratch-leaves-round5.py`), `build-scratch-test_driver_slice-r5.py`,
`build-scratch-test_plan_advisory-r5.py`, `build-scratch-05-check-r5.md` (round 5's other
files, for the size count), `build-scratch-r5.index` (a scratch git index used to rebuild
them), `build-scratch-mutate-r6.py`, `build-scratch-mutate-r6-m10.py`. Logs from this round:
`build-c4-local-run.log`, `build-c4-round5-code-run.log` (new), `build-c4-mutation-run.log`,
`build-suite-run.log`, `build-docs-check-run.log` (all overwritten). Older and superseded:
round 5's scratch files and `build-c4-round{1,2,3,4}-code-run.log`. `MANUAL-VERIFICATION.md`
is the leg (h) attachment, not scratch. The project's docs-check script rendered its site
into its own `mktemp` dir under `/tmp`. The worktree was left at base + `patch.diff`.
