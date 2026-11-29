# Build notes — issue 922 / merge-mode-remark-round-publish

Target: eduralph/pdca-harness @ main, built on the folded base (main + #921), worktree
`/home/eddie/pdca/pdca-harness.pdca-wt` at `ef54eff` ("pdca-integrate: issue_921").
All `path:line` below are on that tree with this patch applied.

## What the patch does

### 1. Who opens a round: review bots only

- `merge.py:548-565` — `_THREADS_QUERY` asks for `author { __typename login }`.
- `merge.py:609-614` — new `_author_type`; `merge.py:663-672` — each thread gets
  `author_type` beside `author`. `association` is kept (brief: the only change #838's
  output sees is the new key); its comment now says no round decides on it.
- `merge.py:567-582` — new `_CHANGE_REQUESTS_QUERY` (`latestOpinionatedReviews(first: 100)`,
  no `writersOnly`); `merge.py:686-712` — new `change_requests(pr_url)`: `[{"login",
  "type"}]` for CHANGES_REQUESTED nodes, `None` on a failed query, an unreadable answer or
  `hasNextPage` other than `false`. Same `gh api graphql --hostname` shape as
  `_review_threads`. `_remarks_block`, its `latestReviews` read and the
  `merge-remarks.json` keys are untouched.
- `config.py:404-410`, `:789-799`, `:916` — `[driver].review_bots`, a tuple, default `()`.
  Malformed as a whole (not a list, a non-string entry, or an entry empty once lower-cased
  and a trailing `[bot]` dropped: `""`, `"[bot]"`) → one `config:` warning naming the value,
  read as empty, the way `remark_rounds` falls back (`config.py:778-788`).
- `remark_round.py:239-270` — `_bare` (lower-case, drop a trailing `[bot]`), `_bots`,
  `_is_bot` (`__typename == "Bot"` AND a listed login; a deleted account is never one),
  `_tid`, `_bot_thread` (an object with a string id and a bot author).
- `remark_round.py:306-336` — `_human_remarks`: what holds the PR for the human, read on
  the RAW `threads` value: threads not a list (unknown, `?`), any entry that is not a bot
  thread (id-less entries included, listed with `?`), the change-request read returning
  `None`, any non-bot change request, or `reviewDecision == "CHANGES_REQUESTED"` with an
  empty read. The change-request read happens here and only here.
- `remark_round.py:461-611` — `open_round` in the brief's order: knob (`:490-492`), PR
  (`:493-496`), remarks file for this PR (`:497-499`, narrowed to absent / unreadable /
  not an object / another PR), unreadable record (`:501-504`), cap (`:505-509`, lists the
  raw threads), the hold (`:510-515`), the empty-list return (`:516-517`), then #921's
  checks unchanged. The hold line names the PR, each held thread (`id path:line by
  <author>`) and change request (`changes requested by <login>`), and says they are the
  human's to answer; no body text.
- Removed: `ELIGIBLE`, `IGNORED`, `_eligible`, `_ignored_text`, `ignored_threads`, the
  `ignored: non-collaborator` status, the "Not answered (non-collaborator)" reply-plan row,
  and the collaborator wording in docstrings and lines (`remark_round.py` module docstring,
  `_carry_forward`, `_this_round`, `record_reply_plan`, `reply_problems`; `flow.py` stop line;
  `cli.py:1332-1334`; `state.py:58-59`; `config.py:397-402`).

### 2. The round publish

`publish.py:165-171` dispatches a live round to `_publish_round` (`publish.py:610-893`)
before the COMPLETE guard and the `Onto branch` dispatch. Step numbers in the code comments
are the brief's:

1. `:650-654` not COMPLETE → `line`, rc 1 (as before).
2. `:656-688` record checks, naming the field. Uses `remark_round.pushed_entry`
   (`remark_round.py:170-189`) for the `pushed` shape.
3. `:690-693` already done → `line`, rc 0.
3a. `:695-704` the snapshot: `patch.diff` read once into memory; written to a temp file
   under `tempfile.mkdtemp()` at `:777-781`, removed in the `finally` at `:866-869`.
4. `:706-719` empty delta → `pushed[N] = "no-change"`, rc 0.
5. `:721-726` gitlink → refused (`worktree._GITLINK_RE`).
6. `:733-760` dry run → the plan.
7. `:762-775` `_check_repo(..., {"origin"})`, then `gh pr list --head <branch> --state
   open` via `_existing_pr`; the URL must equal the record's.
8. `:783-802` move the first publish's texts into `contribution[-1]` unless it holds them,
   `_ensure_texts`, `_t4_passes` once. `texts_prevalidated` is never read.
9. `:804-813` expected tree: `GIT_INDEX_FILE=<tmp>` + `read-tree <pinned>`,
   `apply --cached <snapshot>`, `write-tree`.
10. `:815-818` `_host_ci_passes(cfg, d, repo, "origin", pinned)`.
11. `:820-824` `git fetch origin <branch>`.
12. `:826-865` `worktree._overflow_path` + `worktree prune` + `worktree add --force --detach
    <tmp> <pinned>`; in it `apply --index <snapshot>`, `commit -s -F commit-msg.txt`; then the
    tree check, the only-parent check, the bundle-vs-snapshot check; then
    `push origin HEAD:refs/heads/<branch>` (plain). `overflow_remove` in the `finally`.
13. `:871-893` `remark-round.json` first (`remark_round._write`), then `publish.json` in one
    write (`leaves._replace_record`): `round_commits` appended, `merge_eligible_patch`
    rewritten to the snapshot's sha256 only when `merge_eligible is True`. A failed write
    says the sha, the file, and not to re-run publish. Then `record_mod.after_publish`, `line`.

`_git_says` (`publish.py:600-607`) turns git's stderr into the one-line "tool's message"
(the `error:` / `fatal:` / `!` / `remote:` lines, else the last line, else the exit code).

### 3. `line`, the flow, sign-off, stale wording

- `remark_round.py:192-221` — `line` keyed on `pushed_entry`: unpushed → "`pdca publish
  <id>` pushes it"; a sha → "round commit <sha> pushed to <branch>; … do them at the PR." +
  `ENDS`; `no-change` → "accepted with no code change; …" + `ENDS`; malformed → "its
  remark-round.json `pushed` entry cannot be read — check it before running `pdca publish
  <id>`"; other states → "its commit reaches the PR only once the round is accepted and
  published". DISCONTINUED unchanged.
- `flow.py:3583-3615` — in the in-wave round path, after `_drive_wave`, a COMPLETE round is
  published with `publish.publish(cfg, pid, dry_run=cfg.publisher.mode == "stub", by,
  today)` (no `texts_prevalidated`). The stop line: rc 0 → `line(p)`; rc ≠ 0 → "its round
  publish did not complete — see the publish line above" (no `line(p)`); raised → "its
  round publish raised (…); check remark-round.json's `pushed` before running `pdca
  publish <id>`". "Ignored (non-collaborator)" is gone.
- `flow.py:3505-3515` — publish-loop hold line drops `"; NOT published this run"`; comment
  rewritten. `flow.py:497-498` and `flow.py:667-668` — stale "publish refuses a round"
  comments rewritten (the second is in `_publish_bundle`, same claim; not listed in the
  brief but equally stale).
- `cli.py:1572-1597` — the live-round refusal now fires only for DISCONTINUED or a COMPLETE
  round that is not being published (`--no-publish`); an accept goes on to
  `publish.publish`. For a live round the generic "re-run `pdca publish`" line is not
  printed after a failed publish (it would contradict "do NOT re-run" after a failed
  record write).
- `merge.py:847-857` — refusal wording "held until the round ends"; comment rewritten.
- `merged.py:62-66`, `:72`, `:116` — "has reached no PR" → "merged nowhere yet".
- Not listed in the brief but stale after a pushed round, so fixed: the dependent hold line
  `flow.py:906-909` ("whose work no PR holds yet" → "whose work is merged nowhere yet"),
  and the `_runnable` / `holds` docstrings (`flow.py:706-709`, `:3232-3236`). No other suite
  pins that wording (grep'd).
- Docs: `docs/07-crosscutting.md:1134-1150` (who opens a round), `:1180-1201` (how its
  commit reaches the PR, the checkout untouched), `:1202-1206` (dependents), `:1215-1220`
  (how a round ends); `docs/09-configuration-reference.md:59-60`;
  `template/pdca.toml.jinja:210-230`.

## Decisions and deviations the human should look at

1. **Leg (g)'s "the flow prints the cap line" does not happen on a real re-run, and I did
   not add code to make it.** On the second `flow.flow_ids([P, Q])`, P is COMPLETE, so the
   flow skips it as terminal; the pre-wave merge (`flow._merge_prereqs`) takes it (its
   marker hash was moved to the round's patch) and `merge._merge_one` refuses it with
   `line` (which names the sha) — but `open_round` is only ever called after `merge_wave`
   stops in-wave (`flow.py:3574-3575`), so no cap line is printed. Also, the reopen archives
   `merge-remarks.json` into `iteration-v1/` (it is in `state.DOWNSTREAM_OF_BRIEF`), so on a
   re-run there is no "earlier run's merge-remarks.json" at the top level for a hold line to
   come from. I checked this on the unchanged base first (a probe run of #921's own re-run
   test: "already terminal (COMPLETE), skipped", Q held, no `open_round`). The brief's Flow
   section lists exactly what changes in `flow.py`, and calling `open_round` from the
   pre-wave path would be new behaviour there, so I did not add it. Leg (g) asserts what is
   true (refusal names the sha, "held until the round ends", no hold line, no
   `latestOpinionatedReviews` call, nothing pushed, Q not built) and then proves the
   ordering the brief wants by calling `remark_round.open_round` directly with a remarks
   file (a person's thread in it) put back: the cap line comes back, no hold, no review read.
   If the human wants the flow to print the cap line on re-runs, that is a flow change for
   a follow-up.
2. **Dry run on an empty delta writes nothing.** The brief's order puts step 4 (record
   `no-change`) before step 6 (dry run), which would make a dry run (stub publisher, or
   `--dry-run`) write `remark-round.json`. "dry_run → … write or push nothing" wins:
   step 4 under `dry_run` prints what it would record and returns 0 (`publish.py:708-712`).
3. **`round_commits` checked at step 2.** Step 13 must append to it and never replace it; a
   `publish.json` whose `round_commits` is not a list would otherwise fail only after the
   push. Checked with the other record fields before anything is done (`publish.py:685-686`).
4. **A missing `patch.diff` is an empty delta** (→ `no-change`), as `merged.has_patch` and
   `remark_round._changed_files` already read it. An unreadable one fails step 3a.
5. **Host CI (step 10) reads the bundle's `patch.diff`**, through `worktree.for_publish`,
   as the brief specifies (the snapshot users are steps 4, 5, 9, 12, 13). A file changed
   during step 8 and changed back before step 12 would leave host CI having certified other
   bytes than the commit; only a hook running between 10 and 12 could do that. Not closed.
6. **The step-7 / step-8 order** follows the brief: the open-PR lookup runs before any text
   is moved or drafted (leg (l) checks no draft happened).
7. **`test_merge_remark_round_open.py` (#921's suite) had to change more than leg (j) lists.**
   Besides bot threads (`__typename: Bot`, logins in a new `BOTS` list set on the config)
   and the GraphQL stub answering `latestOpinionatedReviews` by query text, the brief's own
   design changes what that suite asserted: `line`'s new wording (the `ACCEPTED` constant;
   `ENDS` now only on pushed / no-change lines), the dropped `"; NOT published this run"`
   suffix, and an accepted round now going on to its publish (in the flow and in
   `signoff --accept`). I kept that suite about #921 (opening, building, the reply plan):
   its fake host answers `gh pr list` with no open PR, so the round's publish stops at its
   open-PR step and pushes nothing, and its "nothing pushed" assertions keep their meaning.
   Removed: T9 (the non-collaborator thread; a non-bot thread now holds, which the new file
   tests), and the `assertNotIn("pdca publish", …)` checks (the line now rightly names it).
   Rewritten: `test_m_signoff_accept_on_a_live_round…` (now goes on to the publish), the
   `test_m_after_the_rounds_accept…` publish call (now the round path), the "round ends"
   test (now: the stop line after a failed publish carries no `line`, a later hold line
   does), the empty-delta cleanup/revert test (now sees the `no-change` line, with `ENDS`).
   Four test names that became false were renamed (`test_a_review_bot_block…`,
   `test_m_a_round_accepted_later_is_never_published_the_ordinary_way`,
   `test_m_signoff_accept_on_a_live_round_goes_on_to_its_publish`,
   `test_m_an_accepted_round_not_on_its_pr_says_publish_pushes_it`). 61 tests, all green.
8. **How the criterion's "none recorded" checks are scoped.** The first, ordinary publish
   of P really runs (new-PR path), so it pushes with `--force-with-lease` and calls
   `gh pr create`, and the merge step calls `gh pr ready` and `gh pr merge` (that refusal is
   what opens the round). Criterion (1)'s "no forced push" and (3)'s "no `gh pr merge`" are
   therefore checked on every call after P's merge refusal, and (1)'s "no `gh pr create` /
   `edit` / `ready`" on the round publish's own calls. No GraphQL mutation is checked over
   the whole run.
9. **C4 will run both changed test files.** `engine/scripts/run-verify.sh` collects every
   changed `template/tests/*.py`, so #921's updated suite runs in both legs too. It loads on
   the base (no new symbol imported) and fails there on its assertions (its bot threads open
   no round under #921's collaborator rule), so it does not make the red leg UNVERIFIABLE.

## Red → green, and the three questions

Run through the project's own gate scripts (from the instance root, with `timeout`):

- **C4** `engine/scripts/run-verify.sh` (`PDCA_BUNDLE` = this bundle, `PDCA_WORKTREE` = the
  worktree): green leg — `test_merge_remark_round_open` 61 tests OK,
  `test_merge_remark_round_publish` 16 tests OK; red leg (production hunks reverted, tests
  kept) — 61 tests FAILED (47 failures, 5 errors), 16 tests FAILED (41 failures, 11 errors);
  no module failed to import. `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`.
  The script restores the full patch on exit; I checked the worktree is base + patch after.
- **T2** `engine/scripts/run-docs-check.sh`: `lint_docs: OK`, `render_site: link audit OK`.
- **T3** `engine/scripts/run-suite.sh`: root suite 52 tests OK (render + update-compat, so the
  `pdca.toml.jinja` change renders and updates), driver suite 3078 tests OK (2 skipped).
  Re-run on the final code after a late rename (`pushed` → `pushed_entry`) and the last
  test additions: root suite 52 tests OK, driver suite 3078 tests OK (2 skipped),
  `PDCA-EVIDENCE: root suite OK, driver suite OK`, exit 0.
- The named suites of leg (j) — `test_publish*.py`, `test_merge.py`,
  `test_merge_review_remarks.py`, `test_merge_resume_stranded_prereq.py` — are unedited and
  green, as are every `test_flow_*`, `test_merge*` and `test_merged.py` (879 tests).
- `patch.diff` applies cleanly to `ef54eff` (checked with `git apply --cached --check` in a
  scratch index) and reverses cleanly against the worktree.

- **(a) Genuine red?** Yes. I exported the untouched base source (`git archive HEAD
  template/src` into `.scratch/base/` inside the worktree) and ran the new test against it
  with the final test file kept: all 16 tests fail (41 failures, 11 errors across
  sub-tests, the same counts as C4's red leg); all 16 test methods appear among the
  failures, none passes, and no `_FailedTest` (import failure). They fail on assertions — the
  module loads (only modules are imported; `review_bots` is set as a plain attribute and read
  with `getattr`). Most legs fail because #921 opens no round for bot threads (they carry
  `authorAssociation: NONE`), leg (d) because no `config:` warning is given, leg (n)
  because no hold line is printed.
- **(b) Production path?** Yes. The run is `flow.flow_ids` with the real driver, real
  worktrees, the real first publish (`flow._publish_bundle` → `publish.publish` new-PR path:
  real `git push`, `gh pr create` answered by the stub), the real merge step and
  `remark_round.open_round`, and the real round publish (`publish._publish_round`) against a
  real bare origin. Only the model leaves (builder, reviewer, sign-off, publisher texts) and
  `gh` are stubbed; `publish.publish` is wrapped only to dirty and snapshot the checkout
  around the real call. `cli` legs go through `cli.main([...])` with `Config.load` returning
  the fixture config.
- **(c) Fixture includes the fault?** Yes: the moved branch is a real commit pushed to the
  bare origin by the scratch clone, the rejecting push is a real `pre-receive` hook on the
  bare origin, the commit hooks are real `pre-commit` / `post-commit` scripts in the
  checkout's `.git/hooks`, the dirty checkout is real staged / unstaged / untracked /
  ignored files plus a local `fix/50` at another commit and `status.showUntrackedFiles=no`,
  and the host-CI command really runs and records the tree it saw.

### Mutation checks (each run in a scratch copy of `src`, `.scratch/mut/<name>`)

Each mutation below turned the named leg red; all were reverted (they only ever lived in
the scratch copy):

| mutation | caught by |
| --- | --- |
| drop the tree check | (m) hook rewrites a.py (+ patch.diff) |
| drop the bundle-vs-snapshot compare | (m) publisher leaf edits patch.diff |
| drop the only-parent check | (m) post-commit hook adds a commit (added for this) |
| `push --force-with-lease` | criterion (1) |
| accept any open PR, not the recorded URL | (l) another PR |
| rewrite the marker hash even when unmarked | (h) no merge marker |
| run the hold before the cap | (g) direct `open_round` call |
| skip the change-request read | (k), (n) |
| bot = listed login only (no Bot type) | (b) a person with a listed bot's login |
| no `[bot]` stripping | (c) |
| `git apply --index` in the operator's checkout | criterion (4), (o) |
| skip T4 | (h) T4 row failing |
| texts not moved into the archive | criterion (1) |
| append `line(p)` after a failed publish | (e) |
| query `latestReviews` instead | (n) |

## Commit-readiness

The target has no formatter or pre-commit config (`.pre-commit-config.yaml` absent, no
`core.hooksPath`, no installed hooks); CONTRIBUTING.md asks for DCO sign-off (`git commit
-s`) at commit time. Added lines are at most 100 characters, matching the files.

## Housekeeping

- `.scratch/` in the worktree holds my probe scripts, the base export and the mutants. It
  is untracked and not in `patch.diff`; the harness reclaims the worktree.
- While checking test sizes I ran `ls` on `results/issue_922/iteration-v6/` by mistake. I
  read none of its files and used nothing from it.
