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

Review of #1181 to escape paths in three `pdca doctor` secret-guard warnings while preserving their status, wording, and printable path spelling.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Decide whether #1181 should cover the hooks and pre-commit hints alongside the Git-directory hint — the brief extends the original ticket to address the same terminal-output defect at all three sites (`template/src/pdca_harness/doctor.py:859`, `:871`, `:884`). |
| C2 Reproduction (red pre-fix) | PASS | With only the production change stashed, 8 subcases failed across all three hints because the returned names contained raw control characters, a bidi override, or lone surrogates (`template/tests/test_doctor.py:1436`, `:1449`, `:1472`, `:1486`). |
| C3 Change | PASS | The three warnings preserve their status and remediation text. The exact-string regression cases confirm that printable values, including `./hooks/`, keep their spelling (`template/tests/test_doctor.py:1436`, `:1443`, `:1472`, `:1486`). |
| C4 Verification (red→green) | PASS | The same 92-test doctor suite went from 8 failed subcases to all passing after the stash was restored. The restored diff matches the bundle, and `gate-logs/C4-verify.log` records the same result. |
| C5 Causal adequacy | PASS | Escaping at the three interpolation sites removes the raw-path output directly. The cases call production code through real Git fixtures, and the CLI smoke check confirmed the warnings reach stdout as printable UTF-8 (`template/src/pdca_harness/doctor.py:660`, `:859`, `:871`, `:884`, `:967`). |
| T1 Structure | PASS | The formatting stays in the existing helper and warning branches. The regression cells extend the shipped `SecretGuard` fixture and are discoverable by the rendered suite (`template/src/pdca_harness/doctor.py:654`, `template/tests/test_doctor.py:1423`, `tests/test_render_and_run.py:81`). |
| T2 Shape | PASS | `git diff --check` and the target's docs workflow commands passed locally, including the 76-page render and link audit. The frozen `gate-logs/T2-docs.log` and `gate-logs/host-ci-docs.log` also record clean lint and rendering (`.github/workflows/docs-check.yml:40`). |
| T3 Runtime | PASS | `gate-logs/T3-suite.log` records 61 root tests passing and 3,973 driver tests run with 5 skips. The additional local runtime run had one optional sandbox test failure that reproduced identically on the pre-fix tree (`template/tests/test_leaf_sandbox_install.py:1295`). |
| T4 Contribution | N/A | `gate-logs/T4-contribution.log` records the expected deferral because the PR description had yet to be drafted. The contribution audit runs at publish. |
| T5 Judgment | NEEDS-HUMAN | Decide whether the recorded prior-art check is sufficient for sign-off — the brief reports a closed-unmerged PR search for both affected paths and documents merged history for `doctor.py` alone. A two-path `git log` in the supplied target returned only the synthetic base. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the escaped names remain clear enough for operators to find and repair the reported path — local `pdca doctor` printed one printable UTF-8 `WARN` line for each affected hint and preserved `./hooks/` exactly (`template/src/pdca_harness/doctor.py:967`). |

The production-path scanner logged that it had no new test file to inspect (`gate-logs/C5-prod-path.log`). The independent red→green run exercised the appended tests through `secret_guard_status` (`template/tests/test_doctor.py:1042`).

The disposable target has no prior-release tags. The frozen T3 log supplies the render and release-update evidence. In the 72-test local runtime selection, 71 tests passed and the optional installed-`bwrap` test failed because the sandbox exposes a copy that the leaf's ownership check distrusts. The same test failed at the same assertion with the production diff stashed.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue 1181 (doctor-secret-guard-hints-printable-paths)

Lenses: correctness bugs the patch introduces, and reuse, simplification and efficiency. Every line cited below is on the patched target at `$PDCA_TARGET`.

## Correctness — production (`template/src/pdca_harness/doctor.py`)

No defects found.

- `template/src/pdca_harness/doctor.py:859`, `:871` and `:884`: all three hints now insert the name through the existing `_printable_path` (`:654`). That mirrors the peer call site at `:844`, so no new helper is duplicated. The function gets each value as doctor holds it:
  - `:859` gets the `str` `hooks_path`. It is not passed through `Path(...)` first, so `./hooks/` is not normalized.
  - `:871` gets the `Path` `d`.
  - `:884` gets the `str` `exe`.
