Bash was unavailable in this run (`apply-seccomp` failed before any command started); this review used Read, Grep and Glob only, so nothing was executed.

Line numbers refer to the checkout at `$PDCA_TARGET`. Paths are under `template/src/pdca_harness/` unless they say otherwise.

- NEEDS-HUMAN — **Leg (f) changes merge-mode behaviour, which the brief says it does not do.** The brief rules (f) "in every mode" as a "record change", and leg (i) says the only changes `"merge"` sees are "the digest key and the (f) record". But `merge.py:545-550` treats that record as a control input: `if not pr_url` prints "COMPLETE but has no recorded PR" and stops the wave. Today an iterated bundle whose `gh pr create` is refused records `""`, so a merge-mode wave stops there. With (f) it records the old PR's URL, and `_merge_one` goes on to ready and merge that PR, even though `publish` returned 1. `merge_wave` (`merge.py:132-141`) never sees that return code. So a mode with unattended merges gains a new path to a merge, and no leg tests it. Either scope the (f) URL to `"none"`, which also removes a change `"none"` does not need in the other two modes, or rule the merge-mode change explicitly and add a leg for it.

- NEEDS-HUMAN — **The (f) lookup can undo #632 while the pinned test stays green.** (f) calls `_existing_pr` when `gh pr create` fails. That includes the path at `publish.py:418-422`, which catches any raise "after the push" (`gh` not installed) so the record still gets written. `_existing_pr` calls `subprocess.run` with no guard (`publish.py:588`), so with `gh` missing it raises `FileNotFoundError` before the record write at `publish.py:450`. The result is no `publish.json` for a pushed branch, and `_publish_bundle` then reports "not pushed" (`flow.py:661-665`), which is the #632 failure. The brief says `test_flow_publish_raise_after_push.py:134` "stay[s] as" it is, but that test's stub raises only on `gh pr create` and returns OK for every other command (`:114-117`), so it cannot catch this. The brief should require the lookup to be exception-safe and add a case where `gh pr list` raises as well.

- NEEDS-HUMAN — **Under (f) a clean run prints that it failed.** (f) keeps return code 1 and says the bundle is then "clean", with the run exiting 0. No leg changes the messages on that path. stderr will still say "`gh pr create` FAILED — no draft PR was opened ... This is NOT done" (`publish.py:427-431`) and "COMPLETE but publish did not complete (rc 1) — NOT published; run `pdca publish`" (`flow.py:662-663`). Following that advice repeats the same failure, and a direct `pdca publish` keeps exiting 1 on a healthy bundle. The brief should rule the wording for the case where a PR exists, and what a direct `pdca publish` returns, and assert the wording in (f). The existing assertion at `test_flow_publish_raise_after_push.py:140` applies only when no PR exists.

- NEEDS-HUMAN — **Leg (d) cannot be built as written, and its wording conflicts with the scope section.** It says all four readers go through `read_stack_base` / `_read_stack_base` / `_stack_base_branch`, "which return nothing under `none`". There are two problems:
  - The first two take only `d`, with no `cfg` (`publish.py:683`, `:689`), so they cannot know the mode. Many tests and `integrate.py:956` call them with one argument (e.g. `test_verify_base.py:219`). The brief must choose an optional parameter or gating at each caller.
  - `_stack_base_branch` is `_read_stack_base(d) or _stacks_on_branch(cfg, d)` (`publish.py:759`). Taken literally, returning nothing also drops the `Stacks on` fallback for the worktree (`worktree.py:96`) and drift (`drift.py:67`). Meanwhile `publish.py:238` keeps it, because direct-publish `Stacks on` is out of scope. A `Stacks on` bundle driven outside the flow would then be built and checked on the target base but published on its parent, which is the test-base/deploy-base split `gates.py:528-530` and `:555-556` exist to prevent. The brief should say that only the marker is ignored and the `Stacks on` fallback is unchanged.

  Its "every other reader" also omits `integrate.py:956`. That is probably harmless, since it should be reachable only on stack-mode paths, but I did not trace its callers, so the brief should say so.

