# Build notes — issue 782, round 4 (same-wave conflict refused at accept)

Target: eduralph/pdca-harness @ main, base `565b373`. Worktree: `$PDCA_WORKTREE`
(`/home/eddie/pdca/pdca-harness.pdca-wt`). Line numbers below are on the patched tree unless
marked "base".

## What I did

The brief says round 3 was reviewed clean and only three rulings changed. So I applied
`iteration-v3/patch.diff` unchanged (it applies cleanly to `565b373`) and then made only the
three amendments, plus their tests.

### 1. C2 carve-out: a sibling publish can never push is not a trial partner

`template/src/pdca_harness/integrate.py`

- New `_Unbuildable(IntegrationError)` (integrate.py:144). It is raised for exactly the two
  build failures that belong to the bundle itself, so callers can tell them apart from tree
  failures by type, not by parsing messages.
- `_would_be` (integrate.py:898) now runs these steps in order:
  1. `_rev(wt, ref)`, which is `git rev-parse --verify --quiet <ref>^{commit}` (integrate.py:920).
     Failure raises `_Unbuildable`. This is the brief's test (2), and it runs after the fetch,
     because `_would_be` is only called after `_prepare_worktree`.
  2. `_reset_tree`, then `checkout -q --detach <ref>`. A failure raises a plain
     `IntegrationError` (or `IntegrationTreeError` for the reset).
  3. `git apply --check <patch>` on that clean checkout (integrate.py:926). Rejection raises
     `_Unbuildable`. This is test (3), the same check publish's `Onto branch` path runs
     (publish.py:497).
  4. The real `apply`, then `add`, `commit` and the HEAD read. Any failure raises a plain
     `IntegrationError` naming the step. The apply step's message says "`git apply` failed onto
     <ref>, though `git apply --check` passed", so a tree fault is never reported as "the
     patch does not apply".
- `same_wave_clash` (integrate.py:766):
  - Cut stage (integrate.py:825-836): `publish.cut_base` returning None leaves a sibling out
    (test (1)). For the candidate it still raises.
  - Build loop (integrate.py:861-867): `except _Unbuildable` leaves a sibling out. For the
    candidate it re-raises. Every other exception propagates exactly as in round 3, through
    `_put_back_after`, to `flow._refuse_unchecked`.
  - With no partners left, `alone` and `held` stay `{}` (integrate.py:857-873), so it
    returns None without calling `_wave_holds`, which means no trial.
- `_left_out` (integrate.py:889) prints the one stderr line that names the sibling, the
  candidate and the cause. It writes no row and no record, as the brief requires.
- `flow._same_wave_siblings` is unchanged, as the brief requires.

### 2. C1 wording: never point at a partner's PR

`template/src/pdca_harness/flow.py`

- `_merged` ("issue_10's PR has merged") is replaced by `_on_your_base` (flow.py:358):
  "issue_10's change is on your base" / "the changes of … are on your base".
- The row (`_same_wave_conflict_row`, flow.py:335) no longer says "no PR of it opens beside
  theirs". It now says "not accepted, so it is not published".
- The step in `_refuse_conflict` (flow.py:400) uses the new wording.
- The stderr refusal line (flow.py:404) drops "so their PRs would conflict".
- The parked line (`_report_same_wave`, flow.py:639) reprints the stored step, so it is fixed
  by the above. Records written by older runs are not migrated (out of scope).
- The "could not complete" row and step are unchanged, as the brief requires.
- I also reworded one code comment (flow.py:209) and the `_same_wave_refused` docstring so they
  no longer talk about partner PRs. These are not messages; I changed them only for
  consistency.

### 3. Docs and docstring (D)

- `docs/07-crosscutting.md:805-809` now reads "The bundle accepted first is kept, whichever name
  sorts first, unless an earlier override already has the fold holding a bundle of the wave",
  followed by one sentence saying the check counts holds.
- `docs/07-crosscutting.md:809-815` adds the carve-out: a bundle publish cannot push is left out
  and named on stderr, and the fold holds it as unpushed.
- The "start that run once the other bundle's PR has merged" sentence now says "change is on
  your base", matching C1.
- The `same_wave_clash` docstring got the same loophole sentence and a paragraph on the
  carve-out.
- The rest of the paragraph is only re-wrapped to 80 columns.

## Decisions and what I ruled out

