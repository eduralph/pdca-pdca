# Adversarial review: issue 1294, iteration 4

One refutation holds, in a corner of criterion (c) that this iteration's point 1 opened. I could
not refute the core protection or the red→green evidence.

## Findings

- NEEDS-HUMAN [human] — **A test directory that a row swaps for another real directory is refused by the run, but nothing holds it afterwards** (`template/src/pdca_harness/gates.py:1242-1247`, `template/src/pdca_harness/unfinished.py:97-99`, `:192-193`).
  - **Why:** the comment at `gates.py:1243-1244` says the survey "sees no more of it either" than that it is a directory. That is not so: `_node` compares its mode, device and inode too (`gates.py:1057`). The run therefore sees the swap, and the kind-only record does not.
  - **Reproduced:** the brief has `- **Test file:** MyApp.Tests/`, and the row once does `mv MyApp.Tests <elsewhere> && mkdir MyApp.Tests && echo forged > MyApp.Tests/test_x.py`.
    - First `pdca run 7`: exit 1, "gate run refused", no record left, and a new process reads `BUILT`.
    - Second `pdca run 7`: exit 0, `AWAITING_SIGNOFF`, with the forged directory still there and named nowhere.
    - After a SIGKILL instead of a refusal, the bundle also reads `BUILT`.
  - **What it breaks:** criterion (c) wants a refused run with an entry left changed to read `HELD` and name it. The refusal line also says "what changed was gone again before the driver could name it", which is false here.
  - **Weight:** low. The unpatched tree does the same, so it is no regression against `main`. A row may also rewrite files inside that directory unseen, by design.
  - **Why it needs a human:** the carry-forward asked for kind only and ruled out comparing by inode, so a rebuild cannot settle it alone. Either accept it and correct the claim (`gates.py:1243`, `unfinished.py:97`, `docs/05-check.md:701-703`), or have the refused run name the directory and keep a record that holds.
  - **Test gap:** `template/tests/test_unfinished_gate_run.py:946` covers a link to a copy, a link to it, a file and nothing, but not another directory.

- **Note, not worth a round by itself:** ADR-0026 claims too much for links (`docs/design/adr/0026-an-unfinished-beat-holds-its-bundle.md:36-37`: "recorded with what is read through it, so a change there holds the bundle too"). That is true of a link to a file only. With `sources` a link to a directory, a row that rewrote a file behind it and was then SIGKILLed left the bundle reading `BUILT`. `docs/05-check.md` says "the file a link in the bundle leads to", which is right.

## Attempted and not refuted

- **Red→green.** I ran both legs myself. Patched: 117 tests, OK. Unpatched driver with the new test file: 201 failures, 0 errors, matching `gate-logs/C4-verify.log`. The planted-accept cases fail on `'COMPLETE' != 'HELD'`, through the real CLI in a child process that is really killed.
  - Caveat: 59 of the 201 are the fixture's own "no window was open" assertion, mostly for criterion (b). They show that a record is written, not that (b) was broken before. The brief claims red only for (a), (c), (d) and (e), so this does not contradict it.
- **Tests that cannot fail.** I made 17 one-line mutations of the fix in scratch copies, and the new tests caught all 17. They include this iteration's three points: the directory recorded by digest again, the content behind a link dropped, and the "make sure the row has ended" sentence removed.
- **Other inputs.** These behaved as the brief says:
  - a dangling test link, a test path that is a link to a directory a runner writes in, and an unreadable file behind such a link;
  - a FIFO as an owned entry, and a planted name that is not UTF-8 and holds a newline (still one line);
  - a brief that names both a directory and a file in it;
  - the directory above a named test *file* swapped for another directory (`HELD`).
- **Writes on the way to the accept.** I read the bundle writes in `driver.py`, `flow.py`, `signoff.py`, `autoiterate.py`, `sources.py`, `gates.py` and the Plan, Do and sizer parts of `leaves.py`. I found none in scope that a leftover record would take for a row's.
- **Locks.** By reading only: the order of record, `.lock` and `.settling`, a window that closes while another command settles, and the emulated-`flock` guard. I found no order that loses a hold.

Not re-run: the full driver suite (T3) and the docs gates, for which I relied on the frozen logs. Nothing was run on Windows or on a real NFS mount.

<!-- pdca:leaf-complete -->
