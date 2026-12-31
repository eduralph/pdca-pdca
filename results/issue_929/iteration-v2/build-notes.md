# Build notes: issue 929, publisher-commands-hold-no-operator-secret, iteration 2

Base `0c5b5d8`. Paths are under `template/src/pdca_harness/` unless they say otherwise.
"Base" is the line on the target branch, "now" the line on the patched tree.

I kept the design and the slice of iteration 1 and applied its patch as the start. This file says
what is new. Of `iteration-v1/` I read `patch.diff` and `build-notes.md`, not the check files.

## The six carry-forward items

| # | What changed | Now | Base |
|---|---|---|---|
| 1 | The bundle, and the way to it, go on record before the session and are compared after it. Any difference except in the two texts stops publish, then and when it is run again | `bundle_watch.py` (new); `unfinished.py:120-123`, `:310`, `:356`, `:385`, `:528`, `:764`, `:854`; `publisher_confine.py:779`; `leaves.py:8408`, `:8432`; `publish.py:115`, `:155`, `:221` | `unfinished.py:117`, `:295`, `:345`, `:500`, `:735`, `:824`; `leaves.py:8396`, `:8451`; `publish.py:114`, `:123`, `:214` |
| 2 | `denyWrite` holds literal paths. On Linux, a denied path with a glob character refuses the leaf | `publisher_confine.py:981`, `:852` | peer: `leaves.py:4491` |
| 3 | A read deny that ends in `/*` covers its directory | `publisher_confine.py:863` | new in this patch |
| 4 | A tracked `env` value that is not a string refuses the leaf. The line gives the name, never the value | `publisher_confine.py:614`, `:673` | new in this patch |
| 5 | For an instance path over 200 characters, each `projects` folder that starts with the first 200 is treated as the leaf's own | `leaf_confine.py:284`, `:644` | `leaf_confine.py:278`, `:637` |
| 6 | docs 03: what in the bundle can't be written, what is compared, the new reasons for a refusal, "New names" | `docs/03-plan.md:614-660`, `:806` ff. | `docs/03-plan.md:586`, `:722` |

The rest is iteration 1's, unchanged except for line numbers: the policy
(`publisher_confine.py:938`), the write denies (`:793`), the refusals (`:739`), the opt-out
(`config.py:300`, `:774`; base `:294`, `:766`), the doctor row (`doctor.py:499`, `:507`; base
`:482`), and what moved from `leaves.py` (base `:3782`, `:3794`, `:3862`, `:4011`) to
`leaf_confine.py`, because `publisher_confine` may not import `leaves`.

Also changed, because they would lag the code: docs 05, 10 and 11, architecture 06 and 08,
ADR-0026 (Proposed), the docstring of `hold.py` (base `:52`) and two comments in
`template/.gitignore.jinja` (base `:46`, `:51`). Architecture 05 lists the modules of an older
commit and does not have `unfinished.py` either, so I left it.

## Decisions to look at at sign-off

1. **Two records, not one.** What the bundle holds goes into the existing `.unfinished-beats`
   record (ADR-0026), so every command holds the bundle, also after a killed driver. Where the
   bundle is goes into `<process_dir>/.publish-baselines/`, because whoever swaps `results/`
   takes along what lies in it. Only publish asks for that second record.
2. **A moved bundle root ends the run** (`SystemExit`). A changed bundle stops only that bundle.
   With the root moved, every path the run holds leads to other bundles, and merge mode could act
   on a forged `publish.json`.
3. **Nothing is put back.** The driver names what changed and a person decides. An edit of the
   operator's own during a session looks the same as the leaf's, so it stops publish too. The
   line and the docs say so.
4. **A text that is a link, or a second name of another file, stops publish.** This is not in the
   carry-forward. Publish reads the texts with the operator's access, so through a link it would
   send a file that the leaf can't read itself.
5. **Only a confined publisher is compared.** With the opt-out, and for codex, gemini and the
   rest, everything stays as today, as (g) and (i) ask.
