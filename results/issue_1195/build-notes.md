# Build notes — #1195 leaves-publisher-confine-module (iteration 3)

Target: `eduralph/pdca-harness` @ `main`, base `3192c44` (= `origin/main` in the lane
worktree, the same base iterations 1 and 2 built on). "base" line numbers are on that
commit; "new" line numbers are after the patch.

## Iteration 2 carry-forward — the finding and what changed

**Finding (C5, impl).** The compatibility test required `sweep.leaves`. The round-2 test
did `from pdca_harness import leaves, sweep` and asserted `sweep.leaves.<name>` for the three
names sweep reads (iteration-v2 test :209-212). When #1076 switches `sweep.py` to import from
the new module directly, `sweep` no longer has a `leaves` attribute, so that test would raise
three `AttributeError`s even though nothing regressed.

**What changed in the test** (`template/tests/test_publisher_confine_boundary.py`):

- `test_each_leaves_name_is_the_modules_own_object` (new :204-217) checks only `leaves`. It
  asserts that `leaves.<name> is publisher_confine.<name>` for all 18 names. Functions must
  also have `__module__ == "pdca_harness.publisher_confine"`. The test no longer imports
  `sweep` anywhere. The three names sweep reads at base `sweep.py:120,133,334`
  (`PUBLISH_COPY_INFIX`, `PUBLISH_COPY_MARKER`, `_remove_publisher_copy`) are among the 18.
  So the brief's "every `leaves.<name>` … `sweep.py` use still resolves" is checked on
  `leaves` itself. A comment at :205-207 says why it does not go through a caller.
- Both `getattr`s in that loop now use a `None` default (:213, :215). A missing name then
  fails as an assertion instead of raising an `AttributeError` that unittest counts as an
  error.
- The module docstring's second bullet (:13-14) no longer says the test checks what
  `sweep.py` reads through `leaves`.

**Evidence, from a probe of the finding's scenario on disk.** I repointed `sweep.py` the way
#1076 would:

- `from . import hold, integrate, worktree` plus
  `from .publisher_confine import PUBLISH_COPY_INFIX, PUBLISH_COPY_MARKER, _remove_publisher_copy`;
- the three `leaves.` qualifiers dropped;
- after the edit, no `leaves` name remains in sweep's code (AST check).

Results with that probe in place:

| Run | Result |
|---|---|
| This build's test | `Ran 7 tests … OK` |
| The iteration-v2 test, same tree | `FAILED (errors=3)`, all three `AttributeError: module 'pdca_harness.sweep' has no attribute 'leaves'` (the round-2 finding, reproduced) |
| `tests.test_sweep` | `Ran 20 tests … OK`, so the probe is a valid repoint and not a broken tree |

`sweep.py` was then restored (`git checkout -- template/src/pdca_harness/sweep.py`), and
`git diff --quiet HEAD -- sweep.py` confirmed it. No existing test reads `sweep.leaves`
(grep of `template/tests` and `tests`).

**Production text tuned for the same reason.** iteration-v2's comment above the import
block in `leaves.py` ended "(sweep.py reads three)". That goes stale the moment #1076 lands.
The comment now reads "so each `leaves.<name>` a caller read before the move still resolves"
(new `leaves.py:76-78`). It is still three lines, with no code change.

## Iteration 1 carry-forward — still addressed, re-proved on this build

The round-1 finding was that the audit let a lazy `from pdca_harness import leaves` through:
it recorded only `node.module`. `_reaches` (new test :113-146) reads the module of a `from`
import AND every name it takes. It also flags:

- module-name strings (`importlib.import_module`, `sys.modules[...]`, `pkgutil.resolve_name`);
- a `leaves` `Name` or `Attribute`;
- source text passed to `exec`, `eval` or `compile`.

On-disk probes against this build, each restored byte-identically (sha256 checked in a
`finally`):

| Fault planted | Failing tests |
|---|---|
| `from pdca_harness import leaves` inside `_primary_checkout` | only `test_its_source_never_reaches_leaves_not_even_lazily`, reporting `line 546: from pdca_harness import leaves`. The fresh-import test stays green, which is exactly why a fresh import alone cannot be the check. |
| `exec('from pdca_harness import leaves')` in a new function | the same test, reporting `line 437: exec(...)` |
| a second `_writable` in `leaves.py` hidden under `if True:` | `test_leaves_binds_none_of_them_but_by_importing_them` and `test_each_leaves_name_is_the_modules_own_object` |
| a top-level `from . import publish` in the new module | `test_nothing_it_runs_at_load_imports_publish` and `test_a_fresh_import_loads_neither_leaves_nor_publish` (circular import) |

