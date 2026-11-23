# Build notes — issue 922 / merge-mode-remark-round-publish (attempt 9)

Target: eduralph/pdca-harness @ main, built on the folded base (main + #921), worktree
`/home/eddie/pdca/pdca-harness.pdca-wt` at `ef54eff` ("pdca-integrate: issue_921").
All `path:line` below are on that tree with this `patch.diff` applied.

The iteration-8 sign-off kept attempt 8's design and asked for six focused fixes, "each with a
test that goes red when the fix is reverted", and no redesign. So this attempt is attempt 8's
patch (`iteration-v8/patch.diff`, applied unchanged first; it applies cleanly to `ef54eff`) plus
those six fixes. I read only `iteration-v8/patch.diff` and `iteration-v8/build-notes.md` (my own
previous rationale), not the reviews. Everything attempt 8's notes say about the main path
still holds; nothing outside the six items changed (interdiff: 10 files, +261/−75, of which
the test file is +124/−21).

## What changed, by carry-forward item

### 1. Host CI certifies the pushed tree (C5)

- `worktree.py:598-599` — `for_publish` takes a keyword `expect_tree`. When given, after the
  worktree is made and the patch applied, `worktree.py:655-662` works out the tree the
  worktree's files make and refuses (`WorktreeError`, so the overflow is torn down) unless it
  equals `expect_tree`. The refusal names both trees: "the tree made for the host-CI gate is
  ba616518ed6a, not a7f9d8c3521a + patch.diff (be0cb49ebe7a) — a checkout hook changed it, so
  the declared CI would not run on the tree the push publishes".
- `worktree.py:669-684` — `_tree_of`: a throwaway index (`GIT_INDEX_FILE` in a temp dir),
  `read-tree <base_commit>`, `apply --cached <patch>`, `add --all`, `write-tree`, run in the CI
  worktree. Choices:
  - `read-tree <base_commit>`, not `HEAD`: a hook could move the worktree's HEAD.
  - A fresh index, not a copy of the worktree's own: a hook could set `assume-unchanged` /
    `skip-worktree` bits there that make `add` skip its edit. Cost: every file is re-hashed
    once (no stat cache); fine for a pre-push gate that then runs CI.
  - `apply --cached` before `add --all`, so a file the patch adds is tracked even if an ignore
    rule matches it (otherwise a false mismatch).
  - The worktree's own index is never written, so the CI commands see the worktree exactly as
    before this change.
  - git's output is read as bytes (`worktree.py:681`), so an odd file name cannot raise.
- `publish.py:1377-1379`, `:1427-1430` — `_host_ci_passes` takes `expect_tree` and passes
  `patch` / `expect_tree` to `for_publish` only when given, so the new-PR and stacked paths
  (`publish.py:399`, `:556`) make exactly the call they made before (`test_host_ci.py` stubs
  `for_publish` with three positional arguments).
- `publish.py:826-830` — step 10 passes `expect_tree=expected` (the step-9 tree).
- Docs: `docs/07-crosscutting.md:1190-1192`; docstrings at `publish.py:628-629`,
  `:1396-1398`, `worktree.py:603-606`.
- Test: leg (p), case "a post-checkout hook edits a file outside the patch"
  (`test_merge_remark_round_publish.py:1018-1027`, `:1051-1058`). A real `post-checkout` hook
  in the operator checkout's `.git/hooks` that exits 0 and appends to `c.py` (the patch
  touches `a.py` and `d.py`), installed just before the round's publish. Asserts: no host-CI
  command ran during the round's publish (the recorder's log did not grow), the stop is at
  "the host CI gate", the refusal says "a checkout hook changed it", nothing pushed or
  recorded, criterion (4)'s checkout snapshot unchanged, no worktree left.
  Red with the check removed: the CI command ran on tree `ba61…` (the stamped one), not the
  round's `be0c…`, and the push went through with `be0c…` — the exact gap the sign-off named.

