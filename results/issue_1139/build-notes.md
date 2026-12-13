# Build notes — issue 1139 / template-secret-guard-v11 (iteration 2)

Target: `eduralph/pdca-harness` @ `release/0.60` = `479b82f` (worktree HEAD,
`git rev-parse origin/release/0.60`). All `path:line` cites below are on that base unless
marked "post-patch".

## What the patch does (4 files)

1. **`template/.secret-guard/activate.sh` ← copy of root `.secret-guard/activate.sh`.** Made
   with `cp`, not re-edited. The template's `:53` `mark="# secret-guard managed hook v10"`
   becomes the root's `:61` `… v11`. The copy also brings #972's other hunks: the limitation
   notes (root `:32-39`), the `--porcelain -z` worktree listing with its Git ≥ 2.36 refusal
   (root `:70-71`), `get_hooks_path` and the newline-in-hooksPath refusal (root `:152`,
   `:164`), and the per-git-dir effective-`core.hooksPath` comparison that also catches
   `includeIf` (root `:186-209`). Mode is unchanged (100755 on both sides).
2. **`template/.pre-commit-config.yaml` ← root `.pre-commit-config.yaml`.** Template `:21`
   becomes root `:21-22`: the `(?i)` comment plus the `(?i)` `files:` pattern. Mode is
   unchanged (100644). How this hunk was produced is covered below. The permission layer
   refused writes to this file.
3. **`tests/test_secret_guard_sync.py` (new).** Shaped on the cited peer
   `tests/test_workflows.py`: module docstring saying what it guards and how it runs
   (`:1-17`), `REPO = Path(__file__).resolve().parents[1]` (`:25`), no copier, and the
   drift rule of `:94` `test_template_uses_the_repos_pins`.
4. **`.github/workflows/render-check.yml`: a new step** after the `test_workflows` step
   (`:49-51`), post-patch `:53-55`:
   `python -m unittest tests.test_secret_guard_sync -v`. Without it CI never runs the module.
   render-check names `test_render_and_run`, `test_update_compat` and `test_workflows`
   (`:44,47,51`), and no other workflow runs a root module. Plain `unittest` is correct here,
   not `tests.run_root_suite`. The module has no copier-dependent skip and no skip at all.
   It runs 9 tests, so it can't report a vacuous "OK, 0 ran". The workflow has no `paths:`
   filter (`:10-13`), so a PR touching only a root guard file still runs it. The step adds no
   action, pin or job, so the AGENTS.md Workflows rules (pins, `persist-credentials`,
   `.github/required-checks.txt`) are untouched.

Test anatomy (post-patch `tests/test_secret_guard_sync.py`):
- `PAIRS` `:36-39`: a literal pair list, no glob or discovery. `EXCEPTIONS` `:42`: empty.
- `drift()` `:53-73`: the single decision point. It reads both files first (`:60-65`; any
  `OSError` → "`<path>`: cannot read (…)"). Only then does it consult the exception (`:66-68`).
  An exception waives a content difference; an exception on an identical pair is stale and
  fails. With no exception, equal passes and different fails, naming the template path and
  its root counterpart, plus both `managed hook vN` marks when either copy carries one
  (`:71-73`).
- `exception_problems()` `:76-85`: every entry must name a listed template copy and give a
  non-blank reason.
- `SecretGuardSync` `:100-111`: the repository checks, a thin loop with no bypass, and the
  `EXCEPTIONS` validation.
- `DriftCases` `:114-189`: self-checks on scratch trees, so each promised failure can be
  seen failing.

## Carry-forward (iteration 1 → 2): the T5 finding and how it is fixed