- `_printable_path` cannot gain a new crash path on these inputs. Its `os.fsencode` would only raise on a lone surrogate outside U+DC80–U+DCFF, and none of these values can hold one:
  - `hooks_path` comes from a strict `text=True` decode (`:641-644`), so it holds no surrogates.
  - `recorded` is decoded with `errors="replace"` (`:880`), so it holds no surrogates.
  - `d` (`:838`) and `on_path` (from `os.environ`) only ever hold surrogateescape surrogates, which are in that range.
- The rest of each hint is unchanged: the same `WARN`, and the same sentence. The `:884` f-string was split across lines differently, but the wording is identical. The existing assertions still match, and the new tests check the full strings.
- The widened signature `Path | str` (`:654`) changes only the type hint, as the brief allows. The docstring now states that a `str` is never re-parsed as a `Path`.

## Correctness — tests (`template/tests/test_doctor.py`)

- NEEDS-HUMAN [impl] — `template/tests/test_doctor.py:1444` has a raw U+202E (RIGHT-TO-LEFT OVERRIDE) inside the string literal `"rel‮hooks"`. This is the Trojan Source pattern, the very kind of character this fix escapes.
  - It reorders how the rest of that source line displays in editors and in the GitHub diff view, which marks the file as containing bidirectional Unicode.
  - A reviewer therefore cannot read the case as written. Write it as `"rel‮hooks"`; the value under test stays the same.
  - In the same way, `:1481` has a raw U+FFFD in `"tool�"`. It is harmless but invisible, and `"tool�"` would say what it means.
  - Severity: P3, a test-readability and conformance nit. It does not change behaviour.
- The four new tests can fail, and they did fail before the fix. `gate-logs/C4-verify.log` shows 8 subtest failures with the fix reverted, including a raw `\r` and a `\udce9` reaching the hint, and a pass with the fix (C4 PASS).
- Each test also includes a case with nothing to escape (`bare.git`, `./hooks/`, `.venv`, `tool`). These pin byte-identical output, which the success criterion requires.
- Subtest isolation looks sound:
  - `test_a_symlinked_artifact_names_the_git_directory_printably` (`:1423`) builds a new `_bare` under `self.tmp.resolve()/i` for each case.
  - `_name_or_skip` (`:1414`) probes with a distinct name each time, and `skipTest` inside `subTest` skips only that case.
  - `test_a_pre_commit_on_path_in_the_clone_is_named_printably` (`:1459`) puts a new directory first on PATH for each case, so `shutil.which` finds the intended copy. The directories left from earlier cases are untracked and do not affect the result.
- The tests run in the suite CI already runs for `test_doctor`, so the rubric's "tests CI does not run" class does not apply (T3-suite: root suite OK).

## Reuse / simplification / efficiency

Nothing to raise.
- The fix reuses `_printable_path` rather than adding a second escaper.
- `_assert_printable` (`:1410`) factors out the `isprintable` and `encode("utf-8")` checks. Before, the existing peer test wrote that check inline (`:1275`), so this is a small improvement rather than a duplicate.
- Nothing runs in a hot path. The escaping happens only on a WARN return.

## Rubric classes touched

The patch does not touch any of these surfaces:
- bundle, branch, worktree or tracker state
- locks
- Markdown parsing
- workflows
- `template/` versus rendered-output parity, since the change is inside `template/` itself

So no partial-state, persistence-order or stale-state findings apply.

