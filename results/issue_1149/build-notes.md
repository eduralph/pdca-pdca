# Build notes: issue 1149, doctor-worktree-hookspath-v11-rule (iteration 3)

Target: `eduralph/pdca-harness @ main`. The worktree HEAD is `24f0f38` (= `origin/main`), and
`patch.diff` applies cleanly to that tree (checked with `git apply --cached --check` against
a throwaway index read from `24f0f38`). "main:N" below means a line on that commit, and
"post:N" means a line after the patch.

## What this iteration changes, and why (carry-forward, round 2)

I started from the v2 patch, which passed C1–C4 and T1–T3, and fixed what the round-2
review named. I did not resubmit it unchanged.

1. **C5: keep the exact common git directory.** v2 kept `d = Path(common.strip())`
   (main:797), with `common` read in text mode through `_git_raw` (main:780,
   main:640-643). Two distinct losses happen there, and both are now fixed:
   - `.strip()` drops a trailing space. This is the reviewer's case: for an activated bare
     repo `bare.git `, doctor said `not active in this clone`, even before any divergence,
     and never named the divergent worktree.
   - Text mode applies universal newlines, so `…/bare.git\r\n` becomes `…/bare.git\n`. I
     verified that this is worse than a cosmetic WARN. When a sibling `bare.git` exists,
     `main` reads **that other repository's** artifacts and reports `OK` (probe output:
     `'bare.git\r' activate: 0 | main doctor before: ('OK', '')`, and `OK` again after the
     divergence the guard refuses).

   Fix: read it with `_git_bytes` (post:819) and drop exactly the one `\n` Git appends
   (post:836-838: `d = Path(os.fsdecode(common.removesuffix(b"\n")))`). `os.fsdecode` uses
   surrogateescape, so the `Path` round-trips to the same bytes for every later filesystem
   and git call.

2. **P3 coverage: a bare repo's linked worktrees are compared.** The reviewer suggested
   putting the divergence on `worktrees/wt`. I checked that literally, and it cannot
   work. Doctor and activation both run *in* `wt`, so R is read through `worktrees/wt`
   itself, and R equals W there. Probe: `_worktree_divergence(wt, bare) == []`. Activation
   exits 1 there, but for a different rule (`core.hooksPath is …/elsewhere, so a hook in
   …/bare.git/hooks would never run`), and doctor says `not active in this clone`. So the
   fixture `_bare` (test post:1277-1289) now adds a **second** linked worktree `wt2`. The
   divergence goes on `worktrees/wt2`
   (`test_the_linked_worktrees_of_a_bare_repository_are_compared`, post:1304-1317). It runs
   over `bare.git`, `bare.git ` and `bare.git\r`, so the same test also pins item 1.