The finding: "Make the named exception waive only content differences — an injected
PermissionError on an existing template file failed without an exception but all three
repository checks passed with one". In v1 the repository loop did `if pair[1] in
EXCEPTIONS: continue` **before** reading (v1 `:72-73`). The only other existence check was
`is_file()` (v1 `:63-67`), and that is True for a file whose read is refused. So an
exception turned "cannot compare" into a pass, against the brief's fail-closed rule.

v1's approach is not re-submitted. What changed:
- The exception moved **inside** `drift()`, after the reads (`:60-68`). The read is
  identical with or without an exception. A missing or unreadable file fails either way, and
  the exception can only turn "bytes differ" into a pass.
- The repository loop (`:103-108`) has no `continue` or skip path. It always calls
  `drift(REPO, pair, EXCEPTIONS)`.
- v1's separate `is_file()` test is gone. It was the false-assurance check (the advisory
  review also flagged it as duplicating the read), and the read itself is now the check.
- New: a stale exception (pair identical again) fails, with "remove its EXCEPTIONS entry"
  (`:67-68`). Without this, an exception that outlived its divergence would silently waive
  a later, accidental drift of the same file. That is the same fail-open shape one step
  later. Cost: one conditional expression in `drift()` plus one assertion in
  `test_an_exception_waives_only_a_content_difference` (`:145-151`). In the shipped state
  (`EXCEPTIONS` empty) it changes nothing: equal still passes.
- Regression tests for the finding itself:
  - `test_an_unreadable_file_fails_even_when_excepted` (`:163-172`): on a scratch tree,
    either side, with and without an exception. The file exists (`is_file()` asserted True),
    and its read raises `PermissionError`.
  - `test_the_repository_check_fails_on_an_unreadable_excepted_copy` (`:174-183`): replays
    the reviewer's experiment on the **real** repository check. It registers an exception for
    `template/.secret-guard/activate.sh`, refuses that real path's read, runs
    `SecretGuardSync.test_template_copies_match_the_root` into a private `TestResult`, and
    requires a "cannot read (PermissionError" failure.
  - `test_a_missing_file_fails_even_when_excepted` (`:153-161`): the same for
    `FileNotFoundError`.

## Restriction hit this round: writes to `.pre-commit-config.yaml` are refused

This session's permission layer treats any file named `.pre-commit-config.yaml` as a
sensitive file and refuses edits to it in headless mode. Both
`cp .pre-commit-config.yaml template/.pre-commit-config.yaml` and an Edit of
`template/.pre-commit-config.yaml` were rejected ("requested permissions to edit … which is
a sensitive file"). I did **not** route around it (no `git apply`, python, tee or tar
materialisation of that file). Changing that rule is the user's decision.

What I did instead, without writing the file:
- **Generated the hunk read-only.** I ran `git diff --no-index -- template/.pre-commit-config.yaml
  .pre-commit-config.yaml` and relabelled header lines 1 and 4 to the template path. The
  `index` line reads `af1569a..b25d419`, and `b25d419` is the root file's blob
  (`git ls-files -s .pre-commit-config.yaml`). The hunk is identical to v1's config hunk,
  which C4 applied and passed last round.
- **Verified the whole patch's post-image without touching the working tree.** I loaded a
  scratch index of `479b82f` (`GIT_INDEX_FILE=<worktree gitdir>/pdca-do-verify-index git
  read-tree 479b82f`), then ran `git apply --cached --check` (clean) and `git apply --cached`.
  The result: `template/.pre-commit-config.yaml` = `100644 b25d419…` = root, and
  `template/.secret-guard/activate.sh` = `100755 37de6b3…` = root. So success criterion (1)
  holds on the patched tree, byte-for-byte and with the same modes. `git diff --cached --check
  479b82f` on that index is clean. The scratch index file is left in the worktree's gitdir
  (`.git/worktrees/pdca-harness.pdca-wt-l1/pdca-do-verify-index`). Git ignores it, and I
  cannot delete it (cleanup is the harness's).
- **Consequence:** in my local sanity pass the config pair stays at base on disk, so I could
  not show the whole module green locally. The activate pair is green locally. The config
  pair's post-image is the root blob, and the check is plain byte equality (`:66`, `:69-70`),
  which `test_equal_copies_pass` exercises. The full green leg is what the C4 gate runs:
  the driver materialises base + `patch.diff` in the worktree itself (v1's C4 did exactly
  that with this same config hunk). No external dependency is missing, so there is no
  NEEDS-HUMAN item.

## Verification (sanity pass; Check's gates are the authority)

The interpreter is the instance venv's (`run-verify.sh:123`), with the invocation from
`run-verify.sh:187` (`python -m unittest tests.<mod>` from the target root), under a
`timeout`.

| State of the worktree | Result |
|---|---|
| Both template files at base (= C4 red leg: production hunks reverted, test kept) | **red**: 9 ran, 2 failures. `[template/.secret-guard/activate.sh]` "differs from .secret-guard/activate.sh (template v10, root v11)" and `[template/.pre-commit-config.yaml]` "differs from .pre-commit-config.yaml" |
| activate.sh synced, config at base (blocked, above) | 9 ran, 1 failure: only `[template/.pre-commit-config.yaml]`. The activate pair is green, and all 7 self-checks pass |
| Same, on CPython 3.11.15 / 3.12.15 (CI's minor) / 3.13.17 / 3.14.4 | identical on each: 9 ran, only the config pair fails |

C4 classification (`run-verify.sh:133-140`):
- `tests/test_secret_guard_sync.py` → TESTS.
- `template/.secret-guard/activate.sh` and `template/.pre-commit-config.yaml` → PROD.
- `.github/workflows/render-check.yml` → non-behavioural.

So neither 77 exit fires. The red leg's `git apply -R --exclude=tests/*` restores both v10
files and keeps the test, which then runs (9 > 0) and fails.

Neighbouring suites (rubric: run every suite that uses the changed code):
- `tests.test_workflows` (the edited workflow): 3 OK.
- `template/tests/test_doctor.py` (copies the template `activate.sh`, `:994`): **78 OK**
  with v11, from `template/` with `PYTHONPATH=src`.
- `tests.test_render_and_run` / `tests.test_update_compat` (via `tests.run_root_suite`):
  **could not run in my sandbox**. Both error in setup while copying the working tree: the
  sandbox puts unreadable placeholder files at `.mcp.json` and `.claude/*` in my worktree
  (`PermissionError` at `tests/test_update_compat.py:103`; `shutil.Error` listing only those
  placeholders for render). Nothing was rendered, so this says nothing about the patch.
  T3 at Check runs them outside my sandbox. v1's T3 passed with the identical template
  change.

## Self-refutation (recorded, as required)

- **(a) Genuine red? Yes.**
  - With the fix reverted (`git checkout HEAD -- template/.secret-guard/activate.sh`; the
    config was never changed on disk), 9 tests ran and both pairs failed by name, with
    `template v10, root v11` (table above). I then re-copied root `activate.sh`.
  - For the carry-forward I mutated the test back to v1's logic, ran it, and restored it
    (`git hash-object` back to `e844cb3`, the blob in `patch.diff`):
    - **v1's `continue` in the repository loop** → `test_the_repository_check_fails_on_an_unreadable_excepted_copy`
      went red.
    - **`drift()` consulting the exception before reading** → 6 failures: the 4
      `excepted=True` subtests of the missing and unreadable tests, the stale-exception
      check, and the repository replay. The `excepted=False` subtests stayed green.

    So each new test binds the behaviour it names.
- **(b) Production path? Yes.**
  - The repository check reads the real files the template renders, through
    `REPO = Path(__file__).resolve().parents[1]` (`:33`). They are rendered verbatim: neither
    is `.jinja` (`copier.yml:14` `_templates_suffix: .jinja`), and `copier.yml` does not
    name them.
  - The self-checks call the same `drift()` and `exception_problems()` the repository check
    calls, with no copy or re-implementation.
  - The only stand-in is the `PermissionError` injection, `Path.read_bytes` patched for one
    path. It sits at the OS boundary, and `drift()` runs for real.
- **(c) Fixture includes the fault? Yes.**
  - The red leg runs against the actual v10 template files, the defect itself, not a
    constructed fixture.
  - The carry-forward fault is "existing file, refused read, exception registered". It is
    injected on the real `REPO/template/.secret-guard/activate.sh` (`:174-183`) and on
    scratch trees with `is_file()` asserted True (`:163-172`), so it models "exists but
    unreadable", not "missing".

## Alternatives ruled out

- **Keep v1's `is_file()` existence test and patch around the `continue`.** `is_file()` is
  True for an existing file whose read is refused, so this is exactly the hole the review
  found. Rejected on correctness, not cost.
- **Inject the unreadable file with `chmod 000`.** It doesn't refuse reads for uid 0
  (root-run containers and some sandboxes), so the test would pass vacuously there or need
  a skip, and the brief forbids skips. **A directory in place of the file**
  (`IsADirectoryError`) is a real OS fault, but `is_file()` is False, so it models "missing"
  rather than the "exists but unreadable" case that slipped through. Patching
  `Path.read_bytes` for one path is privilege-independent and matches the review's injection.
- **Finer-grained exceptions (waive named lines or hunks rather than the whole file).** The
  brief asks for a named whole-file exception with a reason. Hunk-level waivers would need a
  diff-matching helper (~20-30 lines) plus its own tests, for a hatch with no user today.
  That is out of scope. The whole-file criterion is a Plan decision the human can narrow at
  sign-off (deferred finding 2).
- **Discover the pairs (glob the template for files equal to a root path).** The brief
  mandates a literal list. Discovery would let a renamed file drop out silently.
- **Run the module via `tests.run_root_suite` in CI.** That entry point exists for
  copier-dependent skips (`render-check.yml:37-42`). This module has none, and the peer step
  (`:49-51`) uses plain `unittest` for the same reason.

## Commit-readiness (the target's own hooks)

The target's commit hooks are the secret guard itself (the git-dir copies `secret-guard.yaml`
and `secret-guard-gitleaks.toml`, the latter `[extend] useDefault = true`). There is no
Python formatter or linter configured (no ruff, black or flake8 config, none in CI, nothing
in CONTRIBUTING). I ran each hook's own logic directly rather than `pre-commit run`, which
would fetch and build gitleaks into `~/.cache/pre-commit`, outside my writable roots:
- **forbid-machine-local-files:** the `(?i)` `files:` regex over the 4 changed paths. No match.
- **gitleaks staged-blob pass:** `gitleaks stdin --no-banner --redact --ignore-gitleaks-allow`
  (local gitleaks 8.21.2, the guard's policy) on each post-image blob (`119e9d0`, `b25d419`,
  `37de6b3`, `e844cb3`). rc 0 each.
- **gitleaks diff pass (proxy):** the same command over `patch.diff`. "no leaks found".
- **Other checks:** `git diff --check` clean (worktree, and the patched scratch index against
  `479b82f`). `render-check.yml` parses with PyYAML (7 steps). The test's longest line is
  95 columns, inside the root suite's own range (92–98).

## For sign-off / publish

- PR to `release/0.60` uses `Refs #1139`, not `Closes`, and the issue stays open until the
  fix is on `main` (brief Ordering note; INTEGRATION §2).
- User impact: rendered and updated instances get guard v11, which refuses Git < 2.36 (root
  `:70-71`). The brief asks that this floor go in the PR's user-impact line. An
  already-activated v10 hook is reported by `doctor` as stale, and re-running activation
  upgrades it.
- The 3 deferred findings (gate-script citation, whole-file byte identity, doctor alignment
  #1149) are Plan-level and untouched here.
