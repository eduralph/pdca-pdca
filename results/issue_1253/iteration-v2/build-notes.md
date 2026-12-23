# Build notes — #1253, iteration 2

Base: `f6eb946`. Line numbers marked *base* are on that commit; all others are on the patched
tree. I read `iteration-v1/` (patch, notes, test, reviews) because the brief's carry-forward
block points there.

## The change

§6 no longer lists a deferred gate row while that gate passes cleanly. The entry stays in
`deferred-findings.json`, and no tick at an iterate can remove an entry that §6 left out.

**The one shared place** the brief asks me to name is `assemble.hidden_deferrals`
(`template/src/pdca_harness/assemble.py:715-750`, with the three row forms at `:708-712`).
It has two callers and no copy:

- assembly: `_deferred_needs_human`, `assemble.py:698` and `:702`
- the iterate: `autoiterate.retire_cleared`, `autoiterate.py:430-431`

The production change adds 25 lines of code. The rest of its diff is comments and docstrings.

## The two findings that sent iteration 1 back

1. **A clean `C4 Verify` hid the row of `C4 verify`.** Iteration 1 compared names with case and
   spacing folded (`autoiterate._norm`). The rule now compares the recorded `check` exactly
   (`assemble.py:746-747`).
2. **Assembly crashed on a gate row without a `result`.** `_gate_lines` read `r['result']`
   directly (base `assemble.py:730`), so no SUMMARY was written at all. It now writes
   "no result recorded" (`assemble.py:780-783`) and the deferred row is listed. The old test only
   called the helper for this case; the new one goes through `assemble_summary`.

I ran the new test against iteration 1's production code. It fails there on both points: 36
failures on gates named alike but for case or spacing, and 8 `KeyError: 'result'`. Four more
failures come from the unreadable-record check described under "Decisions".

## The three questions

- **(a) Genuine red? Yes.** With the production change reverted, 7 of the 11 tests fail
  (44 assertion failures and 8 `KeyError`s). No import or missing-symbol errors: every failure is
  an outcome. The other 4 tests pass on both trees on purpose. They guard what must not change:
  §6 without a gate row in the ledger (d), a tick on a listed entry, the unreadable record at an
  iterate, and gates that are only named alike.
- **(b) Production path? Yes.** §6 comes from `assemble.assemble_summary` and every iterate from
  `driver.advance`. The ledger's gate rows are the ones assembly itself writes. One test calls
  `autoiterate.retire_cleared` directly.
- **(c) Does the fixture include the fault? Yes.** `RealRounds` runs real gate commands through
  `driver.run_issue`. One gate really fails once and passes its re-run, another really fails, and
  a real auto-iterate round writes the ledger. Only the model steps (builder, reviewer) are stubs.

## Changes by line

| Base | Patched | What |
|---|---|---|
| `assemble.py:435` | `:435-436` | Comment on the `FLAKY` row (Supersedes 1) |
| `assemble.py:601` | `:602-603` | Comment at the call in `assemble_summary` |
| `assemble.py`: after `:680`, after `:693`, `:697` | `:683`, `:698`, `:702` | `_deferred_needs_human` leaves hidden entries out |
| `assemble.py`: after `:702` | `:708-750` | `_GATE_ROW_FORMS` and `hidden_deferrals` |
| `assemble.py:730` | `:780-783` | `_gate_lines` copes with a row that has no `result` |
| `assemble.py:784` | `:837-839` | `_flaky_items` docstring (Supersedes 2) |
| `autoiterate.py:19` | `:19-22` | Module docstring (Supersedes 3) |
| `autoiterate.py:70` | `:73` | Import |
| `autoiterate.py:78` | `:81-82` | Comment on `DEFERRED_FILE`, which had become too strong too |
| `autoiterate.py`: after `:379`, `:403` | `:384-392`, `:416` | `retire_cleared` docstring and comment |
| `autoiterate.py:415` | `:428-431` | Hidden entries are protected from the start |
| `driver.py:370` | `:370-371` | Docstring only; the call site needed no code change |
| `docs/05-check.md:586` | `:586-589` | Statement that became too strong |
| `docs/07-crosscutting.md:484`, after `:518`, `:537` | `:484-485`, `:520-530`, `:549-550` | Pointer, new paragraph, statement that became too strong |
| `docs/design/architecture/08-crosscutting-concepts.md:85` | `:85-87` | One sentence in §8.4 |

"The ledger is only emptied by you" is unchanged (`docs/07-crosscutting.md:506`).

## Decisions

- **`retire_cleared` asks the rule itself.** Iteration 1 had the driver pass in a `hidden=()`
  argument. A caller that forgets that argument protects nothing, and nobody notices.
- **A hidden entry stays in the list a tick is matched against.** So an edited tick that could mean
  either a hidden or a listed entry retires neither. That is how this round's own rows are already
  treated (base `autoiterate.py:403-431`).
