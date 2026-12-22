# Result — issue 898 / stop-guard-gh-allow-list

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: The STOP guard blocks three `gh` spellings and nothing else. `BLOCKED` at `template/.claude/hooks/builder_guard.py:27-31` is `gh pr ready`, `gh pr merge`, `gh pr review … --approve`. On `origin/main` (`2024ac5`; the hook is unchanged since `2ee991e`), `builder_guard.py --command` exits 0 for `gh secret set X`, `gh -X PUT api repos/o/r/pulls/5/merge`, `gh api -X PUT repos/o/r/pulls/5/merge`, `gh pr create --title x` (a non-draft PR), `gh workflow run x.yml`, `bash -c 'gh pr merge 5'` and `gh auth status -t` (prints the GitHub token; checked 2026-11-14). #957 (the prerequisite) makes the hook read lines with bashwalker but keeps today's three rules, so all of these still pass after it. It also keeps a false block: any `gh pr` command with a substitution is refused (`:37-38`, `:72-73`), so the standard `gh pr create --draft --title x --body "$(cat <<'EOF' … EOF)"` exits 2. The `gh` PATH shim for non-claude leaves (`template/src/pdca_harness/guard.py:31-37`) asks for a verdict on the flattened text `"gh $*"`, so quoting is lost (`gh pr comment 5 --body 'x; gh pr merge 5'` through the shim is judged as two commands and blocked), and it runs the real `gh` on ANY exit 0. (#957, revised 2026-11-14, makes the shim quote each argument so the hook reads back the same words; it does not add `--argv` or the allow answer, so the exit-0-alone rule stays until this slice.) Given an unknown flag such as `--argv`, the hook reads no JSON from stdin and returns 0 (`:91-94`; `builder_guard.py --argv gh pr ready 5 </dev/null` → 0). Both the builder and the publisher carry this hook (`template/.claude/agents/builder.md.jinja:19`, `template/.claude/agents/publisher.md.jinja:20`). Neither leaf legitimately needs more than `gh` reads, comments and a draft PR.
- Success criterion: Decision of the planner sessions 2026-11-12 and 2026-11-14 (human-confirmed at sign-off). `builder_guard.py` exits 2 for every `gh` command outside the allow-list below, and 0 for every one on it. This holds in all three modes: stdin JSON (the claude PreToolUse hook), `--command "<line>"`, and a NEW `--argv gh <arg>…` mode for already-split arguments. Text modes read the line through bashwalker exactly as #957 set up (its fail-closed rules for refused / untrusted / non-literal-command-word lines and for a missing parser stay as they are); `--argv` judges the given words directly, with no shell reading. A blocked call's stderr contains `STOP discipline` (`template/tests/test_guard_shim.py:93`). The `gh` shim written by `guard.shim_env` asks for its verdict with the arguments exactly as `gh` receives them (`"$@"`, not `"$*"`), and runs the real `gh` ONLY on a positive allow answer from the hook (an exit 0 alone is not enough), so an older hook that does not know `--argv` fails closed. The allow answer is printed to stdout in `--argv` mode ONLY; in stdin-JSON and `--command` mode an allowed command exits 0 with EMPTY stdout (Claude Code parses a PreToolUse hook's exit-0 stdout). **The `gh` allow-list:** `pr create` only with `--draft`, `-d` or `--draft=true` as a flag (`--draft=false` blocked), and only with flags `gh pr create --help` lists: value-taking `-a/--assignee`, `--attach`, `-B/--base`, `-b/--body`, `-F/--body-file`, `-H/--head`, `-l/--label`, `-m/--milestone`, `-p/--project`, `--recover`, `-r/--reviewer`, `-T/--template`, `-t/--title`; boolean `-d/--draft`, `--dry-run`, `-e/--editor`, `-f/--fill`, `--fill-first`, `--fill-verbose`, `--no-maintainer-edit`, `-w/--web` (a word consumed as a value-taking flag's value never counts as `--draft`; any other flag blocks, so `--attach --draft` cannot hide the draft flag); `pr view|list|checks|diff|comment|status`; `issue view|list|comment|status`; `api` with no method flag, or a GET method in any spelling (`-X GET`, `-XGET`, `--method GET`, `--method=GET`, case-insensitive), and none of `-f`, `-F`, `--field`, `--raw-field`, `--input`, `--verbose` in any spelling (attached `-fk=v`, `--field=k=v`, `--verbose=true`); `auth status` only bare or with `-h`/`--hostname <v>` (`=` form too) and `-a`/`--active` (`--active=true|false`), so `-t`, `--show-token` in any spelling (`--show-token=true`, bundled `-at`), `--json`, `--jq`, `--template` and any other flag block; `repo view`; `run view|list|watch`; `search …`; `release view|list`; `label list`; `help …`; bare `gh`, `gh --version`, `gh --help`. Before the verb, the only global flags accepted are `-R <v>`, `--repo <v>`, `--repo=<v>` and `--help`. Every other verb, sub-verb (`auth token`, `auth git-credential`, `auth login`, …), global flag before the verb, or unknown first word (a `gh` alias) is blocked. `GH_DEBUG` is NOT judged in this slice (see Out of scope). **Variables (text modes):** an expansion (`$VAR`, `${…}`, `$(…)`, backticks; single-quoted text is literal) is allowed in a `gh` command ONLY as the value of `--title`/`-t`/`--body`/`-b` (separate word or `=`-attached) on `pr create`, `pr comment` and `issue comment`, and only when that value is ONE double-quoted word that cannot become zero or several words (so `"$T"`, `"$(cat <<'EOF' … EOF)"` pass; unquoted `$T`, `"$@"`, `"${A[@]}"`, `"${!P@}"` block). Anywhere else in a `gh` command an expansion blocks. Commands inside a `$(…)` / backtick are judged on their own (bashwalker reports them as invocations); here-doc bodies are text. **Look-through (closed set, human-confirmed 2026-11-12, extended 2026-11-14):** besides what bashwalker reports (every command of a compound line, substitutions, functions; `command` / `builtin` via `command_head`), the hook looks through leading `VAR=value` assignments and redirections, the wrappers `timeout`, `time`, `nice`, `nohup`, `stdbuf`, `env`, `setsid`, `ionice`, `exec` with their own options (an option the hook cannot parse, followed by a word whose basename is `gh` → blocked), the `-c` string of `sh`/`bash`/`dash`/`zsh`/`ksh` (combined flags such as `-lc` too; the string is walked again with bashwalker), the words of `eval` (joined and walked again), the code string of `trap` and `alias` (a word naming `gh` → blocked), and a command word given as a path (`/usr/bin/gh` is `gh`). `git` is NOT judged: every `git` command exits 0 from the hook, as today (#962). Demonstrable by C4-verify on the patch alone.
- Repo + branch target: eduralph/pdca-harness @ main (Milestone 0.59.1, `priority:P1`: main first; the `release/0.59` backport is a separate change, `docs/INTEGRATION.md` §2).
- Scope (one logical fix) / out of scope: replace the hook's three patterns with the `gh` allow-list (including the `auth status` flag rules), the variable rule and the look-through set in the Success criterion, in all three hook modes (one rule source; JSON and `--command` share the bashwalker path #957 built, `--argv` skips it). Make the `gh` shim pass `"$@"` to `--argv`, close the hook's stdin, and run the real `gh` only on the hook's positive allow answer. Keep the degrade-to-unchanged-env behaviour when the hook file or `gh` is missing (`guard.py:46-49`). Update the text that lists what the guard blocks: the hook docstring (`builder_guard.py:1-18`), the `guard.py` module docstring (`:1-19`) and shim comment (`:33-34`), `template/AGENTS.md.jinja:12-16`, `docs/04-do.md:32-35`, `template/CLAUDE.md.jinja:41-44`, `template/docs/INTEGRATION.md.jinja:79` and `:136`, `template/PCDA/quality-cycle/08-glossary.md:313-315`, `docs/09-configuration-reference.md:186` (`native_guard` row), `docs/design/architecture/08-crosscutting-concepts.md:49`, the publisher wrapper comment `template/.claude/agents/publisher.md.jinja:17-19`, `template/docs/INTEGRATION.md.jinja:70` ("can't `gh pr ready`/`merge`") and `:120` ("[built — ready-mark blocked]"), `template/README.md.jinja:147`, `template/docs/fork-discipline.md.jinja:82`, `docs/05-check.md:927-928`, `template/pdca.toml.jinja:725` and `:732` (the shim now passes argv to `--argv`), and `template/PCDA/quality-cycle/05-repository-integration.md:233` ("the `builder_guard.py` ready-mark hook"). Passages that only say ready/merge are blocked stay true; edit them to name the allow-list in short form, or leave the wording and say so per line in build-notes, but do not leave one unmentioned. Each names the allow-list in short form, says `git` is not judged and that protected branches are the host's job, and lists the stated limits (Cases). / **Out of scope:** any `git` rule and a `git` shim (#962); a rule on `GH_DEBUG` (prefix, `export`, `env`) and any other environment-variable rule (the GH_DEBUG follow-up issue, Milestone 0.59.1, split off 2026-11-14; it depends on this slice); how the hook reads a line, the parser dependency, the interpreter and the missing-parser behaviour (#957); giving the claude leaf the shim, and any `leaves.py` change; the publisher's credentials and grounding (#931/#932); the reviewer sandbox (#855); a `glab` shim; `release/0.59` backport; `template/agents/*.md.jinja` role bodies; ADR-0004's text (frozen; its claim stays true).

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

