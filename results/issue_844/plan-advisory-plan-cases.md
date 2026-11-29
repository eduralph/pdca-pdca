Bash was unavailable in this run (apply-seccomp: nested userns denied); the review used Read, Grep and Glob only.

# Plan advisory — plan cases (coverage), bundle 844 `wave-mode-none-dependency-hold`

Inputs: `brief.md` and `dependency-state.json` (`928`: exists, PLANNED, declared `Depends on`, which matches the brief's `Depends on: 928`). There was **no `notes.json` and no `sources/`** in this sandbox, so I could not check the brief against the tracker thread. The target at `$PDCA_TARGET` is **`main`, not 843's fold**: `wave_mode` accepts only `stack | merge` there (`config.py:739-740`), and every brief `path:line` lands elsewhere on `main` (`_runnable` is at `flow.py:681`, not `:786`). So I quote `main`'s lines, which are the code 843 builds on.

Dimensions enumerated:
- prerequisite PR state (OPEN / MERGED / CLOSED / unreadable)
- prerequisite record (absent / empty `pr_url` / digest mismatch / no digest / record for another base or mode)
- prerequisite bundle (in batch / out of batch / archived; COMPLETE / not; brief present or absent; patch readable or not)
- merge method (merge / squash / rebase)
- base fetch (ok / fails / ref does not resolve / merge commit unreadable)
- edge kind (the three, plus `Conflicts with`)
- batch shape (single, chain, several prerequisites with mixed outcomes)
- dry run

## Findings

- NEEDS-HUMAN — **No single fail-closed default rule.** The brief lists many cells: (a)–(j), (c2), (d2), (e2), (f2)–(f4), (g2). It never says what happens to a cell it does not list: hold `"unmerged"` (exit 3), fail (exit 1), or keep today's `_runnable` behaviour. Only (e2) says "as today". Every cell below is one that Do would have to settle on its own and Check would raise next round. Suggested fix: add one line, for example: "Any prerequisite state not listed here fails the run (exit 1) and names the prerequisite and what was read; it is never a hold."

- NEEDS-HUMAN — **The prerequisite's PR is CLOSED (not merged).** Leg (a) covers OPEN, (b)/(c) cover MERGED and (h) covers unreadable. A CLOSED PR is not covered. With no new code, `merged_into` returns False (`merged.py:119-120`), so B would be held `"unmerged"` (exit 3), and the hold line's advice ("merge the PR, re-run") cannot be followed. The code already treats CLOSED as its own case in merge mode: `flow.py:1635-1637` says "its PR is closed … reopen it and merge it by hand, or [land it and drop the edge]". The brief should say whether CLOSED is a hold with that reopen advice, or a failure.

- NEEDS-HUMAN — **The prerequisite's record is for another base or mode, while its brief targets the dependent's base.** Leg (f) is "judged from the briefs alone", and (g) checks only that the record exists, `pr_url` is non-empty and the digest matches. Two kinds of record get past both checks:
  - a prerequisite published earlier under `"stack"`, whose record is `stacked-pr` onto a `pdca-integration/*` line;
  - a record whose `repo`/`base` differ from the brief (e.g. the brief was retargeted after publish).

  `merged_into` never counts either one (`counts_into`, `merged.py:130-137`; message at `:121-126`), so B would stay held `"unmerged"` for good, and no merge releases it. Stack mode handles the squash version of this with `_uncounted_squash`, but that is gated to `"stack"` (`flow.py:997`). Merge mode already tells these cases apart: `flow.py:1619-1621` (an `"stacked"` record) and `:1631-1633` ("its PR is on record for … so its merge does not count"). The brief's can-never-land rule needs to cover this case too, or say outright that it is a failure.

- NEEDS-HUMAN — **"Released" says "contains the merged head", which is wrong for squash and rebase merges.** Definitions: "`origin/<base>` … contains the merged head (`flow._base_lacks_merge`)". A squash or rebase merge does not put the PR head on the base. The code counts the base as having the work if it holds **either** the merge commit or the head (`flow.py:1049-1052`, `:1064-1070`). If the brief is taken literally, a squash-merged A in leg (b) is held forever. The brief should say "the PR's merge commit or its head", as the code does, and state which merge methods leg (b)'s fixture exercises.

- NEEDS-HUMAN — **Base-check results that are neither "has it", "lacks it" nor "fetch failed".** Leg (c2) treats every `known=False` as "the base could not be fetched" (exit 1). But `known=False` has three different causes on `main`:
  - the fetch fails (`flow.py:1023-1024`, via `:1039`);
  - `origin/<base>` does not resolve after a successful fetch, e.g. the base branch was deleted (`flow.py:1026-1027`);
  - `gh` cannot read the PR's merge commit (`flow.py:1073-1074`, from `merge_and_head` returning None, `merged.py:187-189`). This is a failed host read, which is (h)'s ground, but (c2) would word it as a fetch failure.

  The brief should give each cause its own outcome and message, or say that all of them are exit 1 with the reason as read.

- NEEDS-HUMAN — **Prerequisite-bundle states the brief stops short of:**
  - **Out-of-batch, not COMPLETE** (PLANNED, DISCONTINUED, AWAITING_SIGNOFF). Today this goes to `unmet` → "skipped — not ready" (`flow.py:815-817`, `:952-954`) and the run exits 1 (`cli.py:742-743`). (e2) covers only an in-batch failed build. Say "as today" or name the outcome.
  - **Out-of-batch or archived with no readable `brief.md`.** Leg (f) is judged "from the briefs alone", so with no brief, can-never-land cannot be decided. Is that a refusal, a failure, or "no usable target → ready" (the Definitions' rule for plain `Depends on`)? Merge mode treats it as its own case (`flow.py:1623-1626`, "no readable brief.md").
  - **`patch.diff` cannot be read** (`has_patch` → None, `merged.py:228-238`; `patch_hash` → None, `:241-247`). The digest check in (g) cannot run, and it is not a close/no-fix either. Merge mode treats this as its own case too (`flow.py:1644-1646`).

- NEEDS-HUMAN — **`Conflicts with` under `"none"`.** The brief says "all three edge kinds" (`Depends on`, `Depends on (merged)`, `Stacks on`). `_runnable` also holds a bundle for its `Conflicts with` partners (`partners`, `clashed` and `unbuilt_partners`, `flow.py:786-794`). Those hold lines say "no line of this run holds that work" (`:958-962`, `:965-970`), which is the "line of this run" wording that leg (a) bans. Under `"none"` there is no line. Neither Scope nor Out of scope says whether a conflict partner is held, ignored, or keeps today's message. If 843 (927) already settles this, the brief should cite where.

- NEEDS-HUMAN — **One dependent with several prerequisites that have different outcomes.** Example: B `Depends on: A, D`, where A's PR is OPEN (hold, exit 3) and D has no record (g: exit 1), or D's PR cannot be read (h: exit 1). The brief gives an exit code per leg but does not say which wins for one dependent, or across the run. `cli._results_rc` makes exit 1 win over 3 (`cli.py:709-719`, `:741-746`). But the new `"unmerged"` kind has to be added next to `_BASE_HOLD` as "held before built" (`:741`), and the brief should state that precedence: a failure beats a hold, and a single bundle gets both lines.

## Covered cells (no finding)

These cells are covered:
- OPEN PR (a)
- MERGED and on the base (b)
- MERGED but not on the base (c)
- base fetch fails (c2)
- the `Stacks on` and `Depends on (merged)` edge kinds (d), with the stack-mode pins (d2)
- chain (e), failed middle link (e2)
- another repo, `Onto branch`, merged-with-no-target (f); close/no-fix (f2); in-batch (f3); CSV sweep (f4)
- no record / empty `pr_url` / digest mismatch (g); no digest (g2)
- unreadable host (h)
- dry run (i)
- dependent with no target (Definitions)
- archived prerequisite (b, d)

> **pdca:** Bash was unavailable to this reviewer. The vendor sandbox could not start on this host, so every Bash call it made failed before running (`apply-seccomp: write /proc/self/setgroups (nested userns is capability-restricted; caller must provide CAP_SYS_ADMIN): Permission denied`) and it ran no commands; this review was delivered without Bash.

<!-- pdca:leaf-complete -->
