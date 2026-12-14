# Build notes — issue 1182 / doctor-warn-hookspath-newline

Target: eduralph/pdca-harness @ main. The worktree base is `b14d4f6` ("pdca-integrate:
issue_1181"), which is the brief's bb9d9ec with sibling #1181 folded in. Line numbers below
are on the patched worktree; the brief's `:816-915` etc. are on bb9d9ec. #1181 moved them
slightly (for example, `secret_guard_status` is now at `doctor.py:819`).

## Change

`template/src/pdca_harness/doctor.py`
- `:843-847` (new; `again` is `:842`): the first `core.hooksPath` check in `secret_guard_status`. It comes
  right after `again` is built and **before** `_worktree_divergence` (`:848`) and the
  empty, relative and not-active checks (`:857-880`):
  `if b"\n" in (_hooks_path_at(repo) or b""): return WARN, "core.hooksPath contains a
  newline, which the guard cannot compare reliably; set a plain absolute path, then run
  there: <GUARD_ACTIVATE>"`.
  - It reads the value through `_hooks_path_at` (`:739-746`), the peer the brief cites. That
    helper returns None if the value is unset and b"" if `config --path` fails. Otherwise it
    returns the `config --path` bytes minus exactly one trailing `\n`, which is activation's
    `get_hooks_path` (`activate.sh:152-155`). So unset and unreadable values never fire this
    check, and those states keep today's result (fail-closed rule; the
    `activate.sh:161` gap is left out of scope).
  - Because the read is in bytes, a CR stays a CR. It is not universal-newline-translated
    the way `_git_raw` (`:643`) would translate it.
  - The wording mirrors `activate.sh:164-165`. The hint echoes no value, so it needs no
    `_printable_path` and stays on one line. It ends with `GUARD_ACTIVATE` through `again`.
- `:628-631`: the design-note comment now names two exceptions (the newline rule and the
  worktree rule) instead of "the one exception", as the brief's Supersedes field requires.

`template/tests/test_doctor.py`: new cells appended to `SecretGuard` (`:1495-1553`).
- `_set_hooks_path_raw` (`:1497`) runs `--unset-all` on the clone's value and then appends
  `[core] hooksPath = "<bytes>"` to `.git/config`. This lets quoted escapes (`\n`) and raw
  CRs reach Git exactly as written.
- `_assert_newline` (`:1504`) checks five things: the result is WARN, the hint contains
  "core.hooksPath contains a newline" and "set a plain absolute path", it ends with
  `GUARD_ACTIVATE`, and it holds no `\n` and no `str(ext)`. It also checks that
  `_activate(refused=True)` prints "contains a newline". This mirrors the peer
  `_assert_names` (`:1177`).
- (a) `:1516`: a trailing `\n`. The test first asserts `('OK','')` before the newline is
  written. (b) `:1523`: `\nx` in the middle of the value. (c) `:1529`: the value is only
  `\n`. (d) `:1535`: a newline value plus a linked worktree whose value diverges, set
  through `includeIf gitdir`. The test asserts `_worktree_divergence` really lists that
  worktree, so the precedence is actually exercised. (e) `:1545`: subTests for `<ext>\r`
  and `<ext>\rx`, each asserting no "contains a newline".
- In (d), the raw reference value is written **before** `_include` adds its `includeIf`
  section. Git config is last-wins in file order, so writing the appended `[core]` after
  the include would hide the worktree's divergent value.

## Red → green (the brief's command, run from `template/` with `timeout`:
`PYTHONPATH=src python3 -m unittest tests.test_doctor[.SecretGuard]`)

- Post-fix: 44/44 tests in `SecretGuard` pass. Across `tests.test_doctor`,
  `test_preflight`, `test_dependency_guard`, `test_handoff` and
  `test_builder_sandbox_claude`, 280 tests ran: all OK, 3 skipped. That covers every
  template suite that mentions the secret guard, plus the suites that import doctor. The
  root suite `tests.test_secret_guard_sync` also passes (9/9).
- With only the production hunks reverted (`git checkout -- doctor.py`), the run reported
  `FAILED (failures=4)`, exactly the outcomes Plan probed:
  - (a) `'OK' != 'WARN'`
  - (b) "not active in this clone"
  - (c) "set but empty"
  - (d) the worktree-divergence hint

  (e) stays green, by design.
- I also checked that (e) binds. I swapped in a text-mode version of the check:
  `"\n" in _git_raw(... "--path" ...).removesuffix("\n")`. Cell (e) failed on the `\rx`
  sub-cell and every other test passed. So (e) catches the wrong implementation the brief
  warns about.

## Self-refutation

- **(a) Genuine red?** Yes. With the fix reverted, 4 failures (above) come from assertions,
  not import or collection errors: 44 tests ran.
- **(b) Production path?** Yes. The cells call `doctor.secret_guard_status`, the production
  function. The "refused" half runs the real `template/.secret-guard/activate.sh` through
  `_activate`.
- **(c) Fixture includes the fault?** Yes. The clone's real `.git/config` holds the
  newline value, and Git itself parses and prints it. Cell (d) adds a real linked worktree
  with a real `includeIf`, and the test asserts it diverges.

## Considered and ruled out

- **Reading with `_git_raw` and removing one trailing `"\n"`.** Ruled out because a
  universal-newline read turns `\r\n` into `\n`. The swap experiment above shows cell (e)
  failing on that version.
- **Folding the check into the `.strip()` block at `:857-860`.** Ruled out because it would
  run after `_worktree_divergence` and so lose leg (d)'s precedence. Changing that block's
  `.strip()` read is listed as an out-of-scope gap.
- **Formatter / commit hooks.** The target configures no Python formatter or linter.
  `.pre-commit-config.yaml` only has the secret guard: forbid-machine-local-files and
  gitleaks. Nothing in this diff matches either. Every added line is ≤ 100 characters.
- **Template/rendered sync.** No `pdca.toml` key, workflow or rendered doc changed. The
  file lives under `template/` already.
