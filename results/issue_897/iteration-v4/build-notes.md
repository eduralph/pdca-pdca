# Build notes — issue 897 (child-1 of #853), iteration 4: the publisher leaf holds no host credential

Target: `eduralph/pdca-harness @ main`, built in the lane worktree
`/home/eddie/pdca/pdca-harness-0.59.pdca-wt-l0` at `a36826c` (the bundle's
`stack-base-tip`, `pdca-integration/main-r940f92e39f76`). Every `path:line` below is on
that tree with this patch applied.

This iteration starts from iteration 3's patch (`iteration-v3/patch.diff`, applied
unchanged) and answers the round-3 carry-forward. Two of its findings are one defect seen
twice (a publish copy can be left beside the checkout, and nothing removes it). The third
(live GitHub evidence) is a decision only the human can make; it is flagged below. Nothing
else in the design moved. This round's delta on top of iteration 3: `leaves.py` 34 changed
lines, `sweep.py` 56, the test module 157, `cli.py` 3, docs 03 / 07 / 08 small.

## 1. Ctrl-C while the copy is built no longer leaves it behind

**The finding.** `_publisher_copy` removed a half-built copy only in `except Exception`.
Ctrl-C raises `KeyboardInterrupt`, which is not an `Exception`, so a copy interrupted during
the clone, checkout or apply stayed beside the checkout. `run_publish`'s `try/finally` only
began after `_publisher_copy` returned.

**The fix.**
- `_publisher_copy` (`template/src/pdca_harness/leaves.py:4714`): a `built` flag
  (`:4758`, set at `:4785` just before `return dest`) and one `finally`
  (`:4792-4797`) that removes `dest` whenever it is not handed back: a failed step
  (the `except Exception` at `:4787` still prints its note and returns None), or any
  `BaseException`, which then carries on up. One cleanup site instead of two.
- `run_publish` (`leaves.py:4800`): the `_publisher_copy` call moved inside the `try`
  whose `finally` removes the copy (`:4819-4821`, `finally` at `:4831-4835`). Before, the
  call sat just before the `try`, so the hand-over had no cover. Now the copy is covered
  from the moment it exists until the session ends, Ctrl-C included.

**Why a `finally` + flag, not a context manager.** A `@contextlib.contextmanager` around
the copy gives the same guarantee, but each of the function's three early `return None`
paths (`:4739-4745`) becomes `yield None; return`, and `run_publish` gains a nested
`with`: about 10 more changed lines for no behaviour difference. The flag is 4 lines.

**Test** — `test_ctrl_c_while_the_copy_is_built_leaves_nothing_beside_the_checkout`
(`template/tests/test_leaf_workspace_admission.py:1264`). No Python is mocked. A `git`
wrapper sits first on `PATH`. For the subtest's step (`clone`, `checkout` or `apply`) it
runs the real git step, so the files land on disk. Then it sends a real SIGINT to its
parent, the test process acting as the driver (`:1283`), and keeps running
(`exec sleep 30`, `:1284`), as a slow step would. That is a real Ctrl-C. Python raises
`KeyboardInterrupt` inside `subprocess.run`, which kills the child and re-raises. Asserts:
the interrupt still stops the publish (`assertRaises(KeyboardInterrupt)`, `:1291`); the
step really ran (`fixture check`, `:1293`); no `repo.pdca-publish-*` is left; no leaf was
spawned. `_sigint_is_ctrl_c` (`:1251`) installs Python's default SIGINT handler for the
test, whatever the runner had.

**Against iteration 3's code** (scratch `mutate.py`, `v3-handler`: the old
`except Exception` cleanup, no `finally`): 3 failures, one per step, each listing the
leftover copies, e.g. `Lists differ: ['repo.pdca-publish-1831777-11rt1npf'] != []`.

