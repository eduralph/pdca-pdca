Bash was unavailable in this run (`apply-seccomp` failed on every command); this review used Read, Grep and Glob only, and nothing was executed.

# Plan cases: stack-refresh-continued-line-onto-current-base

**Inputs enumerated:** line on origin, base vs line, carried bundles, fold passes, git steps, push, re-gate, the dependent's edge, batch shape, dry-run, and the hold text and its recovery.

**Default rule:** stated (brief line 10, "anything not listed drops the refresh with one warning"). It is not a missing-rule finding, but it collides with another cell (first bullet).

**Covered, no finding:**
- line absent, moved or foreign
- `clean` empty
- base current
- push refused
- re-gate off
- merge mode
- two-target batches: `_carry_finished` folds per target (`flow.py:1868`), so each target gets its own refresh and warning

`notes.json` and `sources/` are not in this sandbox, so nothing here was checked against the tracker thread.

## Findings

- NEEDS-HUMAN — **The default rule and the "other exception" rule give opposite answers for git failures.** Case (3) says only `_undone_paths` raising `IntegrationError` drops the refresh, and "Any other exception → propagates". The default rule says "anything not listed drops the refresh". These failures fit both rules:
  - `_in_line` raises `IntegrationError` on exit 128 (`integrate.py:1789-1791`) when the refresh asks whether the base is already in the line.
  - `_merge` returns rc≠0 with no conflicting path (`integrate.py:1806-1812`, worded separately at `:1556-1559`). Case (3) lists only "textual conflict", and leg (ii)'s warning names paths that do not exist here.
  - `_merge` raises `IntegrationTreeError` when the tip cannot be read (`:1802-1804`).

  The drop itself can also fail, and "drop" is then impossible:
  - `_reset_line` raises `_LineBroken` (`:1775-1777`).
  - The redo's `checkout -B` fails (`:701-702`).

  Both `_LineBroken` and `IntegrationTreeError` subclass `IntegrationError` (`:102`, `:111`). A Do that copies `_take_in_base`'s `except IntegrationError` around the refresh would therefore absorb them and go on merging, against the `_LineBroken` contract ("never merged onto and pushed"). The brief should say which failures drop the refresh and which stop the fold. A stopped fold reaches `flow.py:1917-1921`, which holds every clean id. It is not "a crash", so the brief's "(a crash is not hidden)" misdescribes it.

