# Build notes — issue 957 / guard-reads-shell-with-bashwalker (iteration 4)

Target: eduralph/pdca-harness @ `main`, base `b968224` (the brief was planned against
`2024ac5`; `main` has moved, so some line numbers the brief cites moved too).
`path:line` citations are on the patched tree unless marked "base" or "v3".

This round starts from the iteration-3 patch (`iteration-v3/patch.diff`, which the brief's
carry-forward names and cites by line). It applied clean to the same base. I changed only
what the three `[impl]` findings ask for, plus one sentence in ADR-0024 that states the
`--approve` reading. The 21 deferred findings are the human's and I did not act on them. I
read deferred item 4 in full only because the fix for finding 3 changes its verdict (see
"Deferred item 4" below). The carry-forward text of finding 3 is cut off ("…is literal:."),
so I read its full text, with the reviewer's examples, in `iteration-v3/check-advisory-code-review.md`.

## The carry-forward, item by item

### 1. T5: a review comment that mentions `--approve` approves nothing

**What was wrong (v3).** `_forbidden` matched `--approve` as a substring of any word after
`review` (v3 `builder_guard.py:136`, `any(_APPROVE in t for t in texts[3:])`). So a `--body`
that only mentions the flag blocked an ordinary review comment, in the CLI, JSON and shim
paths. Base allowed the multiline comment only by accident: its splitter cut the line at
`\n` (base `builder_guard.py:32`). The same cut makes base **allow a real approval** whose
`--approve` comes after a multiline body. Checked against the base hook:
`gh pr review 5 --body "LGTM⏎ship it" --approve` → rc 0.

**Fix.** `_forbidden` (`template/.claude/hooks/builder_guard.py:139-147`) now blocks on a
word that **is** `--approve` after `review`, or `--approve=…`. That is pflag's `--flag=value`
form, which base's regex also blocked (`--approve=true` → 2 on base). The rule is stated at
`:55-57` and in the module docstring at `:22-23`. The ADR-0024 Consequences bullet says the
same (`docs/design/adr/0024-pinned-shell-parser-for-the-stop-guard.md:79-81`).

Verdicts, base → v3 → now (all run through the hook files):

| line | base | v3 | now |
|---|---|---|---|
| `gh pr review 5 --comment --body "Thanks.⏎I will --approve once CI is green."` | 0 | 2 | 0 |
| `gh pr review 5 --comment --body "I will --approve once CI is green."` | 2 | 2 | 0 |
| `gh pr review 5 --body "LGTM⏎ship it" --approve` | **0** | 2 | 2 |
| `gh pr review 5 --approve --body "LGTM⏎ship it"` | 2 | 2 | 2 |
| `gh pr review 5 --approve=true` / `gh pr review --approve 5` | 2 | 2 | 2 |

