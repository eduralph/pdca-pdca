# Advisory code review — #1098 (gemini builder: argv sandbox switch + launch env)

Lenses: correctness bugs the patch introduces, and reuse / simplification / efficiency. Every citation is to the patched tree at `$PDCA_TARGET`.

**Verdict: I found no correctness or reuse defect in this diff that needs a human. Nothing here is NEEDS-HUMAN.**

## What I checked and found sound

- **Same argv for the screen and the spawn.**
  - `_gemini_launch` (`template/src/pdca_harness/leaves.py:5925-5930`) builds the argv it screens with `_spawn_argv`. It passes the same `extra`, `_BUILDER_STREAM` and `profile` that `_invoke` later uses (`leaves.py:6366-6368`). So the screen and the real spawn cannot read different argvs.
  - The memory-cap wrapper is added after `_spawn_argv` (`leaves.py:824-825`). It therefore never reaches the `argv[0] == gemini` test in `families.py:583`. A memory-bounded builder is not wrongly reported as unconfined.
  - `_invoke_leaf_resilient` retries the same leaf with the same `**kw` (`leaves.py:1059-1123`). The forced `SANDBOX` and `GEMINI_SANDBOX` values therefore never reach a different family.
- **The effective environment matches the launch.**
  - `_gemini_sandbox_env` (`leaves.py:5933-5979`) computes `{**os.environ, **env}`. That is what `_leaf_env` produces (`leaves.py:633-640`).
  - A key goes into `drop_env` only when it exists in `os.environ` under that exact spelling (`leaves.py:5970-5971`). That matches the exact-match filter in `_inherited_env` (`leaves.py:627-630`).
  - `SANDBOX` is kept present and empty rather than dropped. That closes the `.env` presence-rule hole described in the brief.
  - A mixed set of `GEMINI_SANDBOX` spellings on a case-insensitive host comes down to one upper-case key, and an enabling backend value is kept (`leaves.py:5975-5978`).
- **The argv reader fails closed.**
  - In both parses, any option spelling the reader does not know goes to `unread` (`families.py:543-546`). So does a value-taking option that gets no value (`families.py:555-557`).
  - Anything in `unread` produces the line (`families.py:595-599`). The `---sandbox=false` case from iteration 1 is covered: its body `-sandbox` is not a known name.
  - The option-value-vs-subcommand case from iteration 2 is handled. `-s` is read as an unknown string option in the first parse, so it swallows `models` (`families.py:549-554`). The subcommand check reads only the first parse's positionals (`families.py:612`).
- **An explicit off is respected.** When the argv says off, `_gemini_launch` returns before `_gemini_sandbox_env` runs (`leaves.py:5928-5929`). The environment is left alone, and `test_an_off_keeps_the_inherited_switch` covers this.
- **The tests can fail.** C4 (`gate-logs/C4-verify.log`) shows the suite red with the production change reverted and green with it applied. The tests assert on `_leaf_env(overlay, drop_env)`, not on the overlay, as the brief requires (`template/tests/test_builder_sandbox_gemini.py:121`).
- **The T3 failure is not from this patch.** The only failing test is `test_publisher_git_check_asks_with_the_environment_the_leaf_gets` (`['PATH'] != []`, `gate-logs/T3-suite.log:2107`, `:5915`). That is host-dependent issue #1066, as the iteration 3 carry-forward says. The `test_render_then_slice` failure (`gate-logs/T3-suite.log:83`) is the rendered instance running that same suite. The patch does not touch the publisher PATH.

## Minor (P3, not NEEDS-HUMAN; fix if convenient)

- `template/src/pdca_harness/leaves.py:4908-4909`: the comment on `_Launch.profile` still reads "claude's built-in, or the one a codex argv was read on (#1031)". The patch now also sets this field for gemini (`leaves.py:5929-5930`). Adding "or gemini's (#1098)" would keep the comment accurate. This is a comment only and changes no behaviour.
- `template/tests/test_builder_sandbox_gemini.py:430-433`: the docs-presence test finds where the section ends by matching heading prefixes. It ignores code fences, which is the rubric's "hand-written Markdown parsing" class. Today the section has no fenced block, so the test is correct as written. I'm noting it only because the rubric names the class, and it does not need to be fixed in this PR.

<!-- pdca:leaf-complete -->
