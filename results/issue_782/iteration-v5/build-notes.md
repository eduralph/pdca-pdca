# Build notes — issue 782, round 5 (same-wave conflict refused at accept)

Target: eduralph/pdca-harness @ main, base `565b373`. Worktree: `$PDCA_WORKTREE`
(`/home/eddie/pdca/pdca-harness.pdca-wt`). Line numbers are on the patched tree unless marked
"base".

## What I did

The sign-off of 2026-11-05 accepted round 4 as built and asked for a rebuild that fixes two
defects only. So I applied `iteration-v4/patch.diff` unchanged (it applies cleanly to
`565b373`) and changed only `template/src/pdca_harness/integrate.py` and the test file. I
compared every other file of the patch with round 4: `docs/07-crosscutting.md`, `flow.py`,
`publish.py`, `signoff.py`, `state.py` and `test_flow_slice.py` are byte-for-byte the same.

### Defect 1: the carve-out's third test read the tree, not the ref

`integrate.py:935` (round 4: :926). The test is now `git apply --check --cached <patch>`,
still run right after `checkout -q --detach <ref>` (:930). `--cached` checks the patch against
the index, and that checkout has just set the index to the ref's tree. So only the ref and
the patch decide whether a sibling is left out.

Before, the check read the integration worktree, which keeps ignored files (`_reset_tree`
cleans without `-x`, base integrate.py:2285-2298). An ignored file at a path a sibling's
patch adds made `--check` fail. The sibling was then read as unbuildable and dropped, and the
candidate could be accepted without being checked against it. That was fail-open.

