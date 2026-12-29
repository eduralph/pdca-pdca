# Adversarial review: unfinished-gate-run-holds-the-bundle (#1294, iteration 3)

The core protection and the red→green proof held up. I found one regression on a narrow input,
and one case where the brief gives two answers.

## Findings

- NEEDS-HUMAN [impl] — **A clean gate run is refused, and its bundle held, when the brief's test path is a directory** (`template/src/pdca_harness/gates.py:1244`, `:1296`).
  - **Cause:** the record digests everything under that directory (`rest`, by `do_safety._fingerprint`). The run's own comparison looks only at the directory entry (`_survey`, `gates.py:1066`), so the two disagree about the same run.
  - **Failing case:** `- **Test file:** MyApp.Tests/`, that directory in the bundle, and a row that writes `MyApp.Tests/obj/cache`, as a test runner does.
  - **Without the patch:** `pdca gates 7` exits 0 and the bundle reads `CHECKED`.
  - **With the patch:** it exits 1 with "the rows are done, but the record that they ran stays, so nothing was recorded … ["MyApp.Tests"] changed", and the bundle reads `HELD`. After a SIGKILL it also reads `HELD`, where the base reads `BUILT`.
  - **Why it matters:** this breaks criterion (g), "a run that ends normally leaves no record". The brief also puts what the comparison looks at out of scope. No test covers it: the only test with a directory there makes it unreadable.
  - **Reach is narrow (I would rate it P3):** the path needs a dot in its last part to be read as a test path (`brief.py:192`), and Do's copy-in refuses a directory there (`do_safety.py:898`). So it takes a bundle made by hand, or a brief edited after Do. The refusal is loud and names the way out.
  - **Possible fix:** record such a directory by kind only, as the survey sees it, and add a test with a row that writes into it.

- NEEDS-HUMAN [human] — **A refused run can say an entry "could NOT be put back" and still leave no hold, when the row swapped it for a hard link to an identical copy** (`template/src/pdca_harness/gates.py:1360`, `template/src/pdca_harness/unfinished.py:150`).
  - **Failing case:** `notes.json` over the 1 MiB hold cap, and a row that runs `cp` to a file outside the bundle, `rm`, then `ln` back.
  - **Result:** `pdca gates 7` is refused with "could NOT be put back … Do NOT trust that state or this bundle". But no record stays, the bundle still reads `CHECKED`, and `pdca run 7` drives on. A later write to the outside file changes the bundle's `notes.json` and nothing notices.
  - **Why it needs a decision:** this is the same outcome as point 1 of the last sign-off (`tests/` swapped for a link to a copy). The brief points both ways: "Not all put back … → it stays" (Cases) and `docs/05-check.md:664` say hold, while "Compared by content and kind, not inode" says don't. The gate run itself does not accept such a file (`gates.py:1405`).
  - **Risk is bounded:** it only affects entries over the cap. Smaller files and Do's own files are put back as real files. Whoever can write the outside file can normally write the bundle too (#1289).
  - **Options:** accept it as the content rule working as written, or keep the record when the clean-up lists an entry as lost for more than its mode.

## What I tried and could not refute

- **Red→green:** I re-ran both legs. With the patch, all 112 tests pass. On the base tree 111 of the 112 fail, all on assertions, with no load errors. This matches `gate-logs/C4-verify.log`. The tests run the real CLI in child processes and really SIGKILL it, so they exercise production code.
- **Tests that cannot fail:** I removed or altered 46 separate parts of the fix, one at a time: most of the settle and hold calls in `driver`, `flow`, `gates`, `leaves`, `signoff`, `sources`, `autoiterate` and `cli`, plus the locking and comparison rules in `unfinished.py`. The new test file caught all 46.
- **The four points of the last sign-off:** each is fixed and has a test that fails when its fix is removed, or, for the all-or-none removal, a test I read but did not break. These are the swapped `tests/` directory, all-or-none removal, the `.settling` lock, and the named missing tests (`sources.py:196`, `_unpark`, the shared lock).
- **Criterion (i):** the patch adds one test file and changes no existing one. `gate-logs/T3-suite.log` shows 4509 driver tests OK, 5 skipped. I did not re-run the full suite.
- **Other routes to a lost or false hold:**
  - SIGTERM with a planted accept reads `HELD`, and `publish` and `revalidate` refuse it.
  - A row that deletes the live run's `.lock` file causes no false hold.
  - A hard-linked `SUMMARY.md` after a SIGKILL is held as soon as its content changes.
  - A 4-lane `flow` over six bundles, three with leftover records, completes and leaves no record.
- **Cost:** `pdca status` over 600 bundles with 1200 leftover lock files went from 0.10 s to 0.19 s.

I found no claim in `check-gates.json` that its log does not support. T4 is deferred to publish, not passed.

<!-- pdca:leaf-complete -->
