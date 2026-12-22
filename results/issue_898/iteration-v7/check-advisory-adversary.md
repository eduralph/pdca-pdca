# Adversarial review: issue 898, `gh` allow-list on the STOP guard

Scope: `patch.diff` against the target at `$PDCA_TARGET`. I read the frozen gate evidence (`gate-logs/C4-verify.log`, `T3-suite.log`) and probed the patched hook myself.

**Toolchain limit.** `bashwalker==0.2.1` could not be installed here (the sandbox proxy refused PyPI), so I could not re-run any text-mode (`--command` / JSON) verdict. To probe `--argv` mode I gave the real hook a stub that supplies only bashwalker's `Word` and `command_head` shapes. For text mode, my findings rest on reading the code and on the C4 log.

## Refutation attempts that failed (the fix held)

- **Red→green proof (C4).** It is real and runs the production code. The red leg (`C4-verify.log:413-415`, `:1717-1719`) fails 26 and 139 cells against the real `HOOK` file and the real `guard.shim_env`. The tests run the hook as a subprocess; `ShimEnv` uses a byte copy made with `copy2`, not a re-implementation. The green leg shows no skips, so the `require_bashwalker` cells ran.
- **Carry-forward items.** All three are settled:
  - Every brace cell (`test_guard_shim.py:139-145`) is green on the patched hook. `gh api {-XPUT,x}` and `gh api x {-f,a=b}` would otherwise be allowed as GET operands, so bashwalker does not report them as literal words.
  - The `@` single-word cells are at `:191-196`.
  - `require_bashwalker` is now in the block test (`:218`).
- **Brief case coverage.** I compared every must-block and must-allow cell, and every ⁺ marker, against the `MUST_*` and `ARGV_*` tables. None is missing.
- **`--argv` probes of `_gh` / `_pflag` (`builder_guard.py:221-392`).** All of these are blocked:
  - `gh api -X GET -X PUT x`, `--method=GET --method PUT`, `-iXPUT`, `-X=PUT`
  - `gh pr create --draft -d=false`, `--draft=0`, `-- x`
  - `gh auth status -h github.com -t`
  - `gh --repo` and `gh -R o/r` with no verb

  These are allowed, correctly: `gh pr create --draft --title=--draft=false` (that word is the title), `gh api -X get x`, and `gh -R o/r --repo x pr view 5`.
- **Wrapper option parsing (`_after_options`, `:402-436`).** I checked every option in `_WRAPPERS` against coreutils, util-linux and bash. No option is classed as value-taking when it takes none, or the other way round, so the `gh` word is never swallowed as an option value. An option the hook cannot read returns `None`, and the line is then blocked when it names `gh`.
- **The shim (`guard.py:42-53`).** It does not let `gh` run without the allow answer:
  - The hook's stdin comes from `</dev/null`.
  - An exit 0 alone, another stdout line, or an exit 2 all block.
  - A failed write of the allow answer raises inside the `try` (`:667-674`) and ends as a 2.
  - `gh`'s own stdin is kept for the `exec`, so `--body-file -` still works.

## Findings

- NEEDS-HUMAN [human] — **`gh pr create --draft --recover <file>` can open a non-draft PR.** `_PR_CREATE` (`template/.claude/hooks/builder_guard.py:168-171`) allows `--recover` because the brief's flag list names it, and my argv probe returns `pdca-guard: allow` for this command. As I remember gh's source (I could not check it offline), `--recover` unmarshals the JSON file into `IssueMetadataState`. That struct carries `Draft`, and it is applied after `--draft` has set the state. A recovery file holding `"Draft": false` would then produce a ready PR. gh writes such a file itself when a non-draft create fails. This breaks the brief's invariant "a leaf may open a DRAFT PR" in a way that fits the brief's own threat model of a confused model, but the allow-list is the brief's. Dropping `--recover` changes the Success criterion, so a human must decide.
- NEEDS-HUMAN [human] — **A realistic Markdown PR body may still be blocked in the brief's headline idiom.** The must-allow heredoc cell (`template/tests/test_guard_shim.py:153-154`) holds plain text, `fixes gh pr merge handling`, with no brackets and no backticks.
  - The patch's own evidence says bashwalker 0.2.1 distrusts quoted text that holds brackets plus a substitution or backticks. That covers even literal single-quoted text: see `template/tests/test_guard_parser.py:96`, the docstring at `builder_guard.py:43-44`, and the untrusted block at `:508-509`. The new `template/CLAUDE.md.jinja:47-48` already tells the model to use `--body-file` for such bodies.
  - A body with Markdown links and inline code, written as `--body "$(cat <<'EOF' … EOF)"` (for example `- fix `x` in [docs](url)`), is therefore plausibly still exit 2. That is the false block the Defect names.
  - I could not run it without bashwalker. Adding that body as a must-allow cell would settle it. If it blocks, a human must decide whether the `--body-file` workaround satisfies the Success criterion, or whether #957's untrusted rule needs a carve-out (out of this slice's scope).
- NEEDS-HUMAN [human] — **The patch edits #957's regression guard, which the brief says stays unchanged.** The brief's Test file section says `template/tests/test_guard_parser.py` is "unchanged, must stay green". The patch flips three expected verdicts there (`:94`, `:96`, `:100`) and rewords its docstring (`:7-8`, `:77-86`). The edit cannot be avoided: #957 pinned main's false allow `FOO=1 gh pr merge 5` → 0 and main's false block on the quoted comment, and the brief's must-block and must-allow cells require the opposite. Still, this is a deviation from an explicit brief constraint. It also changes what #957's "unchanged verdicts" guard asserts. Sign-off should accept it on purpose rather than let it pass unnoticed.
- NEEDS-HUMAN [impl] — **Several edited doc passages lack what the brief's Scope says each must carry** ("says `git` is not judged … and lists the stated limits"):
  - No `git` clause and no limits: `template/.claude/agents/publisher.md.jinja:17-20`, `template/PCDA/quality-cycle/05-repository-integration.md:235`, `docs/09-configuration-reference.md:198`, `template/pdca.toml.jinja:778-779`.
  - `git` clause but no limits: `template/AGENTS.md.jinja:15-20`, `template/README.md.jinja:160-162`, `template/docs/fork-discipline.md.jinja:83-85`, `docs/05-check.md:1544-1546`.
  - If `build-notes.md` (withheld from me) does not justify each of these line by line, add the short `git` / limits clause.
- NEEDS-HUMAN [human] — **Toolchain unavailable; the text-mode part of this review is provisional.** I could not re-run any `--command` or JSON-mode verdict, including the Markdown-body case above. Those verdicts rest on the frozen C4 and T3 logs and on reading the code.
- **Note only, outside the confused-model threat model:** a line that names `gh` can still run it through code that bash builds from a variable at run time. Examples are `X='$(gh pr merge 5)'; gh pr comment 5 --body "${X@P}"` (the hook exempts `@P` as one word, `builder_guard.py:138-143`) and `declare -i n; n='a[$(gh pr merge 5)]'`. I confirmed on bash 5.3 that both forms run the inner command. Neither is in the stated limits (`builder_guard.py:46-53`). I suggest naming "code bash evaluates from a variable's value (`${x@P}`, arithmetic on a string)" there. This is not a refutation.

<!-- pdca:leaf-complete -->
