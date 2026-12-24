# Build notes: #1253, third build round

## What the patch does

§6 no longer lists a deferred gate row while the gate it names passes cleanly. While a row is
left out, no tick can remove it from the ledger. The row stays in `deferred-findings.json`, and
§6 lists it again in any round where its gate is not clean, was renamed or was removed.

"Clean" means: `check-gates.json` has at least one row with exactly that `check`, and every such
row is a `pass` that is not `flaky`.

**The one place that decides this is `assemble.hidden_deferrals`**
(`template/src/pdca_harness/assemble.py:715-752`). It has two callers and no second copy:

- assembly: `assemble._deferred_needs_human` (`assemble.py:698` and `:702`)
- the iterate: `autoiterate.retire_cleared` (`template/src/pdca_harness/autoiterate.py:428-431`)

Line numbers are for the patched file unless they say "base". The base is `f6eb946`: `main` @
`463654a` with #1252 folded in. Every base line below is the same on `main` itself, and the patch
applies to `main` too.

## What changed since attempt 2

Attempt 2 compared an entry only with the gates still on record. Once `C4 verify FLAKY — retry`
was removed, its row could only be read as one of `C4 verify`'s, so a pass of `C4 verify` hid it.

The rule now asks which names the text could hold at all. Whatever stands before ` FLAKY — `,
` FAILED (gating) — ` or ` unverifiable — ` is a possible name, on record or not, and the entry is
hidden only when all of them are on record and clean. The name the entry was written for is always
one of them, so a gate with another name can never hide the row by passing.

| Finding | Closed at | Test cases that go red without it |
|---|---|---|
| Round 1: a clean `C4 Verify` hid the row of `C4 verify` | `assemble.py:743-750`, names compared exactly | "named alike but for case, and gone"; "the gate renamed in case only" |
| Round 1: assembly raised `KeyError` on a gate row without `result` | `assemble.py:782-785` | "a row without a result", now through `assemble_summary` |
| Round 2: a pass of `C4 verify` hid the row of the removed `C4 verify FLAKY — retry` | `assemble.py:749-750` | "could be either gate's, the one that wrote it is gone"; `RealRounds`, with real gate commands |

I started from attempt 2's patch, because the brief's carry-forward points to `iteration-v1/` and
`iteration-v2/`, and then changed the rule, its docs and the test cases.

## Does the test prove it?

- **(a) Genuine red? Yes.** C4 reverts the production change and re-runs the new test: 46 failed
  assertions and 8 `KeyError: 'result'`, no import errors, in 6 of the 9 tests. The other 3 pass
  on both trees on purpose, because they guard what must not change: §6 without a gate row in the
  ledger, a tick on a listed entry, and an unreadable record at an iterate. Attempt 2's rule alone,
  put back into the final code, fails 13 cases.
- **(b) Production path? Yes.** §6 comes from `assemble.assemble_summary` and iterates from
  `driver.advance`. `RealRounds` runs real gate commands through `driver.run_issue`, and a real
  auto-iterate round writes the ledger. The deferred gate rows in the other tests are the ones
  assembly itself writes, plus one hand-written advisory bullet that reads like one. Nothing is
  mocked. The reviewer and builder leaves run in the harness's own `stub` mode; they play no part
  in the rule.
- **(c) Fixture includes the fault? Yes.** `RealRounds` has gates that really go red once and then
  green, and really removes `C4 verify FLAKY — retry`, as the round 2 finding did. The case tables
  include the failed, flaky, renamed and removed gate, two gates sharing a name, and the row
  without a `result`.

I also broke a scratch copy of the final code in 27 ways, one at a time. 26 turn the new test red.
The last ("a missing gate record raises") turns `test_autoiterate` red. None survives both.

## Every change

| Base line | Patched line | Change |
|---|---|---|
| `template/src/pdca_harness/assemble.py:435` | `:435-436` | comment on flaky rows (Supersedes 1) |
| `assemble.py:601` | `:602-603` | comment at the call in `assemble_summary` |
| after `assemble.py:680`, after `:693`, `:697` | `:683-684`, `:698`, `:702` | `_deferred_needs_human` leaves hidden entries out |
| after `assemble.py:702` | `:708-754` | new: `_GATE_ROW_FORMS` (`:712`) and `hidden_deferrals` (`:715-752`) |
| `assemble.py:730` | `:782-785` | `_gate_lines` says "no result recorded" and no longer raises |
| `assemble.py:784` | `:839-841` | `_flaky_items` docstring (Supersedes 2) |
| `template/src/pdca_harness/autoiterate.py:19` | `:19-22` | module docstring (Supersedes 3) |
| `autoiterate.py:70` | `:73` | import of `hidden_deferrals` |
| `autoiterate.py:78` | `:81-82` | comment on `DEFERRED_FILE` |
| after `autoiterate.py:379`, `:403` | `:384-392`, `:416` | `retire_cleared` docstring and comment |
| `autoiterate.py:415` | `:428-431` | hidden entries are protected from the start |
| `template/src/pdca_harness/driver.py:370` | `:370-371` | docstring only |
| `docs/05-check.md:586` | `:586-589` | statement that became too strong |
| `docs/07-crosscutting.md:484` | `:484-485` | names the exception |
| after `docs/07-crosscutting.md:518` | `:520-532` | new paragraph on when a row is left out |
| `docs/07-crosscutting.md:537` | `:551-552` | statement that became too strong |
| `docs/design/architecture/08-crosscutting-concepts.md:85` | `:85-87` | the §8.4 sentence |
| new | `template/tests/test_deferred_gate_rows.py` | 9 tests |