3. **My addition: the named directories are printable.** Git's name sanitiser keeps bytes
   ≥ 0x80, so `git worktree add <tmp>/caf\xe9` creates `worktrees/caf\xe9` (verified). The
   guard names it, and `main` crashes with `UnicodeDecodeError`. v2 avoided the crash
   inside `secret_guard_status`, but its hint held a lone surrogate, and `_Report.row`
   (main:64) prints to stdout. On this host that is strict UTF-8
   (`sys.stdout.errors == 'strict'`). A probe through `_Report().row` on a strict UTF-8
   stream showed: v3 hint printed, v2-shape hint →
   `UnicodeEncodeError … surrogates not allowed`. A name ending in CR (item 1) would also
   print a raw `\r` and overwrite the start of the doctor row. `_printable_path`
   (post:654-661) decodes the bytes with `backslashreplace` (→ `\xe9`). It then applies the
   repo's existing rule for printing text into a report, `handoff._printable`
   (`template/src/pdca_harness/handoff.py:400-411`, #534, `str.isprintable` decides), so
   `\r` → `\\r` and ESC → `\\x1b`. I did not import handoff's helper. `handoff` already
   imports `doctor` lazily (`handoff.py:124`, `:436`), so doctor importing a private
   handoff helper would invert that dependency. The cost of a local copy is 8 lines.

4. **Kept from v2 (the round-1 fix):** R and W are read as bytes (`_git_bytes`,
   post:647-651; `_hooks_path_at`, post:736-743). A trailing CR and a value that is not
   UTF-8 therefore compare literally, as `activate.sh:150-155` and `:196-198` do. Tests:
   post:1247-1262.

## The change, cited

- `template/src/pdca_harness/doctor.py`
  - main:622-628 → post:622-629: the module comment now says that the worktree rule is
    the one exception to "doctor runs the guard instead of re-implementing it". The dry
    copy has no worktrees (main:747-774).
  - New post:647-651 `_git_bytes`: needed because `_git_raw` (main:640-643, `text=True`)
    loses a CR and raises on non-UTF-8 output. See "Deviation" below.
  - New post:654-661 `_printable_path` (item 3).
  - main:718-731 `_worktree_overrides` (the v10 rule: `extensions.worktreeConfig` only,
    `config --worktree`, enumerated through `worktree list` checkouts) is replaced by
    post:736-743 `_hooks_path_at` and post:746-770 `_worktree_divergence`. Each part
    mirrors the peer `template/.secret-guard/activate.sh`:
    - `bare` detection reads the first `worktree list --porcelain -z` record, up to the
      first empty line (`activate.sh:186-187`; same signal as `_repo_worktrees`, main:687-696).
    - The common dir is used unless the main worktree is bare (`activate.sh:189`).
    - Every `worktrees/` entry, dot-prefixed ones included, with a regular `gitdir` file
      (`activate.sh:191-192`: `*`, `.[!.]*`, `..?*` together = `iterdir()`; `[ -f ]` =
      `os.path.isfile`, both follow symlinks).
    - set/unset comes from `config --get` (non-zero = unset, `activate.sh:159`, `:196`).
      The value comes from `config --path` minus one `\n` (`:150-155`), and is `""` when
      `--path` fails (`:197`).
    - Flagged unless both are unset, or both are set and non-empty and equal
      (`activate.sh:198-201`).
    - R set but empty (or `--path` fails at R) → no finding, and the existing empty-path
      check (main:806-811, post:849-854) reports the row. The guard dies before its loop
      there (`activate.sh:161`, `:167-168`).
  - main:780 → post:819: the common dir is read as bytes. main:797 → post:836-838: exact
    path, only its newline dropped (item 1).
  - main:799-803 → post:840-846: same position in the row (before the empty/relative
    checks). The hint names each differing git directory and carries the guard's remedy
    (`activate.sh:203-207`): write `core.hooksPath` identically in every worktree (same
    absolute path, no trailing slash difference) or unset it everywhere, then doctor's
    `again` text.
- `template/tests/test_doctor.py` (the brief's test file)
  - `_activate` (main:1026-1032 → post:1026-1040) can expect a refusal and returns the
    guard's output. The output is decoded with `os.fsdecode` (no newline translation,
    surrogateescape), so a `\r` or non-UTF-8 byte in a named directory equals `str()` of
    that `Path`.
  - `_assert_names` (post:1177-1186) asserts all of these: `WARN`; the new wording; the
    hint lists **exactly** that directory (`"(<dir>)"`), so a WARN from a later check or
    an extra name cannot pass; and the real guard refuses and names the same directory.
  - Brief criteria 1–5 → post:1208-1245 (gitdir include, plus the missing-checkout leg;
    onbranch; dot-prefixed `.topic` via the brief's rename fixture; trailing slash, plus
    a `stray` entry with no `gitdir`; `~nosuchuserzz/h`). Criterion 6 → post:1166-1172.
    Criterion 7 → post:1291-1302 (now via `_bare`, which also has `wt2`; still green on
    `main`). Criterion 8 → every other test in the file.
  - Round-1 items → post:1247-1262. Round-2 item → post:1304-1317. Item 3 → post:1264-1275.

## Red → green (run through the project's C4 gate, `engine/scripts/run-verify.sh`)

Run from the instance root with `PDCA_BUNDLE=$PDCA_DO_OUTPUT`, `PDCA_WORKTREE=<worktree>`
and a `timeout 900` wrapper. The script reads only `$PDCA_BUNDLE/patch.diff`.

- Green leg: `Ran 88 tests … OK`. No skips: the non-UTF-8 name test ran.
- Red leg (production hunks reverted by the script): `Ran 88 tests … FAILED (failures=11,
  errors=1)` → `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`. Every
  red is the intended one:
  - `'OK' != 'WARN'`: gitdir, onbranch, dot-prefixed, trailing slash, unexpandable, CR
    value, non-UTF-8 value, bare `bare.git`.
  - `('WARN', 'not active in this clone…') != ('OK', '')`: bare `bare.git ` and
    `bare.git\r`.
  - worktreeConfig: the v10 hint lacks the new wording.
  - non-UTF-8 name: `UnicodeDecodeError` from `main`.

  `test_a_bare_repository_directory_is_never_named` and `test_activated_and_current_is_ok`
  stay green on `main`, as the brief requires.
- **The tests bind the round-2 finding, not just `main`'s broader gap.** With **v2's**
  `doctor.py` swapped in, exactly 3 tests fail: subtest `bare.git ` and subtest
  `bare.git\r` (`not active in this clone`), and the non-UTF-8 name test (hint carries a
  raw surrogate, not `\xe9`). Subtest `bare.git` passes on v2, which matches the
  reviewer's "the current code is correct" for that half.
- **The bytes read is load-bearing.** With the minimal "drop `.strip()` only" variant
  (`d = Path(common.removesuffix("\n"))` on the text-mode read), `bare.git ` passes but
  `bare.git\r` still fails (`not active in this clone`).

After each swap, my version was restored from `patch.diff` and checked byte-identical
(`git diff | cmp - patch.diff`).

## Refute my own test (forced)

- **(a) Genuine red? Yes.** The C4 gate reverted the production hunks and the module went
  red with the 12 intended results listed above. The round-2 tests also go red against
  the rejected v2 production code (3 failures), and the CR subtest goes red against the
  text-mode variant.
- **(b) Production path? Yes.** Every new and changed test reaches the behaviour only
  through `doctor.secret_guard_status` (`self._status()`). That is the function
  `doctor.run` calls (main:919), it exists before the fix, and no new helper is imported
  (the red leg ran 88 tests, with no loader failure). Activation is the real
  `template/.secret-guard/activate.sh`, copied into the fixture's upstream. Git is real
  (2.53.0). `_assert_names` checks that the real guard refuses and names the same
  directory doctor names.
- **(c) Fixture includes the fault? Yes.** Each divergence is real Git configuration
  (includeIf `gitdir:` / `onbranch:`, worktreeConfig), and the real guard refuses it: the
  refusal is asserted in every `_assert_names`. The reviewer's fixture is built exactly:
  an activated bare repo whose directory name ends in a space (and one ending in a CR),
  with a divergent linked worktree. The bare guard keeps the bare directory's own value
  in place. The non-UTF-8 test creates a real worktree whose git dir is `caf\xe9`. It
  skips only where the file system refuses such a name (for example APFS); on this host
  and on ubuntu CI it runs.

## Alternatives ruled out (with costs)

- **Compute an exact path only for the finding and leave `d = Path(common.strip())`.**
  The extra lines are about the same (+3 for a second variable). But the rest of the row
  (symlink check, `not active` check, artifact compare, main:805-872) would keep using the
  wrong directory. For `bare.git ` that is a false `not active`, and for `bare.git\r` it
  reads the sibling repo's artifacts and gives a false `OK`. One `d`, read once and
  correctly, fixes the cause and keeps one notion of "the git directory" in the function.
  It is a 1-line change of the existing assignment plus the read on main:780.
- **Drop `.strip()` in text mode.** Shown above to still fail for a CR.
- **Escape only non-UTF-8 bytes and print control characters raw, as the guard does.** That
  is 1 line instead of 3. Rejected: a raw `\r` overwrites the row and a raw `\n` could
  forge one, which is exactly what #534 fixed for handoff.
- **Import `handoff._printable`.** Rejected for the dependency direction (see item 3).
- **The reviewer's literal one-worktree bare variant.** It cannot exercise the rule
  (probe above).

## Deviations from the brief (for the human)

- **"`_git_raw` is enough; no new git helper."** The round-1 review showed it is not:
  `text=True` turns a trailing CR into a newline and raises on non-UTF-8. `_git_bytes`
  (5 lines, post:647-651) is the smallest correct reader. v2 introduced it, and round 2
  accepted it.
- **Hint display.** For ordinary names the hint names the directory exactly as the guard
  prints it. For a name with a byte that is not UTF-8, or a non-printable character,
  doctor shows an escape (`\xe9`, `\r`) where the guard prints raw bytes. The test
  asserts both forms (doctor's escaped form, the guard's raw form).
- **Criterion 7's fixture** has a second linked worktree, `wt2`, so the same fixture
  serves the new compare test. That is a superset of the brief's fixture; the test is
  still green before and after.

## Gates and commit-readiness

- **Target commit hooks** (`.pre-commit-config.yaml`: the forbidden machine-local-file
  filter plus gitleaks): neither touched path matches the filter regex. `gitleaks stdin
  --no-banner --redact --ignore-gitleaks-allow` came back clean on both files and on
  `patch.diff`, under both the default rules and the guard's own
  `secret-guard-gitleaks.toml`. Caveat: the local gitleaks is 8.21.2, while the hook pins
  v8.30.1. Running the real hook would have meant staging files and writing pre-commit's
  cache under `~`, outside my roots.
- **Formatter:** the target has none configured for Python. `git diff --check` is clean,
  and no added line exceeds 100 columns.
- **C5-prod-path** (advisory): `patch adds no new test file — nothing to assert`. The
  module imports `pdca_harness.doctor`.
- **T3** (`engine/scripts/run-suite.sh`, `timeout 2400`):
  - Root suite: 56 ran, 3 errors.
  - Driver suite: 3969 ran, 1 failure, 1 error, 19 skipped.

  All 5 reproduce on the **untouched base**: I reverted both files, ran exactly those 5,
  saw the same failures, and restored. They are sandbox artifacts:
  - The root render/update tests `copytree` the worktree and hit
    `PermissionError: …/.mcp.json`, `.claude/commands` (the sandbox's unreadable
    placeholder files).
  - `test_leaf_workspace_admission…keyring_either`: `socket()` →
    `Operation not permitted`.
  - `DoctorNestedUserns.test_real_installed_copy_nests`: `bwrap exists but the leaf rule
    does not trust it`. v2's review also saw this on the base.

## Pre-existing, out of scope (follow-up candidates, not fixed here)

- `_repo_worktrees` (main:687-696, called at main:836) decodes `worktree list --porcelain`
  as text. A clone with a non-UTF-8 worktree *path* therefore still crashes doctor later
  in the row when the worktree finding does **not** fire. That is the pre-commit-location
  check, not the worktree rule.
- The row's own `hooks_path` read (main:807, post:850) is still text with `.strip()`. The
  brief puts that out of scope, and the finding now does its own literal read.
- Other hints print `d` raw (for example the symlink hint, main:827).
- The guard's separate refusal of a reference value with an embedded newline
  (`activate.sh:163-166`) is excluded by the brief.