After each restore, all 7 tests pass.

**The audit's self-test can fail.** I swapped the iteration-v1 audit shape (a `from X import
Y` records only X) into the test module in memory. `test_the_audit_catches_a_leaves_import_in_every_function`
then fails 192 of its 256 subtests (12 of the 16 forms × 16 sites). A load walk that skips
class bodies makes `test_nothing_it_runs_at_load_imports_publish` fail its class-body and
default-value subtests. With the real helpers, both pass.

### One mechanism change in the self-test (not a behaviour change of what it proves)

iteration-v2 inserted each snippet into the module's source TEXT before a statement's
`lineno` at its `col_offset`, then re-parsed. This build inserts the snippet's statements
into the parsed tree's body list (`_added`, new :167-177) and removes them afterwards. The
audit only ever consumes the tree, so it sees exactly what an edit adding them would leave.
Two concrete reasons:

- **Text insertion breaks on valid source.** If a body's first statement is a decorated
  nested `def`, the snippet lands between decorator and `def`. If it shares the `def` line
  (`def f(): return 2`), the snippet lands before the `def`, indented. Both make the re-parse
  raise `SyntaxError` (`invalid syntax` and `unexpected indent`, measured in memory). A
  future edit to `publisher_confine.py` in either shape would turn the self-test into an
  error. The tree insertion catches the import in both (measured).
- **Cost.** The self-test no longer re-parses the 553-line module 256 times:
  - v2: 0.601 / 0.607 / 0.613 s;
  - this build: 0.289 / 0.288 / 0.289 s;
  - same machine, same tree, 3 runs each, Python 3.14.

`_added` restores the tree; asserted in memory: `ast.dump` is unchanged after the block.

## What the patch does (path:line on the patched tree)

It is a pure move, with no behaviour or message change.

1. **New `template/src/pdca_harness/publisher_confine.py`** (553 lines).
   - :1-10 — module docstring: what the module is, and that it loads neither `leaves` nor
     `publish` (both lazy imports sit inside functions, :304 and :545).
   - :12-24 — imports, exactly the moved code's free globals: `contextlib, os, re, shutil,
     stat, subprocess, sys, tempfile, Path, Config`. A `symtable` pass over the new module
     finds no unbound global and no unused import. `config` is stdlib-only, so ADR-0008
     holds.
   - :27 — an opening separator, then :28-42 — base `leaves.py:11125-11139` (the #931/#932
     trust-boundary rationale and its closing separator), verbatim, as Scope asks.
   - :43-522 — base `leaves.py:11140-11619`, verbatim. That is all 17 cluster names, with
     the `PUBLISH_COPY_*` comment block (base 11180-11189 = new 83-92). The call at base
     11398 is new :301; the lazy `from . import publish` at base 11401 is new :304.
   - :525-527 — a three-line lead-in, then :528-553 — base `leaves.py:1627-1652`
     (`_primary_checkout`), verbatim, with its lazy `from . import publish  # lazy: …` (base
     1644, new :545). The brief cites 1627-1650, but the function ends at base 1652
     (`return p if p.is_dir() else None`).
   - Verified by script: each of the three base slices occurs exactly once in the new file.
2. **`template/src/pdca_harness/leaves.py`**. `difflib` against base shows only these
   ranges changed:
   - new :76-86 — the import of all 18 names from `.publisher_confine`, with a three-line
     comment, right after `from .config import …` (:75);
   - base 1627-1654 removed: `_primary_checkout` and two blank lines. The section comment at
     base 1592-1626 stays. `_bundle_targets` (new :1638, call at :1643) and `_known_targets`
     (new :1649, call at :1670) use the imported name unchanged;
   - the banner is split. Base 11120-11124 stays (separator, "Leaf 5 — Publish …", `#`).
     Base 11125-11138 becomes a one-line pointer (new :11108). Base 11139 stays as the
     banner's closer (:11109), directly above `run_publish` (:11110);
   - base 11140-11621 removed: the cluster plus two blank lines.
3. **`docs/03-plan.md:508-511`.** The operator-facing parenthetical named the drop lists as
   being "in `src/pdca_harness/leaves.py`". It now names `src/pdca_harness/publisher_confine.py`,
   rewrapped over three lines. It is the only mention of a moved name outside Python (`git
   grep`), and `template/docs` carries no copy of it.
