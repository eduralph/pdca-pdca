Bash was unavailable in this run (every command failed with `apply-seccomp: … Permission denied`); this review was done with Read/Grep/Glob only.

# Plan advisory — plan-reviewer (do-copy-in-and-refuse-planted-later-beat-evidence)

The citations resolve on the target. `state.py:121-183`, `state.py:348-386`, `driver.py:69-75`, `driver.py:457`, `flow.py:125/165/205`, `leaves.py:2387/2438/2446/2480/2578/2636/4132` all point where the brief says. The root-cause framing matches the code: `state.state` reads only which files exist, and `_do_build_command` grants codex the bundle as a writable root at `leaves.py:2517`. The faults below are about the refusal rule and what it misses, the inputs, and the scope.

- NEEDS-HUMAN — **The refusal will block normal rebuilds after publish, because later-beat files survive an iterate.** The brief says Do refuses "for as long as a Check- or sign-off-owned file sits in the bundle". It lists `commit-msg.txt`, `pr-description.md` and `tracker-comment.md` as sign-off-owned plants (Cases line 24). None of those three names is in `DOWNSTREAM_OF_BRIEF` (`state.py:121-157`). `_archive_iteration` moves only that list, the globs and the brief-named tests (`driver.py:465-487`), so an iterate leaves the three files in place. The code says so in several places:
  - `integrate.py:261`: "`publish.json` survives an iterate".
  - `flow.py:3184`: "An iterate keeps an earlier attempt's publish.json".
  - `cleanup.py:400`: `split.accept` does not archive `publish.json`.
  - `cleanup.py:170`: `tracker-comment.md` is hand-written during sign-off.

  So a bundle that was published, stopped in merge mode (#838, `merge.py:686`) and iterated reaches PLANNED with `commit-msg.txt` and `pr-description.md` still present. Every rebuild is then refused. The same happens to a sign-off that wrote `tracker-comment.md` and then chose iterate-to-Do. Criterion (f) only proves that `signoff-decision` is cleared (`flow.py:125/165/205`), so it cannot catch this. The brief needs one of two things: (i) the refusal compares against a pre-Do listing (only names that appear during Do count, as it already says for `publish.json` and `stack-base*`), or (ii) `_archive_iteration` archives these names, which would be a second change. Either way, (f) needs a case for a published-then-iterated bundle and a sign-off that iterates after writing `tracker-comment.md`.

- NEEDS-HUMAN — **No owner is given for the non-archived `CYCLE_EVIDENCE_ONLY` files, and the wrong owner breaks auto-iterate.** Criterion (e) requires every entry of `CYCLE_EVIDENCE_ONLY` to have exactly one owner, but the brief never names the owner of `auto-iterate.json` or `deferred-findings.json`. These files are never archived by design (`state.py:170-183`). They are written after sign-off by `autoiterate`, so the obvious owner is `signoff` or `check`. With that owner, every auto-iterate rebuild is refused and auto-iterate stops forever. The brief should state their owner (it has to be `driver` or a class that never refuses) and extend (f) to an auto-iterate round. The current (f) uses `driver._archive_iteration` directly and goes around this path.

- NEEDS-HUMAN — **The tracker record is missing, so the thread could not be checked.** The bundle has only `brief.md`: no `notes.json`, no `sources/` and no `dependency-state.json` (Glob of the cwd). The problem statement, the "#919 split / child-2" framing, the "iteration-v10 finding" and the claim that "#909 should depend on this child" cannot be checked against any maintainer comment. A thread constraint such as a failed attempt or a "do not do X" may have been missed, and nothing here can show it. The human should confirm the #919 split thread before sign-off, or the driver should provide the inputs.

- NEEDS-HUMAN — **Moving codex's writable root is confinement work, which the brief assigns to child-2.** Line 2 says "This child does NOT confine the builder (child-2 does)". Criterion (a) and scope item (2) still take the bundle away from codex's writable roots (`leaves.py:2517`, which reverses #230). Copy-in does not need that: the output directory could be granted alongside the bundle. Taking the bundle away is a sandbox change with its own failure mode, for example a codex builder that still writes its artifacts into the bundle and now fails mid-run instead of being refused cleanly. It also means rewriting `test_do_confine.py:108`. Either justify why copy-in needs it, or move it to child-2.

- NEEDS-HUMAN — **"Exactly one stderr line" conflicts with the existing failure reporting in `do_build`.** Criterion (c) says that when Do raises, "stderr carries exactly one line naming the planted paths". The `except` path in `do_build` already prints at least two lines: "Do failed; captured the error tail…" (`leaves.py:2425-2430`) and `_report_failed_do` (`leaves.py:2458-2477`). `_report_failed_do` lists `patch.diff` and the test residue as "left in the bundle", which can be the planted names. The criterion should say what is counted: one line that names the plants among other lines, or no other lines at all. If the refusal goes through the existing capture, the advice in `_report_failed_do` ("the bundle still reads PLANNED, so a plain re-run starts Do again") is also wrong for a refused bundle, because a re-run is refused again.

- NEEDS-HUMAN — **This is several changes, not one.** The brief calls it one logical fix, but it covers seven items:
  1. A new ownership table that #909 will also use.
  2. A new output directory, with prompt, retry-notice and heartbeat text.
  3. The codex root change.
  4. Transactional copy-in with symlink checks and rollback.
  5. A refusal and scrub that includes `BaseException` and `KeyboardInterrupt` and a rubric-snapshot hash check.
  6. Two `.jinja` prompt templates.
  7. A docs-04 section.

  Criteria (a)–(f) contain more than 25 separate assertions, and the brief rates it "Difficulty: high". It reuses `results/issue_919/iteration-v10/patch.diff`, which went through at least 10 iterations. Splitting it would reduce the review load, for example: (1) ownership table plus refusal before launch, which closes the reproduction on its own; (2) output directory plus copy-in. This is the human's call, but treat the "one logical fix" claim with care.

> **pdca:** Bash was unavailable to this reviewer. The vendor sandbox could not start on this host, so every Bash call it made failed before running (`apply-seccomp: write /proc/self/setgroups (nested userns is capability-restricted; caller must provide CAP_SYS_ADMIN): Permission denied`) and it ran no commands; this review was delivered without Bash.

<!-- pdca:leaf-complete -->
