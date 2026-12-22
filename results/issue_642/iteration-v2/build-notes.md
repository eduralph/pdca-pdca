# Build notes — issue 642, second attempt

Target: `eduralph/pdca-harness @ main`, `3047b92`. A plain `path:line` is on that commit.
"New" marks a line in the patched file.

## What changed

§6 and the tick reader now share one reading of the deferred ledger: `assemble.section6`
(new `assemble.py:752`). It replaces `_deferred_needs_human` (`assemble.py:671-700`). It returns
the rows §6 shows, each with the ledger entries its checkbox stands for. `assemble_summary`
renders those rows, and `autoiterate.retire_cleared` maps the human's ticks back onto the same rows.

- **(a), (b) Gate rows.** A deferred `FLAKY`, `FAILED (gating)` or `unverifiable` row is left out
  of §6 while this round's matrix has a row with exactly that `check` and every such row is a clean
  pass. The ledger file is not touched, so the row returns if the gate is not clean later.
- **(c) Declared dependencies.** The marker's words now need a separator and something after it
  other than a bare `none`.
- **(d) One question, one row.** Deferred findings of one 5/5/1 label, eight words or more, are one
  row, together with this round's own deferrable rows of that label.
- **(e) Ticks.** A tick on a grouped row retires every entry in it. An open one retires none.
- **(f) No ledger.** §6 is byte-identical to today's.

An example with a passing gate, a ledger of one `FLAKY` row, two T5 wordings and one C1 finding,
and a third T5 wording this round. Today §6 has six rows; now it has three:

```
- [ ] T5 Judgment — there is no remote here, so look the issue up yourself (raised 3×; also: "T5 Judgment — confirm the merged and closed prior art by hand"; "T5 Judgment — no reviewer can search the tracker from this clone")
- [ ] Validation — fitness-to-purpose — fitness is the human's call
- [ ] C1 Spec — the brief never says which config file wins at runtime
```

## The first attempt's findings

1. **A tick cleared something its checkbox did not show, or missed something it did.**
   - A deferred finding worded exactly like this round's IMPL or Validation row now keeps its own
     row. Before, this round's row stood in for it whatever its kind. Now only a deferrable row can,
     and the driver passes the items instead of their texts (`driver.py:375`) so the kind is known.
   - A tick on a grouped row now also clears the plan-advisory findings in it. The driver hands them
     to `carry_plan_advisory_ticks` (`driver.py:140-141`, `assemble.py:526-559`), so they do not
     reopen after an iterate-do.
2. **The docs sentence whose meaning flipped.** The paragraph at `docs/07-crosscutting.md:505-517`
   is unchanged. The new rules are two paragraphs of their own, one before it and one after it.
3. **Missing tests.** IMPL, Validation (STANDING) and no-verdict rows each have a "same label" case
   and a "same words" case. An edited tick that could be either a grouped row or an IMPL row is
   tested with each of them listed first, plus a control. Loosening any of these filters fails a test.

## For you to confirm at sign-off

The brief's three rulings, all implemented as written: a later clean pass settles a gate row,
rows are grouped by label, and one tick on a grouped row is consent for every wording it shows.

The brief leaves three details open. I chose the reading that never clears too much:

- **Two rows can read the same.** This happens when this round's IMPL or Validation row has exactly
  the words of a deferred finding. One tick does not say which of the two it is on, so the deferred
  one is cleared only when both are ticked.
- **An edited tick must keep `raised N×`.** Without the count, the line is read as one finding, not
  as the group. Otherwise, in a SUMMARY from an older harness (one row per entry), a tick with a note
  on one wording would retire every wording of that label.
- **A no-verdict sentence with an old copy in the ledger is shown once**, as this round's row. An
  example is a gate that still cannot run, with a ledger from before #409. Two rows would ask the same
  thing twice. A tick there leaves the copy in the ledger, as the brief's no-verdict case requires.

## Changes by file

| On the target | Change |
|---|---|
| `assemble.py:18`, `:20` | Import `signoff` and `_gates_record`. |
| `assemble.py:431-435` | Comment (Supersedes 1): a flaky row is asked again only until that gate passes cleanly. |
| `assemble.py:526-542` | `carry_plan_advisory_ticks` takes the findings of the ticked grouped rows. |
| `assemble.py:599-602` | §6 is rendered from `section6(...).rows`. |
| `assemble.py:671-700` | `_deferred_needs_human` becomes `section6` and its helpers. The comment at `:674-676` (Supersedes 2) is rewritten in its docstring. |
| `assemble.py:750`, `:798`, `:819` | The three gate-row writers use the constants the reader recognises them by. Their text is unchanged. |
| `assemble.py:1070-1091` | The marker rule (`_DECLARED_DEP_RE`). `dependency_halt.py:76-96` reads the same parser and needs no change. |
| `autoiterate.py:19`, `:70`, `:78` | Docstring, import, comment. |
| `autoiterate.py:351-431` | `retire_cleared` reads ticks through `_read_ticks`. New `grouped_ticks` tells the driver what a ticked grouped row shows. |
| `driver.py:140-141`, `:358-381`, `:384-398` | Pass items instead of texts; hand the grouped findings to the plan-advisory record. |
| `docs/07-crosscutting.md`, after `:503` and after `:517` | The two new paragraphs. |
| `template/tests/test_autoiterate.py:2433` | A comment named the removed function. |

## Does the test bind?

