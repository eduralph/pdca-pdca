# Plan advisory — plan cases (coverage)

The inputs were only `brief.md`. There was no `notes.json`, no `sources/` and no `dependency-state.json`. I read the code at `$PDCA_TARGET` @ `3047b92`.

I looked at these dimensions:
- **Text after the words** `external dependency`: separator, parenthesis, prose, nothing, or a `none`/`n/a` value.
- **Emphasis** around the words.
- **Bullets and case.**
- **Line wrap**, in both directions.
- **How many times the words appear** in one line.
- **The two consumers**: `assemble.py:439-441` (§6) and `dependency_halt.py:76-96` / `:159` (the halt).
- **The contract text** at `template/agents/builder.md.jinja:116`.

The brief does state one fail-closed rule ("Fail-closed rule for anything not listed: the line is an item, as today"), and it works for most leftover cells. The `none`/`n/a` variants it does not list, such as `: none (all present)`, `: (none)`, `: nothing` and `: none; …`, all stay items under it. That is acceptable, and the known-cost paragraph says the same.

Three cells are still unsaid. In each, the brief's *general* "Not an item" rule decides against today's behaviour, so the fail-closed rule never applies to them.

- NEEDS-HUMAN — **The name comes straight after the words, with no separator.** The general rule ("What follows the words is neither a separator (`:`, `—`, `–`, `--`, `-`) nor a parenthesis that a separator follows") classifies these lines as **Not an item**:
  - `NEEDS-HUMAN external dependency (protoc)`, with nothing after the parenthesis
  - `NEEDS-HUMAN external dependency (protoc) blocks the stubs`
  - ``NEEDS-HUMAN external dependency `protoc` — no compiler`` (the brief says backticks are emphasis only)
  - `NEEDS-HUMAN external dependency protoc — not installed`

  Today every one of them is an item (`assemble.py:1086-1087`: any line starting with `needs-human` that contains the words). None of them appears in either list. The brief's invariant says "a dependency the builder did name is never dropped", and these lines do name one, so the rule and the invariant contradict each other. The brief should list these lines explicitly. One option is to keep them as items whenever the text before the first sentence break is a bare token or a parenthesised one. The other is to accept them as dropped and say so next to the existing "Known cost".

- NEEDS-HUMAN — **A declaration that wraps after the separator.** The parser reads one line at a time (`assemble.py:1084` `splitlines()`). The brief makes `NEEDS-HUMAN external dependency:` and `… —` with no value **Not an item**. It does not say what happens when the value is on the next line, for example:
  - `NEEDS-HUMAN external dependency:` followed by `protoc — cannot compile the stubs`
  - the same marker followed by a nested bullet

  The builder contract also puts a fenced ```` ```toml ```` `[[doctor.checks]]` block "right after the marker" (`builder.md.jinja:118-127`). So "separator at the end of the line, real dependency just below" is a plausible state. Today it is an item. After the fix it disappears from both §6 and the halt (`dependency_halt.py:159-161` returns `None` when no names are found), and the proposed row becomes an orphan. The defect is about sentences that wrap *before* the words, and this is the same wrap one line later. The brief should either rule on it (for example, keep the item when the next non-blank line is not itself a marker) or list it as an accepted drop.

- NEEDS-HUMAN — **The words appear more than once in a line, and it is unclear what "listed" covers.** The "not an item" example ``NEEDS-HUMAN item by design. No external dependency was missing: …`` shows that the words need not follow the marker directly. The brief never says which occurrence the separator test reads. Take `NEEDS-HUMAN external dependency. A real external dependency: protoc — missing`:
  - test only the first occurrence → not an item, and a real declaration is dropped
  - test any occurrence → an item

  Separately, the general category rules already classify every possible line, so "anything not listed" in the fail-closed rule is ambiguous. If "listed" means the literal example lines, the general rules contradict the fail-closed rule wherever no example exists. If it means the rules, the fail-closed rule covers nothing. The brief should state which occurrence counts ("any occurrence followed by a separator makes it an item" is the safe reading) and should say that the category rules take precedence over the fail-closed line, or the other way round.

I found no other unsaid cells:
- **Consumers.** Both consumers go through the one parser (`dependency_halt.py:87`), and the brief keeps it that way.
- **Existing tests.** The fixtures in the three tests that must stay green all use the colon form with a value (`test_builder_dependency_halt.py:39,261-269`, `test_external_dependency_section6.py:64,87`, `test_evidence_provenance.py:498`), so they stay items.
- **Out of scope.** Name extraction, the plural form and the contract wording are all explicitly out of scope.
<!-- pdca:leaf-complete -->