- NEEDS-HUMAN — **Leg (e) tells the operator to delete the accepted bundle.** On a re-run the COMPLETE bundle goes through the terminal path, which prints `_terminal_hint`: "already complete — nothing to run. To redo it: rm -rf {d}" (`flow.py:1739`, printed at `:3460-3462`). The brief adds a `"no-pr"` re-check at that same point, but does not rule what the hold says or that this hint must be replaced. An exit 3 alongside "rm -rf" points the operator at destroying accepted work when the fix is `pdca publish <id>`. (e) should require the hold line to name that remedy, require the hint to be suppressed for this case, and assert both.

- NEEDS-HUMAN — **The falsifiability claim is too broad.** It says "(c)–(h) fail because none of the mode's behaviour exists". Some of those legs should pass before the change:
  - (h) requires a dry run to ask no host and report nothing about missing PRs, and nothing reports missing PRs today.
  - (e2) requires exit 0 for close/no-fix and no-target bundles, which should already hold (`publish.py:175-188`).

  Both are no-regression guards. A red→green check held to the brief's wording would either fail on them or push Do into writing artificially red tests. The brief should mark which legs are expected to be red and which are guards.

- NEEDS-HUMAN — **The docs list misses the two pages that state this contract, and some citations are wrong.**
  - `docs/09-configuration-reference.md:54` enumerates only `"stack"` and `"merge"` for `wave_mode`.
  - `docs/08-command-reference.md:91-93` defines exit 3 as "a fold held an accepted bundle out of the run's integration line", which is false for a `"no-pr"` hold, since `"none"` has no fold or line. Neither page is in scope. The same goes for the `_results_rc` docstring (`cli.py:720-729`) and the exit-3 section of `docs/11-troubleshooting.md:74-95`.
  - `docs/03-plan.md:101-102`, which the brief says "stays true", is about plan-review advisories, not wave modes.
  - `docs/07-crosscutting.md:736-746`, cited as "the exit-code paragraph", is about revert detection; exit 3 appears near `:783`.
  - The citations list gives `publish.py:420-432` as a record writer, but that range is the `gh pr create` failure path. The writer is at `:436-450`, as the brief's own Definitions say.

  A "docs updated" check against these line references cannot be applied as written.

- NEEDS-HUMAN — **The tracker record could not be checked, so the rulings are unverified.** `notes.json` and `sources/` are absent from this run's inputs; only `brief.md` and `dependency-state.json` were present. `results/issue_464/split-proposal.md` is not in the target either (only the template `template/templates/split-proposal.md.tpl`). Three things therefore rest only on the brief's own account, and the human should confirm them at sign-off: the 2026-10-30 rulings (fail rather than fall back; trust a legacy record with no digest), the no-carve-out refusal in (c), and the existence of the parent-thread context in #843/#464.

- NEEDS-HUMAN — **The dependency resolves, but everything said about 842 is a forecast.** `dependency-state.json` shows 842 exists and is `PLANNED`, so `Depends on: 842` is valid and the target `main` is plausible. It has not been built, though. The target has no `template/tests/test_config_wave_mode.py` and no validation at `config.py:733`, so leg (b)'s exact message, the test this bundle edits, and "path:line on 842's fold" are all unconfirmed, and the line citations are against `main`. If 842's accepted form differs, (b) needs revising; the brief should say to re-check these when 842 lands.

**Attempted and could not fault:**
- **Root cause:** `"none"` really is absent and the stack-mode assumption is real. `flow.py:2888`, `:2901` and `:3085` all treat anything other than `"merge"` as stack, so the mode-explicit checks are necessary.
- **Empty `integ` under `"none"`:** `integ` is filled only by folds (`flow.py:1560`, `:3134`), so `_point_at_integration` (`flow.py:3016`) should clear stale markers on runnable bundles, consistent with (a).
- **Refusal plumbing:** the citations for (c), (c2) and (c3) match `waves.py:149`, `:379`, `cli.py:673-679`, `:1096-1098` and `flow.py:3337-3340`.
- **`_results_rc`:** a new hold kind falls through to exit 3 without a change to the rule (`cli.py:741-746`).

> **pdca:** Bash was unavailable to this reviewer. The vendor sandbox could not start on this host, so every Bash call it made failed before running (`apply-seccomp: write /proc/self/setgroups (nested userns is capability-restricted; caller must provide CAP_SYS_ADMIN): Permission denied`) and it ran no commands; this review was delivered without Bash.

<!-- pdca:leaf-complete -->
