# Build notes — issue 837 / split-children-carry-parent-prerequisites

Target: `eduralph/pdca-harness @ main`, base `565b373` (the worktree `$PDCA_WORKTREE` =
`pdca-harness-0.59.pdca-wt-l0`, detached at `origin/main`). Every `path:line` below is in
the PATCHED file on that base. Patch: +957 / −93 over 7 files (split.py +519/−80 counting
moved lines, test_split.py +469, docs/template/role/config +60/−13).

## What changed, item by item (success criterion)

**(1) The parent's prerequisites.** `_parent_prereqs`
(`template/src/pdca_harness/split.py:542-575`) reads `Depends on` / `Conflicts with` /
`Depends on (merged)` / `Stacks on` with the scheduler's own readers — `_reader`
(`split.py:92-100`) maps each field to `brief.depends_on` / `conflicts_with` /
`depends_on_merged` / `stacks_on` — from the parent's `brief.md`, or, for a briefless
parent, from the archive `_parent_plan` names (`plan[0]`). Ids are de-duplicated in parent
order. Each id goes through `_outside_id_problem` (`split.py:468-495`): sibling-like token
(`child-<digits>`, any case), no digit, `_id_problem` (validate's two `--ids` checks,
moved into one helper at `split.py:438-465`), or the parent's own id → `SplitError` naming
the parent, the field and the token (`split.py:567-573`). A read failure
(OSError / non-UTF-8) becomes a `SplitError` too (`split.py:560-566`) instead of a
traceback through `cli._split`, which only catches OSError and SplitError around
`preflight`. The "one being assigned" half lives in `_validate_ordering`
(`split.py:589-596`) and runs only when `validate` passes `assigned=ids`
(`split.py:796`) — so `preflight` never invents ids.
Read ONCE per accept: `accept` settles `plan` and `prereqs` before `validate`
(`split.py:1224-1226`) and passes the same dict to `validate`, `materialise`
(`split.py:1261`) and `_carry_notes` (`split.py:1358`). `_parent_plan` moved up from
its old place (old `split.py:937`) for that; `new_brief` is still built in the pre-write
phase from the same `plan` (`split.py:1250-1255`).

**(2) A child's entries.** `_entries` (`split.py:498-539`), called for every child and
both fields from `_validate_ordering` (`split.py:597-599`): the validated line's value is
split on commas and each raw entry classified — starts with `child-<digits>` (any case,
`_SIBLING_LIKE_RE`, `split.py:77`) → must equal a declared label exactly, else "… is not
a child of this proposal"; `none` alone → opt-out; `none` beside anything → refused;
an empty entry → refused; anything else → `_outside_id_problem` with the parent id and
(accept only) the assigned ids. A `#932` / `issue_932` is refused with the bare form named
(`split.py:479-481`). `validate`'s `--ids` path keeps both messages byte-for-byte
(`split.py:787-791`); `--ids AA` still passes (no digit rule there).

**(3)+(4) Compute, write ONE line, read back.** `_write_child_brief`
(`split.py:950-1032`), called by `materialise` for every child (`split.py:1061`):
- writes the body AS THE SPLITTER WROTE IT to the staged `brief.md` first
  (`split.py:972`) so the scheduler's reader can judge it;
- strict fields: any non-placeholder line the split sees, or any non-placeholder value
  the scheduler reads in either spelling → refused (`split.py:977-987`); otherwise the
  parent's ids, always;
- `Depends on` / `Conflicts with`: computed iff the parent holds ids or the child has a
  non-placeholder line (`split.py:988-989`); two non-placeholder lines → refused
  (`:990-994`); the scheduler reads a non-placeholder value that is not the validated
  line → refused (`:995-1002`); value = sibling ids, then the parent's ids unless the
  child named outside ids (exactly those) or `none` (nothing) (`:1003-1006`);
- writes each computed field as one line: the first unfenced line of the field rewritten in
  place (placeholder included), else a new line before the first non-blank line; empty →
  `none` (`split.py:1007-1023`);
- reads every computed field back with the scheduler's reader and refuses on mismatch
  (`split.py:1024-1032`).
A field that is not computed goes out exactly as `rewrite_ordering` writes it today
(`split.py:1007`, unchanged function).