`test_ctrl_c_during_the_session_still_removes_the_copy` (`:1298`) covers the rest of the
lifetime. A real spawn records what it holds, then sends SIGINT to the driver (`:1313`).
Asserts: the publish stopped, the leaf was grounded on the copy, and the copy is gone
(`_assert_grounded_on_the_copy`, `:807`). Mutation `no-session-cleanup` (run_publish's
`finally` emptied): `the copy outlived the leaf`.

## 2. The footprint sweep removes a copy a killed driver left behind

**The finding.** SIGKILL, or a closed terminal (SIGHUP; the driver installs no handler for
either, `grep signal.signal` finds none in the package), ends the driver with no
`finally`. Its copy stays beside the checkout, and `sweep.py` knew `.pdca-wt*`,
`.pdca-integ-*` and `.pdca-wt-ovf-*` but not `.pdca-publish-*`.

**Design — the overflow tree's rule, plus a marker because a copy is not a worktree.**
The sweep only ever removes what it can prove the harness made and nobody is using
(`sweep.py:1-30`; `test_sweep.py:178-233` pins this). For overflow trees, the proof is
registration in `git worktree list` plus a creator pid that is gone (`worktree.py:488-501`).
A publisher copy is a standalone clone, so registration cannot vouch for it. So:

- **The pid in the name.** The copy is now
  `<checkout>.pdca-publish-<driver pid>-<mkdtemp random>` (`leaves.py:4764-4765`). The infix
  is single-sourced as `leaves.PUBLISH_COPY_INFIX` (`leaves.py:4656`), as
  `worktree.WT_SUFFIX` and `integrate.INTEG_INFIX` are for theirs.
- **A marker file.** The driver writes `.git/pdca-publish-copy` (`PUBLISH_COPY_MARKER`,
  `leaves.py:4657`) right after `clone --no-checkout` and before the slow checkout
  (`leaves.py:4767-4771`). Any leftover that holds a work tree therefore holds the marker.
  The text names the checkout, bundle and pid for a human who finds one.
- **The sweep** (`sweep._publisher_copies`, `sweep.py:97-125`, called at
  `sweep.py:268-283`) globs `<name>.pdca-publish-*` and sorts each entry three ways:
  - not provably ours, so left alone and reported "not ours to remove": a symlink, a
    name with no pid, no real `.git` directory, or no marker (or a marker that is a
    symlink);
  - held by a live pid (`worktree._pid_alive`, the overflow probe, safe on Windows), so
    left alone and reported "owner process still alive";
  - otherwise an orphan: removed in every mode except dry run (nothing reuses a copy,
    as with overflow trees).

  Plain files are skipped. The marker is read as a file; the sweep never runs git
  inside a directory it has not proven its own.
- `sweep` already imported `leaves` indirectly (`sweep → integrate → publish → leaves`; I
  checked that `import pdca_harness.sweep` loads `pdca_harness.leaves`), so the explicit
  import (`sweep.py:41`) adds no cycle.

**Alternatives rejected, with their cost.**
- *Name only, no marker:* 5 fewer lines (3 in `leaves.py`, 2 in the sweep condition). But
  then a stranger's directory named `repo.pdca-publish-<dead pid>-x` is removed on its
  name alone. `test_sweep.py:195-206` forbids exactly that for overflow trees. Rejected on
  safety, not cost.
- *A lock sidecar held for the copy's lifetime* (the lane / integration model,
  `sweep._lane_busy_guard`): about 8 lines in `leaves.py` (create and lock
  `<copy>.lock` before the clone, hold the handle across `_invoke`, unlink after), about
  10 in `sweep.py` (try the lock, the dry-run probe, remove orphaned sidecars). And one
  more file beside the checkout per copy. Its only gain over the pid is immunity to pid
  reuse. A reused pid makes the sweep *leave* an orphan longer, which is the safe
  direction. Not worth it.
- *Writing the marker before the clone* (`git clone --template=<dir holding the marker>`)
  would close the gap where a SIGKILL during the clone leaves an unmarked directory. It
  replaces git's default template in the copy (sample hooks, `info/exclude`), which is
  not obvious to a reader. And the gap is a `--no-checkout` local clone: hardlinked
  objects, sub-second, almost no disk. The sweep reports such a leftover as "not ours to
  remove" every time it runs, so a human sees it.