Aside from the P3 test-source nit above, the diff is clean on both lenses.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — Decide whether #1181 should cover the hooks and pre-commit hints alongside the Git-directory hint — the brief extends the original ticket to address the same terminal-output defect at all three sites (`template/src/pdca_harness/doctor.py:859`, `:871`, `:884`).
- [ ] T5 Judgment — Decide whether the recorded prior-art check is sufficient for sign-off — the brief reports a closed-unmerged PR search for both affected paths and documents merged history for `doctor.py` alone. A two-path `git log` in the supplied target returned only the synthetic base.
- [ ] Validation — fitness-to-purpose — Decide whether the escaped names remain clear enough for operators to find and repair the reported path — local `pdca doctor` printed one printable UTF-8 `WARN` line for each affected hint and preserved `./hooks/` exactly (`template/src/pdca_harness/doctor.py:967`).
- [ ] `template/tests/test_doctor.py:1444` has a raw U+202E (RIGHT-TO-LEFT OVERRIDE) inside the string literal `"rel‮hooks"`. This is the Trojan Source pattern, the very kind of character this fix escapes.
- [ ] **The "not UTF-8 → `\xNN`" promise cannot be met for the `core.hooksPath` hint (`:858`). That case crashes doctor before any hint is built.** The criterion says "a byte that is not UTF-8 appears as `\xNN`", and the invariant says "No name read from the clone … can put a raw control … into a doctor report line". But `hooks_path` is read through `_git_raw` (`doctor.py:641-644`), which runs `subprocess.run(..., text=True)` and so decodes strictly. I tested this on bb9d9ec: with `hooksPath = rel\377hooks` in `.git/config`, `_git_raw(repo, 'config', '--get', 'core.hooksPath')` raises `UnicodeDecodeError: 'utf-8' codec can't decode byte 0xff`. That happens at `:849`, before `:858` is reached. The call at `:962` has no exception handler, so the whole doctor run fails. Escaping the f-string cannot produce `\xNN` here. Either narrow the criterion for this hint to control and format characters only, or name the read through `_git_raw` as a second, separate fix (switching to `_git_bytes`). That second fix would be a real scope change for the human to decide.
- [ ] **The same claim is false for the "recorded" pre-commit path (`:883`).** In the loop over `("recorded", recorded)`, `recorded` comes from `_read_bytes(...).decode(errors="replace")` (`doctor.py:879`). A byte that is not UTF-8 has already become U+FFFD before the hint is built. U+FFFD is printable, so `_printable_path` leaves it as it is. The hint can never contain `\xNN` for that name. Only the `on PATH` value (`shutil.which`, which uses surrogateescape) can produce it. The criterion should say which inputs the `\xNN` clause covers. As written, a Check reviewer would find it false for half of the `:883` hint.
- [ ] **"Escaped as `_printable_path` escapes it" conflicts with "a name that needs no escaping prints byte-identical to today" for the two values held as `str`.** `_printable_path` takes a `Path`. `hooks_path` (`:851`) and `exe` (`:881`) are plain `str`. The obvious change, `_printable_path(Path(hooks_path))` or `_printable_path(hp)`, also normalizes the text. I checked: `Path('hooks/')` gives `hooks`, `Path('./hooks')` gives `hooks`, and `Path('a//b')` gives `a/b`. A relative `core.hooksPath = ./hooks/` contains nothing that needs escaping, yet the hint would then print `hooks`. That breaks the byte-identity clause. The brief should either require escaping the original string with the same rule (`os.fsencode` accepts a `str`), or drop the byte-identity promise for these two hints. It should also add a test case with a trailing slash or `./`, so Check can tell which one Do chose.
- [ ] **The invariant claims more than the scope fixes.** The invariant says "a property of every hint of the row". But the same row's label at `doctor.py:964` (`f"secret guard ({repo.name})"`) inserts a filesystem name without escaping it. The brief puts "any other doctor row" out of scope, but this is the same row. Either list `:964` in the scope, or word the invariant as "the three hints" so it does not promise a property that the patch leaves broken.
- [ ] **Check the target and the conflict on the record.** The repo + branch target is `main`, and bb9d9ec is its current head. Neither the thread nor `sources/` (empty) records `Conflicts with: 1182`, and there is no `dependency-state.json`. I could not confirm offline that #1182 is open and edits `:849-859`. It is not a declared prerequisite, so this cannot strand the bundle, but the wave split depends on it being true.

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: iterated-to-Do
- Iteration delta (if iterating): Auto-iterate (round 1): rebuilding for the implementation-level findings — `template/tests/test_doctor.py:1444` has a raw U+202E (RIGHT-TO-LEFT OVERRIDE) inside the string literal `"rel‮hooks"`. This is the Trojan Source pattern, the very kind of character this fix escapes.. Deferred, not addressed here: 7 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-13

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 5 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