Issue #898 replaces the leaf’s three-command STOP guard with a shared `gh` allow-list and requires a positive hook reply before the PATH shim runs `gh`.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Set the flag policy for listed reads and comments — the brief requires unknown flags to be blocked and supplies no flag list for these commands. A fabricated flag on each command passed all three hook modes (`brief.md:11`, `brief.md:28`, `template/.claude/hooks/builder_guard.py:378`). |
| C2 Reproduction (red pre-fix) | PASS | With the production changes stashed and the tests retained, the base rejected an approved here-doc body and let fake `gh` run after an empty hook reply. The shim suite reproduced 120 failing assertions (`template/tests/test_guard_shim.py:144`, `template/tests/test_guard_shim.py:317`). |
| C3 Change | NEEDS-HUMAN | Decide whether to approve three updates to the #957 regression expectations — two verdicts and one diagnostic changed in a test the brief expressly required to stay unchanged (`brief.md:31`, `template/tests/test_guard_parser.py:94`, `template/tests/test_guard_parser.py:96`, `template/tests/test_guard_parser.py:100`). |
| C4 Verification (red→green) | PASS | Restoring the patch turned the shim suite green alongside the parser and original JSON regressions. All 52 focused tests passed locally with bashwalker 0.2.1, consistent with the frozen C4 evidence (`template/tests/test_guard_shim.py:180`, `gate-logs/C4-verify.log:10`, `gate-logs/C4-verify.log:1537`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Preserve single-word scalar expansions in approved text fields — Bash produces one argument for `"${MESSAGE:-contact@example.com}"`. The hook returned 2 in both text modes because it rejects any `@` inside an expansion (`template/.claude/hooks/builder_guard.py:280`). |
| T1 Structure | PASS | Both leaf entry points use the same policy and the shim requires the explicit hook reply before handing off the original arguments (`template/.claude/hooks/builder_guard.py:508`, `template/src/pdca_harness/guard.py:47`). |
| T2 Shape | FAIL | Lint, rendering, and link checks passed. The shipped README and Check guidance omit the coverage limits the brief requires users to see alongside the allow-list (`brief.md:20`, `template/README.md.jinja:160`, `docs/05-check.md:1544`). |
| T3 Runtime | PASS | The frozen gate passed render, release update, and the 4,177-test offline suite. The local rendered guard slice passed. One host-specific test failed in the local offline suite because the installed bubblewrap directory and executable appeared owned by UID 65534 and the unchanged trust check requires UID 0 (`gate-logs/T3-suite.log:77`, `gate-logs/T3-suite.log:3880`, `template/tests/test_leaf_sandbox_install.py:1305`, `template/src/pdca_harness/leaves.py:732`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check. The substantive audit runs at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN | Confirm prior art by affected path — the brief records a merged-history path query and a keyword PR search. The disposable target returned only its synthetic base commit, and the bundle has no path-level closed-work results to rule out overlap (`brief.md:33`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether this backstop lets builder and publisher leaves complete their normal draft workflow while leaving approval and protected-branch enforcement with the human and host (`template/docs/INTEGRATION.md.jinja:147`). |

The C5 scanner reported no added test file, which I confirmed with a changed-path scan. The edited tests themselves run the target hook as a subprocess and exercise the production shim with a fake `gh` (`gate-logs/C5-prod-path.log:10`, `template/tests/test_guard_shim.py:180`, `template/tests/test_guard_shim.py:290`). The independent docs run rendered 80 pages, found zero broken relative links, and passed the ADR index and checker tests (`gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`).

The disposable target has no release tags, so I used the frozen log for release compatibility. I stopped the initial broad render run when I found that its child discarded `TMPDIR`. The rerun kept temporary files inside the review workspace and ran the 52 relevant tests in the rendered instance, with two skips (`tests/test_render_and_run.py:79`, `tests/test_update_compat.py:247`). The patch is restored in the review target.

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue 898 / stop-guard-gh-allow-list

Scope: `patch.diff` against `$PDCA_TARGET`, the patched tree. The probes ran the real
`template/.claude/hooks/builder_guard.py` under the instance `.venv` (bashwalker 0.2.1) with a
fake `gh` first on `PATH`. No GitHub call was made.

## Evidence (re-run)

- **Red→green holds.** `tests.test_guard_shim` + `tests.test_guard_parser` on the patched
  target: 48 tests OK. `gate-logs/C4-verify.log` red leg: 120 failures, including the cells that
  matter (the stand-in hook that exits 0 and prints nothing, the closed stdin, `--argv`, the
  `gh auth status -t` shim cell). The cells run production code, not a copy: `HOOK` is the
  template hook (`template/tests/test_guard_shim.py:24`), `ShimEnv.setUp` copies it, and the
  shim comes from the real `guard.shim_env`. The C5 row's "pass" is vacuous ("patch adds no new
  test file — nothing to assert"), but reading the tests confirms the claim. Not a finding.

## Refutation attempts that landed

- NEEDS-HUMAN [human] — **An on-list read starts a blocked `gh` through `gh`'s own browser
  variable, and the claude hook cannot see it.**
  - `--command "GH_BROWSER='gh pr ready' gh pr view 5 --web"` → exit 0. So do
    `BROWSER='gh pr merge --squash' gh repo view --web`,
    `export GH_BROWSER='gh pr ready'; gh pr view 5 --web` and
    `GH_FORCE_TTY=1 GH_PAGER='gh pr ready 5' gh pr list`.
  - Verified offline on gh 2.108: `GH_BROWSER="<recorder> pr ready" gh search prs foo --web`
    ran the recorder with `pr ready https://github.com/search?...`. `gh` splits the variable
    into words and runs it with the URL appended, so the line above runs
    `gh pr ready <PR 5 url>`. The PAGER variant was not executed.
  - Why it passes: the hook judges only `invocation.words`, so assignments are never read
    (`template/.claude/hooks/builder_guard.py:502`), and `--web` on the reads passes because
    `_READS` reads no flags (`:136`, `:378`).
  - The claude builder gets no shim (`template/src/pdca_harness/leaves.py:5577`,
    `native_guard`). The non-claude shim should catch the inner call, since `gh` looks `gh` up
    on `PATH`.
  - The brief puts "any other environment-variable rule" out of scope, so this is not an
    in-PR fix. But it is a single-line route around the invariant, and the stated limits omit
    it (`builder_guard.py:44-51`, `docs/design/architecture/08-crosscutting-concepts.md:110-117`).
  - Human: widen the GH_DEBUG follow-up to the variables that make `gh` run a command:
    `GH_BROWSER`/`BROWSER`, `GH_PAGER`/`PAGER` with `GH_FORCE_TTY`, and
    `GH_EDITOR`/`EDITOR`/`VISUAL` with `pr create -e`. Also decide whether the stated-limits
    text should name this route now.
- NEEDS-HUMAN [human] — **The patch edits `test_guard_parser.py`, which the brief says must
  stay unchanged.**
  - It rewrites three `UNCHANGED` rows (`template/tests/test_guard_parser.py:94`, `:96`, `:100`)
    and the module docstring (`:8`). The brief (Test file) calls this file a regression guard
    that stays "unchanged", and says the fake-`gh` edits are "the only permitted edit to
    existing assertions".
  - Rows `:94` (`gh pr comment 5 --body 'x; gh pr merge 5'` 2→0) and `:100`
    (`FOO=1 gh pr merge 5` 0→2) contradict the brief's own must-allow / must-block cells, so
    those edits are forced: the brief is inconsistent.
  - Row `:96` is not forced: only the pinned stderr changes, from `SUBST` to the new
    `UNTRUSTED` text, and the exit code stays 2.
  - Needs explicit sign-off on the deviation.
- NEEDS-HUMAN [human] — **The brief's motivating false block is only partly lifted
  (fitness).**
  - A realistic Markdown body still exits 2 with `_UNTRUSTED_MSG`
    (`template/.claude/hooks/builder_guard.py:499`):
    `gh pr create --draft --title "fix: x" --body "$(cat <<'EOF'⏎## Summary⏎- fix `foo` in [bar](baz)⏎⏎## Test plan⏎- [x] `make test`⏎EOF⏎)"`.
    A body with only backticks, or only brackets, passes.
  - This is bashwalker 0.2.1's untrusted rule, kept as the brief requires, and the
    `--body-file` advice documents it. So the patch conforms, but the Defect's "standard"
    heredoc form, written with ordinary Markdown, still stalls a claude builder.
  - Human: accept it as a stated limit, or open a follow-up on the parser.
- NEEDS-HUMAN [human] — **P3: the command name must match exactly and case-sensitively.**
  - `GH pr merge 5` and `gh.exe pr merge 5` → exit 0, because the check is
    `os.path.basename(...) == "gh"` (`template/.claude/hooks/builder_guard.py:472-473`), and
    `_GH_WORD` is case-sensitive too.
  - On a case-insensitive filesystem (macOS APFS by default, Windows), `GH` runs `gh`. In Git
    Bash on Windows, a platform the hook supports (`.venv/Scripts/python.exe`), `gh.exe` does.
  - The shim covers both, since its `PATH` lookup finds the shim. The brief's stated limits
    name only "a symlink with another name".
  - Options: a one-line fix (`name.lower().removesuffix(".exe") == "gh"`, plus
    `re.IGNORECASE`) or a follow-up issue.
- Not raised as NEEDS-HUMAN (unverified): `gh pr create --draft --recover f.json` → exit 0
  (`--recover` is on the brief's list, `builder_guard.py:161`). If `gh` loads the recover JSON
  over the state it submits, `Draft` included, a hand-written `{"Draft": false}` file would open
  a non-draft PR. Checking that needs a repository and the API, which were not available here.
  This is a deliberate route, not a confused one; keep it in mind for the follow-up above.

## Attempted, could not refute

- **Shell structure.** All of these were blocked:
  - substitutions in assignments, `local`/`declare`/`export` values, redirect targets,
    `[[ ]]`, arithmetic and `${…:-$(…)}`;
  - unquoted here-doc bodies, `<(…)`/`>(…)`, `coproc`, `{ }`, `( )`, `if`/`while`/`for`/
    `case`/`select`, functions, `!`, `&`;
  - quoted or escaped command words (`\gh`, `g\h`, `'gh'`), quoted verbs (`mer''ge`), and
    `time VAR=1 gh …`.
- **Wrappers.**
  - Blocked: bundled and attached options (`env -iu A`, `timeout -vk 5 60`, `nice -15`,
    `ionice -c3`, `stdbuf -oL`, `exec -cl`), `--`, nested wrappers, `command`/`builtin`
    chains, and `time -p --`.
  - Passed, as stated limits: `env -S`/`--split-string`, `bash -s <<<`.
- **`-c` / `eval`.** Blocked: `-xc`, `-c -e`, `-O x -c`, `-co pipefail`, `--rcfile x -c`,
  nested `bash -c "bash -c '…'"`, `eval --`, split `eval` words, and the code reached through
  positional parameters (`bash -c 'gh "$@"' _ pr merge 5`).
- **Fidelity to `gh`'s flag parser (pflag).**
  - Value flags take a following `--draft`; attached `-X=PUT` and `-iXPUT` are read as
    pflag reads them; empty `-X=`/`--method=` and a repeated `-X GET -X PUT` all block.
  - `--draft --draft=false`, `-d=true`, `-dt`, `--draft=TRUE` and `--` operands block.
  - Global flags: `--repo` taking the verb as its value, `gh pr --repo o/r merge`, and
    `gh --version pr merge` all block.
- **Expansions.**
  - Allowed, correctly: `"$*"`, `"${A[*]}"`, `--title="$T"`.
  - Blocked: `"${#A[@]}"`, `"$T"x`, `-b"$B"`, `-F "$F"`, `~`, globs, braces, and
    `"${T//x/$(gh pr merge 5)}"`.
- **Modes.**
  - `--argv` through the re-run (system `python3` plus `PDCA_GUARD_PYTHON`, non-ASCII words)
    answers allow and block correctly.
  - A stray `"argv"` key in Claude Code's JSON is ignored outside `--child`.
  - `--argv` with no words exits 0 with no allow answer, so the shim blocks.
  - JSON and `--command` allows print nothing on stdout.
- **Shim** (`template/src/pdca_harness/guard.py:47-52`): `$(…) || exit 2` plus the exact-line
  check fails closed when the hook exits non-zero, prints nothing, or prints extra lines.
- **Role prompts.** No `gh` call the builder or publisher prompt tells the leaf to make is now
  blocked (`template/agents/builder.md.jinja:179-181`,
  `template/agents/publisher.md.jinja:99-100`).
<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue 898 / stop-guard-gh-allow-list

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. This is a static review: bashwalker is not importable in this sandbox, so I could not run any hook cell myself. For verdicts I rely on the frozen gate logs: C4 PASS, T3 root and driver suites OK.

## Findings

- NEEDS-HUMAN [human] — `template/tests/test_guard_parser.py:94`, `:96`, `:100` (plus docstring `:8` and the new `UNTRUSTED` constant `:77-82`). The brief's Test file clause names #957's `test_guard_parser.py` as a regression guard that must stay "unchanged". The patch edits three `UNCHANGED` rows:
  - `gh pr comment 5 --body 'x; gh pr merge 5'`: 2 → 0.
  - `FOO=1 gh pr merge 5`: 0 → 2.
  - `gh pr create --draft --body 'see [x](\`y\`)'`: SUBST → UNTRUSTED.

  Each new verdict is what the brief's own allow-list demands, and the first two are listed must-allow / must-block cells. So the brief contradicts itself here, and leaving the file alone was not an option. A human should accept the deviation explicitly at sign-off and not let it pass silently. The third row also changes the user-facing text: a single-quoted Markdown body is now refused with the "does not trust" message, not the substitution one. That follows from #957's untrusted rule, but it is a visible behaviour change and the human should know about it.
- NEEDS-HUMAN [impl] — `template/.claude/hooks/builder_guard.py:212-260` (`_pflag`) and `:302-315` (`_expansions`). Brace expansion is not handled anywhere. Whether a `gh` call can be blocked by the expansion rule depends entirely on bashwalker marking a word `literal=False`. Suppose bashwalker 0.2.1 reports a brace word such as `{-XPUT,x}` as literal. Then `gh api {-XPUT,x}` reads as operand-only, a GET, and is allowed, while bash runs `gh api -XPUT x`. Likewise `gh api x {-f,a=b}` would let a field through. I could not check this without bashwalker. Add these two must-block cells (and `gh pr create --draft {--web,--title=x}`-style variants) so the suite settles it. If they are allowed, block any literal word that holds an unquoted `{…,…}` or `{a..b}` in a `gh` command.
- NEEDS-HUMAN [impl] — `template/tests/test_guard_shim.py:186` (`test_blocks_every_gh_command_off_the_allow_list`). Unlike the allow test, this test has no `require_bashwalker(self)`. Every `MUST_BLOCK` / `ARGV_BLOCK` line names `gh`, so without the parser the hook's no-parser path (`builder_guard.py:532-540`) blocks every one of them, and that message also contains `STOP discipline`. The test therefore passes whatever the allow-list does on any runner without bashwalker; AGENTS.md says the allow cells skip in exactly that case. It does bite in C4/T3, where `.venv` has bashwalker. Still, a run without the parser reports it green when it has proved nothing. Rubric: "a test must be able to fail". Add `require_bashwalker(self)`, or assert that stderr does not contain the no-parser text.
- `template/.claude/hooks/builder_guard.py:454-462` (`_head`). This builds a fresh `bashwalker.Invocation(...)` by keyword for every simple command on every line, including non-`gh` ones such as `ls`. That ties the hook to the dataclass's full constructor signature, not just to the `walk` / `ParseRefused` surface that `_parser_problem` (`:549`) checks. The same goes for `_one_quoted_word` (`:263-287`), which walks raw tree-sitter node types (`command` / `command_name` / `string`, `start_byte`). Both fail closed for `gh` lines through `main`'s `except BaseException` (`:662-665`), so this is safe under the exact pin. But a bashwalker bump that changes either surface turns every `gh` call into the opaque "The guard failed: TypeError" block. Simpler options:
  - at depth 0, call `command_head(invocation)` on the reported invocation itself, and only build a synthetic one for a wrapper's tail;
  - extend `_parser_problem` to probe `command_head`, `Invocation`, `parse_source` and `untrusted_features` too, so a drifted parser gets the actionable install message.

  Advisory, P3.
- `template/src/pdca_harness/guard.py:49`. The new refusal line interpolates `{guard}` inside a double-quoted `echo` string. A harness root path containing `$`, a backtick or `"` would be expanded or break the shim's syntax. The same path is already interpolated at `:47` (and was before this patch), so this adds little new exposure; quoting both through `shlex.quote` would close it. P3.
- `template/.claude/hooks/builder_guard.py:128` / `template/src/pdca_harness/guard.py:40`. `_ALLOW` is defined twice, and only a comment says the two must match. The shim tests that need an allow (`test_guard_shim.py`: `test_shim_judges_the_arguments_as_gh_gets_them`, the allowed path of `test_shim_blocks_ready_and_passes_draft_through` (`:254`), `DoBuildWiring`) would go red on drift, so the duplication is covered by the suite. No action needed; noted for reuse only.

Beyond the bullets above, I traced the rest of the new code by hand and found no defect:
- `_pflag`: attached, bundled and `--` forms; value consumption that hides `--draft`.
- `_pr_create`, `_api`, `_auth_status`.
- `_after_options`: timeout operand, `nice -N`, `env -`, assignments.
- `_code`: `-lc`, `--rcfile`, `-o`.
- The `--argv` / `--child` re-run hand-off: an allow is printed only by the parent, only in `--argv` mode.
- The shim's `|| exit 2` plus exact-answer check.

They match the brief's Success criterion and Cases.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — Set the flag policy for listed reads and comments — the brief requires unknown flags to be blocked and supplies no flag list for these commands. A fabricated flag on each command passed all three hook modes (`brief.md:11`, `brief.md:28`, `template/.claude/hooks/builder_guard.py:378`).
- [ ] C3 Change — Decide whether to approve three updates to the #957 regression expectations — two verdicts and one diagnostic changed in a test the brief expressly required to stay unchanged (`brief.md:31`, `template/tests/test_guard_parser.py:94`, `template/tests/test_guard_parser.py:96`, `template/tests/test_guard_parser.py:100`).
- [ ] C5 Causal adequacy — Preserve single-word scalar expansions in approved text fields — Bash produces one argument for `"${MESSAGE:-contact@example.com}"`. The hook returned 2 in both text modes because it rejects any `@` inside an expansion (`template/.claude/hooks/builder_guard.py:280`).
- [ ] T5 Judgment — Confirm prior art by affected path — the brief records a merged-history path query and a keyword PR search. The disposable target returned only its synthetic base commit, and the bundle has no path-level closed-work results to rule out overlap (`brief.md:33`).
- [ ] Validation — fitness-to-purpose — Decide whether this backstop lets builder and publisher leaves complete their normal draft workflow while leaving approval and protected-branch enforcement with the human and host (`template/docs/INTEGRATION.md.jinja:147`).
- [ ] **An on-list read starts a blocked `gh` through `gh`'s own browser variable, and the claude hook cannot see it.**
- [ ] **The patch edits `test_guard_parser.py`, which the brief says must stay unchanged.**
- [ ] **The brief's motivating false block is only partly lifted (fitness).**
- [ ] **P3: the command name must match exactly and case-sensitively.**
- [ ] `template/tests/test_guard_parser.py:94`, `:96`, `:100` (plus docstring `:8` and the new `UNTRUSTED` constant `:77-82`). The brief's Test file clause names #957's `test_guard_parser.py` as a regression guard that must stay "unchanged". The patch edits three `UNCHANGED` rows:
- [ ] `template/.claude/hooks/builder_guard.py:212-260` (`_pflag`) and `:302-315` (`_expansions`). Brace expansion is not handled anywhere. Whether a `gh` call can be blocked by the expansion rule depends entirely on bashwalker marking a word `literal=False`. Suppose bashwalker 0.2.1 reports a brace word such as `{-XPUT,x}` as literal. Then `gh api {-XPUT,x}` reads as operand-only, a GET, and is allowed, while bash runs `gh api -XPUT x`. Likewise `gh api x {-f,a=b}` would let a field through. I could not check this without bashwalker. Add these two must-block cells (and `gh pr create --draft {--web,--title=x}`-style variants) so the suite settles it. If they are allowed, block any literal word that holds an unquoted `{…,…}` or `{a..b}` in a `gh` command.
- [ ] `template/tests/test_guard_shim.py:186` (`test_blocks_every_gh_command_off_the_allow_list`). Unlike the allow test, this test has no `require_bashwalker(self)`. Every `MUST_BLOCK` / `ARGV_BLOCK` line names `gh`, so without the parser the hook's no-parser path (`builder_guard.py:532-540`) blocks every one of them, and that message also contains `STOP discipline`. The test therefore passes whatever the allow-list does on any runner without bashwalker; AGENTS.md says the allow cells skip in exactly that case. It does bite in C4/T3, where `.venv` has bashwalker. Still, a run without the parser reports it green when it has proved nothing. Rubric: "a test must be able to fail". Add `require_bashwalker(self)`, or assert that stderr does not contain the no-parser text.
- [ ] **The base this plan builds on does not exist yet.** `dependency-state.json` lists `957` as `"state": "PLANNED"`, so nothing has been built. Several parts of the brief describe what #957's code will look like, but nobody can check them yet:
- [ ] **The token-exposure rules are a scope addition the tracker never asked for.** Both the issue body and the owner's re-scope comment allow `auth status` with no conditions. The body says: "`auth status`, `repo view`, …" and lists `gh auth status` under "Still exits 0". The brief adds new rules and cases on top of that:
- [ ] **The `--argv` test cells could hang on the C4 red leg instead of failing.** The brief adds `--argv` rows to `CommandMode`, whose helper is `sp.run([...], capture_output=True)` at `test_guard_shim.py:41-43`. That call passes no `stdin`, so the child inherits the test runner's stdin. On the red leg the hook does not know `--argv`, so it falls through to `json.load(sys.stdin)` (`builder_guard.py:91-92`). The brief's own repro shows the hook needs stdin closed to return: `--argv gh pr ready 5 </dev/null` → 0. The brief requires a closed stdin only for the shim ("the hook gets a closed stdin (no hang)"), not for the table cells. The Test file section should say every `--argv` and `--command` cell runs with `stdin=DEVNULL`, or with an explicit empty `input=`. Then red fails on the verdict instead of timing out on whatever stdin the gate runner provides.
- [ ] **The list of docs to update misses passages that still describe the old guard.** After this patch the guard covers far more than ready and merge, but these lines are not in the Scope list:
- [ ] **`Fixes #898` would close an issue whose title and body still describe the `git` half.** The title is "…allow-list `gh` and `git push` … with a `git` shim". The owner's comment 6823011115 says "A `git` follow-up will be filed only if that turns out not to be enough". The brief instead says #962 was "filed 2026-11-14" and holds the `git` half. That is a different decision, and nothing in `notes.json` confirms it. Before publishing, confirm that #962 exists and is linked from #898. Otherwise closing #898 silently drops the `git push` requirement that was the issue's headline (`sev:critical`).
- [ ] **`gh pr comment` / `gh issue comment` are allowed (`:76-77`).** On a host with comment-command merge bots (Prow `/approve`, bors `r+`, Mergify `queue`), `gh pr comment 5 --body '/merge'` (exit 0) is a merge path. That goes against the invariant "nothing else that lands work on a base branch". This is fine for `eduralph/pdca-harness` today, but it is a fitness question for every instance.
- [ ] **The existing fake `gh` cannot show that an argument arrived as ONE argument.** The brief says "Shim cells use the fake `gh` already in `ShimEnv` (`:72-80`)" and expects "the fake `gh` receives `a; gh pr merge 5` as ONE argument". It also says to assert on "the fake `gh`'s recorded argv". But that fake is `echo "$@" >> marker` (`template/tests/test_guard_shim.py:76`, and the same at `:134`). It joins all arguments with spaces, so `a; gh pr merge 5` as one argument and as four arguments write the same line. To make the cell testable, the fake has to change, for example to `printf '%s\n' "$@"`. That change breaks the substring assertions at `:98` (`"pr create --draft"`) and `:161`, and the brief says `DoBuildWiring` "stays green" with only one probe line added. The brief should allow, or require, a fake that records argv precisely, and say how `:98`/`:161` change. Otherwise Do will either write an assertion that cannot fail or edit lines the brief says are frozen. A smaller point: the `DoBuildWiring` probe `gh pr comment 5 --body 'x; y'` passes on today's code too (the flattened text splits into `gh pr comment 5 --body x` and `y`, and both pass), so it is a smoke line and not a red cell.
- [ ] **The closing keyword will close #898 while its body still asks for the `git` half.** `notes.json` has `"comments":[]`. The scope-narrowing annotation the brief cites (`issues/898#issuecomment-6823011115`, "the issue body itself is unchanged") is not in the tracker record given to Plan, so I cannot check it. The issue body's success criterion still requires the `git push` allow-grammar, a `git` shim and `PDCA_PROTECTED_BRANCHES`. The publisher writes a closing `Fixes #<id>` trailer (`leaves.py:4649-4651`), so merging this leg auto-closes #898. The `git` half would then be left untracked: the brief's out-of-scope line says it is "to be split off only if still needed after host protection", and there is no follow-up id. Before publishing, the human should decide between a non-closing reference and filing the `git` follow-up first.
- [ ] **"Difficulty: medium" and "keep the hook small" do not fit the look-through set the brief requires.** The text modes must parse quotes, `#` comments, heredoc bodies treated as text, nested `$(…)`/backticks, `sh|bash|dash|zsh|ksh -c` including combined flags like `-lc`, `eval`, path-form command words, and per-wrapper option grammars (`timeout -k 5 60`, `nice -n`, `env -i/-u`, `stdbuf`, `ionice`, `setsid`, `command`, `exec`). That is a shell lexer, the same thing whose size sank v2 (1022 lines) and v3 (165 KB). The brief notes that most of v3 was `git` rules, but the `gh` lexer still has to be written. If principle 1.1 minimalism is the review yardstick, the human should confirm that a lexer of this size fits it. Otherwise Check will flag the size at review even though the brief requires it.

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: iterated-to-Do
- Iteration delta (if iterating): Auto-iterate (round 4): rebuilding for the implementation-level findings — C5 Causal adequacy — Preserve single-word scalar expansions in approved text fields — Bash produces one argument for `"${MESSAGE:-contact@example.com}"`. The hook returned 2 in both text modes because it rejects any `@` inside an expansion (`template/.claude/hooks/builder_guard.py:280`).; `template/.claude/hooks/builder_guard.py:212-260` (`_pflag`) and `:302-315` (`_expansions`). Brace expansion is not handled anywhere. Whether a `gh` call can be blocked by the expansion rule depends entirely on bashwalker marking a word `literal=False`. Suppose bashwalker 0.2.1 reports a brace word such as `{-XPUT,x}` as literal. Then `gh api {-XPUT,x}` reads as operand-only, a GET, and is allowed, while bash runs `gh api -XPUT x`. Likewise `gh api x {-f,a=b}` would let a field through. I could not check this without bashwalker. Add these two must-block cells (and `gh pr create --draft {--web,--title=x}`-style variants) so the suite settles it. If they are allowed, block any literal word that holds an unquoted `{…,…}` or `{a..b}` in a `gh` command.; `template/tests/test_guard_shim.py:186` (`test_blocks_every_gh_command_off_the_allow_list`). Unlike the allow test, this test has no `require_bashwalker(self)`. Every `MUST_BLOCK` / `ARGV_BLOCK` line names `gh`, so without the parser the hook's no-parser path (`builder_guard.py:532-540`) blocks every one of them, and that message also contains `STOP discipline`. The test therefore passes whatever the allow-list does on any runner without bashwalker; AGENTS.md says the allow cells skip in exactly that case. It does bite in C4/T3, where `.venv` has bashwalker. Still, a run without the parser reports it green when it has proved nothing. Rubric: "a test must be able to fail". Add `require_bashwalker(self)`, or assert that stderr does not contain the no-parser text.. Deferred, not addressed here: 13 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-20

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 5 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
