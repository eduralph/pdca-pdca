# Adversarial review — issue 909 (gate run writes only driver-captured evidence)

**Bottom line:** I could not refute the fix. The red→green holds when re-run, and every attack below on the production code failed. Two findings: a host_ci test-coverage gap the builder can close, and a residual-1 bound in docs 05 (copied from the brief) that a concrete case breaks.

## Findings

- NEEDS-HUMAN [impl] — **The new test never runs a `host_ci` row** (`template/tests/test_gate_provenance.py:205`; there is no `host_ci` anywhere in the file). The brief requires this coverage in its Cases row 1 ("…a `host_ci` row → as today; logs written after both loops") and in criterion (a) ("`gate-logs/` holds exactly this run's configured and `host_ci` rows' logs"). The code is right: the host_ci loop at `template/src/pdca_harness/gates.py:751` goes through the same watched `run`, and `watch.close()` / `_write_logs` come after it (`gates.py:765`, `:789`). But nothing in this file would go red if a later change moved the close or the log write between the two loops. I checked that a test can fail here, using a probe that mocks `worktree.for_gate` to return a tree:
  - A `cfg.host_ci_checks` row that plants `SUMMARY.md`: pre-fix, `run_gates` returns a dict and the bundle reads COMPLETE. Post-fix, it raises `GateRunRefused`, the bundle reads BUILT and its files are unchanged.
  - A host_ci row that lists `$PDCA_BUNDLE/gate-logs`: pre-fix it sees `C4-ok.log`, post-fix it sees nothing.

  Add those two cells. Severity P3.

- NEEDS-HUMAN [human] — **The residual-1 bound in docs 05 overclaims** (`docs/05-check.md:653-656`, copied from brief "Accepted residuals" (1)). It says "The launch refusal catches every state-advancing leftover at the next fresh Check." The leftover that matters most is never caught:
  - A gate row runs `printf '## 9. Check sign-off\n- Outcome: accepted\n' > "$PDCA_BUNDLE/SUMMARY.md"; printf '{"overall":"pass","rows":[]}' > "$PDCA_BUNDLE/check-gates.json"; kill -9 $PPID`.
  - The driver is the shell's parent and runs as the same user, so the row itself can cause residual 1 on demand; it is not only OOM bad luck.
  - Probe result: the child driver exited with rc −9 and `state.state(d)` reads **COMPLETE** at once.
  - `_refuse_leftovers` returns at `gates.py:968` because `check-gates.json` exists, and a COMPLETE bundle never gets another Check.

  This still reduces to accepted residual 1, so it is not build work. But the docs promise a bound that does not hold for a planted record. The wording should say that a leftover which includes `check-gates.json` is not caught. It is a Plan/human call, because the builder copied the brief's text.

## Attempted, could not refute

- **Evidence.**
  - I re-ran `tests.test_gate_provenance` at `$PDCA_TARGET`: 28 tests OK.
  - Red leg: the pre-fix `template/src` exported from `HEAD`, with only the new test added, gives 49 assertion failures and 0 errors (no import error, since `GateRunRefused` is reached through `getattr`). This matches the red leg in `gate-logs/C4-verify.log`.
  - The cells drive the production entry points (`gates.run_gates`, `gates.run_settled`, `cli.main`, `driver.run_issue`, `flow._isolate`), not a copy.
  - Neighbouring suites (`test_gate_confirm`, `test_gate_logs`, `test_check_resume`, `test_cycle_evidence`, `test_verify_base`, `test_host_ci`, `test_settled_rounds`, `test_sizer_provenance`, `test_overflow`, `test_gate_deferred`): 200 OK.
- **Edge inputs.** Each of these was refused and cleaned up, the planted entries were gone, and the bundle read BUILT:
  - `chmod 000 "$PDCA_BUNDLE"` (the brief's case; the test covers only 555). The mode was set back to 000.
  - A non-empty `chmod 500` directory planted as `check-advisory-x.md`.
  - A FIFO planted at `stack-base`.
  - `brief.md` replaced by a directory: the file was put back.
- **Swallowed stop signal.** `_Touched` cannot be caught as a row result. `_attempt`'s `except Exception` (`gates.py:1722`) wraps only the command, and `observe` runs outside it (`gates.py:1651`, `:1664`).
- **False refusal on a large bundle.** The hold caps fall back to fingerprint-only and never raise (`do_safety.py:691`), so a large `iteration-v*/` tree does not trip the "bundle changed while the driver read it" refusal at arm.
- **Ctrl-C racing a live child.** `run_with_heartbeat` kills the sessionized group before the interrupt reaches `_Watch.abort` (`progress.py:526`).
- **Launch refusal against legitimate flows.**
  - Every later-beat name is either archived by an iterate (`state.py:158-208`) or unlinked before the rebuild (`signoff-decision` at `cli.py:1640` and `flow.py:248`).
  - The `SUMMARY.malformed-*.md` quarantine name is unowned.
  - Nothing Check-owned is written between Do and `run_gates` except `dependency-adjudication.json`, which is exempt.
  - The existing tests that now write `check-review.md` (or a `signoff-decision`) after `run_gates` follow the order the driver uses (`driver.py:108-119`). No assertion was weakened.
- **Concurrent driver writes.** The stack-base writers (`flow.py:1964`, `:2144`) run before a wave's beats, not during a bundle's gate run. `pdca run` and `pdca signoff` taking no drive claim is the documented #565 gap (`drive_claim.py:46`), which the host has already declined, so I did not raise it.

<!-- pdca:leaf-complete -->