Alternative weighed (removes the cause rather than guarding): run `worktree add` for the CI
tree with hooks off (`git -c core.hooksPath=<empty dir> worktree add …`), about 3 lines in
`for_publish`. Not chosen: the sign-off asked for the tree check by name; turning hooks off
in the shared `for_publish` would also change the new-PR and stacked paths (outside the
brief's scope), and it would silently skip a post-checkout hook an operator relies on to set
up the CI tree (installing dependencies into ignored paths), which the check still allows.

Known limits of the check, not changed: ignored files are part of no git tree, so a hook that
writes only ignored files is not seen; a target checkout using sparse checkout would make
`add --all` see the absent files as deleted and refuse (fails closed, never a false pass).

### 2. Malformed change-request data is unknown, not empty (C5)

- `merge.py:686-700` — `_standing_review(node)`: `(state, {"login", "type"})`, or None when the
  node is not an object, its `state` is not a string, it has no `author` key, or its author
  is neither null nor an object with a string `login` and `__typename`. `author: null` stays
  readable: it is how GitHub answers for a deleted account (`login` "", `type` None, so a
  change request by one still holds, listed as `?`).
- `merge.py:728-734` — `change_requests` returns None (unknown) when `nodes` is not a list or
  any node cannot be read, whatever its state; only then does it filter CHANGES_REQUESTED.
  Before, `nodes: {}` iterated as empty (no request: the round opened) and a node without a
  `state` was skipped.
- Test: leg (k), three new held cases (`test_merge_remark_round_publish.py:867-874`):
  `nodes: {}`, a review with no state, a review with no author (`{"state": "APPROVED"}`). Each
  sits beside T1 and T2, so a reader that calls them "none" opens the round; all three must
  be held, "changes requested by ?". All three red with the old reader.

### 3. Non-UTF-8 patch with host CI declared

- `worktree.py:637-641` — `for_publish` reads the patch as bytes; the gitlink regex runs on
  `body.decode("utf-8", "replace")` (its header lines are ASCII, so detection is unchanged).
- `worktree.py:663` — the cleanup now runs on any exception, not only `WorktreeError`. This
  part has no test of its own: with the bytes read in place I found no input that raises
  anything else inside that `try`. I kept it because the new `_tree_of` call also runs inside
  it, and a leak there would break criterion (4)'s `git worktree list`. It changes only the
  failure path of a helper the new-PR path shares (no message or success-path change).
- Test: leg (p), case "a patch with a Latin-1 line" (`test_merge_remark_round_publish.py:81-82`,
  `:1028-1030`, `:1059-1064`): just before the round's publish, a hunk adding
  `latin.txt` with the bytes `caf\xe9 au lait` is appended to the bundle's `patch.diff`. With
  the fix the round publishes: no "round publish raised", no worktree left, checkout snapshot
  unchanged, the CI-recorded tree is `pinned_head` + that patch and equals the pushed tree.
  Red with `read_text` back: "its round publish raised (UnicodeDecodeError: 'utf-8' codec
  can't decode byte 0xe9 …)".

### 4. Cap before hold, locked

- `test_merge_remark_round_open.py:815-817` — `test_b_rounds_already_used_open_none_and_say_exhausted`
  now asserts no `latestOpinionatedReviews` call is recorded. Production already had the
  order (`remark_round.py:539` cap, `:542` hold). Red when I swap the two in a scratch copy
  (the call is recorded).

### 5. `review_bots` entries with whitespace

- `config.py:945-952` — `review_bot_login(login)`: strip, lowercase, drop one trailing
  `[bot]`; "" when nothing is left or whitespace remains inside. One helper for both sides:
  the config check (`config.py:796-802`, the whole value warns and reads as `[]` if any entry
  gives "") and the matcher (`remark_round.py:241-246`, `_bare` now calls it; imported at
  `:84`, which keeps "imports only `state` and `config` at load" true).
- Strip, not reject, for surrounding whitespace: `" codex-bot "` can match once stripped, so
  it is accepted without a warning. Whitespace inside (`"lint bot"`) or a blank entry can never
  match, so it warns, as `""` and `"[bot]"` already did. I did not add a full login
  character check (e.g. `"@codex-bot"` is still accepted and never matches): the sign-off
  named whitespace, and GitHub's login rules differ between users, apps and managed users.
- The warning text names the rule (`config.py:798-801`). Docs: `docs/09-configuration-reference.md:60`,
  `template/pdca.toml.jinja:228-230`.
- Tests: leg (c) (`test_merge_remark_round_publish.py:596-607`) now reads `review_bots` through
  the real config loader (`_load_bots`, `:582-594`) and adds `[" Codex-Bot[bot] "]` → no
  warning, the round opens for `codex-bot`. Leg (d) adds "a blank entry" `["codex-bot", "  "]`
  and "an entry with a space inside" `["codex-bot", "lint bot"]` → one warning, read as empty,
  held naming T1 and T2. Reverting `_bare` alone turns leg (c)'s padded case red; reverting the
  config check alone turns leg (d)'s two new cases red.

### 6. Docs and stop line after a failed record write (T5)

- `publish.py:887-916` — the line after a record write that fails post-push now lists every
  edit left to the human, with the values: `pushed["N"]` = sha in `remark-round.json` (only
  when that write failed; the `publish.json` failure gets `by_hand[1:]`), the sha appended to
  `round_commits`, and, when `merge_eligible` is True, `merge_eligible_patch` = sha256 of the
  snapshot (the bytes pushed). Example (remark-round.json failing):
  "… writing remark-round.json failed ([Errno 21] Is a directory: …). The commit is already on
  the PR: do NOT re-run `pdca publish 50`. Record it by hand: in remark-round.json, set
  `pushed["1"]` to "a41f…"; in publish.json, append "a41f…" to `round_commits`; in
  publish.json, set `merge_eligible_patch` to "399a…" (the sha256 of the patch.diff pushed),
  so the PR stays marked for it."
- `docs/07-crosscutting.md:1193-1195` — a branch moved on is refused by git; one rewound to an
  ancestor of the round's head is not refused (the push fast-forwards it).
  `docs/07-crosscutting.md:1202-1209` — the hand repair covers both records and the marker.
  The `_publish_round` docstring says both (`publish.py:641-648`).
- Test: `test_record_write_failing_after_the_push_lists_every_hand_repair`
  (`test_merge_remark_round_publish.py:1077-1106`), two subtests. The fault is real: a
  directory at the write's temp path (`.remark-round.json.partial` /
  `.publish.json.partial`), so the real `_write` / `_replace_record` fails after the real
  push. Asserts the commit is on origin with `pinned_head` as parent, the line names the
  sha, PR, "do NOT re-run", `round_commits` with the sha, the marker with the sha256 of
  `patch.diff`, `pushed["1"]` only in the remark-round.json case, the records as the failure
  left them, and the flow's "did not complete" stop line. Both red with attempt 8's line.
  (No leg letter: the brief lists this case without one.)

