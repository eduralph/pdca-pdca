# Build notes — issue 957 / guard-reads-shell-with-bashwalker (iteration 3)

Target: eduralph/pdca-harness @ `main`, base `b968224` (the brief was planned against
`2024ac5`; `main` has moved, so some line numbers the brief cites moved too).
`path:line` citations are on the patched tree unless marked "base" or "v2".

This round starts from the iteration-2 patch (`iteration-v2/patch.diff`, which the brief's
carry-forward names and cites by line). It applied clean to the same base, and I changed only
what the two `[impl]` findings ask for. The 20 deferred findings are the human's and I did not
act on them. I read the full text of two of them only because they touch code I changed (see
"Deferred items next to this change" below).

## The carry-forward, item by item

### 1. T5: no ready/merge (or substitution) attribution on a line the walker does not trust

**What was wrong (v2).** v2 named every rule a line breaks, from the walker's reading,
whether or not the walker trusted that reading (v2 `builder_guard.py:165-172`). On the
here-doc fixture `cat <<EOF⏎x⏎EOF ⏎gh pr merge 5⏎EOF`, where `EOF ` has a trailing space,
bash prints `gh pr merge 5` as body text. Checked with real bash (`env -i … bash`): rc 0, the
line printed, no `gh` run. The tree reads it as a command, so v2 printed `_BLOCK_MSG`
("must not mark a PR ready or merge it") next to the walker's reason.

**The cause, not just this fixture.** bashwalker trusts a tree as a whole or not at all. Its
Rule 1 is tree-level (`bashwalker/core.py`, module docstring, 0.2.1). `Walk.untrusted` is a
line-level `tuple[str, ...]`, and `Invocation` carries no source span (checked in the
installed 0.2.1: `Walk`, `Invocation`, `Word` dataclasses). So on an untrusted walk no
reported command is proven to be one bash runs, and nothing says which ones are. The same
misattribution therefore hits `_SUBST_MSG` too, not only `_BLOCK_MSG`. In
`cat <<EOF⏎x⏎EOF ⏎gh pr view $(cat n)⏎EOF`, real bash runs the substitution (unquoted
here-doc) but runs no `gh pr` command, yet v2 printed "`gh pr` with command substitution".
Fixing only the ready/merge text would have left its twin.

**Fix.** `_judge` (`template/.claude/hooks/builder_guard.py:155-186`), new branch at
`:177-182`: when `walked.untrusted` is non-empty, it returns only the unreadable message,
which names the walker's reasons (plus "the command word is not literal" when that also
holds). It never returns `_BLOCK_MSG` or `_SUBST_MSG` for such a line. The verdict is
unchanged. A rule the reading breaks still blocks the line: `_unreadable` (`:147-152`) takes
`breaks_rule` and blocks when the line names `gh` **or** its reading breaks a rule. That
matters for `g\h pr merge 5 \⏎ --squash`. Its raw text has no `\bgh\b`, bash runs
`gh pr merge 5 --squash` (checked with a fake `gh` on PATH), and the walker reads a literal
`gh pr merge` on an untrusted tree. Without `breaks_rule` that line would be a new false
allow. On a line the walker **does** trust, nothing changed: every rule is named, the
"not literal" reason too (`:183-186`). That is what the iteration-1 finding asked for. The
module docstring says the same (`:25-28`).

**What this costs, shown.** v2 named the rules on an untrusted line so that one rewrite
cleared everything. Now a model that follows the uncertainty message can be blocked again
by a rule on the next try. Run through the final hook:

```
'gh pr view "$(cat n)"; ls \⏎ -la' -> 2  could not read it with certainty (backslash-newline; …)
'gh pr view "$(cat n)"; ls -la'    -> 2  `gh pr` with command substitution cannot be …
'gh pr view 7; ls -la'             -> 0
```

I accept that extra round. The rule message on the first line would come from a reading
the walker says it cannot vouch for, and the here-doc fixtures show such a reading can be
wrong both ways. The iteration-1 finding was that the walker's reason got dropped. It is now
always the message on an untrusted line, so that finding stays fixed.

