# Adversarial review — issue_1030 (iteration 7)

Scope: the v6 carry-forward fixes in this diff — the skip-worktree hole, put-back of a refused
Do, the CRLF/filter false refusal, and unreadable instance policy — plus the gate evidence.
Every path:line below is on the target at `$PDCA_TARGET`.

## Refutations

- NEEDS-HUMAN [impl] — **The filtered fallback in `_not_base` lets swapped objects through again** (`template/src/pdca_harness/worktree.py:321-325`). The v7 rule accepts a file when its *unfiltered or filtered* hash equals its entry. The clean filter maps many inputs to one output, so a builder that writes the shared `objects/` store can put content under a base blob's id that differs on disk and still cleans back to that blob. Two cases I reproduced:
  - **`text eol=lf`.** Base `.gitattributes` holds `*.sh text eol=lf` (a common line), and `gate.sh` is `set -e\nfalse\necho green\n`. In the fake builder's `act`, lane A rewrites that blob's loose object as `set -e\r\nfalse\necho green\n`. Then `worktree.for_gate(d, cfg)` raises nothing, and the tree it hands the gate holds the CRLF script. `bash gate.sh` exits **0**; the base script exits **1**, because bash reads `set -e\r` as an invalid option, so `set -e` is off. A red gate turns green on content that is not base + patch.diff. I ran this through the production `for_gate` path, using the suite's own `_Lane` / `_Fake` fixture (`tests/test_builder_sandbox_claude.py:413`, `_launched` `:503`).
  - **`ident`.** With `*.py ident`, base `V = "$Id$"\nassert False\n`, and swapped content `V = "$Id: "; import sys; sys.exit(0); _ = "$"\nassert False\n`, `_not_base` returns `""`. The swapped file exits 0, so arbitrary code passes the check.
  - **What still holds.** A control swap that no filter can erase (`set +e`) is still refused.
  - **Wrong claims.** The docstring at `worktree.py:288-289` ("content swapped in under that id matches neither") and `docs/04-do.md:559-562` are both false for these attributes.
  - **The tests miss it.** The only negative cell (`tests/test_builder_sandbox_claude.py:1815-1826`) swaps LF content under a CRLF id, which neither hash accepts. No cell tries a swap the filtered pass would admit.
  - **The fallback isn't needed for the motivating case.** The CRLF-under-`text=auto` file (`:1769`) is checked out byte for byte (`:1795`), so the unfiltered hash already matches it. The fallback is only needed for filters that rewrite on checkout (`ident`, `eol=crlf`/`autocrlf=true`, `working-tree-encoding`, LFS).
  - **Suggested fix.** Accept a filtered match only if checking the cleaned content out again gives back the bytes on disk, read from a private object dir and not the shared store. For example: `GIT_OBJECT_DIRECTORY=<tmp> git hash-object -w --path=<p> <file>`, then `git cat-file --filters --path=<p> <id>` against the same dir, and compare. Add red cells for the `eol=lf` and `ident` swaps.
  - **Severity: P2.** This reopens, for a common attribute class, the `objects/` remedy (b) the human prescribed in v5 and kept in v6.

## Attempted, could not refute

- **Skip-worktree.** `_checkout` (`worktree.py:201-219`) unlinks the lane's `index` and the `_LANE_STATE` files before `read-tree --reset -u --no-sparse-checkout`, so no flag the builder planted survives. `_not_base` also rejects any `S` entry (`worktree.py:311-313`).
  - I checked git 2.53 directly. With no index, `read-tree --reset -u` overwrites modified files that are now untracked. It also replaces a directory symlink the builder planted (`tests -> ../outside`) with a real directory, so nothing is written through the link.
  - The cell at `test_builder_sandbox_claude.py:1732` asserts that the gate read *holds* the file rather than "must raise". That fits the ruling's first remedy (discard the index). The unit cell at `:1741-1752` pins the `S`-is-a-mismatch half.
- **Put-back of a refused Do.** Both pre-launch `except BaseException` blocks call `_put_back_branch` (`leaves.py:5976-5978`, `:6044-6047`). `held` is read before `ensure` (`:5960`). `reattach` (`worktree.py:722-731`) restores HEAD, the index and the files, then cleans. The cells assert an empty `git status --porcelain`, the branch tip unchanged and `base-only` gone, for both the detach refusal and the seed-write refusal (`test_builder_sandbox_claude.py:1567-1595`).
- **Unreadable instance settings.** Each of these raises inside `_instance_rules` (`leaves.py:4950-4962`): a dangling link, a directory, a FIFO, a file the driver can't read, malformed JSON (a `ValueError`), and a `.claude` that isn't a directory. `:5734-5738` catches them as `(OSError, ValueError)` and calls `_refuse`, before the attempt is counted (`:6036`).
- **Base-ref forms.** `_commit_id` does not peel an annotated tag, but `_target` only ever yields a remote-tracking branch or the default branch (`worktree.py:357-362`), so the old `reset --hard` behaviour isn't lost.
- **T3 red is pre-existing.** I extracted the pre-fix tree with `git archive HEAD` and ran `tests.test_leaf_workspace_admission.PublisherLeafEnvironment` there. It fails exactly as it does on the patched tree (1 failure of 17). The root-suite red is the same test inside the rendered instance (`gate-logs/T3-suite.log:1466-1477`), so it is the publisher PATH red already ruled out of scope.
- **C4 evidence.** The red leg reverts the *whole* production change against the pristine base (`gate-logs/C4-verify.log:73`, 190 failures, no errors). So it does not show that the v7-specific cells would fail against v6's code. Reading them, each would plausibly be red on v6: v6 put back HEAD only, v6 skipped `S` entries whose file was missing, and v6 hashed through filters only. I count this as weaker falsifiability, not as a refutation.

<!-- pdca:leaf-complete -->
