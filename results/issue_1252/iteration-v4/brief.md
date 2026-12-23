# §6: prose and "none" lines in build notes are read as a declared external dependency

- **Slug:** dependency-marker-needs-a-dependency
- **Defect:** `assemble._declared_external_deps` (`template/src/pdca_harness/assemble.py:1070-1091`) takes every build-notes line that starts with `NEEDS-HUMAN` and contains "external dependency" anywhere. A sentence that wraps just before those words ("…there is no" / "NEEDS-HUMAN external dependency.") becomes the open §6 item "external dependency.", and `NEEDS-HUMAN external dependency: none` becomes one too. `dependency_halt.declared_dependencies` (`dependency_halt.py:76-96`) reads the same parser, so the Do-exit adjudication sees the same false declarations. Fault 2 of #642.
- **Success criterion:** In `template/tests/test_dependency_marker_prose.py`:
  - (a) `assemble._declared_external_deps` returns `[]` for each line in the "not an item" lists under **Cases**, and `dependency_halt.declared_dependencies` returns `[]` for it as well.
  - (b) For each entry in the "still an item" list, `_declared_external_deps` returns exactly one item and `declared_dependencies` exactly one name, and both contain the dependency. The two empty-separator entries return one item and no name. The test does not pin the exact text where today's carries stray markup (`** qemu`, `(protoc): no compiler`): that is a known defect, out of scope here, and its fix must not have to rewrite this test.
  - (c) Through `assemble.assemble_summary`, a build-notes file holding all the "not an item" lines and one documented declaration puts exactly one dependency row in §6, the declared one.

  The `_declared_external_deps` half of (a), and (c), fail on the unpatched tree; (b) guards the fix.
- **Falsifiability:** RED is reachable offline on the C4 gate (`engine/scripts/run-verify.sh`, `template/tests/*.py`). At Plan, on `main` @ `3047b92`, every "not an item" line below returned an item from `_declared_external_deps`, and every "still an item" line did too (`declared_dependencies` already returns no name for a bare `…:`, `… —` or nothing after the words). The rule was also run at Plan over 4418 build-notes files on this machine: of 388 lines the parser reads today it keeps 354, all in the documented colon form, and the 34 it drops are all prose.
- **Invariant to restore:** §6 and the dependency halt list a dependency only when the builder named one, and a dependency named in any of the four forms under **Cases** is never dropped. Both read one parser (`dependency_halt.py:79-82`), and that must stay so.
- **Repo + branch target:** eduralph/pdca-harness @ main
- **Conflicts with:** 1253, 710
- **Ordering note:** Shares no outcome with the other half of the #642 split (the deferred gate row); both edit `assemble.py`. #710 adds a §6 row in the same module.
- **Surfaces:** data
- **Difficulty:** low
- **Scope:** Which build-notes lines count as a declared external dependency, plus one sentence in `docs/04-do.md` (the paragraph at `:289-300`) saying that a line which names no dependency, or says `none` or `n/a`, declares nothing, and the parser's docstring, which describes today's match. `dependency_halt.py` needs no change. / out of scope: the marker's wording in `template/agents/builder.md.jinja`; the text of an item that is still returned (stray `**` included); how `declared_dependencies` cuts the name out of an item; the plural "external dependencies", which is not read today; everything about the deferred ledger; #606 and #607.
- **Cases:** Matching stays bullet- and case-insensitive. "The words" are `external dependency`. `*` and `_` around them, and a backtick that touches them, are emphasis and carry no meaning; emphasis around a value is ignored when deciding whether it is empty or `none`.
  - **The rule.** An occurrence of the words names a dependency when one of these four forms comes right after it, and the name in it is not empty, `none` or `n/a` (any case, with or without a final period):
    1. a separator (`:`, `—`, `–`, `--`, `-`), then a value. For the `none` test, the name is the value up to its first ` — ` (or ` – `, ` -- `, ` - `);
    2. a parenthesis; the name is what is inside it;
    3. a space, then a code span (`` `protoc` ``);
    4. ONE bare word that does not end in a colon, followed by the end of the line, a spaced dash or an opening parenthesis.

    The line is an item when ANY occurrence of the words in it names a dependency. It is not an item when none does, except for the empty separator below.
  - **Empty separator.** When the words are followed by a separator and nothing else on the line, look at the next non-blank line. If there is none, or it is a heading or another `NEEDS-HUMAN` line (bulleted or bold too), the marker is not an item. Otherwise the value or the proposed `toml` block may stand there, and the line stays an item with today's text. Reading a name from the next line is out of scope.
  - **Not an item — nothing but prose after the words:**
    - `NEEDS-HUMAN external dependency.`
    - `**NEEDS-HUMAN external dependency.**`
    - `NEEDS-HUMAN external dependency` (nothing after the words)
    - `NEEDS-HUMAN external dependency. The off-Check run needs a cluster.`
    - `NEEDS-HUMAN external dependency** here. The code encodes that routing.`
    - ``NEEDS-HUMAN external dependency remains: `cargo-machete` was the only tool gap.`` (a colon later in the sentence is not the separator)
    - ``NEEDS-HUMAN item by design. No external dependency was missing: `python3.13` was.``
  - **Not an item — an empty separator with nothing below it:** `NEEDS-HUMAN external dependency:`, `**NEEDS-HUMAN external dependency:**`, `NEEDS-HUMAN external dependency —`, each as the last line and each before another marker.
  - **Not an item — the name says there is none:** `…: none`, `…: None.`, `… — none`, `…: n/a`, `…: none — every tool was present`, `… (none)`, `… none`.
  - **Still an item:**
    - `NEEDS-HUMAN external dependency: protoc — cannot compile the stubs` (the documented form), also bulleted, in any case, and without the ` — <what it blocks>` part
    - `**NEEDS-HUMAN external dependency:** qemu — no image to boot`
    - `NEEDS-HUMAN external dependency — protoc (not installed)`
    - `NEEDS-HUMAN — external dependency — protoc`
    - `NEEDS-HUMAN external dependency -- protoc`
    - `NEEDS-HUMAN external dependency (protoc): no compiler`, `… (protoc)`, `… (protoc) blocks the stubs`
    - ``NEEDS-HUMAN external dependency `protoc` — no compiler``
    - `NEEDS-HUMAN external dependency protoc`, `… protoc — not installed`, `… protoc (not installed)`
    - `NEEDS-HUMAN external dependency. A real external dependency: protoc — missing` (the second occurrence names it)
    - `NEEDS-HUMAN external dependency: none of the runners has KVM — the VM test is skipped` ("none" is only the first word of the value)
    - `NEEDS-HUMAN external dependency:` with `protoc — cannot compile the stubs` on the next line, or with a blank line and then a `toml` fence (an item, but no name, as today)
  - **Known cost, accepted — a false row stays:** a wrapped sentence that happens to have one of the four forms (`NEEDS-HUMAN external dependency — everything is in the tree.`, or a line that ends after one word, `NEEDS-HUMAN external dependency remains`). It cannot be told apart from a declaration, and a false row costs one tick while a dropped declaration hides a gap.
  - **Known cost, accepted by the human (2026-12-22) — a malformed declaration is dropped:** a bare name that runs on into a colon or more words (`NEEDS-HUMAN external dependency protoc: no compiler`, `… protoc is missing`). It has the shape of the prose lines above (`remains: …`, `was missing`), and the builder's role file says to match the marker exactly.
  - **Precedence.** The rule decides every line; the lists are its examples. Where the rule can still be read two ways, the line is an item, as today.
