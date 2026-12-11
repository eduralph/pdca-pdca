# Adversarial review — issue_1038 (unconfined-builder-sibling-bundle-forgery), round 4

Inputs: `patch.diff`, `brief.md`, `check-gates.json`, `gate-logs/`. Grounded on `$PDCA_TARGET` (the patch is applied there). I ran every probe under a scratch TMPDIR, as uid 1000, so the cells that skip as root did run.

## Evidence: re-run, and it holds

- C4 holds up. `gate-logs/C4-verify.log` shows 39 of 45 new cells red on the base, all as assertion failures (not load errors). The 6 that pass are the 6 marked "control". I re-ran `tests.test_unconfined_sibling_bundles` on the patched target: 45/45 green. The extra red in `test_builder_sandbox.py:1336` comes only from the tuple-arity change, and the gate verdict does not rest on it.
- The tests reach production code: they go through `driver.advance`, with only `_invoke_leaf_resilient` / `_invoke` and OS calls faked. I also mutated production in a scratch copy, and each change turned cells red:
  - `_SIBLING_TRIES = 1` (`leaves.py:6695`): 4 red.
  - ctime dropped from identities (`:6876`): 7 red.
  - the per-directory post-read `held(...)` disabled (`:6887`): 2 red.
  - the after-walk chain check removed (`:7021`): 2 red.

  So these cells can fail for the right reason. They are not tautologies.

## Refutation attempts that did not land

- I looked for a driver write under the bundle root while the builder runs with `lanes = 1`, which would refuse every Do. I found none:
  - claims live under `process_dir` (`drive_claim.py:85`);
  - the output directory sits beside the instance (`leaves.py:3385`);
  - lanes are the only threads (`flow.py:1037`).
- These all changed an identity the walk compares, and each was caught:
  - a rewrite that restores size and mtime (ctime);
  - a write through a hard link or a link to a file (`_led_to`);
  - a sibling renamed away and back during the check;
  - a swap of two siblings;
  - a new `completed/` holding a new archive.
- The retry path keys on `watch`, not on the `""` argument (`:7462`), and does not name a sibling twice (`:7523`).
- On the (h) paths, the sibling line is printed inside the check. The builder's own error still propagates.
- No template twin drifted. `template/docs/` has no copy of docs 04 or 09, and `pdca.toml.jinja` carries the new comments.

## Findings

- NEEDS-HUMAN [human] — `template/src/pdca_harness/leaves.py:6922`, `:6777`, `:6865` (also `docs/04-do.md:1000-1012`). The patch refuses every unconfined Do before launch while certain shapes stand anywhere under the bundle root outside this bundle. This goes beyond the Plan:
  - Brief Design §2 says unreadable entries are "recorded as unreadable, together with their own identity".
  - Brief Cases say "same identity after → no finding".
  - Brief (e) says "one unreadable sibling never blocks every Do".

  Concrete cases, verified: each of these refuses every unconfined Do, on every pass, until someone changes the tree.
  - A `results/completed` that is a symlink to another disk. `config.py:551` calls `completed/` "a manual archive convention", and the cell `test_an_archive_that_is_a_link_to_a_directory_refuses_before_launch` pins this as intended.
  - A single `loop -> loop` symlink inside any archived bundle. My probe was refused before launch, and so was the next Do.

  The documented remedy for a linked `completed/` is a bind mount, which needs root. For such an instance this is option C in effect, and option C was ruled out at Plan because it "breaks generic-family instances on `copier update`".

  Some of these shapes do have to refuse, because recording them alone would let a forgery through: a directory you can search but not list, and a link into an unsearchable directory. A looping link does not need to: like `_DANGLING`, it could be recorded as a terminal marker, and any change that makes it resolve would then differ. The human should confirm, or narrow, which shapes refuse at launch.
- NEEDS-HUMAN [impl] — `template/src/pdca_harness/leaves.py:6744-6746` (P3, test gap). Nothing tests the fail-closed branch in `_closed` for a refused search that the mode does not explain (an ACL deny or a security module). I replaced the branch with `if False:`, which treats any refused directory as closed and compares it by its own identity only. All 45 cells stayed green; the rubric says "a test must be able to fail".

  A one-cell fix, verified both ways: set the sibling to `0o755`, then `self._refused_before_launch(lambda: _forge(self.sib), _Faults(lstat_at=Path(os.path.join(self.sib, os.pardir)), err=errno.EACCES))`, and assert that the sibling and `"mode does not"` appear in the refusal. It passes on the patch and fails under the mutation ("the builder was started").
- NEEDS-HUMAN [human] — `template/src/pdca_harness/leaves.py:6872` (`if sub == own: continue`). This is pre-existing and outside the brief's scope, which excludes "this Do's own bundle directory and what is under it"; it needs a follow-up issue, not an in-PR fix. The walk leaves out this Do's bundle by its path, and the brief asks for that.

  The case: the builder moves its own bundle aside and puts a symlink to a PLANNED sibling (or an archived bundle) in its place. #920's own-bundle audit refuses the Do. But on the way out, the driver writes into the aliased sibling: the put-back rewrites `loop-telemetry.json` there, and the error capture writes `build.error.log`. Afterwards the sibling holds `['brief.md', 'build.error.log', 'loop-telemetry.json']`, and no line names it.

  `loop-telemetry.json` is driver-owned (`state.py:253`). It records which builder family ran (`leaves.py:9725`), and that choice drives the cross-family reviewer. I reproduced the same result on the base with the patch reversed, so #1038 neither causes this nor claims to cover it. It is a hole in #920's own-bundle domain, next to the line where this patch stops looking.

Attempted to refute the red→green evidence, the core detection (content, links, archives, new directories, moves, retries, failed or raised builders) and the template-in-step rule. I could not. The open items are the scope and fitness question above, one untested branch, and one pre-existing out-of-scope hole.

<!-- pdca:leaf-complete -->
