# Result — issue 898 / stop-guard-gh-allow-list

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: The STOP guard blocks three `gh` spellings and nothing else: `BLOCKED` at `template/.claude/hooks/builder_guard.py:47-51` is `gh pr ready`, `gh pr merge` and `gh pr review … --approve`. #957 gave the hook its parser but kept these rules. On #957's result (`46497ee`, folded as `b0251be`) the hook exits 0 for `gh secret set X`, `gh -X PUT api repos/o/r/pulls/5/merge`, `gh pr create --title x` (a non-draft PR), `gh workflow run x.yml`, `bash -c 'gh pr merge 5'`, `gh auth token` and `gh auth status -t` (both print the token), and `gh pr comment 5 --delete-last --yes`. It also blocks harmless calls: any `gh pr` line with a substitution (`:57-58`, `:105-114`), so the usual `gh pr create --draft --title x --body "$(cat <<'EOF' … EOF)"` exits 2. The `gh` PATH shim for non-claude leaves (`template/src/pdca_harness/guard.py:31-37`) asks for its verdict on the flattened text `"gh $*"` (`:35`), so quoting is lost, and it runs the real `gh` on ANY exit 0. Given the unknown flag `--argv`, the hook reads no JSON from stdin and returns 0 (`:206-226`). Both the builder and the publisher carry this hook. Neither needs more from `gh` than reads, comments and a draft PR.
- Success criterion: `builder_guard.py` exits 2 for every `gh` command outside the allow-list below and 0 for every one on it, in three modes with one rule source: stdin JSON (the claude PreToolUse hook), `--command "<line>"`, and a NEW `--argv gh <arg>…` mode that judges already-split words with no shell reading. Text modes read the line through bashwalker, and #957's missing-parser behaviour stays as it is, in `--argv` mode too: a launching Python without bashwalker re-runs the hook once with the words passed on as a list, never joined into a line, and with no parser in reach a `gh` call exits 2 with #957's install message and no allow answer, reads included. Every block message, the shim's own included, begins `Blocked by the builder STOP discipline`; which block gets which text is under **Block messages** in Cases. An allow answer is printed on stdout in `--argv` mode ONLY; an allowed call in the text modes exits 0 with EMPTY stdout (Claude Code parses it). The `gh` shim asks for its verdict with `"$@"` through `--argv`, gives the hook a closed stdin, and runs the real `gh` ONLY on the positive allow answer, so an older hook fails closed. **Command word:** a command is `gh` when its basename, lower-cased and without a trailing `.exe`, is `gh` (`GH`, `gh.exe`, `/usr/bin/gh`). **The `gh` allow-list:** (a) `pr create` only with `--draft`, `-d` or `--draft=true` (any other spelling of the draft flag blocks, `--draft=false` and bundles included), no operand, and only these flags: value-taking `-a/--assignee`, `--attach`, `-B/--base`, `-b/--body`, `-F/--body-file`, `-H/--head`, `-l/--label`, `-m/--milestone`, `-p/--project`, `-R/--repo`, `-r/--reviewer`, `-T/--template`, `-t/--title`; boolean `-d/--draft`, `--dry-run`, `-f/--fill`, `--fill-first`, `--fill-verbose`, `--no-maintainer-edit`. `--recover`, `-e/--editor`, `-w/--web`, `--help` and any unknown flag block. A word taken as a flag's value never counts as `--draft`. (b) `pr comment` and `issue comment` only with `-b/--body`, `-F/--body-file` and `-R/--repo` plus operands; every other flag blocks (`--edit-last`, `--delete-last`, `--create-if-none`, `--yes`, `--editor`, `--web`, `--attach`, `--help`, unknown ones). (c) `pr view|list|checks|diff|status`, `issue view|list|status`, `repo view`, `run view|list|watch`, `search …`, `release view|list`, `label list`, `help …`: any literal flags. (d) `api` with no method flag or a GET one in any spelling and case, and none of `-f`, `-F`, `--field`, `--raw-field`, `--input`, `--verbose` in any spelling. (e) `auth status` bare or with `-h/--hostname <v>` and `-a/--active` (`=true|false`) only. (f) bare `gh`, `gh --version`, `gh --help`, as literal words. Before the verb only `-R <v>`, `--repo <v>`, `--repo=<v>` and `--help` are accepted. Everything else is blocked. **Expansions (text modes):** an expansion in a `gh` command blocks, except in the value of `--title`/`-t`/`--body`/`-b` (separate word or `=`-attached) on `pr create`, `pr comment` and `issue comment`, when that value is ONE double-quoted string made only of literal text, `$NAME`, `${NAME}` (NAME = letter or `_`, then letters, digits, `_`), `$(…)` and backticks, in any number and order. Every other form in a text value blocks: `${X:-…}` and any other `${…}` operator, `${A[0]}`, `${!X}`, `$1`, `$*`, `$@`, `$((…))`, an unquoted or partly quoted value. That block's message names `--body-file`. Commands inside `$(…)` / backticks are judged on their own; here-doc bodies with a quoted delimiter are text. **Look-through (closed set):** every command bashwalker reports (compound lines, substitutions, functions), `command` / `builtin`, leading assignments and redirections, the wrappers `timeout`, `time`, `nice`, `nohup`, `stdbuf`, `env`, `setsid`, `ionice`, `exec` with their options, the `-c` string of `sh`/`bash`/`dash`/`zsh`/`ksh` and the words of `eval` (walked again), the code word of `trap` (literal: walked again as `eval` is; not literal: blocked when the line names `gh`), and `alias` (NEVER walked: any `alias` on a line that names `gh` is blocked). What the hook cannot read (an unknown wrapper option, an unknown `--long` shell option, a code word that is not literal, a line bashwalker refuses or distrusts) is blocked when the line names `gh`. `git` is NOT judged (#962). Demonstrable by C4-verify on the patch alone.
- Repo + branch target: eduralph/pdca-harness @ main
- Scope (one logical fix) / out of scope: replace the hook's three patterns with the allow-list, the expansion rule and the look-through set of the Success criterion, in all three modes; make the shim use `--argv` with `"$@"`, a closed stdin and the positive allow answer, keeping the unchanged-env result when the hook file or `gh` is missing. Update every passage that says what the guard blocks. v8 already edited all of them except the two marked NEW; line numbers here are on `b0251be`: hook docstring (`builder_guard.py:1-35`), `guard.py` docstring and shim comment (`:1-19`, `:31-37`), `template/AGENTS.md.jinja:12-16`, `template/CLAUDE.md.jinja:41-44`, `docs/04-do.md:33-35`, `docs/05-check.md:1541-1546`, `docs/09-configuration-reference.md:198`, `docs/design/architecture/08-crosscutting-concepts.md:99-103`, `template/.claude/agents/publisher.md.jinja:17-19`, `template/README.md.jinja:159-161`, `template/docs/INTEGRATION.md.jinja:70-77`, `:86`, `:127`, `:143`, `template/docs/fork-discipline.md.jinja:81-83`, `template/pdca.toml.jinja` (the publisher and family comments, `:776-778` and `:796-808`), `template/PCDA/quality-cycle/08-glossary.md:360-362`, `template/PCDA/quality-cycle/05-repository-integration.md:235`, NEW `template/PCDA/quality-cycle/03-cycle-automation.md:145` and NEW `template/PCDA/quality-cycle/06-quality-cycle-guidelines.md:168` (both describe the old three patterns and the operator splitting, and say the block "can't be smuggled past", which the stated limits contradict). Each passage names the allow-list in short form, says `git` is not judged and protected branches are the host's job, and gives the stated limits in short form or links to architecture §8.6. The FULL list of limits is required in two places only: the hook docstring and architecture §8.6. / **Out of scope:** any `git` rule or shim (#962); judging environment variables (#1246); how the parser is found, the missing-parser behaviour, and always judging in an isolated child (#957, #1244); a bashwalker change or pin bump; any `leaves.py` change; giving the claude leaf the shim; a `glab` shim; `template/agents/*.md.jinja` role bodies; `docs/04-do.md:1280` and `:1332`, `docs/publishing/tools/test_docs_permission_mode.py:53` and `template/tests/test_builder_sandbox_claude.py:109` (they stay true and unedited, because the message prefix is kept); ADR texts; a `release/*` backport.

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: likely-fix
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix: pass — C4 PASS — red without the fix, green with it
- C5 added test exercises production, not a copy: pass — patch adds no new test file — nothing to assert