4. **Test `template/tests/test_publisher_confine_boundary.py`** (new, 276 lines, 7 tests). It
   loads the module under test inside each test, never at module top.

Left alone on purpose:

- `sweep.py` (#1076 repoints it);
- `integrate.py`;
- `run_publish`, `_publish_prompt` and `_stub_publish`;
- every existing test file.

## Refute your own test (forced)

- **(a) Genuine red? — Yes.** I ran C4 `engine/scripts/run-verify.sh` from the instance root
  with `PDCA_BUNDLE=$PDCA_DO_OUTPUT` and `PDCA_WORKTREE=<lane worktree>`.
  - Green leg: `Ran 7 tests … OK`.
  - Red leg (production hunks reverted by the script, test kept): `Ran 7 tests … FAILED
    (failures=7)`, with 0 errors and no `_FailedTest`. Six fail on "`pdca_harness.publisher_confine
    does not exist`". One (`test_leaves_binds_none_of_them_but_by_importing_them`) lists all
    18 names still defined in `leaves.py`.
  - Verdict: `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`.
  - Afterwards the worktree was byte-identical to base + `patch.diff` (regenerated diff
    `cmp`-equal).
- **(b) Production path? — Yes.**
  - Every assertion reads or imports the real
    `template/src/pdca_harness/{publisher_confine,leaves}.py`, located with
    `importlib.util.find_spec`. There is no copy and no mock.
  - The subprocess imports the same file; the test asserts this through `module.__file__`.
    It must, because the instance venv has an editable `pdca_harness` that lacks this
    module.
  - The self-tests mutate the real module's tree, not a synthetic fixture.
- **(c) Fixture includes the fault? — Yes.**
  - The self-test inserts the exact round-1 fault, a lazy `from pdca_harness import leaves`,
    into every function of the real module.
  - The on-disk probes above put that fault, a hidden second copy and a load-time `publish`
    import into the actual files, and the suite went red each time.
  - For round 2's fault, the probe applied the #1076 repoint to the real `sweep.py`: this
    test stayed green while v2's went red.

## Other verification

- **Python versions** (`requires-python >= 3.11`). The test is green on 3.11.15, 3.12.15
  (CI's render-check version), 3.13.17 and 3.14.4, in both invocation shapes:
  - C4's: `cd template && PYTHONPATH=src python -m unittest tests.test_publisher_confine_boundary`;
  - the rendered project's, as `tests/test_render_and_run.py:79-81` runs it:
    `env -i PATH=/usr/bin:/bin PYTHONPATH=src python -m unittest discover -s tests`.

  The fresh-import subtest imports `publisher_confine` under each of those interpreters.
- **T2 `engine/scripts/run-docs-check.sh`.** "docs lint clean, site render + link audit
  clean" (76 pages). The docs-check workflow's other checkers, run as CI runs them (base
  copy, `python3 -I -`), are clean too: `docs_links: 720 relative links in 82 Markdown
  files, 0 broken` and `adr_index: 16 ADRs, 0 problems`.
- **`docs/publishing/tools/test_docs_permission_mode.py`.** This is the one suite outside
  `template/tests` and `tests` that reads `leaves.py` (by AST, for
  `_BUILDER_PERMISSION_MODES`, which this patch does not touch): `Ran 6 tests … OK`.
- **T3 `engine/scripts/run-suite.sh`** (instance venv, Python 3.14.4), full run with the
  patch:
  - driver suite: `Ran 4086 tests in 194.777s … FAILED (failures=1, errors=1, skipped=19)`;
  - root suite: `Ran 56 tests … FAILED (errors=3)`.

  None of the five is caused by the patch:
  - `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_gh_finds_no_login_in_the_os_keyring_either`
    raises `PermissionError: [Errno 1] Operation not permitted`. That comes from
    `socket.socket(AF_UNIX, …)` in its fixture (`_FakeSessionBus.__init__`,
    `test_leaf_workspace_admission.py:776`), before any production code runs. The sandbox
    forbids Unix sockets.
  - `test_leaf_sandbox_install.DoctorNestedUserns.test_real_installed_copy_nests` reports
    "`/usr/local/lib/pdca-harness/sandbox-bin/bwrap exists but the leaf rule does not trust
    it`". The bwrap user namespace remaps the uid-0 owner. `sandbox_bin_dir` stays in
    `leaves`.
  - Both of those fail identically on the **base** production code. I checked by reverting
    only the production hunks (as C4 does), running the two tests (`FAILED (failures=1,
    errors=1)`, same messages), re-applying, and confirming the worktree is `cmp`-equal to
    base + `patch.diff`.
  - The root suite's three errors (render, render-cli-name, update-compat `setUpClass`) are
    `shutil.copytree` raising `Permission denied` on the sandbox's placeholders. See
    Environment notes.

  Focused, with the patch: `test_leaf_workspace_admission` (publisher copy, environment,
  `run_publish` end to end), `test_sweep`, `test_evidence_provenance`, `test_publish_slice`
  and this test ran 205 tests. Only the keyring fixture error above failed.
- **Commit-ready for the target's hooks** (`.pre-commit-config.yaml`: the machine-local-file
  guard plus gitleaks twice; there is no formatter or linter).
  - No changed path matches the machine-local pattern.
  - `gitleaks stdin --no-banner --redact --ignore-gitleaks-allow` (the staged-blob hook's
    invocation) is clean on all four files and on `patch.diff`.
  - No trailing whitespace or tabs.
  - New lines are at most 92 characters: 92 in the test, 90 in `leaves.py`, 89 in the docs.
    The new module has two 93-character lines, both moved verbatim (new :53 = base 11150,
    new :520 = base 11617).
- **`patch.diff`.** Built from `git diff HEAD` (tracked files) plus `git diff --no-index
  /dev/null <new>`, without touching the index. It applies in reverse to the patched tree
  and forward to the pristine base: I reverse-applied it, ran `git apply --check`, and
  re-applied. All four files are byte-identical before and after (sha256). It has no
  missing-newline markers.

## Decisions and ruled-out alternatives

- **No sweep check of any shape.** I could have scanned `sweep.py`'s AST for `leaves.<attr>`
  reads and checked that each resolves. That is about 10 lines, and it would still couple
  this test to sweep's source, which the finding asks to drop. It also adds nothing: sweep's
  three names are a subset of the 18 that the `leaves` loop already checks, and the existing
  sweep suite (`tests.test_sweep`, 20 tests) exercises sweep's real paths.
- **`leaves` imports all 18 names, not just the 7 it calls.** It calls
  `_primary_checkout`, `_publisher_drop_keys`, `_publisher_scrub_env`,
  `_publisher_git_refusal`, `_publisher_gits`, `_publisher_copy` and
  `_discard_publisher_copy`. The other 11 are re-exports. They cost the lines of one import
  statement (new :79-86). Dropping them breaks the brief's "`leaves` only imports them" and
  the reviewer's "the 18 `leaves` exports". That is a criterion call, not a cost call.
- **Text insertion vs tree insertion in the self-test:** above, with the measured cost and
  the two `SyntaxError` shapes.
- **Where `_primary_checkout` sits:** at the end of the new module, so the 480-line cluster
  stays one contiguous verbatim block that review can diff as a move. Python resolves the
  call at call time, so order does not matter.
- **Moved comments stay verbatim,** including the unqualified `:func:` and `:data:`
  references to names that now live in `leaves`. The brief asks for a verbatim move, and
  round 2's advisory review rated qualifying them a P3, not for this PR.
- **Not updated: `docs/design/architecture/05-building-block-view.md`.** Its module table is
  a dated snapshot, not a registry (`leaves.py (11,470)` against 11,797 on base). Packaging
  uses `packages.find` (`template/pyproject.toml.jinja:19-20`), and no source file lists
  module filenames, so the new module ships without a registry entry.

## Environment notes (no NEEDS-HUMAN)

- The root half of T3 (render and update-compat) cannot run inside this Do sandbox. The
  sandbox's unreadable placeholder files at the worktree root (`.mcp.json`, `.claude/*`)
  make `shutil.copytree(REPO, …)` raise `Permission denied` before any template code runs.
  I did not route around this with a clone outside the given roots. The Check gate's T3
  runs that half in its own environment. What that half would exercise for this patch —
  the rendered project's `discover -s tests` with `PYTHONPATH=src` — is covered above.
- Nothing the brief did not list was needed. There is no NEEDS-HUMAN external dependency.
- The five deferred findings (`deferred-findings.json`) are plan-level, for the human at
  handover: prior-art corroboration, and brief questions that later revisions of the brief
  answered. This build does not touch them.

## Housekeeping

- All source edits are in the lane worktree.
- The probes ran as inline heredoc scripts, so no helper files exist. Each probe restored
  what it touched: sha256 checked, or `git diff --quiet` for `sweep.py`.
- Nothing was committed, pushed or opened as a PR.
