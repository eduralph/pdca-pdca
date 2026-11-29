# Advisory code review — #935 (seeded sandbox policy denies credential reads and env)

Scope: correctness bugs this diff adds, plus reuse / simplification. Grounded on the patched
target at `$PDCA_TARGET`. Gates all pass (C4 red without the fix, green with it; T3 suite OK).
The three round-1 findings are fixed: symlinked config entries are now resolved
(`_linked_out`, `template/src/pdca_harness/leaves.py:3182-3200`, `:3350-3357`), every path goes
through `_rule_path` (`:3151`, `:3359`), and the "projects cannot be listed" fallback has a test
(`template/tests/test_driver_slice.py`, `test_seed_denies_all_of_projects_when_it_cannot_be_listed`).

## Findings

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/leaves.py:3148`: `_RULE_UNSAFE` rewrites
  *every* character outside `[A-Za-z0-9._/-]` to `?`, not just the glob characters
  (`* ? [ ] { } \`). That turns ordinary paths into glob patterns for no reason. Checked against
  the patched code: `/home/john smith/.ssh` becomes `/home/john?smith/.ssh`, and `/srv/user@corp/.aws`
  becomes `/srv/user?corp/.aws`. Same for `+`, `~`, `:`, `,`. The patch's own comment (`:3142-3143`)
  says 2.1.322 takes a different code path for a `denyRead` entry that holds a glob character
  ("expanded" as a glob). If that expansion only matches paths that exist at sandbox start, or
  is not supported on Linux, then for such a home every *missing* location (e.g. a `~/.netrc`
  created during the run) is no longer denied. That breaks the brief's "a path that does not
  exist is still listed" rule (b) for those homes. Before this round those paths went in as
  literal paths and were fine. The offline test (`test_driver_slice.py`,
  `test_seed_writes_a_pattern_character_in_a_path_as_a_wildcard`) proves the match with Python's
  `fnmatch`, not with the vendor's matcher, and the by-hand check (h) uses a plain home, so
  nothing covers this. Suggested fix: limit the rewrite to real glob characters, e.g.
  `re.compile(r"[][*?{}\\]")`. A space or `@` then stays literal and keeps the literal-path
  handling. Also update the brief-derived `_as_written` helpers in both test files
  (`test_driver_slice.py`, `test_plan_advisory.py:36-39`). If the brief's wider character set is
  meant to stay for names read off disk, apply the narrower set at least to home and `$VAR` paths.

- `template/src/pdca_harness/leaves.py:3182-3200` with `:3339-3340` and `:3355-3357`
  (low risk, no action needed unless the human disagrees): `_linked_out` denies whatever a
  symlink inside a credential dir or the Claude config dir points at, with no check on how wide
  that target is. A dotfiles-style link whose target is a parent of the work area (for example
  `~/.claude/skills -> ~/work`, or a stray `~/.ssh/root -> /`) would put that whole tree in
  `denyRead`, and the re-run would see the target repo, or everything, as empty. This fails closed
  (the run breaks, nothing leaks), so it is not a security hole. It would show up as a confusing
  Check failure, though. A cheap guard: skip, with a stderr warning, any target that is `/`, a
  home, or an ancestor of the sandbox cwd.

- `template/src/pdca_harness/leaves.py:3591-3598` and `:3664-3674`: `_deny_credentials` runs inside
  `try/except OSError` in both seeds. Everything it calls either catches its own errors
  (`_spellings` catches `OSError`/`RuntimeError`, the `scandir` calls catch `OSError`,
  `getpwuid` catches `KeyError`) or cannot raise on POSIX. A failure therefore takes the documented
  fail-closed path rather than crashing the Check. No issue found.

- Reuse (small, optional): `_seed_plan_sandbox_settings` still builds its `Edit` spellings inline
  (`template/src/pdca_harness/leaves.py:3660-3661`, `d.absolute()` / `d.resolve()`), and the new
  `_spellings` helper (`:3163`) does the same job and also handles a symlink loop. The inline code is
  older than this patch, so this is only a suggestion. Switching would remove the duplicate code,
  and the plan seed's `Edit` rules would no longer raise on a looping `read_only` path.

Nothing else found. The deny lists match the brief's named minimum (`leaves.py:3019-3106`,
pinned separately in the tests), the grants still merge unchanged (`:3587-3589`), and nothing is
masked and no `tlsTerminate` key is written.

<!-- pdca:leaf-complete -->