- **An unreadable gate record raises.** At an iterate, `collect_needs_human` fails on it first and
  `driver._retire_cleared_deferrals` catches that, as today. `retire_cleared` now refuses by itself
  too, before it writes anything.
- **The three row forms are written out again, not shared with the functions that write the rows.**
  Sharing would be small (three f-strings) but wrong: a ledger on disk keeps its old wording, so
  changing a shared constant would silently stop old entries from matching. The test takes its
  entries from assembly, so rewording a row turns it red.

## Ruled out

- **Storing the gate's name next to each ledger entry.** This would remove the text matching, which
  makes it the better long-term fix. The brief puts the ledger's format and row ids out of scope
  (#712), and plain-text ledgers already on disk would need the text rule anyway.
- **Removing the entry when its gate passes.** Out of scope, and it breaks "nothing a human has not
  cleared leaves the ledger".
- **Catching an unreadable record during assembly, as iteration 1 did.** `assemble_summary` reads
  the same file first (`assemble.py:578`) and has already failed by then, so that `except` could
  never run.
- **Telling apart two ledger entries that differ only in case when one is ticked.** It would take
  about 10 lines in `retire_cleared`, for a ledger the harness never writes: `defer` has removed
  such duplicates since the ledger was introduced (`1bc12a5`). In a hand-edited ledger the tick
  retires neither, as today.

## Limits

I ran each of these to confirm it.

1. **The older deduplication still ignores case and spacing.** The new hiding rule tells
   `C4 verify` and `C4 Verify` apart, but `defer` and `_deferred_needs_human` still treat texts that
   differ only that way as one finding. So two such gates with the same row text share one ledger
   entry. And if a gate is renamed only in case and is red again with the same text, §6 shows one
   row for both, which blocks accept, and a tick clears both. The base does the same. `defer` is out
   of scope (#712).
2. **A removed gate whose name contains another gate's name and a form word**, such as
   `C4 verify FLAKY — retry`, has its entry hidden while `C4 verify` is clean. Criterion (a) asks for
   this. While both gates exist, both must be clean.
3. **Gates re-run by hand after assembly, then accept:** a hidden row does not come back. This is
   the case the brief accepts.

## Statements I left alone — your call

These also say that every deferred finding returns to §6, or that you always see a red run. They
are outside the brief's list, so I did not touch them. Suggested wording for a follow-up:

- `template/pdca.toml.jinja:70-71`, "put back into §6 at handover, where you must clear each one
  before accepting" → add "(a gate row whose gate passes cleanly by then stays in the file and is
  not listed)".
- `template/pdca.toml.jinja:1178-1179`, "so C6 still makes you look at the red sample" → add "in
  that round".
- `README.md:183-186`, "held for you and put back into §6 at handover" → add "unless it is a gate
  row whose gate passes cleanly by then".
- `template/src/pdca_harness/flow.py:751-753`, "all but a review or gate that gave no verdict" → add
  "and a gate's own row whose gate passes cleanly by then".

## Checks

| Check | Result |
|---|---|
| `run-verify.sh` (C4) | PASS: 11 tests green with the fix; 44 failures and 8 errors without it |
| Breaking the fix in 19 ways, one at a time | The test goes red for all 19. Two survived at first, so I added the missing cases. A 20th break, which matters only for the hand-edited ledger under "Ruled out", is not covered |
| 16 related test modules | 684 tests, OK, 1 skipped. `test_autoiterate` (148) and `test_signoff_verbatim` (9) are green |
| `run-suite.sh`, driver suite | 4209 tests: 2 failed, 19 skipped (see below) |
| `run-suite.sh`, template-repo suite | 57 tests: 3 errors (see below) |
| `run-docs-check.sh`, `run-host-ci.sh` | Clean, including the new anchor link |
| `run-prod-path.py` (C5) | The new test imports the production package |
| gitleaks on each touched file | No leaks. The target configures no Python formatter |

**The five suite problems come from my sandbox, not from the patch.**

- `test_publisher_gh_finds_no_login_in_the_os_keyring_either` needs a Unix socket, which the sandbox
  refuses. `test_real_installed_copy_nests` does not trust the installed `bwrap` as seen from inside
  the sandbox. Both fail the same way with my change reverted.
- `test_render_then_slice`, `test_namespaced_cli_name_reaches_every_rendered_command` and
  `UpdateCompat` copy the whole worktree and stop at an unreadable `.mcp.json` that the sandbox puts
  there. **So I have not seen the render and update tests run with this patch.** The T3 gate at
  Check ran them last round (62 tests, OK) and should do so again; please look at that row.

I ran gitleaks directly, not through the installed commit hook. I found no external dependency that
the brief does not list.