"The ledger is only emptied by you" is kept as it was (`docs/07-crosscutting.md:506`).

## Decisions

- **`retire_cleared` asks the rule itself.** Its signature is unchanged and no caller can forget to
  pass the hidden entries. On a directory with no gate record nothing is hidden, so the existing
  direct calls in `test_autoiterate.py` behave as before.
- **A hidden entry still counts as a possible match for a tick**, the way a `fresh` row does (the
  peer the brief names, base `autoiterate.py:403-431`). An edited tick that could mean the hidden
  entry finds it there and retires nothing else.
- **Only a missing gate record means "nothing is hidden".** An unreadable one, or one without
  `rows`, raises before anything is written. At an iterate `collect_needs_human` still fails on it
  first, as today (`driver.py:376-383`).
- **The three row forms are written out again, not shared with the code that writes the rows.** A
  ledger on disk keeps the wording it was written in, so a reworded row has to add a form, not
  replace one. The tests build their entries through assembly, so a rewording fails them.

## Ruled out

- **Attempt 2's rule.** One line different, and wrong (13 failing cases).
- **Looking up in the archived `iteration-v*/check-gates.json` which gate wrote an entry.** I
  prototyped it: 18 more lines of production code, plus new cases to handle and test (archive
  missing, unreadable, or holding reworded rows). It would only help rows whose name or evidence
  holds one of the three forms. There are none in the 8,427 gate rows (713 records) under this
  instance's `results/`. Without an archive it needs the present rule anyway.
- **Storing the gate's name in the ledger.** That is a format change, which the brief leaves to #712.
- **Removing an entry once its gate passes.** Out of scope, and it breaks the invariant that nothing
  uncleared leaves the ledger.

## Known limits

1. **A row whose evidence holds one of the three forms stays listed**, for example
   `C4 verify FAILED (gating) — 2 cases unverifiable — no network`. The text alone cannot be told
   from the row of a removed gate, so it fails closed: one tick, as today.
2. **Two gates whose names differ only in case or spacing can share one ledger entry.** `defer`
   ignores both when it compares texts (`_norm`, `autoiterate.py:126-128`), so if both fail with the
   same evidence it keeps only the first gate's row. If the second gate is then removed and the
   first passes, §6 lists neither red; before this patch it still listed the shared entry. I ran
   this case and it happens. The cause is in `defer`, which the brief puts out of scope. Keeping
   both entries would also need a change in `retire_cleared`, where a tick equal to two entries
   retires neither.
3. **Two gates with exactly the same name are judged by the rows on record now.** If the red one is
   removed and the other passes, the entry is hidden. That is criterion (a) as written.
4. **A gate re-run by hand after assembly does not bring its row back before an accept.** The brief
   accepts this.

## For you to decide

Four more statements are now slightly too strong. They are not in the brief's list, so I left them
alone. A changed comment in `pdca.toml.jinja` also reaches every instance at its next update, where
it can conflict with local edits. Suggested wording:

- `README.md:183-186`, after "put back into §6 at handover": "(except a gate's own row whose gate
  passes cleanly by then)"
- `template/pdca.toml.jinja:70-71`, after "put back into §6 at handover": the same words
- `template/pdca.toml.jinja:1178-1179`, after "so C6 still makes you look at the red sample": "before
  accepting that round"
- `template/src/pdca_harness/flow.py:751-753`, after "(``autoiterate.defer``)": ", and a gate's own
  row whose gate passes cleanly by then (``assemble.hidden_deferrals``)"

Limit 2 may deserve an issue of its own.

## Checks on the final patch

| Check | Result |
|---|---|
| C4 (`run-verify.sh`) | PASS: red without the fix, green with it |
| `test_autoiterate`, `test_signoff_verbatim` (must stay green) | OK, 148 and 9 tests |
| Docs gate (`run-docs-check.sh`) and host-CI parity (`run-host-ci.sh`) | both clean |
| `run-prod-path.py` | the new test imports the production package |
| The commit hook's two rules (forbidden file names, gitleaks) on the seven touched files | clean |
| Root suite, clean clone | 62 tests, 1 failure, also on the base |
| Driver suite, clean clone | 4,207 tests, 1 failure and 1 error, both also on the base; 19 skipped |

I ran the full suites in a clean clone, because the root suite copies the tree and cannot copy a
placeholder file my sandbox puts into the worktree.

The root suite's one failure is `test_render_then_slice`, which runs the driver suite again inside
a rendered instance. Three tests fail there, on the base as well, and each is caused by my sandbox:

- `test_publisher_gh_finds_no_login_in_the_os_keyring_either`: opening a Unix socket is refused.
- `test_real_installed_copy_nests`: the installed `bwrap` is not trusted from inside the sandbox.
- `test_no_pdca_toml_is_clean_error_not_traceback`: `/tmp` is not writable, so the test's temporary
  directory lands inside the instance and finds its `pdca.toml`. This one passes in the plain
  driver suite.

So a fully green run of both suites is something I could not produce here. The T3 gate at Check
runs them outside this sandbox.

The target sets up no Python formatter. The patch has no whitespace errors and no new line over 100
characters. It needs nothing beyond the brief's "External dependencies: none".

My scratch files are in the worktree's git-ignored `.cache/`, with a few small temporary directories
under `$TMPDIR`. None of it is in the patch, and I deleted nothing.
