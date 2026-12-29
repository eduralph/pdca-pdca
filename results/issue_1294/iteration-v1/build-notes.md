# Build notes — issue 1294, an unfinished gate run holds the bundle

Base: `main` @ `02a45db`. Every `path:line` is a line of that base, unless it says "new".

## What the change does

Just before the first gate row starts, the driver writes one small file beside the bundle
(`<bundle root>/.unfinished-beats/<bundle>-<digest>.json`): the kind and a content digest of
each entry its own comparison covers. When that comparison is over and clean, the file goes.
If the driver dies first, or cannot undo a change, it stays. `hold.held` then answers from it,
so `state.state` gives `HELD` in every later process while something differs.

## Where, and why there

**The record** — `template/src/pdca_harness/unfinished.py` (new, 692 lines).

**The window**
- `gates.py:1186` `_Watch.arm` opens it as its last step, so a row never runs unrecorded.
- `gates.py:1253` `_Watch.close`, `:1260` `refused`, `:1270` `abort`, `:1287` `_clean` and `:1372`
  `_line` close it. `_clean` does so after it has set the bundle's mode back: a bundle that a
  later command cannot list must keep its record.
- `gates.py:239` `run_gates` refuses a held bundle first and keeps an old record until its own
  takes its place. `gates.py:395` `run_settled` settles before it writes logs.
- `gates.py:1221`: `arm` now also refuses when a file inside an input that is a directory cannot
  be read. The record could not say anything true about such an input.

**The hold**
- `hold.py:77`, `:133`, `:521`: a cause of its own (`UNFINISHED`), known to `is_cause`, and
  `held()` asks the record after the run. `hold.py:44-51` is the docstring whose contract changes.
- `state.py:33`, `:516`: the two texts that said `HELD` is never read off files.

**The writers on the way to the accept.** Each settles a clean leftover right before its first
write and behind its own refusals:
- `driver.py:71` (close Do), `:85` (Check of a close, or a confirmed missing dependency), `:132`
  (assembly), `:138` (iterate-do), `:145` (iterate-plan), `:243` and `:249` (settled round);
  `:211` prints the one line of `pdca run`.
- `leaves.py:1862` `do_plan`, `:2661` and `:2670` `_sizer_pass`, `:3089` stub sizer, `:3353`
  `do_build`.
- `signoff.py:361`, `:395`, `:518`; `autoiterate.py:484`; `sources.py:194`.
- `flow.py:132` (unsignable summary), `:271` and `:309` (a decision), `:596` (same-wave refusal),
  `:685` (parked marker), `:851` and `:4431` (session starts), `:931` (auto-iterate), `:3814`
  (brief of a split parent), `:3838` (intake), `:4981` (stack base), `:5521` (plan targets);
  `:4379`, `:4764`, `:5235` carry a bundle whose record will not go into the run's report.
- `cli.py:43`, `:477`, `:561`, `:676`, `:757`, `:1104`, `:1605`, `:1615`, `:1632`, `:1652`: state
  order, exit codes, and what `status` and `signoff` print.

**Render and docs** — `template/.gitignore.jinja:50`; `docs/05-check.md:653`, `:656`, `:664`;
`docs/08-command-reference.md:76`, `:122`, `:158`, `:221`, `:294`;
`docs/10-upgrading-an-instance.md:121`; `docs/11-troubleshooting.md:51`; ADR-0025 `:55`; ADR-0026
(new) and `docs/design/adr/README.md:81`.

## The two known faults of the second attempt

- `os.path.lexists` is gone. Only `FileNotFoundError` counts as "not there" (`_absent`,
  `_resolved`, `_left`). One exception, for an entry inside a bundle that was just listed: a path
  *under a plain file* (`ENOTDIR`) counts as absent too, as in `gates._node`. Without it, a brief
  that names `tests/test_x.py` in a bundle where `tests` is a file could never finish a gate run.
  `test_nor_does_one_whose_brief_names_a_test_under_what_is_a_file` covers it.
- The cap on listed names (`_LISTED`) is gone; the line names every entry.

## Decisions worth a look

- **The driver's own files are left out per write, not by a fixed list.** `settle(only=…)` adds the
  names to that record just before the driver writes them. With a fixed list, a row's plant under
  one of those names would never be seen.
- **`_leave_out` runs under a shared lock**, so it can race another command that settles. The worst
  outcome is a hold for nothing.
- **`do_plan`, `--from-briefs` and the plan targets settle too**: the record of a deleted bundle
  would otherwise hold the next bundle made at that path. A bundle made there by hand, or by a
  batch Plan session itself, is held until the record goes.
- **`.unfinished-beats` being a file, or unreadable, holds every bundle under that root**, with a
  remedy of its own in the line: deleting it would release all of them.
- **`flow` exits 1** when a record that holds nothing could not be removed (`hold.UNFINISHED` in
  `cli._FAILED_REASONS`): the bundle reads `AWAITING_SIGNOFF`, but nobody was asked.