6. **On Linux, a name with `*`, `?`, `[`, `]`, `{`, `}` or `\` directly in the instance root, in
   `results/` or in the bundle now refuses the leaf**, as item 2 asks. `pdca doctor` does not look
   for it, and docs 10 says that.

## Found on the way

- A checkout in a directory named like `bundle.js` has its #933 record in the same folder. My
  first record prefix, `bundle.`, took that for a broken record and refused a good publish. It is
  `bundle@` now, which a checkout's record name can't hold (base `checkout_baseline.py:532-533`).
- `test_publisher_is_scrubbed_when_handoff_registration_fails` makes the instance root read-only.
  The new record needs `process/`, so the fixture makes that directory first. No assertion changed.

## Ruled out

- **Denying the known driver file names even where they are absent.** It would be the smallest
  diff, about 10 lines. But it is a list of names, so the next driver file would be missing from
  it, and it does not cover a moved directory.
- **Denying `results/` or the bundle directory.** A deny wins over any allow, so the leaf could
  not write its two texts.
- **The run's own hold (`hold.py`).** It lives in memory and ends with the run. This has to be
  stopped on a re-run too.
- **Putting a swapped link back.** The driver can't tell the leaf's change from the operator's.

## Refuting my own test

- **(a) Red without the fix? Yes.** On the untouched base, the bundle's test gives 158 assertion
  failures (counting subtests) and no error in 73 cells. Three cells pass there by design: the
  CLI keeps every key (e), the old-git refusal comes first, a stub publisher spawns nothing. I
  also broke the code of this iteration in 23 single places. Each one made the test fail.
- **(b) Production path? Yes.** The new cells run `publish.publish` or `leaves.run_publish` on a
  real `pdca.toml`, a real checkout and a bare `origin`, and read what was pushed. In the
  killed-driver cell, a real driver process gets SIGKILL during the session. Patched: the host
  check, and the home the password database gives.
- **(c) Fault in the fixture? Yes.** The recording script itself plants `stack-base` (naming a
  branch with a commit that is not the bundle's), renames the bundle, swaps the `results` link, or
  puts a forged bundle root in place whose bundles read as accepted and hold another patch.

**What this does not show:** that Claude Code enforces the policy. That needs the real CLI.

## Results

I ran everything inside my own sandbox. It blocks `AF_UNIX` sockets, hides the host's `bwrap`
copy, and puts unreadable placeholders into the worktree while a command runs. **I could not get
a fully green run here.**

| Run | Result |
|---|---|
| `run-verify.sh` (C4) on `patch.diff` | **FAIL here.** Green leg: 1 error in 203 cells, `test_publisher_gh_finds_no_login_in_the_os_keyring_either` (socket not permitted). It fails the same way on the untouched base. The script stops there, so no red leg |
| The same script on the patch without `test_leaf_workspace_admission.py` | PASS: green with the fix, red without it |
| Driver suite (`run-suite.sh`) | 4855 cells, 1 failure, 1 error: the socket cell, and `test_real_installed_copy_nests` (the hidden `bwrap`; fails on the base too) |
| Root suite (`run-suite.sh`, in the worktree) | 57 cells, 3 errors: the placeholders can't be copied |
| Root suite (`tests.run_root_suite`, clean clone with the patch) | 62 cells, 1 failure: `test_render_then_slice`, which runs the driver suite in a rendered instance. In there, the same two cells fail, and `test_no_pdca_toml_is_clean_error_not_traceback`. That one passes in the direct run. I put it down to `/tmp` not being writable here, so its temporary directory lands inside the instance, but did not check that on the base |
| `run-docs-check.sh`, `test_docs_permission_mode.py`, C5 (`run-prod-path.py`) | pass |
| `gitleaks` over the patch | nothing found |

After the two full suites I changed one sentence in docs 03 and nothing else.

**So Check has to show the socket cell green.** That class's fixture changed (its script is now
named `claude`), and I have not seen the cell run with it.

The target configures no formatter. I did not run `pre-commit` itself.

## Not checked

- **Placeholders in the bundle, with the real CLI.** Claude Code's sandbox can put empty
  placeholders (`.mcp.json`, `.claude/…`) into a directory while a command runs there. In my own
  session they were gone once no command ran, so a session that ends normally should leave none.
  One that is killed in the middle of a command might, and publish would then stop and name them.
- **The 200-character cut of a `projects` folder name** is what I believe the CLI does. I did not
  confirm it. If it is wrong, the leaf can't read its own saved outputs under such a long path.
  Nothing more is opened by it: what lies in a matching folder at launch is denied by name.
- **That Claude Code skips a glob write path on Linux** is the carry-forward's "probably". If it
  does not, the refusal is stricter than it has to be, not weaker.
- macOS and native Windows.

## Still open, and documented in docs 03

- A new file in the instance root or the bundle root.
- After a moved bundle root, `pdca status` and `pdca run` read what stands there.
- What a process that outlives the session writes after the comparison (#1289).

## For the human at sign-off

1. One real headless publish on this instance: both texts are written, and publish goes on.
2. One interactive session with a tool output large enough to be saved to a file: the leaf can
   read that file, and `/handoff` passes. Have it run one command from inside the bundle
   directory, then check that publish still goes on (the placeholders above).
3. In that session, `gh pr ready` is still blocked by the guard hook.
4. File the follow-up issue for codex, gemini and generic publishers before the PR closes #929.

## Left behind

- `.work929/` in the worktree, not in the patch: logs, copies of the tree, a shared clone.
- `/tmp/claude-1000/s1.log`, one log I wrote outside the harness's roots early on.