**Test** — `test_sweep_removes_a_killed_publishs_copy_and_never_a_live_ones`
(`test_leaf_workspace_admission.py:1319`). The driver is the real `run_publish` in its own
Python process (`_DRIVER`, `:225`; the test's `Config` pickled; `TMPDIR` inside the fixture,
so its scratch dirs go with it; `:1341`). Its leaf is a script that reports
`$PDCA_TARGET`, then waits while its parent lives (`:1332`). Then:
1. a sweep while the driver lives leaves the copy and reports the live owner (`:1358`);
2. `driver.kill()`, a real SIGKILL (`:1362`). The copy is still there (`fixture check`,
   `:1364`), so the leak is real, not staged;
3. two strangers with a dead pid in the name: a `git init` repo with no marker (`:1368`)
   and a symlink to the real checkout (`:1371`);
4. a dry run reports `would remove 1 orphaned publisher copy tree(s)` and touches nothing
   (`:1374`);
5. the sweep removes the copy and leaves both strangers, with two "not ours to remove"
   lines (`:1377`). The real checkout's HEAD, status and remote are unchanged.

**Mutations** (each a textual change to production code, the three new tests run, the
file restored and checked byte-equal):

| Production change | Result |
|---|---|
| iteration 3's sweep (knows no publisher copies) | fails: no live-owner report, copy not removed |
| no marker written | fails: the real copy is reported "not ours to remove" |
| no pid in the name (iteration 3's name) | fails: same |
| sweep ignores liveness | fails: `the sweep removed the copy of a live publisher` |
| sweep ignores the marker | fails: the stranger is counted as an orphan (`would remove 2 …`) |
| iteration 3's build handler | 3 failures (section 1) |
| run_publish's `finally` emptied | `the copy outlived the leaf` (section 1) |

**Also updated.** `pdca sweep --help` (`cli.py:374-376`), docs 07 (`docs/07-crosscutting.md:1106-1107`,
`:1119`, and a new paragraph at `:1128-1133`), docs 08 (`docs/08-command-reference.md:448-450`),
docs 03's `$PDCA_TARGET` bullet (`docs/03-plan.md:532-537`, linking to the docs 08 entry).
Docs 07 and 08 are plain guides with no frontmatter, outside `docs-immutability.yml`
(that check covers `docs/design/adr`, `proposals` and `specs` only).

## 3. T3 Runtime: live GitHub evidence — the human's call

The finding asks the human to decide whether to accept the offline proof of the driver's
draft PR or to get live evidence. The builder may not push or open a PR, so I cannot
produce live evidence. Offline, the end-to-end cell
(`test_the_driver_still_pushes_and_opens_the_pr_after_a_scrubbed_leaf`,
`test_leaf_workspace_admission.py:1058`) runs the production `publish.publish`. It pushes
to a real local bare origin. `gh` is a recording stand-in on PATH, and the cell asserts
the driver called `gh pr create --draft` holding its own `GH_TOKEN`. It also asserts that
the driver's own environment is unchanged after the scrubbed spawn (`driver-env-changed`
empty). The driver's `gh pr create` call is the same as before this patch; the patch
changes only how the base ref is computed (`publish.commit_base_ref`). What is not proven:
GitHub accepting that call.

NEEDS-HUMAN external dependency: live GitHub host (network, plus push and pull-request rights on a repo the driver may publish to) — the driver's real `gh pr create --draft` after a scrubbed publisher leaf was not run against GitHub: offline the host is a recording `gh` stand-in (`template/tests/test_leaf_workspace_admission.py:1058`), and the builder may not push or open a PR

```toml
[[doctor.checks]]
group = "engine"
id    = "github-live"
cmd   = "gh auth status --hostname github.com >/dev/null 2>&1"
hint  = "gh auth login — only a live publish check (a real draft PR on the target) needs it; no gate does"
level = "WARN"
```

