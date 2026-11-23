# Build notes — issue 922 / merge-mode-remark-round-publish

Target: eduralph/pdca-harness @ main, folded base `ef54eff` (main + #921), worktree
`/home/eddie/pdca/pdca-harness.pdca-wt`. All `path:line` below are on the patched tree.

## What changed and why

Two parts, as the brief binds them: who opens a round (review bots only), and pushing an
accepted round to its PR.

### 1. Review bots open a round; anything else leaves the PR to the human

- `template/src/pdca_harness/config.py:404-412` — new field `review_bots: tuple[str, ...] = ()`.
  `:791-801` reads `[driver].review_bots`; a malformed value prints a `config:` warning naming
  it (`{value!r}`) and reads as `[]`, the way `remark_rounds` falls back (`:785-790`).
  `:918` passes it to `Config`.
- `config.py:956-973` — `bot_login` (lower case, one trailing `[bot]` dropped) and
  `review_bot_logins` (the whole value is malformed when it is not a list, or any entry is not
  a string or is empty once compared, so `"[bot]"` can never match a deleted account's `""`).
  One definition, used by `Config.load` for the warning and by `remark_round` for matching.
- `template/src/pdca_harness/remark_round.py:241-254` — `_bots` (re-validates at match time,
  so a `Config` built in-process with a malformed value also names no bot: fail closed),
  `_by_bot` (a deleted account's `""` is never a bot), `_recordable`.
- `remark_round.py:269-302` — `_remarks` now returns the raw file; `_not_the_bots` lists,
  from the RAW `threads` list (before any entry is dropped), every thread that is not an
  object, has no non-empty string id, or whose author is not listed (`<id> <path:line> by
  <author>`, `?` for what is missing), then each change request by an unlisted login
  (`""` → `?`), or `reviewDecision == CHANGES_REQUESTED` with `changes_requested_by` empty.
  A listed bot's change request is not listed. `changes_requested_by` that is not a list
  reads as "someone, unknown" (fail closed).
- `remark_round.py:465-477` (`open_round`) — the hold runs right after "threads non-empty",
  before the record is read and before any fetch, archive or write, so the run stops exactly
  as #838 leaves it (P unmerged, Q unbuilt) with one line:
  `remark round not opened for <PR>: T3 c.py:7 by alice — not from a [driver].review_bots
  login, so the human's to answer at the PR; this run leaves the PR unmerged and its
  dependents unbuilt`. #921's remaining checks (cap, new ids, pushed, worktree, passes,
  fetch, `_not_only_pushed_here`) follow unchanged, on the now all-bot thread list
  (`:477-493` and on). The record (`:553-560`) keeps every thread `open` with its body.
- Removed: `ELIGIBLE`, `IGNORED`, `_eligible`, `_ignored_text`, `ignored_threads` (#921's
  `remark_round.py:78-81`, `:186-188`, `:203-204`, `:925-931` on the base), the "Not
  answered (non-collaborator)" block of `record_reply_plan`, the flow's "Ignored
  (non-collaborator)" part (`flow.py:3590-3592` on the base), and the collaborator wording in
  docstrings and lines (`_this_round` `:791`, `record_reply_plan` `:953`, `reply_problems`
  `:1000`, `_carry_forward`, module docstring).
- The known limit (only a thread's first comment is read) is written into the module
  docstring and `docs/07-crosscutting.md:1144-1146`; nothing here resolves or merges.

### 2. The round publish

- `template/src/pdca_harness/publish.py:158-165` — #921's refusal is replaced by a branch to
  `_publish_round` for any live round.
- `publish.py:617-790` (`_publish_round`), in the brief's order:
  - not COMPLETE → `line` + rc 1 (unchanged text); `pushed[str(rounds)]` exists → `line`, rc 0;
    empty/missing `patch.diff` (`merged.has_patch`, unreadable → failing step) → no commit,
    `pushed = "no-change"`, the no-change line, rc 0 (dry run: says so, writes nothing);
  - texts (`_round_texts`, `:793-811`): the first publish's `commit-msg.txt` /
    `pr-description.md` move into the round's archive (`remark_round.round_archive`, the last
    `contribution` entry, validated against `iteration-v\d+`) unless the archive already holds
    that name — then `_ensure_texts` / `_t4_passes` exactly as the spine does, honouring
    `texts_prevalidated` (`:724-736`);
  - `_check_repo`, then the open-PR lookup (`gh pr list --head <branch> --state open`,
    `_existing_pr`, owner from `_fork_owner(repo, "origin")`, as `_publish_stacked` does at
    `publish.py:499-541`) — no open PR is a failing step (`:739-743`);
  - host CI with `pinned_head` as its base ref (`:747`), never the fetched `origin/<branch>`;
    `_pin_checkout` is not used: the checkout names `pinned_head` directly (`:697`);
  - stash/restore (`:752-770`); steps (`:693-704`): `git fetch origin +refs/heads/<b>:refs/remotes/origin/<b>`
    (branch-specific, see below), `checkout -B <b> <pinned_head>`, `apply`, `add --all`,
    `commit -s -F commit-msg.txt`, `rev-parse HEAD`, `git push origin HEAD:<b>` (plain);
  - any failing step → one line `publish: issue_N — remark round K for <PR>: <step> failed —
    <git's message, hint: lines dropped>; nothing was pushed or recorded. Retry with
    `pdca publish N`.` (`failed`, `:650-653`; `_git_said`, `:831-837`; the step loop `:755-768`);
  - after the push, in order: `remark_round.record_pushed` (`remark_round.py:205-215`,
    `_write`, threads untouched), then `_record_round_commit` (`publish.py:814-828`: one
    `leaves._replace_record` write, every key kept, `round_commits` appended, the marker hash
    rewritten only when `merge_eligible is True`; never sets `merge_eligible`). A failed write
    prints one line naming the sha, the file, "already on the PR", and "do NOT re-run
    `pdca publish N`" plus what to record by hand (`:772-786`). No recovery code.
  - success: the round's line (names the commit and the PR) and the #317 recording call-in,
    as the other publish paths do (`:787-790`).
  - dry run (`:706-722`): open-PR lookup command, texts note, host CI at `pinned_head` (always
    printed, with the declared count, so the plan says where CI would run even with none
    declared), stash note, every git step, the plain push; writes and pushes nothing.
- `remark_round.py:190-202` — `pushed(rec)`: the one place "this round is done" is read from
  (`pushed[str(rounds)]`); `:90` `NO_CHANGE`.
- `remark_round.py:163-187` — `line`: COMPLETE with no entry → "accepted; its commit is not on
  the PR yet — `pdca publish <id>` pushes it"; sha → "round commit <sha> pushed to <branch>;
  replying to and resolving its threads and merging are not available yet — do them at the
  PR. ENDS"; `no-change` → "accepted with no code change; …. ENDS". Other states unchanged.
- `template/src/pdca_harness/flow.py:3592-3595` — in the in-wave round path, after
  `_drive_wave` re-drives P: if P is COMPLETE, `publish.publish(cfg, iid, by, today)` inside
  `_isolate`. The stop line (`:3596-3601`) carries `remark_round.line(p)` and no Ignored part.
  The ordinary publish loop still skips a live round (`:3505-3515`, comment updated).
- `template/src/pdca_harness/merge.py:786-795` — the live-round refusal now ends "it is held
  until its remark round ends" (true for pushed and unpushed rounds); comment updated.
- `template/pdca.toml.jinja:210-233` — `remark_rounds` comment rewritten; commented
  `review_bots = ["chatgpt-codex-connector"]` example beside it, saying rounds need both.
- `docs/07-crosscutting.md:1134-1146`, `:1180-1197`, `:1198-1202`, `:1211-1213` — who opens a
  round, how its commit reaches the PR, failures, no-change, already pushed, the known limit.

### Small wording fixes the push made false (outside the listed scope; flag at sign-off)

- `template/src/pdca_harness/revert.py:41-49` — user-facing line said patch.diff is "the
  round's change, which no PR holds"; false after a push. Now "patch.diff is only the
  round's change, and the PR also holds the accepted attempt…".
- `flow.py:909` — the dependent's hold line said "whose work no PR holds yet"; now "whose work
  is not merged". Docstring `:705-710` and comment `:833-836` likewise.
- `docs/09-configuration-reference.md:59-60` — `remark_rounds` row said "collaborator review
  threads"; added a `review_bots` row.
- Comments only: `state.py:58-63`, `cli.py:1333`, `cli.py:1572-1576`, `merge.py:634-637`
  (the `association` field is still recorded, but nothing reads it now).
- NOT touched (brief: cite `merged.py` as it stands): `merged.py:62-64`, `:70`, `:114` still
  give "its work has reached no PR" as the reason a live round reads as not merged. After a
  push that reason is stale (the behaviour is right: the round is still live). Comment-only
  follow-up if the human wants it.

## Alternatives ruled out (with cost)

1. **Reuse `_publish_stacked` for the round.** It pins host CI and the checkout to the fetched
   `<remote>/<branch>` (`publish.py:507`, `:550-554`), which the brief forbids; it fetches the
   whole remote (`:506`), which does not fail on a deleted branch, so the plain push at `:513`
   would recreate it (leg e); it rewrites `publish.json` from scratch with `mode: "stacked"`
   (`:572-580`), dropping `new-pr`, `merge_eligible` and every other key the brief says to
   keep; it streams git output and prints "step failed: <cmd>" rather than one line with
   git's message and the retry. Making it serve both would mean 5 conditionals (base commit,
   fetch refspec, record writer, failure line, sha read) inside the path stack mode (#54)
   depends on, each a regression risk there; the separate function is ~175 lines and leaves
   stack mode byte-identical. Steps, stash/restore, owner/lookup and host-CI call are mirrored.
2. **`git fetch origin` (plain) as the first step**, as `_publish_stacked` does. Ruled out by
   leg (e): with the branch deleted, the plain fetch succeeds and `git push origin HEAD:<b>`
   creates the branch again. The branch refspec fetch fails with git's own "couldn't find
   remote ref", which is the step failure the brief asks for.
3. **Calling the round publish from `pdca signoff --accept`** (`cli.py:1577-1580` returns
   before the publish call at `:1586` for a live round; the brief's `:1576` / `:1585` on the
   base). The brief names only the flow's in-wave path as a caller,
   so the sign-off keeps stopping with the round's line, which now names `pdca publish <id>`.
   Consequence: the brief's sentence that `pdca signoff <id> --accept` with a stub publisher
   reaches the round's dry run does not hold for a live round; only `pdca publish <id>
   --dry-run` does (leg i tests that one). One-line change if the human wants it otherwise.
4. **Treating an empty string id as recordable.** `_remarks` on the base already dropped
   `id: ""`; an empty id counts as "no id" in the hold, so such a thread holds the PR instead
   of being silently dropped.

## #921's test (`template/tests/test_merge_remark_round_open.py`)

Updated to bot threads: T1/T2 authored by `lint-bot` / `codex-bot` with association NONE,
`cfg.review_bots` set; T9 (the ignored non-collaborator) removed — that design is dropped,
and an unlisted thread now holds the PR (new test legs a/b). `leaves.run_publish` is stubbed
(the in-wave round publish now drafts texts; the command publisher has an empty argv). Its `gh`
stub answers `gh pr list` with nothing (its existing default), so the in-wave publish there
stops at the open-PR lookup and pushes nothing; the docstring says so. Line expectations
follow the brief's new `line` (names `pdca publish <id>`). Two cases that tested removed
behaviour were rewritten and renamed: `..._every_publish_refuses_with_the_round_line` →
`test_m_a_round_accepted_in_a_later_run_is_left_to_pdca_publish`, `..._says_the_round_ends_
only_after_its_pr_merged` → `..._names_the_way_to_push_its_commit`. The empty-delta case now
expects `pushed = {"1": "no-change"}` and the no-change line.

## Refuting my own test

- **(a) Genuine red? Yes.** `engine/scripts/run-verify.sh` (the instance's C4 gate) on the
  final patch: green 61 + 27 OK; red leg (production hunks reverted with `git apply -R
  --exclude=tests/* --exclude=template/tests/*`, tests kept): new test 27/27 FAIL on
  assertions (no import errors — the test imports only modules), #921's test 47 failures +
  5 errors. The criterion case fails at its first check, "no `remark-round.json`": on the base
  #921 opens no round for bot threads with association NONE — the brief's falsifiability.
  Second check that the publish half binds on its own: reverting ONLY `publish.py` (bot
  trigger kept) turns all 15 publish cases red while the trigger-only cases (a, b, d, k-human)
  stay green.
- **(b) Production path? Yes.** `flow.flow_ids` with the real driver, worktrees, merge step
  (#838 remarks file written by the real `merge._remarks_block`), the real `open_round` and the
  real `publish.publish` → `_publish_round` running real git against a bare origin; `cli.main`
  for `publish` / `publish --dry-run`. Stubbed: the model leaves (builder, reviewer, sign-off,
  publisher), `gh` (the host), the first attempt's publish (`flow._publish_bundle`, as #921's
  test does, but with a plain push), `merge._sleep`.
- **(c) Fixture includes the fault? Yes.** Moved branch: a real commit pushed to the bare
  origin from the scratch clone. Deleted branch: real `git branch -D` on origin. Refused push:
  a real `pre-receive` hook in origin. Closed PR: `gh pr list --state open` answering `[]`.
  Failing host CI: a real command exiting 1. Write failures: `OSError` raised from the real
  `remark_round._write` / `leaves._replace_record`. Host-CI tree: recorded by the command from
  the tree it ran in (scratch index), compared with trees built independently in the scratch
  clone.

## Runs (all through the instance's wrappers or the commands they use)

- C4 `./engine/scripts/run-verify.sh` → `PDCA-EVIDENCE: C4 PASS — red without the fix, green
  with it` (twice; final patch included). Worktree checked equal to base + patch.diff after.
- T2 `./engine/scripts/run-docs-check.sh` → docs lint clean, site render + link audit clean.
- Root suite (`.venv/bin/python3 -m unittest discover -s tests`, as run-suite.sh runs it) →
  52 OK, nothing skipped (copier rendered the changed `pdca.toml.jinja`).
- Offline driver suite (`PYTHONPATH=src python3 -m unittest discover -s tests`) → 3086 OK,
  2 skipped (before the last test-only edits and a 3-line reorder in `_publish_round`; the
  two round test files re-ran green after those, and the final T3 run is below).
- Publish / merge / flow / revert / cleanup / config / host-CI suites → 973 OK.
- T3 `./engine/scripts/run-suite.sh` → `PDCA-EVIDENCE: root suite OK, driver suite OK`
  (root 52 OK; driver 3089 OK, 2 skipped). One message string in `_publish_round`'s T4
  failure line changed while it ran; the C4 run after it (final `patch.diff`, byte-checked
  against the worktree) is green 61 + 27 and red 52/61 + 27/27.

No formatter or commit hook is configured in the target (no `.pre-commit-config.yaml`, no
`core.hooksPath`, no ruff/flake8 in CI); new lines keep the 100-column convention (the only
longer added lines are two Markdown table rows, like their neighbours).

## For the human at sign-off

- No external dependency was missing; nothing to declare.
- Size: `patch.diff` is about 148 KB, over this instance's `[driver.size_signal] patch_kb =
  125`, so Check's size backstop will likely raise a §6 row recommending iterate-plan. Where
  the bytes are (diff bytes per file): the new test 43 KB, #921's test 36 KB, `remark_round.py`
  25 KB, `publish.py` 15 KB, everything else under 8 KB each. I did not trim context lines or
  tests to get under it. The brief already weighed splitting the bot rule from the publish
  (plan-reviewer 1) and left that call to sign-off.
- The brief asks for #840 and #922 to be annotated on the tracker before publish — not done
  here (not the builder's step).
- Accepted limits written into the code and docs: a human reply inside a bot thread is not
  seen; a rewind of the PR branch to an ancestor of `pinned_head` fast-forwards with the
  certified tree.
- `line` for an in-progress round still ends "round publish not available yet" (brief:
  "other states unchanged"), and an accepted empty-delta round not yet recorded reads "its
  commit is not on the PR yet" until `pdca publish` records `no-change` (brief wording).
- I wrote one stray file outside the harness roots by mistake: `/tmp/pdca-922-suite.log`
  (a unittest log of the 973-test run). Harmless; delete it if you like.