The real `apply` that follows (:938-945) is unchanged. It still applies to the tree, and a
leftover in the way still makes it fail with a plain `IntegrationError` ("`git apply` failed
onto <ref>, though `git apply --check` passed"). That reaches `flow._refuse_unchecked`, so the
candidate is refused "could not complete". This is what the sign-off asked for: "the real
`apply` that follows keeps raising a plain IntegrationError (refuse) if the tree is dirty".

I updated the docstrings that described the old test, so they no longer say "on a clean
checkout": `_Unbuildable` (:144), `same_wave_clash` (:786-795) and `_would_be` (:901-918).
There is a short comment at :932-934 saying why `--cached` is used.

**Alternative I ruled out: build the whole would-be commit from the index.** This would mean
`git apply --cached` plus `git commit`, with no tree apply and no `add --all`. The diff is
about the same size (swap one step's args and drop the `add` step: 3 lines), so cost was not
the reason. I rejected it for two reasons:

- It would stop matching publish. Publish runs `git apply` on the tree and then `git add
  --all` (base publish.py:303, :309). `add --all` skips a new file at an ignored path, so
  publish's commit leaves that file out. An index-built commit would keep it. The trial
  would then merge a different tree from the one the fold merges.
- The sign-off said the real apply keeps raising when the tree is dirty.

### Defect 2: legs for the untested "left out" causes

Five legs are new. Four are the ones the sign-off asked for; the fifth tests the optional
retry (below).

- **Ignored leftover** — `test_an_ignored_leftover_where_a_siblings_patch_adds_a_file_keeps_it_a_partner`
  (test file :1085).
  - Setup: the base has `.gitignore` = `*.log`. 10 changes line 2 of shared.txt and adds
    `ten.log`. 11 changes line 2 too. 10's session puts an ignored `ten.log` into the shared
    integration worktree. If the worktree does not exist yet, the session first creates it
    the way `_prepare_worktree` does (`worktree add --force <wt> origin/main`).
  - What the leg asserts:
    - git sees the leftover as ignored, and 10's patch adds that path.
    - No "left out" line is printed.
    - 11's first check refuses "could not complete", and stderr names 10's tree apply step.
    - The leftover was still there at the retry, so the check's own reset kept it.
    - After the session removes the file, ticks and accepts, the check merges 10 then 11 and
      refuses 11 for its conflict with 10, naming 10 and shared.txt.
  - How I read "assert the sibling is still a partner and the candidate is checked against
    it": while the leftover is there, the check includes 10 and so fails closed. Once the
    leftover is gone, the check completes against 10. The sign-off's own rule (the real apply
    refuses on a dirty tree) rules out a completed trial while the leftover is in the way.
- **Onto-branch sibling whose PR branch is deleted** —
  `test_a_sibling_whose_onto_branch_is_deleted_is_left_out_of_the_check` (:1154).
  - Setup: 10 has `Onto branch: upstream/feat`. The primary checkout has fetched that
    branch, and the leg asserts the stale ref resolves before the deletion. 10's session
    deletes `feat` on `upstream`.
  - What the leg asserts:
    - After the run, `upstream/feat` no longer resolves. The check's pruning fetch dropped it.
    - 10 is left out of 11's and 12's checks, with the "does not resolve to a commit" cause.
    - 11 and 12 are accepted and published with no row.
    - 12's trial merged 11 and 12, never 10.
    - 20 builds.
    - 10's real publish failed at `checkout -B feat upstream/feat`, the same ref.
    - The fold held 10 as unpushed (`holds == {"10": "unpushed"}`, rc 3).
    - `publish.cut_base` gives `("upstream", "upstream/feat")`.
  - Fixture support: a `gh pr list` answer (`_gh`, :184), because publish looks up the
    open PR before its steps.
- **Sibling with no cut** — `test_a_sibling_publish_cuts_no_branch_for_is_left_out_of_the_check`
  (:1197).
  - Setup: 10 has `Stacks on: 05`. 05 is an accepted bundle outside the run and was never
    published (the fixture's own `_bundle` helper builds it). An out-of-batch `Stacks on`
    parent only has to be COMPLETE, because it is not a plain `Depends on` (base flow.py
    `_runnable`).
  - What the leg asserts, beyond the same checks as the Onto-branch leg:
    - The left-out cause is "publish would cut no branch for issue_10".
    - 10's real publish refused "`Stacks on` a prereq with no published branch yet".
    - `publish.cut_base` is None.
- **Candidate with no cut** — `test_a_candidate_publish_cuts_no_branch_for_is_refused_as_unchecked`
  (:1218).
  - Setup: 11 has `Stacks on: 05` (unpublished) and is accepted after 10.
  - What the leg asserts:
    - 11 is refused with one "could not complete" row.
    - Its refusal line names "publish would cut no branch for issue_11".
    - No "left out" line is printed.
    - 11 is not published, 10 and 20 are published, and rc is 1.
- **Fetch retry** — `test_a_check_whose_fetch_fails_once_tries_again_and_refuses_nothing`
  (:1245). This is for the optional change below.

Test helpers added: `_cut_base` (:485), `_stacks_on_unpublished` (:492), `_texts_then`
(:503), `_left_out_of_both` (:514). `_left_out` (:476) gained an optional `why`.

### Optional (the sign-off left it to me): retry the check's fetch once

`integrate.py:849` passes `attempts=2`. `_prepare_worktree` (:2643-2649) takes `attempts`
and hands it to `_fetch`. The default stays 1, so the fold and the between-waves re-gate
keep one attempt. I updated `_fetch`'s docstring (:2623-2626).

Why: the check fetches in the primary checkout on every accept that has an accepted
sibling. The integration lock serialises folds and checks, but not other git processes in
that checkout: another run's publish, or lane worktrees, which share its refs. One failed
fetch there refuses the accept for nothing. This is the same retry #695 added for the
lock-free carried-branch fetches (base integrate.py:2305 ff.).

Cost: a 1 s pause (`_FETCH_RETRY_PAUSE`), and only when a fetch fails. The change is 3
code lines, plus docstrings. Leg (e)'s injected fetch failure now fails twice before it
refuses, which adds about 1 s to that leg.

## Evidence (all through the project's runners, each wrapped in `timeout`)

**C4** (`engine/scripts/run-verify.sh`, `PDCA_BUNDLE` and `PDCA_WORKTREE` set, run on the
final `patch.diff`): **PASS**.
- Green: `test_flow_same_wave_accept_trial` 34/34 OK; `test_flow_slice` 108 OK.
- Red (production hunks reverted): **32 failures, 0 errors**, all on assertions. All five new
  legs fail. The two legs that pass on both sides are (b) and (g), which describe behaviour
  that does not change, as in round 4.
- On my first run, two new legs ERRORed on the red leg: they called `publish.cut_base`,
  which the fix adds, before any behaviour assertion. Those calls now come last, through
  `_cut_base`, which first asserts the function exists.

**Each new leg against the mutant the sign-off named** (one mutant at a time in
integrate.py, the leg run, the edit reverted; afterwards I checked integrate.py against the
saved diff):

| Mutant | Leg | Result |
|---|---|---|
| Round 4's tree-reading `apply --check` (no `--cached`) | ignored leftover | FAIL: "issue_10 is left out of issue_11's same-wave check — … its patch.diff does not apply" (the fail-open) |
| A sibling's `cut_base` None refuses instead of being left out (:834 `if True`) | sibling with no cut | FAIL: 11 AWAITING_SIGNOFF, not COMPLETE |
| An unresolvable cut ref refuses (:927 plain error, not `_Unbuildable`) | Onto branch deleted | FAIL: 11 AWAITING_SIGNOFF, not COMPLETE |
| The candidate's own `cut_base` None is left out (:834 `if False`) | candidate with no cut | FAIL: "issue_11 is left out of issue_11's same-wave check" |
| `attempts=1` at :849 | fetch retry | FAIL: one fetch, which failed |

**T3** (`engine/scripts/run-suite.sh`): root render/update-compat suite 52 OK. Offline driver
suite 2980 OK, 2 skipped (round 4 had 2975; the five new legs are the difference).

**T2** (`engine/scripts/run-docs-check.sh`): docs lint clean, and the site render plus link
audit are clean. The docs themselves are unchanged from round 4.

The C4 figures above come from a run on the final `patch.diff`. T3 started before my last two
test-file edits, both behaviour-neutral: one comment and the rename of one local variable.
The final patch applies to `565b373` (checked with `git apply --check --cached` on a scratch
index of that commit), and it touches only the eight files listed in it.

The test module alone takes about 10-16 s.

## Refuting my own test (forced)

**(a) Genuine red?** Yes. With the production hunks reverted (run-verify's red leg), 32 of
34 fail on assertions with 0 errors. Each new leg also fails against the exact mutant it
exists to catch (table above). That includes round 4's own `--check`, so the leftover leg
binds defect 1 itself, not just the feature.

**(b) Production path?** Yes.
- Every run goes through `flow.flow_ids` and the real `_drive_wave` → `_apply_decision` →
  `_same_wave_refused` → `integrate.same_wave_clash` → `_would_be` / `_wave_holds`, on real
  git.
- In the Onto-branch and no-cut legs, 10 is published by the real `flow._publish_bundle` →
  `publish.publish`. Its failure is publish's own: the `checkout -B` of the gone ref, and the
  `Stacks on` refusal.
- The only stand-ins are `gh` (answered) and the fault hooks. The fetch leg wraps
  `integrate._git` to fail the first fetch made while `same_wave_clash` runs. The leftover is
  a real file in the real integration worktree.

**(c) Fixture includes the fault?** Yes.
- Leftover: the leg asserts git reports the file as ignored (`check-ignore`), that 10's
  patch adds that path, and that the file was still there at the retry.
- Onto branch: the leg asserts the stale remote-tracking ref resolved before the deletion and
  does not after the run.
- No cut: `publish.cut_base` really returns None, and real publish really refuses.
- Fetch: the first fetch really returned 1, and the next one is the same fetch.

## Risks and limits a reviewer should know

- **A patch that adds a file at an ignored path leaves it behind.** `_would_be`'s `add --all`
  skips such a file, as publish's does, and `_reset_tree` keeps ignored files. So after a
  check builds that bundle's commit, the file stays in the shared worktree. The next check
  that builds the same bundle then refuses "could not complete" until someone removes the
  file.
  - This is fail-closed, so it only costs time.
  - It needs a patch that adds an ignored-path file, and publish already drops that file
    from the commit it pushes (a pre-existing quirk, base publish.py:309).
  - Possible follow-up fix: before the real apply, remove ignored files at exactly the paths
    the patch creates (parse `git apply --summary`, then `git clean -ffdx -- <paths>`). That
    is roughly 8-10 lines. I did not do it because the sign-off said the real apply keeps
    raising on a dirty tree, and this round is for the two defects only. It is for the human
    to decide whether it is worth an issue.
- **Edge case, not a regression (run in a scratch repo, `.scratch-782/`).** A patch can
  create `foo/bar` where the ref tracks a file `foo`. Both `git apply --check` and `git apply
  --check --cached` exit 0, and the real `git apply` exits 128 ("Not a directory"). The
  sibling is not left out, and the candidate is refused (fail-closed), as in round 4. The
  same scratch run confirms defect 1's mechanics: with an ignored `ten.log` present, the
  tree `--check` exits 1 ("already exists in working directory"), `--check --cached` exits
  0, and the real apply exits 1.
- **The test helper `_apply_check` (:527-533) still uses tree `--check` on a fresh scratch
  worktree.** (a4-neg) uses it as an independent observation of the ref. A fresh worktree has
  no leftovers, so both forms give the same answer. I left it alone.
- Everything else in round 4's notes still applies: the base can move between the accept and
  publish, the stale row after a partner's failed publish is the 0.62 follow-up, and the
  rebuild cost is O(n²).

## Stray files (I did not delete them; the harness reclaims its roots)

- `/tmp/.unused` (24,120 bytes): a copy of the integrate.py diff, written by a careless
  redirect in one of my shell commands. **It is outside the roots I was given.** It is
  harmless and in no patch.
- Inside the worktree, untracked and not in the patch: `.git-prod-check.diff` (from the same
  command), `.c4-run.log`, `.t3-run.log`, `.t2-run.log`, `.c4-red-names.txt` and
  `.c4-all-names.txt` (runner logs and the red-leg name lists), and `.scratch-782/` (the
  scratch repo for the `git apply` check above).

## Commit readiness

- The target has no formatter config, no pre-commit config, no `core.hooksPath` and no
  installed hooks. Its CI runs DCO, docs-check (lint + render), render-check (root suite) and
  a docs-immutability guard, which only covers `docs/design/` (this patch does not touch it).
- Every added line is at most 100 characters and has no trailing whitespace. The two touched
  files compile.
- The test imports modules only. Every symbol the fix adds is reached through `getattr` or
  `create=True`, or only after an assertion that fails first on the red leg.
- DCO sign-off comes from publish's `git commit -s`.

## For publish (unchanged from round 4)

The brief's `Supersedes:` asks for a comment on #782 quoting both narrowings. Those are the
C2 carve-out of the 2026-10-27 check-failure ruling, and the one-id split-parent narrowing of
"single-issue `flow` … do not change". That belongs in publish's tracker comment, not in
this patch.

Beyond what the brief names (none), I needed no external dependency, so Do raises no
NEEDS-HUMAN item.