- **Left as it is:** `flow._warn_abandoned` (`flow.py:3564`) tells a held bundle to "resume with
  `pdca flow <id>`". That command then prints the hold line. How `flow` words held bundles belongs
  to the last slice.
- **Small addition to the listed docs:** one sentence under `pdca flow` in docs 08, as `flow` now
  names a held bundle and does not drive it.

## Ruled out

- **Taking the second attempt whole.** Its patch is +3854/-305 lines over 45 files; this one is
  +2640/-90 over 20. The rest is Do, sizer and sign-off windows and the commands after the
  accept: the other three slices.
- **Settling once at each command's intake** instead of before each write. It would replace about
  20 call sites by 4 (`run`, `gates`, `signoff`, `flow`), but breaks (h): a command that then
  refuses or finds nothing to do has already removed the record, and what the old row writes next
  is believed. The first attempt at a shortcut here, hold before unlink in `_sizer_pass`, broke the
  existing `test_a_verdict_the_driver_cannot_open_the_bundle_for_is_never_called_discarded`; the
  order is as on `main` again.
- **A pid as proof of life.** Pids are reused, and the design asks for a lock.
- **Counting `HELD` in `driver.held()`.** `pdca run` then printed a second line. `cli` handles it
  with 2 lines in `_run` and 2 in `_signoff`.

## Supersedes, for the human before publish

#1287's "Done when" 2 (a write after the last comparison) moves to #1289. **Note that on #1287
before publishing.** ADR-0025's sentence is edited, as that ADR is still Proposed; ADR-0003 is not
touched.

No external dependency beyond the brief's "none".

## Refuting my own test

**(a) Red with the fix reverted? Yes.** `engine/scripts/run-verify.sh`: C4 PASS. With the production
hunks reverted, the 61 tests end in 95 failures and no error, counting subtests; the module itself
loads. With the fix all 61 pass, none skipped. The cases the brief names fail on assertions:
- (a) `AKilledGateRun`: `'COMPLETE' != 'HELD'`, and `BUILT` where only `SUMMARY.md` was planted.
- (c) `test_an_entry_over_the_hold_caps_that_a_row_changed`.
- (d) `test_an_accept_in_a_bundle_that_the_row_shut`.
- (e) `test_every_file_is_named_however_many_there_are`.

**(b) Production path? Yes.** The driver is `python -m pdca_harness.cli` over a real `pdca.toml`, a
local git target and `sh` rows. Four child programs wrap one or two functions each (`found`, `settle`,
`_leftover`, `_compare` or `_read`) to force an order or a rewrite, and always call the real one. One
test patches `fcntl.flock` to always succeed, as the brief asks. Leaves are stubs or `sh` scripts; no
model runs.

**(c) Fixture includes the fault? Yes.** The driver gets a real SIGKILL while its row runs, and exit
status -9 is asserted. The row then really goes on (`_orphaned` waits for its last mark). Permission
cases use real modes as a non-root user.

I also broke the code on purpose, in a copy, one defect at a time. Caught: a lenient look at the record
directory; names capped at 20; no second look under the lock; own windows not known; readers taking the
lock alone; asking removes the record; a link not told from the directory; the record not written again;
no settling before the sign-off session, or before the sizer; the old record removed before the new one
stands; judging before the bundle's mode is set back. Two came through at first and led to test cases:
- *Settling before the sizer.* The Do test now also kills the driver inside the sizer.
- *A lenient absence check.* `_absent` and `_resolved` cover for each other, so either alone being
  lenient changes nothing that a test can see. With both lenient, the new archive case fails.

## Other checks

- **No existing test file is changed**, so no existing assertion is.
- **Driver suite** (`engine/scripts/run-suite.sh`): 4457 tests, 1 failure and 1 error. Both also occur on
  the unpatched tree, and come from the sandbox this ran in:
  `test_publisher_gh_finds_no_login_in_the_os_keyring_either` ("Operation not permitted") and
  `test_real_installed_copy_nests` (the installed `bwrap` copy is not trusted there).
- **Template-repo suite**: in the worktree, 3 of its 57 tests stop on placeholder files the sandbox puts
  there (`.mcp.json`). In a clean copy with the patch 1 fails, `test_render_then_slice`: it runs the
  driver suite in a rendered project, where those two fail and `test_no_pdca_toml_is_clean_error_not_traceback`
  too. The same three fail there without the patch. **Not shown here, so look at the T3 row in Check:** a
  fully green suite, for which a host without this sandbox is needed.
- Both suites ran before the last two test cases were added; no source file changed after that, and C4 ran
  on the final patch.
- **Docs**: lint, site render with link audit, relative links and the ADR index are clean.
- **Commit hooks**: the target has no formatter. `gitleaks` finds nothing in the changed files, and none is
  a machine-local file.
- **Not tested**: Windows, a real NFS mount (the emulated lock is, as above), and Python older than 3.14,
  the only one here (the target asks for 3.11 or later).