- **(a) Genuine red? Yes.** The C4 gate reverted the production changes and re-ran the file: 19 of 26
  tests fail, with 60 failing assertions and no errors. The 7 that stay green guard what must not
  change: (f), the unreadable ledger, the declarations that still count, a gate that is not clean, a
  finding that only mentions a gate, a single wording, and findings without a plain label.
- **(b) Production path? Yes.** The tests call `assemble.assemble_summary`, `signoff.record` with
  `driver.advance`, `flow.accept_blockers`, `flow._maybe_auto_iterate`,
  `assemble._declared_external_deps` and `dependency_halt.declared_dependencies`. Nothing is mocked.
  They use only functions that exist on the target, so the red run fails on behaviour, not on imports.
- **(c) Fixture includes the fault? Yes.** The ledgers hold the reported shapes: a red gate's row
  beside that gate's pass, two or three wordings of one T5 question, and same-worded IMPL, Validation
  and no-verdict rows. A grouped row includes a plan-advisory finding. The wrapped sentence is the
  shape from wyrd issue_776. In one test the harness writes the ledger itself.

As a further check I planted 56 one-line faults in the patched code, one at a time. The new file
fails on 55. The other, a cleared plan finding coming back, fails an existing #603 test.

I also ran 60,000 random bundles against a separate model of the brief's rules. The first runs
disagreed three times. Two came from inputs the harness cannot produce. The third is the
20-character rule under Limits. After correcting the model for those, there was no disagreement.

## Existing tests

No test was restated. `test_autoiterate.py`, `test_external_dependency_section6.py`,
`test_builder_dependency_halt.py` and `test_evidence_provenance.py` pass as they were. The only edit
is the comment at `test_autoiterate.py:2433`.

## Ruled out

- **Telling two same-worded rows apart by position.** The two §6 readers return texts, so 11 call
  sites in 5 modules would change: `assemble.py:542-543`, `autoiterate.py:412-413`,
  `cli.py:572, 829, 1116`, `flow.py:296, 394, 396`, `queue.py:43`. One row the human deletes would
  also shift every position after it.
- **Adding "deferred earlier" to such a row.** That is one line of code. But the brief wants the entry
  shown as it was written, and ticks, the plan record and Act all match on that text.
- **Changing what `retire_cleared` accepts or returns.** 13 tests of the class at
  `test_autoiterate.py:1129` call it through one helper, which passes plain texts and compares the
  result with the ledger. So plain texts still work, and the grouped findings come from a separate
  function. The price: an iterate reads the ledger twice, with the same function, before anything is
  written.
- **Reading an edited tick as the whole group even without its count.** It saves six lines and retires
  findings the human did not tick (see the second detail above).
- **Treating any text that contains ` unverifiable — ` as a gate row.** A reviewer can write that in a
  T5 finding, which would then never be grouped. A gate row is recognised by this round's matrix.

## Limits

- **A gate that is no longer in the matrix** and whose name itself starts with a 5/5/1 label and
  ` — ` looks like a reviewer's finding. Its row joins the group, shown in full.
- **A short wording kept open with a note.** `_same_finding` never matches an edited line with fewer
  than 20 characters after the label. If you tick a group and keep such a wording open on its own line
  with a note, it is retired. Kept word for word, it stays. This is today's rule, unchanged.
- **A crash between the two records.** If the process dies after the ledger is written and before the
  plan-advisory record is, that plan finding comes back open. It is asked again, never lost.
- **An edited tick on a plan finding's own row still clears nothing** (#603). On a grouped row it does
  clear it, because the brief applies today's edit rules to the row as a whole.
- **`template/pdca.toml.jinja:68-71`** still says you clear each deferred finding before accepting. I
  left it, because the brief limits the docs change to `docs/07-crosscutting.md`.

## Checks

| Check | Result |
|---|---|
| C4, `run-verify.sh` | Pass: red without the fix, green with it. |
| Production path, docs lint, link audit, host-CI parity | Pass. |
| Full suite, `run-suite.sh` | **Not green in my sandbox:** 5 failures. The unpatched tree has the same 5, with the same causes. |
| Commit hooks | The target has no formatter hook. `gitleaks` finds nothing in the six files or the patch, and no machine-local file is included. |

The five suite failures come from the sandbox. Three tests cannot copy its placeholder `.mcp.json`,
one needs a Unix socket it blocks, and one finds an installed `bwrap` copy that is not trusted. The
driver suite went from 4183 tests to 4209, and the 26 new ones pass. Check's own run decides this gate.

I ran the hook's `gitleaks` command directly, with the installed 8.21.2. The hook pins 8.30.1. I did
not run `pre-commit` itself, because it installs that version first.

## What I read and left behind

- Besides the brief I read `iteration-v1/patch.diff`, so as not to repeat the rejected approach. I did
  not open the other files of that attempt or `deferred-findings.json`. The 11 findings held there for
  you are not addressed here.
- Untracked working files are still in the worktree, outside the patch: `.base/` (a copy of the
  unpatched package), `.fuzz_section6.py`, `.fuzz_debug.py`, `.fuzz_mutate.py`, `.mutate.py`,
  `.mutate_some.py`, `.edit_assemble.py`, `.before.sha`, `.gitleaks.err`, `.verify.index`,
  `.c4.log`, `.c4red.log`, `.suite.log` and `.suite.log.causes`.
- Two files are outside the harness's two roots: `/tmp/claude-1000/baseline-suite.log`, the suite run
  on the unpatched tree, and `baseline-suite.log.causes` beside it, its list of failures.