The second row changes today's verdict, deliberately. It is the same principle as the brief's
must-allow `gh pr comment 5 --body 'x; gh pr merge 5'` (base 2, must be 0): quoted text is not
a command, nor a flag. Criterion (2) states the rule over words ("its words are `pr review …
--approve`").

**What it does not do (unchanged from today, #898's allow-list):** the short flag
`gh pr review 5 -a` passes, as on base. `gh pr review 5 --body --approve` stays blocked
(fail-closed, as on base), although pflag would take `--approve` as the body's value.
Modelling which gh flags take a value is the allow-list's job.

**Alternative ruled out:** `t.startswith("--approve")`. It also blocks a body word that
*begins* with `--approve`, which gh reads as the value of `--body`, so it is a false block.
It gains nothing either: pflag has no long-flag abbreviations, so no other spelling approves.

**Tests** (`template/tests/test_guard_parser.py`):
- `REVIEW_COMMENT` / `REVIEW_APPROVAL` (`:54-57`);
- MUST_ALLOW `:92-93` and MUST_BLOCK `:72-74`, both in `--command` and JSON mode;
- the shim cells: the comment reaches gh with its exact argv (`:487-489`), and the approval
  after a multiline body is blocked before gh runs (`:496-502`). That cell is red on base,
  because base's shim lets it through.

### 2. The advice in the block message now clears every reason, through the shim too

**What was wrong (v3).** `_UNREADABLE_MSG` said "no line continuation, no `<<-` here-doc, the
command name written literally". That does not help when the reason is "input over 8 KiB" or
"quoted text holding a subscript with a substitution bash may evaluate". Through the shim the
model cannot change the quoting at all. I checked how wide that second reason is in
bashwalker 0.2.1. `_HIDDEN_SUBSCRIPT = r"\[.*?(?:\$\(|`|\$\{)"` (`core.py:1188`) is tested on
every `_TEXT_KINDS` node, single-quoted `raw_string` included (`:1088`, `:1373-1374`). So an
ordinary Markdown body through the shim, such as ``Fixes [#957](url): run `make install`.``,
is untrusted and blocked. Probed: `untrusted=('quoted text holding a subscript …',)`.

**Fix.** `_UNREADABLE_MSG` (`template/.claude/hooks/builder_guard.py:90-99`) still names the
walker's reason (criterion (3), and the iteration-1 finding). It now gives one rewrite that
clears any reason:
> Rewrite it so the guard can: run the `gh` command as a line of its own, on one line, with
> its name written literally, and put any long or unusual text it carries (a PR body, a
> comment) in a file passed by path, such as `--body-file <path>`.

Why that clears every reason: bashwalker's Rule 1 features and Rule 5 limits are properties of
the line's text, meaning its length, a continuation, a here-doc or quoted text, or of a command
word that is not literal. A `gh` line on its own, with a literal name and its text moved into a
file, has none of them. Through the shim the model cannot change the quoting, but it can move
the text into a file. The comment at `:90-92` and the docstring at `:27-29` say so.

**Alternative ruled out: advice per reason** (the finding's other option). bashwalker 0.2.1
emits 58 literal `untrusted` strings, 2 computed ones and 7 `ParseRefused` texts (counted with
`grep` in the installed `core.py`). A table keyed on those strings couples the hook to the
wording of one release, so it would move with every pin bump, and it still needs a general
fallback. The general advice is that fallback, and it works for all of them.

**Tests:**
- The 8 KiB cell now asserts `--body-file` too (`test_guard_parser.py:245`), as the finding
  asks. So do the continuation and not-literal cells in the same loop.
- A new shim cell **follows** the advice (`:504-522`). A 9000-character body and a Markdown
  body with `[…]` and a backtick, sent through the real `guard.shim_env`, give rc 2. Stderr
  names the reason and `--body-file`, and gh does not run. Then the same text goes in a file
  passed with `--body-file <path>`, and the fake gh runs with exactly that argv. The cell is
  red on base, because base's shim lets both bodies through.

### 3. "The command word is not literal" is decided on the walker's command word

**What was wrong (v3).** v3 `builder_guard.py:169-172` tested `command[0].literal` *after*
`_command()` had stripped the wrappers. So in `timeout "$T" gh pr view 5` it tested `"$T"`,
which is the wrapper's duration, not a command word. That blocked lines base allows.

**Fix (the reviewer's).** `_judge` (`template/.claude/hooks/builder_guard.py:179-188`) adds the
"not literal" reason when `head` itself is not literal. `head` is `bashwalker.command_head`:
`command` / `builtin` looked through, and the reserved word `time` too. `_command()` is used
only for `_forbidden`. The docstring at `:24-26` names `bashwalker.command_head`. The ADR's
"a command word that is not literal" already reads this way.

| line | base | v3 | now |
|---|---|---|---|
| `timeout "$T" gh pr view 5` | 0 | 2 | 0 |
| `env "$X" gh pr list` | 0 | 2 | 0 |
| `timeout 30 "$TOOL" --flag; gh issue list` | 0 | 2 | 0 |
| `timeout 30 $(which gh) pr merge 5` | 0 | 2 | **0** |
| `$(which gh) pr view 5` (brief must-block) | 0 | 2 | 2 |

**The fourth row is a consequence, and I kept it.** To the walker the command word is
`timeout` (literal). `$(which gh)` after it is the command `timeout` runs, but nothing short of
`timeout`'s option grammar tells that apart from `timeout "$T" gh …`, where the word after the
wrapper is a duration. `_command()` can skip only *numeric* wrapper arguments, as today's
`_strip_wrappers` did (base `:55-62`). Telling a wrapper's arguments from its command is the
per-wrapper grammar the brief leaves to #898 (`nice -n 10 gh …`, `timeout -s KILL 30 gh …`,
`env FOO=1 gh …` pass today and stay). The verdict equals base's. I pinned it in UNCHANGED
(`test_guard_parser.py:110`, "the walker's command word is `timeout`") so a reviewer sees it is
deliberate and not a slip.

**Alternative ruled out:** keep v3's post-wrapper test but fire only when that word holds a
substitution. It is the same defect, narrowed. `timeout $(cat t) gh issue list` (base 0)
would be blocked for its *duration*. It also invents a rule the brief does not state, and
criterion (3) speaks of "any invocation's command word", the walker's.

**Tests:** MUST_ALLOW `:94-98` (the reviewer's three lines, the cell the finding asks for),
and UNCHANGED `:110`.

### Deferred item 4 — its example is now blocked, as a side effect of item 3

Item 4 (P3, the human's): `g\⏎h pr merge 5` passes, because v3 skipped `_forbidden` whenever
the command word was not literal (the `elif`, v3 `:173`), and its raw text names no `gh`. With
item 3's restructure, `_forbidden` runs on the words of every command whose `head` exists,
literal or not (`builder_guard.py:187`). So a command word that the walker reads as `gh`
breaks the rule even when it is not literal:

| line | base | v3 | now | message |
|---|---|---|---|---|
| `g$''h pr merge 5` (trusted; words `gh pr merge 5`, head not literal) | 0 | 0 | 2 | `_BLOCK_MSG`: bash does run `gh pr merge 5` |
| `g\⏎h pr merge 5` (item 4; untrusted) | 0 | 0 | 2 | the walker's reasons only, via `breaks_rule` |

`_forbidden` compares exact texts (`gh`, `pr`, `merge`…), so only a line whose *reading* breaks
a rule is affected. Every allowed case in the brief keeps its verdict (the suite proves it).
Tests: MUST_BLOCK `:75` and the untrusted-reading cell `:274`.

**What stays open for the human in item 4:** whether "names `gh`" should read the walker's
words for lines that break *no* rule. `g\⏎h pr view 5` is still allowed. So is
`$(echo g)h pr merge 5`, whose command word text is `$(echo g)h`, not `gh`; base allows it
too, and it is the variable and substitution territory of #898.

## The whole change (as v3 except as above)

- **Dependency + ADR (criterion 1):** `template/pyproject.toml.jinja:15`
  `dependencies = ["bashwalker==0.2.1"]`. The new ADR is
  `docs/design/adr/0024-pinned-shell-parser-for-the-stop-guard.md` (`status: Accepted`
  `:4`, `decided: 2026-11-14` `:5`, `supersedes: 0008` `:6`). It is **0024, not 0022**,
  because 0022 and 0023 already exist on this base.
  - ADR-0008 gets the stamp only (`:4-5`, `status: Superseded`, `superseded-by: 0024`); its
    body is unchanged.
  - The index rows are at `docs/design/adr/README.md:64` and `:80`.
  - The same statement is in `README.md:49-55`, `template/src/pdca_harness/config.py:4-6`,
    `template/README.md.jinja:20-23`, `template/scripts/size-calibrate:365-366`,
    `docs/design/architecture/02-constraints.md:17`, `docs/04-do.md:36-38` and
    `docs/10-upgrading-an-instance.md:92-95`.
  - **For the human:** the ADR README says only a maintainer makes the Accepted edit. I
    wrote `Accepted` because the brief records the maintainer's 2026-11-14 decision. Flip
    0024 and its row to `Proposed` if you want to accept it separately.
- **Reading (criterion 2):** `_judge` (`builder_guard.py:166-200`), `_command` (`:126-136`,
  the wrappers and their numeric arguments after `bashwalker.command_head`), `_forbidden`
  (`:139-147`), and `_substituted_gh_pr` (`:150-155`, the per-word substitution rule).
- **Fail closed for gh (criterion 3):** `_unreadable` (`:158-163`), `_NAMES_GH` (`:71`),
  `_UNREADABLE_MSG` (`:90-99`), `_NOT_LITERAL` (`:100`). An untrusted walk names only the
  walker's reasons (`:191-196`, from the iteration-2 round).
- **Missing parser, and only exit codes 0 and 2 (criterion 4):** `_parser`, `_without_parser`
  (`:252-265`), `_stdin_command` (`:278-286`, non-object JSON → 0), `_run`, and `os._exit`
  after an explicit flush. The file compiles as Python 3.8.
- **Discovery (criterion 5):** `_instance_python` (`:212-226`) and `_rerun` (`:229-249`): one
  re-run, isolated with `-I` (`:239`), marked by `PDCA_GUARD_RERUN`, bounded at 30 s. The
  driver side is `guard.with_guard_python` (`template/src/pdca_harness/guard.py:101-119`),
  applied in `leaves._invoke` at `template/src/pdca_harness/leaves.py:899` (the brief's
  `:583`).
- **Shim (criterion 6):** each argument is single-quoted in POSIX `sh`
  (`template/src/pdca_harness/guard.py:40-60`, line `:58`). Base was `:35` `"gh $*"`.
- **Outside the scope list, deliberately (from v2):** `.github/workflows/render-check.yml:45`
  installs the pin, and `tests/test_workflows.py:105` keeps it equal to the template pin.
  `docs/08-command-reference.md:518` documents the new export.

## The hook file and the "sensitive file" note

Claude Code refuses in-place edits of `.claude/hooks/*`, so I followed the route the brief
accepts, with one difference. I edited a draft at `$PDCA_WORKTREE/.cache/scratch-957/builder_guard.py`
(git-ignored: `/.cache/` at `.gitignore:11`) and copied it into
`template/.claude/hooks/builder_guard.py` with `cp`, rather than appending a hand-made
`diff -u` hunk. I built `patch.diff` from a throwaway index with the 18 changed files named one
by one, so no sandbox placeholder can enter it. I then applied it to base `b968224` in a second
throwaway index: `git apply --cached --check` was clean. In that index,
`git show :template/.claude/hooks/builder_guard.py` is **byte-for-byte identical to the
draft** (`cmp`), and every other file the patch yields is byte-identical to the worktree. After
each C4 run, the gate's restore trap left the hook `cmp`-equal to the draft and the tree equal
to base + patch.

## Verification (the project's own runners, each under `timeout`)

- **C4** (`engine/scripts/run-verify.sh`, cwd = instance root, `PDCA_BUNDLE` = my output dir,
  on the final `patch.diff`): `PDCA-EVIDENCE: C4 PASS`.
  - Green leg: `test_guard_parser` 23 tests OK, `test_workflows` 4 OK.
  - Red leg: `test_guard_parser` `FAILED (failures=62)`, with 20 of 23 tests failing, and
    `test_workflows` `FAILED (failures=1)`. There is no `_FailedTest` and 0 `ERROR`, so every
    red is a verdict, message or content assertion.
  - Green on both legs, as the brief predicts for the over-block guards: UNCHANGED (base's
    verdicts by definition), non-`gh` lines with no parser, and the 3.8 syntax check.
  - The brief says C4 does not revert `docs/*` or `*.md`. On this base it does: its revert
    excludes only tests (`run-verify.sh`, `EXCLUDES`). So the ADR content cell is red on the
    red leg too, as an assertion (`0 != 1 : exactly one ADR supersedes 0008`).
- **Against the v3 hook, the rejected approach** (rebuilt from `iteration-v3/patch.diff` in a
  throwaway index, swapped in, then restored and checked with `cmp`): 21 sub-failures. Each is
  one of the three findings or the two `g…h` rows:
  - `timeout "$T"…`, `env "$X"…` and `timeout 30 "$TOOL"…` give `2 != 0`;
  - the review comments give `2 != 0` in CLI, JSON and shim mode;
  - `'--body-file' not found` for the 8 KiB, continuation, not-literal and both shim bodies;
  - `timeout 30 $(which gh)…` gives `2 != 0`;
  - `g$''h…` and `g\⏎h…` give `0 != 2`.
- **C5** (`run-prod-path.py`): `1 added driver-suite test(s) import the production package
  'pdca_harness'`.
- **T2** (`run-docs-check.sh`): docs lint clean; site render and link audit clean.
- **Offline driver suite** (T3's driver half, run on the worktree at base + patch): 4158 tests,
  `failures=1, errors=1, skipped=19`. These are the two sandbox-only cells v3 recorded. I re-ran
  both on a clean clone of unpatched base `b968224`, and they fail identically there:
  - `test_leaf_workspace_admission…test_publisher_gh_finds_no_login_in_the_os_keyring_either`:
    `PermissionError` on `socket(AF_UNIX)`;
  - `test_leaf_sandbox_install…test_real_installed_copy_nests`: the host's `bwrap` copy is not
    trusted in here.

  That run also covers every suite that runs the hook or the shim: `test_guard_shim` (all of
  it), `test_driver_slice` (`BuilderGuard`), `test_builder_sandbox_claude`, `test_do_confine`,
  `test_leaf_*` and `test_publish_slice`.
- **Root suite** (T3's root half), run as `discover -s tests` on a clean `--shared` clone at
  base + `patch.diff` inside the git-ignored scratch dir, with the cwd outside the clone. That
  keeps this sandbox's placeholder files out of the tree the render tests copy. Result: 62
  tests, 1 failure, `test_render_then_slice`.
  - Its rendered instance ran its whole suite: 4158 tests, this round's cells included, under
    the gate's interpreter, with the hook shipped (`ship_merge_guard` default `true`,
    `copier.yml:237-240`). It failed only three sandbox cells: the two above and
    `test_flow_slice…test_no_pdca_toml_is_clean_error_not_traceback` (rendered only).
  - The same render test on a clone of **unpatched base** fails the same three cells (4135
    tests; the 23 more on the patched run are `test_guard_parser`).
  - Nothing guard-related failed. CI's render-check has none of these sandbox limits, and it
    installs the pin (`.github/workflows/render-check.yml:45`).
  - The instance's own CI does `pip install -e .`
    (`template/.github/workflows/check-gates.yml.jinja:30`), which pulls in the dependency.
- **Commit hooks** (`.pre-commit-config.yaml`: the machine-local-file filter and gitleaks twice;
  there is no formatter or linter):
  - `gitleaks stdin --no-banner --redact --ignore-gitleaks-allow` over every changed file and
    over `patch.diff`: clean. A planted token is detected (rc 1), so "clean" is not vacuous.
  - No changed path matches the machine-local filter, and there is no `/home/` path in the
    patch.
  - Changed lines stay within the files' existing width: the hook ≤ 92 columns, the test ≤ 99
    (as `test_guard_shim.py`).
- **External dependency:** bashwalker 0.2.1 (tree-sitter 0.27.0, tree-sitter-bash 0.25.1)
  imports from the instance `.venv` (Python 3.14.4). Nothing was missing.

## Self-refutation (forced)

- **(a) Genuine red? Yes.** With the production hunks reverted (the C4 red leg), 20 of 23 tests
  fail (62 sub-failures) on verdicts, messages and content, and the workflow pin check fails.
  The new cells of this round are red on base too:
  - `REVIEW_APPROVAL` (base allows it);
  - the shim approval (base runs gh);
  - both shim bodies (base runs gh);
  - `g$''h` and `g\⏎h` (base allows them);
  - the 8 KiB advice (base does not block the line).

  Against v3, the rejected approach, the cells for all three findings fail, each on the exact
  defect the finding names (above). The new must-allow cells (the review comments and the
  wrapper lines) are green on base. They are over-block guards that bind against v3, as the
  findings ask: the finding is a v3 regression against base.
- **(b) Production path? Yes.** Every hook cell runs the real
  `template/.claude/hooks/builder_guard.py` as a subprocess (copies are `shutil.copy2` of it).
  The shim cells go through the real `guard.shim_env` and the real POSIX-`sh` shim it writes.
  The driver cell goes through the real `leaves._invoke`. The parser is the real bashwalker
  from the runner's interpreter; nothing stands in for it.
- **(c) Fixture includes the fault? Yes.**
  - The review cells carry the flag text inside a real multiline `--body` word, and the
    approval carries the real flag after one; both go through the CLI, JSON and shim paths.
  - The advice cell sends a real 9000-character body and a real Markdown body through the
    real shim. Its quoting makes the walker refuse or distrust the line (asserted through the
    reason in stderr). Then it follows the advice and asserts that gh receives exactly
    `--body-file <path>`.
  - The wrapper cells put a real variable in the wrapper-argument position the finding
    names.

## Test file

`template/tests/test_guard_parser.py` (NEW), 23 tests:
- `ReadsTheLine` (6);
- `ParserMissing` (2);
- `FindsTheParser` (6);
- `OnlyZeroOrTwo` (3);
- `ShimReadsWhatGhReceives` (4: one more this round);
- `RecordsTheDependency` (2).

`test_guard_shim.py` is untouched, as the brief asks.
