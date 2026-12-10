# Advisory code review — issue #1031 (codex builder argv confinement)

Lens: correctness bugs the patch introduces, and reuse/simplification. Line numbers are on the patched target at `$PDCA_TARGET`.

**Verdict: no correctness defects found.** I traced the paths that matter, and they fail closed or roll back:

- **Partial state on failure.** `_codex_launch` creates `<out>/tmp` and sets `TMPDIR` (`template/src/pdca_harness/leaves.py:5809`). It runs inside the pre-launch `try`. Any refusal after it (rubric, prompt, `record_launch`, seed check) reaches `except BaseException: _drop_output_dir(cfg, out)`, so no stray `tmp` is left behind.
- **Cleanup once the builder stops.** After launch, `_drop_builder_tmp` runs in the inner `finally:` before `_after_builder`, and it never raises (`leaves.py:5833`). That covers the ok, failed, raised and `_RetryHalt` endings.
- **Retry scratch.** `_fresh_builder_tmp` (`leaves.py:5845`) refuses the retry when the old `TMPDIR` cannot be removed or the new one does not read back empty. So the guard fails closed.
- **Screened argv matches the spawned argv.** The screen and the spawn both build the argv through `_spawn_argv`, with the same `_BUILDER_STREAM` value and the same `profile` (`leaves.py:6285`). `_invoke_leaf_resilient` passes `**kw` through unchanged (`leaves.py:1123`), so the screen reads exactly what is spawned.
- **Unrecognised or ambiguous input counts as unconfined.** This holds in `families.codex_argv_unconfined` (`template/src/pdca_harness/families.py:337`):
  - `-s`/`--sandbox` with no value adds an empty mode, which reads as unconfined.
  - A quoted, upper-case or spaced-dot key never counts as confinement, and still counts against it.
  - A temp-root key counts only when its raw value is exactly `true`.
  - The broad `sandbox`/`permission` substring check runs on the case-folded key, so it can only make the result stricter.
- **`_invoke` refactor.** Interactive spawns still get the seed separator right before the seed. They still never get stream flags, because `_stream_on` now checks `not leaf.interactive`, which is what the old branch order did implicitly. The memory-cap prefix still goes first. `_exec_watched` still reads `argv[at]` as the command.

Findings (all P3, advisory):

- **Reuse:** `_codex_unconfined` writes out its own `[("instance root", cfg.root), ("bundle root", cfg.bundle_root), ("bundle", d)]` list and calls `_output_base(cfg)` separately (`template/src/pdca_harness/leaves.py:5884`). `_fenced(d, cfg)` (`leaves.py:4030`) already returns those same four protected roots with their labels, and its three existing callers use it (`:4054`, `:4086`, `:4109`). Iterating `_fenced` would keep a fifth protected root, if one is ever added, from silently missing the codex screen. The one difference is the output-base exemption (`not _inside(p, staging)`), which could key off the label. Simplification only; it does not change behaviour.
- **Simplification:** `_role_injection`'s `flag` branch now returns `_role_argv(...)` (`template/src/pdca_harness/leaves.py:130`). But `_invoke` keeps only `[1]` (the prompt prefix) and gets the role argv again through `_spawn_argv`. So the flag argv is computed twice and thrown away once. Behaviour is the same, but it would be simpler for `_role_injection` to return `[]` for `flag` and let `_role_argv` be the only place the role argv is built. `_invoke` is its only caller (`leaves.py:814`), so nothing reads that `[0]`.
- **Test gap (minor):** the docs and the `codex_argv_unconfined` docstring say a `--` followed by other words makes the argv unconfined (`families.py:337`; `docs/04-do.md`, the "How the codex builder is confined" section). No cell in `template/tests/test_builder_sandbox_codex.py` covers it, e.g. `[*CONFINED, "--", "x"]`. The brief's success criterion does not require one, but the rule is otherwise untested.
- **Gate note, not a code finding:** T3 still fails on `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets` (claude publisher, PATH mismatch). The rendered-instance `test_render_then_slice` fails along with it (`gate-logs/T3-suite.log:2107`, `:5915`, `:83`). Nothing in this diff touches the publisher's environment or PATH. Earlier rounds traced the failure to the host, and it reproduced the same way before and after the patch. Re-confirming it on a clean host is already in the carry-forward; I am not raising it again here.

No NEEDS-HUMAN items from this lens.

<!-- pdca:leaf-complete -->