**Alternatives ruled out:**
- *A hedged rule mention* ("as the parser reads it, which may not be what bash runs, it also
  marks a PR ready or merges it"). About 10 more lines (a third message family, one phrase
  per rule). I rejected it on correctness, not size: for the here-doc body it still tells the
  model its text merges a PR, which is the attribution T5 called misleading.
- *A static reminder of the rules in `_UNREADABLE_MSG`.* Criterion (3) wants that message
  to tell the model "to rewrite the line, not to stop asking for ready/merge". A ready/merge
  reminder on every unreadable line, `gh pr view 5 \⏎ --web` included, pushes the opposite.
  Phrasing it to dodge the test's `mark a PR ready or merge it` check would be gaming that
  check.
- *Deciding per invocation which ones the untrusted feature touches.* That needs spans
  bashwalker does not report, or my own reading of where `\⏎` / a here-doc body ends. That
  is the hand-written lexer the brief rules out.

**Tests.** `template/tests/test_guard_parser.py`. v2's single cell is split in two:
- `test_a_line_read_with_certainty_names_every_rule_it_breaks` (`:229-241`): trusted lines
  `gh pr view $(cat n); gh pr merge 5` (substitution + ready/merge) and
  `gh pr merge 5; $(which gh) pr view 5` (ready/merge + "not literal"). Both modes. This is
  the iteration-1 regression guard. Both lines were checked trusted (`untrusted == ()`) on
  0.2.1.
- `test_a_line_read_without_certainty_gets_the_reason_and_no_rule` (`:243-262`): the
  reviewer's here-doc fixture, its substitution twin, v1's line, `gh pr merge 5 \⏎ --squash`
  and `g\h pr merge 5 \⏎ --squash`. Both modes. Each asserts rc 2, `STOP discipline`, the
  walker's reason, and **neither** `READY_MERGE` nor `SUBSTITUTION` in stderr. This is the
  tightening T5 asked for.

Isolated reds:
- Against the **v2** hook (swapped in, then restored and confirmed with `cmp`), the new
  no-rule cell fails all 10 sub-cases. Each fails on the false attribution, or for `g\h` on
  the missing reason.
- Against a **mutant** that drops `breaks_rule` (`breaks_rule=False` at `:182`), exactly the
  `g\h` sub-cases fail (2), with `0 != 2`. So the false-allow guard binds.
- The certainty cell passes on v2, as it should (v2 already did this). It fails on base.

### 2. `-I` on the re-run hides a user-site bashwalker: the advice now says what counts

I kept `-I` (`:225`) and made the advice exact. `_MISSING_MSG` (`:91-99`) now says: set
PDCA_GUARD_PYTHON to the **absolute path** of a Python that has bashwalker **in its own
site-packages**, because the hook starts that Python isolated (`-I`), so an install in the
**user site** (`pip install --user`) or on **PYTHONPATH** does not count. "Absolute path"
closes a second way the old advice could fail: `_instance_python` ignores a relative value
(`:198-212`). The same statement is in the module docstring (`:35-38`), the `-I` comment
(`:222-224`), and the `PDCA_GUARD_PYTHON` row of `docs/08-command-reference.md:518`.

**Why not `-E -P` or `-E`, the reviewer's other option:**
- `-E -P` is out. `-P` exists only from Python 3.11, and an older Python exits **2** on an
  unknown option. I checked the mechanism: `python3.14 -Z` gives rc 2, and uv's 3.11 accepts
  `-P`. No pre-3.11 interpreter is on this host. `_rerun` reads exit 2 as a block, so a
  `PDCA_GUARD_PYTHON` on 3.8–3.10 would block **every** line, `ls` included, against
  criterion (4). The comment at `:223-224` records this.
