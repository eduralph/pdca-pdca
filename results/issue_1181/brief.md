# Brief — issue 1181 / doctor-secret-guard-hints-printable-paths

> The Plan artifact (docs 02 §PLAN). Human-authored. Do reads ONLY this file.
> The field labels below are parsed by the driver — keep the `- **Label:** value`
> shape. The success criterion is the load-bearing field: it is the sentence
> Check tests "did this work" against.

- **Slug:** doctor-secret-guard-hints-printable-paths
- **Defect:** `pdca doctor`'s "secret guard" row still puts raw filesystem names into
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
- **Success criterion:** Each of the three hints above shows its name escaped by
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
- **Falsifiability:** RED is reproducible offline on the C4 gate. `run-verify.sh` runs
  `tests.test_doctor` from `template/` with `PYTHONPATH=src`, reverts only the
  production hunks and keeps the new test cells. The `SecretGuard` fixture already
  builds every state needed: real `activate.sh`, a local `up` remote, a fake
  `pre-commit` on PATH, and `_bare(base, name)` for a git directory with any name.
  Probed at Plan against an export of bb9d9ec: all three hints returned the raw `\x1b`.
  An assertion that the hint holds `\\x1b` (escaped) and no raw `\x1b` goes red
  before the fix. Only a file system that refuses the name could block this. The
  existing `test_a_git_directory_name_that_is_not_utf8_is_named_printably` handles
  that by calling `skipTest`. ESC and CR names are accepted on Linux ext4/tmpfs, the
  gate's host.
- **Invariant to restore:** Every filesystem name that a hint returned by
  `secret_guard_status` inserts (the git directory, the `core.hooksPath` value and the
  pre-commit executable) is printed in `_printable_path`'s escaped form, applied to the
  value as held. No name read from the clone or its environment can put a raw control
  or format character, or a lone surrogate, into a doctor secret-guard hint. Source:
  `_printable_path`'s own contract at `doctor.py:655-658`: "Printing the row then
  cannot fail on a name, and a name cannot hide or forge a line of the report". That
  contract was adopted for this row by #1149. The self-test passes: this is a property
  of every hint `secret_guard_status` returns, not of one call site.

  The invariant does not claim two things:
  - **The row label at `:964`** (`secret guard ({repo.name})`). That name is the
    operator's own target checkout from `pdca.toml` / the sibling layout. It is not
    read from the clone or its environment.
  - **A non-UTF-8 `core.hooksPath`.** That value crashes doctor in `_git_raw`
    (`text=True`, strict decode, `:641-644`) at `:849`, before any hint is built. This
    was re-probed on bb9d9ec: `UnicodeDecodeError ... byte 0xff`. That is a read
    defect, not an escaping one. It needs its own issue, because changing that read
    overlaps #1182.
- **Repo + branch target:** eduralph/pdca-harness @ main
- **Conflicts with:** 1182
- **Ordering note:** 1181 and 1182 both edit `secret_guard_status` in
  `template/src/pdca_harness/doctor.py` (the `core.hooksPath` block at `:849-859`) and
  append to `SecretGuard` in `template/tests/test_doctor.py`. They are scheduled in
  different waves so neither builds blind on the other's base. Either order works,
  because neither needs the other's change. Not oversized: one function, three
  f-strings, one test class.
- **Surfaces:** data
- **Difficulty:** low — one function (`secret_guard_status`) in one file, three hint
  strings. No caller or return contract changes.
- **Scope:** Make the three hints at `doctor.py:858`, `:870` and `:883` print the name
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
- **Cases:**
  - A name that holds a control or format character: escaped, in all three hints.
  - A name with nothing to escape: unchanged, byte for byte. This includes a relative
    `./hooks/` at `:858`, which is not normalized.
  - A non-UTF-8 byte in the git directory or in the `on PATH` pre-commit: shown as
    `\xNN`.
  - A non-UTF-8 byte in the `recorded` pre-commit: already U+FFFD before the hint is
    built, and left as it is.
  - A non-UTF-8 byte in `core.hooksPath`: crashes before the hint is built. Out of
    scope.
