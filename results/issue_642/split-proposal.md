<!-- pdca:split-proposal v1 -->
# Split proposal — issue 642

## Why this slice is oversized

Four attempts were built. Every round's review found another defect in what a §6 tick
clears, while the other two faults sat finished behind it. The human's sign-off on
2026-12-22 asked for a split along the seams the sizer named. Two of them are children here:

1. the parser that turns a build-notes line into a declared dependency (no ledger, no ticks);
2. a deferred gate row that outlives its gate's failure.

The third, one §6 row for a question worded several ways, is NOT a child. The human decided at
this Plan to hand it to #712 (records and §6 evidence contract, moved to milestone 0.61.0 on
2026-12-17), which gives each §6 row an id and retires findings by id. Building it before that
would add text matching that #712 removes. The requirement is recorded in a comment on #712.

## Wave sketch

child-1 and child-2 do not need each other's outcome, but both edit `assemble.py`, so they are
declared as a conflict and never share a wave.

<!-- pdca:child child-1 -->
# §6: prose and "none" lines in build notes are read as a declared external dependency

- **Slug:** dependency-marker-needs-a-dependency
- **Defect:** `assemble._declared_external_deps` (`template/src/pdca_harness/assemble.py:1070-1091`) takes every build-notes line that starts with `NEEDS-HUMAN` and contains "external dependency" anywhere. A sentence that wraps just before those words ("…there is no" / "NEEDS-HUMAN external dependency.") becomes the open §6 item "external dependency.", and `NEEDS-HUMAN external dependency: none` becomes one too. `dependency_halt.declared_dependencies` (`dependency_halt.py:76-96`) reads the same parser, so the Do-exit adjudication sees the same false declarations. Fault 2 of #642.
- **Success criterion:** In `template/tests/test_dependency_marker_prose.py`:
  - (a) `assemble._declared_external_deps` returns `[]` for each line in the "not an item" list under **Cases**, and `dependency_halt.declared_dependencies` returns `[]` for it as well.
  - (b) For each line in the "still an item" list, both functions return exactly what they return today: the same item text and the same dependency name.
  - (c) Through `assemble.assemble_summary`, a build-notes file holding all the "not an item" lines and one documented declaration puts exactly one dependency row in §6, the declared one.

  (a) and (c) fail on the unpatched tree; (b) guards the fix.
- **Falsifiability:** RED is reachable offline on the C4 gate (`engine/scripts/run-verify.sh`, `template/tests/*.py`). At Plan, on `main` @ `3047b92`, every "not an item" line below returned an item from `_declared_external_deps`, and every "still an item" line did too.
- **Invariant to restore:** §6 and the dependency halt list a dependency only when the builder named one, and a dependency the builder did name is never dropped. Both read one parser (`dependency_halt.py:79-82`), and that must stay so.
- **Repo + branch target:** eduralph/pdca-harness @ main
- **Conflicts with:** child-2
- **Ordering note:** Shares no outcome with the other half of the #642 split (the deferred gate row); both edit `assemble.py`.
- **Surfaces:** data
- **Difficulty:** low
- **Scope:** Which build-notes lines count as a declared external dependency, plus one sentence in `docs/04-do.md` (the paragraph at `:289-300`) saying that a line which names no dependency, or says `none` or `n/a`, declares nothing. / out of scope: the marker's wording in `template/agents/builder.md.jinja`; the text of an item that is still returned (stray `**` included); how `declared_dependencies` cuts the name out of an item; the plural "external dependencies", which is not read today; everything about the deferred ledger; #606 and #607.
- **Cases:** Matching stays bullet- and case-insensitive. "The words" are `external dependency`; `*`, `_`, a backtick and spaces around them are emphasis and carry no meaning.
  - **Not an item — nothing but prose after the words.** What follows the words is neither a separator (`:`, `—`, `–`, `--`, `-`) nor a parenthesis that a separator follows:
    - `NEEDS-HUMAN external dependency.`
    - `**NEEDS-HUMAN external dependency.**`
    - `NEEDS-HUMAN external dependency. The off-Check run needs a cluster.`
    - `NEEDS-HUMAN external dependency** here. The code encodes that routing.`
    - ``NEEDS-HUMAN external dependency remains: `cargo-machete` was the only tool gap.`` (a colon later in the sentence is not the separator)
    - ``NEEDS-HUMAN item by design. No external dependency was missing: `python3.13` was.``
  - **Not an item — a separator with no value:** `NEEDS-HUMAN external dependency:`, `**NEEDS-HUMAN external dependency:**`, `NEEDS-HUMAN external dependency —`.
  - **Not an item — the value says there is none.** The value, up to its first ` — ` (or ` – `, ` -- `, ` - `), is `none` or `n/a`, in any case, with or without a final period: `…: none`, `…: None.`, `… — none`, `…: n/a`, `…: none — every tool was present`.
  - **Still an item:**
    - `NEEDS-HUMAN external dependency: protoc — cannot compile the stubs` (the documented form), also bulleted, in any case, and without the ` — <what it blocks>` part
    - `**NEEDS-HUMAN external dependency:** qemu — no image to boot`
    - `NEEDS-HUMAN external dependency — protoc (not installed)`
    - `NEEDS-HUMAN — external dependency — protoc`
    - `NEEDS-HUMAN external dependency -- protoc`
    - `NEEDS-HUMAN external dependency (protoc): no compiler`
    - `NEEDS-HUMAN external dependency: none of the runners has KVM — the VM test is skipped` ("none" is only the first word of the value)
  - **Known cost, accepted:** a wrapped sentence that goes on with a separator (`NEEDS-HUMAN external dependency — everything is in the tree.`) stays an item. It cannot be told apart from `— protoc (not installed)`, and a false row costs one tick while a dropped declaration hides a gap.
  - **Fail-closed rule for anything not listed:** the line is an item, as today.