- **Repro instruction:** From `template/` with `PYTHONPATH=src`: `assemble._declared_external_deps("done. No\nNEEDS-HUMAN external dependency.")` returns `["external dependency."]`, and `assemble._declared_external_deps("NEEDS-HUMAN external dependency: none")` returns `["external dependency: none"]`.
- **External dependencies:** none
- **Test file:** template/tests/test_dependency_marker_prose.py (new). `test_external_dependency_section6.py`, `test_builder_dependency_halt.py` and `test_evidence_provenance.py` must stay green unchanged.
- **Citations expected:** Do must cite path:line on the target branch for every change.
- **Prior-art check (triage cycles):** By path, re-run at this Plan. Merged on `main`: the parser came with #250, the halt with `6f32bd5` (#341). Closed-unmerged PRs touching `assemble.py`, `autoiterate.py` or `dependency_halt.py`: 983, 975, 967, 600, 599, 598; none touches `dependency_halt.py` or this parser. No PR is open. The four attempts on #642 were never published. The fourth required ` — <what it blocks>` after a dash separator; that dropped real declarations, was rejected at sign-off, and must not return.
- **Supersedes:** none
- **Disposition hint:** likely-fix

## Plan-review response (one pass, #301)

- **Plan-review response:** Revised for these findings of both reviews: a name with no separator, a marker with its value on the next line, several occurrences in one line, which rule takes precedence, (b) pinning names that carry stray markup, and the docstring filed under Supersedes.
- **Plan-review response:** The missing tracker record needs no change here. Checked at this pass: #1252, #1253 and #710 are open issues; "Fault 2" is point 2 of #642's text; the rejection of attempt 4 and its three dash forms are in `results/issue_642/iteration-v4/brief.md` (Iteration 4 carry-forward), not in the #642 thread.

