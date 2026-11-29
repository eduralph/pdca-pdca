# Advisory code review — issue 855 (reviewer-sandbox-denies-credential-reads)

Lenses: correctness bugs the patch introduces, plus reuse and simplification. Every
`path:line` below is on the patched target (`$PDCA_TARGET`). The iteration-1 findings
(`injectHosts`, probing user namespaces through bwrap, XDG git credentials, the macOS
mask wording, the double §6 item on a refused spawn) are all fixed in this round, and
tests cover them. What remains:

- NEEDS-HUMAN [human] — The model's own Read tool can still read the real `gh` token.
  `template/src/pdca_harness/leaves.py:3088-3090` and `:3114`: a masked `hosts.yml`
  deliberately gets no `Read(...)` deny, because the vendor merges `Read` denies into
  `denyRead`, and that would turn the mask into a deny. The mask only acts inside the
  sandbox (sandboxed commands). The Read tool runs outside the sandbox, so a reviewer
  model steered by text in the patch can `Read ~/.config/gh/hosts.yml` and see the real
  `oauth_token`. Every other credential path gets a `Read` deny for exactly this reason
  (`:3127-3129`). The brief's invariant is about the code the reviewer re-runs, so this
  may be acceptable. But it is the one credential the model-side rules leave open, and
  the posture record still says "read-denying". Decide whether to accept it and say so
  in docs 05, or to deny `hosts.yml` to the Read tool some other way (and lose the mask).

- NEEDS-HUMAN [human] — Denying `~/.gitconfig` may break every `git` command the
  reviewer runs in the sandbox. `template/src/pdca_harness/leaves.py:3012-3016` puts
  `.gitconfig` in `denyRead` (the brief requires this). git treats a global config file
  that exists but cannot be read (EACCES/EPERM) as fatal ("fatal: unable to access
  '~/.gitconfig'"); only a missing file is fine. Whether this bites depends on how the
  vendor carries out `denyRead`. Binding `/dev/null` or an empty tmpfs over the path
  reads as empty, which is fine. A Seatbelt deny (macOS) returns EPERM, which kills git.
  The reviewer's red/green contract relies on `git stash` in the sandbox-local repo
  (`leaves.py:2878-2879` sets the identity locally, so only the read itself is at
  risk). The blocking by-hand leg (4) only checks that "Bash still runs". It should also
  run `git status` and `git stash` in `$PDCA_TARGET` under the seeded policy, on Linux
  and (if supported) macOS.

- NEEDS-HUMAN [human] — Unverified: does a per-`extract` mask cover every match in the
  file? `template/src/pdca_harness/leaves.py:3027`: since multi-account support, `gh`
  writes `oauth_token:` more than once in `hosts.yml` (the top-level entry and one per
  `users:` account, and one per host for GHE). The regex matches all of them. If the
  vendor substitutes only the first capture, the other tokens reach the test in clear
  text, and the record still says "read-denying". The offline tests only assert the
  seeded JSON, so only the by-hand leg can answer this. Use a `hosts.yml` with two
  accounts or two hosts there.

- `template/src/pdca_harness/leaves.py:3185` (record written before the spawn) with
  `template/src/pdca_harness/assemble.py:505`: the record says `"spawned": true` as soon
  as the leaf is admitted. A codex or gemini leaf that then dies before doing any work
  (a transient death that uses up its retries, or the vendor refusing at start) still
  gets the "a red/green this leaf re-ran could read the operator's credentials" §6 item,
  next to its own failure placeholder. The patch fixed the same double report for a
  refused spawn but not for this case. It is minor, since the item asks the human to
  confirm something harmless, and it errs on the safe side.

- Low confidence: `template/src/pdca_harness/doctor.py:186`. The user-namespace probe
  adds `--proc /proc --unshare-pid`. If Claude Code's own bwrap call does not mount a
  fresh `/proc`, then in containers that mask `/proc` (Docker, some CI) this required row
  could fail where the real sandbox starts, and `pdca doctor` would exit non-zero for
  nothing. Worth checking against the vendor's actual bwrap argv. I did not file it as
  NEEDS-HUMAN because I could not confirm that argv from here.

- Reuse/simplification: no real duplication. `assemble._posture_records`
  (`assemble.py:482-487`) rebuilds the advisory record name by string slicing instead of
  calling `leaves.advisory_posture`. That is reasonable, because `leaves` imports
  `assemble`. `assemble.py:670-671` computes `p.stem.removeprefix('check-advisory-')`
  twice per advisory, which is cosmetic. Moving all three seed keys out of the exemption
  branch (`leaves.py:3402-3404`) and dropping the condition in `_settings_scope_argv` is
  the simplest form of the brief's "always seed".

No other correctness bugs found. The gate evidence agrees: C4 is red before the fix and
green after it, T3 suites are OK, and docs and host CI are clean.

<!-- pdca:leaf-complete -->
