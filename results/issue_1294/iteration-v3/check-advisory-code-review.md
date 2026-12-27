# Advisory code review: issue_1294 (unfinished gate-run record)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. I checked these lines against the patched tree at `$PDCA_TARGET`: `unfinished.py` in full, and the hunks in `gates.py`, `hold.py`, `state.py`, `driver.py`, `cli.py`, `flow.py`, `leaves.py`, `signoff.py`, `autoiterate.py` and `sources.py`. I also checked the frozen gate logs. C4's green leg ran 112 tests: OK, none skipped. Its red leg failed on the new tests. T3 ran 4509 tests: OK.

**Correctness: I found no defect the patch introduces.** These points looked suspect, and each holds up:
- Every look where only a confirmed absence may count as absent fails closed. `_absent` and `_now` count only `FileNotFoundError`/`NotADirectoryError` as absent (`template/src/pdca_harness/unfinished.py:129-135`, `:173-184`). `_against` reads any other exception as held (`unfinished.py:406-412`). `found` catches `TypeError` only around `Path(d)` (`unfinished.py:481-484`), which settles carry-forward v1 item 3.
- Leftover records are removed all-or-none. `settle_all` first claims every record under the `.settling` lock and judges it again under the shared `.lock`. If any one fails, it writes back the records it had already removed (`unfinished.py:693-743`). That covers carry-forward v2 items 2 and 3. `--from-briefs` now checks every seed before the first `mkdir` (`template/src/pdca_harness/cli.py:686-694`).
- A dangling symlink in a fingerprint does not read as "unreadable". `_bare` puts the `?` content inside the link node, and `_mark` only checks the top-level kind (`unfinished.py:150-170`). An entry that really cannot be read is already refused before the window opens (`template/src/pdca_harness/gates.py:1242-1250`), so a normal run does not keep a record on that account.
- `Window.close` gives the same answer when called again, so `_clean`, `refused` and `_line` can each call `_judged()` without removing the record twice (`unfinished.py:516-536`, `gates.py:1299-1303`, `:1360`).
- The session paths handle an empty bundle list. If `_drive_wave` filters every bundle out of a chunk, `run_signoff_batch` gets `[]` and returns early (`template/src/pdca_harness/flow.py:4478-4482`, `template/src/pdca_harness/leaves.py:7927`).

**Efficiency and simplification (advisory, P3; not NEEDS-HUMAN):**
- `state.state()` now calls `unfinished.found()` on every call, through `hold.held` (`template/src/pdca_harness/state.py:522`, `template/src/pdca_harness/hold.py:542`). Two costs follow:
  - **Every bundle, every call:** a `listdir` of `.unfinished-beats/` and two `realpath(strict=True)` walks (`unfinished.py:280-285`, `:266-268`). Once a gate run has happened, that directory stays for good, and it gains a `.lock` and a `.settling` file for every bundle ever gated, since lock files are never deleted (`unfinished.py:52-53`). `_left` uses the `listdir` only to tell that the directory is there and readable. One `os.scandir` that reads a single entry, or `os.access(..., R_OK|X_OK)` after an `lstat`, would avoid reading a directory that keeps growing.
  - **A bundle with a leftover record that holds nothing:** every `state()` call redoes the whole `_compare` until the next write removes the record. That compare is a recursive `do_safety._fingerprint` with a sha256 of every owned file (`unfinished.py:207-230`). `cli._status` (`cli.py:1123`) and the flow's pass loops call `state()` many times.

  Both costs are correct and fail closed, so this belongs in a follow-up issue, not a change to this PR.
- `before_session` finds bundles by record file name alone (`unfinished.py:288-296`). Two kinds of record map to the wrong bundle path, so they are never cleared before a CSV Plan session: a record of `completed/<name>`, which maps to the active `<name>`, and a record of a bundle whose name is longer than 100 characters, which `_stem` cuts short (`unfinished.py:254-259`). This is on the safe side, since the bundle can only end up held, never released. The docstring says so for long names. A small key file beside each record would remove the guess, which is enough for a follow-up issue.

The diff has no correctness finding that needs fixing in this PR.

<!-- pdca:leaf-complete -->