- **Repro instruction:** On `origin/main` (bb9d9ec), in the `SecretGuard` fixture
  (`template/tests/test_doctor.py:997`):
  (1) `_bare(self.tmp.resolve() / "b", "bare.git\x1b[2K")`, then `_activate()`, then
  replace `self.d / "secret-guard-run"` with a symlink to a moved copy, as
  `test_a_symlinked_artifact_warns` (`:1100`) does, then `_status()`. The hint holds a
  raw `\x1b`.
  (2) `_activate()`, then `git config core.hooksPath "rel\x1b[2Khooks"`, then
  `_status()`. The hint holds a raw `\x1b`.
  (3) `_activate()`, then put `self.clone / ".venv\x1b[2K" / "bin"` with a
  `pre-commit` symlink first on PATH, as `test_a_pre_commit_inside_the_clone_is_rejected`
  (`:1359`) does, then `_status()`. The hint holds a raw `\x1b`.
  Run from `template/`: `PYTHONPATH=src python3 -m unittest tests.test_doctor`.
- **External dependencies:** none
- **Test file:** template/tests/test_doctor.py (append cells to the existing
  `SecretGuard` class. The C4 gate reverts production hunks and keeps the test, so an
  appended cell earns its red.)
- **Citations expected:** Do must cite path:line on `origin/main` for every change.
  Peer call site to mirror: the worktree finding at `doctor.py:842-846`, which inserts
  its names through `_printable_path`. Peer test to mirror:
  `test_the_linked_worktrees_of_a_bare_repository_are_compared` (`test_doctor.py:1304`,
  #1149), which builds a git directory named with `\r` and asserts the escaped form.
- **Prior-art check (triage cycles):** by path, on `origin/main` after fetch.
  `git log -- template/src/pdca_harness/doctor.py`: 998a44b (#1149, the
  `_printable_path` origin), 2024ac5 (#959, which added `:858/:870/:883` raw). Neither
  escapes these hints. Open PRs touching `doctor.py` / `test_doctor.py`: none.
  Closed-unmerged PRs touching them: none. `gh search issues` for `_printable_path` /
  `hooksPath` found only #1149 (closed, the parent), #1182 (open, sibling) and #971 /
  #1139 (guard v11, unrelated).
- **Supersedes:** none
- **Disposition hint:** likely-fix

## STOP discipline

Draft only until Check sign-off. Pushing to a feature/draft branch and opening a
draft PR MAY happen during the cycle (useful for CI feedback). The PR MUST NOT be
marked ready before sign-off accepts.

Plan-review response: (1)+(2) The `\xNN` clause now covers only what can reach a hint
still holding the byte: the git dir at `:870` and the `on PATH` pre-commit at `:883`.
`recorded` is U+FFFD by `:879`. A non-UTF-8 `core.hooksPath` crashes at `:849`
(re-probed on bb9d9ec: `UnicodeDecodeError`). That crash is named as a separate read
defect, out of scope here; it is for the human to file as a follow-up, and it overlaps
#1182's read. (3) Escaping is now required on the original value as held: no
`Path(str)` re-parse, and a `./hooks/` byte-identity cell is required, so Check can
tell. (4) The invariant is narrowed to the hints `secret_guard_status` returns. The
`:964` label is out of scope because it is the operator's own checkout name, not a name
read from the clone. (5) #1182 is confirmed OPEN on the tracker (`gh issue view`), and
the `Conflicts with: 1182` stands.

## Iteration 1 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 1): rebuilding for the implementation-level findings — `template/tests/test_doctor.py:1444` has a raw U+202E (RIGHT-TO-LEFT OVERRIDE) inside the string literal `"rel‮hooks"`. This is the Trojan Source pattern, the very kind of character this fix escapes.. Deferred, not addressed here: 7 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Full previous attempt preserved in `iteration-v1/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).