## Iteration 1 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 1): rebuilding for the implementation-level findings — C5 Causal adequacy — Preserve `(sdk:)` and the code span containing `sdk:`, and reject an empty marker before a Setext heading — the production rerun dropped both declared names from §6 and Do-exit and emitted an empty §6 item before `Next section` underlined with dashes (`template/src/pdca_harness/assemble.py:1117`, `template/src/pdca_harness/assemble.py:1122`).; `template/src/pdca_harness/assemble.py:1117`: the empty-separator lookahead treats any next line that starts with `#` as a heading (`nxt.startswith("#")`). A value line that starts with an issue reference is dropped. For example, `NEEDS-HUMAN external dependency:` followed by `#1234 blocks the stubs` returns `[]`. The brief says a dropped declaration is the expensive direction, because it hides a gap. A Markdown ATX heading is `#{1,6}` followed by whitespace or the end of the line. Match that with something like `re.match(r"#{1,6}(\s|$)", nxt)`, and add a subtest. This is a low-likelihood case, but the code errs the wrong way.. Deferred, not addressed here: 9 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Full previous attempt preserved in `iteration-v1/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 2 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 2): rebuilding for the implementation-level findings — C5 Causal adequacy — Preserve literal names such as `n_one`, reject whitespace-padded `none`, and reject empty markers before unambiguous Setext headings — local production probes showed a hidden dependency and two ways to open a spurious §6 item (`template/src/pdca_harness/assemble.py:1124`, `template/src/pdca_harness/assemble.py:1130`, `template/src/pdca_harness/assemble.py:1101`).. Deferred, not addressed here: 8 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Full previous attempt preserved in `iteration-v2/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 3 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 3): rebuilding for the implementation-level findings — C5 Causal adequacy — Preserve literal names inside code spans so Do-exit and §6 retain real dependencies, and recognize linked Setext headings and ATX headings after commented fences so empty markers stop creating false §6 items (`template/src/pdca_harness/assemble.py:1077`, `template/src/pdca_harness/assemble.py:1108`, `template/src/pdca_harness/assemble.py:1134`, `template/src/pdca_harness/assemble.py:1177`).. Deferred, not addressed here: 7 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Full previous attempt preserved in `iteration-v3/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 4 — carry-forward (from the previous attempt)
- Sign-off rationale: Drop the empty-separator lookahead from the brief; ship only the one-line rule. - Why rejected: the one-line rule (four forms, plus empty / `none` / `n/a`) fixes the reported defect and the review found no bug in it. The empty-separator rule needs about 65 lines of hand-written Markdown block parsing (`_BLOCK_RE`, `_heading_lines`), drove most of the rebuild findings in rounds 1-3, and is still wrong in two reproduced cases: a heading after `</pre>` opens a false row, and a value on the next line that starts with `needs-human-check` is dropped. - Evidence: over 4635 build-notes files on this machine, none holds an empty marker. The patch takes declared items from 407 to 372; all 35 dropped are prose, no declaration is lost. - Change in the brief: a line whose words are followed by a separator and nothing else stays an item with today's text, whatever stands below it. Remove the "Empty separator" rule and the "Not an item - an empty separator with nothing below it" cases; list those lines under "Still an item" (one item, no name) and under the accepted known costs (a false row costs one tick). Adjust success criteria (a)-(c) to match. - Keep: the one-line rule, its cases, the `docs/04-do.md` sentence and the docstring update (minus its next-line part). Attempt 4's `_names_external_dep` and its tests for that rule can be reused; `_BLOCK_RE`, `_heading_lines` and the lookahead must not return.
- Sign-off session carry-forward (captured live, before §9 flattened it):
  Drop the empty-separator lookahead from the brief; ship only the one-line rule.

  - Why rejected: the one-line rule (four forms, plus empty / `none` / `n/a`) fixes the reported defect and the review found no bug in it. The empty-separator rule needs about 65 lines of hand-written Markdown block parsing (`_BLOCK_RE`, `_heading_lines`), drove most of the rebuild findings in rounds 1-3, and is still wrong in two reproduced cases: a heading after `</pre>` opens a false row, and a value on the next line that starts with `needs-human-check` is dropped.
  - Evidence: over 4635 build-notes files on this machine, none holds an empty marker. The patch takes declared items from 407 to 372; all 35 dropped are prose, no declaration is lost.
  - Change in the brief: a line whose words are followed by a separator and nothing else stays an item with today's text, whatever stands below it. Remove the "Empty separator" rule and the "Not an item - an empty separator with nothing below it" cases; list those lines under "Still an item" (one item, no name) and under the accepted known costs (a false row costs one tick). Adjust success criteria (a)-(c) to match.
  - Keep: the one-line rule, its cases, the `docs/04-do.md` sentence and the docstring update (minus its next-line part). Attempt 4's `_names_external_dep` and its tests for that rule can be reused; `_BLOCK_RE`, `_heading_lines` and the lookahead must not return.
- Full previous attempt preserved in `iteration-v4/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).