- `-E` alone is a one-line change (`[python, "-E", _HOOK]`), but it does not close the
  finding by itself. The advice would still fail for a PYTHONPATH-only install and for a
  relative path, so the reword is needed either way. What `-E` adds is user-site support for
  a hand-set, non-venv `PDCA_GUARD_PYTHON`. In return it widens what the re-run imports from:
  the hook's directory and a user site that comes before system site-packages. The re-run's
  stated job is "the instance's own packages", the `.venv` that `make install` fills and the
  driver names (`guard.with_guard_python`, `guard.py:101-119`), and `-E` changes nothing
  there, because a default venv reads no user site. The finding is fail-closed (P3), and the
  reviewer listed the reword first. So I chose not to widen the import path.

**Test.** `FindsTheParser.test_a_parser_only_on_PYTHONPATH_does_not_count_and_the_advice_says_so`
(`:365-380`) builds the finding's situation. The Python that `PDCA_GUARD_PYTHON` names
(`sys.executable -S`, so no site-packages of its own) passes `<it> -c 'import bashwalker'`
through PYTHONPATH (asserted first, so the fixture really holds the case), yet the hook
blocks `gh pr view 5`. The cell then asserts the message names `absolute path`,
`own site-packages`, `user site` and `PYTHONPATH`. `_parser_path` (`:147-160`) finds the
runner's bashwalker / tree_sitter / tree_sitter_bash directories with
`importlib.util.find_spec`, so the test imports nothing the change adds. I used PYTHONPATH,
not the user site, because a user-site fixture cannot be built portably. The runner here is
a venv, which reads no user site. In CI the interpreter has bashwalker in its own
site-packages, so it imports it regardless of `-I`. The cell's comment says so. Isolated
red: against the v2 hook it fails (`'absolute path' not found`). It also guards the
behaviour: dropping `-I` lets the child import through PYTHONPATH (rc 0 ≠ 2).

## Deferred items next to this change (not acted on)

- Deferred item 3 (P3): `g\⏎h pr merge 5` is allowed, because its command word is
  non-literal, so `_forbidden` is skipped, and its raw text names no `gh`. My change neither
  fixes nor worsens it: it is allowed in v2 and in v3 alike. It differs from
  `g\h pr merge 5 \⏎ --squash` (blocked, in the new cell), where the walker reads a
  **literal** `gh`. The human decides whether "names gh" should also read the walker's words.
