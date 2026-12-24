# §6: prose and "none" lines in build notes are read as a declared external dependency

- **Slug:** dependency-marker-needs-a-dependency
- **Defect:** `assemble._declared_external_deps` (`template/src/pdca_harness/assemble.py:1070-1091`) takes every build-notes line that starts with `NEEDS-HUMAN` and contains "external dependency" anywhere. A sentence that wraps just before those words ("…there is no" / "NEEDS-HUMAN external dependency.") becomes the open §6 item "external dependency.", and `NEEDS-HUMAN external dependency: none` becomes one too. `dependency_halt.declared_dependencies` (`dependency_halt.py:76-96`) reads the same parser, so the Do-exit adjudication sees the same false declarations. Fault 2 of #642. The same line match also misses a declared dependency when a bullet stands before bold (`- **NEEDS-HUMAN …`), or when the line starts with `+` or `__`; this brief fixes that too, as a second, intended change.
- **Success criterion:** In `template/tests/test_dependency_marker_prose.py`:
  - (a) For each line in the two "Not an item" lists under **Cases**, `assemble._declared_external_deps` returns `[]`, and so does `dependency_halt.declared_dependencies`.
  - (b) For each line in the "Still an item" list, `_declared_external_deps` returns exactly one item and `declared_dependencies` exactly one name, and both contain the dependency. For each line in the "Empty marker" list, `_declared_external_deps` returns exactly one item, whatever stands below the line. The test does not pin the exact text where today's carries stray markup (`** qemu`, `(protoc): no compiler`, the name `**` for the bold empty marker): that is a known defect, out of scope here, and its fix must not have to rewrite this test.
  - (c) Through `assemble.assemble_summary`, a build-notes file holding all the "Not an item" lines and one documented declaration puts exactly one dependency row in §6, the declared one.

  The `_declared_external_deps` half of (a), and (c), fail on the unpatched tree. (b) guards the fix: it passes there too, except for the three lines marked "new", which fail there.
