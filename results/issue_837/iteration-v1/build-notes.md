# Build notes — issue 837 / split-children-carry-parent-prerequisites

Base: `eduralph/pdca-harness` @ `main`, `565b373`. Line numbers below are in the patched worktree unless marked "base".

## What changed

- `template/src/pdca_harness/split.py`
  - `:72` `INHERITED_FIELDS`: `Depends on (merged)` and `Stacks on`.
  - `:384` `_validate_ordering` now sorts each token in the brief's order: label first, then `none`, then outside id. The undeclared-label message is kept word for word.
  - `:395` `_outside_id_problem`: both `--ids` checks (base `:557-574`) plus a required digit.
  - `:412` `_parent_prerequisites`: reads the parent through the scheduler's `brief.*` readers. A briefless parent goes through `_parent_plan`, so its refusals are the existing ones.
  - `:447` `_child_values`: the one statement of the rule, used by the writer, the refusals and the printed lines.
  - `:480` `_validate_prerequisites`: refuses a computed field holding the parent's id or an assigned id. Called from `preflight` and `validate`.
  - `:507` `_write_ordering_field`: replaces the first real line or inserts one, and drops later real lines.
  - `:545` `_carry_report`: the per-child lines, printed at `:1279` after the parent is marked.
  - `:578` `waits_on`: the ids for the closing advisory.
  - `:974` `materialise` applies the rule, so staging and accept write the same children.
  - `validate` gained a keyword-only `parent=`. `accept` passes it.
- `template/src/pdca_harness/cli.py:964`: closing advisory adds "they wait on …" in both branches, and only when there are ids.
- `template/src/pdca_harness/leaves.py:2195`: `_split_prompt` states the parent's ids and the rule.
- `template/templates/split-proposal.md.tpl:35-36,:49-50`, `docs/07-crosscutting.md`, `docs/08-command-reference.md`: rule, band shift, what the next `flow` does.
- Not named in the brief's ordering note, but they said the old rule: `template/agents/splitter.md.jinja:36` and the comment in `template/pdca.toml.jinja:561`. These are text only.
- `template/tests/test_split.py`: new tests in `Parsing` and `Accepting`.

## Decisions a reviewer may want to weigh

1. **`653, none` (an outside id beside `none`).** The brief says "`none` beside anything else → the sibling only and the opt-out", and "no outside id when it wrote `none`". I followed that literally, so 653 is NOT written. This does drop an id the proposal named, so I added a printed line saying so, which the brief did not ask for. Refusing would arguably be safer, but the brief does not list it as a refusal. This is the human's call at sign-off.
2. **Inserted lines go just BEFORE the Slug, not after it.** The brief allows either. A Slug can be wrapped onto the line below its label (`brief.is_placeholder`, `brief.py:170-178`). A line placed between them empties the slug and turns the bundle into a placeholder. Skipping indented continuation lines would also work, but an indented fence could then put the line inside the fence. `test_a_wrapped_slug_keeps_its_value_when_the_line_is_inserted` pins this.
3. **A fenced example above the field.** `brief.parse_fields` does not skip fences (`brief.py:26`), so the scheduler would read the example. When a write is happening and a fenced line sits above the target, the line moves to the top, and an empty value is written as `none`. This goes slightly beyond the brief's "ignored for reading and rewriting", and it is what makes the read-back correct.
4. **`Child-1` (wrong case) is refused** with the "not a child" message. The brief's `_LABEL_RE` is case-sensitive, and without this the typo would pass as an outside id, since it holds a digit.
5. **A parent's digit-free ids are now refused.** `Conflicts with: AA` or `Depends on: TBD` stops the split, even if every child opts out. The brief's fail-closed rule asks for this. A tracker with digit-free keys would have to fix the parent's brief first.
6. **A child's own `Depends on (merged)` / `Stacks on` line.** The brief scopes proposal syntax out. When the parent has ids for that field, the child's ids are kept ahead of the parent's, read the way `_id_list` reads them. When the parent has none, the line is left byte-for-byte. The computed-value refusal still applies to a child's own line, which is new behaviour for such a child: naming the parent or an assigned id there now refuses.
7. **The kept message is now partly untrue.** "ordering fields reference sibling labels, not tracker ids" stays because the brief's Supersedes field says it is kept for an undeclared label, and "today's message" is pinned. A later wording fix would be reasonable.

## Known gap, left as it is on purpose

A child with a placeholder line above a real line, under a parent with no outside ids, still writes both lines. The scheduler reads the placeholder and sees no dependency. That bug exists today, and the brief requires byte-identical output for this parent, so I did not touch it. It deserves its own issue. It is fixed whenever the field is rewritten, for example when an id is inherited.

## Alternatives ruled out

- Printing the lines from `materialise`: it also runs for staging, so every line would print twice and before the decision. They print from `accept` instead.
- A second parser for parent fields: `_id_list` already defines what the scheduler reads, and a second one could drift from it.

## Refuting my own test

Run through the project's runner for the full suite (`make check` from `template/`). The red and green runs below used `PYTHONPATH=src python3 -m unittest tests.test_split` under `timeout`, which is the same module the Makefile discovers.

- **(a) Genuine red? Yes.** I reverse-applied the `template/src` and `template/templates` hunks and kept the test file: `Ran 138 tests … FAILED (failures=18, errors=11)`. The import succeeds. The errors are `SplitError` raised by the old refusal inside the tests, not import failures. Re-applied: `Ran 138 tests … OK`. Some new tests are green both ways on purpose, because they pin behaviour that must not change: byte-identical output, today's undeclared-label message, the unchanged closing line, and the token refusals.
- **(b) Production path? Yes.** The tests call `split.accept`, `split.preflight`, `split.convergence_report`, `cli._split`, `waves.compute_waves` and `leaves._split_prompt`. "Child carries X" assertions read back through `brief.depends_on` / `depends_on_merged` / `stacks_on` / `conflicts_with` on the written file. Nothing is mocked. One test calls the private but existing `split._validate_ordering` directly.
- **(c) Fixture includes the fault? Yes.** The parent brief really declares the outside ids, and the prerequisite bundle 932 really does not exist, so `compute_waves` raises `DependencyGraphError` naming the child and the id. The convergence test checks that the score rises against the same child without inherited conflicts, so it cannot pass by both sides being empty.

## Verification

- `make check` from `template/`: `Ran 2975 tests in 133.467s`, `OK (skipped=2)`.
- `docs/publishing/tools/lint_docs.py`: OK. `render_site.py --check`: link audit OK.
- `git diff --check`: clean.
- Formatter and commit hooks: the repo has no `.pre-commit-config.yaml` and no formatter configuration that I could find, so there was nothing to run. `CONTRIBUTING.md` requires `git commit -s` (DCO sign-off), which is publish's job.
- NOT run: the root `tests/` suite (`tests.run_root_suite`, copier render tests). The patch edits two rendered template files as text only. Check's gates cover this.

## Process note

My first edit command started with a stray `cat > /dev/null`, which waited on input and stalled. I confirmed the process was mine (same working directory, a parent shell running that command, and no files changed yet), stopped only that one `cat`, and the edit then ran normally. I left two small scratch files in `/tmp/claude-1000/` (`ins837.py`, `prod837.diff`) plus a rendered site in `site837/`, which is outside the roots the harness gives me. I should have kept them in the worktree, and they are not part of the patch.
