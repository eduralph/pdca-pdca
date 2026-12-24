# Brief — issue 1006 / operator-allow-read-checked-against-read-denies

> The Plan artifact (docs 02 §PLAN). Human-authored. Do reads ONLY this file.
> The field labels below are parsed by the driver — keep the `- **Label:** value`
> shape. Paths are in eduralph/pdca-harness, read at `main` @ `3047b92`.

- **Slug:** operator-allow-read-checked-against-read-denies
- **Defect:** A confined claude Check leaf's seed carries an operator `allowRead` that reaches into a location the harness denies. `_carry_operator_denies` (`template/src/pdca_harness/leaf_confine.py:842-856`) hands `_operator_denies` only the harness's sandbox list, `filesystem["denyRead"]` (`:847`), and that is all the allow is compared with (`:814-815`). The harness's Read-tool denies in `permissions.deny` are never consulted. One of them, `_PROC_READ_DENY = "Read(//proc/**)"` (`:233`, added at `:671`), is deliberately not in `denyRead` (`:227-232`). So an operator whose own `~/.claude/settings.json` has `denyRead: ["/proc"]` and `allowRead: ["/proc/self"]` gets that allow in the seed. Reproduced at Plan on `3047b92`: `/proc`, `/proc/self`, `/proc/1` (written `/srv/ro/../../proc/1`) and a home link to `/proc` were all carried.
- **Success criterion:** In the new test file, on a fake home with an operator `settings.json`, the seed a confined claude leaf gets satisfies all of these, at both spawn sites (reviewer and advisory):
  - (a) None of these `allowRead` entries is carried, each tested alone with the operator `denyRead` named here (an allow outside the operator's own deny is dropped today for another reason, and would prove nothing): `/proc`, `/proc/self` and `/srv/ro/../../proc/1`, each under `denyRead: ["/proc"]`; and `~/p/self`, where `~/p` is a symlink to `/proc`, under `denyRead: ["~"]`. Each dropped entry is named on stderr in the existing "NOT carried" line.
  - (b) The rule is general, not a `/proc` special case. The cell wraps `leaf_confine._deny_credentials` so that, after the real one, `permissions.deny` holds one more harness rule that is NOT `_PROC_READ_DENY` and is not in `denyRead`. With `Read(//srv/harness-only/**)` added and the operator's `denyRead: ["/srv"]`, the allows `/srv/harness-only` and `/srv/harness-only/x` are dropped. With the file rule `Read(//srv/harness-only)` instead, the allow `/srv` (above it) is dropped. A fix that reads only the `/proc` constant fails here.
  - (c) An allow that reaches nothing the harness denies (`/srv/ro/pub` under the operator's own `/srv/ro` deny) is still carried, in a seed that holds the config dir's wildcard rules (every seed does).
  - (d) In that same seed, every harness `Read(...)` rule with a `*` before its closing `/**` lies under a harness `denyRead` entry. This is why (c) and the wildcard case below can both hold; a later change that breaks it must turn a test red.

  Every cell of (a) and (b) fails on the unpatched tree, each on its own; (c) and (d) pass on both and guard against over-dropping and under-dropping.
- **Falsifiability:** RED is reachable offline on the C4 gate's tree (`engine/scripts/run-verify.sh`, which runs `template/tests/*.py` with `PYTHONPATH=src`). No sandbox, `claude` binary or network is needed: the assertion is on the seed's JSON. Each cell of (a) and (b) was seen RED at Plan, one at a time, by calling `_carry_operator_denies(_deny_credentials({}))` on `3047b92`; (c) and (d) held. Because each (a) cell is carried today on the same host, its links do resolve there, so its green can only come from the new comparison and not from `_resolves`. The (a) cells skip off Linux; (b)–(d) need no `/proc` and always run.
- **Invariant to restore:** An operator exception is carried into a confined leaf's seed only when it gives back nothing the harness denies by ANY channel it writes, sandbox `denyRead` or Read-tool rule. Source (internal): the seed's own contract in `docs/05-check.md:1101-1108` ("reaches nothing the harness denies") and the `_operator_denies` docstring (`leaf_confine.py:765-768`).
- **Repo + branch target:** eduralph/pdca-harness @ main
- **Conflicts with:** 710, 981
- **Ordering note:** 981 also edits `leaf_confine.py` and docs 05; 710 edits docs 05. This one is small, so it should land first. The defect is also on `release/0.60` (in `leaves.py` there, `:8748`, before the #1196 move); architecture §2.2 ships fixes for the latest release from its branch, so a backport is a separate decision for the human.
- **Surfaces:** data
- **Difficulty:** low
- **Scope:** The comparison that decides whether an operator `allowRead` is carried, so that it covers the whole of the harness's own read-deny policy, plus the sentence in docs 05. / out of scope: adding `/proc` to `denyRead` (the comment at `leaf_confine.py:227-232` leaves that open on purpose: it may break toolchains); which operator denies are carried; comparing an allow with the operator's OWN `Read(...)` rules; codex and gemini leaves (#981, #982). The claude builder's seed goes through the same function (`leaves.py:4422`), so it gets the stricter carry too. That is accepted and nothing new is asserted for it, but its existing tests stay green; the denies the builder adds AFTER the carry (`leaves.py:4426-4427`) are still not compared, as today. The plan review's seed (`leaf_confine.py:1320`) carries no operator entry and is unaffected.
- **Cases:** For one operator `allowRead` entry:
  - under, at or above a path a harness Read-tool deny names → dropped, named on stderr (a, b);
  - the same reached by `..` or a symlink → dropped (a);
  - under a harness `denyRead` path → dropped, as today (existing test must stay green);
  - pattern, NUL, unresolvable link, outside the operator's own `denyRead` → dropped, as today;
  - clear of every harness deny → carried (c);
  - *What is compared* — every `Read(...)` rule the harness itself wrote into `permissions.deny`, and nothing else there: an `Edit(...)` or `Bash(...)` deny never drops an allow. A rule stands for its path up to the first component that holds a `*`: `Read(//abs/**)` and `Read(//abs)` both stand for `/abs`. A `?` keeps its meaning (`_reaches`, `:365`).
  - a harness Read rule with a `*` inside its path (the CLI config dir's `projects/*/*.jsonl` shapes, `:268`) → compared the same way, by its `projects` directory. This drops nothing more than today, because that directory is already under a `denyRead` entry (d). It is not a case of "cannot tell".
  - **Fail-closed rule for anything not listed:** if the harness cannot tell that an allow is clear of its own denies, the allow is not carried, and stderr names it.
- **Repro instruction:** From `template/`, `PYTHONPATH=src python3`: make a temp home whose `.claude/settings.json` holds `denyRead: ["/proc"]` and `allowRead: ["/proc", "/proc/self"]`; patch `leaf_confine._credential_homes` to return it; print `_carry_operator_denies(_deny_credentials({}))["sandbox"]["filesystem"].get("allowRead")`. Today it prints the `/proc` entries.
- **External dependencies:** none
- **Test file:** template/tests/test_operator_allow_read_carry.py (new). The existing cell `test_a_confined_leaf_carries_the_operators_own_read_denies` (`template/tests/test_driver_slice.py:2446`) must stay green unchanged.
- **Citations expected:** Do must cite path:line on the target branch for every change. The fixture shape to mirror is that existing cell (`test_driver_slice.py:2446-2509`), which Do may open.
- **Prior-art check (triage cycles):** By path, at Plan: `leaf_confine.py` has one commit on `main` (`fffcc0c`, the #1196 move); the logic came from #936. No open PR exists. Closed-unmerged PRs touching `leaves.py`/`doctor.py`/`families.py`: 1088, 983, 975, 967, 600, 599, 598. None is about operator allows.
- **Supersedes:** none
- **Disposition hint:** likely-fix

## Plan-review response (one pass, #301)

- **Plan-review response:** Revised for every finding of both reviews: the anchoring deny is named per cell, (b) uses a rule other than `_PROC_READ_DENY`, the wildcard and rule-shape readings are settled, (d) pins the wildcard assumption, and the builder's shared path and the Linux skip are stated.
- **Plan-review response:** One claim does not hold: the plan-advisory seed does not go through `_carry_operator_denies`. It is built by `_seed_plan_sandbox_settings` (`leaves.py:7564`), which carries no operator entry.

## STOP discipline

Draft only until Check sign-off. Pushing to a feature/draft branch and opening a
draft PR MAY happen during the cycle (useful for CI feedback). The PR MUST NOT be
marked ready before sign-off accepts.

## Iteration 1 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 1): rebuilding for the implementation-level findings — C5 Causal adequacy — Make the comparison account for generated Read rules containing a line break. The harness formatter preserves the line break and the new parser returns no comparison path for that rule, leaving its coverage out of the allow decision (`template/src/pdca_harness/leaf_confine.py:293`, `template/src/pdca_harness/leaf_confine.py:312`, `template/src/pdca_harness/leaf_confine.py:853`).. Deferred, not addressed here: 7 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Full previous attempt preserved in `iteration-v1/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).
