# Advisory code review — issue_931 (publisher spawn drops forge/git credentials)

Lens: correctness bugs the patch adds, plus reuse / simplification / efficiency.
Advisory only: none of these blocks accept.

**Bottom line:** I found no correctness bug in the production hunks. The drop and overlay
order in `_leaf_env` is right (drop first, overlay second, and the drop still applies
when the overlay is empty or None). The git preflight asks the same environment and
working directory that `_invoke` later uses. The empty `GIT_ALLOW_PROTOCOL` does what
the comment says. Python 3.11 is the floor (`template/pyproject.toml.jinja:10`), so
`contextlib.chdir`, `str.removesuffix` and `ignore_cleanup_errors=` are all available.
The notes below are minor. None of them is worth another rebuild round on its own, so
none is tagged NEEDS-HUMAN.

## Findings

- `template/tests/test_leaf_workspace_admission.py:1462-1476` — Cell (i) forces the
  handoff failure with `self.root.chmod(0o555)`. Root ignores that mode, so in a CI
  container running as root, handoff registers its state file and the fixture check at
  `:1476` fails. The test errors instead of exercising the fix. Elsewhere this suite skips
  in that case (`tests/test_driver_slice.py:1169`, `tests/test_attempt_harvest.py:186`).
  Patching `handoff.session` to yield `{}` would be simpler and work for any user.
  `_invoke` itself would stay real, which is what the brief requires. This does not affect
  the gate host, which is not root. It only matters if the suite runs as root somewhere.
- `template/src/pdca_harness/leaves.py:5530` and `:589-596` — The drop list is a snapshot
  of `os.environ` names taken by `_publisher_drop_keys()` before `handoff.session` is
  entered. `_inherited_env` filters `os.environ` again at spawn time. Today nothing in
  between adds a forge-prefixed key to `os.environ` (`handoff.session` does not change it,
  and cell (g) asserts the driver's environment is unchanged). Still, the two reads are
  separate, and a key added later would slip through. Passing the rule itself (a predicate
  on the name) into `_inherited_env` instead of a list of names would close that gap and
  remove the separate snapshot. This is a small simplification, not a live bug.
- `template/src/pdca_harness/leaves.py:5456` / `docs/03-plan.md:533` — The Windows
  lookup says it finds `git` "as cmd and PowerShell find it". But cmd.exe searches the
  current directory before `PATH` (unless `NoDefaultCurrentDirectoryInExePath` is set),
  and the leaf's current directory is the instance root. An old `git.exe` sitting in the
  instance root would run under cmd without being checked. This is unlikely in practice,
  and the same "no native Windows run" residual (docs item 8) covers it. The wording could
  either say PowerShell only, or the cmd lookup could add `cwd` as its first directory.
- `template/src/pdca_harness/leaves.py:5343-5356` vs `docs/03-plan.md:499-508` — The brief
  requires the code lists and the docs lists to match exactly. They do match today: 12
  names and 8 prefixes. Nothing enforces it, though, so they will drift silently. A small
  test that reads the docs paragraph and compares it with `_PUBLISHER_DROP_NAMES` /
  `_PUBLISHER_DROP_PREFIXES` would catch that. Optional.
- `template/src/pdca_harness/leaves.py:5551` — `_leaf_env(merged, drop)` is built here
  for the preflight and built again inside `_invoke` (`:667`). It copies the environment
  twice per publish. That costs nothing that matters, and using the same function keeps
  the two from diverging. No change suggested. I note it only so nobody "simplifies" it
  by passing a precomputed environment that `_invoke` would then overlay a second time.

## Gates

`check-gates.json` reports `overall: pass`. C4 is red without the fix and green with it,
and T3 (the full suite) passes. T4 is deferred to publish as designed. I saw nothing in
the gate evidence that contradicts the findings above.

<!-- pdca:leaf-complete -->
