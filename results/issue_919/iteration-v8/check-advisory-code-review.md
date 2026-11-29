# Advisory code review — issue 919, round 8

Scope: the round-7 fixes and the code they touch (git deny targets, `_bring_in` ordering, the sandbox-start check in Do and doctor, the live cell). All gates in `check-gates.json` pass (C4, C5, T2, T3, host-ci-docs). T4 is deferred to publish. I read the patched tree at `$PDCA_TARGET`.

The two round-7 bugs are fixed:
- The `.git/hooks` hole: `hooks/`, `modules/` and `config.worktree` are now denied whether or not they exist (`template/src/pdca_harness/leaves.py:2798`, `:2830-2832`). A missing one is created first (`:2845-2857`). The test removes `.git/hooks` before the advance (`template/tests/test_evidence_provenance.py:460-466`).
- The "patch.diff planted, none staged" refusal now runs before `_copy_in` (`leaves.py:3463-3465`). The test checks that the bundle listing is unchanged (`test_evidence_provenance.py:868-880`).

## Findings

- NEEDS-HUMAN [impl] — Other lanes' git dirs are only protected if they exist when the builder starts. `template/src/pdca_harness/leaves.py:2833-2834` lists `<common>/worktrees/*` at launch and denies each one, but the builder is granted all of `<common>` for writing (`:3118`). If another lane runs `git worktree add` while this builder is running (a lane's first Do, or a lane worktree being re-created), that new `worktrees/<name>/` is writable. So are its `commondir`, `gitdir` and `config.worktree`, and the driver later runs git there outside any sandbox. This is the same "deny only what exists at launch" pattern round 7 fixed for `hooks/`, one level down. Possible fixes: deny the redirect files by glob (`Edit(/<common>/worktrees/*/commondir)` and the same for `gitdir` and `config.worktree`, minus the builder's own git dir), or check other lanes' git dirs after the builder stops, as `_git_redirects` (`:2860`) already does for `commondir`. The window needs parallel lanes, so the risk is low. It is still a gap in a security fix.

- `_BashSandboxProbe` is shared across every retry of one Do. `leaves.py:3608-3622` passes one probe as `on_event`, and `_invoke_leaf_resilient` reuses it for each attempt. The counters (`ran`, `errors`, `leaves.py:5239-5263`) are never reset. Take a transient attempt 1 where one Bash call ran, followed by an attempt 2 that exits 0 with every Bash call dead in the sandbox's startup. `sandbox_start_failure` (`:5280`) then returns "" and the untested output is copied in. On a host where the sandbox cannot start, every attempt fails the same way, so this rarely matters in practice. A reset per spawn (e.g. in `prompt_for`, `:3595`) would make the reading exact. Low.

- Efficiency: Do only finds a dead sandbox after a full builder session. `leaves.py:3637-3644` refuses copy-in after the builder exits 0. By then the model session has run to the end with no Bash, and the next `pdca run` repeats it. `doctor.sandbox_start_problem` (`template/src/pdca_harness/doctor.py:222`) takes one short process and already exists. Calling it once before launch, when `_claude_sandbox_on` is true (`leaves.py:3049`), would refuse up front with the same line and spend no model call. The carry-forward asked for "doctor and/or Do pre-launch", and doctor alone meets that. This is a suggestion, not a defect.

No other correctness bugs found in the round-7 changes. The copy-in undo order, the interrupt paths (`leaves.py:3646-3658`), the escaped one-line messages, and the live cell's "sandbox must have started first" guard (`template/tests/test_evidence_provenance.py:1662-1676`) all look right.
<!-- pdca:leaf-complete -->
