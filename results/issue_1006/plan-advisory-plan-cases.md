# Plan cases — issue 1006 / operator-allow-read-checked-against-read-denies

I went through the inputs the criterion reads: the operator `allowRead` entry, the operator `denyRead` anchor, the harness `denyRead`, the harness `permissions.deny` (by rule shape), the seed's consumers and the host OS. I checked each against `eduralph/pdca-harness` @ `3047b92` (`template/src/pdca_harness/leaf_confine.py`, `leaves.py`).

The brief does well on coverage. It has a **Cases** list for the allow entry (under, at or above a rule; reached by `..` or a symlink; under the harness `denyRead`; a pattern, a NUL, a link that cannot be followed or a path outside the operator's own deny; clear of every deny). It also states ONE fail-closed rule: "if the harness cannot tell that an allow is clear of its own denies, the allow is not carried, and stderr names it". That rule exists, so this report does not flag a missing one. Four cells are still left to Do, and the first of them runs into that rule:

- NEEDS-HUMAN — **The fail-closed rule meets the harness's own wildcard Read rules, and the brief does not say which wins.**
  - What the code does today:
    - When `_deny_credentials` builds the seed, it always writes pattern rules into `permissions.deny`, one per config-dir spelling: `Read(/{written}/*/*.jsonl)`, `*/*/subagents/**` and `*/memory/**` (`leaf_confine.py:268`, `:607`).
    - Rule names read off the disk are written with `?` wildcards (`_NAME_UNSAFE`, `:290`).
  - What the brief says:
    - The Cases bullet says these rules are "dropped by that entry [the config dir's `denyRead`] already. Do not weaken this."
    - It does not say what the new comparison itself does with a harness `Read(...)` rule whose path holds `*` or `**`.
  - Why that matters:
    - Read literally, "cannot tell that an allow is clear" applied to a `*` rule drops **every** operator allow whenever a config dir exists, which is always. That turns (c) RED.
    - The opposite choice is to feed `*` to `_meets`/`_reaches` (`:733`, `:365`). Those only know `?` and compare component lengths, so a `*` would be compared as a literal one-character name. That is a silent "clear".
  - What the brief should name: either "a harness Read rule is compared by its path up to the first `*` component", or "pattern rules are skipped because their `denyRead` parent covers them". The second choice holds only if every pattern rule has a `denyRead` parent. Today that is true: `deny()` at `:673-676` and the config-dir loop at `:688-690` write both. A guard test could pin it.

- NEEDS-HUMAN — **The brief does not say which entries of `permissions.deny` count as "the harness's Read-tool denies".**
  - When `_carry_operator_denies` runs (`:842-856`), `policy["permissions"]["deny"]` holds everything `_deny_credentials` wrote. Per its docstring (`:649-650`) and `:707`, that includes rules that were already in the policy (the plan seed's `Edit` denies).
  - Those rules come in three shapes: `Read(//abs/**)` for a directory, `Read(//abs)` for a file (`_read_rule`, `:312-315`), and the pattern rules above.
  - The brief's cells say "a path a harness Read-tool deny names". They do not say:
    - that only `Read(...)` entries are compared (an `Edit(...)` or `Bash(...)` deny must not drop an allow);
    - how the `//` prefix and the `/**` suffix are removed;
    - that a file rule `Read(//abs)` counts as "at or above" for an allow of the parent directory. That case only matters through the "above" leg; the brief's (a) and (b) test only directory rules.
  - These cells are small, but without them Do picks a parse, and the Check reviewer finds the next shape.

- NEEDS-HUMAN — **The seed's consumers: the brief says "both spawn sites (reviewer and advisory)" and "out of scope: the builder's seed", but the code has one shared path.**
  - `_carry_operator_denies` is called from exactly one place: `_seed_sandbox_settings` (`leaf_confine.py:1276`).
  - Two callers reach that function:
    - `_confine_and_seed` (`leaves.py:6267`), which also serves the plan-advisory leaf (`leaf_confine.py:1-2`);
    - the builder seed (`leaves.py:4422`, `confined=True`).
  - So the fix necessarily changes the builder's seed and the plan-advisory seed too. The brief does not say whether that is accepted.
  - The brief also does not say that the builder's own denies, appended **after** the carry (`leaves.py:4426-4427`: bundle, instance root, `instance.deny`), are still not compared with the carried allows. That is a known remaining gap of the same kind as this defect.
  - Suggested wording: "builder and plan-advisory inherit the change through the shared path, nothing is asserted for them, and post-carry builder denies are not compared (keep today's behaviour)".

- NEEDS-HUMAN — **The host OS cell is half said.**
  - Falsifiability says "the cells that use `/proc` need a Linux host". The brief does not say what the new test does on a non-Linux developer host: skip those cells, or fail.
  - It also leaves open one Linux detail. `/proc/self` resolves through `_allow_spellings` → `_spellings_along` (`:740`, `:332-352`) to `/proc/<pid of the test process>`. Some `/proc/<pid>` entries can raise `EACCES`, which `_resolves` (`:748-757`) turns into "not carried". So an `/proc/...` allow can be dropped for the wrong reason (no link that can be followed) and still pass (a).
  - (b) avoids `/proc`, so it does not have this problem. But the brief should say that (a)'s `/proc` cells must be dropped **by the Read-deny comparison** (for example, by asserting they are carried with `_PROC_READ_DENY` patched to an unrelated path). Otherwise a RED→GREEN could come from `_resolves`.

Not flagged because the brief covers them or puts them out of scope: the operator's own `Read(...)` rules, codex and gemini, adding `/proc` to `denyRead`, the operator's NUL entries, patterns and unresolvable links, a `..` fold, an allow above a deny (`_meets` already tests "at, under or above", `:733-737`), and matching case-insensitively (the comparison reuses `_reaches`, which casefolds).
<!-- pdca:leaf-complete -->