## 4. Conformance (Check — stack)
- T1 Structure: none — (no gate configured)
- T2 shape: docs lint + site render link audit: pass — docs lint clean, site render + link audit clean
- T2 host CI parity: target docs-check.yml on the pushed tree: pass — host CI parity on the patched tree — docs lint clean, site render + link audit clean
- T3 runtime: render/update-compat + offline driver suites: pass — root suite OK, driver suite OK
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

Review #898’s `gh` allow-list for the builder and publisher STOP guard, including the shared hook and PATH shim.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines the permitted reads, comments and draft creation, pins the three caller contracts and identifies the folded parser prerequisite, so the intended behavior is testable offline (`brief.md:14`, `brief.md:19`, `brief.md:37`). |
| C2 Reproduction (red pre-fix) | PASS | With the production patch stashed and the revised tests retained, the parser and shim suites failed 26 and 272 assertions respectively, reproducing the base’s verdict errors (`reviewer-red-parser.log:391`, `reviewer-red-shim.log:3363`). |
| C3 Change | PASS | The changes stay within the hook, shim, tests and STOP documentation. The shim requires both a successful exit and an explicit allow answer before handing off to `gh` (`template/src/pdca_harness/guard.py:54`). |
| C4 Verification (red→green) | PASS | Restoring the production patch moved both suites to green with pinned bashwalker 0.2.1, with 35 parser tests and 19 shim tests passing locally, matching the frozen run (`reviewer-green-parser.log:5`, `reviewer-green-shim.log:9`, `gate-logs/C4-verify.log:3780`). |
| C5 Causal adequacy | PASS | Both leaf entry points exercise the production allow-list, and the shim tests cover exact argument delivery and withholding execution on an absent verdict (`template/.claude/hooks/builder_guard.py:593`, `template/tests/test_guard_shim.py:528`, `template/tests/test_guard_shim.py:543`). |
| T1 Structure | PASS | One deterministic rule source serves both modes and the shim consumes its verdict, keeping policy consistent across vendors (`template/.claude/hooks/builder_guard.py:397`, `template/.claude/hooks/builder_guard.py:593`, `template/src/pdca_harness/guard.py:54`). |
| T2 Shape | PASS | Local lint, the 80-page render and internal-link audit, and all six docs-check unit tests passed, consistent with both frozen docs gates (`.github/workflows/docs-check.yml:41`, `gate-logs/T2-docs.log:16`, `gate-logs/host-ci-docs.log:15`). |
| T3 Runtime | PASS | All four existing BuilderGuard cells passed locally. The frozen full run records 62 root tests and 4,183 offline driver tests with five skips and zero failures (`template/tests/test_driver_slice.py:2654`, `gate-logs/T3-suite.log:95`, `gate-logs/T3-suite.log:3893`). |
| T4 Contribution | N/A | Contribution artifacts are drafted after Check and the substantive audit runs at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Make the block message follow the expansion the parser found. An ordinary variable beside escaped substitution text currently gets the command-substitution message, which misdirects the caller (`template/.claude/hooks/builder_guard.py:349`, `template/.claude/hooks/builder_guard.py:364`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm this safeguard fits the intended builder and publisher workflow and that host controls enforce STOP wherever the hook or shim has documented coverage limits (`docs/design/architecture/08-crosscutting-concepts.md:121`). |

The T5 probe passed `gh pr view "$N-\$(example)"` as text to the hook. It exited 2 with the command-substitution message. Bashwalker reported one invocation, with a nonliteral variable part and literal trailing text. The block is correct and the diagnostic is wrong under the brief’s message rule (`brief.md:25`).

The target’s disposable base identifies folded `b0251be`, and the restored patch passed the reverse-apply check. The parser prerequisite was exercised, including the child-interpreter tests (`template/tests/test_guard_shim.py:407`). Its upstream [PR #1245](https://github.com/eduralph/pdca-harness/pull/1245) remains open, so the brief’s publish ordering still applies (`brief.md:19`). The frozen C5 scanner only reports that the patch adds no test file. The production-path verdict comes from reviewing and rerunning the modified suites (`gate-logs/C5-prod-path.log:10`).

For prior art, I queried commit history by each of the 20 changed paths through #957’s `46497ee` and compared those paths against all 14 closed-unmerged PR file lists. [#1088](https://github.com/eduralph/pdca-harness/pull/1088) was the only rejected overlap on the hook, shim or guard-test paths. It backported confinement work. The remaining overlaps concern workflow or configuration docs. I found no prior implementation of this allow-list (`brief.md:40`).

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Advisory review — adversary — NOT COMPLETED

<!-- pdca:leaf-status human-empty -->

Failure class: **substantive — needs a human.** The leaf ran but did not yield a usable verdict; do not assume an infra blip. See `check-advisory-adversary.error.log` in this bundle for the captured error.

- NEEDS-HUMAN — advisory leaf 'adversary' did not produce findings (leaf failed: Command '['systemd-run', '--user', '--scope', '--quiet', '--collect', '--property', 'MemoryMax=16G', '--property', 'MemorySwapMax=0', '--property', 'ManagedOOMMemoryPressure=kill', '--', 'claude', '-p', '--agent', 'adversary', '--permission-mode', 'acceptEdits', '--allowedTools', 'Read,Bash,Grep,Glob', '--model', 'opus', '--effort', 'xhigh', '--setting-sources', 'project', '--output-format', 'stream-json', '--verbose']' died with <Signals.SIGKILL: 9>.); re-run it or adjudicate by hand.

### Advisory — code-review

# Advisory code review — issue 898 / stop-guard-gh-allow-list

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. I
grounded every line cited here on `$PDCA_TARGET` (the patched tree). I could not run the hook
myself: no Python in reach of this sandbox has `bashwalker`, and I did not search other
checkouts for one. Runtime behaviour is therefore taken from the frozen gate logs:
`gate-logs/C4-verify.log` shows the green leg OK at 35 + 19 tests and the red leg failing on
verdicts; `gate-logs/T3-suite.log` shows 4183 tests OK.

**Verdict: no correctness defect found, and no NEEDS-HUMAN item.** What I traced:

- Hook `--argv` mode is fail-closed end to end: `template/.claude/hooks/builder_guard.py:700-702`
  takes the words as given, `:599-600` judges them as literal words with `names_gh=True`, and
  `:619` blocks any missing-parser case because the joined words always hold `gh`. The re-run
  passes the words on as a JSON list (`:669-670`, read back at `:713-716`), never joined. Only
  the parent prints the allow answer, and only in `--argv` mode (`:743-745`). An empty `--argv`
  returns 0 with no answer (`:731-732`), which the shim treats as a block.
- Shim, `template/src/pdca_harness/guard.py:54-55`: `$?` inside `[ … ]` is the exit status of
  the `verdict=$(…)` assignment, and command substitution strips the trailing newline. So the
  real `gh` runs only on exit 0 together with the exact answer, and stdin is closed. This is
  correct POSIX sh.
- The pflag emulation (`builder_guard.py:263-310`) matches pflag on the cases that matter:
  - a value-taking flag takes the next word even when it starts with `-`;
  - `-X=GET` and `-XPUT` bundles are read correctly;
  - after `--` every word is an operand.
  
  `_pr_create` (`:369-377`) blocks bundles that contain `d`, operands, `--draft=false` and
  unknown flags. `_api` (`:380-386`) compares the method in upper case and blocks a `--method=`
  with no value.
- Expansion rule: `_expansions` (`:349-366`) checks every word of the call, pre-verb
  `--repo=$R` included. A refused text value returns `_EXPANSION_MSG`, which names
  `--body-file`, before the `_SUBST_MSG` check runs, which is Block-messages rule (4).
  `_SUBST_MSG` is reached only for `pr` sub-verbs on the list, because `_gh` (`:424-425`)
  returns earlier for every other sub-verb. In `_text_value` (`:337-346`), the
  `opening.end_byte - len(opening.type)` offset handles the leading blanks that the `$`/`${`
  token absorbs. Arithmetic, `${…}` operators and positional parameters fail the fullmatch.
- Look-through:
  - `_after_options` (`:434-468`) gives up on unknown options and on non-literal words before
    the command.
  - `_code` (`:471-497`) treats an unknown `--long` shell option as unreadable, while
    `--rcfile` / `--init-file` take their value. It handles `trap --` and `eval --`.
  - `alias` is never walked (`:533`).
  - The command word is lower-cased and `.exe` is stripped (`:519-520`), while `_GH_WORD`
    stays case-sensitive (`:244`), as the brief requires.
- No rubric defect class applies. The change touches no bundle, branch, tracker, lock or
  workflow state. The new code parses shell, not Markdown. The test changes stay inside the
  two guard suites that T3 runs. Template and docs move together: the `pdca.toml.jinja`
  comments and the `docs/` passages are both updated.

Notes below P3; none needs action. I list them so a later round does not raise them again:

- `template/src/pdca_harness/guard.py:44` repeats the hook's `_ALLOW` literal
  (`builder_guard.py:160`) instead of reusing it. The hook is not importable as a module, so
  the copy is reasonable. If the two drift apart, the shim fails closed, and the ShimEnv
  draft pass-through cell (`template/tests/test_guard_shim.py:473-486`) would go red. No change
  is needed.
- `template/src/pdca_harness/guard.py:56`: when the hook blocks, the user sees two
  `Blocked by the builder STOP discipline` lines, the hook's reason and then the shim's
  "did not allow it". This is cosmetic, and the second line is the only message when the hook
  is too old or crashes, so it is worth keeping.
- `builder_guard.py:223` with `:456-459`: `env -S 'gh pr merge 5'` gives an empty command
  after the options and passes. The brief lists `env -S` as a stated limit (Cases → Stated
  limits), so I am not raising it as a finding.
- Efficiency: one `gh` line can be parsed up to four or five times by bashwalker (`walk`,
  `_with_dashes`, an optional second `walk`, `_unread_substitution`, and one `parse_source`
  per text value). Lines are capped at 8 KiB and the hook runs once per tool call, so the cost
  is negligible. Simplifying this is not worth the risk.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] T5 Judgment — Make the block message follow the expansion the parser found. An ordinary variable beside escaped substitution text currently gets the command-substitution message, which misdirects the caller (`template/.claude/hooks/builder_guard.py:349`, `template/.claude/hooks/builder_guard.py:364`).
- [x] Validation — fitness-to-purpose — Confirm this safeguard fits the intended builder and publisher workflow and that host controls enforce STOP wherever the hook or shim has documented coverage limits (`docs/design/architecture/08-crosscutting-concepts.md:121`).
- [x] leaf produced no usable verdict (needs a human) — advisory leaf 'adversary' did not produce findings (leaf failed: Command '['systemd-run', '--user', '--scope', '--quiet', '--collect', '--property', 'MemoryMax=16G', '--property', 'MemorySwapMax=0', '--property', 'ManagedOOMMemoryPressure=kill', '--', 'claude', '-p', '--agent', 'adversary', '--permission-mode', 'acceptEdits', '--allowedTools', 'Read,Bash,Grep,Glob', '--model', 'opus', '--effort', 'xhigh', '--setting-sources', 'project', '--output-format', 'stream-json', '--verbose']' died with <Signals.SIGKILL: 9>.); re-run it or adjudicate by hand.
- [x] **The criterion pins `STOP discipline`, but the repo pins the longer prefix `Blocked by the builder STOP discipline`.** The brief only says "A blocked call's stderr contains `STOP discipline`". These places require more:
- [x] **The frozen `test_guard_parser.py` pins exact old messages, but the criterion does not.** The brief says "Nothing else in that file changes" apart from rows `:85`, `:87` and `:91`. The other `UNCHANGED` rows (`test_guard_parser.py:78-93`) pin full stderr byte for byte, in both modes (`:250`, `:263`):
- [x] **Two passages that describe what the guard blocks are missing from Scope.** Scope says "Update every passage that says what the guard blocks" and then gives a closed list. Two passages describe the old three-pattern design in detail and are not on it:
- [x] **`--argv` with no parser in reach is not specified, so a reviewer cannot test it.** The criterion says "Text modes read the line through bashwalker, and #957's missing-parser behaviour stays as it is", and calls `--argv` the mode with "no shell reading". It does not say what `--argv` does when the launching Python lacks bashwalker:
- [x] **`gh pr comment` / `gh issue comment` are allowed (`:76-77`).** On a host with comment-command merge bots (Prow `/approve`, bors `r+`, Mergify `queue`), `gh pr comment 5 --body '/merge'` (exit 0) is a merge path. That goes against the invariant "nothing else that lands work on a base branch". This is fine for `eduralph/pdca-harness` today, but it is a fitness question for every instance.
- [x] **The existing fake `gh` cannot show that an argument arrived as ONE argument.** The brief says "Shim cells use the fake `gh` already in `ShimEnv` (`:72-80`)" and expects "the fake `gh` receives `a; gh pr merge 5` as ONE argument". It also says to assert on "the fake `gh`'s recorded argv". But that fake is `echo "$@" >> marker` (`template/tests/test_guard_shim.py:76`, and the same at `:134`). It joins all arguments with spaces, so `a; gh pr merge 5` as one argument and as four arguments write the same line. To make the cell testable, the fake has to change, for example to `printf '%s\n' "$@"`. That change breaks the substring assertions at `:98` (`"pr create --draft"`) and `:161`, and the brief says `DoBuildWiring` "stays green" with only one probe line added. The brief should allow, or require, a fake that records argv precisely, and say how `:98`/`:161` change. Otherwise Do will either write an assertion that cannot fail or edit lines the brief says are frozen. A smaller point: the `DoBuildWiring` probe `gh pr comment 5 --body 'x; y'` passes on today's code too (the flattened text splits into `gh pr comment 5 --body x` and `y`, and both pass), so it is a smoke line and not a red cell.
- [x] **The closing keyword will close #898 while its body still asks for the `git` half.** `notes.json` has `"comments":[]`. The scope-narrowing annotation the brief cites (`issues/898#issuecomment-6823011115`, "the issue body itself is unchanged") is not in the tracker record given to Plan, so I cannot check it. The issue body's success criterion still requires the `git push` allow-grammar, a `git` shim and `PDCA_PROTECTED_BRANCHES`. The publisher writes a closing `Fixes #<id>` trailer (`leaves.py:4649-4651`), so merging this leg auto-closes #898. The `git` half would then be left untracked: the brief's out-of-scope line says it is "to be split off only if still needed after host protection", and there is no follow-up id. Before publishing, the human should decide between a non-closing reference and filing the `git` follow-up first.
- [x] **"Difficulty: medium" and "keep the hook small" do not fit the look-through set the brief requires.** The text modes must parse quotes, `#` comments, heredoc bodies treated as text, nested `$(…)`/backticks, `sh|bash|dash|zsh|ksh -c` including combined flags like `-lc`, `eval`, path-form command words, and per-wrapper option grammars (`timeout -k 5 60`, `nice -n`, `env -i/-u`, `stdbuf`, `ionice`, `setsid`, `command`, `exec`). That is a shell lexer, the same thing whose size sank v2 (1022 lines) and v3 (165 KB). The brief notes that most of v3 was `git` rules, but the `gh` lexer still has to be written. If principle 1.1 minimalism is the review yardstick, the human should confirm that a lexer of this size fits it. Otherwise Check will flag the size at review even though the brief requires it.
- [x] C1 Spec — Set the flag policy for listed reads and comments — the brief requires unknown flags to be blocked and supplies no flag list for these commands. A fabricated flag on each command passed all three hook modes (`brief.md:11`, `brief.md:28`, `template/.claude/hooks/builder_guard.py:378`).
- [x] C3 Change — Decide whether to approve three updates to the #957 regression expectations — two verdicts and one diagnostic changed in a test the brief expressly required to stay unchanged (`brief.md:31`, `template/tests/test_guard_parser.py:94`, `template/tests/test_guard_parser.py:96`, `template/tests/test_guard_parser.py:100`).
- [x] T5 Judgment — Confirm prior art by affected path — the brief records a merged-history path query and a keyword PR search. The disposable target returned only its synthetic base commit, and the bundle has no path-level closed-work results to rule out overlap (`brief.md:33`).
- [x] **An on-list read starts a blocked `gh` through `gh`'s own browser variable, and the claude hook cannot see it.**
- [x] **The patch edits `test_guard_parser.py`, which the brief says must stay unchanged.**
- [x] **The brief's motivating false block is only partly lifted (fitness).**
- [x] **P3: the command name must match exactly and case-sensitively.**
- [x] `template/tests/test_guard_parser.py:94`, `:96`, `:100` (plus docstring `:8` and the new `UNTRUSTED` constant `:77-82`). The brief's Test file clause names #957's `test_guard_parser.py` as a regression guard that must stay "unchanged". The patch edits three `UNCHANGED` rows:
- [x] **The base this plan builds on does not exist yet.** `dependency-state.json` lists `957` as `"state": "PLANNED"`, so nothing has been built. Several parts of the brief describe what #957's code will look like, but nobody can check them yet:
- [x] **The token-exposure rules are a scope addition the tracker never asked for.** Both the issue body and the owner's re-scope comment allow `auth status` with no conditions. The body says: "`auth status`, `repo view`, …" and lists `gh auth status` under "Still exits 0". The brief adds new rules and cases on top of that:
- [x] **The `--argv` test cells could hang on the C4 red leg instead of failing.** The brief adds `--argv` rows to `CommandMode`, whose helper is `sp.run([...], capture_output=True)` at `test_guard_shim.py:41-43`. That call passes no `stdin`, so the child inherits the test runner's stdin. On the red leg the hook does not know `--argv`, so it falls through to `json.load(sys.stdin)` (`builder_guard.py:91-92`). The brief's own repro shows the hook needs stdin closed to return: `--argv gh pr ready 5 </dev/null` → 0. The brief requires a closed stdin only for the shim ("the hook gets a closed stdin (no hang)"), not for the table cells. The Test file section should say every `--argv` and `--command` cell runs with `stdin=DEVNULL`, or with an explicit empty `input=`. Then red fails on the verdict instead of timing out on whatever stdin the gate runner provides.
- [x] **The list of docs to update misses passages that still describe the old guard.** After this patch the guard covers far more than ready and merge, but these lines are not in the Scope list:
- [x] **`Fixes #898` would close an issue whose title and body still describe the `git` half.** The title is "…allow-list `gh` and `git push` … with a `git` shim". The owner's comment 6823011115 says "A `git` follow-up will be filed only if that turns out not to be enough". The brief instead says #962 was "filed 2026-11-14" and holds the `git` half. That is a different decision, and nothing in `notes.json` confirms it. Before publishing, confirm that #962 exists and is linked from #898. Otherwise closing #898 silently drops the `git push` requirement that was the issue's headline (`sev:critical`).
- [x] C3 Change — Confirm the scope exception for changing three #957 regression expectations. The brief expressly keeps that suite unchanged, while two expectations preserve verdicts #898 intends to correct and the third pins the diagnostic. `brief.md:31`, `template/tests/test_guard_parser.py:94`, `template/tests/test_guard_parser.py:96`, `template/tests/test_guard_parser.py:100`
- [x] T5 Judgment — Confirm no duplicate or rejected approach exists on the affected paths. The brief records a three-path history search and a keyword PR search. My all-path Git query returned only the synthetic base commit, and the bundle carries no closed-PR file lists. `brief.md:33`, `docs/05-check.md:1215`
- [x] **`gh pr create --draft --recover <file>` can open a non-draft PR.** `_PR_CREATE` (`template/.claude/hooks/builder_guard.py:168-171`) allows `--recover` because the brief's flag list names it, and my argv probe returns `pdca-guard: allow` for this command. As I remember gh's source (I could not check it offline), `--recover` unmarshals the JSON file into `IssueMetadataState`. That struct carries `Draft`, and it is applied after `--draft` has set the state. A recovery file holding `"Draft": false` would then produce a ready PR. gh writes such a file itself when a non-draft create fails. This breaks the brief's invariant "a leaf may open a DRAFT PR" in a way that fits the brief's own threat model of a confused model, but the allow-list is the brief's. Dropping `--recover` changes the Success criterion, so a human must decide.
- [x] **A realistic Markdown PR body may still be blocked in the brief's headline idiom.** The must-allow heredoc cell (`template/tests/test_guard_shim.py:153-154`) holds plain text, `fixes gh pr merge handling`, with no brackets and no backticks.
- [x] **The patch edits #957's regression guard, which the brief says stays unchanged.** The brief's Test file section says `template/tests/test_guard_parser.py` is "unchanged, must stay green". The patch flips three expected verdicts there (`:94`, `:96`, `:100`) and rewords its docstring (`:7-8`, `:77-86`). The edit cannot be avoided: #957 pinned main's false allow `FOO=1 gh pr merge 5` → 0 and main's false block on the quoted comment, and the brief's must-block and must-allow cells require the opposite. Still, this is a deviation from an explicit brief constraint. It also changes what #957's "unchanged verdicts" guard asserts. Sign-off should accept it on purpose rather than let it pass unnoticed.
- [x] **Toolchain unavailable; the text-mode part of this review is provisional.** I could not re-run any `--command` or JSON-mode verdict, including the Markdown-body case above. Those verdicts rest on the frozen C4 and T3 logs and on reading the code.
- [x] **The patch edits `template/tests/test_guard_parser.py`, which the brief froze.** Brief §Test file says this file is a regression guard: "unchanged, must stay green". The patch rewrites three of its `UNCHANGED` rows: `template/tests/test_guard_parser.py:94` (2→0), `:96` (SUBST→UNTRUSTED text) and `:100` (0→2, BLOCK). It also edits the module docstring (`:8-9`).

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: merged-wider
- Iteration delta (if iterating):
- By / date: Eduard Ralph / 2026-12-20

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 4 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- Guard block message names command substitution when the cause is a plain variable beside escaped `\$(` (`template/.claude/hooks/builder_guard.py:364`, #898 follow-up).