**(4) Every refusal except the assigned-id ones fires at `preflight`.** `preflight`
(`split.py:411-414`) now: reads the parent prerequisites, classifies the entries with the
parent id, then `_check_staged_ordering` (`split.py:417-435`) stages the children through
`materialise` with labels standing in for ids (as `_staged_estimates` does,
`split.py:623-650`) into a `TemporaryDirectory`, OUTSIDE `_emit_convergence_report`'s
`except Exception` — and only then the advisory report. `accept` repeats everything
(`validate` → `_validate_ordering`, then `materialise` with real ids).

**(5) Reporting.** `_carry_notes` (`split.py:1363-1393`), printed from `accept` after the
close marker landed (`split.py:1356-1359`), never from `materialise`: one line per child
missing some of the parent's `Depends on` / `Conflicts with` ids (fields joined with `;`
in that one line), one line per child carrying a strict field; nothing otherwise.

**(6) Staging and scheduling.** Inheritance sits in `materialise` (`split.py:1055-1061`),
so `_staged_estimates` scores the inherited `Conflicts with` like any non-sibling one.
`_cycles` is unchanged and still walks labels only. Stale comments that said "every
ordering ref is a sibling label" fixed: `split.py:631-637`, `:701-704`, `:739-743`.

**(7) Plain case.** No computed field → `rewrite_ordering` output, byte for byte. For
`_TWO_DEP` the computed value (`601`) equals what `rewrite_ordering` already wrote, so the
line is rewritten to the same bytes.

**(8) Docs and prompts.** `template/templates/split-proposal.md.tpl:25-32` (new comment
stating the rule), `:44-45`, `:58-59` (placeholders); `template/agents/splitter.md.jinja:36-44`;
`template/pdca.toml.jinja:563-566`; `docs/07-crosscutting.md:241-257`;
`docs/08-command-reference.md:252-260`. `leaves._split_prompt` is not touched;
`docs/07-crosscutting.md:1061-1063` (`Merges with` not carried) stays true.

**Refactor that keeps the views aligned.** `_field_line` (`split.py:80-89`) is now the one
line pattern used by `Child.lines` (`split.py:174-177`), `rewrite_ordering`
(`split.py:828`) and the new writer; `Child.ordering` (`split.py:151-159`) goes through
`Child.value` (`split.py:161-172`). Same regex, same results (all existing tests green).

## Tests — `template/tests/test_split.py:2082-2548`, class `ChildrenCarryTheParentsPrerequisites`

One test per Cases cell, every "carries X" read from the WRITTEN `brief.md` through
`brief.depends_on` / `conflicts_with` / `depends_on_merged` / `stacks_on`. Only existing
API is used (`split.accept/validate/preflight/convergence_report/parse/read_lineage`,
`cli._split`, `waves.compute_waves`, `waves.DependencyGraphError`, `sizing.estimate`,
`driver._archive_iteration`, `signoff.record`, `state.state`), so the red leg imports fine.
`_refusal` (`:2131-2144`) asserts BOTH `preflight` and `accept` refuse and nothing landed.

