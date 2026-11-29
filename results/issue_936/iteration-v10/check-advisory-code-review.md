# Advisory code review — #936 (claude Check leaf always runs under the seeded policy)

Lenses: correctness bugs the patch adds, and reuse / simplification / efficiency.
Line numbers are on the patched target at `$PDCA_TARGET`.

Overall: no blocking correctness bug found. The allow-list (`_unconfinable_argv`) matches
the brief's shapes word by word. The refusal goes through the sites' existing
`unavailable` callbacks with `_FAIL_STARTUP` before `_invoke` runs. The pinned profile
reaches `_invoke` through the retry loop's `**kw`. Codex and gemini get the base seed path
unchanged. The gates agree: C4 passes red-then-green, and T3 runs 2991 tests OK. The
findings below are small.

## Findings

- NEEDS-HUMAN [impl] — The blocks-only seed reuses the old fallback message when its write
  fails. `template/src/pdca_harness/leaves.py:4232` prints "the seeded policy did NOT take
  effect — the leaf keeps the operator's ambient sandbox and a Docker-backed leg will defer
  to a human". On the base, an unconfined `generic` / `other` / custom-family leaf with
  nothing granted never wrote a seed, so this message never appeared for it. Now that leaf
  always gets a deny-only seed (`blocks_only`, `leaves.py:3935` and `:4191`), and when that
  write fails it gets a Docker/exemption message that may not apply to it. Suggest a short
  separate line for the `blocks_only` case, e.g. "the credential read deny did NOT take
  effect".

- The two Check sites now repeat the same block. `leaves.py:4355-4361` and
  `leaves.py:4788-4794` both do: build `unavailable`, call `_check_leaf_confinement`, call
  `_seed_sandbox_settings(..., confined=..., blocks_only=...)`, catch `_LeafNotSpawned`,
  then call `_refuse_unspawned`. A small helper, e.g. `_confine_and_seed(cfg, leaf,
  sandbox, error_log, unavailable) -> (_Confinement, bool) | None`, would keep the two
  sites from drifting apart. #934 and this slice have both edited these two functions, so
  drift is a real risk. Cleanup only.

- `_note_ignored_overrides` is passed only the leaf's own family table
  (`leaves.py:3945`, key from `:3922`). That is correct for every row in the brief. Two
  limits a reader may not expect: a no-family leaf (key `""`) never gets the note, and a
  table holding only unknown (forward-compat) keys gets none either. Neither override
  applied to that leaf on the base, so nothing is lost. No change needed. Recorded so
  nobody adds a no-family note row expecting output.

- `_resolves` treats `FileNotFoundError` as "resolves" (`leaves.py:3648-3658`). So an
  `allowRead` that passes a dangling symlink is still judged by the spellings
  `_spellings_along` builds with non-strict `Path.resolve()`, which do include the link's
  target. The harness-deny check therefore still sees where the link points. I found no
  bypass, but no test row pins the dangling-link case. Optional row, if the test budget
  allows.

- `_unconfinable_argv` refuses any S3 word that contains `=` (`leaves.py:3834-3837`),
  including an absolute path such as `/opt/a=b/claude`. This errs toward refusing, which
  is safe and matches the brief ("no `NAME=value` words at all"). Noted only so a false
  refusal like this isn't later read as a bug.

- Size: `patch.diff` is 126,416 bytes. That is under 125 KiB (128,000 bytes) but over
  125,000 bytes. The round-9 instruction says "Stay within the 125 KB backstop", so whether
  this passes depends on which unit the backstop uses. Flagged for the human. It does not
  block anything.

No other reuse or efficiency problems. The new code reuses #935's `_deny_credentials`,
`_spellings`, `_spellings_along`, `_rule_path` and `_reaches`, and does not rebuild them.
The carry-over's path walk runs once per `allowRead` entry, at seed time only, so it is
not in a hot path.

<!-- pdca:leaf-complete -->
