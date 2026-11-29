# Advisory code review — issue 837 (split children carry parent prerequisites)

Lens: bugs the patch introduces, plus reuse / simplification / efficiency. Advisory only.
All gates in check-gates.json pass (C4 red→green, T3 suite 2972 OK). The token
classification, strict-field refusal, preflight-before-filing path and read-back all hold
up on reading and on a scratch probe. One real defect and three small cleanups:

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/split.py:1008-1019` (`_write_child_brief`): a child with a `<placeholder>` line above its real line gets TWO `Depends on` lines with different values, not the one line criterion (4) asks for. `rewrite_ordering` first maps the real line (`child-1` → `601`), then the writer replaces the first unfenced line (the placeholder) with the computed value and stops. Probe on the patched tree: parent `Depends on: 932`, child-2 `- **Depends on:** <id>` above `- **Depends on:** child-1` → written brief `- **Depends on:** 601, 932\n- **Depends on:** 601\n`. The scheduler reads the first line, so read-back passes and scheduling is right, but the leftover `601`-only line is stale content that disagrees with the real value, and any later reader or hand edit that picks the second line gets the wrong edges. Fix: when the replaced line was a placeholder, drop the later unfenced line that held `child.value(field)` (or every other unfenced line of the field). The test at `template/tests/test_split.py:2389-2393` misses this: it checks only `brief.depends_on`, not that the field appears on one line, unlike the first half of the same test.
- `template/src/pdca_harness/split.py:413-414` and `:648`: `preflight` now stages every child twice: once in `_check_staged_ordering` and again in `_emit_convergence_report` → `_staged_estimates`, which calls `materialise` without `prereqs`. So `materialise:1052-1053` runs `_parent_plan` + `_parent_prereqs` a second time. It's correct but wasteful. Passing `prereqs` through to `_staged_estimates` (or scoring the convergence report from the tree `_check_staged_ordering` already wrote) would read the parent once per preflight, as `accept` already does.
- `template/src/pdca_harness/split.py:103-114` (`_scheduler_value`): this works out the alias label with `re.sub(r"\W+", "_", label)`, a guess at the spelling `brief.py` hard-codes (`depends_on`, `depends_on_merged`, `conflicts_with`, `stacks_on`). It matches all four today. But `_reader` (`:93-101`) already keeps an explicit field→reader table, so a matching field→(label, alias) table there is simpler and can't drift if `brief.py` ever adds a third spelling.
- `template/src/pdca_harness/split.py:1001-1004`: a child's own entries are not deduplicated (`child-1, child-1` → `601, 601`; `932, 932` → `932, 932`), while the parent's are (`:563`). Read-back still passes because `_id_list` doesn't dedupe either, so this is cosmetic. Either dedupe with `dict.fromkeys` when building `want`, or refuse a repeated entry in `_entries` like the empty-entry case. No scheduling effect.

No other correctness issues found. Checks that came back clean:
- `_cycles` still ignores outside ids (`:293`, `if dep in deps`).
- `_carry_notes` calls `_entries` without `parent_id` (`:1380`), which is safe because validation already ran.
- The `_unfenced` and `splitlines` indexes line up in the writer.
- The plain case stays byte-identical, including the trailing blank line.
- The filing-path test drives `cli._split` with `file_children` mocked, as the brief requires.

<!-- pdca:leaf-complete -->