- NEEDS-HUMAN — **The drop-and-redo leaves the fold's multi-pass state unsaid.** Case (4) says "dropped, redone on the line as found", and Scope says "After the bundle passes… redo the bundle merges". `fold` holds per-pass state the brief never assigns:
  - **State a skip on the refreshed line leaves behind:** `dropped`, `failed`, `work`, `conflicting` (`integrate.py:626-630`), and the caller's `skipped`, `holds` and `clashes`. If any survives, the found-line result is not "today's": a bundle stays dropped, or `flow.py:1923-1933` holds an id that merged on the redo.
  - **What must survive:** `read`, because each tip is read once (#633, `:625`, `:641-645`). The brief does not say so.
  - **`start_ref` and `ends` (`:609`, `:631`):** a #672 restart re-checks out `start_ref` (`:701`), which silently removes a refresh if `start_ref` still means the found tip. The brief does not say whether the refresh decision comes before that restart.
  - **Ordering against post-pass judgement:** `_built_on_skipped` and the clash judgement (`:703-729`) must run only on the line that gets pushed, and the brief does not place the redo relative to them.
  - **All-skipped redo:** if every bundle also skips on the found line, `:730-731` pushes nothing and reports nothing. The one-warning rule still applies, and no leg pins it.

  Leg (iv) asserts only the single-bundle outcome, so a two-bundle fixture (one skipped only on the refreshed line, one built on it) is the unlisted cell most likely to cost a build round.

- NEEDS-HUMAN — **The recovery step after a dropped refresh is not per cause, and for leg (iii) it loses the work the brief's invariant protects.** Scope's hold text says that if the refresh is dropped, "update the conflicting PR's branch from `{base}` or delete `{branch}` on origin, then re-run". That wording only fits a conflict.
  - **Removal, leg (iii):** W was merged then reverted on `main`, so no conflicting PR exists. Deleting the line starts fresh from the base, where W's head is an ancestor. `_merge_published` then returns "already in the line" (`integrate.py:1356-1357`) and D builds with W's work absent, with no warning. The invariant at brief line 8 says "keep the bundle's work". The known limit covers only a prerequisite "never on the line", so this cell is not covered by it.
  - **#623 wording:** leg (iii) asks for "the #623 wording" (`integrate.py:1569-1576`), but that text says "Not building the next wave on a line without that work" and "{d.name}'s branch … is gone". Neither is true here: the run does build, and W's branch is not gone. The brief should separate what is reused (the path and bundle naming, `_removed`) from what is not, and give this cause its own step.
  - **Bundle left off, leg (iv):** the warning names W, but neither the warning contents nor Docs state the step ("what to do" is left to Do).

- NEEDS-HUMAN — **The new hold text makes promises the code paths behind it do not keep, and sibling texts stay stale.** Scope rewrites only `flow.py:933-942`.
  - **`known=False`:** the same block serves "is not known to have" (`flow.py:933-934`, tests `:269` and `:277`), where the merge commit could not be read or the checkout could not be fetched. "A re-run merges `{base}` into `{branch}` and builds" is not what clears an unreadable merge commit, and a kept refresh does not change the read failure.
  - **Re-run with no carry:** the carry acts only when a drive-set bundle's plain `Depends on` reaches a finished id (`flow.py:1804-1806`, `:1868`). A dependent with only `Depends on (merged): P`, held in-run, gets no refresh on re-run. The target is unseeded and the first fold starts fresh and force-pushes, so the text's "merges" is false, though the outcome is fine. No leg or case names this.
  - **Squash text:** `flow.py:904-906`, `:912-914` and `:919-921` still say a re-run "may continue it and build {d.name} without that merge" and tell the user to delete the line. After this change, a continuing re-run with a kept refresh does have the merge. The brief should either rewrite these or list them as out of scope, and it does neither. Its "Supersedes" line names only `:939-942`.
  - **Docs range:** the brief says to rewrite `docs/07-crosscutting.md:949-958`, but on the target the paragraph runs to `:963`. Lines `:958-963` are the sentences this change falsifies ("Re-running alone may not help… delete that line"), and a literal reading leaves them in.

- NEEDS-HUMAN — **The dry-run cells do not fit the stated mechanism.** Scope says the refresh is "turned on only by the carry's `_fold_lines` call (`flow.py:1913-1916`)" and that the dry-run "prints the base merge in the plan". The dry-run does not use that call:
  - It calls `integrate.fold(cfg, ids, dry_run=True, batch=batch)` directly (`flow.py:1874`), with no `folded_this_run`, so `start` is `"auto"` (`integrate.py:561-562`).
  - The plan is printed and the loop continues before any fetch (`:563-578`). It "asks no host", so it cannot know whether the line exists or the base is already in it.

  The brief does not say whether the plan line is conditional (like `"auto"`'s "if origin has it"), or how the fold knows this dry-run is the carry's. Other dry-run folds (`_fold_lines(dry=dry)`, `flow.py:3504-3507`) must not print it, and leg (vii) pins only the positive case. The plan's force wording (`:575-576`) is also unaddressed.

- NEEDS-HUMAN — **A red re-gate leaves a refresh in place that nothing can undo, with advice that does not fit.** Leg (v) keeps the pushed refresh and holds the carried ids with today's text and the `open` hint (`flow.py:1936`).
  - **Wrong advice:** if `main`'s merge is what broke the gate, W was green today and is now held by the refresh. `open` advises "get {name}'s PR open with its branch on origin" (`flow.py:1451-1452`), and W's PR already is open. The next re-run hits case (vi), base already in the line, so the same red recurs with no warning naming the refresh. The Goal's sentence that a merge that cannot be kept means "exactly what it does today" does not hold in this cell. If that is deliberate, the brief should list it as a known limit and name the way out.
  - **"Stays at the pushed tip":** this holds only if nothing else folds. On red the target is not seeded (`flow.py:1938-1939`), so another runnable bundle of that target starts fresh and force-pushes over the line (`integrate.py:561-562`, `:737`). That is today's behaviour, but leg (v) states it unconditionally.

- NEEDS-HUMAN — **Base-state cells: a rewritten base, and a base remote that is not `origin`.**
  - **Base rewritten after a kept refresh:** the refresh now puts base commits on the line. If those commits later leave `<base_remote>/<base>` through a force-push, `foreign_commit` (`integrate.py:280-291`) reports them on the next re-run. Every id is then held with the `line` hint, "delete {line} on origin" (`flow.py:1454-1455`), the fold-history loss this brief is meant to end. Case (2) reads as "unchanged", but this input is new. The brief should list it as a known limit.
  - **Base remote:** Scope says `<base_remote>/<base>`, but the criterion, Cases and warning contents say literally `origin/main`, while the line is always on `origin` (`integrate.py:597`). The brief should say the warning uses `base_ref` (`flow.py:1880`). With `base_remote` other than `origin`, a literal `origin/main` names the wrong ref or one that does not exist. No leg covers this.

- NEEDS-HUMAN — **Line citations have drifted on the target, which matters because Do must cite path:line.** Scope places the refresh by line number, but these differ on the target:
  - continue check: cited as `integrate.py:592-601`, actually `:598-607`
  - checkout: cited as `:602-608`, actually `:608-616`
  - owners: cited as `:613-618`, actually `:621-624`
  - `_in_line` and `_merge` in `_take_in_base`: cited as `:1551` and `:1553-1554`, actually `:1550` and `:1554`

  The refresh must come after `checkout -B` at `:615`, and also after the `owners` computation at `:621-624`, since `_undone_paths` needs `owners`. The cited order ("the checkout…; then… merge") does not mention that second dependency.

<!-- pdca:leaf-complete -->