### Not changed, as the sign-off asked

The hold not seeing comment-only reviews or PR conversation comments by people, live-host
validation, and the linked-worktree ref sharing are untouched.

## Red → green, and the three questions

- **C4** — `engine/scripts/run-verify.sh` (`PDCA_BUNDLE` = this bundle, `PDCA_WORKTREE` = the
  worktree, run from the instance root with `timeout`) on the final `patch.diff`: green leg
  `test_merge_remark_round_open` 61 OK, `test_merge_remark_round_publish` 17 OK; red leg
  (every production hunk reverted, tests kept) 61 FAILED (47 failures, 5 errors; 52 of 61
  methods red), 17 FAILED (49 failures, 18 errors; **17 of 17 methods red**); no
  `_FailedTest`. `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`. Afterwards
  the worktree's tree equals base + `patch.diff` (`f9bf74b…`, compared through a throwaway
  index).
- **Per fix** — each fix reverted alone in a scratch copy of `src`
  (`.scratch/__pycache__/mut/<name>`, `PYTHONPATH` pointing there), run on its test method:

  | fix reverted | red | still green |
  | --- | --- | --- |
  | tree check skipped in `for_publish` | (p) post-checkout hook edits c.py | (p)'s other 4 cases |
  | `change_requests` back to the old filter | (k) nodes not a list; no state; no author | (k)'s other cases |
  | `for_publish` back to `read_text` | (p) Latin-1 patch | (p)'s other 4 cases |
  | hold before cap in `open_round` | open-suite (b) | — |
  | `_bare` back to `lower().removesuffix` | (c) padded entry | (d) |
  | config check back to the old test | (d) blank entry; space inside | (c) |
  | stop line back to "record it in {name}" | record-write, both subtests | — |