- **When no partner is left, the candidate's own commit is still built (and refused if it
  can't be).** The brief says the candidate's own `cut_base` None, unresolvable ref or rejected
  `--check` "also still raises", without conditions. So whenever a candidate has accepted
  siblings, its own build is part of the owed check.
  - I considered option A: build the siblings first, and if none are partners, return None
    without building the candidate. It is about the same size (+3 lines, a split loop), so I
    did not reject it on cost. I rejected it because it accepts a candidate whose own commit
    cannot be built, which the brief rules out.
  - A third variant (return early when every sibling drops at the cut stage) would make the
    candidate's treatment depend on which stage dropped the siblings.
  - The build order stays name order, the fold's order, as in round 3. Leg (e) relies on that
    to show A was built as a partner before B's own build failed.
- **The stderr line is printed in `integrate`, not `flow`.** To print it from flow,
  `same_wave_clash` would have to return the left-out list as well: about 12 lines across
  `same_wave_clash`'s return, `_same_wave_refused`'s unpacking, and the `test_flow_slice.py`
  stub (`lambda … : None` would need a new shape). The brief says the stderr line is the only
  record, so a print at the point of the decision is enough. integrate already prints
  `integrate: …` lines to stderr (integrate.py:1726, integrate.py:1859).
- **Leg (e5): 10's failed publish comes from the REAL `flow._publish_bundle` →
  `publish.publish`, not a stub that re-runs its three steps.** The brief allows a stub that
  runs publish's fetch, `checkout -B` and `apply`. I used production instead, so "publish could
  not push it" is publish's own verdict, not a copy agreeing with the trial.
  - 10's texts are written by its session step. `gh` is stubbed. The `publish_fails` hook is
    not used in (e5).
  - Publish runs its git steps on the process's own file descriptors. The test sends fds 1/2 to
    a file only while that call runs (`_descriptors_to`, test file:292), so git's own
    "patch does not apply" can be asserted and does not spill onto the console.
- **Leg (e6): the fault is a wrapper on `integrate._git` that fails one step only while 10's
  would-be commit is being built.** The `_would_be` spy records whose build is under way. I
  cover all three steps the brief lists, one test each: `checkout --detach`, the `apply` after
  `--check` (matched on the exact args, so `--check` itself passes), and `commit`.
  - I ruled out the `index.lock` variant the brief also offers. A lock dropped after the fetch
    makes the reset right after `_prepare_worktree` fail before any build starts, so stderr
    would not name A's build step, which (e6) asserts.
- **Leg (e5b):** after the base moves, the stub publishes 11's change re-based onto the moved
  file (`eleven_moved`). Otherwise the stub, which pushes whole-file contents, would revert the
  base's line 2 in `fix/11`, and the fold would merge something different from what the check
  built. This keeps the brief's "the trial and the fold see the same change".
- **Optional additions I made:**
  - The (D) loophole leg
    (`test_after_an_override_a_later_accept_can_trade_its_hold_for_the_first_accepted`). It
    asserts `holds == {"10": "conflict"}`.
  - The empty-`patch.diff` candidate in leg (e) (12: no check, no row, not held; the real
    publish says "nothing to contribute").
- **Optional addition I did not make:** the one-id split-parent leg. Same code path; its exit
  code is cli.py's existing one-id rule.

## Evidence (all through the project's runners, each wrapped in `timeout`)

**C4** (`engine/scripts/run-verify.sh`, `PDCA_BUNDLE` + `PDCA_WORKTREE` set, on the final
`patch.diff`): **PASS**.
- Green: `test_flow_same_wave_accept_trial` 29/29 OK, `test_flow_slice` 108 OK.
- Red (production hunks reverted): **27 failures, 0 errors**, all on assertions, so the module
  imports on the red leg.
- Green on both sides, by design: (b) `test_a_shared_file_that_merges_cleanly_is_accepted` and
  (g) `test_the_last_wave_is_not_checked` (unchanged behaviour).
- I fixed one red-leg ERROR along the way: (D) indexed `at_session["12"][1]` before asserting
  the session count. It now asserts `_named("12") == 2` first, so the red is a FAIL.

**Why each new or amended leg is red on the base:**
- (e5) and (e5b): no stderr line names 10 as left out (`_left_out` assertion, 0 != 1). This is
  the brief's expected C4 red for (e5).
- (e6) ×3: 11 is accepted at once (1 session, not 2).
- (k): 11 is never refused.
- (D): 12 is never refused.
- (e) and (h): as in round 3.

