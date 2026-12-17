# Build notes — #1195 leaves-publisher-confine-module (iteration 2)

Target: `eduralph/pdca-harness` @ `main`, base `3192c44` (= `origin/main` in the lane
worktree). Line numbers marked "base" are on that commit, "new" are after the patch.

## What the patch does

A pure move, with no behaviour or message change. The moved text is byte-identical: each
base slice occurs exactly once in the new file, checked by string containment.

1. **New `template/src/pdca_harness/publisher_confine.py`** (553 lines)
   - new :1-10 is a module docstring. It says what the module is, that it is the trust
     boundary of publish, and that it loads neither `leaves` nor `publish`.
   - new :12-24 holds the imports. They are exactly the free globals of the moved code,
     computed with `symtable` over base leaves.py:1627-1652 + 11140-11619: `Config, Path,
     contextlib, os, re, shutil, stat, subprocess, sys, tempfile`. `config` is stdlib-only
     at load (config.py:10-15), so ADR-0008 holds.
   - new :27 is an opening separator. new :28-42 is the #931/#932 rationale and its closing
     separator, verbatim from base leaves.py:11125-11139, as Scope asks: "moves verbatim to
     the head".
   - new :43-522 is the cluster, verbatim from base leaves.py:11140-11619. That covers all
     17 names, the `PUBLISH_COPY_*` comment block (base 11180-11189) included.
   - new :525-527 is a three-line lead-in. new :528-553 is `_primary_checkout`, verbatim
     from base leaves.py:1627-1652. Its lazy `from . import publish  # lazy: …` (base 1644)
     is now at :545. The brief cites 1627-1650, but the function ends at base 1652
     (`return p if p.is_dir() else None`), so the whole function moved.
2. **`template/src/pdca_harness/leaves.py`**
   - new :76-86 imports all 18 names from `.publisher_confine` (with a three-line comment),
     right after `from .config import …` (:75).
   - Base 1627-1654 is removed: `_primary_checkout` and its two trailing blank lines. The
     section comment at base 1592-1626 stays, as Scope asks. `_bundle_targets` (new :1638)
     and `_known_targets` call the imported name unchanged.
   - The banner is split. Base 11120-11124 (separator, the "Leaf 5 — Publish …" header and
     `#`) stays. Base 11125-11138 is replaced by a one-line pointer (new :11108). Base 11139
     stays as the banner's closer (new :11109), directly above `run_publish` (new :11110).
     Base 11140-11621 (the cluster plus two blank lines) is removed. Checked with
     `difflib`: the only base ranges removed or replaced are 1627-1654, 11125-11138 and
     11140-11621.
3. **`docs/03-plan.md:509-511`** — the operator-facing parenthetical said the drop lists
   are "in `src/pdca_harness/leaves.py`". After the move that file only imports them, so
   the pointer now names `src/pdca_harness/publisher_confine.py`. I rewrapped three lines
   to keep the doc's width (≤ 93). This is collateral of the move itself, not a separate
   doc fix. The file has no frontmatter, so docs-immutability does not apply. No test reads
   the doc (grep of `tests/`, `template/tests`, `docs/publishing/tools`).
4. **Test `template/tests/test_publisher_confine_boundary.py`** (new, 277 lines, 7 tests).

Unchanged on purpose: `sweep.py` (#1076 repoints it; its `leaves.PUBLISH_COPY_INFIX` /
`PUBLISH_COPY_MARKER` / `_remove_publisher_copy` at sweep.py:120,133,334 resolve through
the re-import), `integrate.py`, `run_publish` / `_publish_prompt` / `_stub_publish`. No
existing test file is modified.

## Iteration 1 carry-forward — what was rejected and how this differs

The finding (C5) was that the old audit could not reject a lazy `from pdca_harness import
leaves`. Its `_imported_modules` (iteration-v1 test :74-76) recorded only `node.module`
for a `from X import Y`, so that import recorded `pdca_harness` and the `leaves` alias was
never read. The subprocess check (:130) cannot see an import inside an uncalled function.

What changed in the test:

- **`_reaches()`** replaces `_imported_modules`. For `ImportFrom` it reads the module *and
  every name taken*. It also reports:
  - a string that *is* a module name (`importlib.import_module("pdca_harness.leaves")`,
    `".leaves"`, `sys.modules[...]`, `getattr(..., "leaves")`, the `module:attr` form);
  - a `Name` or `Attribute` that is `leaves`;
  - source text handed to `exec` / `eval` / `compile`.

  It walks the whole tree: function bodies, nested functions and class bodies.
  Messages like `"leaves: could not remove …"` don't match. A string only counts if it
  is wholly a dotted (optionally `:attr`) identifier.