- Deferred item 10 (the message choice): this round settles which message an untrusted line
  gets (only the walker's reasons). Today's `_BLOCK_MSG` / `_SUBST_MSG` stay for lines read
  with certainty, as the brief says.

## The whole change (unchanged from iteration 2 except as above)

- **Dependency + ADR (criterion 1):** `template/pyproject.toml.jinja:15`
  `dependencies = ["bashwalker==0.2.1"]`. The new ADR is
  `docs/design/adr/0024-pinned-shell-parser-for-the-stop-guard.md` (`status: Accepted`,
  `decided: 2026-11-14`, `supersedes: 0008`). It is **0024, not 0022**, because 0022 and
  0023 already exist on this base. ADR-0008 gets the stamp only (`:4-5`). Index rows are at
  `docs/design/adr/README.md:64` and `:80`. The same statement is in `README.md:49-55`,
  `template/src/pdca_harness/config.py:4-6`, `template/README.md.jinja:20-23`,
  `template/scripts/size-calibrate:365-366`, `docs/design/architecture/02-constraints.md:17`,
  `docs/04-do.md:36-38` and `docs/10-upgrading-an-instance.md:92-95`. **For the human:** the
  ADR README says only a maintainer makes the Accepted edit. I wrote `Accepted` because the
  brief records the maintainer's 2026-11-14 decision. Flip 0024 and its row to `Proposed` if
  you want to accept it separately.
- **Reading (criterion 2):** `_judge` (`:155-186`), `_command` (`:116-126`, wrappers and
  numeric arguments after `bashwalker.command_head`), `_forbidden` (`:129-136`) and
  `_substituted_gh_pr` (`:139-144`, the per-word substitution rule).
- **Fail closed for gh (criterion 3):** `_unreadable` (`:147-152`), `_NAMES_GH` (`:66`),
  `_UNREADABLE_MSG` (`:85-89`), plus item 1 above.
- **Missing parser and only 0/2 (criterion 4):** `_parser` (`:189-195`),
  `_without_parser` (`:238-251`), `_stdin_command` (`:264-272`, non-object JSON → 0),
  `_run` (`:290-303`), `os._exit` after an explicit flush (`:306-313`). The file compiles
  as 3.8.
- **Discovery (criterion 5):** `_instance_python` (`:198-212`). `_rerun` (`:215-235`): one
  re-run, marked by `PDCA_GUARD_RERUN`, 30 s bound (`:73`). The driver side is
  `guard.with_guard_python` (`template/src/pdca_harness/guard.py:101-119`), applied in
  `leaves._invoke` at `template/src/pdca_harness/leaves.py:899` (the brief's `:583`).
- **Shim (criterion 6):** each argument single-quoted in POSIX `sh`
  (`template/src/pdca_harness/guard.py:40-59`, base `:35` `"gh $*"`).
- **Outside the scope list, deliberately (from v2):** `.github/workflows/render-check.yml:45`
  installs the pin. `tests/test_workflows.py:105` keeps it equal to the template pin.
  `docs/08-command-reference.md:518` documents the new export.

## The hook file and the "sensitive file" note

Claude Code refuses in-place edits of `.claude/hooks/*`, so I followed the route the brief
accepts. I edited a draft at `$PDCA_WORKTREE/.cache/scratch-957/builder_guard.py`
(git-ignored: `/.cache/` in `.gitignore:11`) and copied it into
`template/.claude/hooks/builder_guard.py` with `cp`. I built `patch.diff` from a throwaway
index with the 18 changed files named one by one, so no sandbox placeholder can enter it. I
then applied it to base `b968224` in a second throwaway index (`git apply --cached --check`
clean). `git show :template/.claude/hooks/builder_guard.py` is `cmp`-identical to the draft,
and every other file the patch yields is byte-identical to the worktree.

## Verification (the project's own runners, each under `timeout`)

- **C4** (`engine/scripts/run-verify.sh`, cwd = instance root, `PDCA_BUNDLE` = my output dir,
  on the final `patch.diff`): `PDCA-EVIDENCE: C4 PASS`.
  - Green leg: `test_guard_parser` 22 tests OK, `test_workflows` 4 OK.
  - Red leg: `test_guard_parser` `FAILED (failures=51)` (18 of 22 tests fail),
    `test_workflows` `FAILED (failures=1)`. No `_FailedTest`, so every red is a verdict,
    message or content assertion, not a load error.
  - Green on both legs, as the brief predicts for the over-block guards: the UNCHANGED
    forms, non-`gh` lines with no parser, the 3.8 syntax check, and the shim blocking
    `gh pr merge`.
  - The gate's trap restored the worktree: the hook `cmp`s equal to the draft, and the tree
    equals base + patch.
- **Isolated reds this round:** the v2 hook makes the two new cells fail (11 sub-failures).
  The `breaks_rule` mutant fails the `g\h` sub-cases (2).
- **C5** (`run-prod-path.py`): the added driver-suite test imports `pdca_harness`.
- **T2** (`run-docs-check.sh`): lint OK; 80 pages rendered; link audit OK.
- **Every suite that touches the hook or the shim**: `test_guard_parser`, `test_guard_shim`,
  `test_driver_slice` (`BuilderGuard` included), `test_builder_sandbox_claude`,
  `test_do_confine`, `test_gate_input_integrity`, `test_leaf_sandbox_install`,
  `test_leaf_workspace_admission`, `test_publish_slice`. 492 tests ran; 2 failed, and both
  fail identically with the whole patch reverted (below).
- **T3** (`run-suite.sh`, on a clean `--shared` clone at base + patch inside the git-ignored
  scratch dir, because the worktree root holds this sandbox's placeholder files that the
  root render tests copy):
  - Root suite: 62 tests, 1 failure, `test_render_then_slice`. Its rendered instance ran
    its whole suite (4157 tests, this round's two new cells included, under the gate's
    interpreter) and failed only the three sandbox-only cells below.
  - Driver suite: 4157 tests, 1 failure and 1 error, the two sandbox-only cells below.
  - Nothing guard-related failed. The clone carried the patch from before my last edit.
    That edit changed one docstring and one comment in the test file (AST-equal otherwise;
    every production file is `cmp`-identical), and C4's green leg ran the final file.
- **Sandbox-only failures**, which fail on unpatched base too:
  - `test_leaf_workspace_admission…test_publisher_gh_finds_no_login_in_the_os_keyring_either`
    raises `PermissionError` on `socket(AF_UNIX)`.
  - `test_leaf_sandbox_install…test_real_installed_copy_nests`: the host's `bwrap` copy is
    not trusted in here.
  - `test_flow_slice…test_no_pdca_toml_is_clean_error_not_traceback` (rendered slice only):
    `/tmp` is read-only, so `mkdtemp` falls back into the instance, which has a `pdca.toml`.

  I re-ran the first two with the whole patch reverted in the worktree (then re-applied and
  checked with `cmp`): `FAILED (failures=1, errors=1)`, the same two. v2 showed all three
  on a base clone in this sandbox. CI's render-check has none of these limits.
- **Commit hooks** (`.pre-commit-config.yaml`: the machine-local-file filter and gitleaks
  twice; there is no formatter or linter): gitleaks `stdin --redact --ignore-gitleaks-allow`
  over every changed file and over `patch.diff` → clean. A planted token is detected (rc 1),
  so "clean" is not vacuous. No changed path matches the machine-local filter, and no
  `/home/` path is in the patch. Changed lines stay within the files' existing width (hook
  ≤ 92, test ≤ 99, as `test_guard_shim.py`).
- **External dependency:** bashwalker 0.2.1 (tree-sitter 0.27.0, tree-sitter-bash 0.25.1)
  imports from the instance `.venv` (Python 3.14.4). Nothing was missing.

## Self-refutation (forced)

- **(a) Genuine red? Yes.** With the production hunks reverted (C4 red leg), 18 of 22 tests
  fail (51 sub-failures) on verdicts and messages, and the workflow pin check fails. Against
  v2, the rejected approach, both new cells fail. Each untrusted sub-case fails on the exact
  misattribution T5 named (`'mark a PR ready or merge it' unexpectedly found`, or the
  substitution text), and the advice cell fails on the old wording. Against the mutant that
  would reopen a false allow, the `g\h` cell fails with `0 != 2`.
- **(b) Production path? Yes.** Every hook cell runs the real
  `template/.claude/hooks/builder_guard.py` as a subprocess (copies are `shutil.copy2` of
  it). The driver cell goes through the real `leaves._invoke`, and the shim cells through the
  real `guard.shim_env`. `_parser_path` only locates the runner's real bashwalker. Nothing
  stands in for the parser.
- **(c) Fixture includes the fault? Yes.** The untrusted cell's lines carry the real features
  the walker reports: the `EOF ` delimiter line bash does not end the body on, and a real
  backslash-newline. I checked both readings against real bash. The here-doc lines print and
  run no `gh`; the `g\h … \⏎` line runs `gh pr merge 5 --squash`. In the advice cell, the
  named Python really imports bashwalker through PYTHONPATH (asserted before the hook runs).
  The launcher really lacks the parser (`-I -S`), and the lookup variables are scrubbed.

## Test file

`template/tests/test_guard_parser.py` (NEW), 22 tests: `ReadsTheLine` (6), `ParserMissing`
(2), `FindsTheParser` (6), `OnlyZeroOrTwo` (3), `ShimReadsWhatGhReceives` (3),
`RecordsTheDependency` (2). `test_guard_shim.py` is untouched, as the brief asks.
