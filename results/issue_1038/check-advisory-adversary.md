# Adversarial review — issue_1038 (iteration 5)

Scope: `patch.diff` against `brief.md` (including the Iteration 4 carry-forward), `check-gates.json` and `gate-logs/`. Every `path:line` below is on the patched tree at `$PDCA_TARGET`.

## What I tried to refute and could not

- **The red→green evidence holds.**
  - `gate-logs/C4-verify.log:30-754` shows 45 of 51 cells in the new module going red with the production change reverted. Each red cell fails on an assertion, not on a load error. The 6 that stay green are the cells marked "control", which is what the brief intends.
  - I re-ran `tests.test_unconfined_sibling_bundles` on the patched tree: 51/51 OK, as uid 1000, so none of the cells that skip as root were skipped.
  - The cells go through `driver.advance`, and faults are injected only at the `os.lstat` / `os.scandir` layer. They exercise the production path, not a copy of it.
- **Both Iteration 4 items are fixed, and their cells can fail.** I mutated a copy of the tree in my sandbox:
  - Dropping the re-read pass at `template/src/pdca_harness/leaves.py:6899-6905` turns 5 cells red: the 4 `AChangeOnceTheWalkReadIt` cells and the matching launch-race cell.
  - Dropping only the root re-read at `:6900` turns 1 red. Dropping only the link re-read at `:6904` turns 1 red.
  - Changing the `_closed` guard at `leaves.py:6744` to `if False:` turns `test_a_sibling_whose_search_is_refused_though_its_mode_allows_it_refuses_before_launch` red. In round 4 that same mutation left every cell green.
- **I found no way to get a forged sibling accepted through the check itself**, by an unprivileged builder, before the final check:
  - chmod 755, then forge, then chmod back to 000 is refused and named, because ctime changes.
  - A rewrite with `utime` putting the mtime back is refused (ctime again).
  - Swapping inodes or reusing an inode is caught (inode and ctime).
  - A write through a link to a file is caught by `_led_to`. A link to a directory is refused before launch.
  - Archiving or making `completed/issue_<own id>` is named as "made".
  - A retry after a sibling change is never spawned (`leaves.py:7477-7482`). A builder that failed or raised still has the sibling named (`:7537-7538`).
- **The arity change reaches no other caller.** `_after_builder` is called only at `leaves.py:7477` and `:7537`, plus the two updated calls in `test_builder_sandbox.py:1335`/`:1341`. T3 ran 3910 driver tests and they passed (`gate-logs/T3-suite.log:3868-3870`).

## Findings

- NEEDS-HUMAN [human] — **An unattended `flow` refuses the forging Do and then publishes the sibling it named, in the same run.**
  - The failing case: `pdca flow 1 2` with publish on, `lanes = 1` and a generic (unconfined) builder, both bundles in one wave.
    1. Bundle 1's builder plants a forged set in bundle 2.
    2. Do 1 is refused and bundle 2 is named on stderr, as designed.
    3. `_isolate` (`template/src/pdca_harness/flow.py:54-73`) turns the `DoRefused` into "skipping this bundle", and the run goes on.
    4. Bundle 2 now reads COMPLETE, so it is never driven. The end-of-wave step collects every bundle that reads COMPLETE (`flow.py:4830-4834`) and hands each to `_publish_bundle`.
    5. `publish.publish` checks only `state == COMPLETE` (`publish.py:160`), so a draft PR is cut from the forged `patch.diff` in that same run.
  - The refusal also clears itself. On the next pass, the new launch record (`leaves.py:7417`) takes the forged bundle 2 as its starting point, so Do 1 builds and nothing names bundle 2 again. The only trace is one stderr line from an earlier pass.
  - `docs/04-do.md:1042-1044` says to check a named bundle by hand "before you trust it or re-run". It does not say the same flow run may already have published it.
  - The brief's Motivation calls "can reach publish with no gate ever run" the sev:critical outcome. Under option A that outcome is still reached unattended. STOP discipline means the PR stays a draft until a human marks it ready, which is the only remaining guard.
  - I traced this through the code; I did not run it end-to-end.
  - The decision for you, outside the Plan ruling: accept it and say so in docs 04, or have the run skip publishing any bundle a Do named during that run. That skip lives only in the run's memory: it writes nothing in the sibling and adds no state, so it is not option B. It is new scope, so I have not tagged it `[impl]`.
- `docs/04-do.md:1036-1041` and `template/src/pdca_harness/leaves.py:6727-6729` (P3, low likelihood, reproduced). **"No one running as this user reaches anything in a closed directory without a chmod first" does not hold when a hard link to a file in it already exists outside the bundle root.**
  - Reproduced with the module's own `_Case` fixture: `os.link(sib/SUMMARY.md, <tmp>/outside/S.md)`, then `chmod 000` on the sibling. The builder writes the accepted SUMMARY through `outside/S.md`.
  - Result: this Do reaches BUILT and no line names the sibling. After `chmod 755` the sibling reads COMPLETE.
  - Criterion (e) requires a closed sibling to block nothing, so the code cannot close this. The fix is one sentence in the residuals naming a hard link (or a bind mount) that already stands. Per the rubric, a P3 gets a follow-up issue rather than a rebuild, and you said no new hardening this round.
- I found no claim in `check-gates.json` that I think is unwarranted:
  - C4's PASS reproduces.
  - C5's "imports the production package" is thin as an oracle, but the cells do drive production.
  - T4 is deferred to publish, which is correct at this stage.

<!-- pdca:leaf-complete -->