- **New `test_the_audit_catches_a_leaves_import_in_every_function`** proves the audit can
  fail. It inserts 16 forms into the *real* module source at the top of all 15 function
  bodies (11 top-level plus the nested `run`/`said`/`git`/`first`) and at module level:
  256 subtests, each of which must be reported. The first form is exactly the cited
  `from pdca_harness import leaves`.
- **Evidence the rejected approach is not resubmitted.** I ran the iteration-v1
  `_imported_modules` audit over the same mutated sources. It misses 11 of the 16 forms,
  the cited one included. `_reaches` reports all 16 at all 16 sites.
- **The finding's scenario, on disk.** I inserted `from pdca_harness import leaves` into
  `_primary_checkout` in the actual file:
  `test_its_source_never_reaches_leaves_not_even_lazily` FAILs with
  `['line 545: from pdca_harness import leaves']`. The fresh-import test stays green,
  exactly as the finding said a fresh import would. The same holds for
  `exec('from pdca_harness import leaves')`. The file was restored, verified by sha256.

Two holes of the same class, which I found while re-reading, are also closed:

- **Second copy hidden in a compound statement.** The old definition checks iterated
  `tree.body` only, so `if True: def _writable…` in leaves.py survived. They now read
  module scope through `symtable`: defines = `is_assigned()`, imports-only =
  `is_imported() and not is_assigned()`. I checked this on 3.11.15 and 3.14.4 against
  def / class / `=` / `+=` / for / with / walrus / `del` / annotated / import-then-rebind
  probes; results were identical except comprehension variables on 3.12+, which don't
  matter here. On-disk probe: appending `if True: def _writable` to leaves.py gave two
  FAILs (the symtable check and the identity check).
- **`publish` at load.** The old check skipped `ClassDef` bodies, which do run at load.
  `_run_at_load()` now leaves out only function and lambda bodies, and keeps decorators,
  defaults, annotations and class bodies. A self-check inserts `from . import publish` at
  module level, in a class body, and as a default value; all three are reported. A fixture
  check confirms the lazy imports exist (new :304, :545). On-disk probe: a top-level
  `from . import publish` FAILs both the static check and the fresh-import test, which
  hits the circular import publish → leaves → partially-initialised publisher_confine.
- The fresh-import test also asserts that the child's `module.__file__` is the file the
  parent found. The instance venv has an editable `pdca_harness` (pdca-pdca/src) that
  lacks this module, and it must never answer in the child's place.

## Refute your own test (forced)