| Cases cell | test (line) | red without the fix? |
|---|---|---|
| plain case byte-identical, silent (7) | `:2156` | no — a pin, by design |
| Parent `Depends on: 932, 933` × absent / `child-1` / `child-1, 653` / `none` (3)(5) | `:2169` | yes |
| Parent `Conflicts with: 658`, no line inserted for an uncomputed field (3) | `:2196` | yes |
| strict fields always inherited + printed (3)(5) | `:2215` | yes (error: today refuses `none`/outside ids) |
| child sets a strict field: 77/TBD/none/`,` × both spellings × with/without parent ids, later lines (3) | `:2230` | yes |
| lone strict placeholder replaced (4) | `:2244` | yes |
| parent `TBD`/`NONE`/`N/A`/`child-1`/own id × 4 fields refused at preflight (1) | `:2259` | yes |
| parent id being assigned → accept only, preflight passes (1) | `:2268` | yes |
| parent `none — independent` / `932 (needs the API)` (1) | `:2281` | yes |
| parent `#932` inherited bare (1)(3) | `:2291` | yes |
| briefless parent reads the archive; unusable archive refuses (1) | `:2298` | yes |
| `child-9`/`Child-1`/`CHILD-1`/`child-1 (note)` → "not a child" (2) | `:2318` | no — today's message, pinned |
| `alpha`/`TBD`/`AA`/`N/A`/`../1`/parent id refused and named (2) | `:2326` | no — today refused them all as "not a child" |
| outside id carried; assigned id refused at accept only (2) | `:2336` | yes (error) |
| `#932` / `issue_932` refused naming `` `932` `` (2) | `:2350` | yes |
| `none` beside anything refused (2) | `:2357` | no — pin |
| fail-closed: `child-1,`, `,`, `child-1,,932`, `932 extra`, `932;933`, `none — independent` | `:2365` | yes (first two) |
| `validate` still accepts `--ids AA` | `:2374` | no — pin |
| placeholder only / placeholder above a real line (4) | `:2381` | yes |
| alias line, alias `none`, fenced example above, two lines → refused; fenced `<placeholder>` above → refused by the read-back (4) | `:2395` | yes |
| same shapes, field not computed → as today (out of scope) | `:2427` | no — pin |
| example below the real line / `none` above an example accepted (4) | `:2434` | yes |
| filing path (a)–(d): rc 1, `file_children` never called, no child on disk (4) | `:2444` | yes for (a)(b)(d); (c) already refused today |
| convergence report stages the inherited ids, band = live estimate (6) | `:2477` | yes |
| unfinished inherited prerequisite → `DependencyGraphError` naming child + id (6) | `:2506` | yes |
| archived-only `Stacks on: 12` refused like the parent; `Depends on: 12` scheduled (6) | `:2514` | yes |

## Refuting my own test (forced)

**(a) Genuine red? Yes.** The project's C4 gate (`engine/scripts/run-verify.sh`, run with
`PDCA_BUNDLE`/`PDCA_WORKTREE` set, as the driver does) on the final `patch.diff`:
green leg `Ran 135 tests … OK`; red leg (production hunks of `split.py`, the template and
`pdca.toml.jinja` reverted, test file kept) `Ran 135 tests … FAILED (failures=86,
errors=3)`, no `_FailedTest` → `PDCA-EVIDENCE: C4 PASS`. The 3 errors are today's
`validate` raising "not a child of this proposal" on inputs the fix accepts — the defect
itself, not an import problem. I also mutation-probed the three refusal paths a test
could silently stop exercising, each through the same gate (green leg must go red):
read-back disabled → 1 failure (the fenced-`<placeholder>` case); pre-write check
disabled → 3 failures (alias line, alias opt-out, filing-path (a)); strict alias detection
disabled → 16 failures (every alias-spelled strict shape). All three restored; the final
`patch.diff` was regenerated after and re-gated (`cmp` against `git diff` = identical).

**(b) Production path? Yes.** The tests call the real `split.accept`, `split.preflight`,
`split.validate`, `split.convergence_report` and `cli._split`; the only stand-in is
`split.file_children` in the filing-path test (the irreversible `gh issue create`, and
the thing whose NON-call is asserted) — the same mock the existing
`CliFilesTheIssuesItself` uses. `sizing.estimate` is wrapped by a spy that calls the real
function. Scheduling is checked with the real `waves.compute_waves`.

**(c) Fixture includes the fault? Yes.** The parent briefs really declare the
prerequisites (`Depends on: 932`, `Stacks on: 12`, `TBD`, `#932` …); the child bodies
really carry the odd shapes (alias spelling, fenced examples above the real line, two
lines, prefixes); the archived-only prerequisite is a real COMPLETE bundle under
`results/completed/issue_12` built the way `test_deps_completed.py` builds one, and
`state.state` is asserted COMPLETE on it; the briefless parent is produced by the
driver's own `_archive_iteration`, not hand-placed.

## Judgement calls a reviewer may question

