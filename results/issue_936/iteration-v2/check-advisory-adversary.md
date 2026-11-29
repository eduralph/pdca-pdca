# Adversarial review — issue 936 (claude Check leaf always runs under the seeded policy)

Result: I could not refute the main fix. The red→green proof is real and runs through the production code. I found one concrete input that gets past the confinement check, but it needs an odd config. Two more items need a human decision.

## Refutation attempts that failed

- **The red→green proof holds.** `gate-logs/C4-verify.log:121-123` shows 116 tests OK with the fix. `gate-logs/C4-verify.log:1416-1418` shows 96 failures with the production change reverted. Of the 16 tests the patch adds or renames, only `test_a_stub_check_leaf_never_reaches_the_seed` passes before the fix, and that is correct: it guards behaviour that `main` already has. I re-ran `tests.test_driver_slice` on the patched tree and got 116 OK.
- **The tests exercise production code, not a copy.** `template/tests/test_driver_slice.py:614-630` and `:667-680` call the real `_run_review_sandboxed` and `_run_advisory_sandboxed`. Only the process start (`progress.run_with_heartbeat`) or `_invoke` is replaced. The C5 row's pass in `check-gates.json` is empty ("patch adds no new test file — nothing to assert"), but its claim still holds when you read the tests.
- **The round-1 holes are closed.** I ran `_claude_check_leaf` (`template/src/pdca_harness/leaves.py:4083`) against about 95 argv. Results:
  - Refused: `bash -lc`, `sh -c`, `zsh -o pipefail -c`, `bash -c -- '…'`, `env -S "bash -lc '…'"`, `env -S 'claude\_-p\_--settings\_/x'`, `sudo -iu bob`, `sudo --login`, `env --ch=…`, `--setting-sources project,user`, `--setting-sources=`, and a trailing `--settings` with no value.
  - Confined, as they should be: `npm exec <pkg> -- -p`, `npx --prefix /x <pkg>` (`--prefix` does not change npm's run directory), and `env -S 'claude -p \c --settings /x'` (env drops everything after `\c`).
- **Codex is unchanged, criterion (g).** At `template/src/pdca_harness/leaves.py:4355-4371`, a profile with `claude=False` and no `settings_scope_argv` takes the same branches as before the patch.
- **A failed seed refuses the leaf.** Any exception in `template/src/pdca_harness/leaves.py:4398-4418` raises `_LeafNotSpawned` for a claude leaf. `_refuse_unspawned` (`:4501-4520`) then writes a settled log and a `_FAIL_STARTUP` placeholder.
- **The symlink case is now tested.** Round 1 asked for a test where `~/keys` links to `~/.ssh`. It is now pinned at `template/tests/test_driver_slice.py:2287` and `:2323`.

## Findings

- NEEDS-HUMAN [impl] — **A `--` in the claude command's own argv puts the harness's flag after end-of-options, and the leaf is still reported confined.** `_launch` returns the words after the command as `tail` (`template/src/pdca_harness/leaves.py:4012-4018`). `_claude_check_leaf` (`:4083-4121`) never checks that tail for `--`.
  - Failing case: with `family = "claude"` or no family, `argv = ["claude", "-p", "--"]` returns `_Confinement(claude=True, refusal="", scoped=False)` (I ran this). `_invoke` appends the role, scope and stream flags after argv (`:633-635`, `:675`). So the CLI gets `claude -p -- --agent reviewer --setting-sources project --output-format stream-json --verbose`.
  - Claude Code reads everything after `--` as positional arguments. The harness itself relies on that for the interactive seed (`template/src/pdca_harness/families.py:109-112`). So `--setting-sources project` never takes effect, and the CLI loads the operator's user and local settings next to the seed. That is the state the patch refuses for `bash -c`.
  - `env -S "claude -p --" x` behaves the same way. `["claude", "-p", "--", "--setting-sources", "project"]` is worse: it gets `scoped=True`, so the harness adds no flag at all.
  - The config is unusual, and the likely outcome is a leaf that fails on bad arguments. But it breaks the "refuse when it cannot be confined" rule.
  - Fix: refuse in `_claude_check_leaf` when `"--"` is in `launch.tail`, and count only a `--setting-sources` that comes before it toward `scoped`. Add rows for this to the `refused` table at `template/tests/test_driver_slice.py:2150`.
- NEEDS-HUMAN [human] — **The blocking live check has no evidence, yet the overall result is pass.** `brief.md:10` calls the by-hand re-run of #935's check (h) BLOCKING and "part of the success criterion, not optional". That check runs against the real seed, with no `[leaves.sandbox]` key and the `/usr/local/lib/crpdca/bwrap` link first on PATH.
  - `check-gates.json:3` reports `"overall": "pass"`, but no row covers this check.
  - I can't see whether the bundle ships the `MANUAL-VERIFICATION.md` item. It is not in `patch.diff` or in my inputs.
  - None of the offline evidence shows that the CLI actually starts with `failIfUnavailable: true` and `--setting-sources project` and no exemption. On this host, stock `/usr/bin/bwrap` fails, so for now the pass covers only the offline legs. If the item is missing from the bundle, the builder left it out and must add it.
- NEEDS-HUMAN [human] — **Claude is detected only through a fixed list of launchers. With no family set, any other wrapper still runs claude without the seed.**
  - With `family` empty, `generic` or `other`, each of these returns `claude=False`, so the leaf gets no seed, no flag and no refusal (I ran each one):
    - `["mise", "exec", "--", "claude", "-p"]`
    - `["direnv", "exec", ".", "claude", "-p"]`
    - `["ionice", "-c3", "claude", "-p"]`
    - `["flock", "/tmp/l", "claude", "-p"]`
    - `["xargs", "claude", "-p"]`
    - `["firejail", "claude", "-p"]`
    - `["unbuffer", "claude", "-p"]`
    - `["script", "-qc", "claude -p", "/dev/null"]`
  - That is the behaviour from before #936, which the invariant at `brief.md:7` ("never runs without") rules out. The list lives at `template/src/pdca_harness/leaves.py:3777`.
  - A related case: under `family = "claude"`, `["su", "-c", "claude -p", "bob"]` is reported confined. But `su -c` hands the words after it to the shell as `$0`, `$1`, …, the same as the `bash -c` case the patch refuses.
  - `docs/05-check.md:910-920` admits this limit ("a launcher it does not know … hides the CLI the same way"). The brief's own Detection list is also narrower than what was built. So this does not break the spec, but the invariant still has a documented hole.
  - The decision for the human: accept that as the trust boundary, or fail closed for unrecognized commands. A simple fail-closed rule ("any argv word named `claude`") would clash with the brief's `codex exec -C ~/src/claude` row, so it would need to be narrower.
  - Either way, adding `su` and `runuser` to `_LAUNCHERS` with `-c` / `--command` as a command-line option is a cheap fix for the `su` case.

<!-- pdca:leaf-complete -->
