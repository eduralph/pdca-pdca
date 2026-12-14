# Result — issue 1181 / doctor-secret-guard-hints-printable-paths

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: `pdca doctor`'s "secret guard" row still puts raw filesystem names into
  its hint text. #1149 (PR #1179, commit 998a44b) escaped only the new worktree finding,
  using `_printable_path` (`template/src/pdca_harness/doctor.py:654-661`, used at `:843`).
  Three hints in `secret_guard_status` (`doctor.py:816-915` on `origin/main` bb9d9ec)
  still insert the name unescaped:
  - `:870` — the symlinked-artifact hint inserts the git directory `d`:
    `f"{', '.join(links)} in {d} is a symlink; {again}"`;
  - `:858` — the relative / through-a-work-tree hint inserts the `core.hooksPath`
    value: `f"core.hooksPath ({hooks_path}) is relative or passes through a work tree…"`;
  - `:883` — the pre-commit-in-a-checkout hint inserts the pre-commit executable path:
    `f"the pre-commit {which} ({exe}) is in a checkout of this repository…"`.

  A name that holds a control character (ESC, CR, newline, a bidi override) or a byte
  that is not valid UTF-8 is therefore printed to the terminal as written. It can
  garble or overwrite the doctor report, or forge a line of it. Reproduced at Plan on
  bb9d9ec with the existing `SecretGuard` fixture. Each of the three hints returned the
  ESC byte raw: `'secret-guard-run in /tmp/…/b/bare.git\x1b[2K is a symlink; …'`,
  `'core.hooksPath (rel\x1b[2Khooks) is relative …'`, and
  `'the pre-commit on PATH (/tmp/…/clone/.venv\x1b[2K/bin/pre-commit) is in a checkout …'`.
- Success criterion: Each of the three hints above shows its name escaped by
  `_printable_path`'s rule. The rule is applied to the **original value as doctor holds
  it**: the `Path` `d`, and the `str` values `hooks_path` and `exe`. A `str` is never
  re-parsed through `Path(...)` first, because that normalizes it (`./hooks/` becomes
  `hooks`, `a//b` becomes `a/b`). `os.fsencode` accepts a `str`, so the same rule
  applies to it unchanged. A control or format character appears as its escape (`\x1b`,
  `\r`, `\n`, `‮`). A byte that is not UTF-8 appears as `\xNN`, but only where the
  value reaches the hint still holding that byte: the git directory (`:870`, built with
  `os.fsdecode` at `:838`) and the `on PATH` pre-commit (`:883`, from `shutil.which`).
  The `recorded` pre-commit was already decoded with `errors="replace"` at `:879`, so a
  bad byte shows there as U+FFFD, which is printable and is left as it is. A
  non-UTF-8 `core.hooksPath` never reaches `:858`. Because of that, each returned hint
  contains no character for which `str.isprintable()` is False, and
  `hint.encode("utf-8")` does not raise. The new tests in `template/tests/test_doctor.py`
  prove this for each of the three hints, using a name that holds a control
  character. Status and wording are otherwise unchanged: the same `WARN` and the same
  sentence, with only the inserted name escaped. A name that needs no escaping prints
  byte-identical to today. This includes a relative `core.hooksPath = ./hooks/`, whose
  `:858` hint must still read `core.hooksPath (./hooks/)`; a test cell asserts this. Every
  existing `SecretGuard` test stays green.
