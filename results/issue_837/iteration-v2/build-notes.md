# Build notes — issue 837 / split-children-carry-parent-prerequisites

Target: `eduralph/pdca-harness @ main`, base `565b373` (the worktree's detached HEAD =
`origin/main`). All `path:line` below are in the PATCHED worktree unless marked "base".

Input: `brief.md` only. I did NOT open `iteration-v1/` (the archived first build): the role
rule is "brief.md only, not prior cycles", and the brief offers it only "if the driver hands
it to Do" — this driver prompt did not. The two first-build bugs and the `653, none` ruling
are built from the brief's own cells.

## What changed, and why

### 1. One reading of a field line — the scheduler's (`template/src/pdca_harness/split.py`)

- `split.py:36` imports `brief` at module level (it imports nothing back; `state` already
  imports it, so no cycle).
- `_field_line` (`split.py:120`) reads a line with `brief._FIELD_RE` (`brief.py:20`), the
  pattern `brief.parse_fields` uses. Base `Child.ordering` / `rewrite_ordering` each had a
  private regex keyed on `re.escape("Depends on")` (base `split.py:114`, `:608`), so an
  alias line (`depends_on`) was invisible to validation and to the rewrite while the
  scheduler read it (`brief.py:202`). `_FIELD_LABELS` (`split.py:83-88`) lists each field's
  labels exactly as the readers in `brief.py:196-249` accept them.
- `_unset` (`split.py:132`) = empty or `brief._is_placeholder` — the predicate `brief.field`
  uses (`brief.py:128`). Base used `value.startswith("<")`, which disagrees with the
  scheduler on values like `<child-1>, 77` (the split called it a placeholder and shipped
  it; the scheduler reads `['child-1', '77']`). Aligned so a value the split skips is never
  one the scheduler reads.
- `_set_lines` / `_entries` (`split.py:139`, `:154`) and `Child.ordering` (`split.py:252`,
  now one line: `_entries(self.body, field)`): first SET unfenced line, either spelling.
- `read_edges` (`split.py:165`): the four fields through `brief.depends_on` /
  `depends_on_merged` / `stacks_on` / `conflicts_with` — the composition slice the brief
  cites (`waves.declared_deps`, `waves.py:44-53`). Used for the parent, for the read-back
  check, for the splitter prompt.
- `_BriefText` (`split.py:178`): lets `read_edges` read a body that is not on disk yet. The
  readers only call `read_text` on their argument — the same property
  `sizing.AprioriBrief` (`sizing.py:442`) already depends on.

### 2. Classification and validation (criterion 1)

- `_SIBLING_RE` (`split.py:65`) = `_LABEL_RE`'s pattern with `re.IGNORECASE`, used only to
  classify. `_validate_ordering` (`split.py:539`): a sibling-shaped entry
  (`split.py:572`) must equal a declared label case-sensitively, else the base refusal
  "…is not a child of this proposal…" (kept as the message head; the tail that said
  "ordering fields reference sibling labels, not tracker ids" is rewritten because it is no
  longer true — the brief's Supersedes field lists it as rewritten). `Child-1` / `CHILD-1`
  get that refusal, never the outside-id path.
- `none` alone (any case) is the opt-out; beside anything else it is refused
  (`split.py:583`).
- Anything else is an outside id → `_check_outside_id` (`split.py:213`): sibling-shaped
  (reachable only for the parent's ids) → refused; the shared helper `_plain_id_problem`
  (`split.py:193`), which holds EXACTLY validate's two `--ids` checks (pattern + `.`/`..`,
  and the `_id_list` round-trip); then the digit check, outside the helper
  (`split.py:235`); then not the parent's id (`:239`) and not an id being assigned
  (`:242`, empty at `preflight`, which runs before the ids exist).
- `validate`'s `--ids` loop (`split.py:810`) now calls `_plain_id_problem` and raises the
  same two messages byte for byte. `--ids AA` stays accepted (pinned by
  `test_ids_with_no_digit_are_still_accepted_by_validate`).
- The parent's ids (`_parent_edges`, `split.py:505`) come from `read_edges` on the parent's
  `brief.md`, or for a briefless parent on the archive `_parent_plan` names
  (`plan[0]`) — `_parent_plan` is not re-run. Each id goes through `_check_outside_id`
  (`split.py:558`), so a parent's `TBD` / `NONE` (which `_id_list` returns as ids,
  `brief.py:378`) and a parent's `child-1` are refused, named, even if every child opts
  out. A parent field writing `none` beside an id (`none, 932`) is refused too
  (`split.py:528-535`): `_id_list` stops at `none` and would drop the 932 silently. Only an
  entry that `_id_list` reads as an id counts, so prose like
  `none — independent of #932` still reads as "no edge".