1. **`_scheduler_value` derives the underscore alias** (`split.py:103-114`:
   `brief.field(path, label, re.sub(r"\W+", "_", label))`). The brief says "no field-label
   list" and "read with the scheduler's own readers". The list readers alone cannot see a
   non-id value: `brief.stacks_on` on `- **stacks_on:** none` or `- **stacks_on:** ,`
   returns `[]`, so Cases (3) "either spelling … `none`, `,` → refused" cannot be met,
   and an alias opt-out `- **depends_on:** none` under a parent with ids would be silently
   overridden by the inserted `- **Depends on:**` line (the mutation probe shows those
   tests go red without it). The helper calls the scheduler's own `brief.field` with the
   same two spellings the readers pass (`brief.py:202/215/224/249`); it is used only to
   REFUSE, never to write or rewrite. Cost of the alternative I rejected (list-only
   reading): ~3 fewer lines, and it fails 16 Cases subtests plus the alias-opt-out case.
2. **Fenced strict-field examples are refused.** `brief.field` is not fence-aware, so a
   fenced `- **Stacks on:** 12` example in a child is read as the child's own line and
   refused. Today the scheduler would read that example as a real `Stacks on`, so refusing
   is the safe side; telling it apart would need an alias-aware fence reader, which the
   brief forbids.
3. **An alias line BESIDE a spaced line is not refused** (`- **Depends on:** child-1` plus
   `- depends_on: 77`): the scheduler reads the spaced line first (label priority), the
   pre-write and read-back checks both pass, and the alias line stays inert — the same
   standing as the "example below the real line" the Cases accept. "Two non-placeholder
   lines" is counted on the lines the split itself reads (spaced, unfenced).
4. **Empty entries are refused** (`child-1,`, `,`, `child-1,,932`) per the fail-closed
   rule; today `child-1,` was accepted. A whole-empty value (`- **Depends on:**`) is a
   non-placeholder line naming nothing: the field is computed, inherits the parent's ids,
   and is written `none` when there are none (today it stayed empty; the scheduler read
   `[]` either way). Strict fields: an empty own line is refused.
5. **Non-first lines after a placeholder.** For `<placeholder>` then `child-1`, the first
   line becomes the computed value and the `child-1` line is still rewritten by
   `rewrite_ordering` to `601`, so the child holds two lines, the computed one first. I kept
   `rewrite_ordering` unchanged rather than add deletion logic ("no placement logic beyond
   this"); the read-back proves the scheduler reads the computed line.
6. **Order of the computed value** is sibling ids first, then outside ids, as (3) words it:
   `653, child-1` is written `601, 653`.
7. **Refusal order in `accept`** changed slightly: `_parent_plan` now runs before
   `validate`, so a briefless parent with no usable archive AND bad `--ids` reports the
   archive first (`preflight` already asked it first). Existing tests unaffected.
8. **`_carry_notes`** puts both fields in one line per child ("one line per child");
   strict fields get their own line per child.

## What I did not read or carry over

- I did not open `iteration-v1/` or `iteration-v2/` (the role says brief only; the brief
  makes `iteration-v2/patch.diff` usable only "if handed to Do", and it was not). Nothing
  here normalises a child body (no alias rewriting, no line placement around fences);
  `cli.py`, `leaves.py`, `brief.py`, `waves.py`, `sizing.py`, `flow.py` are untouched.
- No existence check for outside ids (out of scope; `check_dep_graph` handles it at flow).

## Gates and hooks I ran (all through the project's own runners, with `timeout`)

- C4 `engine/scripts/run-verify.sh` on the final patch: PASS (above).
- T3 `engine/scripts/run-suite.sh` (root render + update-compat suite, then the whole
  offline driver suite): root `Ran 52 … OK`, driver `Ran 2972 … OK (skipped=2)` — run after
  the code change, again after the template/docs edits, and once more on the final patch.
- T2 `engine/scripts/run-docs-check.sh`: docs lint clean, site render + link audit clean.
- The target's own CI docs checkers: `python3 -I .github/docs-check/docs_links.py` → 0
  broken links; `adr_index.py` → 0 problems.
- Commit hooks: the target installs none (`.git/hooks` has only samples) and configures no
  Python formatter or linter (no ruff/black/flake8 config). `git diff --check` is clean.
  Line lengths stay within what `split.py` already has (≤ 96 chars). The target's DCO
  check needs `git commit -s` at publish time — nothing for the patch itself.

## Housekeeping

- I wrote one stray log outside the harness roots early on: `/tmp/claude-verify-837.log`
  (the C4 gate output). It is harmless; it can be deleted. Every later run printed to the
  terminal only.
- No external dependency was needed beyond what the brief listed (none).