- Repo + branch target: eduralph/pdca-harness @ main
- Scope (one logical fix) / out of scope: Make the three hints at `doctor.py:858`, `:870` and `:883` print the name
  they insert as `_printable_path` prints it, and add one test per hint. (Widened from
  the issue's literal "git directory" to every path in the row's hints. The issue's
  invariant applies equally to all three, and the Plan probe showed all three leak.
  The human may narrow this back to `:870` at sign-off.) / out of scope: the
  dry-activation failure text at `:898` (`cannot verify (a dry activation failed:
  {dry})`), which is activation's own stderr line, not a name doctor inserts; any
  other doctor row; the row label `secret guard ({repo.name})` at `:964` (an
  operator-chosen checkout name, see Invariant); the `activate.sh` messages; adding a
  newline check for `core.hooksPath` (that is #1182); how `core.hooksPath` is read at
  `:849-850`, including the strict-decode crash on a non-UTF-8 value (a follow-up issue
  for the human to file; it overlaps #1182); changing what `_printable_path` does
  (letting it accept a `str` as well as a `Path` is a type-hint change only, and is
  allowed).

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: likely-fix
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix: pass — C4 PASS — red without the fix, green with it
- C5 added test exercises production, not a copy: pass — patch adds no new test file — nothing to assert

## 4. Conformance (Check — stack)
- T1 Structure: none — (no gate configured)
- T2 shape: docs lint + site render link audit: pass — docs lint clean, site render + link audit clean
- T2 host CI parity: target docs-check.yml on the pushed tree: pass — host CI parity on the patched tree — docs lint clean, site render + link audit clean
- T3 runtime: render/update-compat + offline driver suites: pass — root suite OK, driver suite OK
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

Review #1181, which makes the git directory, `core.hooksPath`, and pre-commit paths printable in `pdca doctor` secret-guard warnings.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Decide whether #1181 should cover the two additional paths — its issue names the git directory, while the brief applies the same terminal-output requirement to `core.hooksPath` and pre-commit (`brief.md:89`, `template/src/pdca_harness/doctor.py:859`, `template/src/pdca_harness/doctor.py:884`). [Issue #1181](https://github.com/eduralph/pdca-harness/issues/1181) |
| C2 Reproduction (red pre-fix) | PASS | With the tests retained and only production stashed, all three warning sites exposed raw non-printable names in eight failing subtests (`template/tests/test_doctor.py:1413`, `review-c4-red.log:204`, `gate-logs/C4-verify.log:115`). |
| C3 Change | PASS | The exact-message checks confirmed preservation of `WARN`, the warning sentences, and printable spellings including `./hooks/` and the recorded replacement character U+FFFD (`template/tests/test_doctor.py:1438`, `template/tests/test_doctor.py:1447`, `template/tests/test_doctor.py:1485`). |
| C4 Verification (red→green) | PASS | After restoring the production patch, the same 92 doctor tests passed with zero skips (`template/tests/test_doctor.py:1426`, `review-c4-green.log:100`, `gate-logs/C4-verify.log:13`). |
| C5 Causal adequacy | PASS | Escaping at the output boundary addresses raw path interpolation directly. The real CLI printed one printable UTF-8 `WARN` for each of the four exercised cases (`template/src/pdca_harness/doctor.py:660`, `template/src/pdca_harness/doctor.py:964`). |
| T1 Structure | PASS | The changed blobs match the supplied patch, `git diff --check` passed, and the change fits the existing doctor module and its test class (`template/src/pdca_harness/doctor.py:654`, `template/tests/test_doctor.py:997`). |
| T2 Shape | PASS | Docs lint, the 76-page render and link audit, and the host workflow's checkers passed locally (`.github/workflows/docs-check.yml:40`, `gate-logs/T2-docs.log:11`, `gate-logs/host-ci-docs.log:11`). |
| T3 Runtime | PASS | Both suites passed in the frozen run. The local offline rerun's sole failure was a host-side Bubblewrap ownership check (`gate-logs/T3-suite.log:93`, `gate-logs/T3-suite.log:3878`, `template/tests/test_leaf_sandbox_install.py:1299`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check. The contribution gate deferred its substantive audit to publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | PASS | The added source contains no raw control or bidi characters, and a failure of the printability assertion displays the hint through `repr` (`template/tests/test_doctor.py:1413`, `template/tests/test_doctor.py:1448`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether readable single-line warnings meet the operator need for #1181 — a non-UTF-8 `core.hooksPath` still exits during the pre-existing config read, which the brief assigns to a follow-up (`template/src/pdca_harness/doctor.py:643`, `template/src/pdca_harness/doctor.py:850`, `brief.md:98`). |

The production-path gate reported that there was no new test file to scan (`gate-logs/C5-prod-path.log:10`). The appended tests import the real doctor module and call its production function with real Git repositories (`template/tests/test_doctor.py:17`, `template/tests/test_doctor.py:1042`). In the separate CLI run, the git directory showed `\r`, the configured hooks path showed `\u202e`, and the two executable warnings showed `\xe9` on PATH and U+FFFD for the recorded path. A separate raw-config run reproduced `UnicodeDecodeError` before the secret-guard row.

The merged-history check for both changed paths on `main` confirmed the existing worktree warning and the original secret-guard implementation. The changed-file lists for all 14 open and closed-unmerged PRs contained neither path. The overlapping #1182 issue remains open. [Worktree warning commit](https://github.com/eduralph/pdca-harness/commit/998a44bc3ea7), [secret-guard implementation commit](https://github.com/eduralph/pdca-harness/commit/2024ac5add1a), [issue #1182](https://github.com/eduralph/pdca-harness/issues/1182)

The frozen gate ran 61 root tests and 3,973 offline driver tests, with five offline skips. Locally, the 14 selected root tests passed and the prior-release check exited 77 because the disposable copy has no release tags (`tests/test_update_compat.py:245`, `gate-logs/T3-suite.log:77`). The local offline run recorded one failure and 19 skips across 3,973 tests. The isolated failure reproduced before the doctor probe ran. Both the installed Bubblewrap directory and executable appeared as UID 65534, while the trust check requires UID 0 (`review-offline.log:3782`, `template/src/pdca_harness/leaves.py:692`, `template/tests/test_leaf_sandbox_install.py:1299`).

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review - issue 1181 (doctor secret-guard hints, printable paths)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency.
Grounded on `$PDCA_TARGET` (patched tree). **No correctness defects found. There are no NEEDS-HUMAN items.**

## Correctness - clean

- `template/src/pdca_harness/doctor.py:859`: the `core.hooksPath` hint escapes the `str` `hooks_path` as it is held. It is not re-parsed through `Path(...)`, so `./hooks/` keeps its form. `os.fsencode(str)` uses surrogateescape, so a lone surrogate cannot raise here. The same sentence and status (`WARN`) are kept.
- `template/src/pdca_harness/doctor.py:871`: the symlinked-artifact hint escapes the `Path` `d`. `d` is built with `os.fsdecode` at `:840`, so a non-UTF-8 byte round-trips to `\xNN`. This is the same treatment as the peer worktree finding at `:844`.
- `template/src/pdca_harness/doctor.py:884-886`: the pre-commit hint escapes `exe` for both `on PATH` (raw `shutil.which`) and `recorded`, which is already decoded with `errors="replace"` at `:880`. U+FFFD is printable, so it is kept. Splitting the f-string so that only the parts with substitutions are f-strings does not change the output.
- `template/src/pdca_harness/doctor.py:654`: widening the type to `Path | str` changes only the type hint, which the brief allows. The function body is unchanged, and the existing caller at `:844` is unaffected.
- No raw control, bidi or non-ASCII character remains anywhere in `patch.diff`. The Trojan Source finding from iteration 1 (a raw U+202E in a test literal) is fixed: `template/tests/test_doctor.py:1448` now writes it as `\u202e`.
- The tests can fail, and they do exercise the fix. `gate-logs/C4-verify.log` shows all 8 control and non-UTF-8 subtests red on the pre-fix base: 3 `:870`, 2 `:858`, 2 `on PATH`, and 1 `recorded`. The 4 no-escape and U+FFFD cells pass on both sides, which makes them the byte-identity guards. That includes `./hooks/` at `test_doctor.py:1447`. The assertions are full-string `assertEqual`, not `assertIn`, so a wording drift would also go red.
- `template/tests/test_doctor.py:1417-1424`: `_name_or_skip` calls `skipTest` inside `subTest`. This skips only that subtest, so one refused name cannot hide the other cells. Probe directories live under `self.tmp`, which `addCleanup` removes. The leftover `.venv*` directories from earlier iterations of the on-PATH test, `:1469`, are not on PATH in later iterations, so they cannot change which `exe` is named.

## Reuse / simplification (optional, not blocking)

- `template/tests/test_doctor.py:1417-1424` (`_name_or_skip`) is a general version of the inline probe-and-skip in the existing `test_a_git_directory_name_that_is_not_utf8_is_named_printably` (`:1266-1271`). `_assert_printable` (`:1413-1415`) covers the hand-written `hint.encode("utf-8")` at `:1275`. That existing test could use both helpers. This is optional because the patch did not touch that test, and the rubric keeps out-of-scope tidying out of this PR.
- No duplicated production logic. All three call sites reuse the existing `_printable_path` helper as the brief directs, and no new escaping code was added.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] C1 Spec — Decide whether #1181 should cover the two additional paths — its issue names the git directory, while the brief applies the same terminal-output requirement to `core.hooksPath` and pre-commit (`brief.md:89`, `template/src/pdca_harness/doctor.py:859`, `template/src/pdca_harness/doctor.py:884`). [Issue #1181](https://github.com/eduralph/pdca-harness/issues/1181)
- [x] Validation — fitness-to-purpose — Decide whether readable single-line warnings meet the operator need for #1181 — a non-UTF-8 `core.hooksPath` still exits during the pre-existing config read, which the brief assigns to a follow-up (`template/src/pdca_harness/doctor.py:643`, `template/src/pdca_harness/doctor.py:850`, `brief.md:98`).
- [x] **The "not UTF-8 → `\xNN`" promise cannot be met for the `core.hooksPath` hint (`:858`). That case crashes doctor before any hint is built.** The criterion says "a byte that is not UTF-8 appears as `\xNN`", and the invariant says "No name read from the clone … can put a raw control … into a doctor report line". But `hooks_path` is read through `_git_raw` (`doctor.py:641-644`), which runs `subprocess.run(..., text=True)` and so decodes strictly. I tested this on bb9d9ec: with `hooksPath = rel\377hooks` in `.git/config`, `_git_raw(repo, 'config', '--get', 'core.hooksPath')` raises `UnicodeDecodeError: 'utf-8' codec can't decode byte 0xff`. That happens at `:849`, before `:858` is reached. The call at `:962` has no exception handler, so the whole doctor run fails. Escaping the f-string cannot produce `\xNN` here. Either narrow the criterion for this hint to control and format characters only, or name the read through `_git_raw` as a second, separate fix (switching to `_git_bytes`). That second fix would be a real scope change for the human to decide.
- [x] **The same claim is false for the "recorded" pre-commit path (`:883`).** In the loop over `("recorded", recorded)`, `recorded` comes from `_read_bytes(...).decode(errors="replace")` (`doctor.py:879`). A byte that is not UTF-8 has already become U+FFFD before the hint is built. U+FFFD is printable, so `_printable_path` leaves it as it is. The hint can never contain `\xNN` for that name. Only the `on PATH` value (`shutil.which`, which uses surrogateescape) can produce it. The criterion should say which inputs the `\xNN` clause covers. As written, a Check reviewer would find it false for half of the `:883` hint.
- [x] **"Escaped as `_printable_path` escapes it" conflicts with "a name that needs no escaping prints byte-identical to today" for the two values held as `str`.** `_printable_path` takes a `Path`. `hooks_path` (`:851`) and `exe` (`:881`) are plain `str`. The obvious change, `_printable_path(Path(hooks_path))` or `_printable_path(hp)`, also normalizes the text. I checked: `Path('hooks/')` gives `hooks`, `Path('./hooks')` gives `hooks`, and `Path('a//b')` gives `a/b`. A relative `core.hooksPath = ./hooks/` contains nothing that needs escaping, yet the hint would then print `hooks`. That breaks the byte-identity clause. The brief should either require escaping the original string with the same rule (`os.fsencode` accepts a `str`), or drop the byte-identity promise for these two hints. It should also add a test case with a trailing slash or `./`, so Check can tell which one Do chose.
- [x] **The invariant claims more than the scope fixes.** The invariant says "a property of every hint of the row". But the same row's label at `doctor.py:964` (`f"secret guard ({repo.name})"`) inserts a filesystem name without escaping it. The brief puts "any other doctor row" out of scope, but this is the same row. Either list `:964` in the scope, or word the invariant as "the three hints" so it does not promise a property that the patch leaves broken.
- [x] **Check the target and the conflict on the record.** The repo + branch target is `main`, and bb9d9ec is its current head. Neither the thread nor `sources/` (empty) records `Conflicts with: 1182`, and there is no `dependency-state.json`. I could not confirm offline that #1182 is open and edits `:849-859`. It is not a declared prerequisite, so this cannot strand the bundle, but the wave split depends on it being true.
- [x] C1 Spec — Decide whether #1181 should cover the hooks and pre-commit hints alongside the Git-directory hint — the brief extends the original ticket to address the same terminal-output defect at all three sites (`template/src/pdca_harness/doctor.py:859`, `:871`, `:884`).
- [x] T5 Judgment — Decide whether the recorded prior-art check is sufficient for sign-off — the brief reports a closed-unmerged PR search for both affected paths and documents merged history for `doctor.py` alone. A two-path `git log` in the supplied target returned only the synthetic base.

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: merged-wider
- Iteration delta (if iterating):
- By / date: Eduard Ralph / 2026-12-13

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 5 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