- A child's own `Depends on (merged)` / `Stacks on` with any set value is refused, naming
  the child and the field (`split.py:594`) — first-build bug 2.
- A field with two set lines that DISAGREE is refused as a contradiction (`split.py:567`);
  identical duplicates (either spelling) are accepted and written once. See "Deviations".
- Read-back guard (`split.py:604`): every child is rewritten in memory (labels standing in
  for ids) and read back with `read_edges`; any difference from the computed value refuses
  the accept. It runs in `_validate_ordering`, so at `preflight` (before any issue is filed)
  and at `validate` (before any write). By construction it should never fire; it turns a
  body shape nobody foresaw into a refusal instead of a wrong edge (the brief's fail-closed
  rule).

### 3. The computed value and the one-line write rule (criterion 2)

- `_child_edges` (`split.py:848`): per field, computed when the parent holds ids, or the
  child has a set unfenced line, or (see Deviations) the scheduler would read an edge off
  the unchanged body. `Depends on` / `Conflicts with`: mapped sibling ids, then the
  parent's ids (deduplicated, parent's order) when the child names no outside id; exactly
  the child's entries when it names any; `[]` for `none` (`split.py:874`).
  `Depends on (merged)` / `Stacks on`: the parent's, always.
- `_rewrite` (`split.py:884`): the field's FIRST unfenced line (placeholder, empty or set)
  is replaced in place, keeping its prefix byte for byte for the spaced spelling and
  rewriting an alias label to the spaced one (`split.py:925`) — `brief.field` consults the
  spaced key first, so a fenced spaced example anywhere would otherwise shadow an alias
  line. Every other unfenced line of the field is dropped. If that first line sits below a
  fenced example of the field, or the field has no line, the line is inserted: before the
  `Slug` line (`split.py:912`; a line between a wrapped Slug and its continuation empties
  the slug, `brief.py:161-178`), or directly below the last unfenced line above the
  example's fenced run when that comes first (`split.py:936`). An empty value is written
  as the literal `none` (`split.py:921`) — the line is never deleted (first-build bug 1).
  An empty original line gets a space before the new value (`split.py:928`).
- `rewrite_ordering(body, mapping, inherited=None)` (`split.py:948`) keeps its two-argument
  call shape (the existing direct test still calls it that way).
- `materialise` (`split.py:1078`) takes `inherited`; `None` reads the parent itself
  (`split.py:1096`) so direct callers (`test_split_lineage.py:314`) and
  `convergence_report` called with three arguments (`test_split_convergence.py:139`) still
  stage the inherited ids.

### 4. Reading once, staging, printing (criteria 3 and 4)

- `preflight` (`split.py:497-502`) and `accept` (`split.py:1268-1273`) each call
  `_parent_plan` once and `_parent_edges` once; the same dict goes to validation, to
  `materialise` (`split.py:1304`) and, in `preflight`, through `_emit_convergence_report` →
  `convergence_report` → `_staged_estimates` → `materialise`. `accept` now asks
  `_parent_plan` before `validate` (it used to come after the lineage read); the parent's
  ids are needed by `validate`. Effect: a briefless parent with no usable archive is
  refused before a bad id would be — both before any write.
- Per-child lines come from `accept` after the marker is written (`split.py:1404`,
  `_inheritance_notes` at `:1409`), never from `materialise` (staging would print them
  before the decision, twice). One line per child missing any parent `Depends on` /
  `Conflicts with` id, naming child, id, field and ids; one per child carrying
  `Depends on (merged)` / `Stacks on`. Nothing otherwise (asserted: `printed == ""`).
- `cli._split` (`template/src/pdca_harness/cli.py:962-984`): reads the written children
  back with `waves.declared_deps` and appends "; they wait on 932, 933 — finish or include
  them" to BOTH branches of the closing line when any outside id remains; unchanged
  otherwise. Guarded: an advisory read that fails names nothing. I read back rather than
  change `accept`'s return type: `grep -rn "split\.accept(" template tests` = 53 call
  sites (1 production, 52 tests); the read-back is 10 lines in one function and reports
  what the scheduler will actually read.
