# Advisory code review — issue #1031 (codex builder: argv confinement)

Lenses: correctness bugs the patch introduces, and reuse/simplification. All citations are on the patched target at `$PDCA_TARGET`.

## Findings

- NEEDS-HUMAN [human] — **`--approve-for-me` is a widening channel that no row of the table covers.** `codex exec --help` on this host (codex-cli 0.172.0) lists `--approve-for-me`: "Route approval requests through automatic review using the workspace-write sandbox". An escalation request (a command run outside the sandbox) then gets approved without a human. Neither `_CODEX_OFF` (`template/src/pdca_harness/families.py:212`) nor the `-c` key screen reads it: the key screen catches only keys containing `sandbox`/`permission`, so `-c approval_policy=…` is not read either. So `codex exec -s workspace-write --approve-for-me` reads as confined. The brief's rule for a channel the help shows that no row covers is "recorded in build-notes as a NEEDS-HUMAN item and gets no code". build-notes is withheld from me, so I can't tell whether it was recorded. The human should decide whether to add a row now or log it as a residual in `docs/04-do.md`.
- **Reuse (P3, cleanup only):** in `_codex_unconfined`, the `fixed` list at `template/src/pdca_harness/leaves.py:5860` restates the instance root, bundle root and bundle triple that `_fenced` already returns (`template/src/pdca_harness/leaves.py:4029`). `_fenced` also returns the output base, which `_codex_unconfined` handles separately through `_output_base`. Taking the first three entries of `_fenced(d, cfg)` would leave one list of fenced paths, so the two can't drift apart. Not a defect.

## Checked and found sound (no finding)

- **The `_invoke` refactor keeps the spawned argv the same.** `_spawn_argv` and `_stream_on` (`leaves.py:205-235`) keep the old order: cap, then argv, role, mapping, extra and stream. An interactive spawn now carries the seed separator inside `argv` instead of adding it next to the seed. `_exec_watched` (`leaves.py:926`) inserts only at `at = len(cap)`, so the words reach the child in the same order. `_role_argv` matches the old `flag` branch.
- **The `_git_denies` → `_git_writes` extraction changes nothing.** It returns the same lists for both the lane and no-lane cases. The codex grant at `leaves.py:5821` matches the brief ("the tree's git dirs"). `_GIT_SHARED` is just `objects` (`leaves.py:4871`).
- **TMPDIR lifecycle.**
  - It is made at `leaves.py:5825` inside the pre-launch `try`, whose `except BaseException` drops the output directory.
  - It is removed in the builder `finally:` before `_after_builder`.
  - On a retry it is made again at `leaves.py:6232`. If a leftover non-directory can't be removed, `mkdir(exist_ok=True)` raises inside `prompt_for`. `_invoke_leaf_resilient` (`leaves.py:1141`) then records a failed leaf rather than a retry on a stale TMPDIR, so it fails closed.
  - Tests cover success, failure, raise and four retry residues.
- **The parser fails closed on the edge cases I tried:** a valued option with no value (`-s` at the end gives mode `""`, read as unconfined), `--` followed by words, quoted or case-changed keys (they count against confinement, never for it), and a temp-root key set to anything but a raw `true`. The variadic `-i/--image` can't hide an option: a word after it that starts with `-` is still parsed as an option.
- **Validation:** `resolve` (`families.py:213-218`) checks only the new key and gives the message shape the brief asks for. Existing keys still pass through.
- **The T3 runtime failures don't come from this diff.**
  - `test_render_then_slice` hit a live `overloaded_error 529` (`gate-logs/T3-suite.log:83-93`).
  - `PublisherLeafEnvironment` failed on a `PATH` mismatch for the claude publisher (`gate-logs/T3-suite.log:2106`, `:5914`). The patch doesn't touch leaf env or PATH handling, and earlier rounds recorded this failure as host-dependent.

Apart from the one NEEDS-HUMAN scope item above, the diff is clean on both lenses.
<!-- pdca:leaf-complete -->
