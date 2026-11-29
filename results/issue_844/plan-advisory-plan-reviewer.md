Bash was unavailable in this run (every command failed with `apply-seccomp: write /proc/self/setgroups … Permission denied`); this review used Read, Grep and Glob only.

# Plan review — wave-mode-none-dependency-hold (#844)

- NEEDS-HUMAN — **The tracker record is missing, so the problem statement cannot be checked against it.** The cwd holds only `brief.md` and `dependency-state.json`. There is no `notes.json` and no `sources/`. The brief rests its framing and its binding rulings on `results/issue_464/split-proposal.md` (brief l.3) and on the 2026-11-11 re-split of 843 into 926/927/928 (l.30). Neither is in the inputs. So I could not test the root cause, the "rulings", or any maintainer constraint (for example, whether the #464 split really wants a hold instead of 843's refusal, or wants `Stacks on` supported under `"none"` at all). Before sign-off, the human should confirm that the brief matches the split proposal, or the bundle should be re-fetched with its thread.

- NEEDS-HUMAN — **The brief says its line citations come from 843's fold, but that fold does not exist yet. The cited lines also fail to match current `main`.** The brief says "Every `path:line` below is re-resolved on 843's fold" (l.5). Its prerequisite 928 is `"state": "PLANNED"` (`dependency-state.json`), so no fold exists that the lines could have been read from. The round-1 response says the findings were checked "against origin/main 3c11556" (l.37). Checked against the target `main`, the cited lines are off in both directions, so this is not a single fold-induced shift:
  - `_runnable` is at `flow.py:681` (brief: `:786-841`).
  - `_base_lacks_merge` is at `flow.py:1010` (brief: `:895-927`).
  - The `line is None` skip is at `flow.py:838-840` (brief: `:807-809`).
  - `merged_into` is at `merged.py:84` (brief: `:72`), and its close/no-fix return is at `merged.py:106-107` (brief: `:93-95`).
  - `_stacks_on_branch` is at `publish.py:767` (brief: `:762`).
  - `integrate.unpublished` is at `integrate.py:256` (brief: `:255`).

  The citation offsets are just stale, but the claim that they were verified on a fold is false, and any brief statement grounded only on "843's shape" has gone unverified. Restate where the citations come from (main@3c11556, symbol names binding), or defer citation until 928 lands.

- NEEDS-HUMAN — **The branch target, the dependency and the falsifiability claim disagree with each other.** The target is `eduralph/pdca-harness @ main` (l.23). The brief also says "On bare `main` the mode does not exist, so the red is only observable on 843's fold" (l.22). The target confirms this: `config.py:739` accepts only `("stack", "merge")`. The only declared dependency is `Depends on: 928`, which is PLANNED. 926 and 927 are not declared. The brief says "928's fold carries all three" (l.30), but nothing here shows that 928's own brief declares 927 → 926. If it does not, a run of 844 after 928 could build on a fold without `wave_mode = "none"`, and every RED leg would be unobservable. Either declare `Depends on: 926, 927, 928`, or record that 928's brief chains them.

- NEEDS-HUMAN — **The scope holds at least three logical changes, not one.**
  1. The hold that replaces 843's refusal under `"none"`, with its release rule and exit 3. This is the stated defect.
  2. **`Stacks on` support under `"none"`.** This means changing how parents are resolved: `waves.py:107-110` today deliberately rejects an archived-only stack parent. It also means changing the publish/cut base at `publish.py` `_stacks_on_branch` and its callers in `worktree.py` and `drift.py`. That is legs (d) and (d2): a new behaviour in four modules plus its own stack-mode pins. The defect line (l.4) only needs `Stacks on` to be *held*. It does not need `Stacks on` to be re-based onto the target.
  3. **A `patch_digest` integrity check on a prerequisite's `publish.json`** (leg g/g2). This is a new failure mode (exit 1, "publish it first") that is not part of "hold until merged".

  The template/doc edits in `brief.md.tpl:31-35` are reasonable riders. Items 2 and 3 each add their own review surface and their own red tests, and they make this `high`-difficulty bundle larger. Consider splitting them off: `Stacks on` under `"none"` could simply be refused, or treated as `Depends on`, until a follow-up.

- NEEDS-HUMAN — **Leg (a)'s exit 3 needs a new hold reason that the exit-code rule does not accept yet, and the brief does not say so plainly.** `cli._results_rc` (`cli.py:741-743`) returns 1 for any non-ok bundle unless its hold reason is `_BASE_HOLD = "base"` (`cli.py:699`). No `"unmerged"` reason exists anywhere in `pdca_harness` (grep: no matches). So leg (a)'s "B stays PLANNED with hold kind `"unmerged"` … exits 3" needs `_results_rc` changed to treat `"unmerged"` as held-before-built. The same edit has to keep (e2) at exit 1: a failed B leaves C PLANNED. The brief cites `:741` only as a peer callsite and never names this change in Scope. Since this change decides the exit code that (a), (c) and (e) all assert, it should be written in.

- NEEDS-HUMAN — **Leg (h) cannot be met by calling `merged_into`. The brief should say which function judges the release.** `merged_into` turns an unreadable PR state into `False` with only a stderr note (`merged.py:114-118`). The Definition of *Released* (l.7) is phrased as `merged_into(...) is True`, which reads an unreadable `gh` as "not merged", i.e. a normal hold. That is exactly what (h) forbids. The citations mention `pr_state` "to tell unreadable from OPEN", but Definitions does not. Either redefine *Released* to use `pr_state`, or state that `merged_into` gains a tri-state answer. If it does, note that `flow._merge_prereqs` (merge mode, #839) is its other caller (`merged.py:100-101`), and (j) keeps that caller's behaviour pinned.

- NEEDS-HUMAN — **(c2) gives `_base_lacks_merge`'s could-not-check answer the opposite meaning per mode, and the brief does not pin stack mode.** `_base_lacks_merge` returns `(reason, False)` for a failed fetch (`flow.py:1023-1024`, via `_carry_checkout` `:1035-1040`). Today that becomes an `off_base` *hold* (`flow.py:851-854`). (c2) makes it exit 1 under `"none"`. (d2) and (j) pin only the `Stacks on` behaviours and the suites in general. Add an explicit leg saying that under `"stack"` a fetch failure in `_base_lacks_merge` is still a hold, so a shared-code change cannot silently flip it.

Attempted to fault the success criterion itself. Legs (a)–(j) are concrete, command-named and red→green-shaped, so I could not fault them as vibes. The one soft spot is (a)'s "no per-bundle base", which needs a named observable (for example, no `bases/` entry or no `_bundle_bases` result), or a reviewer cannot falsify it.

> **pdca:** Bash was unavailable to this reviewer. The vendor sandbox could not start on this host, so every Bash call it made failed before running (`apply-seccomp: write /proc/self/setgroups (nested userns is capability-restricted; caller must provide CAP_SYS_ADMIN): Permission denied`) and it ran no commands; this review was delivered without Bash.

<!-- pdca:leaf-complete -->