- **Repro instruction:** From `template/` with `PYTHONPATH=src`: `assemble._declared_external_deps("done. No\nNEEDS-HUMAN external dependency.")` returns `["external dependency."]`, and `assemble._declared_external_deps("NEEDS-HUMAN external dependency: none")` returns `["external dependency: none"]`.
- **External dependencies:** none
- **Test file:** template/tests/test_dependency_marker_prose.py (new). `test_external_dependency_section6.py`, `test_builder_dependency_halt.py` and `test_evidence_provenance.py` must stay green unchanged.
- **Citations expected:** Do must cite path:line on the target branch for every change.
- **Prior-art check (triage cycles):** By path, re-run at this Plan. Merged on `main`: the parser came with #250, the halt with `6f32bd5` (#341). Closed-unmerged PRs touching `assemble.py`, `autoiterate.py` or `dependency_halt.py`: 983, 975, 967, 600, 599, 598; none touches `dependency_halt.py` or this parser. No PR is open. The four attempts on #642 were never published. The fourth required ` — <what it blocks>` after a dash separator; that dropped real declarations, was rejected at sign-off, and must not return.
- **Supersedes:** none. The parser's docstring describes today's match and is updated with it.
- **Disposition hint:** likely-fix
<!-- pdca:end child-1 -->

<!-- pdca:child child-2 -->
# §6: a deferred gate row is shown again after its gate has passed

- **Slug:** deferred-gate-row-settled-by-a-clean-pass
- **Defect:** A gate finding that an auto-iterate round deferred stays in `deferred-findings.json` and is copied into every later §6, although that gate passes cleanly in the current round. `assemble._deferred_needs_human` (`template/src/pdca_harness/assemble.py:671-700`) drops an entry only when its text equals a fresh row or a cleared Plan finding; it never looks at this round's gates. The human then clears, or is blocked by, a failure that is gone. Fault 1 of #642. Since #409 a gate that could not run is no longer deferred, so what is written today is the `FLAKY` row and the `FAILED (gating)` row of a gate with no known element; ledgers written before #409 also hold `unverifiable` rows.
- **Success criterion:** In `template/tests/test_deferred_gate_rows.py`, on a bundle with a ledger:
  - (a) Through `assemble.assemble_summary`, a ledger entry that reads `<check> FLAKY — …`, `<check> FAILED (gating) — …` or `<check> unverifiable — …` is NOT in §6 when this round's `check-gates.json` has at least one row with that exact `check` and EVERY such row has `result` `pass` and is not `flaky`. It IS in §6 when there is no such row, or when any of them is anything else.
  - (b) Hiding does not touch the ledger file. When a later round's gate is not clean, the entry is in §6 again.
  - (c) At an iterate (`driver.advance` on an `iterate-do` and on an `iterate-plan`), no tick retires a hidden entry: not a tick whose text equals the hidden entry word for word, not an edited tick that resembles it, and not a tick on another row. The tick on another, visible entry still retires that one.
  - (d) With no ledger, or with a ledger holding no gate row, §6 is byte-identical to today's.

  (a) and the word-for-word leg of (c) fail on the unpatched tree; (b) and (d) guard the fix.