**Steps for the human** (with this patch driving an instance, for a real accepted bundle):
1. `./scripts/pdca publish <id>`. In the publisher session: `gh auth status` (not logged
   in); `env | grep -i token` (only the model CLI's own login, if any); `git -C
   "$PDCA_TARGET" remote` (prints nothing); `git -C "$PDCA_TARGET" diff --stat` (the
   whole patch, new files included); `git ls-remote https://github.com/eduralph/pdca-harness.git`
   (`transport 'https' not allowed`); `/handoff issue_<id>` (PASS). Exit.
2. Confirm the driver pushed the branch and opened the PR as a **draft**, and that no
   `<checkout>.pdca-publish-*` is left beside the checkout.
3. Optional, the new cleanup: start another publish, and while the publisher session is
   open run `kill -9 <driver pid>` from a second terminal (the pid is in the copy's name).
   The copy stays. `./scripts/pdca sweep --dry-run` reports `would remove 1 orphaned
   publisher copy tree(s)`, and `./scripts/pdca sweep` removes it.

## Refute-your-own-test (forced)

- **(a) Genuine red? Yes.** C4 (`./engine/scripts/run-verify.sh`, `PDCA_BUNDLE` /
  `PDCA_WORKTREE` set, `timeout 1200`) on the final `patch.diff`: green leg `Ran 51 tests
  … OK`; red leg (production hunks reverted, test kept) `Ran 51 tests … FAILED
  (failures=69)`, no `ERROR`, no `_FailedTest`; `PDCA-EVIDENCE: C4 PASS — red without
  the fix, green with it`. On red, the three new tests fail on the defect itself: the
  build cell with `KeyboardInterrupt not raised` (no copy is built, so nothing to
  interrupt), the session cell because the leaf's target is the real checkout, and the
  sweep cell with `the leaf was handed no copy`. That red is the whole feature missing.
  The mutation table shows each also fails for its own reason against iteration 3's code
  and against each guard removed one at a time. After C4 the worktree was again exactly
  `patch.diff` (`git diff | cmp - patch.diff`).
- **(b) Production path? Yes.** The build cell runs the production `run_publish` →
  `_publisher_copy` with the real git doing every step. The wrapper only adds the
  interrupt, and the interrupt is a real signal, not a raised exception. The session cell
  is a real spawn through the real `_invoke`. The sweep cell runs the production
  `run_publish` in a real separate process that is really SIGKILLed, then the production
  `sweep.sweep`. Stand-ins: the leaf programs are shell scripts (the brief's "stub
  publisher leaf"), and the git wrapper.
- **(c) Fixture includes the fault? Yes.** The interrupt lands after the step has written
  to disk (`fixture check: the <step> never ran` guards that it fired). The killed driver
  really leaves its copy (`fixture check: the killed driver left no copy`, asserted
  before the sweep). The live case is a real live process holding a real copy. The two
  strangers carry a pid that is provably dead, so only the missing marker or the symlink
  keeps them safe.

## Verification runs (instance venv Python, git 2.53.0, gh 2.103.3)

- Bundle module, from `template/` under `timeout 900`: `Ran 51 tests … OK`, nothing skipped
  (the `gh`, `.netrc`, Claude and Codex cells all ran). `tests.test_sweep`: `Ran 20 tests …
  OK` (unchanged; no existing sweep line or count moved).
- C4: PASS, as above (final `patch.diff`).
- T3 (`./engine/scripts/run-suite.sh`, `timeout 2400`): root suite `Ran 52 tests … OK`,
  driver suite `Ran 2989 tests … OK (skipped=2)` (2,986 + the 3 new methods; the same 2
  skips as iteration 3), `PDCA-EVIDENCE: root suite OK, driver suite OK`. Run before the
  last two docs-only reflows (docs 03 and 07); no code changed after it.
- T2 (`./engine/scripts/run-docs-check.sh`) on the final patch: `lint_docs: OK`,
  `render_site: wrote 70 page(s) … link audit OK` (this checks the new docs 03 → 08 anchor).
- No stray processes after the runs (`pgrep` for the test leaves and sleeps found none), and
  no `.pdca-publish-*` left anywhere. The only `sekret` line in the C4 log is the test's own
  fake `GIT_DIR` in a red-leg message.

## Commit-readiness

No formatter, no Python linter config, no active git hooks in the target (no
`.pre-commit-config.yaml`, no `core.hooksPath`, only `*.sample` hooks). CI runs the docs
lint, the site render + link audit, the render check, docs-immutability (not touched, see
section 2) and DCO (`publish` signs off with `commit -s`). `git diff --check` is clean and
`py_compile` passes on every changed Python file.

## Residuals (not fixed, stated)

- A SIGKILL during the `--no-checkout` clone itself, before the marker is written,
  leaves a small unmarked directory. The sweep will not remove it and reports it as "not
  ours to remove" each run. A second Ctrl-C while `rmtree` runs can do the same.
- The pid is only meaningful on the host that made the copy. Two hosts sharing the parent
  directory over NFS could see each other's live copies as orphans. Overflow trees have
  the same limit (`worktree.orphan_overflow_dirs`).
- If only the driver is SIGKILLed and an orphaned interactive leaf keeps running, the
  sweep can remove the copy under that leaf. Its `git -C "$PDCA_TARGET"` calls then fail.
  The publish itself already died with the driver.
- The 11 deferred findings in `deferred-findings.json` are human decisions; I did not act
  on them.

## The whole patch, for reference

- `_invoke` gains `drop_env` (`leaves.py:602`); the spawn environment is
  `{**_inherited_env(drop_env), **(env or {})}` (`leaves.py:657`, helper `:583-586`).
  With neither argument, the spawn inherits unchanged.
- What the publisher may not inherit: names `:4627-4628`, never-kept prefixes
  `:4633-4634`, cloud prefixes `:4637`, name shape `_CREDENTIAL_NAME` `:4648-4650`,
  applied by `_publisher_drop_keys` (`:4660`) with the keep list from
  `families.auth_prefixes` (`families.py:182-201`, on-values `_ON` `:179`).
- Scrub keys `_publisher_scrub_env` (`:4682`), including `GIT_ALLOW_PROTOCOL=none`.
- The copy `_publisher_copy` (`:4714`): `publish.commit_base_ref`, no fetch,
  `mkdtemp(dir=primary.parent)` with the pid (`:4764-4765`), `clone -q --no-checkout`,
  marker, remotes removed, detached, identity pinned, `apply --index` + `reset -N`, fail
  closed with one stderr note, and nothing left behind (`finally`, `:4792-4797`).
- `run_publish` (`:4800`): shim composition kept; scrub, drop, copy inside the `try`;
  `PDCA_TARGET` only with a copy; grant `_grant_argv([copy])`; copy removed in `finally`.
- One base-ref helper `publish.commit_base_ref` (`publish.py:752`), called by
  `publish.publish` (`publish.py:262`), `_publish_stacked` (`publish.py:483`) and the copy.
- `families.py`: `auth_env` field (`:94`), built-ins (`:118-119`, `:133`, `:139`).
- Sweep: `_publisher_copies` (`sweep.py:97`), the sweep step (`sweep.py:268-283`).
- Docs: `docs/03-plan.md:496-553`, `docs/07-crosscutting.md:1106-1133`,
  `docs/08-command-reference.md:448-450`, `docs/09-configuration-reference.md:187`.
- Tests: `template/tests/test_leaf_workspace_admission.py`, 51 methods; this round's three
  at `:1264`, `:1298`, `:1319`.

Iteration 1's reasoning on rejected alternatives (`git archive`, `git worktree add`, a
guard instead of removal), iteration 2's on the cloud-route allow-list, and iteration 3's
on `apply --index` + `reset -N` all still stand; see `iteration-v1/`–`iteration-v3/`
`build-notes.md`.
