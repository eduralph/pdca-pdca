# Advisory code review — issue 981 (codex Check leaf: credential reads)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. Every
line cited is on the patched tree at `$PDCA_TARGET`.

**Verdict: I found no correctness bug that needs a fix in this PR.** The items below are
minor advisory notes, and none of them needs a human decision.

What I checked and found sound:

- **Refusals are filed as #936's are.** A refusal from the preflight surfaces as `_LeafNotSpawned`.
  `_invoke_leaf_resilient` treats it as non-transient, so it stops after one attempt and writes the
  record settled. `_format_leaf_attempt` writes the same "not spawned" record as
  `_confine_and_seed`, and `_LeafHarvest.run` files it as `_FAIL_STARTUP`
  (`template/src/pdca_harness/leaves.py:1426`). The two text helpers
  `_not_spawned_reason` / `_not_spawned_record` are a good reuse: they remove the copy that was
  inlined in `_confine_and_seed`.
- **The proof subprocess cannot be left running.** It runs in its own session, the deadline is
  checked inside a polling loop, and on timeout or cancel the whole group is killed with
  `killpg` and the pipes are drained (`template/src/pdca_harness/leaf_confine.py`,
  `_CodexPolicy._run`).
- **Glob paths are handled.** `_codex_denies` tests for a pattern with `"?" in path`, and that
  is right: `_rule_path` (`leaf_confine.py:303-305`) rewrites every glob character to `?`
  before the path gets there. Two paths missing the same parent collapse to one deny through
  `_cut_where_closed` and `dict.fromkeys`, which is the carry-forward item 1 fix.
- **Doctor's posture row and dependency rows treat a codex leaf correctly.** `exempted` stays
  False for codex, because `c.confined` is False and the codex profile has no
  `settings_scope_argv`. `_sandbox_expected` (`template/src/pdca_harness/doctor.py:419-422`)
  does not count a codex leaf. Both match the brief's cases.
- **The live test ran.** In the C4 green leg the new module reports `Ran 28 tests … OK` with no
  `skipped=` (`gate-logs/C4-verify.log:11-15`), so the `LiveCodex` cells ran and passed for
  both sites. In the red leg the offline cells fail without the fix, so the tests can fail.

Minor notes (P3, advisory):

- `template/src/pdca_harness/doctor.py:266-268`: doctor runs the proof in a fresh `/tmp`
  directory with an environment that has no `PDCA_TARGET`. So the first refusal in
  `_CodexPolicy.prove` never fires in doctor: it refuses a leaf whose cwd or target lies under a
  denied path (`leaf_confine.py`, the loop at the top of `prove`). In that one edge case doctor
  could say OK for a leaf that the spawn then refuses, which falls short of the letter of
  criterion (d). Doctor cannot know a bundle's target, so this is probably acceptable. A
  one-line note in the doctor docstring would make the limit explicit.
- `template/src/pdca_harness/doctor.py:266`: `tempfile.TemporaryDirectory(...)` sits inside a
  `try` that catches only `leaves._LeafNotSpawned`. An `OSError` from creating the directory,
  such as a full or unwritable `$TMPDIR`, would crash `pdca doctor` instead of becoming a row.
  That is unlikely, and it fails loudly rather than open.
- `template/src/pdca_harness/leaf_confine.py:995-1007`, `_codex_shell`: this rebuilds codex's
  choice of shell from `pw_shell`, then `bash` on PATH, then `zsh`. The variable check in the
  proof (`leaf_confine.py:1068`) only means something while that choice matches the shell
  codex really gives the leaf's commands. If the user's login shell is something other than
  bash, zsh or sh, or a later codex changes its rule, the proof could run bash while the
  commands run in a shell that reads a different startup file (`~/.zshenv`). The live test
  covers bash only. That is acceptable given `allow_login_shell=false`, but a drift here goes
  unnoticed.
- `template/src/pdca_harness/leaf_confine.py:1282`: `_note_ignored_overrides` now runs for
  codex leaves too, but its text still says the harness "confines it to its seeded sandbox
  policy". A codex leaf gets no seeded policy: its policy is on the argv. This is only the
  wording of a stderr note.
- `template/src/pdca_harness/leaves.py:6449`: the `_LeafNotSpawned` arm added to
  `_failure_class` cannot be reached on the Check paths, because `_LeafHarvest.run`
  (`leaves.py:1426`) catches the exception first. The other caller, the plan advisory at
  `leaves.py:7554`, passes no preflight. It is harmless as a defensive default, and it can stay.

<!-- pdca:leaf-complete -->
