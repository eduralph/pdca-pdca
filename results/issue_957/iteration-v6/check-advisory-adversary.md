# Adversarial review: #957 guard-loads-pinned-bashwalker (iteration 6)

Inputs: `patch.diff`, `brief.md`, `check-gates.json`, `gate-logs/`. Line numbers come from the patched tree at `$PDCA_TARGET`. I ran the hook experiments on byte copies of the patched hook in my scratch directory. The suite runs used a copy of the target.

## Attempts that landed

- NEEDS-HUMAN [impl] — **The new upgrade sentence names the wrong checkout (P2).** `docs/10-upgrading-an-instance.md:92-94` (added) says "Step 4's `make install` is not optional … until it has run, the guard blocks every `gh` call".
  - Step 4 runs in the upgrade worktree from step 1 (`git worktree add ../my-instance.upgrade`, `:69`).
  - `.venv/` is machine-local and is not carried by git (`:39`). Step 5 only pulls into the live checkout (`:84`).
  - `template/scripts/bootstrap-tools.sh:79-88` builds the upgrade worktree's own `.venv`. `:147`/`:151` leave `~/.local/bin/<cli>` pointing at the live `.venv`.
  - **Concrete case:** an operator follows steps 1–5 exactly. Step 4's `pdca doctor`, `make check` and `--rehearse` all pass in the upgrade worktree. The live `.venv` has an editable install, so it now runs the new code, but it has no bashwalker. Then:
    - `_guard_parser_found` misses (`template/src/pdca_harness/leaves.py:819-827`), so no `PDCA_GUARD_PYTHON` is set.
    - The seeded builder hook copy has no `.venv` to find.
    - The publisher's instance-root `.venv` lacks the parser.
    - So every `gh` call of the builder and the publisher in the live instance is blocked. This fails closed, and the block text names `make install`.
  - **Fix:** say that `make install` must run again in the live checkout after step 5's pull, or put it in step 5.
- NEEDS-HUMAN [impl] — **`docs/04-do.md:36-38` describes behaviour this slice does not have (P3).** It says "The hook reads the command with `bashwalker`". In this slice the hook only requires the parser to be loaded; the regex rules still decide. The re-plan says "The parser is loaded and required, but no verdict is computed from it". The hook docstring (`template/.claude/hooks/builder_guard.py:21-22`) and ADR-0024 ("The rules do not change here") both say this correctly. Until #898 lands, main ships an operator doc that describes a reader that doesn't exist. **Fix:** reword along the lines of "The hook requires `bashwalker` … to be loaded".
- NEEDS-HUMAN [human] — **A native crash in the launching interpreter's own import breaks the 0-or-2 rule (P3).**
  - `builder_guard.py:142-151` imports bashwalker in-process in whatever Python started the hook (called at `:238`). `except BaseException` cannot catch a native crash.
  - **Reproduced:** I put a copy of the patched hook in a root with no `.venv` and started it with `/usr/bin/python3`. A `PYTHONPATH` entry held a `bashwalker/__init__.py` that runs `ctypes.string_at(0)`. `--command "gh pr merge 5"` and JSON mode both exit **139**, which Claude Code reads as allow.
  - The same crash in the re-run is contained (`:185-203`, then the criterion (3) block). Only the launcher's own import escapes criterion (6).
  - The `gh` shim is not affected: `guard.py:35` turns any non-zero exit into `exit 2`.
  - The brief deliberately leaves this import unbounded, so a hang past 60 s is also an allow. A crash belongs to the same failure domain.
  - Closing it needs a design change: decide "has the parser" only in the isolated child, at the cost of one more interpreter start per Bash call even when the launcher has the parser.
  - The trigger needs a broken native install on the launcher's own path. This is a call for the human on scope or risk acceptance, not a builder iteration.

## Attempts that did not land, or that the brief already accepts

- **Red→green evidence holds.**
  - `gate-logs/C4-verify.log`: the red leg has 100 failures across every hook and driver class of `test_guard_parser.py`, plus the workflow pin check. The green leg runs 34/34 with no skips, so the parser cells ran rather than skipped.
  - I reproduced the contributor run: under `/usr/bin/python3` 3.14 without bashwalker, `test_guard_parser`, `test_guard_shim` and `test_driver_slice.BuilderGuard` → `OK (skipped=15)`, nothing red.
  - Under a venv with a stand-in `bashwalker` (`walk` and `ParseRefused` only, enough because no verdict comes from `walk` here) → 44/44 OK, no skips.
  - Real 0.2.1 is not installed in my sandbox, so for that leg I rely on the frozen C4 log. That is not a refutation.
- **The cells can fail.** The iteration-5 mutants are now caught:
  - A candidate that exits 0 without the marker is caught by `tests/test_guard_parser.py:456`.
  - A probe that misses or raises is caught by `:730`.
  - Other mutants I tried are also caught: removing `isinstance(command, str)` (`:533`), making the except-handler return 0 (`:541`), dropping the `lru_cache`, ignoring `drop`, and keeping an empty value. Removing the `dict` checks gives identical behaviour (the outer handler still returns 0 with no start), so that is not a gap.
- **No parser in reach never allows what the rules block.** Every separator in `_SEPARATORS` (`builder_guard.py:52`) and every whitespace `_strip_wrappers` splits on (`:96`) is a non-word character. So `\bgh\b` (`:72`) matches every line `BLOCKED` or `_GH_PR` can block.
- **The 0-or-2 contract holds on odd inputs.** Closed stdin, stdout or stderr; a `.venv/bin/python3` that is a directory; and every input in `NOT_A_TOOL_CALL` all exit 0 or 2. JSON is parsed before any search, a run is started at most once, and there is no fall-through.
- **Driver probe vs `-I` re-run: reproduced, but the brief accepts it.** `leaves.py:824` probes without isolation, while the re-run is `-I` (`builder_guard.py:185`).
  - **Concrete case:** a driver on `/usr/bin/python3` that finds bashwalker only through `PYTHONPATH` sets `PDCA_GUARD_PYTHON=/usr/bin/python3`. The hook re-runs under it, the isolated run can't import bashwalker, and `gh pr view 5` → 2. The root `.venv` has the parser but is never tried; with the key unset the same hook gives 0. The stderr also suggests a `make install` that has already been done.
  - This fails closed, and the brief both fixes the probe's form and accepts this outcome ("a find_spec hit whose import later fails … fail-closed"). It is not raised.
- **The env change is clean.**
  - Nothing mutates `os.environ` between `_spawn_env` (`leaves.py:944`) and the spawn.
  - The publisher's drop sets (`publisher_confine.py:50-63`) do not remove the key.
  - `render-check.yml` is the only CI job that runs the template's tests. It installs the pin into setup-python's own site-packages (not the user site), which `-I` still reads, so the parser cells run in CI.
- **Not proven by any gate:** no gate starts a real confined Claude builder. The brief accepts the offline proxies (the criterion (5) cell and the hook copy with no `.venv`).

<!-- pdca:leaf-complete -->