- **Cross-check** — the final test files against attempt 8's `src` (`git archive` of attempt
  8's tree): exactly the 10 new cases fail, the other 68 tests pass.
- **T2** `engine/scripts/run-docs-check.sh`: `lint_docs: OK`, `render_site: link audit OK`.
- **T3** `engine/scripts/run-suite.sh` on the final `patch.diff`: root suite 52 tests OK
  (render + update-compat, so the `pdca.toml.jinja` comment change renders and updates),
  driver suite 3079 tests OK (2 skipped). `PDCA-EVIDENCE: root suite OK, driver suite OK`,
  exit 0.
- Neighbour suites run directly with a timeout (`test_merge*`, `test_publish*`, `test_worktree`,
  `test_merged`, `test_host_ci`, `test_config*`, `test_flow_merged_prereq_*`): 473 tests OK.
  `test_publish*.py`, `test_merge.py`, `test_merge_review_remarks.py`,
  `test_merge_resume_stranded_prereq.py` and `test_host_ci.py` are unedited.

**(a) Genuine red?** Yes. C4's red leg fails all 17 methods of the new file on assertions, not
imports (the file imports only modules). Each of the six fixes, reverted alone, turns exactly
its own case red (table above), and the new cases fail on attempt 8's code.

**(b) Production path?** Yes. Every case runs `flow.flow_ids` (or `cli.main`) with the real
driver, worktrees, merge step, `remark_round.open_round`, `merge.change_requests`, the real
config loader for `review_bots`, and the real round publish with real `[gates] host_ci`
commands in the real `for_publish` worktree, pushing to a real bare origin. Only the model
leaves and `gh` are stubbed.

**(c) Fixture includes the fault?** Yes. The post-checkout hook is a real hook git runs at
`worktree add`; the Latin-1 bytes are really in the bundle's `patch.diff` that the publish
snapshots; the malformed review answers come back from the `gh api graphql` stub the real
reader parses; the record writes really fail on the filesystem after a real push.

## Commit-readiness

The target has no formatter or pre-commit config (`.pre-commit-config.yaml`, `pyproject.toml`,
`setup.cfg`, `ruff.toml`, `tox.ini`, `.flake8` absent), no `core.hooksPath`, and no installed
hooks (only `*.sample`); its CI checks DCO, docs and render (`docs-immutability.yml` only covers
`docs/design/specs/`, not touched). DCO sign-off (`git commit -s`) happens at publish. Every
changed Python file compiles; no added line has trailing whitespace; added code lines are at
most 100 characters (the only longer added lines are the two Markdown table rows in
`docs/09-configuration-reference.md`, which T2 accepts; I rewrapped a 126-character docstring
line attempt 8 had added to `test_merge_remark_round_open.py:19`). `patch.diff` applies cleanly
to `ef54eff` (`git apply --cached --check` in a throwaway index).

## Housekeeping

Everything I made in the worktree is under `.scratch/__pycache__/` (ignored by git through the
`__pycache__/` rule, and skipped by the root suite's worktree copy): the mutation runner and
its copies of `src`, attempt 8's exported `src`, two probe scripts, throwaway index files and
gate logs. No nested git repository. The worktree's own index was never written (every
`patch.diff` and tree comparison used `GIT_INDEX_FILE`). Nothing was written outside the
worktree and this bundle.
