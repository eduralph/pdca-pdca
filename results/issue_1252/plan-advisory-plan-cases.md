# Plan advisory — plan cases (coverage) — bundle `dependency-marker-needs-a-dependency` (#1252)

Grounded on `$PDCA_TARGET` @ `3047b92` (`origin/main`, the same commit the brief measured). `sources/` is empty and `notes.json` has no comments, so there was no thread to check beyond the issue body. The brief's Supersedes section already lists every place it departs from that body.

I went through these inputs and their states:
- **the text after the words**: the four forms, separator plus nothing (empty marker), prose, the value being none or n/a, a second occurrence of the words
- **what comes before `NEEDS-HUMAN`**: nothing, a bullet, emphasis, the excluded prefixes
- **case and emphasis**
- **the consumers**: the §6 row at `assemble.py:439-441`, and the halt's name cut plus resolve at `dependency_halt.py:87-91` and `:159-167`
- **the existing tests' marker lines**: `test_external_dependency_section6.py:64,87`, `test_builder_dependency_halt.py:39,261-269`, `test_autoiterate.py:416,697,779`, `test_evidence_provenance.py:498`

The four-form rule decides every one of those test lines as an item, as they are today. The "none" and empty-marker cells are covered. The brief states a default rule ("Fail-closed rule … the line is an item, as today"). It also writes down the accepted costs, which would otherwise keep coming back as findings. One dimension is left partly open:

- NEEDS-HUMAN — **What may come before `NEEDS-HUMAN`: the default rule gives two answers here, and the cases list only part of what today accepts.**
  - **What today accepts.** Today the prefix is `line.strip().lstrip("-*").strip()` (`template/src/pdca_harness/assemble.py:1084`). That strips any run of `-` and `*`, so `-- NEEDS-HUMAN …`, `*- NEEDS-HUMAN …`, `-**NEEDS-HUMAN …` and `***NEEDS-HUMAN …` are all items today when the rest names a dependency.
  - **What the brief says.** The brief only says "A bullet (`-`, `*`, `+`) and emphasis (`*`, `_`) before `NEEDS-HUMAN` do not hide the marker". Its "Still an item" list only tests `-`, `- **`, `+` and `__`. A Do that writes the natural regex (one optional bullet, then emphasis) drops those today-items. No leg of (b) would turn red, and the Invariant ("a dependency named in any of the four forms … is never dropped") would quietly fail.
  - **Prefixes no list mentions.** Some prefixes today does not read and the brief neither lists as read nor puts out of scope: `- [x]` (only `- [ ]` is out of scope), a `|` table cell, a leading backtick (`` `NEEDS-HUMAN external dependency: protoc` ``), a `•` bullet. For these the default rule says both "item" and "as today", and the two disagree: today these lines are not read.
  - **Suggested fix.** Add one sentence: "the prefix accepted is today's (any run of `-`/`*` plus whitespace) widened by `+` and `_`, and nothing else." Optionally add one `--`/`-**` line to the "Still an item" list. That settles both sub-cells without Do inventing a prefix policy.

The cells below are covered and need nothing. I list them so the next reviewer does not raise them again:
- **Halt names for the new prefix forms.** `_AFTER_MARKER_RE` (`dependency_halt.py:72`) followed by `.strip("`'\"")` (`:90`) leaves a stray `**`/`__` in the name of the new prefix forms (`- **…:** qemu` gives `** qemu`). `_resolve` then finds no row, the verdict is UNCONFIRMED, and the full Check runs. That fails safe, and the brief puts it out of scope as name extraction and stray `**`.
- **Duplicate rows.** Dedup is on the item text (`assemble.py:1086-1088`), so one dependency declared once bold and once plain gives two rows. That is part of "the text of an item that is still returned", which is out of scope.
- **Fenced lines and quoted templates.** A marker inside a code fence, or the builder quoting the template line `<dependency> — …` from `builder.md.jinja:116`, is decided from its own line alone and is an item, as today. The brief covers this explicitly ("reading any line other than the marker line" is out of scope).

<!-- pdca:leaf-complete -->