**Against the round-3 production code plus this test file** (my comparison, worktree restored
afterwards and checked with `cmp` against `patch.diff`): 5 failures, each for the reason the
brief predicts.
- (e5): `rc` 1 != 3, because 11 and 12 were refused "could not complete".
- (e5b): 11 is AWAITING_SIGNOFF.
- (h) and (k): the row says "PR has merged" / "no PR of it opens beside theirs".
- (e6-apply): round 3 also refuses, but reports the step as "its patch.diff does not apply",
  which is the wrong cause once `--check` has passed.
- (e6-checkout) and (e6-commit) are green on round 3, as the brief says. (D) is green on round 3
  too: the loophole already existed, and the leg documents it.

**Other runs:**
- Whole offline driver suite (`cd template && PYTHONPATH=src python3 -m unittest discover -s
  tests`): 2975 tests OK (2 skipped).
- T3 (`engine/scripts/run-suite.sh`): root render/update-compat suite 52 OK, driver suite OK.
- T2 (`engine/scripts/run-docs-check.sh`): docs lint clean, site render and link audit clean.
- The test file takes about 11-22 s.

## Refuting my own test (forced)

**(a) Genuine red?** Yes. With the production hunks reverted (run-verify's red leg), 27 of 29
fail on assertions with 0 errors. The two that pass describe behaviour that does not change.
Against round 3, the five amendment legs fail, so they bind the amendments, not just the
feature.

**(b) Production path?** Yes.
- Every run goes through `flow.flow_ids` or `flow.flow_batch`, the real `_drive_wave` →
  `_apply_decision` → `_same_wave_refused` → `integrate.same_wave_clash` → `_would_be` /
  `_wave_holds` / `_held_by` / `_trial`, with real git.
- In (e5), 10's publish is the real `flow._publish_bundle` → `publish.publish` on the primary
  checkout.
- (a4-neg) checks `publish.cut_base` (production) and runs `git apply --check` on that ref in a
  scratch worktree. It also reads publish's own echoed steps: `checkout -B fix/10-10
  origin/main`, then `apply <patch>`, and its "step failed" line.
- Spies only observe (`_would_be`, `_wave_holds`, `_trial`, `same_wave_clash`) and always call
  the real function.
- Faults are injected only through `integrate._git` (e, e6) and `_merge`/`_reset_tree` (e3),
  keyed so the code under test still does the deciding.

**(c) Fixture includes the fault?** Yes.
- (e5)/(e5b): origin's `main` really moves (a commit pushed from the scratch clone) after the
  builds and before any accept. 10's real `patch.diff` really fails `git apply`. git prints
  "patch does not apply", and the same patch applies on the pre-move commit (asserted).
- (e6): the failing step is a real step of 10's build, and 10's `--check` really passes.
- (e): only 11's patch is faulted, and 10's commit is asserted built in that same check.

## Risks and limits a reviewer should know

- **`--check` vs publish's apply.** The check runs in the integration worktree (reset + clean,
  no `-x`). Publish runs in the primary checkout after `stash --include-untracked`. Both are
  the ref's tree plus whatever ignored files each holds. A patch that creates a file at a path
  that is ignored and present in only one of them could get different verdicts. I judged this
  too unlikely to guard.
- **The base can move between the accept and publish.** Then a sibling that was left out could
  become pushable again, or the reverse. The fold's own hold (#674) and the unpushed hold stay
  the last check, unchanged.
- **The stale row after a partner's failed publish** is unchanged (0.62 follow-up, #712). Leg (k)
  run 2 pins today's C6 behaviour and the new wording.
- **Cost.** Each check builds every sibling's would-be commit again: O(n²) across a wave. This is
  unchanged from round 3 and out of scope per the brief.

## Commit readiness

- The target has no formatter config, pre-commit config or installed hooks. Its CI runs DCO,
  docs-check (lint + render) and render-check (root suite). The docs check and the root suite
  pass above.
- Every added line is at most 100 characters. The only longer lines in touched files predate
  this change.
- No added test imports a symbol the fix adds: only modules are imported, and new symbols are
  patched with `create=True`.
- DCO sign-off is publish's `git commit -s`.

## For publish (from the brief's Supersedes)

The brief asks for a comment on #782 quoting both narrowings: the C2 carve-out of the
2026-10-27 check-failure ruling, and the one-id split-parent narrowing of "single-issue `flow`
… do not change". That belongs to publish's tracker comment, not to this patch.

No external dependency was needed beyond what the brief names (none), so there is no
NEEDS-HUMAN item from Do.
