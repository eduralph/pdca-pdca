# Build notes — issue 893, iteration 3: the carry brings a continued line up to date with the base

Target: `eduralph/pdca-harness` @ `main`, worktree base `43b112c` (= `origin/main`). All
`path:line` below are on the patched tree unless marked "base".

This round starts from iteration 2's patch (`iteration-v2/patch.diff`, which applied cleanly to
`43b112c`) and fixes the three findings in the iteration-2 carry-forward. Everything the
iteration-1 and iteration-2 notes say about the mechanism still holds unless this file says
otherwise.

## The three carry-forward findings, and what changed for each

### 1. A failed first read hid a base merge from a red re-gate (C5)

Cause: the fold's first read of whether the line as found has the base
(`_in_line(wt, base_ref, …)`) set `behind = False` when it raised. "Could not read" was treated
the same as "the line was current". So when a carried bundle then brought the base in (V's
update, G's `_take_in_base`), `refreshed` was never filled, and a red re-gate got the `open`
hint ("re-open the PR"), which cannot help.

Fix (`template/src/pdca_harness/integrate.py`):

- `behind` is now `bool | None` (`:811-813`). A failed first read sets it to `None` and gives
  the warning's cause (`:817-818`). The refresh is still dropped, as the brief's case (3) says.
- Once the passes are over, if `behind` is `None` and the line the fold pushes has the base
  (`has`), the fold reads again whether the line as found (`start_ref`, a fixed SHA) had it:
  `_in_line(wt, base_ref, base_ref, branch, of=start_ref)` (`:902-909`).
  - It lacked the base: `behind = True`. The fold put the base on the line, so the target goes
    into `refreshed` (`:939-940`), and a red re-gate gets the base-merge text and the `line`
    hint (`flow.py:1961-1968`, unchanged this round).
  - It had the base already: `behind = False`. Nothing is counted, so a red re-gate gets
    today's text. This is the reviewer's caution: "treating every successful final read as a
    new base merge would misclassify lines already current before the fold".
  - The second read fails too: `behind` stays `None`. Nothing is counted and the warning makes
    no claim about where the base came from (below).
- If the line pushed lacks the base (`has is False`), no second read is needed. The pushed tip
  always descends from `start_ref` (the passes only add merges), so the line as found lacked
  it too.

The warning's last sentence now has four endings when something is pushed (`:910-919`):

- `has` False: "… without origin/main."
- `has` True and the line as found known to lack it: "…; origin/main reaches it through a
  carried bundle instead."
- `has` True otherwise (it had the base already, or that could not be read): "…; the line it
  pushes has origin/main." This is true in both cases and claims nothing about how.
  Iteration 2 said "reaches it through a carried bundle instead" here, which is false when the
  line had the base already.
- `has` unknown: no claim.

When both reads fail, this falls back to today's hold text (the `open` hint). That is the
brief's default rule ("the carry behaves exactly as it does today on the line as found"). A
third hold text for "may have merged the base" would be a new user-facing branch for a checkout
where `git merge-base --is-ancestor` fails twice in a row. I did not add one.

Tests:

- `test_a_failed_first_read_does_not_hide_a_base_merge_from_a_red_re_gate` (test `:611`): the
  reviewer's probe as a test. The (iv-c) + gone-G fixture, the first `_in_line(origin/main)`
  failing once (asserted hit exactly once), and a red re-gate. It checks the hold names the
  base merge and gives the `line` step, not `open`; the warning ends with the "through a
  carried bundle" sentence; and origin's line has main's tip.
- `test_a_failed_first_read_of_a_line_that_had_the_base_is_no_base_merge` (test `:631`): the
  same failed first read on a line that had main before the fold (P merged before the line
  was started). It checks the hold is today's (`the re-gate … is red`, `get issue_W's PR
  open`, no "this run merged"); the warning ends "the line it pushes has origin/main"; and
  origin's line is unchanged. This pins the distinction the reviewer asked to keep: a fix that
  counted every successful later read as a base merge fails this case.

Both share `_red_re_gate_with_a_failed_first_read` (test `:600`).

### 2. The abandoned attempt's host-failure line leaked to stderr

Cause: `merged.merged_head` printed "merged: could not read PR state for … ; treating as not
merged" straight to stderr (base `merged.py:159-160`), not through the fold's per-attempt
buffer. It runs inside the passes through `_gone_branch` (`integrate.py:1631`) and `_owned`
(`:2049`), so each attempt printed its own copy.

Fix: a context variable (a per-thread setting), with no change to `merged_head`'s signature or
its call sites.

- `merged.SAY` (`merged.py:142-147`) holds a function or `None`. `merged_head` sends the
  failure line to it when one is set, else prints to stderr exactly as before
  (`merged.py:169-176`; the text is unchanged).
- `integrate._said_into`, which already keeps an attempt's `_say` lines, now also sets
  `merged.SAY` to the same list's `append` and resets both on exit (`integrate.py:400-411`).
  So inside an attempt the host's line joins the attempt's other lines, in order, and only the
  standing attempt's lines are printed. Outside an attempt nothing changes: wave folds,
  `build_bundle_base`, the refresh's own `_last_changed` (which runs before either attempt)
  and every other caller of `merged_head` print as before.
- The `_SAID` comment (`:383-387`) and the fold docstring (`:588-589`) now say the host failure
  is included.

I checked for any other stderr writer the passes can reach. `_git`, `_rev` and `_out` capture
git's output. `merged.merge_and_head` and `merged.pr_state` are silent. `brief.py` prints
nothing. `publish._publish_record`, `_resolve_target` and `_branch_name` print nothing. So the
docs' claim "only what it said about them on the line it keeps is printed"
(`docs/07-crosscutting.md:982-983`) holds for every line the passes print.

What I tried first, and why I dropped it: an optional `say=` keyword on `merged_head`, with the
fold's two calls passing `say=_say`. It fixed the leak, but T3 failed with 23 errors in the
driver suite (and so the root suite's render test, which runs the rendered copy's suite). The
shared test double `_merged_heads` (`template/tests/test_integrate_stack_bases.py:118-119`)
replaces `merged_head` with `lambda _cfg, iid: …`, which rejects the new keyword, and `:805`
asserts `assert_called_once_with(self.cfg, "H")`. Keeping the keyword would mean changing that
helper (1 line) and that assertion (about 2 lines) in a file the brief does not list. The extra
keyword also adds nothing the context variable doesn't give. The context variable costs about
the same production code (8 lines in `merged.py`, 2 in `_said_into`), touches no test, and
also catches the line from any future call made inside an attempt.

Other alternatives, with costs:

- Move `_SAID` / `_say` into `merged.py` and import them into `integrate`: the same line count,
  but it puts the fold's two-attempt buffering inside a module that only reads PR state. Not
  done.
- Cache the host read per fold, so the second attempt never calls `gh`: about 10 lines, but the
  cached first call's line would be in the first attempt's buffer. If the other attempt
  stands, the line would be lost, not de-duplicated. Not done.
- `contextlib.redirect_stderr` around each attempt: iteration 2 ruled this out (it swaps
  `sys.stderr` for the whole process). Still not done.

Test: `test_a_host_read_that_fails_in_both_attempts_is_printed_once` (test `:651`). This is the
adversary's probe as a test: W on the line; G's PR merged with a merge commit and `fix/G`
deleted; main moved on (`m.txt`).

- The gh stub answers G once (the carry's own `_finished_head` check), then fails every time
  (`gh_ok`, test `:80`, `:149-153`; each failure is recorded in `gh_refused`, test `:81`).
- Both attempts run, and each leaves G off, so the refreshed attempt stands.
- The case asserts the host failed for G at least twice (once per attempt), exactly one
  "merged: could not read PR state for G (" line was printed, no refresh warning, G held as
  "not known to be merged", and D built on a line with main's tip.

### 3. The warning was printed before the all-skipped check

Cause: when the refresh was dropped and the standing attempt skipped every bundle, the fold
printed "This fold continues it from its tip on origin …" and then pushed nothing (base
`integrate.py:730-731`).

Fix (`integrate.py:889-921`): the warning is now printed after `_built_on_skipped` and the clash
judgement, once the fold knows whether it pushes anything (`idle`, `:889`).

- With every bundle skipped, the warning ends "This fold pushes nothing: no bundle is carried
  onto it." Then `continue`: nothing is pushed, there is no result entry and no `refreshed`
  entry (`:920-921`).
- `_built_on_skipped` only relabels bundles that are already in `skipped` (`:2563-2584`), so
  computing `idle` after it gives the same answer as before.
- Neither step prints anything, so stderr keeps its order: the standing attempt's lines, then
  the warning.
- A push failure still comes after the warning, as in iteration 2.

How I read the brief here: case (4) says "Every bundle skipped in the standing attempt →
`:730-731`, nothing pushed, nothing reported, as today". I read "nothing reported" as the
fold's own result. The base comment at `:731` says the same ("push nothing, report nothing":
no entry in the returned mapping). The scope also says "One warning per dropped refresh … No
suppression for any cause". So the warning stays, and its last sentence now says what happens.
The other option the reviewer offered was to drop the warning when nothing is pushed. That
would hide a conflict or removal step that the next run needs anyway. If the human prefers
silence here, delete the `if idle` branch of `then` and move the `if note:` block below
`if idle: continue` (about 3 lines).

Test: `test_a_dropped_refresh_with_every_bundle_left_off_says_nothing_is_pushed` (test `:459`).
Every part of it is real, with no injected fault:

- W (a.txt) and X (b.txt) are on the line.
- main adds a.txt, so the refresh conflicts and is dropped.
- A fixup on W adds b.txt and a fixup on X adds a.txt, so on the line as found each conflicts
  with the other's change, and both are skipped.

It checks: one warning naming `a.txt (issue_W)` and ending with the new sentence; nothing like
"This fold continues it"; no push to the line; origin's line still at `old`; W and X not
carried; D held.

### A small cleanup the code reviewer suggested

In the two-attempt block, `said = on_said` was assigned and then overwritten on most paths. It
is now assigned only where the refreshed attempt stands (`integrate.py:835-836`, `:851`).
The behaviour is the same; the 19 cases from iteration 2 pass unchanged.

## Proof that the new cases catch the three findings

I ran the new test file against iteration 2's production code: base, plus `iteration-v2`'s
non-test hunks, plus this round's tests. I used the project runner (`run-verify.sh`, green leg,
with a scratch bundle inside the worktree). Then I restored this round's code and checked that
`git diff` is byte-identical to `patch.diff`.

- Exactly the 4 new cases fail. The other 19 pass, as do `test_flow_merged_prereq_on_line`
  (10) and `test_stack_squash_merge` (117).
- Each failure is the finding it targets:
  - finding 3: the warning ends "This fold continues it from its tip on origin without
    origin/main." although nothing is pushed;
  - finding 1: the hold has "get issue_W's PR open", not "this run merged origin/main into …";
  - finding 1, the "already current" side: the warning ends "origin/main reaches it through a
    carried bundle instead", which is false (the line had main);
  - finding 2: `2 != 1` "merged: could not read PR state for G" lines.

The test file has not changed since this comparison. Only `merged.py` and `integrate.py`
changed after it (the switch from a `say=` keyword to `merged.SAY`), and the comparison runs
iteration 2's production code, so the result still holds.

## Runs (all through the project's runners, under the driver's `default_timeout_secs = 3600`)

- `engine/scripts/run-verify.sh` (C4, `PDCA_BUNDLE`/`PDCA_WORKTREE` set): **C4 PASS**.
  - Green leg: 23 / 10 / 117 OK.
  - Red leg (production hunks reverted): the new file fails 20 of 23;
    `test_flow_merged_prereq_on_line` fails 2; `test_stack_squash_merge` fails 12. All are
    assertion failures; no module failed to import.
  - The 3 new-file cases that stay green on the red leg are the ones the brief pins as
    unchanged: (vi) `test_a_line_that_has_the_base_gets_no_new_commit`, (x)
    `test_a_re_run_with_no_carry_starts_the_line_fresh_with_no_refresh`, and
    `test_a_line_not_known_to_lack_the_merge_keeps_the_delete_step_alone`.
  - On the red leg the 4 new cases fail as follows: no warning (`0 != 1`) for the
    nothing-pushed case and the base-merge re-gate case; the fake was never hit (`0 != 1`) for
    the "line had the base" case; one host refusal, not two, for the host-read case. That is
    because the base has no refresh and so no second attempt.
- `engine/scripts/run-docs-check.sh` (T2): docs lint OK, 70 pages rendered, link audit OK.
- `engine/scripts/run-prod-path.py` (C5): the added test imports `pdca_harness`.
- `engine/scripts/run-suite.sh` (T3): root suite 52 OK; driver suite 2970 OK (skipped=2),
  which is iteration 2's 2966 plus this round's 4. An earlier T3 run, on the `say=` version of
  finding 2, failed with 23 errors (see finding 2); this run is on the final tree.
- T2 and C5 were run again on the final tree: both clean. `git diff` in the worktree is
  byte-identical to `patch.diff`, and the bundle's test file is identical to the worktree's.

## Existing tests that moved

They are unchanged from iteration 2, and the reconciliation in iteration 2's notes still holds.
Fourteen base cases move, exactly the brief's list:

- `test_flow_merged_prereq_on_line.py`: base `:291`, `:315`.
- `test_stack_squash_merge.py`: base `:1286`, `:1289`, `:1292` (the `_assert_older_line_is_named`
  callers), `:1295`, `:1303`, `:1318`, `:1486`, `:1529`, `:1572`, `:1589`, `:1616`, `:1778`.

The C4 red leg above shows 2 + 12 of them failing without the production change. The T3 run
passes with no other existing test edited. That includes every case in
`test_flow_resume_stack_prereqs.py`, `test_flow_reissue_after_conflict_hold.py`,
`test_flow_cross_wave_fold_holds.py` and `test_flow_dependency_scoped_bases.py`.

## Refute-your-own-test (forced answers)

- **(a) Genuine red? Yes.**
  - `run-verify.sh` reverts the production hunks and 20 of the 23 new cases fail on
    assertions, for the reasons the brief's Falsifiability field gives. The 3 that pass are
    the ones it pins as green today.
  - Against iteration 2's production code, exactly the 4 new cases of this round fail, each on
    the finding it covers (above). So the new cases bind this round's fixes, not just the
    refresh in general.
- **(b) Production path? Yes.**
  - Every case drives `flow._drive_and_act` → `_carry_finished` → `_fold_lines` → the real
    `integrate.fold`, with real git against a bare origin.
  - In the host-read case the real `merged.merged_head` runs and prints. Only `gh` itself is
    stubbed: it answers once, then exits 1.
  - The stand-ins are the same as in the existing tests: the build and publish leaves,
    `draft_texts` and `gh`. The two failed-first-read cases make one production helper
    (`_in_line`) fail once, and each asserts the fault was hit exactly once. The code around
    the fault is real.
- **(c) Fixture includes the fault? Yes.**
  - Failed-first-read cases: V really was updated from main, G really merged and its branch is
    really gone, so main really reaches the line through carried bundles. In the "had the base"
    case, main is really an ancestor of the line before the fold (asserted).
  - Host-read case: the host really fails for G after one answer (asserted at least twice),
    `fix/G` is really deleted, and both attempts really run.
  - Nothing-pushed case: main's `a.txt` really conflicts with W's change on the line, and each
    fixup really conflicts with the other bundle's change on the line as found. There is no
    injected fault at all.

## Commit-readiness

The target has no formatter and no commit hooks: no `.pre-commit-config.yaml`, no
`core.hooksPath`, only `*.sample` hooks, and no ruff/flake8/black/mypy config. Its CI workflows
are `dco.yml` (sign-off), `docs-check.yml` (T2 matches it, and is clean), `docs-immutability.yml`
(only `docs/design/*`, which this patch does not touch), `render-check.yml` (the T3 root suite)
and `require-linked-issue.yml` (PR body). `AGENTS.md:33-35` asks for a DCO sign-off and a
conventional subject; publish handles both.

- `git diff --check`: clean.
- No added line in a `.py` file is over 100 columns.
- Every changed file parses.
- pyflakes is not installed, so I checked imports by hand: the two new imports in `merged.py`
  (`contextvars` at `:40`, `Callable` at `:45`) are both used at `:146`.

## Not done, on purpose

These are notes from round 2's reviews that are not in the carry-forward:

- The adversary's "minor deviation": a failed `checkout -B` in the #672 restart inside the
  refreshed attempt is treated as a dropped refresh, not a stop. The adversary called it
  harmless: attempt A then resets and checks out again (`integrate.py:842-844`), and raises if
  that fails. I read the brief's "a failed `checkout -B` raises as :701-702 does" as being
  about the checkouts that pick the standing attempt (`:843-844`, `:853-854`), which do raise.
  Unchanged.
- The code reviewer's advisory notes:
  - `held_out` is not kept per attempt. Only the carry passes `refreshed`, and it never passes
    `held_out`.
  - `_last_changed` repeats three steps of `_undone_paths`.
  - Both are optional, and I left them. I did make the `said` cleanup (above).
- Both reads failing: no test pins it. It falls back to today's hold text. A test would need
  an injected fault on the second read only, which depends on call order (the reviewer flagged
  that pattern in round 1).
- The 16 deferred findings are for the human at handover (`deferred-findings.json`).

## Housekeeping

I kept this round's scratch output inside the worktree (the root the harness gives me):
`.c4-run3.log` and `.diag-v2/` (the scratch `patch.diff` for the iteration-2 comparison, and
the run, T2 and T3 logs). Both are untracked and are not in `patch.diff`. Publish applies
`patch.diff` in the target's own checkout on a fresh branch (`publish.py:300-313`), so they
cannot reach a commit. I cannot delete them (no `rm`); the harness reclaims the worktree.

No external dependency was needed beyond the brief's "none": git and python3 only.
