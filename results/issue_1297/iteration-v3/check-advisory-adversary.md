# Adversarial review: #1297, iteration 3

**Verdict: the red→green proof holds, but I found two gaps in leg (e).** In both, a command fails on the host, and what it did to the record lets a row's later write pass as evidence. I reproduced both on the patched tree with the project's own killed-driver fixture (`_Commands._outlived`) and a stub `gh`.

## Findings

- NEEDS-HUMAN [impl] — **`publish` deletes the leftover record when `gh pr create` fails, and the re-run it then advises pushes the row's patch.** Location: `template/src/pdca_harness/publish.py:617`, through the second `_settle_all([d])` at `template/src/pdca_harness/unfinished.py:1171`.
  - **Steps:** bundle 7 is COMPLETE with its texts, and `pdca gates 7` was killed while its row still runs. `pdca publish 7` pushes, `gh pr create` exits 1, and `publish` exits 1 with "This is NOT done" and "re-run `pdca publish 7`". The record is already gone. The row then writes `patch.diff`.
  - **Result:** the bundle reads `COMPLETE`, not `HELD`. The advised re-run exits 0 and force-pushes the row's patch: `f` on `fix/7-hold` goes from `fixed` to `forged`.
  - **Control:** if the push itself fails, the record stays and the bundle reads `HELD`. `revert` also keeps its record when its push works and `gh pr create` fails.
  - **Why it counts:** (e) says that a `publish` that fails on the host leaves the record. The brief's "goes only once that step has worked" sets the earliest moment for removal, so keeping the record here does not break it.
  - **Possible fix:** when `pr_failed`, leave only `publish.json` out of the record and keep the rest.
  - **Test gap:** `test_so_does_one_that_the_host_refuses` (`template/tests/test_unfinished_commands.py:1120`) makes `publish` fail only at the push.

- NEEDS-HUMAN [human] — **A failed attempt stops the record from covering the files it wrote, so the next command acts on what a row plants there.** Location: `template/src/pdca_harness/merge.py:885` and `:946`, `template/src/pdca_harness/publish.py:111` and `:1948`, through `_without` at `template/src/pdca_harness/unfinished.py:642`.
  - **Merge mode:** the PR is unmarked. Attempt 1 marks it, and the host refuses `gh pr ready`. The row then plants a `publish.json` that names `pull/666`. The bundle reads `COMPLETE`, and attempt 2 runs `gh pr ready` and `gh pr merge` on `pull/666` and exits 0. (Stub host, `merge_requires = "required"`.)
  - **Control:** with a PR that was already marked, attempt 1 writes nothing, the same plant reads `HELD`, and attempt 2 asks the host for nothing.
  - **Publish:** the texts were drafted by `publish` and the push failed. The row then replaces both texts, and the next `pdca publish 7` opens the PR with the title "planted title". No T4 check was configured in this run; with one, a planted text only has to pass it.
  - **Why a human:** the last sign-off ruled "leave out of the record only what the driver itself writes there", and the code does that. ADR-0026 (`docs/design/adr/0026-an-unfinished-beat-holds-its-bundle.md:72`) says that such a change does not hold the bundle, but not that the next command then acts on it.
  - **Decision:** either accept this and state it in the ADR, or have the record keep a digest of what the driver wrote instead of dropping the name. The second changes what the record stores, which the brief put out of scope.

## Smaller points, not worth a round

- `template/src/pdca_harness/unfinished.py:1199`: with no leftover record, if the path of bundle 7 becomes a link to bundle 8 during the push, `publish` overwrites the `publish.json` of 8 and exits 0. The test skips this case on purpose (`template/tests/test_unfinished_commands.py:1571`). It needs something other than a dead beat to swap the directory.
- `template/src/pdca_harness/cleanup.py:651`: `pdca cleanup 7` on a held bundle exits 2 with only the login message when `gh` is not logged in. (a) asks for exit 1 and the hold line. Nothing is changed or closed.

## What I tried and could not refute

- **C4:** reproduced. Patched tree: 64 tests pass. Production code from the base commit with the new test file: 237 failures, 0 errors, and 58 of 64 tests fail. The six that stay green are controls or behaviour the base already had, such as `test_a_batch_goes_on_without_it_and_its_partners_are_driven`.
- **Could the tests pass for the wrong reason?** They start the real CLI in new processes and kill it with SIGKILL. I ran twelve mutants against the new test file, and it caught all twelve. They removed the judgement before a push, a PR close, a merge, an issue close and the first filed issue, and also hit the link-safe write, the end-of-run report, the base guards and the reads of held briefs.
- **A `Conflicts with` partner of a bundle held right after its push:** not built, whether the row forged the patch, emptied it, or changed the target in the brief.
- **CRLF texts:** the tracker link is still corrected, and body and title are sent as expected.

## On the gate record

- C5 only shows that the test file imports `pdca_harness`. The stronger evidence that it exercises production is the subprocess runs above.
- T4 is deferred in `check-gates.json`, so `overall: pass` says nothing yet about the PR texts.
- I did not re-run T3. Its log shows 4722 driver tests OK, 5 skipped.

<!-- pdca:leaf-complete -->
