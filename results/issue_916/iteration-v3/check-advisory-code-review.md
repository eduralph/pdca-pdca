# Advisory code review — reviewer-sandbox-seed-denies-credential-reads (#916), round 3

Lenses: correctness bugs the patch introduces, and reuse / simplification / efficiency.
All cited lines are on the patched tree at `$PDCA_TARGET`. Gates: C4 red→green PASS, T2/T3 PASS.

I found no correctness bug that needs human sign-off. The three round-2 items are fixed:
`_sandbox_start_account` returns `None` on any Bash result (`bash.ran or bash.errors`); the
helper-error regex only matches the first line of a result; the confinement decision now goes
through `_reads_seeded_settings` (it checks the family name or stream format, not the flag), and
an emptied flag refuses the spawn. The container-auth locations are added. Each of these has a
test. Small notes, none blocking:

- `template/src/pdca_harness/leaves.py:4417-4451` (`_sandbox_start_account`) — reuse is good:
  the plan site's private `sandbox_account` closure is gone, and all three harvest sites now call
  one function, as the `_LeafHarvest` comment (`leaves.py:899-902`; plan site `:4500`) asks. No copy remains.
- `template/src/pdca_harness/leaves.py:3525-3528` (`_refuse_unseeded` reason) — wording nit. The
  reason always says "(…/.claude/settings.json: <exc>)" and "it would have re-run the patch's
  tests". When the cause is an emptied `settings_scope_argv` (the `RuntimeError` at
  `leaves.py:3382-3385`, raised before anything is written) or no home directory, the seed path
  is not what went wrong. For an advisory on a bundle with no patch, "re-run the patch's tests"
  is also not quite true. The `exc` text does name the real cause, so an operator can still act
  on it. Optional: name the path only for an `OSError`.
- `template/src/pdca_harness/leaves.py:4331` (`_SANDBOX_HELPER_ERROR_RE`, `\A(?:Exit code -?\d+\n)?`)
  — the tighter anchor is right for round 2's finding. It does tie `sandbox-empty` to the exact
  pinned header bytes (`tests/fixtures/README.md:301-305`). If a later CLI version changes that
  header (for example by adding a blank line or `\r\n`), the exit-0 sandbox failure goes back
  to the generic `human-empty` class with no warning. That fails toward the old behaviour, not
  open, so it is only a note. The by-hand item (h) would catch it.
- `template/src/pdca_harness/leaves.py:3604` and `:4020` — the probe (`_BashSandboxProbe`)
  is created once per site and shared by every retry attempt of `_LeafHarvest`. A Bash call from
  an earlier attempt that died of a transient error therefore stops a later attempt's CLI refusal
  from being filed as `sandbox-empty`. The plan site already worked this way before the patch,
  and the sandbox does not usually break between attempts, so this is very unlikely. No action
  needed.
- `template/tests/test_driver_slice.py` (new constants `_HOME_CREDENTIALS`, `_SCRUBBED_VARS`,
  diff lines +1055-1070) — these repeat the production lists on purpose, as an independent copy
  of the brief's named minimum for the tests to check against. That is the right choice, not
  duplication to remove. The tests isolate `$HOME`, the password-database home and every location
  variable (`mock.patch.dict(..., clear=True)` plus a patched `pwd.getpwuid`), so they do not
  read the runner's real credentials.

No efficiency concerns: `_credential_locations` runs once per leaf spawn and only builds strings
(plus one `resolve()` per path).

Overall: clean on both lenses apart from the wording nit above. Nothing here needs a human
decision.

<!-- pdca:leaf-complete -->