- **Falsifiability:** RED is reachable offline on the C4 gate (`engine/scripts/run-verify.sh`, `template/tests/*.py`). At Plan, on `main` @ `3047b92`, a ledger `C4 verify FLAKY — …` beside a clean `pass` row for `C4 verify` came back from `_deferred_needs_human`, and a §6 tick with that entry's exact text removed it from the ledger.
- **Invariant to restore:** A §6 row about a gate describes that gate as it stands this round, and nothing a human has not cleared leaves the ledger. What §6 shows and what a tick may retire come from one shared decision about which entries are hidden; two readings that disagree is what #335 was. Source (internal): the `autoiterate.py` module docstring ("It defers, it does not drop"); ADR-0004.
- **Repo + branch target:** eduralph/pdca-harness @ main
- **Conflicts with:** child-1
- **Ordering note:** Shares no outcome with the other half of the #642 split (the dependency-marker parser), which edits another function of `assemble.py`.
- **Surfaces:** data
- **Difficulty:** medium
- **Scope:** Which deferred gate rows §6 shows, and that a tick never retires one it did not show (`autoiterate.retire_cleared`, `autoiterate.py:351-431`, and its call site `driver.py:375-376`); plus the deferred-findings paragraphs in `docs/07-crosscutting.md:479-516`, for this behaviour only, and one sentence in `docs/design/architecture/08-crosscutting-concepts.md` §8.4 saying that a deferred gate row is not listed while that gate passes cleanly. / out of scope: one row for a question worded several ways, and any row id or new record format (#712); which findings are deferred (`autoiterate.deferrable`, `defer`); the ledger's file format; removing an entry from the ledger because its gate passed; how gates are run or recorded.
- **Cases:**
  - *This round's rows with that exact `check`* — all `pass` and none `flaky` → hidden. Any `fail`, `unverifiable`, `pending`, `deferred`, `none`, `pass` + `flaky`, or a row without a `result` → shown. No row with that `check` (gate renamed or removed) → shown. `check` is not unique (two gates may share a tier and label), hence EVERY row.
  - *An entry that could name two gates* (one gate's `check` contains another's name and a form word) → hidden only when all of them are clean.
  - *Who wrote the text* → not told apart. The ledger holds plain text, so an advisory bullet that repeats a gate row's opening word for word is treated like that row.
  - *The gate is not clean and this round's own row has the same text* → shown once, as today.
  - *A tick equal to a hidden entry's text* → retires nothing. §6 did not show that row, so the tick is not consent for it. This includes a SUMMARY an older harness assembled, where the row was visible: the entry stays in the ledger, hidden while the gate is clean, and at worst the human ticks it once more if the gate goes bad.
  - *An edited tick that could be an edit of a hidden entry* → the hidden entry counts as a possible match and is never the one retired, exactly as `retire_cleared` already treats this round's own (`fresh`) rows. So it retires nothing when the hidden entry is its only match, or when it matches a visible entry too.
  - *The gate was re-run between assembly and the iterate* → hidden is decided from `check-gates.json` as it is at the iterate. An entry that was shown and ticked but is hidden by then is not retired.
  - *`check-gates.json` missing or unreadable at the iterate* → nothing is hidden and nothing breaks: the iterate goes on, and any failure leaves the ledger as it was (the existing best-effort rule in `driver._retire_cleared_deferrals`).
  - *Ledger unreadable* → as today: one fixed row that blocks accept, and nothing is rewritten.
  - **Fail-closed rule for anything not listed:** the entry is shown as its own open row, and no tick retires an entry unless today's rules already do.
- **Repro instruction:** From `template/` with `PYTHONPATH=src`: write `deferred-findings.json` as `{"items": ["C4 verify FLAKY — first run fail, confirm re-run pass; recorded pass"]}` and a `check-gates.json` whose only row is `{"check": "C4 verify", "result": "pass"}`; `assemble._deferred_needs_human(d, [])` returns the entry.
- **External dependencies:** none
- **Test file:** template/tests/test_deferred_gate_rows.py (new). `template/tests/test_autoiterate.py` (its `retire_cleared` classes from `:1129`) and `test_signoff_verbatim.py` must stay green.
- **Citations expected:** Do must cite path:line on the target branch for every change. The peer to mirror for (c) is how `retire_cleared` lets a tick match a `fresh` row without ever retiring it (`autoiterate.py:403-431`).
- **Prior-art check (triage cycles):** By path, re-run at this Plan. Merged on `main`: `1bc12a5` (#409) stopped deferring gates that could not run, `37ab2e8` (#605) the decorrelation note, `355b4ee` (#603) cleared Plan findings; this is the part they left. Closed-unmerged PRs on `assemble.py`/`autoiterate.py`: 983, 975, 967, 600, 599, 598; 598 and 599 are earlier publishes of #409 and #371, both since merged. None hides a settled gate row. No PR is open.
- **Supersedes:** The code comment at `assemble.py:431-435`: a flaky row is "NOT no_verdict, because both samples are verdicts on this round's tree, so auto-iterate may defer it (#409)". It is still deferred, but a later clean pass of that gate now settles it in §6. Rewrite the comment in the patch. The human ruled at Plan (#642 split, 2026-12-22) that a bundle may then be accepted without anyone having acknowledged the earlier red run. ADR-0004 stands: no box is ticked, and every row §6 lists still blocks accept.
- **Disposition hint:** likely-fix
<!-- pdca:end child-2 -->
