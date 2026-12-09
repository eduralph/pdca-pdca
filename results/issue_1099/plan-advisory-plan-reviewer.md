Bash was unavailable in this run (`apply-seccomp: write /proc/self/setgroups … Permission denied`); this review used Read, Grep and Glob only.

# Plan advisory — builder-sandbox-gemini-include-directories-widening

- NEEDS-HUMAN — **The tracker record is missing, so the problem statement can't be checked against it.** The cwd has only `brief.md`, `dependency-state.json` and `.claude/`. There is no `notes.json` and no `sources/`. The brief's authority is a ruling held somewhere else: "Split child C of #1032 (Plan ruling 2026-12-09, `sources/rulings.md` in #1032's bundle)". Its gemini-cli citations (`config.ts:124`, `:469-476`, `:717-720`, `resolvePath.ts:10-26`, v0.73.0) are also sourced only from "#1032's sources/rulings.md" (brief line 31). This leaf can check none of it. That includes the Reuse line that points at "#1032's `iteration-v4/patch.diff`". Copy the ruling and the gemini-cli excerpts into this bundle's `sources/`, or a human should confirm them at sign-off.

- NEEDS-HUMAN — **The prerequisite isn't accepted yet, but the falsifiability base needs its accepted result.** `dependency-state.json` lists `"1098": {"exists": true, "state": "PLANNED"}`. Falsifiability (brief line 23) sets `$PDCA_VERIFY_BASE` = "`main` folded with #1031 and sibling A's accepted result". The whole red→green argument rests on "A's reading makes `-s` + clean env confined". On `main` @ target, gemini is in `_SANDBOX_FAMILIES` (`template/src/pdca_harness/leaves.py:3943`), so `_unconfined_why` returns `""` for gemini whether or not `-s` is present (`leaves.py:4088-4094`). With 1098 not yet built, the C4 revert has no defined base. Two further gaps:
  - The brief never says that sibling A *is* #1098. It only says "sibling A" and then "Depends on: 1098".
  - **#1031 is also folded into the verify base**, and "#1031 and sibling A both edit `_builder_launch` / `_unconfined_why`" (line 25). But #1031 is not declared in `Depends on`, and `dependency-state.json` doesn't list it. Either declare #1031 or show that it is already on `main`.

- NEEDS-HUMAN — **The invariant is broader than the success criterion, so the gate can't falsify the invariant.**
  - The invariant (line 8) says: "a gemini-cli builder reads as confined only if it is **not granted anything beyond this Do**".
  - The criterion (line 10) and the Scope (line 27) flag only three categories: a value covering `cfg.root`, another bundle, or the output base.
  - So an operator `--include-directories` that names any of the following is "beyond this Do" under the invariant but has no cell, and whether it prints the line is undefined:
    - the operator's own target checkout (the non-worktree `edit_root`),
    - another lane's worktree,
    - `$HOME`, or `/etc`.
  - This matters because the driver's non-cwd-discovery gemini launch already treats `edit_root` as the confining cwd (`leaves.py:5731-5740`). Granting a *different* checkout is exactly the escape the invariant names.
  - Fix: narrow the invariant to the three categories, or define "covers" as "is not inside this Do's own grants" and add cells for an unrelated path and another worktree.

- NEEDS-HUMAN — **The fail-closed rule has no cell.** Line 22 says "Any value Do cannot classify prints the line (fail-closed)", but none of the five Cells (lines 17-21) and none of the Cases (line 30) exercises an unclassifiable value. Examples would be a bare `--include-directories` with no value, a value starting with `-`, an unexpanded `$VAR`, or an empty comma element `a,,b`. As written, a builder can skip fail-closed and the gate stays green. Add at least one cell.

- NEEDS-HUMAN — **"Covers" is ambiguous for ancestors and for the driver's own grants.** The criterion says "covers `cfg.root`, a bundle other than this Do's own, or the output base beyond this Do's own output directory", but never says whether these trigger the line:
  - a value that is an *ancestor* of `cfg.root`, such as `~` when `HOME` contains the root, or `/`;
  - a value equal to the output base itself.

  That second case also covers this Do's own output directory, which the driver grants (`leaves.py:5739`: `[flag, str(d), flag, str(staging)]`). Also, the HOME-at-temp-dir fixture decides whether `~` alone covers `cfg.root`, and the brief doesn't say which way the fixture is laid out. Pin the semantics as "value is `cfg.root`, or is an ancestor or descendant of it, other than `d`/`staging`", and add a `~`-ancestor cell.

- NEEDS-HUMAN — **The cwd_discovery gemini path is not covered.** The invariant cites only "`_builder_launch`'s non-cwd-discovery return, `leaves.py:5739`". A gemini builder set to `cwd_discovery = true` takes the other branch (`leaves.py:5716-5730`). That branch launches from `staging`, grants only `edit_root`, and is always unconfined. So relative paths resolve against a different workdir there, and the driver's own grants differ. The brief should say whether that branch is out of scope (it already prints the line) so that Do doesn't extend the reading to it.

- NEEDS-HUMAN — **The scope includes a second, unrelated docs deliverable.** Line 27 adds a `docs/04-do.md` note on residuals that this fix doesn't touch: "the bundle grant is kept, temp roots, and a planted workspace `.gemini/settings.json` … that is not read". No gate verifies that note. The settings-file residual is also something the Out-of-scope list (line 29) explicitly excludes from the fix. The note is reasonable, but it is extra review surface with no criterion. Either add a doc-presence check (the existing docs tests grep for phrases, e.g. `test_builder_sandbox_claude.py:1977-1993`) or drop it.

- NEEDS-HUMAN — **The gemini-cli parsing claims are unverified, and the cells depend on them.**
  - The cells assume yargs accepts camel-case `--includeDirectories` and the `=` form.
  - They assume `%userprofile%` expands on Linux. Line 7 lists `~\…` as win32-only but not `%userprofile%`.
  - They assume relative values resolve against the launch cwd. `resolvePath` as summarised only expands `~` and normalises, so relative resolution would happen elsewhere in gemini-cli, and the brief doesn't cite where.

  If any of these is wrong, a cell encodes behaviour gemini-cli doesn't have, and either a false alarm or a gap ships. None of these lines is in this bundle (see the first finding).

> **pdca:** Bash was unavailable to this reviewer. The vendor sandbox could not start on this host, so every Bash call it made failed before running (`apply-seccomp: write /proc/self/setgroups (nested userns is capability-restricted; caller must provide CAP_SYS_ADMIN): Permission denied`) and it ran no commands; this review was delivered without Bash.

<!-- pdca:leaf-complete -->