- Convergence report: the staged child carries the inherited ids, so an inherited outside
  `Conflicts with` scores like an organic one. `sizing.py` is unchanged (`sibling_conflict_count`
  only excludes siblings). Docstrings that said "every ordering ref is a sibling label"
  (base `split.py:405-408`, `:471-472`, `:510-511`) corrected.

### 5. Splitter prompt, template, role, config comment, docs (criterion 6)

- `leaves._split_prompt` (`template/src/pdca_harness/leaves.py:2188-2206`, appended at
  `:2227`): when the parent has any of the four edges, one paragraph names them and the
  inherit / override / `none` rule. No edges → prompt unchanged.
- `template/templates/split-proposal.md.tpl:14-19` (new comment), `:42-43`, `:56-57`
  (placeholders; still `brief._is_placeholder`-shaped).
- `template/agents/splitter.md.jinja:35-45`, `template/pdca.toml.jinja:559-567`.
- `docs/07-crosscutting.md:235-267` (the rule, the refusals, the one-line write, what
  `flow <children>` does with an unfinished inherited id, and the band shift);
  `docs/08-command-reference.md:250-255`. The `Merges with` sentence (docs 07, "a split does
  not carry `Merges with`") stays true and untouched.

## Deviations from the brief — flagged for sign-off

1. **A fenced-only example now gets a `none` line (one shape only).** The brief defines a
   field as computed by (a) parent ids or (b) a set unfenced child line, and says nothing
   is inserted otherwise. One body shape breaks the Invariant under that rule: no real
   line, and a fenced example the scheduler reads (`parse_fields` is fence-blind). The
   existing fixture `test_split.py` `test_a_proposal_documenting_the_format_still_accepts`
   is exactly this: on base, child-1's written brief reads `brief.depends_on → ['child-9']`
   and `compute_waves` would refuse it. The brief's fail-closed rule says such a shape is
   "normalised by the writer or refused"; refusing would break that existing test, so the
   writer normalises: the field is computed as nothing and `- **Depends on:** none` is
   written ahead of the fence. The trigger is the scheduler's own read of the unchanged
   body (`as_is`, `split.py:865`), so a fenced example it would NOT read (a placeholder, a
   `none`, prose) leaves the bytes alone. Red on base:
   `test_a_fenced_example_with_no_real_line_is_not_read` (both sub-cases fail there).
   Byte cost: that one existing fixture's child-1 gains one line; its assertions are
   unchanged and green.
2. **Disagreeing duplicate lines are refused**, identical ones written once. The brief
   lists "a duplicate line" among shapes the read-back must survive; I read that as the
   same value repeated. Two different values is the same kind of contradiction the brief
   rules on for `none` beside an id ("not resolved by guessing"). Base accepted it and the
   second line was dead text the scheduler never read.
3. **Placeholder predicate** moved from `startswith("<")` to `brief._is_placeholder` (+
   empty). Values that start with `<` but that `brief.field` reads as set are now
   validated (and refused) instead of shipped.
4. **Parent `none` beside an id** is refused (the brief's rule (1) list read as applying
   to the parent's field too).
5. A parent `brief.md` that cannot be decoded now refuses the split (`split.py:523-527`):
   its prerequisites are unknown. Base never opened a parent that had its own brief.

## Tried and ruled out

- **Insert every new line at the very top of the body.** Simplest placement, but the
  existing `test_a_fenced_ordering_line_is_not_rewritten` (`test_split.py`, `FencedOrderingFields`)
  asserts `"\n- **Depends on:** 642"` — a newline before the moved line. Placement is now
  "before the fenced run" for a moved line and "before Slug" for an absent one.
- **Keep the alias spelling in the written line.** Then any fenced spaced example anywhere
  in the file (even below) wins, because `brief.field` checks the spaced key first
  (`brief.py:126-130`). Rewriting the label to the spaced spelling closes that.
- **Refuse the fenced-only shape** (alternative to deviation 1): breaks an existing test.
- **Simulate `parse_fields` in split.py** for the read-back: a second field grammar is the
  defect class this fixes. `_BriefText` lets the real readers do it.

## Running the checks (all through the project's runners, with timeouts)

- C4 (`engine/scripts/run-verify.sh`, `PDCA_BUNDLE`/`PDCA_WORKTREE` set, on the final
  `patch.diff`): green leg 141 ran, OK; red leg 141 ran, FAILED (failures=36, errors=10);
  `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`.
- Offline driver suite (`cd template && PYTHONPATH=src python3 -m unittest discover -s
  tests`): base 2946 OK (2 skipped); with the patch 2978 OK (2 skipped) — the 32 new
  tests, nothing else changed state.
- Root template suite (`python3 -m tests.run_root_suite`, renders the patched template):
  52 executed, 0 skipped, OK.
- T2 docs (`engine/scripts/run-docs-check.sh`): lint OK, site render + link audit OK;
  `.github/docs-check/docs_links.py`: 0 broken links.
- Commit-readiness: the target has no formatter config and no installed git hooks
  (`core.hooksPath` unset, no `.pre-commit-config.yaml`); its CI runs the two suites and
  the docs checks above, all green. Lines kept under the file's existing ~95-column width.

## Refuting my own test (forced)

- **(a) Genuine red?** Yes. The C4 gate reverts exactly the production hunks and keeps
  `test_split.py`: 36 failures + 10 errors of 141. The 10 errors are all
  `pdca_harness.split.SplitError` raised by base `_validate_ordering` refusing `none` /
  `653` as "not a child of this proposal" — the red the brief names for leg (1); the log
  has no `ImportError` / `TypeError` / `AttributeError` / `NameError`. Every new test
  imports only base API (`split.accept`, `validate`, `parse`, `Child`,
  `rewrite_ordering` with its base two-argument shape, `convergence_report` with three,
  `cli._split`, `leaves._split_prompt`, `waves.compute_waves` / `DependencyGraphError`,
  `sizing.estimate`, `driver._archive_iteration`, the `brief` readers). The tests that are
  green on base too are deliberate pins and pass on BOTH legs:
  `test_a_parent_with_no_edges_writes_the_template_shape_byte_for_byte` (so the
  byte-identical claim of criterion 4 is checked against base's real writer),
  `test_ids_with_no_digit_are_still_accepted_by_validate`,
  `test_an_undeclared_or_miscased_sibling_label_keeps_todays_refusal`,
  `test_a_lone_placeholder_with_nothing_inherited_is_left_as_is`,
  `test_an_ordering_field_names_siblings_outside_ids_or_none`, and the `child-1, none`
  sub-case of `test_none_beside_another_entry_is_refused_not_guessed`.
- **(b) Production path?** Yes. The tests drive `split.accept` (what `cli._split` calls),
  `cli._split` itself (the real command, for the closing line), `split.validate`,
  `split.convergence_report`, `split.rewrite_ordering`, `leaves._split_prompt` and
  `waves.compute_waves`, and every "child carries X" is read off the WRITTEN `brief.md`
  with `brief.depends_on` / `depends_on_merged` / `stacks_on` / `conflicts_with`. The only
  mock is `cli.drive_claim.held → True`, to select the "a live run holds the parent"
  branch of the closing line; the branch's text is production code.
- **(c) Fixture includes the fault?** Yes. The parent brief declares a real outside
  prerequisite with no bundle (`Depends on: 932`), the proposal is the real v1 format, and
  the scheduler's real `compute_waves` raises `DependencyGraphError` naming `issue_601`
  and `'932'` on the accepted children
  (`test_flow_refuses_children_whose_inherited_prerequisite_is_unfinished`). The fence,
  alias, placeholder, opt-out and `Stacks on: TBD` bodies are the shapes the brief says the
  first build got wrong, written into real proposals and accepted for real.

No external dependency was needed (none declared, none found).

## Housekeeping

- The patched `test_split.py` is copied into the bundle at the brief's path
  (`template/tests/test_split.py`), as earlier bundles do.
- Run logs I wrote are untracked files in the worktree root (`.baseline-suite.log`,
  `.fixed-suite.log`, `.final-suite.log`, `.root-suite.log`, `.c4-run.log`,
  `.c4-final.log`). They are not in `patch.diff`; I left them for the harness to reclaim.
- No branch pushed, no PR opened.