- **Falsifiability:** RED is reachable offline on the C4 gate (`engine/scripts/run-verify.sh`, which runs `template/tests/*.py` with the production hunks reverted). Measured at this Plan on `main` @ `3047b92`: every "Not an item" line returns an item from `_declared_external_deps`. The rule below was prototyped at this Plan (attempt 4's `_names_external_dep` without `value_below`, no look at other lines) and gives the listed result for every case; the three existing test files named under **Test file** pass with it. Over 10,247 build-notes files on this machine (copies included) it takes the declared items from 695 to 660: the 35 it drops are all prose, it adds none, and none of the files holds an empty marker.
- **Invariant to restore:** §6 and the dependency halt do not list a line that only talks about external dependencies or says there is none, and a dependency named in any of the four forms under **Cases** is never dropped. Both read one parser (`dependency_halt.py:79-82`), and that must stay so.
- **Repo + branch target:** eduralph/pdca-harness @ main
- **Conflicts with:** 1253, 710
- **Ordering note:** #1253 is the other half of the #642 split (the deferred gate row) and shares no outcome with this one; both edit `assemble.py`. #710 adds a §6 row in the same module. **The slice stays whole:** the size backstop fired because three rounds went into the empty-marker lookahead, and this brief removes that part. What is left is one rule for one line.
- **Surfaces:** data
- **Difficulty:** low
- **Scope:** Which build-notes lines count as a declared external dependency, decided from that one line alone. This covers what follows the words and which characters may stand before `NEEDS-HUMAN`; the wider prefix (see **Cases**) is intended, not scope creep. Plus the parser's docstring, which describes today's match, and one sentence in `docs/04-do.md` (the paragraph at `:289-304`) saying that a marker line that only runs on in prose, or says `none` or `n/a`, declares nothing. Neither text may say that an empty marker is dropped. `dependency_halt.py` needs no change. / out of scope: **reading any line other than the marker line** (the value, a heading or another marker below it, a code fence or comment around it); the marker's wording in `template/agents/builder.md.jinja`; the text of an item that is still returned (stray `**` included); how `declared_dependencies` cuts the name out of an item; the plural "external dependencies", which is not read today; a marker behind anything other than the accepted prefix (`1.`, `>`, `###`, `- [ ]`, `- [x]`, `|`, a backtick, `•`), which is not read today and stays unread; everything about the deferred ledger; #606 and #607.
- **Cases:** Case does not matter. "The words" are `external dependency`. **The prefix:** any run, in any order, of `-`, `*`, `+`, `_` and whitespace may stand before `NEEDS-HUMAN`, and nothing else. That is today's prefix (`assemble.py:1084`) widened by `+`, `_` and whitespace between the characters, so every prefix read today is still read. A line with any other prefix is not a marker line, and the rules below do not apply to it. `*` and `_` around the words, and a backtick that touches them, are emphasis and carry no meaning. Emphasis and whitespace around a name are ignored when deciding whether it is empty or `none`; a `_` inside a name (`n_one`) and everything inside a code span are literal text.
  - **The rule.** An occurrence of the words names a dependency when one of these four forms comes right after it, and the name in it is not empty, `none` or `n/a` (any case, with or without a final period):
    1. a separator (`:`, `—`, `–`, `--`, `-`), then a value. For the `none` test, the name is the value up to its first ` — ` (or ` – `, ` -- `, ` - `);
    2. a parenthesis; the name is what is inside it;
    3. a space, then a code span (`` `protoc` ``);
    4. a space, then ONE bare word that does not end in a colon, followed by the end of the line, a spaced dash or an opening parenthesis.

    The line is an item when ANY occurrence of the words in it names a dependency, or is an empty marker. Otherwise it is not an item.
  - **Empty marker — still an item.** When the words are followed by a separator and nothing else on the line, the line is an item with today's text, whatever stands below it: nothing, a heading, another marker, the value, or a `toml` block. The test covers these five.
    - `NEEDS-HUMAN external dependency:`
    - `**NEEDS-HUMAN external dependency:**`
    - `NEEDS-HUMAN external dependency —`
  - **Not an item — nothing but prose after the words:**
    - `NEEDS-HUMAN external dependency.`
    - `**NEEDS-HUMAN external dependency.**`
    - `NEEDS-HUMAN external dependency` (nothing after the words, no separator)
    - `NEEDS-HUMAN external dependency. The off-Check run needs a cluster.`
    - `NEEDS-HUMAN external dependency** here. The code encodes that routing.`
    - ``NEEDS-HUMAN external dependency remains: `cargo-machete` was the only tool gap.`` (a colon later in the sentence is not the separator)
    - `NEEDS-HUMAN external dependency remains:` (the same sentence, wrapped after its colon)
    - ``NEEDS-HUMAN item by design. No external dependency was missing: `python3.13` was.``
  - **Not an item — the name says there is none:** `…: none`, `…: None.`, `… — none`, `…: n/a`, `…: none — every tool was present`, `… (none)`, `… none`.
  - **Still an item:**
    - `NEEDS-HUMAN external dependency: protoc — cannot compile the stubs` (the documented form), also bulleted, in any case, and without the ` — <what it blocks>` part
    - `-- NEEDS-HUMAN external dependency: protoc`, `-**NEEDS-HUMAN external dependency:** protoc` (prefixes read today)
    - `**NEEDS-HUMAN external dependency:** qemu — no image to boot`
    - `- **NEEDS-HUMAN external dependency:** qemu — no image to boot`, `+ NEEDS-HUMAN external dependency: qemu`, `__NEEDS-HUMAN external dependency:__ qemu` (new: today the bullet before bold, the `+` and the `__` hide the marker, so a named dependency is lost)
    - `NEEDS-HUMAN external dependency — protoc (not installed)`
    - `NEEDS-HUMAN — external dependency — protoc`
    - `NEEDS-HUMAN external dependency -- protoc`
    - `NEEDS-HUMAN external dependency (protoc): no compiler`, `… (protoc)`, `… (protoc) blocks the stubs`, `… (sdk:)`
    - ``NEEDS-HUMAN external dependency `protoc` — no compiler``, ``… `sdk:` ``, ``… `_none_` ``
    - `NEEDS-HUMAN external dependency protoc`, `… protoc — not installed`, `… protoc (not installed)`, `… n_one`
    - `NEEDS-HUMAN external dependency. A real external dependency: protoc — missing` (the second occurrence names it)
    - `NEEDS-HUMAN external dependency: none of the runners has KVM — the VM test is skipped` ("none" is only the first word of the value)
  - **Known cost, accepted — a false row stays, and costs one tick:** an empty marker with nothing below it, or with `none` on the next line; a wrapped sentence that happens to have one of the four forms (`NEEDS-HUMAN external dependency — everything is in the tree.`, `… remains` at the end of a line, `NEEDS-HUMAN external dependency-free build, nothing missing.`); a longer way of saying none (`…: (none)`, `…: none, all present`). None of these is a finding against the patch.
  - **Known cost, accepted by the human (2026-12-22) — a malformed declaration is dropped:** a bare name that runs on into a colon or more words (`NEEDS-HUMAN external dependency protoc: no compiler`, `… protoc is missing`). It has the shape of the prose lines above (`remains: …`, `was missing`), and the builder's role file says to match the marker exactly.
  - **Fail-closed rule.** A line in one of the lists has the verdict of its list. The rule decides every other marker line. Where the rule can still be read two ways, such a line is an item, as today: a false row costs one tick, a dropped declaration hides a gap.
- **Repro instruction:** From `template/` with `PYTHONPATH=src`: `assemble._declared_external_deps("done. No\nNEEDS-HUMAN external dependency.")` returns `["external dependency."]`, and `assemble._declared_external_deps("NEEDS-HUMAN external dependency: none")` returns `["external dependency: none"]`.
- **External dependencies:** none
- **Test file:** template/tests/test_dependency_marker_prose.py (new). `test_external_dependency_section6.py`, `test_builder_dependency_halt.py` and `test_evidence_provenance.py` must stay green unchanged.
- **Citations expected:** Do must cite path:line on the target branch for every change. Do MAY open `iteration-v4/patch.diff` in this bundle and reuse its one-line rule: `_names_external_dep` without its `value_below` parameter, the regexes that function uses, the marker match in the loop, and the test's `PROSE`, `NONE`, `NAMED` and `Section6` parts. The review found no bug in that rule. `_BLOCK_RE`, `_heading_lines`, any look at the lines around the marker, and the tests for those must not return.
- **Prior-art check (triage cycles):** By path, re-run 2026-12-23 (`docs/INTEGRATION.md` §5), `origin/main` still `3047b92`. Merged: only `2da08d9` (#250, the parser) and `6f32bd5` (#341, the halt) touched `_declared_external_deps`. Closed-unmerged PRs touching `assemble.py`, `dependency_halt.py` or `docs/04-do.md`: 1088, 983, 975, 967, 600, 599, 598; none of their diffs mentions the parser. The new test path has no history. Open PRs 1254 and 1256 touch none of these files. Two earlier rules were rejected at sign-off, never published, and must not return: requiring ` — <what it blocks>` after a dash (#642, attempt 4; it dropped real declarations), and deciding an empty marker from the lines below it (this issue, attempt 4).
- **Supersedes:** the body of #1252, in three places. Its "Not an item — a separator with no value" list (`NEEDS-HUMAN external dependency:`, `**NEEDS-HUMAN external dependency:**`, `NEEDS-HUMAN external dependency —`): these lines now stay items. And its rule that prose is anything but "a separator … nor a parenthesis that a separator follows": a parenthesis, a code span or one bare word now names a dependency on its own. And its "Matching stays bullet- and case-insensitive": the prefix is now wider, as **Cases** says. The empty-marker ruling is in `iteration-v4/SUMMARY.md` §9 (2026-12-22). All three are recorded in a comment on #1252 (https://github.com/eduralph/pdca-harness/issues/1252#issuecomment-7977190359).
- **Disposition hint:** likely-fix

## What the earlier attempts settled

Four attempts were built and none was published. Rounds 1 to 3 went mostly into one question: is the line below an empty marker a heading? Attempt 4 answered it with about 65 lines of hand-written Markdown parsing and was still wrong in two reproduced cases. The human rejected that part on 2026-12-22 and kept the one-line rule. So a finding that an empty marker opens a false §6 row describes behaviour this brief asks for.

## Plan-review response (2026-12-23)

Plan-review response: prefix before `NEEDS-HUMAN` — revised. **Cases** now gives the exact prefix set, and two prefixes read today are in the "Still an item" list.

Plan-review response: hidden second change — revised. **Defect** and **Scope** now name the wider prefix as intended. It stays in this slice because it is the same line match in the same function. The prefixes left out are block structure (a quote, a heading, a checkbox), not a plain bullet or emphasis.

Plan-review response: form 4 — revised. It now needs a space before the word, and a listed line always has its list's verdict, so `external dependency.` is not an item.

Plan-review response: reuse of `iteration-v4/patch.diff` — the brief stands. The rule was run again at this Plan with `value_below` and `_heading_lines` removed: every listed line gives its listed result, and the three empty markers stay items with each of the five things below them.

Plan-review response: comment on #1252 — done. Posted 2026-12-23 (https://github.com/eduralph/pdca-harness/issues/1252#issuecomment-7977190359); it records all three departures.

Plan-review response: `Conflicts with` — the brief stands. #1253 is open, is the deferred-gate-row half of the #642 split, and is the sibling in `split-lineage.json`. #710 is open and has a bundle here.

## Iteration 5 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 4): rebuilding for the implementation-level findings — C5 Causal adequacy — Preserve literal names in the code-span form. I ran both readers with `` NEEDS-HUMAN external dependency `external dependency scanner CLI` `` and both returned `[]`, hiding a valid declaration from §6 and Do exit (`brief.md:23`, `template/src/pdca_harness/assemble.py:1092`, `template/src/pdca_harness/dependency_halt.py:87`).. Deferred, not addressed here: 7 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Full previous attempt preserved in `iteration-v5/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 6 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 5): rebuilding for the implementation-level findings — T2 host CI parity: target docs-check.yml on the pushed tree FAILED (gating) — host CI parity on the patched tree — docs lint clean, site render + link audit FAILED (rc 1). Deferred, not addressed here: 6 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Failing gate: T2 shape: docs lint + site render link audit (advisory) — docs lint clean, site render + link audit FAILED (rc 1)
- Failing gate: T2 host CI parity: target docs-check.yml on the pushed tree — host CI parity on the patched tree — docs lint clean, site render + link audit FAILED (rc 1)
- Full previous attempt preserved in `iteration-v6/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 8 — carry-forward (from the previous attempt)
- Sign-off rationale: Keep the current patch (preserved in the latest iteration-vN/patch.diff) and change only what C5 needs. Do not redesign the rule. - Defect: _DEP_NONE_RE in assemble.py accepts stray backticks and a second period, so these lines are dropped by both readers. They must be items: NEEDS-HUMAN external dependency `none`` tool` NEEDS-HUMAN external dependency: `none`` — helper` NEEDS-HUMAN external dependency: none.. - Direction, tried at sign-off: when the name opens with a run of backticks, the closing run must have the same length and no further backtick after it; without an opening run, allow at most one final period. This passed the four related suites. - Add the three lines to NAMED in the test. Every line already in the test keeps its verdict.
- Sign-off session carry-forward (captured live, before §9 flattened it):
  Keep the current patch (preserved in the latest iteration-vN/patch.diff) and change only what C5 needs. Do not redesign the rule.
  - Defect: _DEP_NONE_RE in assemble.py accepts stray backticks and a second period, so these lines are dropped by both readers. They must be items:
    NEEDS-HUMAN external dependency `none`` tool`
    NEEDS-HUMAN external dependency: `none`` — helper`
    NEEDS-HUMAN external dependency: none..
  - Direction, tried at sign-off: when the name opens with a run of backticks, the closing run must have the same length and no further backtick after it; without an opening run, allow at most one final period. This passed the four related suites.
  - Add the three lines to NAMED in the test. Every line already in the test keeps its verdict.
- Full previous attempt preserved in `iteration-v8/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).