- **(a) Genuine red? — Yes.** I ran C4 `engine/scripts/run-verify.sh` with
  `PDCA_BUNDLE=<this output dir>` and `PDCA_WORKTREE=<lane worktree>`.
  - Green leg: `Ran 7 tests … OK`.
  - Red leg (production hunks reverted, test kept): `Ran 7 tests … FAILED (failures=7)`,
    0 errors and no `_FailedTest`. Six fail with "`pdca_harness.publisher_confine does not
    exist`" and one lists all 18 names still defined in leaves.py.
  - Verdict: `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`. I re-ran it on
    the final artifacts, and the worktree was confirmed restored afterwards.
- **(b) Production path? — Yes.** Every assertion reads or imports the real
  `template/src/pdca_harness/{publisher_confine,leaves,sweep}.py`, located with
  `importlib.util.find_spec` (no copy, no mock). The subprocess imports the same file
  (asserted by `__file__`). The audit's self-test mutates the real module source, not a
  synthetic fixture. The advisory C5 prod-path gate agrees: "1 added driver-suite test(s)
  import the production package 'pdca_harness'".
- **(c) Fixture includes the fault? — Yes.** The self-test inserts the exact fault the
  finding names (a lazy `from pdca_harness import leaves`) into every function of the real
  module. The on-disk probes put that fault, a hidden second copy, and a load-time publish
  import into the actual files, and the suite went red each time.

## Other verification

- **T3 `engine/scripts/run-suite.sh`, driver suite:** `Ran 4086 tests … FAILED
  (failures=1, errors=1, skipped=19)`. Both are this sandbox, not the patch; each fails
  identically with the **base** production code, which I checked by reverting the
  production hunks and running the two tests on their own:
  - `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_gh_finds_no_login_in_the_os_keyring_either`
    raises `PermissionError: [Errno 1] Operation not permitted` from
    `socket.socket(AF_UNIX, …)` in its fixture (`_FakeSessionBus.__init__`). The sandbox
    forbids Unix sockets.
  - `test_leaf_sandbox_install.DoctorNestedUserns.test_real_installed_copy_nests` fails
    with "`/usr/local/lib/pdca-harness/sandbox-bin/bwrap exists but the leaf rule does not
    trust it`". Inside the bubblewrap user namespace the uid-0 owner is remapped.
    `sandbox_bin_dir` stays in leaves.

  Every other publisher test passed with the patch: the `run_publish` end-to-end ones in
  test_leaf_workspace_admission, and the sweep tests.
- **T3, root suite (render + update-compat):** 3 errors. All three are `shutil.copytree`
  raising `Permission denied` on the sandbox's unreadable placeholder files at the worktree
  root (`.mcp.json`, `.claude/*`), before any template code runs. So I could not exercise
  this half here; the Check gate's T3 re-runs it. To cover what it would test for this
  patch:
  - I ran the new test in the rendered project's invocation shape (`env -i
    PATH=/usr/bin:/bin PYTHONPATH=src` from `template/`): OK. copier.yml has
    `_subdirectory: template` and no exclusion for these files.
  - `test_update_compat` edits only `pdca.toml`, which this patch doesn't touch.

  I did not route around the placeholders with a clone under `/tmp`. The role forbids
  working trees outside the given roots.
- **Python 3.11** (`requires-python >= 3.11`): the new test is OK on 3.11.15. leaves.py and
  publisher_confine.py have no undefined globals on 3.11 (symtable). 3.14 reports only the
  PEP 649 artifact `__conditional_annotations__`, which the base also reports.
- **T2 `engine/scripts/run-docs-check.sh`:** "docs lint clean, site render + link audit
  clean".
- **Commit-ready for the target's hooks** (`.pre-commit-config.yaml`). The hooks are the
  machine-local-file guard and gitleaks ×2; there is no formatter or linter.
  `gitleaks stdin --redact --ignore-gitleaks-allow` over all four files and over
  patch.diff reports no leaks. No changed path matches the machine-local pattern. New
  lines are ≤ 92 characters (house style): 92 at most in the test, 90 in the leaves.py
  and docs additions. The module has only two lines over 92, both verbatim moved lines of
  93 characters: new :53 = base leaves.py:11150 and new :520 = base leaves.py:11617.
- **patch.diff:** forward-checks with `git apply --cached --check` on a scratch index read
  from `HEAD` (3192c44), and reverse-checks against the worktree. It has no
  missing-newline markers. I built it with `git diff HEAD` plus `git diff --no-index
  /dev/null <new>`, so the worktree index was never touched.

## Decisions and ruled-out alternatives

- **leaves imports all 18 names, not just the 10 it calls or sweep reads.** leaves calls
  7 of them (`_primary_checkout`, `_publisher_drop_keys`, `_publisher_scrub_env`,
  `_publisher_git_refusal`, `_publisher_gits`, `_publisher_copy`,
  `_discard_publisher_copy`), and sweep reads 3 through leaves. The 8 extra names cost
  about 3 lines of one import statement. Dropping them would break "`leaves` only imports
  them" and "every `leaves.<name>` still resolves" for those 8, so I rejected that on the
  criterion, not on cost.
- **Where `_primary_checkout` goes.** It sits at the end of the new module with a
  three-line lead-in, so the cluster stays one contiguous verbatim block (495 lines) that
  review can diff as a move. Placing it before `_publisher_copy` costs the same lines but
  splits that block. Python resolves the call at call time either way.
- **No pointer comment where `_primary_checkout` was** (0 lines vs. 1). The import at
  :79-86 names it, and the brief asks for a pointer only for the banner.
- **Rationale as a comment block after the imports, not as the module docstring.** A
  docstring would not be verbatim, so the docstring is a short new summary that points to
  the comment below.
- **Stdlib imports left in leaves.** None became unused. Counting `<mod>.` uses outside
  the moved ranges: contextlib 33, os 241, re 16, shutil 25, stat 51, subprocess 11,
  sys 79, tempfile 8.
- **No test rebinds a name on leaves that the moved code reads.** The only
  `mock.patch.object(leaves, "subprocess", …)`, at test_leaf_sandbox_install.py:868,
  drives `leaves._invoke`, which stays. A grep finds no patch or setattr of any of the 18
  names.
- **symtable instead of a hand-rolled module-level walker.** It is 2 lines, against
  roughly 15 for a walker that handles if/try/for/with/while/match plus walrus and `del`,
  and it is exact about scope.
- **Not updated: `docs/design/architecture/05-building-block-view.md`.** Its module
  table is a dated snapshot, not a registry: it says `leaves.py (11,470)` against an
  actual 11,797, and `hold.py` is absent. Adding a row is for #1059's tracking, not this
  child.
- **Sibling conflicts.** The import block at leaves.py:76-86 is the expected conflict
  surface with #1196/#1197 (the brief's Ordering note).

## Housekeeping

The source edits were made in the lane worktree only. My helper scripts and run logs
(`make_move.py`, symtable probes, the T3 and C4 logs) are in the sandbox's `$TMPDIR`
(`/tmp/claude-1000`), not in either root. Nothing was committed, pushed or opened as a
PR. There is no NEEDS-HUMAN external dependency: nothing the brief didn't name was
needed.
