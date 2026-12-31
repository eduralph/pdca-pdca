# Act log — pdca-pdca

> Append-only, cross-cycle (docs 02 §ACT). Each entry records which frozen
> bundles an Act review considered, what their records exposed, the concrete
> process deltas applied (each located by a path / rule ID / template field), and
> how the next review will judge whether the delta worked. Act never re-decides a
> contribution's disposition. New entries are appended at the end of this file —
> never prepended, never inserted between existing entries.

<!-- Template for a new entry:

# Act review — <date> — cycles considered: <issue_ids>

## What the cycles' records exposed
- <pattern across one or more cycles, citing SUMMARY §6/§7/§10>

## Process deltas
- Spec template: <field added/clarified/removed>            (path)
- Ruleset: <rule added/retired/relaxed/tightened>           (path:line)
- Gates: <check added/promoted/moved>                       (path:line)
- Agent role prompts: <agents/*.md / skill adjustment>      (path:line)

## Follow-ups routed (not process deltas — work handed to an owner)
- Another bug (project/component): filed <tracker> #NNNN    (link)
- Design issue: <name> → dedicated design phase, owner <who>
- Harness/driver issue: this repo's tracker | template feedback upstream  (link)
- Other open Act item: <item> → owner <who>, next step <…>

## How effectiveness will be judged
- The next Do phases should not recreate <specific issue>. Watch the next K cycles.
-->

# Act review — 2026-09-19 — cycles considered: issue_481, issue_498, issue_508, issue_526, issue_528, issue_549, issue_550, issue_565, issue_566

Tenth Act review — nine bundles frozen since the 2026-09-15 review (the index
carried all 65; the 56 previously reviewed were considered only for effectiveness
follow-up). Eight merged-wider with a patch, one closed as a split (issue_498). One
recurring class, and it is the one the last review aimed at: the fix worked on the
brief side and missed on the reviewer side. One delta applied and one issue filed,
both agreed with the human (the entry was first written with them proposed-only:
this instance still carries the pre-#534 Stop hook, which demands the entry before
the human can answer).

## What the cycles' records exposed

- **T5 prior art by path — still 8 of 8 patch bundles** (481, 508, 526, 528, 549,
  550, 565, 566 §6; two ledger keys, rows 21–22). The 2026-09-15 delta (PR #64,
  merged 2026-09-18) did its half: all eight briefs now cite a closed-unmerged PR
  search **by path** (e.g. `results/issue_549/brief.md:121-122`,
  `results/issue_550/brief.md:101-103`). The §6 item did not drop because the
  reviewer words it differently now: "the brief records the search, but this target
  has one synthetic commit and no remotes, so I cannot settle it". Cause, located in
  this instance: the sentence that review added at `docs/INTEGRATION.md:132-134`
  says the reviewer "cannot rerun either command". That is wrong for the closed-PR
  command — `gh pr list -R eduralph/pdca-harness …` needs network only, not a local
  remote; the reviewer leaf has network (`pdca.toml:1044-1045`), and issue_534's
  reviewer ran exactly that and gave T5 PASS (`review-evidence/prior-art.json`). The
  reviewer prompt (`agents/reviewer.md:139-140`) says "where it can't be
  mechanically settled, raise it NEEDS-HUMAN", and with local git useless it takes
  that exit every time. The 2026-09-15 criterion guessed "planner prompt needs the
  pointer"; the records say the planner is fine and the reviewer is the gap.
- **Cut-off advisory fragments in §6** (526, 550, 566 this wave; 462, 472 earlier) —
  e.g. issue_566 "`drive_claim.held()`'s success path doesn't suppress `OSError`
  on". Known: upstream #527 (multi-line NEEDS-HUMAN joining) closed 2026-09-16 but
  is in no release; this instance renders v0.57.0. Expected until the next update.
- **Structural, no delta:** Validation fitness-to-purpose 8 of 8; C4 "unverifiable"
  on a test-only patch (508); split-close confirmation (498). T2/T3/T4 oracle
  classes, the copier skip and the plan-advisory "no artifact" class: 0 of 9 — still
  cleared (plan-advisory stays off until #526, closed upstream, reaches a release).
- **One-off:** issue_508 C5 "test adds no import of `pdca_harness`" — correct for a
  test that scans a rendered command file; no pattern.
- **Size backstop at 125:** did not fire this wave. issue_565 came in at 84 KB with
  0 rounds and issue_481 took 2 rounds at 35 KB; neither is the "≥3 attempts with
  no rule firing" miss the last review said to watch for.

## Process deltas

Agreed with the human; shipped as draft PR https://github.com/eduralph/pdca-pdca/pull/68 — the human marks ready / merges.

- **Spec routine:** `docs/INTEGRATION.md` §5 (`:132-141`) — the sentence "the
  reviewer … cannot rerun either command — the brief's cited output is what it
  checks" is replaced by a "Reviewer re-check (T5)" bullet: the merged-history `git`
  command cannot run in the reviewer's one-commit target, but every
  `gh … -R eduralph/pdca-harness` command can (network only); the reviewer reruns
  the closed-PR command for the patch's paths, checks merged history with
  `gh api "repos/eduralph/pdca-harness/commits?path=<path>&per_page=10"` (tested
  2026-09-20), and marks T5 prior art PASS when the output matches the brief —
  NEEDS-HUMAN only when the two disagree or `gh` fails.
- No template, ruleset, gate or config change. The reviewer prompt's fallback
  sentence (`agents/reviewer.md:139-140`) is template-owned; change it only if the
  §5 rewording alone does not move the number (see below).
- **Ledger** (`process/act-ledger.json` rows 21–22): note added pointing at this
  entry. Rows 15–17 (validation) are the structural class of row 1.

## Follow-ups routed (not process deltas — work handed to an owner)

- Harness/driver issue (upstream, Milestone 0.61.0), from issue_565 §10, the
  human's own note "Make an issue for 0.61": every driver entry point that starts
  work on a bundle must take a drive claim — `pdca run` / `signoff` / `publish` and
  the CSV batch's Plan session take none; also the `_runnable` prerequisite skip
  (`flow.py:641-643`) holds its claim for the whole run while
  `docs/07-crosscutting.md` and the comment at `flow.py:626-627` say it is let go.
  Filed **https://github.com/eduralph/pdca-harness/issues/573**.
- Carried, open upstream, no new filing: #556 (size tolerance band + calibration),
  #557 (`_brief_snapshot` when advisory is off), #501 (signal identity — it split
  this wave's T5 class into two keys again).
- Landed upstream since the last review, waiting for a release + `copier update`:
  #526, #527, #528, #534. When #528 arrives, new entries go at the end of this file
  and the end-of-file markers can go.
- Open Act item (carried, unchanged): triage rubric should state five buckets
  explicitly (issue_316 §10) — no triage brief ran.

## How effectiveness will be judged

- T5 prior art: once the §5 rewording merges, the class should drop from 8 of 8 to
  near 0 in the next wave, with reviewers citing their own `gh` output. If it still
  recurs, the next step is an upstream change to the reviewer prompt's fallback
  sentence, not more instance wording.
- Fragment class: should clear on the first wave after the release carrying #527.
  Recurrence after that is the signal.

---

# Act review — 2026-09-15 — cycles considered: issue_467, issue_480, issue_527, issue_529, issue_534

Ninth Act review — five bundles frozen since the 2026-08-15 review (the index
carried all 56; the 51 previously reviewed were considered only for effectiveness
follow-up). All five merged-wider. One new recurring class (T5 closed-PR prior art,
4 of 5) and one false "ineffective delta" flag. Two deltas applied with the human
(the entry was first written with them proposed-only: this instance's pre-#534 Stop
hook blocked the turn end and demanded the entry before the human had answered — a
live case of the deadlock upstream #534 fixes). Five follow-ups filed upstream.

## What the cycles' records exposed

- **T5 prior art: closed/rejected work is searched by issue number, not by path —
  4 of 5 bundles** (467, 480, 527, 529 §6; worded four different ways, so the
  driver did not register it as recurring — the #501 signal-identity problem again).
  Every brief's "Prior-art check" line runs merged history by path, then says "No
  closed/merged PR references #N". The reviewer cannot redo it locally: since the
  #419 fix its target is a one-commit snapshot with no remotes. Cause located in this
  instance, not upstream: `templates/brief.md.tpl:88` and
  `.claude/agents/planner.md:37` both require closed PRs *by path*, but the routine
  they defer to, `docs/INTEGRATION.md:121-127` (§5), gives a by-path command for
  merged history only. issue_534's reviewer settled it itself via the GitHub API
  (T5 PASS), so it is mechanically settleable. Distinct from the 2026-08-01 class
  (network), which stays cleared.
- **"⚠ Ineffective delta" on the size backstop is a false alarm.** It "recurred" in
  issue_534 — 5 build attempts, 3 iterate-to-Do, 1 iterate-to-Plan after the rounds
  rule tripped — where the new `patch_kb = 80` (PR #60) fired on the final 89 KB
  patch. A true positive. Two record problems made it look ineffective:
  (a) the ledger row `process/act-ledger.json:99-104` still describes the 2026-08-09
  values and says the re-tighten "awaits the human", though #50/#51 closed and PRs
  #60/#61 merged; (b) `size-signal.json` for 534 reads `rounds: 0, replans: 1` —
  rounds reset at a re-plan by design (`src/pdca_harness/size_signal.py:121-155`),
  and `scripts/size-calibrate` shares that count, so the next calibration would
  score the corpus's most-churned bundle as an 80 KB false positive.
- **Structural, no delta:** Validation fitness-to-purpose in 5 of 5 (human-only by
  design). T2/T3/T4 oracle classes stay at 0 — still cleared.
- **Plan-advisory leaf:** disabled by PR #61 pending upstream #526 (open); nothing
  to judge this wave.

## Process deltas

Agreed with the human; shipped together as draft PR
https://github.com/eduralph/pdca-pdca/pull/64 — the human marks ready / merges.

- **Spec routine:** `docs/INTEGRATION.md` §5 gains a closed/rejected-work check
  command **by affected path** (after the merged-history command, `:128-135`):
  `gh pr list -R eduralph/pdca-harness --state closed --limit 1000 --json number,title,mergedAt,files -q '.[] | select(.mergedAt == null) | select(any(.files[]; .path | IN("<path>", …))) | "\(.number) \(.title)"'`
  (tested 2026-09-16, ~13 s). Upstream has exactly one closed-unmerged PR ever
  (#4, `README.md` only), so a brief discharges this in one line; the reviewer
  cannot rerun it (one-commit target), so the brief's cited output is what it checks.
- **Spec template:** `templates/brief.md.tpl:88` Prior-art field now says
  "closed-unmerged PRs (the `docs/INTEGRATION.md` §5 commands; cite their output,
  not an issue-number search)".
- **Gates/config:** `pdca.toml [driver.size_signal] patch_kb = 80 → 125`
  (`pdca.toml:345-350`), the human's call: a patch a little over the line is not a
  split signal on its own, and 80 fired on issue_534 for exactly that. `rounds` and
  `patch_files` unchanged. The smarter rule the human asked for — a tolerance band
  (≈10% over should not fire on size alone) — is harness machinery, routed upstream
  below rather than hand-rolled here.
- **Ledger:** the size-backstop row (`process/act-ledger.json`) rewritten to record
  the 80 (PR #60) and 125 (this review) settings, the 534 firing as a true positive,
  and that calibration must count pre-re-plan rounds before its numbers are used.

## Follow-ups routed (not process deltas — work handed to an owner)

- Harness/driver issue (upstream, `size_signal.py` + `scripts/size-calibrate`):
  size backstop needs a tolerance band; calibration scores a re-planned bundle as
  `rounds: 0` and would call 534 a false positive → filed
  **https://github.com/eduralph/pdca-harness/issues/556**.
- Harness/driver issue (upstream, from issue_480 §10): `do_plan` builds
  `_brief_snapshot` even with no plan-advisory leaf configured (`leaves.py:917`) →
  filed **https://github.com/eduralph/pdca-harness/issues/557**.
- Harness/driver issues (upstream, from issue_534's adversarial review, against
  PR #555): missing `pdca.toml` treated as a readable doctor table (`handoff.py:342`)
  → **https://github.com/eduralph/pdca-harness/issues/558**; a raising dependency
  clause drops the bundle's field problems (`handoff.py:128-141`) →
  **https://github.com/eduralph/pdca-harness/issues/559**; no test guards against a
  `Stop` hook returning via agent frontmatter →
  **https://github.com/eduralph/pdca-harness/issues/560**.
- Known, no new filing: this session hit the Stop-hook turn-end block that upstream
  #534 fixes; the instance copy changes at its next `copier update`. `/handoff` still
  needs the end-of-file marker (upstream #528, open).
- Open Act item (carried, unchanged): triage rubric should state five buckets
  explicitly (issue_316 §10) — no triage brief ran.

## How effectiveness will be judged

- §5 command: the next wave's briefs should cite its output, and the T5
  "closed/rejected by path" §6 item should drop from 4 of 5 to 0. Recurrence with
  the command in place means the planner prompt needs the pointer, not just the
  template.
- Size backstop at 125: judge firings against total build attempts
  (`loop-telemetry.json` `iterations_to_pass`), not `rounds` alone. A bundle that
  churns ≥3 attempts *without* firing any rule is the miss to watch for; once
  upstream #556 lands, re-run `scripts/size-calibrate` with the corrected outcome.

---

# Act review — 2026-08-15 — cycles considered: issue_462, issue_466, issue_474, issue_475, issue_476, issue_494, issue_495, issue_497, issue_507

Eighth Act review — nine bundles frozen since the 2026-08-10 review (the index
carried all 51; the 42 previously reviewed were considered only for effectiveness
follow-up). All nine merged-wider. This is the **first wave after the 2026-08-13
v0.57.0 update**, so it is the wave that judges the criteria the last five reviews
set — and they are met, decisively. One new finding dominates instead: **a leaf
that has never once run**. Two deltas are proposed and located below but **not
applied** — the human's decision on both was still outstanding when the session's
exit contract came due; nothing was changed unilaterally. Three follow-ups routed.

## What the cycles' records exposed

- **Every class the v0.57.0 update was meant to clear is gone — 0 of 9.** The
  criteria from the 2026-08-13 maintenance record are discharged:

  | class | before | this wave |
  |---|---|---|
  | T2/T3/T4 oracle-unreproducible (`run-docs-check.sh` / `run-suite.sh` / contribcheck absent) | 3–4 §6 items per bundle | **0 of 9** |
  | T4 recorded as a vacuous PASS at Check | 9 of 9 at the first review | **0 of 9** |
  | copier absent → 7 render/update tests skipped | 4 of 5 last wave | **0 of 9** |
  | C4 false `unverifiable` (mid-line marker, #428) | recurring | **0** |
  | size backstop fired | 2 of 5 last wave | **0 of 9** |

  The three C4 items that remain (476 docs-only, 495 test-only, 507 test-only) are
  the *genuine* structural case — no production hunk to revert — and issue_507's
  §6 cites `gate-logs/C4-verify.log:10`, i.e. the human is now handed the gate's
  own output. That is the #370/#403 log retention working end to end. Ledger rows
  for the cleared classes marked CONFIRMED CLEARED.

- **The plan-advisory leaf has never produced a single review — 9 of 9 bundles,
  and the record tells the human the opposite.** Every bundle since the leaf went
  live on 2026-08-13 carries `- NEEDS-HUMAN — plan-advisory leaf 'plan-reviewer'
  did not produce findings (produced no artifact)`, and all nine
  `plan-advisory-plan-reviewer.md` files are the **byte-identical** NOT-COMPLETED
  placeholder (one md5 across 462/466/474/475/476/494/495/497/506). Reproduced at
  this review rather than inferred — three facts compose:
  1. `_seed_plan_sandbox_settings` (`src/pdca_harness/leaves.py:2419-2454`) makes
     this the **only** leaf that turns the vendor sandbox **on**, fail-closed
     (`allowUnsandboxedCommands: false`, `failIfUnavailable: true`) with
     `--setting-sources project`. The Check-side advisory leaves call
     `_seed_sandbox_settings`, which writes **no file at all** when the instance
     grants nothing (`leaves.py:2282-2285`) — so they inherit the operator's
     ambient, sandbox-off settings and work fine. That is why this hid.
  2. This host denies unprivileged user namespaces —
     `kernel.apparmor_restrict_unprivileged_userns = 1` (Ubuntu default);
     `unshare -Ur true` → `Operation not permitted` — so bubblewrap cannot start
     and **every** Bash call in that leaf fails, `echo hello` included.
  3. The leaf has **no other write route**: argv `--allowedTools
     Read,Bash,Grep,Glob` (`pdca.toml:880`) and `agents/plan-reviewer.md`
     frontmatter `tools: Read, Bash, Grep, Glob`, while both the driver prompt
     (`leaves.py:2915`) and the agent's "## Output" section require it to *write a
     file*.

  The probe run answered: *"The Bash tool is entirely non-functional in this
  environment (sandbox setup itself fails with a seccomp/userns permission error
  before any command runs — even `echo hello` fails). I have no Write/Edit tool
  available… The write did not succeed."* — **rc 0**. So `leaves.py:3152-3155`
  takes the `else` branch and files it at `_FAIL_SUBSTANTIVE`, whose placeholder
  reads *"The leaf ran but did not yield a usable verdict; do not assume an infra
  blip."* It is an infra blip. Cost: ~6.5 min of sonnet/high per bundle producing
  nothing, ×9, plus a false §6 adjudication each.

- **The same leaf's effectiveness telemetry is a trap right now.** §10 carries
  `Plan advisory: 0 finding(s); brief revised: no` in 8 of 9 bundles and the
  driver registered it as a recurring signal — which reads as "plan review earns
  nothing" when it actually means "plan review never happened". Recorded in the
  ledger so a future review does not retire `[[leaves.plan_advisory]]` on it.

- **§6 keeps only the first physical line of a multi-line NEEDS-HUMAN bullet —
  recurring across two waves.** issue_462 §6 shows two items that end
  mid-sentence (`` `template/src/pdca_harness/merge.py:143-160`
  (`_wait_for_green`): ``, `` `template/tests/test_merge.py`: every new/updated
  case that ``); issue_472 carried four last wave. The source is a well-formed
  advisory finding (`results/issue_462/check-advisory-code-review.md:9-20`) whose
  body is indented continuation lines; `assemble.py:465-468` iterates
  `splitlines()` and never joins them. Sibling of closed #336 (which fixed §1–8
  for multi-line *brief* fields); §6 was never covered. The human clears a
  question that ends mid-sentence.

- **The size backstop's re-tighten is now calibrated.** Carried from 2026-08-13
  as due. `scripts/size-calibrate` over the 53-bundle corpus: median patch 24.7 KB,
  p90 48.6 KB, p95 71.2 KB, max 124.8 KB; only 2 bundles ever churned (≥3 rounds).

## Process deltas

**Both are located and evidenced; NEITHER is applied — the human's decision was
outstanding when the exit contract came due, and Act does not change the system
unilaterally.** Nothing is being missed meanwhile: the backstop fired 0 times this
wave, and the plan leaf is inert either way.

- **Proposed — Gates/config:** `pdca.toml [driver.size_signal] patch_kb = 125 → 80`;
  `rounds` stays 3; `patch_files` stays 25. Evidence: 80 KB fires on exactly
  {issue_472 (124.8 KB, 4 rounds), issue_473 (90.6 KB, 3 rounds)} — both true
  positives, and it catches them on the *first* round rather than after the rounds
  accumulate — with **0 false positives** (largest converged patch: issue_331 at
  71.2 KB). File count is deliberately left loose because it does **not**
  discriminate here: converged bundles reach 13 files (331, 375, 401) while both
  churners are 6–8, so tightening it would only manufacture §6 items. Note that
  125 was set so loosely that issue_472 — the bundle everyone agrees was oversized
  — missed it by 0.2 KB.
- **Proposed — Leaf config / host prerequisite:** the plan-advisory leaf
  (`pdca.toml:873-880`) is inert on this host until one of two things happens:
  (a) the host is allowed to start the vendor sandbox
  (`kernel.apparmor_restrict_unprivileged_userns=0`, or an AppArmor profile for
  `bwrap`) — a hardening decision that is the human's, not Act's; or (b) the leaf
  is commented out until upstream #526 lands, so it stops burning a leaf and a
  false §6 item per bundle. Either way the config block should carry a located
  note recording the host prerequisite, which is currently documented nowhere.

## Follow-ups routed (not process deltas — work handed to an owner)

- Harness/driver issue (upstream — the machinery is template-owned, per the
  template-vs-instance boundary): plan-advisory leaf inert on a userns-restricted
  host; fail-closed sandbox kills its only write route and the empty result is
  misclassified as substantive → filed
  **https://github.com/eduralph/pdca-harness/issues/526** (Milestone 0.60.0, bug;
  full reproduction included).
- Harness/driver issue (upstream): SUMMARY §6 keeps only the first physical line
  of a multi-line NEEDS-HUMAN bullet (`assemble.py:465`) → filed
  **https://github.com/eduralph/pdca-harness/issues/527** (Milestone 0.60.0, bug).
- Harness/driver issue (upstream), **found by this session's own exit contract**:
  a conforming Act session cannot pass `/handoff`. `process/act-log.md.jinja:7`
  ships "Newest entries on top", so the entry is *prepended*; `handoff.py:190-194`
  looks for the entry id only in `text[prev_len:]`, i.e. text appended at the
  **end**, and FAILs with "'2026-08-15' appears only in act-log text that predates
  this session". First Act review since the v0.57.0 baseline shipped, first
  failure. → filed **https://github.com/eduralph/pdca-harness/issues/528**
  (Milestone 0.60.0, bug). Workaround until it lands: the labelled
  `<!-- act-session marker -->` trailer at the bottom of this file — the entry
  itself stays where the convention puts it.
- Harness/driver issue (upstream, **no duplicate filed**): no preflight checks
  that a leaf which *requires* the vendor sandbox can start one on this host —
  added as a concrete row to the existing #452 ("validate the whole setup before a
  flow runs") →
  https://github.com/eduralph/pdca-harness/issues/452#issuecomment-5306571380.
  This is the #375/#403 "nobody probes the sandbox interior" class again, one
  layer down: the instance was configured correctly; the host could not honour it.
- Another bug (this instance, its own tracker): the plan-reviewer half of
  **eduralph/pdca-pdca#48** ("Activate the four leaves that shipped stubbed") is
  activated in *configuration only* — nine bundles, zero reviews. Recorded on the
  issue so it is not closed on the strength of the config edit, with the exit
  criterion it still owes (a wave whose artifacts differ from each other) →
  https://github.com/eduralph/pdca-pdca/issues/48#issuecomment-5306596659.
  Also noted there: split children never get the plan-advisory pass at all
  (upstream https://github.com/eduralph/pdca-harness/issues/480, open, pre-existing).
- The two proposed deltas above are **tracked, not left as loose Act items** — at
  the human's request they were filed on this instance's own tracker so the
  decisions carry an owner and a record rather than a bullet in this log:
  - **https://github.com/eduralph/pdca-pdca/issues/50** — re-tighten the size
    backstop to `patch_kb = 80` (full calibration evidence in the issue), or record
    that we keep it loose. Either answer closes it; silence carries it to a fourth
    review.
  - **https://github.com/eduralph/pdca-pdca/issues/51** — the plan-advisory leaf
    runs on every bundle but cannot write on this host: option A (allow the host to
    start the vendor sandbox) or option B (disable the leaf until harness#526), plus
    the config-block note recording the host prerequisite either way.

  Owner: the human. Neither is applied; nothing in `pdca.toml` was touched.
- Open Act item (carried, unchanged): triage rubric should state five buckets
  explicitly (issue_316 §10) — no triage-class brief has run since, so there is
  still nothing to judge.

## How effectiveness will be judged

- **The plan leaf is the next review's headline.** If the host is fixed or #526
  lands, the next wave must show `plan-advisory-plan-reviewer.md` files that
  *differ from each other* and a `plan-advisory-benefit.json` with a non-zero
  findings count somewhere. Nine identical placeholders again = the routing failed.
- **The v0.57.0 clearances are now the baseline, not a hypothesis.** Any
  reappearance of the oracle-unreproducible / vacuous-T4 / copier-skip classes is a
  regression to file, not a known-open item to re-record.
- **If the size delta is applied**, the next review checks that it fires only on
  bundles that genuinely churned; a firing on a bundle that converged in 0 rounds
  is a false positive and the threshold goes back up.
- **#527 (§6 truncation)** is verifiable by eye: no §6 item in a future bundle
  should end mid-sentence.

---

# Maintenance record — 2026-08-13 — template update to v0.57.0

**Not an Act review** — no bundle was considered and no disposition was touched.
This records the discharge of the open Act item carried by the last five reviews
(2026-08-05 through 2026-08-10), so the next review can judge the effectiveness
criteria those reviews set. The review itself is still owed.

## What was done
- `copier update` v0.56.0 → **v0.57.0**; `.copier-answers.yml` now pins it.
- **The two standing stopgap reverts, per the 2026-08-02 criterion.** The T3
  verdict-line hack and the #31 gate-log tee are gone from
  `engine/scripts/run-suite.sh`: #370 (native `gate-logs/<rule_id>.log`) and
  #402/#428 (a gate declares its own evidence) both ship in the release. Every
  engine gate now declares a `PDCA-EVIDENCE:` verdict on **both** its green and
  its red path — corrected 2026-08-13 after a codex review: the first cut left
  `run-docs-check.sh` and `run-host-ci.sh` under `set -e`, so a failing checker
  aborted the script before its declaration and the undeclared-evidence fallback
  (`gates.py:771`, the last output line) stayed in force on exactly the red row a
  human opens. `run-verify.sh`'s exit-77 paths were already correct: a
  `PDCA-UNVERIFIABLE:` reason becomes the row's evidence through its own branch
  at `gates.py:765`.
- Wired from the release: `dependency_halt`, `leaf_memory_max = "16G"`,
  `[gates] default_timeout_secs = 3600`, a `host_ci` row running the target's
  docs-check.yml on the pushed tree, and `[records] mode = "commit"`.

## What the next review must judge (the criteria the earlier reviews set)
- The T2/T3/T4-oracle-unreproducible and C4-false-unverifiable §6 classes should
  stop recurring. **Recurrence after this date is the signal**; before it is not.
- T4 Check rows should read `deferred`, not a vacuous PASS. Confirmed on the
  offline selftest; confirm it on real bundles.
- A red T3 should carry an inspectable `gate-logs/` file. Confirmed present.
- The 2026-08-02 criterion for the stopgap revert: if the decoy-path evidence
  reappears now that `PDCA-EVIDENCE:` carries it, **reopen upstream #402 rather
  than re-adding the stopgap**.

## Carried forward, unchanged
- **#474 did not make the cut.** The `PDCA_BASE` ambient-env leak — the
  classified cause of the recurring T3 red on stacked bundles — is still open
  upstream. A stacked-bundle T3 red after this update is #474, not a regression.
- **The size-signal re-tighten is now due but NOT done.** v0.57.0 carries #446,
  so the discounting is live; re-tightening is a calibration judgment against
  the corpus (`scripts/size-calibrate`), not a config edit, and belongs to the
  next review. The loosened thresholds stand until then.

## Found while updating — new, for the next review to route
- **A shipped test pair cannot both pass in an instance that enables
  `[leaves.sandbox]`** (this instance enabled it at the 2026-08-01 review, for
  the T5 prior-art check). `test_families.test_leaves_sandbox_is_declared_exactly_once`
  requires exactly one `[leaves.sandbox]` header counting commented ones;
  `test_the_commented_example_parses_when_uncommented` requires a commented one
  to exist. Activating the table makes them mutually exclusive — demonstrated,
  not inferred. This is the issue **#386** class (a suite that ships into
  instances may assert only what holds in every sanctioned posture) and it is
  the sole remaining `make check` failure. **Not a regression: it predates the
  update** — the pre-update baseline was 4 failures, of which v0.57.0 fixes one
  (`test_remote_control_docs.test_it_stays_off_by_default`) and this change
  fixes two (the `[driver.size_signal]` example pair). Filed upstream as
  **eduralph/pdca-harness#507** (bug, Milestone 0.60.0).
- **The same #386 class, hit during the update:** v0.57.0's new
  `test_verify_red_leg.py` / `test_verify_base.py` assert the C4 *skeleton's*
  prose is present in `engine/scripts/run-verify.sh` — wording a filled-in gate
  legitimately replaces, and which the skeleton (`:2`) and `engine/README.md`
  (`:31`, `:84`) tell every instance to replace. Eight failures. Resolved by
  restoring the published contract above this instance's implementation; kept
  on the human's call pending the upstream fix, and marked TEMPORARY in the file.
  **Correction to the first reading:** that restoration is defensive, not
  necessary — `engine/README.md` also ships to instances, is not a fill-in file,
  and carries the same contract and truth table (`:56-67`), so the rule survives
  for any instance that replaces the skeleton. Documented inside #507 rather
  than filed separately, so the split stays the maintainer's call.
- **`host_ci` fetches the network at publish.** The target's `render_site.py`
  pulls mermaid, mirroring the target's own CI. A network blip now blocks a
  push rather than failing a PR check after the fact. Bounded at 900s by a
  ROW-LEVEL `timeout_secs`, not by the `[gates] default_timeout_secs` fallback —
  see below.
- **`[gates] default_timeout_secs` does not reach a `host_ci` row at publish**
  (codex review, 2026-08-13). The fallback is applied by
  `gates._run_one(default_timeout=…)`, and the Check-time caller passes it
  (`gates.py:427`) while the publish-time re-run does not (`publish.py:930`), so
  the parameter defaults to `None`. A row's own `timeout_secs` travels in the
  check dict and binds in both (`gates._gate_timeout` reads it first), which is
  how this instance now bounds the row. Left unfiled pending the maintainer's
  view — the harness's own comment presents the fallback as covering "every row
  without its own bound", which holds at Check and not at the seam where a push
  is waiting.

# Act review — 2026-08-10 — cycles considered: issue_413, issue_458, issue_459, issue_472, issue_473

Seventh Act review — five bundles frozen since the 2026-08-09 review (the index
carried all 42; the 37 previously reviewed were considered only for
effectiveness follow-up). All five merged-wider. **No process delta warranted**
— the wave's dominant class is caused by upstream test machinery and its symptom
clears with the release; the deltas from the last two reviews are holding. Seven
follow-ups routed, one of them against the Act instrumentation itself.

## What the cycles' records exposed
- **The wave's dominant §6 class is a false proposition in a test guard, and the
  last review's log-retention delta is what let it be settled.** "Supply
  `copier` / rerun the 7 render/update tests" lands in **4 of 5** cycles (413,
  458, 459, 472). The retained `gate-logs/T3-suite.log` in **every one of them**
  shows those 7 tests *running* and passing under the gate (`Ran 7 tests … OK`,
  verbose, with names) — so issue_472 §10's conclusion that "the gate
  environment lacks copier" is refuted by its own bundle's log. The real cause,
  verified on the host: `copier 9.17.1` is installed as a CLI at
  `~/.local/bin/copier`, shebanged to its own venv
  (`~/.local/share/copier-venv/bin/python3`), while all three root modules gate
  on **library importability in the running interpreter** and then report it as
  **tool installation** — `try: from copier import run_copy` → `HAVE_COPIER` →
  `@unittest.skipUnless(HAVE_COPIER, "copier not installed")`
  (`tests/test_render_and_run.py:22-31`, `tests/test_update_compat.py:33-37`,
  `:232`, `tests/test_render_cli_name.py:47-52`). The gate leg is green only
  because this instance works around it: `run-suite.sh` runs the root suite with
  `.venv/bin/python3` and `[install].extra_bootstrap` (`pdca.toml:217`)
  pip-installs copier into that venv. The reviewer has no such workaround, so it
  correctly reported coverage it could not obtain. Routed as **#495**.
- **The Act instrumentation could not have found that class — and did not.** A
  recurring signal is keyed on the **first eight words** of the finding
  (`src/pdca_harness/act.py`, `_norm` → `" ".join(words[:8])`). Run over this
  wave, the one class appearing 4 of 5 times yields four distinct keys —
  `supply \`copier\` and decide whether render/update compatibility is` /
  `rerun render and \`copier update\` compatibility with copier` /
  `install/import copier and rerun the seven root render/update` / `accept the
  runtime baseline only after rerunning the` — count 1 each, so **no ledger
  entry and no line in the index's recurring-signals list**. It was found only
  by reading the five bundles by hand. What the index *did* flag as recurring is
  largely formulaic openers ("t4 contribution — decide whether to rely on"), two
  of which are near-duplicates of each other, so the same class is split at one
  end and double-counted at the other. The instrumentation measures *phrasing*,
  not *class*, and is biased toward findings whose wording is boilerplate. This
  is the same open question as triage's recurrence identity (routed as a design
  item on 2026-08-01, unresolved); routed as **#501**, explicitly linked so both
  call sites get one answer.
- **The oracle-absence classes are gone — #31's local work CONFIRMED
  EFFECTIVE.** "T2 Shape — the docs runner is absent", "C4 — the verify oracle
  is a skeleton", "T4 — no runnable contribcheck" dominated every earlier wave
  and appear in **zero** of these five cycles. The resolvable `./scripts/pdca`
  wrapper + wired engine scripts removed them.
- **The size-backstop retune is holding.** At `rounds = 3` it fired only on
  issue_472 (4 rounds) and issue_473 (3 rounds) — both genuinely multi-round
  implementation slices in the adoption core — and stayed silent on 413/458/459.
  No firing this wave was noise. No re-tune; still provisional pending #446/#477
  via the release.
- **#474's stacked-bundle T3 red did not recur.** issue_459 and issue_473 are
  both stacked on `pdca-integration/main`, and both have green T3 rows with
  clean retained logs. #474 is still open upstream, so this is "not observed",
  not "fixed" — recorded so the next review doesn't read it as either.
- **Two of the five bundles were driven by a newer driver than the other
  three.** issue_472 and issue_473 carry `C4-verify.log`, `T2-docs.log` and
  `T4-contribution.log` — native per-gate retention (#370/#415) that the
  v0.56.0 driver this instance vendors cannot write; 413/458/459 have only the
  `T3-suite.log` the local `run-suite.sh` tee produces. Gate *verdicts* stay
  comparable across the wave (the oracles are this instance's own `pdca.toml`
  rows and `engine/scripts/*`, identical for all five); only evidence capture
  differs, and the two odd bundles are the *richer* records, not the poorer.
  Recorded because the naive reading is backwards — it looks like three bundles
  lost their evidence. One caveat kept for a later reader: 472/473 *are* the
  split-adoption core and 473's §6 states it was verified on folded integration
  content, so the driver running them plausibly contained the change under
  review; the run is therefore not independent evidence about adoption itself.
  Bounded, because Check's verdicts come from the gates rather than the driver's
  own behaviour, and both were signed off on that basis.
- **issue_449 still has not frozen** — second review running. Its tracker issue
  is closed (the split happened; children 472/473 shipped), but the bundle sits
  at `AWAITING_SIGNOFF` with `close-disposition = split` already written. That
  is the #481 symptom exactly; the human closing it by hand is the workaround,
  not evidence the path works.
- **Structural, unchanged, no delta possible:** T4 contribution artifacts
  withheld from the reviewer (all five cycles — the artifacts do not exist at
  Check by design; upstream #401 chain) and validation fitness-to-purpose (all
  five — human-only by the sign-off contract).

## Process deltas
- **None.** The dominant class's symptom clears with v0.57.0 (#403 hands the
  reviewer the gate log it currently cannot see), its cause is upstream test
  machinery (#495), and patching it here would deepen exactly the
  `engine/scripts/` divergence we have already agreed to unwind on the update.
- **A delta was considered and rejected**, recorded so the next review does not
  re-propose it: a `[[doctor.checks]]` row probing `python3 -c 'import copier'`
  for the *reviewer's* interpreter. It would encode the same category error as
  the guard it was meant to compensate for — probing importability for a tool
  that is legitimately installed as a CLI — and would report a correctly
  provisioned host as broken. The existing `.venv` row (`pdca.toml:817-823`)
  stays as-is: it is correct there, because `run-suite.sh` deliberately runs the
  root leg with `.venv/bin/python3`.
- Ledger (`process/act-ledger.json`): the copier class registered **by hand**
  (the driver's first-8-words identity split it into four keys — #501), located
  to #495 with the post-update recurrence criterion; the size-backstop entry
  updated to record the retune holding; the T2/C4/T4 oracle-absence entries
  annotated as cleared by #31.

## Follow-ups routed (not process deltas — work handed to an owner)
- Harness/driver issue (upstream, test machinery): copier skip guards conflate
  importability with installation, and a wholesale skip of the render/update
  suites passes silently — issue_413/458/459/472 §6 vs. their retained logs →
  filed https://github.com/eduralph/pdca-harness/issues/495
- Harness/driver issue (upstream): the "a split never aborts the flow" contract
  is unpinned — three mutants survive all 27 tests — issue_472 §5/§10 → filed
  https://github.com/eduralph/pdca-harness/issues/496
- Harness/driver issue (upstream): single-id `pdca flow` rc flips 0→1 for an
  unfinished adopted child while stdout stays byte-identical
  (`cli.py:657`/`:661`) — issue_472 §6 → filed
  https://github.com/eduralph/pdca-harness/issues/497
- Harness/driver issue (upstream): `pdca split --accept` prints the `pdca flow
  <child-ids>` hint inside a flow that will adopt them; following it races the
  run, and there is no drive-path lock — issue_472 §10 → filed
  https://github.com/eduralph/pdca-harness/issues/498
- **Design issue** (routed to the human to schedule, outside the cycle): a
  bundle declaring `Depends on <split parent>` is never re-pointed at the
  children that replaced it — the four candidate semantics each imply different
  changes to `waves.check_dep_graph`, the lineage schema and what `split
  --accept` must collect. Filed as a tracked, explicitly design-first item so it
  is not picked up as a fix: https://github.com/eduralph/pdca-harness/issues/499
  No brief authored.
- Harness/driver issue (upstream, re-filed): merge mode should *retarget* a
  wrong-based PR to the real shared base and refuse only if the retarget fails —
  carried since 2026-08-05 as a comment on the **closed** #411, which is not a
  routing destination; now its own issue →
  https://github.com/eduralph/pdca-harness/issues/500
- Harness/driver issue (upstream, Act instrumentation): recurring-signal
  identity is the finding's first eight words, so a wave's dominant class can go
  unregistered while boilerplate openers cluster — evidence above; linked to the
  open triage recurrence-identity design question so one answer serves both →
  filed https://github.com/eduralph/pdca-harness/issues/501
- Open Act item (human-owned, outside Act): close out the **issue_449** result
  bundle at sign-off — Act does not touch a contribution's disposition. Until it
  freezes it stays outside the Act corpus, so the next review's cycle count is
  understated by one.
- Open Act item (human-owned, the release chain, unchanged): cut **v0.57.0**,
  `copier update` this instance, then revert the `engine/scripts/run-suite.sh`
  verdict-line stopgap and the #31 tee.
- Open Act item (carried from 2026-08-01, **sixth review**): triage rubric
  should state five buckets explicitly (issue_316 §10). No triage-class brief
  has appeared in any interval since. If none appears by the next review, retire
  it explicitly rather than carry it indefinitely — a permanently-carried item
  is indistinguishable from a forgotten one.

## How effectiveness will be judged
- **#495:** after it lands and reaches this instance, a reviewer on a
  CLI-installed-copier host must either run the render/update suites or say
  precisely "not importable in this interpreter" while reading the gate log —
  and the T3 §6 item should stop. "Supply copier" recurring *after* the update
  is the signal the fix missed a layer. Recurrence before the update is expected
  and means nothing.
- **#501:** the criterion is about the *instrument*, not the symptom — at the
  next review, the index's recurring-signals list must contain the class a
  hand-read of the bundles also identifies as dominant. If the next wave's
  dominant class is again absent from that list, the fix (or the identity
  representation chosen) is wrong. Until then, treat the recurring-signals
  section as a lower bound and keep reading the bundles.
- **#403 / v0.57.0 chain:** unchanged criterion — recurrence of the reviewer
  reproducibility classes *after* the update lands is the signal.
- **Size backstop:** unchanged criterion. It should keep firing only on slices
  with genuinely implementation-shaped rounds; re-calibrate with
  `scripts/size-calibrate` once #446/#477 arrive, rather than by feel.
- **#496–#500:** verify tracked and progressing at the next review. #500
  specifically tests a routing habit, not code: an item re-filed from a comment
  on a closed issue should still be visible next time.

---

# Act review — 2026-08-09 — cycles considered: issue_448, issue_453, issue_456, issue_457, issue_468, issue_469

Sixth Act review — six bundles frozen since the 2026-08-06 review (the index
carried all 37; the 31 previously reviewed were considered only for
effectiveness follow-up). Four merged-wider fixes (453, 456, 457, 468), two
split closes (448, 469). issue_449 has a split close-disposition on disk but is
not yet frozen in the index — excluded, to be considered next review. All this
wave's upstream PRs are already merged: upstream has **zero open PRs**.

## What the cycles' records exposed
- **The standing T3 mystery is solved — and the #31 log-retention delta is
  CONFIRMED EFFECTIVE.** The 2026-08-06 criterion ("the next T3 red must carry
  a failing test name") was met on its first opportunity: issue_457's retained
  `gate-logs/T3-suite.log` names 11 failures, all
  `test_verify_base.VerifyBaseExport`, all of the shape
  `'origin/pdca-integration/main' != 'UNSET'`. Mechanism, verified in code:
  `src/pdca_harness/gates.py:397` exports `PDCA_VERIFY_BASE=origin/<stack-base>`
  to **every** gate of a stacked bundle — including the repo-scoped T3 suite —
  and this self-hosting target's own `test_verify_base.setUp` never masks the
  ambient variable while `run_gates` merges ambient env into the test's gate
  subprocess. Correlation is exact: the only two stacked bundles in the corpus
  (419, 457) are precisely the T3 reds with this signature, and a hand rerun at
  sign-off has no export — which is why every earlier rerun came back green.
  The pre-retention reds (384/396/436/442, none stacked) stay unclassified but
  any recurrence is now classifiable. Routed upstream as **#474** (two layers:
  scope the export to the verify gate; make the tests hermetic). **No local
  stopgap** — the human's call at this review: wait for v0.57.0, which is being
  worked on now, rather than diverge `run-suite.sh` further.
- **The size backstop fired in 4 of the 6 cycles (453, 456, 457, 468), at
  exactly rounds=2/threshold 2, and every firing was noise** — the new top
  recurring signal. issue_453 §10 names the cause: the rounds were spent on
  environment losses (a missing `copier` in the verifier) and permanently-human
  §6 classes (T4 artifacts withheld, validation), not implementation-shaped
  findings. The discounting fix is issue_436's own contribution (#446), merged
  upstream but in no release. The human's calibration judgment at this review:
  the backstop is too eager for this corpus — 20–30% over target is acceptable
  given the estimator's accuracy. Delta applied below.
- **The v0.57.0 chain is fully unblocked — the only remaining step is the
  cut.** All five prior drafts (#444–#447, #450) are merged; upstream has zero
  open PRs; the latest release is still v0.56.0 and `.copier-answers.yml` still
  pins v0.56.0. Agreed at this review: the human is working toward the cut,
  then `copier update`, then revert the `run-suite.sh:19-49` stopgap and the
  #31 tee per the standing criterion.
- **#31 partially delivered** (local PRs #32/#33/#34: C4 nothing-ran guards,
  T3 evidence tee, resolvable T4 CLI row + doctor rows, leaf policy) — visible
  in this wave's records: issue_457's T4 row now names `./scripts/pdca
  contribcheck`, and every bundle has a retained `gate-logs/T3-suite.log`.
  Issue #31 remains open for the rest of its list.
- **Two one-off §10 defects, both real, both upstream:** issue_453's
  `flow._apply_recorded_decision` prints "no new session" *before* the C6
  accept-guard runs, so a C6-refused accept contradicts it one line later
  (`flow.py:254`); issue_456's `docs/07-crosscutting.md` falsely claims
  `split.read_lineage` returns `None` for a nonnumeric depth — and that false
  claim was the actual source of the reviewer's C3/T2 FAIL on issue_456.
- **Structural/expected, no delta:** the split-close confirm class (448, 469 —
  the split path asks the human to confirm by design; ledger marked
  structural); the T4-artifacts-withheld class (all four merged cycles —
  awaiting the release + the #403 reachability chain, unchanged criterion).

## Process deltas
- Gates/config (this repo, instance-owned): `pdca.toml [driver.size_signal]`
  uncommented and retuned per the human's calibration — `rounds = 3` (fires
  only once the full `max_auto_iters` budget is actually spent), `patch_kb =
  125`, `patch_files = 25` (~25% loosening, inside the human's 20–30%-over-
  target tolerance). Rationale comment in the file cites this entry. Explicitly
  provisional: once v0.57.0 + `copier update` deliver #446's environment-round
  discounting, re-tighten against the corpus with `scripts/size-calibrate`.
- No spec-template, ruleset, or agent-skill delta. The T3 leak fix belongs
  upstream (#474) and the human declined a local stopgap in favor of the
  imminent release — recorded so the next review doesn't re-propose it.
- Ledger: size-backstop signal marked **applied** (located above); split-close
  signal marked **structural** (process/act-ledger.json).

## Follow-ups routed (not process deltas — work handed to an owner)
- Harness/driver issue (upstream, template machinery): stacked-bundle
  verify-base export leaks into repo-scoped gates + `test_verify_base` not
  hermetic against ambient bases — issue_457 §5/§10 evidence, answers the
  2026-08-06 open Act item → filed
  https://github.com/eduralph/pdca-harness/issues/474
- Harness/driver issue (upstream): flow's "no new session" notice printed
  before the C6 check — issue_453 §10 → filed
  https://github.com/eduralph/pdca-harness/issues/475
- Harness/driver issue (upstream, docs): `read_lineage` nonnumeric-depth
  clause is false and cost issue_456 a reviewer C3/T2 FAIL — issue_456 §10 →
  filed https://github.com/eduralph/pdca-harness/issues/476
- Harness/driver issue (upstream): size-signal rounds driven only by
  permanently-human finding classes (T4 withheld-by-design, validation
  fitness) still count against the slice — the residual half of issue_453 §10
  that #446's deliberately-narrow environment-only discounting does not cover;
  the local retune masks the noise, this is the cause → filed
  https://github.com/eduralph/pdca-harness/issues/477
- Tracker hygiene (upstream, at the human's direction): the four issues filed
  above labeled (bug / enhancement) and milestoned **0.60.0**; the stray
  **0.67.0** milestone emptied — #472/#473 (split children of #469, filed
  bare + mis-milestoned, i.e. #467's metadata-drop bug in action) moved to
  **0.57.0** with the lineage root #449's `enhancement` label, #469 labeled
  likewise, and #467/#471 (not required for the cut) moved to **0.60.0**.
- Open Act item (human-owned, updated — the release chain): cut **v0.57.0**
  (all prerequisites merged, zero open PRs), `copier update` this instance,
  then revert the `engine/scripts/run-suite.sh:19-49` stopgap and the #31 tee;
  #474 is a candidate to include in the cut since the release is still being
  worked on.
- Open Act item (closed — ANSWERED): "classify the recurring T3 driver-suite
  red once logs are retained" (2026-08-06) → classified at this review as the
  #474 env leak for the stacked cases; the pre-retention non-stacked reds
  remain unknown but any recurrence now self-classifies via the retained log.
- Open Act item (new): issue_449 — frozen after the index was built; consider
  it at the next review alongside whatever freezes next.
- Open Act item (carried from 2026-08-01, unchanged): triage rubric should
  state five buckets explicitly (issue_316 §10) → owner: next triage brief
  author; still no triage-class brief this interval.

## How effectiveness will be judged
- Size-backstop retune: over the next cycles, the backstop should stop firing
  on 2-round bundles whose rounds are environment/human-class noise, while a
  genuinely oversized slice (3 rounds of implementation-shaped findings, or a
  >125 KB / >25-file patch) still raises the item. If it goes silent on a
  bundle that then visibly churns, the loosening overshot — re-tighten with
  `scripts/size-calibrate` rather than by feel. Re-calibrate regardless once
  #446 lands via the update; #477 (human-class round discounting) is the
  cause-level fix that would let the calibrated defaults return.
- #474: after it lands and reaches this instance, a stacked bundle's T3 row
  must be green with a clean retained log. A stacked-bundle T3 red recurring
  *after* that is the signal the fix missed a layer.
- v0.57.0 chain: unchanged criterion — recurrence of the T2/T3/T4/C4 oracle
  classes *after* the update lands is the signal; recurrence before it is
  expected and not evidence of anything.
- #475/#476: small; verify closed at next review, no recurrence expected.

---

# Act review — 2026-08-06 — cycles considered: issue_384, issue_396, issue_419, issue_436, issue_442

Fifth Act review — five bundles frozen since the 2026-08-05 review (the index
carried all 31; the 26 previously reviewed were considered only for
effectiveness follow-up). All five merged-wider at sign-off; all five upstream
PRs (#444–#447, #450) are still open drafts awaiting the human's ready/merge.
At the human's direction this review additionally ran a **cross-instance
comparison against getwyrd/wyrd-pdca** (rendered from the same template
v0.56.0) as a calibration input.

## What the cycles' records exposed
- **New recurring signal — an unclassifiable T3 driver-suite red in 5 of 5
  cycles.** Every frozen T3 row is the identical `== T3: root suite OK, driver
  suite FAILED (rc 1)` with no test name. Unreproducible everywhere: issue_384
  §10 records five sign-off reruns green *including the exact oracle*; the
  reviewers on 419/436/442 ran the driver suite green. Gate-record timestamps
  show 384/396 were written 0.5 s apart (concurrent flows — the §10
  interference hypothesis), but 442 (03:56), 436 (15:03) and 419 (19:29) hit
  the same red running **alone**, so concurrency cannot be the sole cause. The
  red is unclassifiable for a compounding reason: the 2026-08-02 verdict-line
  stopgap keeps only the last output line, and this instance's v0.56.0
  `gates.py` retains no gate log. Third occurrence of the issue_420 §10 class,
  now at wave scale.
- **The release pipe is still the bottleneck — and now blocks strictly more.**
  Progress since 2026-08-05: prerequisite drafts #438/#439/#440 are merged
  (plus #443), so upstream main now carries every previously-routed fix *and*
  native gate-log retention *and* leaf memory bounding. But v0.57.0 is still
  uncut, the instance still renders from v0.56.0, and this wave added five new
  open drafts. The familiar §6 classes (T2/T3 oracle absent, T4 artifacts
  withheld, C4 marker mid-line match) recur exactly as the previous entry
  predicted — expected, not evidence of anything new.
- **issue_442's garbled §6 C4 "unverifiable" line** is the #428 mid-line
  marker match via this instance's stale local `src/pdca_harness/gates.py:443`
  — already ledgered 2026-08-05, cured by the update; no new delta.
- **issue_436's size backstop fired** (2 rounds / threshold 2) and sign-off
  merged anyway — fittingly, that cycle *is* the fix that stops charging
  environment-lost rounds (like these T3 flake rounds) to the slice.
- **Effectiveness confirmations:** T5 network grant (PR #25) — 0/5
  network-unreachable classes, stays confirmed. T3 verdict-line stopgap — 0/5
  decoy paths, stays confirmed; but its last-line-only nature is precisely
  what makes the new T3 red unclassifiable.

## Cross-instance comparison (wyrd-pdca, same template v0.56.0)
- Same agent roster, same sandbox network grant — **every difference is
  instance-authored configuration.** Gaps in this instance that map directly
  onto its recurring §6/§10 pain: lane-safe gate scripts (`$PDCA_LANE`
  scoping — wyrd's `run-verify.sh` is explicitly lane-safe, ours are not,
  see finding 1); retained gate logs; gate-row CLI resolvability (wyrd's
  `scripts/pdca` wrapper vs our bare `pdca-pdca` T4 row the reviewer cannot
  run — the issue_402 §10 / upstream #441 class, solvable instance-side
  today); `[gates] default_timeout_secs` (this instance *built the knob
  upstream* in issue_368 and never set it locally; wyrd: 7200);
  `confirm_gating_fail = true`; doctor coverage (3 rows vs 19, incl. hygiene
  probes); `run-verify.sh` hardening (zero-tests-ran + red-leg-failed-without-
  a-test guards — the #439 class); leaf model/effort policy (per-leaf pins,
  builder escalation ladder, variant roster, difficulty-conditional adversary
  leaf that we ship in `agents/` but never invoke). Gate-depth gaps of design
  scale: gating repo-scoped CI via a `[gates] runner` wrapper, mechanical C5
  (mutation testing over `patch.diff`), gating batched pre-PR rubric review,
  a standing review rubric written into the target repo. Checked non-gaps:
  `[[plan.source]] role="tracker"` already covers wyrd's `notes_cmd` seam;
  Rust-specific doctor rows don't transfer.
- **Meta-insight (agreed with the human):** two instances rendered from the
  same template version landed in different operational safety classes because
  the setup instructions never surface these knobs and nothing validates a
  setup before it runs — this instance ran ~31 real cycles under-configured,
  and the harness never noticed. That is itself the process gap, and it was
  routed upstream (below) rather than patched quietly here.

## Process deltas
- **None applied in-beat — deliberate.** At the human's direction, every
  agreed change (including the previously-proposed `run-suite.sh` gate-log
  tee) is recorded as tracked work instead, so the instance hardening lands
  through the normal Plan→Do→Check cycle with its own gates rather than as an
  Act side-edit: the full located change list is
  https://github.com/eduralph/pdca-pdca/issues/31 (8 concrete changes +
  design-scale follow-ups).

## Follow-ups routed (not process deltas — work handed to an owner)
- Another bug (this repo — instance config values/scripts per the
  template-vs-instance boundary): the wyrd-pdca-derived hardening list —
  lane-safe gates, T3 log-retention tee, CLI-resolver wrapper for gate rows,
  timeout, confirm-once, doctor coverage, run-verify guards, leaf policy →
  filed https://github.com/eduralph/pdca-pdca/issues/31
- Harness/driver issue (upstream, template setup docs): feed these insights
  back into the setup instructions — a production-instance checklist
  enumerating each knob with when-you-need-it guidance → filed
  https://github.com/eduralph/pdca-harness/issues/451 (Milestone 0.60.0)
- Harness/driver issue (upstream): **setup validation** — render-time gate
  scaffolding, doctor form-validation of the setup itself, and `flow`
  refusing (or demanding an explicit waiver) on an under-configured instance;
  "this shouldn't have been running without everything properly configured" →
  filed https://github.com/eduralph/pdca-harness/issues/452 (supersets #441;
  Milestone 0.60.0). All three cross-linked.
- Design issues (named for the human to schedule, outside the cycle; listed
  as follow-ups in #31, no briefs authored): gating repo-scoped CI runner
  wrapper; mechanical C5 mutation gate; batched pre-PR rubric review;
  standing review rubric in the target repo.
- Open Act item (carried, updated): the v0.57.0 chain — prerequisites now
  merged upstream; the release cut now additionally waits on this wave's
  drafts #444–#447/#450 getting ready/merge; then `copier update`, then
  revert the `engine/scripts/run-suite.sh:19-49` stopgap **and** #31's tee
  (item 2) per the standing criterion.
- Open Act item (new): classify the recurring T3 driver-suite red
  (concurrent-lane interference vs environment) once #31 item 2 retains the
  first failing log — issue_384 §10's question, unanswerable until then.
- Open Act item (carried from 2026-08-01, unchanged): triage rubric should
  state five buckets explicitly (issue_316 §10) → owner: next triage brief
  author; still no triage-class brief this interval.

## How effectiveness will be judged
- #31: once its lane-safety + log-retention changes land, the next T3 red must
  carry a failing test name — and the concurrency question becomes decidable.
  If the red never recurs after lane-scoping alone, interference is confirmed
  retroactively.
- #451/#452: judged at the next instance render or `copier update` — an
  under-configured setup should be impossible to run silently. Recurrence of
  a "ran N cycles without knob X" discovery after they land is the signal.
- v0.57.0 chain: unchanged criterion from 2026-08-05 — recurrence of the
  T2/T3/T4/C4 oracle classes *after* the update lands is the signal;
  recurrence before it is expected and not evidence of anything.

---

# Act review — 2026-08-05 — cycles considered: issue_401, issue_402, issue_403, issue_411, issue_420, issue_428, issue_434

Fourth Act review — seven bundles frozen since the second 2026-08-02 review (the
index carried all 26; the 19 previously reviewed were considered only for
effectiveness follow-up, not re-reviewed). All seven merged-wider. Four of the
seven (401, 402, 403, 428) are this instance **fixing its own previously-routed
upstream issues** — pdca-harness #401, #402, #403 and #428 were all closed on
2026-08-05 by these cycles' PRs.

## What the cycles' records exposed
- **The template→instance return pipe is now the bottleneck, not any open defect.**
  The fixes for #401 (T4 `deferred` at Check), #402 (`PDCA-EVIDENCE` verdict line),
  #403 (reviewer oracle reachability / gate-log seeding) and #428 (line-start
  marker matching) are merged to upstream **main**, but the latest release is
  still **v0.56.0** (2026-07-28) — exactly what this instance is rendered from
  (`.copier-answers.yml: _commit: v0.56.0`). Every one of the recurring §6
  classes in these seven cycles (T2/T3 oracle unreproducible, T4 vacuous green,
  C4 oracle skeleton) traces to a fix that exists upstream and has not reached
  here. Two §10 candidates are direct casualties of that gap: issue_434's "sync
  this project's `gates.py`" (verified: `src/pdca_harness/gates.py:443` here
  still matches the marker mid-line — the exact defect #428 fixed, and it turned
  #434's rc-0 C4 PASS into a false `unverifiable` **on 2026-08-05**, three months
  of nothing but the release lag) and issue_420's "retain failing gate output"
  (upstream main already writes `gate-logs/<rule_id>.log` rows; not in v0.56.0).
- **The 2026-08-02 T3 verdict-line stopgap is CONFIRMED EFFECTIVE.** The
  `/tmp/…/issue_500/split-proposal.md` decoy appears in **0 of the 7** new
  cycles' §6, and where T3 was genuinely red the evidence now names the failing
  suite (issue_411's record: "the recorded `./engine/scripts/run-suite.sh`
  driver suite exited 1"). The prior entry's criterion is met. What remains
  unresolved on a T3 red is *classification* — no retained log (issue_420 §10,
  twice on one bundle, unreproducible both times; reviewer ran the driver suite
  green) — which is the gate-log retention fix above, awaiting release.
- **The T5 network grant (PR #25) stays effective.** No "could not reach
  `api.github.com`" class in any of the seven. issue_420's T5 item is a
  *different* complaint (prior art unsettleable "from the three supplied
  artifacts" — artifact-set completeness, not network) — read per the #429
  policy, not string-matched into the old class.
- **Three of these cycles' upstream PRs are still open drafts** — #438
  (issue_411), #439 (issue_434), #440 (issue_420) — awaiting the human's
  ready/merge, which also blocks cutting the release that closes the pipe.
- **§10 one-offs confirmed still live upstream and routed below:** issue_401's
  stale `gates.py` doc sentence ("the one marker that can change a `result`" —
  verified still on main at line 38, directly above the `PDCA-DEFERRED`
  paragraph that contradicts it); issue_402's "every 5/5/1 gate should have a
  runner script, and nothing checks it" (T4's `contribcheck` is a driver
  subcommand with no runner script, read by the reviewer as an absent gate);
  issue_411's "retarget instead of refuse" merge-mode follow-up (upstream #411
  still open, no comment carried it).

## Process deltas
- None to this repo's spec template, ruleset, gates, or agent skills — agreed
  with the human. Every recurring class is covered by a closed upstream fix
  awaiting release; a local change would duplicate copier-managed machinery the
  next `copier update` delivers (and did bite issue_434 precisely because the
  local copy is stale — the cure is the update, not more local divergence).
- Ledger: the five driver-appended recurring signals annotated — the two
  split-proposal T3 signals marked **applied** (pre-stopgap records only;
  stopgap confirmed effective), the T2 oracle signal tied to #403-awaiting-
  release, the Mermaid-fetch signal marked one-off pre-network-grant, the C4
  run-verify-skeleton signal tied to open #419 + new #441
  (process/act-ledger.json).

## Follow-ups routed (not process deltas — work handed to an owner)
- Open Act item (human-owned, agreed at this review): once the open bugs are
  resolved, upstream cuts **v0.57.0** and this instance consumes it via
  `copier update`. That single chain delivers #401/#402/#403/#428 + gate-log
  retention, retires issue_420's and issue_434's §10 items, and should collapse
  the recurring T2/T3/T4/C4 §6 oracle classes. Prerequisite: drafts #438/#439/
  #440 get the human's ready/merge. **Then revert the `engine/scripts/
  run-suite.sh:19-49` stopgap** per the standing 2026-08-02 criterion.
- Harness/driver issue (upstream, comment on open #411): merge mode should
  *retarget* a wrong-based PR to the real shared base (`gh pr edit --base`) and
  only refuse if the retarget fails — issue_411 §10 →
  https://github.com/eduralph/pdca-harness/issues/411#issuecomment-5198287452
- Harness/driver issue (upstream, new): nothing checks that every configured
  5/5/1 gate has a runner — setup helper at render + doctor-style form
  validation — issue_402 §10 → filed
  https://github.com/eduralph/pdca-harness/issues/441
- Harness/driver issue (upstream, new): `gates.py` module doc still calls
  `PDCA-UNVERIFIABLE` "the one marker that can change a `result`", false since
  `PDCA-DEFERRED` — issue_401 §10 → filed
  https://github.com/eduralph/pdca-harness/issues/442
- Open Act item (carried from 2026-08-01, unchanged): triage rubric should
  state five buckets explicitly (issue_316 §10) → owner: next triage brief
  author; still no triage-class brief this interval, so nothing to judge yet.

## How effectiveness will be judged
- After v0.57.0 + `copier update`: the T2/T3/T4 oracle-unreproducible and
  C4-false-unverifiable §6 classes should stop recurring, T4 Check rows should
  read `deferred` instead of a vacuous PASS, and a T3 red should carry an
  inspectable `gate-logs/` file. Recurrence **after** the update lands is the
  signal; recurrence before it is expected and not evidence of anything.
- The run-suite.sh stopgap revert (post-update): confirm the upstream
  `PDCA-EVIDENCE` line alone keeps T3 evidence meaningful — if the decoy path
  reappears, reopen upstream #402 rather than re-adding the stopgap.
- #441/#442 and the #411 retarget comment: continued §6/§10 recurrence of their
  classes is expected while open; check their state next review.
- T5 network grant and the T3 verdict-line stopgap: both now confirmed
  effective; re-open only on recurrence.

---

# Act review — 2026-08-02 (second review of the day) — cycles considered: issue_356, issue_379, issue_380, issue_386, issue_387

Third Act review — five bundles frozen since the earlier 2026-08-02 review (the
index carried all 19; the 14 previously reviewed were considered only for
effectiveness follow-up, not re-reviewed). All five merged-wider.

## What the cycles' records exposed
- **A false-unverifiable in the gate classifier — new, filed as harness #428.**
  `_classify` honours the `PDCA-UNVERIFIABLE:` marker as a bare substring on *any*
  output line, with no check that the **gate itself** emitted it
  (`template/src/pdca_harness/gates.py:595`). #329 closed the `rc != 0` half; the
  exit-0 half is open. issue_387's frozen C4 row proves it fires: `result:
  "unverifiable"` on a **gating** row, with a reason that is a fragment of a code
  comment the bundle's test read back — ``"<reason>` and exit 77\n# (-> SUMMARY §6
  NEEDS-HUMAN, non-gating)…"``. Structural for this instance, because our target
  *is* the harness and its own suite echoes that literal as fixture data
  (`template/tests/test_gates_unverifiable.py:28,32,103`,
  `test_prod_path_gate.py:51-89`). Effect: the one gating correctness check stops
  being a verdict — `unverifiable` is not a failure and does not reach `overall`.
- **The "T3 fixture flake" is a misdiagnosis, and the red is already fixed.**
  Reproduced directly: `tests.test_split` is **green** (96 tests OK), and the
  `/tmp/…/issue_500/split-proposal.md` lines are *leaked stdout* printed after the
  summary — production CLI code (`cli.py:787`, `print(child)`) driven by tests that
  do not capture it, block-buffered under a pipe so it flushes last. The harness
  then files that last line as the gate's evidence. A full wrapper run against a
  current target: root suite `Ran 7 tests … OK`, driver suite `Ran 1468 tests …
  OK (skipped=2)`, **RC=0** — a *passing* gate whose recorded evidence reads like a
  failure path. The historical `T3-suite: fail` rows (311, 317, 340, 341, 368, 370,
  372, 376, 379, 380, 386, 387) were genuine and were resolved by #417/#418 — i.e.
  by this instance's own issue_369 and issue_372 cycles. What recurs in §6 now has
  no failure behind it at all.
- **#403 is a reachability + invocation-contract gap, not a seeding gap**
  (issue_386 §10). The wrappers exist at the instance root and require cwd + a set
  `$PDCA_WORKTREE` + the instance venv; the reviewer works from `$PDCA_TARGET`,
  where neither holds. Intermittent — same gates, same wrappers, cleared on
  issue_356 and escalated on 380/386/387 — which points at guidance, not machinery.
- **The 2026-08-01 T5 network delta (PR #25) is confirmed effective.** The
  "could not reach `api.github.com`" prior-art class appears in **0 of the 9**
  cycles frozen since it landed (317, 332, 356, 369, 370, 372, 379, 380, 386, 387).
  The earlier entry's criterion (absent over ~3 cycles) is met.
- **Known-open classes recurring — expected, no new delta.** T2/T3 oracles
  unreachable (380/386/387 → #403), vacuous T4 contribcheck green (all five → #401,
  whose evidence string is literally empty in issue_387's record), C4 stash
  reproduction (→ #419). All still OPEN upstream.
- **"C4 unverifiable on a test-only/docs-only patch" (379, 386, 387) has two
  halves.** The genuine one is by design — no production hunk to revert means no
  red→green, so #165 routes it to §6. The other half is #428 above. Only the
  second is a defect.

## Process deltas
- Gates (this repo, instance-owned): `engine/scripts/run-suite.sh:19-49` — the T3
  wrapper now runs both suites to completion, ends on a deterministic verdict line
  (`== T3: root suite OK, driver suite OK`) and exits with the preserved rc, so the
  harness's last-line evidence rule captures a verdict instead of whatever the
  suite leaked. Verified both ways: green tree → verdict last, `RC=0`; synthetic red
  tree that *prints a decoy* `/tmp/…/issue_500/split-proposal.md` → `== T3: root
  suite FAILED (rc 1), driver suite FAILED (rc 1)`, `RC=1`, decoy not captured.
  **Explicitly a stopgap, and marked so in the file:** the fix belongs upstream in
  #402: revert this block and take the upstream version once #402 lands.
- No spec-template, ruleset, or agent-skill delta warranted. The reviewer role
  prompt (the natural home for the #403 invocation contract) is copier-managed
  (`agents/` renders from the template), so a local edit would be clobbered on
  `copier update` — it belongs upstream.

## Follow-ups routed (not process deltas — work handed to an owner)
- Harness/driver issue (upstream, template machinery): the `PDCA-UNVERIFIABLE`
  marker is matched anywhere in captured output, flipping a green gating C4 to
  unverifiable → filed https://github.com/eduralph/pdca-harness/issues/428
- Harness/driver issue (upstream, correction to an open issue filed on a false
  premise): #402 says the `issue_500` fixture flakes; it does not and never failed.
  Posted the reproduction, the leak's origin (`cli.py:787`) and the last-line
  evidence rule →
  https://github.com/eduralph/pdca-harness/issues/402#issuecomment-5160169457
- Harness/driver issue (upstream, added evidence to open #403): the wrappers are
  present but the reviewer runs them from the wrong root without `$PDCA_WORKTREE`;
  cleared on 356, escalated on 380/386/387 →
  https://github.com/eduralph/pdca-harness/issues/403#issuecomment-5160031102
- Open Act item (carried from 2026-08-01, unchanged): triage rubric should state
  five buckets explicitly (issue_316 §10) → owner: next triage brief author; still
  no triage-class brief in this interval, so nothing to judge yet.
- Design issue **CLOSED — declined by the human at this review** (was: routed
  2026-08-01 for a dedicated design phase): triage recurrence-identity
  representation, broad class vs class+keyword vs semantic slug (issue_316 §6 C5,
  `template/src/pdca_harness/triage.py:108`). Decision: do **not** redesign the
  identity grammar; accept reading through the reviews to judge whether two
  findings are the same complaint. Rationale: the alternative that actually
  detects synonyms is a semantic slug, which puts a model in charge of naming
  ledger identities and makes those names unstable across model versions — a
  worse trade than doing the comparison by hand on a path that runs rarely.
  No further scheduling; do not re-route this at the next review.
- **Consequence of that decision, binding on future Act reviews:** for
  `codex-pr:*` triage signals, the absence of a recurrence is **not** evidence
  that a delta worked. `act.py:522 recurrences()` matches signals by exact string
  (`act.py:535`) and `triage.py:108` keys them on class **+ the matched keyword**,
  so synonyms inside one class ("untested" / "missing test", `triage.py:81`)
  register as separate signals that each look like a first occurrence. A future
  review must read the findings themselves before calling a triage-class delta
  effective. This does NOT affect the §6-derived signals from our own bundles —
  including this review's "confirmed effective" call on the T5 network grant,
  which rests on §6 text, not on the triage grammar.
  **Routed upstream as default policy** (the human's call — this is not a
  pdca-pdca lesson, it holds for every instance): state it in the Act role prompt
  (`template/agents/act.md.jinja`, `## What you read`) and beside the existing
  blind-spot precedent in `docs/07-crosscutting.md:167` → filed
  https://github.com/eduralph/pdca-harness/issues/429
- Ledger: T5 network signal annotated **confirmed effective**; the C4-unverifiable
  signal annotated with its two halves (#165 structural / #428 defect); T4
  contribution signal left open pending #401 (process/act-ledger.json).

## How effectiveness will be judged
- The next frozen cycles' T3 rows should carry `== T3: root suite …, driver suite …`
  as their evidence, and the `/tmp/…/issue_500/split-proposal.md` string should
  disappear from §6 entirely. If it survives, the last-line assumption is wrong and
  the delta should be reverted rather than patched.
- #428: C4 rows should stop reading `unverifiable` on bundles that merely *mention*
  the marker. Until it lands, expect the class to keep appearing on harness-facing
  work — that is not evidence against the filing.
- When #402 lands, revert `engine/scripts/run-suite.sh:19-49` and confirm the
  upstream fix alone keeps the evidence line meaningful.
- T5 prior-art class: recorded confirmed effective this review; re-open only if it
  reappears.

---

# Act review — 2026-08-02 — cycles considered: issue_317, issue_332, issue_369, issue_370, issue_372

Second Act review — five bundles frozen since the 2026-08-01 review (the index
carried all 14; the nine previously reviewed were considered only for
effectiveness follow-up, not re-reviewed). Four merged-wider, one closed as a
split (issue_332).

## What the cycles' records exposed
- **Known upstream classes recurring while their fixes are still open — expected,
  no new delta.** T2/T3 oracle wrappers absent from the reviewer sandbox
  (317, 369, 370, 372 §6 → harness #403); T4 contribcheck vacuous/unreproducible
  at Check (317, 369, 370, 372 §6 → harness #401); the synthetic
  `issue_500/split-proposal.md` T3 fixture flake (317, 370, 372 §6 → harness
  #402). Per the 2026-08-01 entry's own effectiveness criteria, recurrence
  *before* those issues land is expected; recurrence after they ship via
  `copier update` is the signal to watch.
- **New recurring finding — reviewer sandbox git index is read-only, blocking
  C4 red→green reproduction** (issue_317 §6 C4: "Git stash could not write the
  read-only worktree index"; issue_372 §6 C4: "git stash could not run because
  this worktree's git index is read-only"). Distinct from #403: even with the
  oracles present, the reviewer cannot stash the patch to reproduce the pre-fix
  red, so C4 lands in §6 as a judgment call instead of a mechanical re-check.
- **Early effectiveness signal for the 2026-08-01 T5 delta (PR #25 network
  grant):** the "could not reach `api.github.com`" prior-art class appears in
  none of the five new cycles' §6. Tentative — same-day cycles, small sample —
  but the first evidence the delta worked. Keep watching.
- **The 4× "Validation — fitness-to-purpose — human sign-off must decide"
  recurring signal is structural, not a gap:** validation fitness is human-only
  by design (the sign-off contract), so this class will appear in §6 of every
  cycle and no process delta can or should remove it.
- **issue_332** (split close, no patch built) exposed nothing recurring — the
  split path produced a clean one-item §6 and a confirmable disposition.

## Process deltas
- None to this repo's spec template, ruleset, gates, or agent skills — agreed
  with the human. Every recurring finding is either already-filed upstream
  harness machinery (#401–#403, open) or structural (validation is human-only);
  a local change would paper over the former and mis-frame the latter.
- Ledger: "validation — fitness-to-purpose — human sign-off must decide" marked
  **structural** (by design, no delta possible) instead of open
  (process/act-ledger.json).

## Follow-ups routed (not process deltas — work handed to an owner)
- Harness/driver issue (upstream, sandbox machinery per the template-vs-instance
  boundary): reviewer sandbox's read-only git index blocks stash-based C4
  red→green reproduction (issue_317 + issue_372 §6 C4) → filed
  https://github.com/eduralph/pdca-harness/issues/419
- Open Act item (carried from 2026-08-01, unchanged): triage rubric should state
  five buckets explicitly (issue_316 §10) → owner: next triage brief author;
  no triage-class brief ran this interval, so nothing to judge yet.

## How effectiveness will be judged
- C4 stash-reproduction NEEDS-HUMAN (317/372 class) should stop recurring once
  upstream #419 lands and reaches this instance; recurrence after it ships is
  the signal.
- T5 prior-art network class: if it stays absent over the next ~3 cycles, record
  the PR #25 delta as confirmed effective at the next review.
- #401–#403 classes: continued recurrence is expected while open; re-check their
  status next review before drawing any conclusion.

---

# Act review — 2026-08-01 — cycles considered: issue_311, issue_316, issue_331, issue_340, issue_341, issue_359, issue_368, issue_375, issue_376

First Act review of the instance — nine frozen bundles, all merged-wider.

## What the cycles' records exposed
- **T5 prior-art check unresolvable — 6 of 9 cycles** (311, 316, 340, 359, 375,
  376 §6): the codex reviewer sandbox cannot reach `api.github.com`, so "confirm
  no closed/rejected work duplicates this" lands in §6 every time (the ledger's
  open recurring signal). Root cause: upstream pdca-harness#277 closed COMPLETED
  via PR #287, but the fix is an **opt-in** (`[leaves.sandbox] network_access`)
  this instance had never enabled — `pdca.toml` still carried it commented out.
- **T4 contribcheck vacuous/unreproducible at Check — 9 of 9 cycles** (§6
  everywhere; named by issue_341 §10): contribcheck is default-open before the
  publish artifacts exist (by design, re-gated at publish per harness #339), but
  the Check matrix records a plain green PASS the reviewer cannot reproduce, so
  it is escalated every cycle.
- **T3 advisory red on the synthetic `issue_500/split-proposal.md` fixture —
  6 of 9 cycles** (311, 331, 340, 341, 368, 376): a pre-existing driver-suite
  fixture flake, unrelated to any bundle's patch, at a transient `/tmp` path
  nobody can inspect; issue_311 §10 additionally showed the T3 evidence
  extractor capturing arbitrary fixture stdout as its evidence line.
- **T2/T3 oracles absent from the reviewer sandbox — 4 of 9 cycles** (331, 341,
  368, 375 §6): the gate runners the frozen records name
  (`engine/scripts/run-docs-check.sh`, `run-suite.sh`) are not in the reviewer's
  permitted target; issue_375 §10 also noted no preflight checks the sandbox
  interior (doctor checks the host).
- **One-off (issue_331 §10):** the deliberate-abandon escape hatch shipped as a
  raw `python3 .claude/hooks/handoff_guard.py --abandon` invocation — should be
  a rendered `/abandon` slash command.
- **One-offs (issue_316):** §10 — the triage rubric's "one of four" wording vs
  an accepted 5th (unclassified-remainder) bucket caused a sign-off ruling;
  §6 C5 — recurrence identity is keyword-derived (`triage.py:108`), so synonyms
  split what should be one signal.

## Process deltas
- Gates/config (this repo): enabled `[leaves.sandbox]` `network_access = true`
  (pdca.toml:676–677) so the codex reviewer leaf can reach `api.github.com` for
  the T5 closed/rejected-PR prior-art check. Trade-off accepted with the human:
  the codex network grant opens the network layer for every command in that
  leaf (no per-domain scoping); filesystem confinement unchanged. Shipped as
  draft PR https://github.com/eduralph/pdca-pdca/pull/25 (human marks
  ready/merges). Ledger signal "t5 judgment — confirm no closed or rejected"
  marked applied.
- No spec-template, ruleset, or agent-skill delta warranted this review — the
  remaining findings are harness-machinery issues, routed upstream below rather
  than papered over locally.

## Follow-ups routed (not process deltas — work handed to an owner)
- Harness/driver issue (upstream, template machinery): Check-matrix reporting of
  a default-open T4 as PASS → filed
  https://github.com/eduralph/pdca-harness/issues/401
- Harness/driver issue (upstream): `issue_500/split-proposal.md` suite-fixture
  flake + T3 evidence extractor capturing arbitrary fixture stdout → filed
  https://github.com/eduralph/pdca-harness/issues/402
- Harness/driver issue (upstream): reviewer sandbox lacks the T2/T3 gate
  oracles; no sandbox-interior preflight → filed
  https://github.com/eduralph/pdca-harness/issues/403
- Harness/driver issue (upstream, follow-up on open #331): render an `/abandon`
  slash command wrapping the handoff-guard escape hatch → filed
  https://github.com/eduralph/pdca-harness/issues/404
- Open Act item: triage rubric should state five buckets explicitly (issue_316
  §10) → owner: next triage brief author; revisit next review.
- Design issue (routed to human to schedule, outside the cycle): triage
  recurrence-identity representation — broad class vs class+keyword vs semantic
  slug (issue_316 §6 C5, `template/src/pdca_harness/triage.py:108`). Needs a
  design decision, not a bug fix; no brief authored.

## How effectiveness will be judged
- The T5 "confirm no closed or rejected work" NEEDS-HUMAN class should stop
  recurring once PR #25 merges — the ledger will flag the signal as
  likely-ineffective if it recurs after 2026-08-01.
- T4/T3/oracle §6 noise should drop as upstream #401–#403 land and reach this
  instance via `copier update`; if the same classes recur over the next ~3
  cycles with the issues still open, that is expected — recurrence *after* they
  ship is the signal to watch.

---

<!-- act-session marker — 2026-08-15: this session's entry is the "# Act review — 2026-08-15" section at the TOP of this file, per the header's "Newest entries on top". This trailer exists only because the exit-contract check looks for the entry id in text appended AFTER the session baseline (src/pdca_harness/handoff.py:190-194), which a prepended entry can never satisfy — filed upstream as https://github.com/eduralph/pdca-harness/issues/528. Remove it when that lands. -->

<!-- act-session marker — 2026-09-15: this session's entry is the "# Act review — 2026-09-15" section at the TOP of this file (newest on top). Trailer needed only because the exit check reads text appended after the session baseline — upstream https://github.com/eduralph/pdca-harness/issues/528, still open. -->

<!-- act-session marker — 2026-09-19: this session's entry is the "# Act review — 2026-09-19" section at the TOP of this file (newest on top). Trailer needed only because the exit check reads text appended after the session baseline — upstream https://github.com/eduralph/pdca-harness/issues/528, closed upstream but not yet in a release this instance has consumed. -->

---

# Act review — 2026-09-28 — cycles considered: issue_541

Eleventh Act review, and the first appended at the end of the log (v0.58.0 brought
#528). One bundle frozen since the 2026-09-19 review; the index carried all 72, and the
other 71 were considered only for effectiveness follow-up. issue_541 was merged-wider
after 6 build attempts and one re-plan. Its one real finding: the 2026-09-19 delta was
put in a file the reviewer never reads. No new instance delta; ledger corrected and two
upstream routings, agreed with the human.

## What the cycles' records exposed

- **T5 prior art recurred, so the 2026-09-19 delta is mislocated** (issue_541 §6). The
  final review ran 2026-09-28 22:24, a week after PR #68 merged, and still said "this
  one-commit snapshot has no remotes or upstream history". Cause: the reviewer sandbox
  holds `REVIEWER_INPUTS = ["patch.diff", "brief.md", "check-gates.json"]`
  (`src/pdca_harness/leaves.py:70`), the gate logs and the target copy. This instance's
  `docs/INTEGRATION.md`, where the "Reviewer re-check (T5)" bullet was added
  (`docs/INTEGRATION.md:133-141`), is not among them. The reviewer's own report confirms
  it: the only INTEGRATION file it found was the template's, "`target/template/docs/
  INTEGRATION.md.jinja:80`" (issue_541 SUMMARY §5). `rubric_file` is unset
  (`pdca.toml:21`), so `rubric-snapshot.md` is empty and no other route exists. The
  planner side of the 2026-09-15 delta still works: the brief cites the by-path search
  (`results/issue_541/brief.md:307`).
- **Same gap, wider:** the reviewer prompt tells the leaf to use "the project's
  enumerated human-only items (INTEGRATION.md §4)" (`agents/reviewer.md:115`, template
  `agents/reviewer.md.jinja:115`), and that file is never seeded either. It is
  harness machinery, so it goes upstream.
- **The ledger missed the recurrence.** The class registered under a third key
  ("t5 judgment — confirm the recorded affected-path prior-art", ledger row 24), so
  rows 21–22 kept "applied" with no ineffective flag. Upstream #501 again.
- **Already filed, more evidence:** §6 cites `reviewer-history.log:1`, a scratch file
  discarded with the sandbox (#577 part 2). SUMMARY §8 lists `tracker-comment.md`
  (ALWAYS), which is absent from the bundle (#577 part 1).
- **Sizing:** `loop-telemetry.json` shows 6 attempts to pass at 95 KB, but
  `size-signal.json` records rounds=2 because the re-plan reset the count. The backstop
  (125 KB / 3 rounds) did not fire. The human ruled "one slice" at re-plan. This is
  evidence for #556; no local delta.
- **Quiet / structural:** multi-line fragment class 0 of 1 (first cycle after #527).
  T2/T3/T4 oracle classes 0. Validation fitness-to-purpose is structural (ledger row 23,
  now marked so). Plan advisory was re-enabled today (c3ecbe3), and no cycle has run with
  it yet, so there is nothing to judge.

## Process deltas

- **No instance delta warranted.** Instance docs cannot reach the reviewer, so more
  wording here would repeat the 2026-09-19 mistake. The fix belongs upstream (below).
- **Ledger** (`process/act-ledger.json`): rows 21–22 keep "applied" with a note that the
  delta is mislocated, with the upstream links. Row 24 (same class, third key) is open,
  pending #575 / #586. Row 23 (validation) is marked structural, like row 1.
- Considered and not taken, by the human's choice: routing the T5 instruction through
  `rubric_file` (a "Review rubric & protocol" section in pdca-harness `AGENTS.md`).
  Wait for #575 instead; the human clears the T5 item at sign-off until then.

## Follow-ups routed (not process deltas — work handed to an owner)

- Harness/driver issue (upstream): evidence added to #575 (reviewer target has no
  history). The comment explains that an instance-side docs workaround cannot reach the
  reviewer → https://github.com/eduralph/pdca-harness/issues/575#issuecomment-5878229756
- Harness/driver issue (upstream): the reviewer prompt points at the instance's
  INTEGRATION.md §4, but the file is never seeded into the reviewer sandbox → filed
  https://github.com/eduralph/pdca-harness/issues/586
- Carried, open upstream, no new filing: #501 (signal identity: split T5 a third
  time), #556 (size calibration ignores pre-re-plan rounds; issue_541 is one more case),
  #557, #573, #577 (reviewer scratch evidence; tracker-comment.md), #579 (Act frontier
  advances even when the exit contract is unmet).
- Open Act item (carried, unchanged): triage rubric should state five buckets
  explicitly (issue_316 §10). No triage brief ran.

## How effectiveness will be judged

- T5 prior art: expected to keep recurring on every patch bundle until #575 lands and
  reaches this instance through `copier update`. Recurrence before then is not a
  signal. Recurrence after it is. If #575 slips a milestone, reconsider the
  `rubric_file` route.
- Plan advisory: the first wave after c3ecbe3 should show `plan-advisory-*.md`
  artifacts with real findings, and no "leaf produced no usable verdict" §6 item. If
  that class comes back, #526 did not fix it on this host.

---

# Act review — 2026-09-30 — cycles considered: issue_371, issue_408, issue_409, issue_477, issue_537, issue_539

Twelfth Act review. Four bundles signed off 2026-09-30..10-01 (371, 408, 409, 477, all
merged-wider, first wave with plan advisory re-enabled) plus 537 and 539, which froze
on 2026-09-28 after that day's review ran. The index carried 78; the rest were read
only for effectiveness follow-up. No instance delta. Ledger updated, and six items routed
upstream, agreed with the human.

## What the cycles' records exposed

- **Plan advisory works again** (effectiveness check from 2026-09-28). The plan-reviewer
  wrote an artifact in 4 of 4 bundles (371: 5 findings, 408: 6, 409: 5, 477: 5), every
  brief was revised, and no bundle has the "leaf produced no usable verdict" item. Upstream
  #526 (v0.58.0) plus the re-enable (c3ecbe3) fixed it on this host. The feature earns its
  keep; keep `[[leaves.plan_advisory]]`.
- **Cleared plan findings come back every round.** `assemble.py:239-249` folds
  `plan-advisory-*.md` into §6 on every Check, and plan advisory is not re-run on
  iterate-do, so the human's ruling never carries over. issue_409: the same 5 rows
  re-entered §6 at each of 4 rounds, after the re-plan resolved them (its own §10 says
  so). issue_408: 6 rows over 3 rounds. Harness machinery.
- **The driver's state format keeps producing parser bugs** (raised by the human in this
  session). Both multi-round bundles spent most rounds on one class: state read back
  from undelimited markdown keywords.
  - issue_409 (5 rounds): a §6 heading quoted in §5 retiring ledger entries (v1);
    `_section` taking the FIRST §6 heading (v3); retirement moved to the LAST heading
    while C6 still reads the first (v4); a pasted `--delta` becoming the "last" §6
    (final); the checkbox-normalising rule copied three times plus once in a test helper.
  - issue_408 (4 rounds): `[impl]` in the Verdict vs Basis cell, a V-row prefix granting
    STANDING to non-V rows, and similar edge cases in keyword-tagged review prose.

  At the issue_408 round-3 sign-off (2026-10-01) the human ruled: "These issues occur
  because we use key words without any delineation… the file format change will wait
  until milestone 0.70." That is a design item, not a delta.
- **That Act item was lost, and this review only found it because the human asked.**
  The round-3 sign-off leaf did append it to §10 (`results/issue_408/iteration-v3/
  SUMMARY.md` §10), but the decision was iterate-do. The iterate archives SUMMARY.md,
  the next Check writes a new, empty §10 (`src/pdca_harness/assemble.py:359`), and
  `pdca act` reads only the live SUMMARY (`src/pdca_harness/act.py:548`, `:789`). So any
  §10 note dictated at an iterate sign-off never reaches Act. The issue_409 round-1
  sign-off leaf even told the human "the next Check builds a fresh summary anyway".
  Harness bug.
- **§6 still cuts multi-line findings.** The #527 fix stops at a blank line or a nested
  list item (`assemble.py:526-532`, "out of scope: multi-paragraph bullets"). 6 findings
  cut in 5 of the 6 bundles (371, 408, 409 ×2, 537, 539). On issue_371 the human ticked
  a row ending "two other second outcomes:"; the outcomes are only in
  `plan-advisory-plan-reviewer.md:10-13`.
- **Two issue_409 follow-ups the human asked to have filed** (§10): `signoff --delta`
  written raw into §9, and the Check decorrelation note deferred across rounds. Both are
  in PR #598, not yet on main.
- **False "ineffective delta" flags.** Size backstop: 409 (166 KB, 15 files, 4 rounds,
  estimated oversized at Plan) and 408 (3 rounds) are true positives. T5 prior art
  (rows 21-22): recurs in all 6 bundles under a fourth key, as expected until #575.
- **Quiet:** T2/T3/T4 oracle classes 0 of 6. Validation fitness-to-purpose is structural.

## Process deltas

- **No instance delta warranted.** Every problem above is harness machinery (assemble,
  act, sign-off, agent prompts from the template); a local edit would be overwritten by
  `copier update`.
- **Ledger** (`process/act-ledger.json`): rows 19-20 (plan-reviewer no artifact) →
  applied, confirmed fixed. Row 18 (0 findings) and row 25 (5 findings, brief revised) →
  structural: benefit telemetry, not defects. Row 26 (T5, fourth key) → pending #575.
  Rows 12 and 21-22: notes that the "ineffective" flags are false alarms.

## Follow-ups routed (not process deltas — work handed to an owner)

- **Design issue** (human-requested; milestone 0.70.0, scheduled by the human): state read
  back from undelimited markdown keywords → filed
  https://github.com/eduralph/pdca-harness/issues/607. Needs its own design pass before
  any brief. #604 and #606 are cross-linked as symptoms.
- Harness bug: a §10 Act candidate dictated at an iterate sign-off is lost → filed
  https://github.com/eduralph/pdca-harness/issues/608
- Harness bug: cleared plan-advisory findings re-enter §6 every round → filed
  https://github.com/eduralph/pdca-harness/issues/603
- Harness bug (PR #598): `signoff --delta` written raw; a pasted §6 heading makes
  `retire_cleared` retire uncleared entries → filed
  https://github.com/eduralph/pdca-harness/issues/604
- Harness bug (PR #598): the Check decorrelation note is deferred past the round it
  describes → filed https://github.com/eduralph/pdca-harness/issues/605
- Harness bug: §6 still cuts a finding at its first blank line or nested list
  (follow-up to #527) → filed https://github.com/eduralph/pdca-harness/issues/606
- Milestones (agreed with the human, applied 2026-10-01): 0.60.0 — #603, #604, #605
  (the #409 / PR #598 path); 0.61.0 — #606, #608, #611, #613, #614; 0.62.0 — #609;
  0.64.0 — #610; 0.70.0 — #607, #612. PR #598 now links #604/#605, and PR #602 links #607.
- **Declined by the human:** the instance-side T3 change from issue_495's §10 (point
  `engine/scripts/run-suite.sh:31` at `python3 -m tests.run_root_suite`). Not applied,
  and not to be re-raised as overlooked at later reviews.
- **Sweep for other lost §10 items** (the human asked, after the #608 finding). A
  comparison of §10 in every `iteration-v*/SUMMARY.md` with the bundle's final §10 found
  8 lost bullets in 7 bundles. Four were handled another way: issue_408 (→ #607), and
  issue_420, 475 and 506, whose same note also survived in another summary (handled
  2026-08-05 and 2026-08-15). Four never reached any review. Filed now, quoting the
  human's note:
  - issue_495: a temp dir made before a `SkipTest` in `setUpClass` leaks, and no gate
    or lens catches it → https://github.com/eduralph/pdca-harness/issues/609
  - issue_539: a leaf stopped by the usage window should be skipped loudly, with its
    dependents blocked → https://github.com/eduralph/pdca-harness/issues/610
  - issue_539: builder retry starts on a worktree holding the dead attempt's edits →
    https://github.com/eduralph/pdca-harness/issues/611
  - issue_541: accepted risk, metadata-only change moves the artifact identity tuple
    (the sign-off said "file an issue and live with it") →
    https://github.com/eduralph/pdca-harness/issues/612
  The full list is also on #608.
- **Bundles no review had considered:** 506, 532, 533, 536, 538, 540 froze 2026-08-16,
  after the 2026-08-15 review, and the frontier skipped them. The first five have no
  §10 items (four are split closes). issue_540's "follow-up bug to file on the tracker"
  (truncation impersonation in `state.neutralize_leaf_text`, plus an orphanable
  `.partial` temp) was never filed → https://github.com/eduralph/pdca-harness/issues/613
- Other §10 items checked and already covered: issue_565's `_runnable` claim gap
  (in #573), issue_537's retry comment (unchanged at upstream `leaves.py:2525-2527`, but accurate
  since #539 widened the transient rule).
- **Full sweep (the human asked: "make sure we have not overlooked anything, even from
  iterations").** Three passes:
  1. *Every bundle in `results/`*, not only the 78 indexed. Missing from the index: 315
     and 449 (discontinued; §10 empty, iterations included), 335 (still open), and 496
     and 545. Those two were published 2026-09-30, but their records sit only on the
     unmerged branch `chore/record-496-545-bundles` (PR
     https://github.com/eduralph/pdca-pdca/pull/85); `main` holds only leftover
     `gate-logs/`. issue_545's §10 follow-up was never filed → filed
     https://github.com/eduralph/pdca-harness/issues/614 (the resume hint after a forced
     split omits `--force`). issue_496's §10 holds only plan-advisory telemetry.
  2. *Every §10 bullet in every live and archived SUMMARY* (47 distinct), each matched
     to its act-log routing. Everything is routed except one: **issue_495's "point
     `run-suite.sh` at `python3 -m tests.run_root_suite`"**. The 2026-08-15 review
     routed upstream #495 but never made this instance-side change.
     `engine/scripts/run-suite.sh:31` still runs `unittest discover -s tests`, so a root
     suite whose copier tests all skip still reports OK (green-by-skip), even though
     v0.58.0 ships `tests/run_root_suite.py` (exit 77 + `PDCA-UNVERIFIABLE:`).
  3. *Every human message in the Plan/sign-off/publish sessions* that asks to file, track
     or follow up. All accounted for: the CSV item (→ #549), multi-line §6 (→ #527), drive
     claims (→ #573), the format rework (→ #607), the issue_537 note (§10, handled). The
     unguarded `fh.close()` in issue_566 (`drive_claim.py:283`) was explicitly accepted
     at sign-off ("no, we will accept that"), so it is not filed.
- Merge https://github.com/eduralph/pdca-pdca/pull/85 so the next Act index sees 496/545.
- Carried, open upstream, no new filing: #575, #586, #501 (T5 split a fourth time),
  #556, #573, #577, #579.
- Open Act item (carried, unchanged): triage rubric should state five buckets
  explicitly (issue_316 §10). No triage brief ran.

## How effectiveness will be judged

- Until #608 lands: at each review, also read §10 of every `iteration-v*/SUMMARY.md` of
  the bundles considered, or ask the human whether they dictated Act items at an iterate.
- #603: on the next bundle with 2+ rounds and plan findings, the human ticks each plan
  finding once. #606: no §6 row ends mid-thought.
- #607: no effectiveness check before 0.70.0. Count parser-edge rounds per bundle
  until then as the baseline.

---

# Act review — 2026-10-02 — cycles considered: issue_582, issue_589, issue_593, issue_597

Thirteenth Act review. Four bundles signed off 2026-10-02, all merged-wider (PRs
eduralph/pdca-harness#617, #618, #619, #620). The index carried 84; the other 80 were
handled at earlier reviews. No instance delta. Sixteen items filed upstream and one PR
closing line fixed, agreed with the human.

## What the cycles' records exposed

- **Deferrals don't reach Act.** The human asked whether the first pass had missed Act
  items in earlier iterations. It had. Reading only §10 (live and `iteration-v*`) found
  two items. Reading the iterate carry-forwards (`iteration-v*/session-carry-forward`),
  the advisory reviews of every round (`check-advisory-*.md`) and the PR bodies ("Known
  limits", "Not fixed here") found 13 items that were knowingly set aside at Check and
  tracked nowhere: 2 in 582, 1 in 589, 9 in 593, 1 in 597. Only one of them was ever in a
  §10 (593 v6, lost to #608). Harness machinery: neither sign-off nor publish turns a
  deferral into a §10 line.
- **A `Fixes` line that overclaimed.** PR #617's body said "this narrows #582 but does not
  fully close it" and ended with a bare `Fixes #582`. Merging it would close #582 with the
  check-name gap open.
- **The Act index cuts multi-line §10 bullets** to their first line
  (`src/pdca_harness/act.py:860-868`, same on upstream main). issue_582's publisher note
  showed as "…Its attempt to apply".
- **The publisher cannot check citations against patched code** (issue_582 §10): `git
  worktree add` + `git apply` in scratch was denied; line numbers were derived by hand.
- **Full §10 sweep** (all 86 bundles with a SUMMARY, all 100 `iteration-v*` summaries,
  multi-line bullets joined): 46 distinct non-telemetry items. All were routed at earlier
  reviews except the two above (582 publisher, 593 v6 live-GitHub). issue_335 has no
  SUMMARY yet (still open).
- **Expected recurrences, no action:** cleared plan findings re-entering §6 on 593 (v4
  delta: "cleared … the six old plan-review items" again; #603 not merged); a §6 row cut
  mid-sentence on 593 (#606); T5 prior art in all 4 (#575).
- **False "ineffective" flag:** size backstop on 593 (188 KB, 17 files, 7 build iterations,
  2 re-plans) is a true positive; the human set the split aside on purpose (v5 delta).
  `size-signal.json` says rounds=1 because rounds reset at a re-plan (#556).
- **Quiet:** issue_589 went through in one round with no deferrals beyond item #628.

## Process deltas

- **No instance delta warranted.** Everything above is harness machinery (sign-off,
  publish, act index, publisher leaf permissions); a local edit would be overwritten by
  `copier update`.
- **Review practice (this log, until upstream #636 lands):** each Act review reads, for
  every bundle considered, all `iteration-v*/session-carry-forward` files, all
  `check-advisory-*.md` (live and archived), and the PR body's "Known limits" / "Not fixed
  here" / "follow-up" lines, not only §10. See "How effectiveness will be judged".
- **Ledger** (`process/act-ledger.json`): row 27 (plan advisory 6 findings) → structural,
  benefit telemetry. Row 12 (size backstop): 593 flag noted as a true positive. Rows 21,
  22, 24, 26 (T5): recurred in all 4, still pending #575.

## Follow-ups routed (not process deltas — work handed to an owner)

All filed on eduralph/pdca-harness, no milestone yet (the human sets milestones).

Set aside at Check, tracked nowhere until now:

- 582 residual: the confirm read compares only the verdict, not which checks are present
  → https://github.com/eduralph/pdca-harness/issues/621
- 582: `merge_wait_secs` 1-14 quietly refuses every PR under `merge_requires = "all"`
  → https://github.com/eduralph/pdca-harness/issues/622
- 593 known limit: a reverted prerequisite passes the ancestry check
  → https://github.com/eduralph/pdca-harness/issues/623
- 593 known limit: the hold does not cascade through a pre-COMPLETE dependent
  → https://github.com/eduralph/pdca-harness/issues/624
- 593: live GitHub validation of the stack workflow (the v6 §10 item lost to #608)
  → https://github.com/eduralph/pdca-harness/issues/625
- 593: squash/rebase-merged stack PRs stop the next fold
  → https://github.com/eduralph/pdca-harness/issues/626
- 597: `flow --from-csv` exits 0 when every swept bundle is skipped
  → https://github.com/eduralph/pdca-harness/issues/627
- 589: `pdca waves` omits the remedy; "outside the cycle" wording
  → https://github.com/eduralph/pdca-harness/issues/628
- 593 v2 ("out of scope this round"): a `Conflicts with` partner of an unpublished bundle
  is not held → https://github.com/eduralph/pdca-harness/issues/629
- 593 v3: a wave>0 PR lands every earlier-wave bundle on the base, including closed ones
  (relates to #463) → https://github.com/eduralph/pdca-harness/issues/630
- 593 v3: the re-gate leaves build output in the integration worktree; the next fold
  stops (message fixed in v4, cause not) → https://github.com/eduralph/pdca-harness/issues/631
- 593 v5: publish raising after the push holds a pushed bundle without saying so
  (deliberate fail-closed; filed as a decision) → https://github.com/eduralph/pdca-harness/issues/632
- 593 v1: re-publishing a folded bundle during a live run (relates to #573)
  → https://github.com/eduralph/pdca-harness/issues/633

Found by this review:

- Act index truncates multi-line §10 bullets → https://github.com/eduralph/pdca-harness/issues/634
- Publisher cannot check citations against patched code (582 §10)
  → https://github.com/eduralph/pdca-harness/issues/635
- Deferrals decided at Check never reach Act (the class behind #621-#633)
  → https://github.com/eduralph/pdca-harness/issues/636
- Comment on #608 recording the 593 v6 loss and pointing at #636:
  https://github.com/eduralph/pdca-harness/issues/608#issuecomment-5972924667
- **PR #617 closing line** (human's call): `Fixes #582` → `Fixes #582 (narrowed: the
  check-name gap stays open as #621)`, and the "narrows #582" sentence now names #621.
  `Fixes` is kept because the target's required `require-linked-issue` check needs a
  closing keyword. The frozen `results/issue_582/pr-description.md` is left as it was.
- Carried, open upstream, no new filing: #556, #573, #575, #586, #603, #606, #607, #608.
- Open Act item (carried, unchanged): triage rubric should state five buckets explicitly
  (issue_316 §10). No triage brief ran.

## How effectiveness will be judged

- Until #636 lands: at each review, read every bundle's carry-forwards, advisory reviews
  (all rounds) and PR "Known limits" as well as §10, and list each deferral with its issue
  or a reason it needs none. The count of untracked deferrals found per review is the
  baseline (this review: 13 in 4 bundles).
- #636: after it lands, a review that reads only §10 finds every deferral the sweep above
  would find.
- #634: the next index shows multi-line §10 bullets whole.
- #621: #582 may close with #617; #621 stays open until the check-name gap is closed.

# Act review — 2026-10-04 — cycles considered: issue_531, issue_590, issue_591, issue_616, issue_646, issue_647

Fourteenth Act review. Six bundles were signed off on 2026-10-04. Five were published as
draft PRs on eduralph/pdca-harness: 531 → #637, 590 → #638, 591 → #639, 646 → #648 and
647 → #649. issue_616 closed as a split; its children are 646 and 647. The index lists 90
bundles; the other 84 were handled at earlier reviews. No instance delta. Seven items were
filed upstream after a prior-art check, as agreed with the human.

## What the cycles' records exposed

- **Untracked deferrals: fewer than last time.** Swept as the 2026-10-02 practice requires:
  every `iteration-v*/session-carry-forward`, every `check-advisory-*.md`, the PR "Known
  limits" and §10. Found 7 deferrals in 6 bundles with no issue: 1 in 531, 1 in 590, 3 in
  646, 1 in 647, plus the 646 known-limit wording. The previous baseline was 13 in 4
  bundles. 5 of the 7 were written into §10 at sign-off, so the habit is helping, but §10
  is not a tracker. 591's deferral (branches piling up on origin) is already tracked as
  #454. 647's cross-target hold is the behaviour #647 asked for, not a deferral.
- **Recurring: briefs with an open failure policy spin in Do.** 593 (2026-10-02 review: 7
  build iterations, 2 re-plans), 616 (3 rounds, then a split) and 646 (4 rounds, 149 KB, over
  the size backstop). Each round closed the last fix list, then the adversary found the next
  PR-state × branch-state × line-content combination. 646's v4 carry-forward names the cause:
  "the brief never fixed a policy for the non-clean case, so Do invents one per scenario".
  The re-plan that converged wrote one rule into the brief (carry only in the clean case;
  anything else holds only that prerequisite's dependents). This is planner-prompt
  machinery, so it was filed upstream.
- **Already filed during these sign-offs:** #640–#645 (planner scope fence, settled-decision
  citations, auto-iterate carrying deferred items, carry-to-#N items lost, plan-advisory
  false base, C5-mutants as an oversize signal). No new filing for these.
- **Expected repeats, no action:** T5 prior art in all 5 patch bundles (pending #575; the new
  ledger key from 2026-10-04 is the same class, #501). Fitness-to-purpose items are
  human-only by design. 616's split close is confirmed by the human by design. Plan-advisory
  finding counts (5-7, every brief revised) are telemetry. The size backstop fired on 646,
  which is its job.
- **#634:** every §10 bullet in this batch is a single line, so this index can't show whether
  multi-line bullets now come through whole. Still open.

## Process deltas

- **No instance delta warranted.** Everything above is harness machinery (planner prompt,
  sign-off/publish deferral capture, stack/merge mode code). A local edit would be
  overwritten by `copier update`.
- **Review practice (unchanged, until upstream #636 lands):** keep the deferral sweep from
  the 2026-10-02 entry.
- **Ledger** (`process/act-ledger.json`): the new T5 row (first seen 2026-10-04) has its
  location set to the #575/#586 class. T5 rows 21, 22, 24 and 26 are noted as recurring in
  531, 590, 591, 646 and 647, still pending #575.

## Follow-ups routed (not process deltas — work handed to an owner)

All filed on eduralph/pdca-harness with no milestone (the human sets milestones). Each was
checked for prior art first: open and closed issues and PRs by keyword, and the code on
`origin/main` and on the PR branches. No duplicates found.

Deferrals set aside at Check and not tracked until now:

- 531: merge mode `_fetch` reads only `base_remote` + `origin`, so a PR on a third remote
  can't merge once behind, and the message says "git failed"
  → https://github.com/eduralph/pdca-harness/issues/650
- 590: stale comment at `flow.py:1868-1871` ("adoption never relaxes it")
  → https://github.com/eduralph/pdca-harness/issues/651
- 646: "not clean" does not cascade across finished ids (closed P rides in via clean Q;
  relates to #624) → https://github.com/eduralph/pdca-harness/issues/652
- 646: the carry judges the PR's approved `headRefOid` but folds the branch's current tip
  → https://github.com/eduralph/pdca-harness/issues/653
- 646: a continued line keeps the earlier run's base (refresh it, or document it as a known
  limit; filed as a decision) → https://github.com/eduralph/pdca-harness/issues/654
- 647: a `Depends on (merged)` prerequisite that merges mid-run lets a later-wave dependent
  through on a line cut before the merge (gap inherited from #186)
  → https://github.com/eduralph/pdca-harness/issues/655

Found by this review:

- Planner/brief rule: a brief that adds hold/recover/refuse behaviour must state one
  fail-closed rule for every non-clean case before Do (evidence 593, 616, 646)
  → https://github.com/eduralph/pdca-harness/issues/656
- Carried, open upstream, no new filing: #556, #573, #575, #586, #603, #606, #607, #608,
  #634, #636.
- Open Act item (carried, unchanged): the triage rubric should state five buckets
  explicitly (issue_316 §10). No triage brief ran.

## How effectiveness will be judged

- Deferral sweep: the count of untracked deferrals per review should keep falling (13 in 4
  bundles on 2026-10-02; 7 in 6 on 2026-10-04). After #636 lands, a review that reads only
  §10 should find every deferral the sweep finds.
- #656: the next brief that adds hold/recover behaviour for external state converges in two
  Do rounds or fewer, with no "new combination" findings after the first round. If it spins
  like 616/646 again, raise #656's priority with the human.
- #634: check at the first review whose batch has a multi-line §10 bullet.

# Act review — 2026-10-10 — cycles considered: issue_603, issue_604, issue_621, issue_623, issue_624, issue_630, issue_631, issue_632, issue_650, issue_652

Fifteenth Act review. Ten bundles were signed off on 2026-10-10. Eight were published as
draft PRs on eduralph/pdca-harness: 603 → #663, 604 → #664, 621 → #665, 623 → #666,
631 → #667, 632 → #668, 650 → #669, 652 → #670. 624 and 630 closed as `duplicate`. The
index lists 100 bundles; the other 90 were handled at earlier reviews. No instance delta.
Three items were filed upstream and one comment posted, after a prior-art check, as agreed
with the human.

## What the cycles' records exposed

- **New: a `duplicate` close has no safe way to finish.** issue_624's brief closes #624 only
  when #652's PR merges, through `Fixes #624` in that PR's body, and comments on #624 now
  (`results/issue_624/brief.md:19`, `:33`). PR #670 says only `Fixes #652`, and #624 has no
  comment. 624's own reviewer (§6) and its §10 both warned that nothing pins this, and it
  slipped anyway. issue_630's brief leaves the close-or-keep-open call on #630 to the human
  (`results/issue_630/brief.md:15`, criteria b and c); #630 is still open. Both are at
  risk from `pdca cleanup`, which closes every COMPLETE close bundle with an empty patch at
  once as "not planned" (`template/src/pdca_harness/cleanup.py:425-432` on upstream `main`
  @ `b5f5c29`). That is harness machinery, so it was filed upstream (#671 below).
- **Untracked deferrals: 3 found in 2 bundles** (sweep per the 2026-10-02 practice: every
  `iteration-v*/session-carry-forward`, `deferred-findings.json`, PR "Known limits"/"Out of
  scope", and §10). 652: the fold-time residual and the squash/rebase `edge` hold advice
  (its §10). 623: two of its four PR known limits are real gaps. Baseline trend: 13 in 4
  bundles (2026-10-02) → 7 in 6 (2026-10-04) → 3 in 2 (now). The other out-of-scope notes
  are tracked or settled: 604 → #607; 621 (branch protection/workflow files) and 632
  (stacked path already pushes) are not deferrals; 624's hand-driven residual was decided
  at Plan as "re-file if ever seen"; 631's raise-vs-reset choice was decided at sign-off.
- **#656 baseline (not yet landed):** the four hold/recover briefs in this batch (623, 631,
  650, 652) converged in 1, 2, 1 and 1 Do rounds, with no "new combination" spin like
  593/616/646. Recorded as a baseline only; #656 can't take credit for it.
- **Expected repeats, no action:** T5 prior art in all 8 patch bundles (pending #575; same
  class, #501). Fitness-to-purpose items are human-only by design (new ledger key, row 29).
  Plan-advisory counts (4-5, every brief revised) are telemetry (new key, row 30). The
  index's "ineffective" flag on T5 rows 21/22 is the same pending-#575 class, not a failed
  delta.
- **#634:** 652's §10 bullet was a single line again; still cannot confirm multi-line
  bullets come through whole.

## Process deltas

- **No instance delta warranted.** The one new gap (#671) is in `cleanup.py`, harness
  machinery; a local edit would be overwritten by `copier update`.
- **Review practice (until #671 lands):** do not run `pdca cleanup --apply` on a
  `duplicate` close bundle; close it by hand once its condition is met. The deferral sweep
  from the 2026-10-02 entry stays until #636 lands.
- **Ledger** (`process/act-ledger.json`): rows 29 (fitness-to-purpose) and 30 (plan
  advisory 4 findings) set structural; row 31 (`duplicate` close confirmation) kept open
  with its location set to #671 and the cleanup hold above. T5 rows 21, 22, 24, 26 and 28
  noted as recurring in all 8 patch bundles, still pending #575.

## Follow-ups routed (not process deltas — work handed to an owner)

Filed on eduralph/pdca-harness with label `bug` and no milestone (the human sets
milestones). Each was checked for prior art first: issue search by keyword (squash,
rebase-merge, fold-time, cascade, revert, carry, skipped, unpublished, pre-wave, close
disposition duplicate). Only #626 overlapped, so item 4 went there as a comment.

1. `pdca cleanup` closes a `duplicate` close bundle at once as "not planned"; no
   "duplicate of #N" and no "close when PR X merges" condition (evidence 624, 630)
   → https://github.com/eduralph/pdca-harness/issues/671
2. 652 residual: a prerequisite skipped at fold time still reaches the line through a
   finished dependent's branch → https://github.com/eduralph/pdca-harness/issues/672
3. 623 known limits: partial/below-cut-point reverts and a revert brought in by a later
   bundle's own branch are not detected → https://github.com/eduralph/pdca-harness/issues/673
4. 652 §10: the cascaded-hold advice is wrong for a squash/rebase-merged P (`edge` case);
   needs a test for a MERGED-not-on-base P with a finished dependent → comment on #626:
   https://github.com/eduralph/pdca-harness/issues/626#issuecomment-6097209834

Open Act items (owner: the human; revisit at the next review):

- **#624:** add `Fixes #624` to PR #670's body and post the comment 624's brief planned
  (`results/issue_624/brief.md:19`), or close #624 by hand when #670 merges.
- **#630:** make the criterion (b)/(c) call: close #630 as a duplicate of #463 (its
  Done-when already carries the {A, Z} → B test; both are in milestone 0.60.0), or keep it
  open as the blocking bug.
- Carried, unchanged: the triage rubric should state five buckets explicitly (issue_316
  §10). No triage brief ran.
- Carried, open upstream, no new filing: #556, #573, #575, #586, #603, #606, #607, #608,
  #634, #636, #640–#645, #650–#656.

## How effectiveness will be judged

- #671: after it lands, a `duplicate` close bundle with a recorded condition is reported,
  not closed, by `pdca cleanup` until the condition is met. Until then, at each review,
  check that every `duplicate` close bundle's issue is in the state its brief asked for.
- Open Act items: #624 and #630 are in their briefed state by the next review.
- Deferral sweep: untracked deferrals per review keep falling (13 → 7 → 3).
- #656: hold/recover briefs keep converging in two Do rounds or fewer; a spin like 616/646
  raises its priority with the human.

# Act review — 2026-10-14 — cycles considered: issue_605, issue_629, issue_633, issue_651, issue_653, issue_655, issue_658, issue_674

Sixteenth Act review. Eight bundles were signed off on 2026-10-14, all `merged-wider`.
Seven were published as draft PRs on eduralph/pdca-harness: 605 → #683, 629 → #684,
633 → #685, 651 → #686, 655 → #689, 658 → #687, 674 → #690. 653 was not published (see
below). The index lists 108 bundles; the other 100 were handled at earlier reviews. No
instance delta. Seven issues were filed upstream and one comment posted, after a prior-art
check, as agreed with the human.

## What the cycles' records exposed

- **New: auto-iterate rebuilds for a C4 row no rebuild can change.** issue_651 was a 3 KB,
  one-file comment fix. Its brief said C4 would report unverifiable and that Do must not
  add a token test (`results/issue_651/brief.md:13`, `:23`). The reviewer's C4 row was
  NEEDS-HUMAN ("Decide whether source comparison suffices"). `_classify_finding` tags it
  IMPL only because C4 is a gate cell (`template/src/pdca_harness/assemble.py:347-348` on
  upstream `main` @ `41210bc`). Result: three extra builds at opus/max
  (`results/issue_651/loop-telemetry.json`, `iterations_to_pass: 4`), the same gate table
  each round, and the loop stopped at the cap. That is also why the size backstop fired on a
  3 KB patch and why the index lists the size rule (ledger row 12) as "ineffective" for 651.
  That flag is a false alarm caused by this bug, not a threshold problem. Filed upstream
  (#691).
- **New: plan-advisory findings cannot be cleared at Plan.** All 8 bundles had their
  plan-reviewer findings folded into the first Check's §6 as open rows, even though every
  brief was revised to deal with them: 605: 4, 629: 8, 633: 5, 651: 3, 653: 4, 655: 4,
  658: 5, 674: 6, 39 rows in total. The human cleared them again at sign-off. #603 (merged in
  PR #663, not yet released; the instance is on v0.59.0) covers only later rounds, not the
  first Check. issue_655's §10 asked for this. Filed upstream (#692).
- **653 accepted but not published.** Host CI found that its patch no longer applies:
  `results/issue_653/host-ci.json` says "the base advanced past the fix". PR #670 (652)
  merged on 2026-10-14 and changed the same carry code. The brief declared only
  `Conflicts with: 652`, a bundle from an earlier batch, so the declaration ordered nothing.
  The plan reviewer raised it, and the planner kept the conflict-only declaration on
  purpose. The harness stopped safely with a clear "rebase/re-Check" message. One case, so
  no delta. Recorded as an open Act item.
- **Deferral sweep** (2026-10-02 practice): 674 has three PR "Known limits". Two were filed
  (#693, #694). The third (a same-wave clash whose earlier PR merged and whose branch was
  deleted before the fold) is documented in the patch as a deliberate stop. The other four were
  filed or posted at the human's follow-up call (items 5-8 below):
  - 655: there is no built-in way to restart a stale stack-mode line (§10; added to #654).
  - 633: a branch rewritten during the run's last fold is not caught (PR "Known limits").
  - 605: an advisory leaf with id `decorrelation` would collide with the note's file name.
  - 651: one test docstring is slightly out of date (`template/tests/test_flow_adopt_split.py:597-598`).

  653's race window was accepted at Plan. Trend: 13 in 4 bundles → 7 in 6 → 3 in 2 → 7 in
  5 (now). 674 alone has 3 of the 7.
- **Expected repeats, no action:**
  - The T5 prior-art row is in all 8 bundles (pending #575, milestone 0.61.0). It now also
    has a sixth ledger key (row 32, #501).
  - Fitness-to-purpose rows are human-only by design.
  - Plan-advisory counts (3-8 findings, every brief revised) are telemetry.
  - The plan reviewer's Bash failed with `apply-seccomp` in all 16 bundles of the last two
    batches. This is the known limit on this host (unprivileged user namespaces denied).
    The harness flags it (`leaves.py:4044`) and the leaf still produces findings using
    Read/Grep.
- **#624 is now due.** PR #670 merged on 2026-10-14 without `Fixes #624`. #624 is still open
  and has no comment.

## Process deltas

- **No instance delta warranted.** The two new gaps (#691, #692) are in `assemble.py`,
  which is harness machinery; a local edit would be overwritten by `copier update`.
- **Ledger** (`process/act-ledger.json`):
  - Row 12 (size backstop): noted that 651's firing is caused by #691, not a threshold
    miss. No change to `[driver.size_signal]`.
  - Row 32 (new T5 key): set to the same pending-#575 class as rows 21, 22, 24, 26 and 28.
    Those rows are noted as recurring in all 8 patch bundles.

## Follow-ups routed (not process deltas — work handed to an owner)

Filed on eduralph/pdca-harness with label `bug` and no milestone (the human sets
milestones). Each was checked for prior art first, by issue search: auto-iterate
unverifiable/C4, comment-only, PDCA-UNVERIFIABLE, implementation-level, plan advisory
cleared, exit code held, `_results_rc`, carry message. The near matches were #642 (deferred
items carried, a different defect), #603 (later rounds only) and #497 (single-id exit code).
None covers these.

1. Auto-iterate tags a reviewer C4 row on a no-test patch as build work and rebuilds to the
   cap (evidence 651) → https://github.com/eduralph/pdca-harness/issues/691
2. Plan-advisory findings already settled by the Plan revision come back as open rows in
   the first Check's §6 (evidence: all 8 bundles, 39 rows; 655 §10)
   → https://github.com/eduralph/pdca-harness/issues/692
3. A run that holds a bundle (#593 unpushed, #674 conflict) exits 0 (674 §10, PR #690
   known limits) → https://github.com/eduralph/pdca-harness/issues/693
4. Re-issuing after a #674 hold gives the #646 carry's "cross-wave, get the PR open" advice
   (674 §10, PR #690 known limits) → https://github.com/eduralph/pdca-harness/issues/694
5. 655 §10: a built-in restart for a stale stack-mode line, instead of deleting it on origin
   by hand → comment on #654:
   https://github.com/eduralph/pdca-harness/issues/654#issuecomment-6181195484
6. 633 known limits: a rewrite during the last fold is not caught, and the up-front fetch
   runs outside the lock → https://github.com/eduralph/pdca-harness/issues/695
7. 605 known limit: an advisory leaf named `decorrelation` collides with the note's file
   → https://github.com/eduralph/pdca-harness/issues/696
8. 651 out of scope: stale test docstring (label `documentation`)
   → https://github.com/eduralph/pdca-harness/issues/697

Open Act items (owner: the human; revisit at the next review):

- **#624:** close it by hand now that #670 has merged, or comment and link it. This is
  carried from 2026-10-10 and is now due.
- **#630:** still needs the criterion (b)/(c) call: close it as a duplicate of #463, or keep
  it open. Carried.
- **653:** rebase onto the current base, re-Check, then publish. Its patch no longer applies
  on top of #670.
- Carried, unchanged: the triage rubric should state five buckets explicitly (issue_316
  §10).
- Carried, open upstream, no new filing: #556, #573, #575, #586, #606, #607, #608, #626,
  #634, #636, #640–#645, #650–#656, #671–#673.

## How effectiveness will be judged

- #691: after it lands, a comment-only or docs-only bundle reaches AWAITING_SIGNOFF with no
  auto-iterate round, and the size backstop stops firing on small no-test patches.
- #692 (with #603 once released): the first Check's §6 holds only plan findings with no
  Plan disposition. Count the plan-advisory rows the human clears per bundle; today it is
  3-8.
- #693/#694: no measure until #674 (PR #690) is merged and a run holds a bundle.
- Open Act items: #624 is closed or linked, #630 is decided, and 653 is published by the
  next review.

# Act review — 2026-10-15 — cycles considered: issue_463, issue_672, issue_673, issue_693, issue_694, issue_695, issue_723, issue_724, issue_725, issue_727, issue_728, issue_729, issue_738, issue_739, issue_747, issue_748

Seventeenth Act review. Sixteen bundles were signed off on 2026-10-15, all `merged-wider`.
Twelve were published as draft PRs on eduralph/pdca-harness: 672 → #702, 673 → #707,
693 → #703, 694 → #708, 695 → #721, 723 → #726, 727 → #733, 728 → #736, 729 → #737,
738 → #746, 747 → #751, 748 → #753 (#702, #703, #707, #708 and #721 are merged). Four
were closed as `split` with no patch: 463, 724, 725, 739. The index lists 124 bundles; the
other 108 were handled at earlier reviews. No instance delta. Seven issues were filed
upstream, after a prior-art check, as agreed with the human.

## What the cycles' records exposed

- **Plan-advisory findings still come back as open §6 rows.** Every patch bundle has
  them again (§6 sizes 8-22, most of them plan findings the revised brief already dealt
  with; e.g. 728: 21 rows). Tracked upstream as #692 (open). No new filing.
- **Build rounds are high.** Rounds to pass (`loop-telemetry.json`
  `iterations_to_pass`): 672: 6, 738: 6, 723: 5, 728: 5, 673/694/695/727: 4, 693/747: 3,
  729/748: 2. The 2026-10-10 measure for #656 ("hold/recover briefs converge in two Do
  rounds or fewer") **failed** in this wave: 10 of 12 took 3 or more. #656 is still
  open; #706 (resolve deferred design findings into the brief before rebuilding) and
  #719 (split advice from convergence, not bytes) aim at the same cost. No new filing;
  raised with the human as a priority signal.
- **Size backstop listed as "ineffective"** (ledger row 12), and 739's §10 "simplify the
  split process" (four build rounds before the slice was split). Covered upstream by
  #719 and #750. No change to `[driver.size_signal]` in `pdca.toml`.
- **Split children have no tracker record** (recurring signal, 3×; e.g. 728 §6 "No
  tracker record, and the cited evidence isn't in the target"): upstream #761.
  **Brief points Do at another bundle's files by absolute path** (749 brief): #758.
- **One-off follow-ups from §6/§10, not yet tracked:** filed as items 1-7 below (672,
  694, 727 ×3, 738, 739).
- **Checked, no action:**
  - 723 §10 (`build_bundle_base` takes `integ_lock`; do not call it inside the fold
    window): 727 calls it in the pre-wave planning step (`results/issue_727/patch.diff`,
    the `integrate.build_bundle_base(` hunk), not inside the fold, so it is handled.
  - 724 §10 (add 723 to 727's `Depends on`) and 747 §10 (note for #748): both targets
    are done in this wave, so they no longer apply.
- **Expected repeats, no action:** T5 prior-art row in every patch bundle (pending
  #575); fitness-to-purpose rows are human-only by design; plan-advisory finding counts
  (2-8, every brief revised) are telemetry; split-close confirmations are by design.

## Process deltas

- **No instance delta warranted.** Every recurring gap in this wave is in harness
  machinery (`assemble.py`, `flow.py`, `integrate.py`, the planner agent) and is
  already tracked upstream; a local edit would be overwritten by `copier update`.

## Follow-ups routed (not process deltas — work handed to an owner)

Filed on eduralph/pdca-harness with label `bug` and no milestone (the human sets
milestones). Prior-art check first, by issue search: `_hold_work`, backwards hold,
`_clash`, `build_bundle_base`, `integ_lock`, `regate_between_waves`, pinned line base,
build-notes withheld, restated, base-hold warning, stranded. Near matches were #739,
#747, #748, #749, #756, #757 (fold-clash and stranded-partner work); none covers these.

1. 672: a hold reaches back into a held bundle's clean prerequisite, and the message says
   it was built the wrong way round (`integrate.py:1044`, `flow.py:1003`)
   → https://github.com/eduralph/pdca-harness/issues/762
2. 694: `_clash` returns on a pairwise partner before checking the final line, so the
   re-issue advice asks for a needless rebuild (`integrate.py:1231` vs `:1234`)
   → https://github.com/eduralph/pdca-harness/issues/763
3. 727: `regate_between_waves` re-gates only the line tip, not the per-bundle bases
   (`flow.py:1078`, `09-parallel-lanes.md:72`)
   → https://github.com/eduralph/pdca-harness/issues/764
4. 727: per-bundle bases start from a freshly fetched `origin/main`, so mid-run main
   commits enter dependents' PRs (`integrate.py:829`, `:849`; `flow.py:738`)
   → https://github.com/eduralph/pdca-harness/issues/765
5. 727 (also 728): the reviewer cannot verify a brief's restated-assertion list because
   `build-notes.md` is withheld → https://github.com/eduralph/pdca-harness/issues/766
6. 738: the base-hold "next fold stops the run" warning is decided before the wave, so a
   mid-wave split can make it missing or wrong
   → https://github.com/eduralph/pdca-harness/issues/767
7. 739: a stranded line bundle holds every later bundle, after spending a build on each
   (`results/issue_739/SUMMARY.md:49`; related 738 note at `SUMMARY.md:92`)
   → https://github.com/eduralph/pdca-harness/issues/768

Open Act items (owner: the human; revisit at the next review):

- **#624:** cleared — closed upstream.
- **#630:** still needs the criterion (b)/(c) call: close it as a duplicate of #463, or
  keep it open. Carried.
- **653:** rebase onto the current base, re-Check, then publish. Carried.
- **#656 priority:** the convergence measure failed this wave (above); decide whether to
  raise #656/#706 ahead of the remaining stack-mode work.
- Carried, unchanged: the triage rubric should state five buckets explicitly (issue_316
  §10).
- Carried, open upstream, no new filing: #556, #573, #575, #586, #606, #607, #608, #626,
  #634, #636, #640–#645, #650–#656, #671–#673, #691, #692, #696, #697, #706, #719, #750,
  #758, #761.

## How effectiveness will be judged

- #692: the first Check's §6 holds only plan findings with no Plan disposition. Today a
  patch bundle's §6 is 8-22 rows.
- #656/#706/#719: median rounds to pass per wave. This wave: 4 (10 of 12 bundles took 3
  or more). Target: 2 or fewer.
- #761: split children reach Plan advisory with `notes.json` / `sources/`, and the
  "tracker record is missing" row stops appearing.
- #762–#768: no measure until each lands; check at the next review that none recurs in
  a new bundle's §6/§10 under a new key.
- Open Act items: #630 decided and 653 published by the next review.

# Act review — 2026-10-23 — cycles considered: issue_357, issue_395, issue_412, issue_500, issue_625

Eighteenth Act review. Five bundles were signed off on 2026-10-23, all `merged-wider`.
Three were published as draft PRs on eduralph/pdca-harness: 412 → #783, 500 → #784,
625 → #785. Two closed with no patch: 357 (`duplicate`), 395 (`split`, after 9 build
rounds). The index lists 129 bundles; the other 124 were handled at earlier reviews.
No instance delta, as agreed with the human. Four follow-ups filed.

## What the cycles' records exposed

- **Build rounds are still high.** Rounds to pass (`loop-telemetry.json`
  `iterations_to_pass`): 395: 9 (then split), 625: 7, 412: 5, 500: 2. The "2 rounds or
  fewer" measure fails again (3 of 4). Covered upstream by #656, #706, #719 (all open).
  No new filing.
- **Size backstop listed as "ineffective"** (ledger row 12) for 625: 134 KB against the
  125 KB line. A true positive; the backstop's job is to fire. No change to
  `[driver.size_signal]` in `pdca.toml`.
- **T5 prior-art row** in 412 and 625, as expected: still pending #575 / #586.
- **New, 2 cycles — a governance change riding in a feature brief:** 625 added the first
  STOP-rule exception to AGENTS.md; 500 reversed the recorded "the harness never
  retargets a PR for you" decision (`docs/07-crosscutting.md:897`,
  `publish.py:288-290`) without saying so. The plan reviewer caught both before Do, so
  the existing check worked. Two cases are not enough for a planner-rule change; watch it.
- **One-off follow-ups from §6/§10, not yet tracked:** 625 ×2, 412 ×1, and the
  uncommitted `pdca.toml` doctor row from the 625 work. Filed as items 1-4 below.
- **Expected repeats, no action:** split (395) and duplicate (357) close confirmations
  are by design — do not run `pdca cleanup --apply` on 357 until #671 lands;
  plan-advisory finding counts (5-6, every brief revised) are telemetry;
  fitness-to-purpose rows are human-only by design.

## Process deltas

- **No instance delta warranted** (agreed with the human). Every recurring gap is in
  harness machinery and already tracked upstream.

## Follow-ups routed (not process deltas — work handed to an owner)

Prior-art check by issue search first (empty file list, stale base, plain-chain,
`partition_schedulable`, update branch file list, BATCH_B): no match.

1. 625 (live run E1b FAIL): `docs/07-crosscutting.md:655-661` says a plain-chain PR shows
   only its own change once its prerequisite merges; real GitHub keeps the old base and
   file list until Update branch or a push
   → https://github.com/eduralph/pdca-harness/issues/786
2. 625 (§6 C5): `tools/live/stack_mode_live.py:1062` reports an observed empty PR file
   list as INCOMPLETE instead of FAIL → https://github.com/eduralph/pdca-harness/issues/787
3. 412 (§10): merge-mode `partition_schedulable` subtests for `BATCH_B` / `BATCH_B_OUT`
   in `template/tests/test_merge_group.py` → https://github.com/eduralph/pdca-harness/issues/788
4. 625 (plan advisory): the `sandbox-gh-token` WARN row in this repo's `pdca.toml`
   `[[doctor.checks]]` is uncommitted; this repo's config, so filed here. The token stays
   outside the checkout (`~/.config/pdca/sandbox-gh-token`, mode 600)
   → https://github.com/eduralph/pdca-pdca/issues/110

Open Act items (owner: the human; revisit at the next review):

- **#110:** commit the `pdca.toml` row.
- **#630:** still needs the criterion (b)/(c) call. Carried.
- **653:** rebase, re-Check, publish. Carried.
- **#656/#706 priority:** the convergence measure failed again (above). Carried.
- **Governance-in-feature-brief:** watch for a third case before proposing a planner rule.
- Carried, unchanged: triage rubric should state five buckets explicitly (issue_316 §10).
- Carried, open upstream, no new filing: #556, #575, #586, #656, #671, #692, #706, #719,
  #761, #762–#768, #778.

## How effectiveness will be judged

- #656/#706/#719: median rounds to pass per wave. This wave: 6 (3 of 4 took 3 or more).
  Target: 2 or fewer.
- #786/#787: the next live stack-mode run reports E1b against the corrected docs, and an
  empty observed file list reads FAIL.
- #110: `pdca-pdca doctor` lists `sandbox-gh-token`.
- Governance riding in a feature brief: count new cases in §6 at the next review.

# Act review — 2026-10-30 — cycles considered: issue_464, issue_626, issue_780, issue_781, issue_838, issue_839, issue_842

Nineteenth Act review. Seven bundles were signed off on 2026-10-30 (626's attempt-6
sign-off and the #842 tracker comment are dated 2026-11-01; the bundles' §9 say
2026-10-30 — noted, not a delta), all `merged-wider`. Six were published as draft PRs on
eduralph/pdca-harness; 464 closed with no patch (`split` → #842, #843, #844, after 4
build rounds). The index lists 136 bundles; the other 129 were handled at earlier
reviews. **Three instance deltas** and one brief field, agreed with the human. Eight
follow-ups filed.

## What the cycles' records exposed

- **Build rounds are still high, and the cause is now legible.** Rounds to pass
  (`loop-telemetry.json` `iterations_to_pass`): 780: 1, 781: 2, 842: 2, 839: 4, 838: 5,
  626: 6; 464: 4, then split. The "2 or fewer" measure passes for 3 of 6 patch
  bundles — the three small bug fixes (2 files each). Reading each round's iteration
  delta for 626, 838 and 839: almost every round was a **case nobody had listed** — a
  prerequisite with no `brief.md`, one with no target, a CLOSED PR, an `Onto branch`
  record, an integration line older than the squash merge, a two-target batch, 100+
  review threads, a failed GraphQL read, a block with a different cause. The builder did
  what the brief said; the brief never said what to do outside the clean path. The plan
  reviewer ran (7 and 12 findings, briefs revised) but its prompt attacks framing,
  criterion, scope, target and ignored thread context — nothing at Plan asked "what
  states can each input be in, and what does the brief say for each?". Upstream names
  this already: #656 (one fail-closed rule for every non-clean case, 0.66.0) and #706
  (resolve deferred design findings into the brief before rebuilding, 0.67.0) — five to
  eight releases away from this instance's v0.59.0. Hence the instance deltas below.
- **The Plan-time sizer said `oversized` for 626, 839 and 464** — and all three were built
  whole; 464 split only after 4 rounds. `size_guard` is `warn` on purpose (62% precision
  over the calibration corpus, `plan_policy.py:117`), but this wave it was 3 for 3.
- **Size backstop listed as "ineffective"** (ledger row 12) for 626 (150 KB, 5 rounds),
  838 (4 rounds), 839 (148 KB, 3 rounds). True positives; the human accepted each on
  purpose. No change to `[driver.size_signal]`.
- **T5 prior-art row** in every patch bundle, as expected: still pending #575 / #586
  (0.61.0). `register_signals` added six new ledger keys this run, all the same class
  (#501's identity split); annotated in the ledger.
- **"Tracker record is missing"** (plan reviewer) in 780, 781, 838, 839 — all four are
  split children (of #395 and #547). Upstream #761 (0.61.0), still open. 4 of 6 patch
  bundles. 842 (child of #464) had `notes.json`, so the second-round re-plan does seed it.
- **Governance change riding in a feature brief — third case.** 842's brief reversed the
  issue's own note-and-fallback policy on a sign-off ruling recorded only in the bundle;
  the plan reviewer caught it and the human recorded the ruling on #842. With 625 and 500
  that is three cases in ten cycles, each caught only by the plan reviewer. Upstream #641
  is this rule, at 0.66.0. Delta below.
- **Expected repeats, no action:** split (464) close confirmation is by design;
  plan-advisory finding counts (4–12, every brief revised) are telemetry;
  fitness-to-purpose rows are human-only by design.

## Process deltas

1. **Brief template field `Cases`** — `templates/brief.md.tpl`, after `Scope`. Required
   when the slice adds or changes hold / carry / refuse / merge / recover behaviour: the
   states of every input the criterion touches, each cell covered / out of scope /
   refused, and ONE fail-closed rule for everything unlisted. This is #656's rule,
   applied here before 0.66.0 arrives. The file is template-owned (as the 2026-09-15
   `Prior-art check` edit was); expect a three-way merge at the next `copier update`.
2. **Brief template field `Supersedes`** — `templates/brief.md.tpl`, after `Prior-art
   check`. Required when the brief reverses a recorded decision: quote it, say where the
   ruling is recorded, update the record before publish. #641's rule, applied here.
3. **A second plan-advisory leaf, `plan-cases`** — `.claude/agents/plan-cases.md` (new,
   instance-owned, survives `copier update`) and a `[[leaves.plan_advisory]]` row in
   `pdca.toml` (after `plan-reviewer`, `when = { field = "kind", substring =
   "enhancement" }`). It enumerates the state space the criterion touches and reports
   the cells the brief leaves to Do. Verified: the `when` selects 626, 838, 839 and skips
   780, 781, 842. One medium-effort call per enhancement brief. Retire when #656 lands.
4. **Sizer verdict rule** — `docs/INTEGRATION.md` §6: an `oversized` band at Plan is
   answered in the brief's `Ordering note` (split, or one line saying why it stays
   whole). No new gate; the human's rule, checked at sign-off. §6 also now names the
   two fields and the new leaf.

## Follow-ups routed (not process deltas — work handed to an owner)

Prior-art check by issue search first (quoted, registry.py, handoff_guard, fall back,
merge_eligible_patch, record and consume, fork-discipline, advice-only, re-publish): no
match. All filed on eduralph/pdca-harness, Milestone 0.60.0:

1. 626 (§10, attempt-6 sign-off): the advice-only recovery gaps — `Conflicts with` edge
   plus failed fold (`flow.py:884`), two-target batch names the wrong line
   (`flow.py:1701`/`:1712`, `integrate.py:1462`), the out-of-batch prerequisite O case;
   root-cause option and the `docs/07-crosscutting.md:832` narrowing
   → https://github.com/eduralph/pdca-harness/issues/861
2. 780 (§10): one "record and consume" helper for `cli._signoff` / `flow._apply_decision`
   → https://github.com/eduralph/pdca-harness/issues/862
3. 781 (§10): the quoted-path regex still in `registry.py:23` and
   `scripts/checks/test_exercises_production.py:27`
   → https://github.com/eduralph/pdca-harness/issues/863
4. 839 (§6/§10): wave boundary can ready+merge an old PR head when a non-final wave's
   re-publish fails before its push (`merge.py:171-172`, `flow.py:3282`)
   → https://github.com/eduralph/pdca-harness/issues/864
5. 839 (§10): `merged_into` ignores the `merge_eligible` patch digest
   → https://github.com/eduralph/pdca-harness/issues/865
6. 839 (§6/§10): `fork-discipline.md.jinja:74` / `pdca.toml.jinja:131` overstate when a
   PR is marked; pin the unattempted sibling
   → https://github.com/eduralph/pdca-harness/issues/866
7. 842 (§10): `handoff_guard.py:45` does not catch `ValueError` from `Config.load`
   → https://github.com/eduralph/pdca-harness/issues/867
8. 842 (§10): apply the fail-not-fallback ruling to the other note-and-substitute keys
   → https://github.com/eduralph/pdca-harness/issues/868

Not filed: 464's §6 findings (a chain exits 1 under `"none"`; a different-base
prerequisite is held forever with advice that cannot work) are covered by #844 legs (e)
and (f); 838's "blocked by" wording was fixed in its round-3 rebuild (the stop now shows
`reviewDecision`).

Open Act items (owner: the human; revisit at the next review):

- **#110:** commit the `pdca.toml` doctor row. Still open. Carried.
- **#630:** still needs the criterion (b)/(c) call. Carried.
- **653:** rebase, re-Check, publish. Carried.
- **Governance-in-feature-brief:** closed as a watch item — delta 2 above.
- Carried, unchanged: triage rubric should state five buckets explicitly (issue_316 §10).
- Carried, open upstream, no new filing: #556, #575, #586, #641, #656, #671, #692, #706,
  #719, #761, #762–#768, #778, #786–#788.

## How effectiveness will be judged

- Deltas 1, 3: rounds to pass for briefs whose `Kind` contains `enhancement` in the next
  wave — target 2 or fewer — and whether the Check reviewer's iteration deltas on those
  bundles still read "a case the brief did not cover". Also: does `plan-cases` produce an
  artifact with findings on each such brief (the #526 failure mode would show as an
  empty artifact).
- Delta 2: no §6 item of the form "the tracker still specifies the rejected policy" /
  "reversed a recorded decision without saying so" at the next review.
- Delta 4: every bundle whose `sizing.json` band is `oversized` carries an `Ordering
  note` line answering it before Do.
- #861–#868: closed by a PR, or re-milestoned with a reason.
- #656/#706/#719: median rounds to pass per wave. This wave: 3 (3 of 6 took 4 or more).

# Act review — 2026-11-09 — cycles considered: issue_654, issue_671, issue_782, issue_840, issue_843, issue_861, issue_865, issue_911, issue_912, issue_926

Twentieth Act review. Ten bundles, all `merged-wider`, signed off between 2026-11-02 (654)
and 2026-11-09. Six were published as draft PRs on eduralph/pdca-harness (671; 782 → #915;
865 → #925; 911 → #930; 912 → #937; 926 → #938). Four closed with no patch as `split`
(654, 840, 843, 861), each after 3–4 build rounds. The index lists 146 bundles; the other
136 were handled at earlier reviews. **Two instance deltas**, agreed with the human and
filed as issues on this repo rather than applied in this session. Six follow-ups filed
upstream.

## What the cycles' records exposed

- **The 2026-10-30 sizer rule (delta 4) did not take: it was put where the planner does
  not read it.** The rule lives only in `docs/INTEGRATION.md:178-184`;
  `.claude/agents/planner.md:151-153` still says to treat `oversized` as "a prompt to
  look, not an instruction to obey". Bundles rated `oversized` at Plan (`sizing.json`):
  782, 840, 843, 861, 912. Only 861's `Ordering note` answers it (a re-plan). None was
  split at Plan; 840, 843, 861 were split after 3, 4 and 4 rounds; 782 took 6 rounds
  (181 KB), 912 took 4 (100 KB). With 626, 839 and 464 from the last wave, 8 of 8
  `oversized` briefs cost 3 or more rounds. The harness keeps `size_guard` at `warn`
  because of 62% precision on its calibration corpus (`plan_policy.py:117`); on this
  instance's current work it has been right every time. Same failure mode as the
  2026-09-19 T5 delta: applied, but in a file the leaf never reads.
- **The `Cases` field (delta 1) is used; the `plan-cases` leaf (delta 3) is mis-aimed.**
  Every brief written since carries `Cases`. Check still found unsaid cells in 782, 865
  (stack mode, PR OPEN), 911, 912 (untestable fail-closed lines) and 926 (`stacked-pr`
  records). `plan-cases` ran only on 782, because its `when` keys on `Kind` containing
  `enhancement`; the `bug` briefs about hold/carry behaviour churned as much (865: 3,
  912: 4, 926: 5, 671: 4). A `when` on the `Cases` field is not possible:
  `brief.field` reads a multi-line `Cases` as empty (782 → length 0). Only one
  `plan-cases` run to judge (782: 3 real cells found, at Plan round 4).
- **Rounds to pass** (`loop-telemetry.json` `iterations_to_pass`), patch bundles: 911: 1,
  865: 3, 671: 4, 912: 4, 926: 5, 782: 6. Median 4 (last wave 3); 1 of 6 met the
  "2 or fewer" target. Split closes: 654: 3, 840: 3, 843: 4, 861: 4 — 14 build rounds
  with no patch.
- **Delta 2 (`Supersedes`)**: used in 654, 911, 912, 926. 782's plan reviewer still found
  a tracker-scope change not recorded as superseded (the "single-issue `flow`" line);
  one case, watch.
- **Sandbox GitHub token rejected (401)** in 671 and 861, so the live GitHub check never
  ran; both accepted on offline evidence. Operational, the human's (with #110).
- **Expected repeats, no action:** T5 prior-art row in every patch bundle (pending
  #575 / #586); "tracker record missing" in split children 843, 911, 912, 926 (pending
  #761, 0.61.0); split close confirmations (by design); `size backstop` firings on 671,
  782, 912, 926 (true positives); fitness-to-purpose rows (human-only); plan-advisory
  finding counts 5–8, every brief revised (telemetry). The plan-advisory leaves still
  report `apply-seccomp: … Permission denied` for Bash and work on Read/Grep/Glob — known
  since #526, no new effect.

## Process deltas

Agreed with the human; filed as issues on this repo for the change to be made and
reviewed, not applied in this session.

1. **Put the sizer rule where the planner reads it** —
   `.claude/agents/planner.md:151-153` and the `Ordering note` hint at
   `templates/brief.md.tpl:35`; `docs/INTEGRATION.md:178-184` points at them. Both files
   are template-rendered: expect a three-way merge at the next `copier update`.
   → https://github.com/eduralph/pdca-pdca/issues/123
2. **Run `plan-cases` on every brief** — drop the `when` line from the `plan-cases`
   `[[leaves.plan_advisory]]` row in `pdca.toml` and update its comment and
   `docs/INTEGRATION.md:185-188`. One medium-effort call per brief. Retire with #656.
   → https://github.com/eduralph/pdca-pdca/issues/124

## Follow-ups routed (not process deltas — work handed to an owner)

Prior-art check by issue search first (ARG_MAX, `_remove_added`, merge after, required
status check, gone-branch drop, `Rerun.take`, `counts_into`, Stacks on no-pr,
`size_guard` hold): no match. All filed on eduralph/pdca-harness, Milestone 0.60.0:

1. 782 (§6/§10): `_remove_added` passes every added path to one `git clean` (ARG_MAX at
   ~40k files); the error-path cleanup is untested
   → https://github.com/eduralph/pdca-harness/issues/940
2. 911/912 (§10): a required check so a stacked PR cannot merge before its prerequisite PR
   → https://github.com/eduralph/pdca-harness/issues/941
3. 912 (§6/§10): three drop-recording lines with no test (`integrate.py:1842`,
   `Rerun.take` loop, `flow.py:1781`)
   → https://github.com/eduralph/pdca-harness/issues/942
4. 926 (§6/§10): a `Stacks on` dependent of a no-pr-held bundle is built on the rejected
   branch (`flow.py:1329`)
   → https://github.com/eduralph/pdca-harness/issues/943
5. 926 (§6/§10): `merged.counts_into` vs `on_pr_target` on a record with no `repo`
   → https://github.com/eduralph/pdca-harness/issues/944
6. Sizer evidence (this review and 2026-10-30): 8 of 8 `oversized` briefs cost 3+ rounds;
   asks for an opt-in hold, revisiting #321
   → https://github.com/eduralph/pdca-harness/issues/945

Open Act items (owner: the human; revisit at the next review):

- **Merge order:** #930 (911) after #925 (865); #937 (912) after #930. Until #941 lands,
  enforced by hand.
- **Sandbox token:** renew `~/.config/pdca/sandbox-gh-token` (401 in 671, 861) with Issues
  read/write as well as Contents + Pull requests; pairs with #110.
- **Uncommitted Act state:** the 2026-10-30 entry and its deltas (`templates/brief.md.tpl`,
  `pdca.toml`, `docs/INTEGRATION.md`, `.claude/agents/plan-cases.md`) are still
  uncommitted in this checkout. Commit them with this entry.
- Carried: #110; #630 criterion (b)/(c) call; 653 rebase, re-Check, publish; triage
  rubric should state five buckets explicitly (issue_316 §10).
- Carried, open upstream, no new filing: #556, #575, #586, #641, #656, #671, #692, #706,
  #719, #761, #762–#768, #778, #786–#788, #861–#868.

## How effectiveness will be judged

- Delta 1 (#123): every bundle whose `sizing.json` band is `oversized` has an `Ordering
  note` answer before Do, and no oversized brief is split only after 3+ build rounds.
- Delta 2 (#124): `plan-cases` produces an artifact with findings on every brief; median
  rounds to pass for the wave (this wave: 4; target 2 or fewer); fewer Check iteration
  deltas of the form "a case the brief did not cover".
- #940–#945: closed by a PR, or re-milestoned with a reason.

# Act review — 2026-11-09 — cycles considered: issue_806, issue_853, issue_854, issue_855, issue_864, issue_897, issue_908, issue_916, issue_919, issue_931, issue_934, issue_935, issue_936, issue_976

Twentieth Act review in this checkout (the 0.59.1 maintenance instance). Fourteen bundles,
all `merged-wider`, all Milestone 0.59.1 work. Seven were published as draft PRs on
eduralph/pdca-harness, all targeting `main`: 806 → #906, 864 → #910, 931 → #995,
934 → #978, 935 → #979, 936 → #996, 976 → #997. Seven closed with no patch as `split`:
853 (→ 897, 898), 854 (→ 908, 909), 855 (→ 916, 917), 897 (→ 931, 932), 908 (→ 919, 920),
916 (→ 934, 935, 936), 919 (→ 976, 977). The index lists 150 bundles. Seven more are dated
after the last review (464, 626, 780, 781, 838, 839, 842); they are main-line work, already
reviewed in `../pdca-pdca/process/act-log.md` entry 2026-10-30, and left out here: this
review routes follow-ups only from 0.59-line work (the human's call). **No new instance
delta**, agreed with the human. Twelve follow-ups filed upstream, three evidence comments.

## What the cycles' records exposed

- **Build rounds are high, and splits come late.** `loop-telemetry.json`
  `iterations_to_pass`, patch bundles: 864: 1, 806: 2, 934: 3, 976: 4, 931: 6, 935: 6,
  936: 11. Median 4; 2 of 7 met "2 or fewer". The seven split closes spent 30 rounds with
  no patch (853: 2, 854: 1, 855: 2, 897: 6, 908: 3, 916: 6, 919: 10). The #855 family has
  used 28 rounds so far (855, 916, 934, 935, 936), with #917 still to build.
- **The sizer verdict is still not answered at Plan.** 12 of 14 briefs were `oversized`
  in `sizing.json` (all but 806 and 864); none of the 12 answers the band in its
  `Ordering note`. Same failure as the main instance's 2026-11-09 entry: the rule lives
  in `docs/INTEGRATION.md` §6, and `.claude/agents/planner.md:151-153` still calls
  `oversized` "a prompt to look". Tracked as pdca-pdca#123 (open, not applied).
- **Splits did not make small children.** All seven split children were `oversized` again
  (908, 916, 919, 934, 935, 936, 976), and three were split a second time. 919 was split
  at lineage depth 2, where `split --accept` refuses without `--force`
  (`src/pdca_harness/split.py:298`, `:311`): the human overrode the depth rule on
  purpose. Nothing in the bundle records the override; noted here instead.
- **`plan-cases` ran on 0 of 14 briefs.** Its `[[leaves.plan_advisory]]` row in
  `pdca.toml` has `when = { field = "kind", substring = "enhancement" }`, but
  `templates/brief.md.tpl` has no `Kind` field: 12 of the 14 briefs have no `Kind` line,
  the other two (897, 931) say `bug`. The filter only matches when a planner adds the line
  by chance (in-progress 957 did). This is the fix pdca-pdca#124 already proposes (drop
  the `when`); the cause was added there as evidence.
- **Parent scope dropped in a split (2 cases).** 854's issue "Fix item 2" (gates run in a
  fresh checkout of base + patch) is in neither #908 nor #909. 916's §6 docs point (the
  deny covers only the reviewer, not the C4/T3 gates) is in none of 934/935/936. Two cases
  are not enough for a planner rule; watch it (see below).
- **Uncommitted Act state.** This checkout carries the main instance's 2026-10-30 deltas
  uncommitted (`templates/brief.md.tpl` `Cases` / `Supersedes`, `pdca.toml` `plan-cases`
  row, `docs/INTEGRATION.md` §6, `.claude/agents/plan-cases.md`), plus this instance's own
  `[publisher.checkouts]` / doctor rows for `../pdca-harness-0.59` and the `bashwalker`
  doctor row. Their reasons are in `../pdca-pdca/process/act-log.md` entry 2026-10-30, not
  in this log; this entry is the pointer. `Cases` and `Supersedes` are used: 12 of 14 and
  11 of 14 briefs carry them.
- **Expected repeats, no action:** the T5 prior-art row in every patch bundle (pending
  #575 / #586); fitness-to-purpose rows (human-only by design); split close confirmations
  (by design); `size backstop` firings and the index's "ineffective" flags for 931, 935,
  936, 976 (true positives); plan-advisory finding counts 5–10, every brief revised
  (telemetry).

## Process deltas

- **No new instance delta** (agreed with the human). The two recurring Plan-side gaps
  above are already tracked as pdca-pdca#123 (sizer rule into `planner.md`) and #124
  (`plan-cases` on every brief); both stay scheduled for later. Evidence from this wave
  added: https://github.com/eduralph/pdca-pdca/issues/123#issuecomment-7256854062 and
  https://github.com/eduralph/pdca-pdca/issues/124#issuecomment-7256853836
- Considered and not taken: a split rule in `.claude/agents/planner.md` (split section,
  ~:145-230) requiring every parent issue item and open §6/§10 item to go to a child or a
  "dropped / filed as #N" line in `split-proposal.md`. Two cases; kept as a watch item.

## Follow-ups routed (not process deltas — work handed to an owner)

Only from 0.59-line bundles. Prior-art check by issue search first (stack hold line, fork
release note, `$HOME` deny, C4/T3 deny scope, ANSI / `_sandbox_refusal`, `failIfUnavailable`
wording, `_linked_out`, `allowRead` vs Read denies, lane lock hold, rollback backup,
`PDCA_DO_OUTPUT` comment, custom family): one partial match (#982). All on
eduralph/pdca-harness, labelled `needs-triage`, no milestone (the human places them):

1. 806: the "is held" line should name `wave_mode = "stack"` (`merge.py:885-890`)
   → https://github.com/eduralph/pdca-harness/issues/998
2. 806: the fork-PR note in the release notes, and the own-repo refusal in the marker
   comment's stop list (`merge.py:849-850`) → https://github.com/eduralph/pdca-harness/issues/999
3. 855: deny reads on all of `$HOME` with `allowRead` carve-outs, after #916
   → https://github.com/eduralph/pdca-harness/issues/1000
4. 916: docs 05 should say the deny covers only the reviewer, not the C4/T3 gates (#711)
   → https://github.com/eduralph/pdca-harness/issues/1001
5. 934: a refusal check that matches nothing must surface the raw vendor output
   → https://github.com/eduralph/pdca-harness/issues/1002
6. 934: `_sandbox_refusal` misses ANSI-coloured stderr-only refusals (`leaves.py:4177-4181`)
   → https://github.com/eduralph/pdca-harness/issues/1003
7. 934: Check-site sandbox-empty text claims a `failIfUnavailable` seed
   (`leaves.py:3492-3494`, `assemble.py:191-192`) → https://github.com/eduralph/pdca-harness/issues/1004
8. 935: `_linked_out` denies broad symlink targets whole (`leaves.py:3307`)
   → https://github.com/eduralph/pdca-harness/issues/1005
9. 936: `allowRead` carry-over ignores Read-tool denies (`leaves.py:3739`)
   → https://github.com/eduralph/pdca-harness/issues/1006
10. 936: custom / other / generic family handling for Check leaves — added to the existing
    issue as evidence → https://github.com/eduralph/pdca-harness/issues/982#issuecomment-7256853545
11. 976: recheck the later-beat hold after the lane lock (`leaves.py:2404`, `:2428`, `:3076`)
    → https://github.com/eduralph/pdca-harness/issues/1007
12. 976: name the backup when copy-in rollback fails (`leaves.py:2800`, `:2881`, `:3192`)
    → https://github.com/eduralph/pdca-harness/issues/1008
13. 976: stale codex-builder comment at `template/pdca.toml.jinja:507-511`
    → https://github.com/eduralph/pdca-harness/issues/1009

Not filed: 855's two #917 items (posture label "named-minimum deny", per-leaf
`posture_reason`) are already in #917's brief (`results/issue_917/brief.md`).

Open Act items (owner: the human; revisit at the next review):

- **854 Fix item 2** (gates run in a fresh checkout of base + patch): not in #908 or #909;
  scheduled for later by the human. #854 is still open upstream and is its record.
- **#806 backport** to `release/0.59` as a separate publish (806's brief ordering note).
- **Split scope loss:** watch for a third case of a parent item reaching no child, then
  propose the planner rule above.
- **Forced depth-2 splits:** count them; 919 is the first.
- **Uncommitted Act state:** commit the files listed above with this entry.
- Carried, open upstream, no new filing: #575, #586, #641, #656, #706, #719, #761, #945.

## How effectiveness will be judged

- #123 / #124 (when applied): every `oversized` brief, child or original, answers the
  band before Do; `plan-cases` leaves an artifact on every brief; median rounds to pass
  for the wave (this wave: 4; target 2 or fewer); rounds spent in split closes (this
  wave: 30).
- #998–#1009 and the #982 evidence: closed by a PR, or placed on a milestone with a reason.

# Act review — 2026-11-12 — cycles considered: issue_893, issue_894, issue_921, issue_922, issue_923

Twenty-first Act review. Five bundles, all `merged-wider`, signed off 2026-11-12 and
published as draft PRs on eduralph/pdca-harness (893 → #952, 894 → #966, 921 → #967,
922 → #975, 923 → #983). All five are split children: 893 and 894 of #654, 921, 922 and
923 of #840. The index lists 150 bundles; the other 145 were handled at earlier reviews.
**No new instance delta**: the one candidate is already tracked upstream (#719). Nine
follow-ups filed upstream.

## What the cycles' records exposed

- **Rounds to pass went up again.** `loop-telemetry.json` `iterations_to_pass`: 893: 5,
  894: 8, 921: 8, 922: 9, 923: 11. Median 8 (2026-11-09 wave: 4; 2026-10-30: 3). None met
  the "2 or fewer" target. Patches 68–301 KB (`size-signal.json`); 894 was re-planned
  after 7 rounds, 922 and 923 twice each.
- **Splitting did not give small slices.** The #840 family used about 31 build rounds
  (840: 3, then 921: 8, 922: 9, 923: 11). Most rounds were again a case the brief did not
  cover (iteration deltas in `iteration-v*/SUMMARY.md`).
- **`plan-cases` ran on 893, 921, 922, 923** (`Kind: enhancement`) and these still took
  5–11 rounds; 894 (`bug`) did not get it. Last review's deltas #123 (sizer rule into
  `planner.md`) and #124 (`plan-cases` on every brief) are still OPEN, not applied, so
  they cannot be judged yet. No third Plan-side change on top of them.
- **The human's size rule is unwritten.** From round 5 on, the iteration deltas of 894,
  921 and 923 say "keep iterating until production code logic goes beyond 150 KB; tests
  don't count". The backstop (`pdca.toml:401-406`, `patch_kb = 125`, total bytes) fired
  and was overridden every time. This is upstream #719 (logic-vs-test size, convergence);
  the human confirmed it is already filed. Evidence from this wave added:
  https://github.com/eduralph/pdca-harness/issues/719#issuecomment-7248451527
- **Expected repeats, no action:** T5 prior-art row in every bundle (pending #575 /
  #586); fitness-to-purpose rows (human-only); plan-advisory finding counts 4–18, every
  brief revised (telemetry); `size backstop` "ineffective" flags for 893, 921, 922, 923
  (true positives, overridden on purpose — see #719).

## Process deltas

None new. Candidate "write the 150 KB production-logic rule down" → already tracked as
upstream https://github.com/eduralph/pdca-harness/issues/719 (evidence added above).
#123 and #124 (2026-11-09) stay open; apply them before the next review.

## Follow-ups routed (not process deltas — work handed to an owner)

§6/§10 items accepted at sign-off; none was filed or taken by a sibling brief (checked:
922's brief has no `stops_rebuilds` / verifier item, 923's none on blank review states).
All on eduralph/pdca-harness, Milestone 0.60.0:

1. 921: the verifier can check a newer commit than Do built (`remark_round.py:654`,
   `gates.py:604`, `:630`) → https://github.com/eduralph/pdca-harness/issues/984
2. 921: `stops_rebuilds` set for every live-round `WorktreeError` (`gates.py:389-396`)
   → https://github.com/eduralph/pdca-harness/issues/985
3. 921: gate-read worktree refusal says "re-run" at AWAITING_SIGNOFF (`worktree.py:89`,
   `:108`) → https://github.com/eduralph/pdca-harness/issues/986
4. 922: blank or unrecognised review state ignored (`merge.py:691`, `:734`)
   → https://github.com/eduralph/pdca-harness/issues/987
5. 923: round's PR merged into another repo releases dependents (`merge.py:1583`,
   `merged.py:144`) → https://github.com/eduralph/pdca-harness/issues/988
6. 923: reply de-dup untested with the earlier reply on page two (`merge.py:1074`)
   → https://github.com/eduralph/pdca-harness/issues/989
7. 923: `ended` entry's head trusted without host check (`merged.py:121-150`) — scope
   decision for the maintainer → https://github.com/eduralph/pdca-harness/issues/990
8. 894: line break in a Git path splits the refusal (`integrate.py:1909`, `:2254`)
   → https://github.com/eduralph/pdca-harness/issues/991
9. 893: "loses no bundle's work" is wrong for an out-of-batch prerequisite
   (`integrate.py:1879-1885`) → https://github.com/eduralph/pdca-harness/issues/992

Open Act items (owner: the human; revisit at the next review):

- **Apply #123 and #124** before the next wave is planned, so they can be judged.
- **Uncommitted Act state:** the 2026-10-30 and 2026-11-09 entries and their files are
  still uncommitted in this checkout; commit them with this entry.
- Carried from 2026-11-09: merge order #930 after #925, #937 after #930 (until #941);
  sandbox token renewal (#110); #630 criterion (b)/(c); 653 rebase; triage rubric buckets.
- Carried, open upstream, no new filing: #556, #575, #586, #641, #656, #671, #706, #719,
  #761, #940–#945.

## How effectiveness will be judged

- #719: when it lands, the backstop stops firing on slices the human keeps whole (fewer
  overrides); until then, count overrides per wave.
- #123 / #124: as stated in the 2026-11-09 entry (target median 2 or fewer rounds).
- #984–#992: closed by a PR, or re-milestoned with a reason.

# Act review — 2026-12-05 — cycles considered: issue_917, issue_920, issue_932, issue_950, issue_977, issue_1029, issue_1030, issue_1052, issue_1053, issue_1054

Twenty-second Act review (held 2026-12-08 against the index frozen 2026-12-05). Ten
bundles, all `merged-wider`. Eight have draft PRs on eduralph/pdca-harness: 917 → #1034,
920 → #1051, 932 → #1021, 950 → #1022, 1029 → #1039, 1052 → #1062, 1053 → #1063,
1054 → #1065. 977 and 1030 are split closes (children 1029, then 1052/1053/1054 with
1031/1032 still in Plan). The index lists 174 bundles; the rest were handled at earlier
reviews. **No instance delta.** One process delta goes upstream as an evidence comment on
#636. 22 issues filed upstream.

## What the cycles' records exposed

- **A test that fails on main reddened T3 in 6 of 10 cycles** (917, 977 v3–v5, 1029,
  1052, 1053, 1054): `test_publisher_git_check_asks_with_the_environment_the_leaf_gets`.
  It is at `template/tests/test_leaf_workspace_admission.py:1431` on main `0304352` and
  is cited as `:1462` in the patched trees. It is a `PATH` mismatch that also fails on
  the base. 917's sign-off asked for it to be filed (§10 B.2). Nobody filed it, and it
  then recurred in five more cycles.
- **It cost 1053 two wasted rounds and a false backstop.** The patch is 13 KB and the
  sizer said `ok`, yet it took 4 rounds. Rounds 2 and 3 were auto-iterated only for the
  reviewer's T3 NEEDS-HUMAN row. That row is about the advisory `T3-suite` row
  (`pdca.toml:1440`, `gating = false`) and is phrased as a decision for the human
  (`results/issue_1053/iteration-v2/SUMMARY.md`, `iteration-v3/SUMMARY.md`). The size
  backstop then fired as a false positive.
- **Follow-ups accepted at sign-off are still not filed. This is the third review in a
  row** (2026-11-09: #998–#1009; 2026-11-12: #984–#992). This wave: about 20 §10
  "Follow-up" lines, plus two §6 rows on 950 (C5, T5) cleared with no record. None had a
  tracker issue.
- **920's telemetry is wrong.** `results/issue_920/loop-telemetry.json` has 60 attempt
  records, 51 of them a duplicate `n=2`, for 9 `iteration-v*` rounds. So
  `iterations_to_pass` reads 60. Cause not established.
- **A host problem on this machine:** `test_leaf_sandbox_install.py:1299` (installed-bwrap
  trust check) fails on the base in local reruns of 917, 1052, 1053 and 1054, because
  the sandbox-bin copy is not owned by root.
- **Rounds to pass:** 917: 6, 932: 4, 950: 4, 1029: 3, 1052: 6, 1053: 4, 1054: 4. Median
  4 without 920 (2026-11-12 wave: 8). Two of 1053's four rounds were the PATH artefact
  above. #123 / #124 are still OPEN, so they cannot be judged yet.
- **Expected repeats, no action:** T5 / C1 prior-art rows (pending #575 / #586);
  fitness-to-purpose rows (only the human decides these); plan-advisory counts 4–7, every
  brief revised (telemetry); the plan reviewer missing `notes.json` / `sources/` on 1052
  (#761); split-close confirmations on 977 and 1030 (by design); size backstop on 950
  (a true positive, overridden on purpose, #719).

## Process deltas

1. **File follow-ups at publish, not at Act.** At publish, turn every §10 line that
   starts with `Follow-up` into a tracker issue, cross-linked to the parent issue and the
   PR, and record the numbers in `publish.json`. Act then checks them and does not file
   them. This is harness machinery (publish leaf / `publish.py`), so it goes upstream.
   Evidence and proposal posted on the existing issue #636:
   https://github.com/eduralph/pdca-harness/issues/636#issuecomment-7499041481
   No local change.

No instance delta (`pdca.toml`, ruleset, agents): the recurring signals all trace to
harness code or harness tests.

## Follow-ups routed (not process deltas — work handed to an owner)

Filed on eduralph/pdca-harness. A and B are on Milestone 0.59.1, because they redden or
waste rounds on every current 0.59.1 child. All others are on Milestone 0.60.0.

Recurring / process-adjacent:

- A. A test that fails on main reddens T3 in every cycle (`test_leaf_workspace_admission.py:1431`)
  → https://github.com/eduralph/pdca-harness/issues/1066
- B. Auto-iterate rebuilds for a reviewer T3 row about a non-gating, base-failing failure
  (1053) → https://github.com/eduralph/pdca-harness/issues/1067
- D. 920 loop telemetry: 51 duplicate `n=2` attempts → https://github.com/eduralph/pdca-harness/issues/1068

Sign-off follow-ups (§10 / cleared §6):

- 917 B.3: plan-advisory runner hardening (env refusal + argv screen, `leaves.py:6023`)
  → https://github.com/eduralph/pdca-harness/issues/1069
- 920: set-id bit lost on put-back → https://github.com/eduralph/pdca-harness/issues/1070
- 920: Ctrl-C during rollback leaves `sources/` missing → https://github.com/eduralph/pdca-harness/issues/1071
- 920: socket in an audited entry refuses Do → https://github.com/eduralph/pdca-harness/issues/1072
- 932: gitlink missing from the publisher copy's diff → https://github.com/eduralph/pdca-harness/issues/1073
- 932: `--ref-format=files` for Git 3.0 → https://github.com/eduralph/pdca-harness/issues/1074
- 932: whole object store copied per publish (`--shared`?) → https://github.com/eduralph/pdca-harness/issues/1075
- 932: `sweep` imports all of `leaves` → https://github.com/eduralph/pdca-harness/issues/1076
- 932: sweep can delete a running publisher's copy → https://github.com/eduralph/pdca-harness/issues/1077
- 932: native Windows evidence for the publisher copy → https://github.com/eduralph/pdca-harness/issues/1078
- 950 §6 C5: replaceable managed PATH dir still trusted → https://github.com/eduralph/pdca-harness/issues/1079
- 950 §6 T5: installer rollback disturbs host state (+ `create=True` in `test_doctor.py:344`)
  → https://github.com/eduralph/pdca-harness/issues/1080
- 1029: linked-worktree target falsely refused → https://github.com/eduralph/pdca-harness/issues/1081
- 1029: lane accepts a target under `cfg.root`, contrary to docs 04 → https://github.com/eduralph/pdca-harness/issues/1082
- 1029: empty link file read as tampering → https://github.com/eduralph/pdca-harness/issues/1083
- 1052: `config.worktree` refusal missing on overflow / pre-push trees → https://github.com/eduralph/pdca-harness/issues/1084
- 1052: GNU `env -S --` / `--split-string=` shebang forms → https://github.com/eduralph/pdca-harness/issues/1085
- 1052: headless Do with wrapper exit 0 before the probe (+ docs 04/07 over-claim)
  → https://github.com/eduralph/pdca-harness/issues/1086
- 1054: non-claude `cwd_discovery` builder not granted the bundle (check against #1032)
  → https://github.com/eduralph/pdca-harness/issues/1087

Not filed:

- 917 B.1 (macOS gate for the bwrap/socat doctor rows) is #1053, already built.
- 1053's §10 item is B above.

Open Act items (owner: the human; revisit at the next review):

- **Host bwrap ownership:** re-run `sudo make sandbox-install` from
  `../pdca-harness/template` so the sandbox-bin copy is owned by root. That clears the
  local `test_leaf_sandbox_install.py:1299` failure. The new, uncommitted
  `claude-builder-sandbox-start` doctor check (`pdca.toml`) probes the same host.
- **Apply #123 and #124.** Still open after two reviews.
- **Uncommitted Act state:** commit this entry with `process/act-ledger.json` and the
  `pdca.toml` doctor checks when you commit the 1031/1032 work.
- Carried, open upstream, no new filing: #575, #586, #636, #641, #719, #761, #984–#992,
  #998–#1009.

## How effectiveness will be judged

- #1066: T3 is not red on this test in the next wave. Count bundles whose T3 row cites
  `test_leaf_workspace_admission`.
- #1067: no auto-iterate round whose only reason is a non-gating row.
- #636 delta: at the next review, the §10 follow-ups already have issue numbers in
  `publish.json`, and Act files zero of them by hand.
- #1068: `iterations_to_pass` equals the number of `iteration-v*` archives + 1 in every
  bundle.

# Act review — 2026-12-09 — cycles considered: issue_893, issue_894, issue_1031, issue_1032, issue_1098, issue_1099

Twenty-third Act review (held 2026-12-10 against the index frozen 2026-12-09). Six
bundles, all `merged-wider`. Draft PRs on eduralph/pdca-harness: 1031 → #1096,
1098 → #1103, 1099 → #1104. 1032 is a split close (children 1098, 1099). 893 and 894
are re-frozen sign-offs of bundles whose PRs (#952, #966) had already merged; they were
first reviewed 2026-11-12. The index lists 178 bundles; the rest were handled at earlier
reviews. **No process delta.** 13 issues filed upstream and one root-cause comment.

## What the cycles' records exposed

- **#1066 (T3 red on `test_publisher_git_check_asks_with_the_environment_the_leaf_gets`)
  recurred in all 5 patch cycles** (1031, 1098, 1099, 893, 894). #1066 is still OPEN
  (Milestone 0.60.0), so its effectiveness cannot be judged yet. 1099's build-notes
  found the root cause: `_publisher_gits` resolves `git` without the sandbox-bin directory
  that `_with_sandbox_bin` puts first on `PATH`. Posted on #1066 (link below).
- **Sign-off follow-ups are still not filed at publish. This is the fourth review in a
  row.** No `publish.json` in this wave has a follow-up field, and there are 14 §10
  follow-up lines. The 2026-12-05 delta is tracked upstream as #636 and #1095 (OPEN), so
  it has not landed. No new delta; Act filed them by hand again.
- **Split-child briefs went stale against their siblings** (1031, 1032, 1099): `path:line`
  citations from before the sibling folded, and a verify base naming #1030 after it had
  been split. 1098 and 1099 had no `sources/` for the plan reviewer. Each brief was
  revised (plan advisory 5–8 findings). Already tracked upstream: #761, #1093, #1094.
- **The index flags the 2026-09-28 "leaf produced no usable verdict" delta as
  ineffective (recurred in 1099). The flag is wrong: same signal key, different cause.**
  The 09-28 delta fixed the plan-reviewer producing no artifact. 1099's Check reviewer
  (codex) ended with a `cyber_policy` provider-policy refusal, which the driver labelled
  "substantive — needs a human" (`results/issue_1099/check-review.md`). The harness has
  no reviewer fallback family. Filed upstream (A below).
- **The "host bwrap trust failure" (`template/tests/test_leaf_sandbox_install.py:1299`,
  `test_real_installed_copy_nests`) is not a host problem. The 2026-12-05 entry got this
  wrong.** It appears only in the codex **reviewer's** reruns (1031, 1098, 893, 894), inside
  its own sandbox, where nested `bwrap --unshare-user` cannot start
  (`results/issue_1031/build-notes.md:139-142`). No Do leg fails it. On this host the copy
  is root-owned (`/usr/local/lib/pdca-harness/sandbox-bin/bwrap`), and the module passes:
  59 tests OK on harness main `f2a472e`, 2026-12-10. The cell's skip guard checks only
  that the copy exists. So every reviewer adds a false T3 NEEDS-HUMAN row. This is a
  harness test defect, filed as #1117.
- **Rounds to pass:** 1031: 3, 1098: 3, 1099: 3; 1032 took 4 rounds before its split.
  Median 3 (2026-12-05: 4).
- **Expected repeats, no action:** C1 / T5 prior-art rows (pending #575); fitness-to-purpose
  rows (only the human decides these); a split-close confirmation on 1032 (by design);
  size backstop "oversized" estimates on 893 / 894 (#719).

## Process deltas

None. No instance delta (`pdca.toml`, ruleset, agents): every recurring signal traces to
harness code that is already tracked upstream (#636 / #1095, #761 / #1093 / #1094,
#1066) or is newly filed below.

Considered and not taken: moving `[leaves.reviewer]` (`pdca.toml:352`) off `codex`
because of the 1099 refusal. One bundle is not enough evidence. Revisit if A recurs
before it lands.

## Follow-ups routed (not process deltas — work handed to an owner)

Filed on eduralph/pdca-harness, all on Milestone 0.61.0:

- A. 1099: a codex `cyber_policy` refusal is classed "needs a human"; needs a
  provider-refusal class plus retry or fallback → https://github.com/eduralph/pdca-harness/issues/1105
- 1031 C.3: codex argv screen misses `--approve-for-me`, `-c projects…trust_level`, and
  `-s` before `exec` → https://github.com/eduralph/pdca-harness/issues/1106
- 1031 C.5: `families._unquoted` `\U` decode → `ValueError` aborts Do
  → https://github.com/eduralph/pdca-harness/issues/1107
- 1098: gemini test dumps the whole runner env into gate logs; docs test passes on an
  HTML-commented section → https://github.com/eduralph/pdca-harness/issues/1108
- 893: three missing test pins (leg ix undo, git-step-failed drop, #626 "after" sentence)
  → https://github.com/eduralph/pdca-harness/issues/1109
- 893 → 894: stacked-PR topology (main reverts W) silently drops W's work
  → https://github.com/eduralph/pdca-harness/issues/1110
- 894 C5: a fatal `cat-file -e` cut-point read fails open → https://github.com/eduralph/pdca-harness/issues/1111
- 894 T5: refresh reads grow with a path's directory history → https://github.com/eduralph/pdca-harness/issues/1112
- 894: stale `cut_from` after a rebase gives a refusal that sticks (rule change; needs Plan)
  → https://github.com/eduralph/pdca-harness/issues/1113
- 894: main making a bundle-created file executable drops every refresh
  → https://github.com/eduralph/pdca-harness/issues/1114
- 894: `_COUNTED` still counts closing lines → https://github.com/eduralph/pdca-harness/issues/1115
- 894 P3 docs: documented limits omit "adds" → https://github.com/eduralph/pdca-harness/issues/1116
- 1031 / 1098 / 893 / 894 reviewer T3: `test_real_installed_copy_nests` skips only when the
  copy is missing, so it fails inside the reviewer sandbox (no nested userns)
  → https://github.com/eduralph/pdca-harness/issues/1117
- Root cause posted on #1066: https://github.com/eduralph/pdca-harness/issues/1066#issuecomment-7569262738

Not filed:

- 894's gate-host follow-up (T3 `PATH` mismatch) is #1066.
- 1031's TMPDIR follow-up was already filed as #1101.

Open Act items (owner: the human; revisit at the next review):

- **Host bwrap ownership: CLOSED, no action.** The 2026-12-05 item ("re-run `sudo make
  sandbox-install`") rested on a misreading (see above). The install is correct. The
  target lives only in the harness template's Makefile (`../pdca-harness/template/Makefile:77`),
  not in this instance's, so it would not run from here anyway.
- **893 / 894 `publish.json` has an empty `pr_url`** even though #952 / #966 merged (a
  re-frozen sign-off over a published bundle). Check whether this is the re-signoff path
  or a publish defect; file it if it recurs.
- **Apply #123 and #124 (eduralph/pdca-pdca: planner answers an oversized sizer band;
  plan-cases on every brief).** Still OPEN after three reviews. Rounds-to-pass cannot be
  judged against them until they land.
- **Design item, raised by the human at this review: ship pdca-harness as an installable
  package by default, with rendering kept as an explicit eject.** This needs a proposal
  outside the PDCA cycle, not a brief. Owner: the human, with a proposal to follow. Filed
  → https://github.com/eduralph/pdca-harness/issues/1118
- Carried, open upstream, no new filing: #575, #586, #636, #719, #761, #1066–#1068,
  #1093–#1095, #1102.

(Upstream filing count: 13 issues, #1105–#1117.)

## How effectiveness will be judged

- #1066: once it lands, no bundle's T3 row cites `test_leaf_workspace_admission`.
- #636 / #1095: once they land, `publish.json` carries follow-up issue numbers and Act
  files none by hand.
- #1105: no §6 "no usable verdict" row whose `check-review.error.log` shows a provider
  refusal.
- #1117: no reviewer T3 row cites `test_leaf_sandbox_install`.
- #761 / #1093: split-child plan advisories stop reporting stale sibling citations and
  missing `sources/`.

# Act review — 2026-12-10 — cycles considered: issue_918, issue_1038, issue_1060, issue_1066, issue_1089

Twenty-fourth Act review (held 2026-12-11 against the index frozen 2026-12-10). Five
bundles, all `merged-wider`. Draft PRs on eduralph/pdca-harness (all still draft/OPEN):
1060 → #1121, 1066 → #1122, 1089 → #1123, 918 → #1124, 1038 → #1125. The index lists 183
bundles; the other 178 were handled at earlier reviews. **No process delta.** Seven issues
filed upstream and one comment.

## What the cycles' records exposed

- **A codex reviewer failed with no verdict again, and the bundle does not record why.**
  1089's Check reviewer (codex) exited 1. `results/issue_1089/check-review.error.log`
  holds only `Reading prompt from stdin...` plus memory telemetry. 1099's log has no cause
  either; the `cyber_policy` diagnosis behind #1105 came from reading the session. That is
  2 codex reviewer failures with no verdict in about 11 patch bundles across two reviews.
  Cause: on `rc != 0`, `_invoke` writes only the stderr tail and telemetry to
  `*.error.log` (`../pdca-harness/template/src/pdca_harness/leaves.py:893-905`, main
  `f2a472e`). The codex `--json` stream's error event is dropped. #1105 cannot classify a
  refusal it never sees. Filed as #1126 (below).
- **Sign-off follow-ups are still not filed at publish. This is the fifth review in a
  row.** No `publish.json` in this wave has a follow-up field. There are 7 §10 follow-ups:
  one each from 1038, 1060 and 1089, and four from 918. #636 and #1095 are still OPEN.
  Act filed six of them by hand (the human later declined one, #1131). The seventh is a host check, not a code change; it is
  kept as an open Act item.
- **The same two false T3 failures appear in 1060 and 918.** One is the publisher `PATH`
  mismatch (#1066). The other is `template/tests/test_leaf_sandbox_install.py:1299`
  (#1117). The 1066 cycle produced the #1066 fix, but #1122 is still a draft and the issue
  is still OPEN. Effectiveness cannot be judged until it merges.
- **Rounds to pass:** 1066: 0, 1089: 2, 1060: 3, 1038: 4, 918: 5. Median 3 (2026-12-09:
  3). 918 was sized "watch" (score 3) and took 5 rounds, a sizer under-estimate. 1038 was
  sized "oversized" and took 4. Both are already covered by #719 and instance #123; no new
  item.
- **Expected repeats, no action:** T5 / C1 prior-art rows (pending #575), fitness-to-purpose
  rows (only the human decides these), and plan-advisory benefit lines. All 5 briefs were
  revised (4–7 findings). 1060's advisory found an incomplete list of tests to update,
  which would have gone red at Do.

## Process deltas

None, agreed with the human. Revisited and not taken: moving `[leaves.reviewer]`
(`pdca.toml:352`) off `codex`. The 2026-12-09 entry said to revisit this if the reviewer
failure recurred. It has, but 1089's cause is unknown. Decision: capture the cause first
(#1126), then decide on evidence. Revisit at the next review if a third codex reviewer
failure occurs.

## Follow-ups routed (not process deltas — work handed to an owner)

Filed on eduralph/pdca-harness, all on Milestone 0.61.0:

- 1089 / 1099: a failed stream-family leaf's `*.error.log` omits the stream's error event.
  This is a prerequisite for #1105 → https://github.com/eduralph/pdca-harness/issues/1126
  (comment linking it on #1105: https://github.com/eduralph/pdca-harness/issues/1105#issuecomment-7607707179)
- 1038: flow publishes the sibling a refused forging Do named as changed
  → https://github.com/eduralph/pdca-harness/issues/1127
- 1060: the carry hold for a re-gate that reached no verdict gives the wrong "open" hint
  → https://github.com/eduralph/pdca-harness/issues/1128
- 1089: the strict inode check refuses Do on a concurrent remove-then-add of `worktrees/`.
  This is a design trade-off against #1029's contract
  → https://github.com/eduralph/pdca-harness/issues/1129
- 918: unify `_sizer_audit` / `_audit_bundle` / `_audit_known`
  → https://github.com/eduralph/pdca-harness/issues/1130
- 918: backport to `release/0.59` → https://github.com/eduralph/pdca-harness/issues/1131.
  **Closed as not planned on the same day: the human decided no backport is needed.**
- 918: a "do not trust" marker for a bundle left COMPLETE on a reopen-denied host
  → https://github.com/eduralph/pdca-harness/issues/1132

Open Act items (owner: the human; revisit at the next review):

- **918: confirm a clean full T3 run on the publish host once #1066 (#1122) merges.** This
  is not a code change, so it was not filed.
- **Codex reviewer:** if another reviewer fails with no verdict before #1126 lands, re-open
  the family question (`pdca.toml:352`).
- Carried from 2026-12-09, unchanged: the empty `pr_url` in 893 / 894 `publish.json`
  (no new re-frozen bundle this wave, so no new evidence); applying instance #123 / #124
  (still OPEN); the design item #1118 (owner: the human).
- Carried, open upstream, no new filing: #575, #636, #719, #761, #1066, #1093–#1095,
  #1105, #1117.

(Upstream filing count: 7 issues, #1126–#1132. #1131 was closed as not planned, so 6 remain open.)

## How effectiveness will be judged

- #1126: the next codex reviewer failure's `check-review.error.log` names its cause (a
  refusal class, an error message, or a usage limit).
- #1066 (once #1122 merges): no bundle's T3 row cites the publisher `PATH` assertion.
- #1117: no reviewer T3 row cites `test_leaf_sandbox_install`.
- #636 / #1095: `publish.json` carries follow-up issue numbers and Act files none by hand.

# Act review — 2026-12-13 — cycles considered: issue_1040, issue_1138, issue_1139, issue_1148, issue_1149

Twenty-fifth Act review. Five bundles, all `merged-wider`. PRs on eduralph/pdca-harness:
1040 → #1147 (merged), 1138 → #1153 (merged), 1139 → #1154 (merged), 1148 → #1178 (draft),
1149 → #1179 (draft). The index lists 188 bundles; the other 183 were handled at earlier
reviews. **No process delta.** Three issues filed upstream and one comment.

## What the cycles' records exposed

- **#1066 worked.** #1122 is merged, and none of the 5 bundles cites the publisher `PATH`
  assertion. That open item from 2026-12-10 is closed.
- **No codex reviewer failure this wave.** None of the bundles has a `*.error.log`. The open
  item "re-open the reviewer family question (`pdca.toml:352`)" did not trigger.
- **The plan advisory can't check a brief's C4 red-leg argument when the argument depends on
  this instance's `engine/scripts/run-verify.sh` (1138, 1139).** Both briefs base Falsifiability
  on the instance gate's PROD/TESTS classification and its red-leg `--exclude`. The plan
  reviewer sees only `$PDCA_TARGET`, where that file is the 94-line template skeleton
  (`template/engine/scripts/run-verify.sh:91-94`, `exit 1`). Both reviews raised it as
  NEEDS-HUMAN, and the human judged the red leg by hand at sign-off. What the leaf can read is
  set by the harness, so this was filed upstream as #1180 (below).
- **1148's size backstop fired on a 2 KB patch.** The sizer scored it "ok" (0). It took 4
  rounds because of a C3 scope dispute: Do added a render test the brief had excluded. Size
  was not the cause, so the "split" advice was wrong. #719, #1151 and #1152 already cover
  this; 1148 was added as evidence on #719.
- **Sign-off follow-ups are still not filed at publish (sixth review in a row).** No
  `publish.json` has a follow-up field, and #1095 is still OPEN. This time the human had
  already filed the 1040 and 1138 follow-ups (#1175, #1157–#1173). Act filed the two 1149
  follow-ups.
- **Rounds to pass:** 1138: 0, 1139: 1, 1149: 2, 1040: 3, 1148: 4. Median 2
  (2026-12-10: 3). 1040 was sized "oversized" (score 6) and was 142 KB, a correct estimate.
- **Expected repeats, no action:** T5 / C1 prior-art rows (#575), fitness-to-purpose rows
  (only the human decides these), plan-advisory benefit lines (3–9 findings, every brief
  revised), and 1148's docs-only C4 "unverifiable" row (by design). `test_leaf_sandbox_install`
  (#1117) still appears in 1040, 1138 and 1149, but the reviewer now marks it as a baseline
  host fault with T3 PASS, so it no longer produces a false failure. Still noise until #1117
  lands.

## Process deltas

None, agreed with the human. A local planner-skill delta for item 3 was considered and not
taken: the gap is in the harness's leaf inputs, so it was routed upstream.

## Follow-ups routed (not process deltas — work handed to an owner)

Filed on eduralph/pdca-harness, all on Milestone 0.61.0:

- 1138 / 1139: the plan advisory can't check a C4 red-leg argument that depends on the
  instance's `run-verify.sh` → https://github.com/eduralph/pdca-harness/issues/1180
- 1149: doctor's secret-guard hints still insert the raw git-directory path
  (`doctor.py:870`) → https://github.com/eduralph/pdca-harness/issues/1181
- 1149: doctor doesn't check a reference `core.hooksPath` that has an embedded newline,
  which guard v11 refuses → https://github.com/eduralph/pdca-harness/issues/1182
- 1148 added as evidence on #719:
  https://github.com/eduralph/pdca-harness/issues/719#issuecomment-7674983924

Open Act items (owner: the human; revisit at the next review):

- **918: confirm a clean full T3 run on the publish host.** #1122 has now merged, so this can
  be done.
- **Codex reviewer:** if a reviewer fails with no verdict before #1126 lands, re-open the
  family question (`pdca.toml:352`).
- Carried from earlier reviews, unchanged: the empty `pr_url` in 893 / 894; instance #123 /
  #124; the design item #1118.
- Carried, open upstream, no new filing: #575, #636, #719, #761, #1093–#1095, #1105, #1117,
  #1126–#1130, #1132.

## How effectiveness will be judged

- #1180: no plan-advisory NEEDS-HUMAN row says the instance's `run-verify.sh` is missing from
  the target.
- #1117: no reviewer T3 row cites `test_leaf_sandbox_install`.
- #636 / #1095: `publish.json` carries follow-up issue numbers, and neither Act nor the human
  files any by hand.
- #719: the size backstop does not fire on a small patch whose rounds come from scope
  disputes.

# Act review — 2026-12-15 — cycles considered: issue_1043, issue_1059, issue_1076, issue_1118, issue_1127, issue_1181, issue_1182, issue_1195, issue_1196, issue_1197, issue_1200, issue_1201

Twenty-sixth Act review (held 2026-12-17 against the index frozen 2026-12-15). Twelve
bundles, all `merged-wider`. Two are split closes with no patch: 1059 and 1118. PRs on
eduralph/pdca-harness: 1043 → #1192 (merged), 1127 → #1187 (merged), 1181 → #1188
(merged), 1182 → #1189 (merged), 1076 → #1204 (draft), 1195 → #1203 (open), 1196 → #1205
(open), 1197 → #1208 (draft), 1200 → #1206 (open), 1201 → #1209 (draft). The index lists
200 bundles; the other 188 were handled at earlier reviews. **No process delta.** Seven
issues filed upstream and one comment.

## What the cycles' records exposed

- **The size backstop flags patches that only move code (1196, 1197).** Both are verbatim
  moves out of `leaves.py`: 1196 moves 1,336 lines (180 KB) and 1197 is 230 KB. Both
  passed in 0 rounds, yet each raised "behaving oversized → iterate-plan" in §6, and the
  human accepted it anyway. 1043 shows the backstop working as intended: estimated
  oversized (score 6), 147 KB, 4 rounds. The human said this is already known upstream
  under #719, so no new filing.
- **The same boundary test was hand-written three times (1195, 1196, 1197).** Each child
  of the #1059 / #505 `leaves.py` split wrote its own "never imports `leaves`" check.
  1197's adversary showed that the copy misses 6 of 7 lazy-import forms. It also showed
  that `do_safety` and `publisher_confine` still reach `leaves` at run time through
  `publish`. Both points were filed upstream (below).
- **Sign-off follow-ups are still not filed at publish (seventh review in a row).** No
  `publish.json` has a follow-up field, and #1095 is still OPEN. Only 1127's P2
  (`_never_lands`) was filed by hand (#1191). Act filed the rest: two from 1195 and 1197,
  two P2 items from 1182, and a P3 roll-up covering 1043, 1127, 1182 and 1196. Evidence
  was added to #1095.
- **Rounds to pass:** 1076: 0, 1182: 0, 1196: 0, 1197: 0, 1181: 1, 1127: 2, 1195: 2,
  1200: 2, 1043: 4, 1201: 5. Median 1.5 (2026-12-13: 2). 1201's 5 rounds were spent on a
  design proposal, which #1202 (bound the design depth / P0–P1 cutoff) already covers.
- **Expected repeats, no action:**
  - T5 / C1 prior-art rows (#575).
  - Fitness-to-purpose rows (only the human decides these).
  - Plan-advisory benefit lines (3–11 findings, every brief revised).
  - Docs-only C4 "unverifiable" rows (1200, 1201; by design).
  - Split-close confirmations (1059, 1118; by design).
  - 1076's C5 "no import of `pdca_harness`" row. The test checks imports in a fresh
    interpreter, so this static row is noise.
  - No codex reviewer failures and no `*.error.log` this wave.
  - The publisher `PATH` assertion (#1066) did not recur.

## Process deltas

None, agreed with the human. Every finding comes from harness machinery (the size signal,
the boundary tests, the publish leaf's follow-up filing), and all of that is upstream's.
None of it is this instance's config.

## Follow-ups routed (not process deltas — work handed to an owner)

Filed on eduralph/pdca-harness:

- 1195 / 1196 / 1197: one shared import-graph check (`_reaches`) for the #1059 extracted
  modules, replacing the hand-written audits that miss lazy imports (P3) →
  https://github.com/eduralph/pdca-harness/issues/1210
- 1195 / 1197: `publisher_confine` and `do_safety` reach `leaves` at run time through
  `publish`. Fix: move `_resolve_target` / `_checkout_path` to a low-level module (P2) →
  https://github.com/eduralph/pdca-harness/issues/1211
- 1182: doctor reads the reference `core.hooksPath` lossily (`_git_raw(...).strip()`,
  `text=True`), which may give a false OK on a trailing space or CR. Repro first (P2) →
  https://github.com/eduralph/pdca-harness/issues/1212
- 1182: doctor copies the guard's core.hooksPath rules by hand. Add a guard check-only
  mode or a parity test, and cover "set but cannot be read" (P2) →
  https://github.com/eduralph/pdca-harness/issues/1213
- 1043 / 1127 / 1182 / 1196: roll-up of 7 P3 sign-off follow-ups →
  https://github.com/eduralph/pdca-harness/issues/1214
- Evidence for #1095 (seventh review with follow-ups unfiled at publish):
  https://github.com/eduralph/pdca-harness/issues/1095#issuecomment-7802370852
- 1200: proposal 0009's graduation criterion (`:403`) can't be met on the operator happy
  path (P1). Also: trim the length, fix the `:499` citation, and update the #1200 issue
  body to the scope after the re-plan →
  https://github.com/eduralph/pdca-harness/issues/1215
- 1201: proposal 0010's `pdca` resolution check holds only when the migration runs, so a
  stale `.venv/<cli_name>` launcher can be hit later (P2). Also: add the second-refusal
  graduation fixture (P3) → https://github.com/eduralph/pdca-harness/issues/1216
- Not filed: 1196's "the size signal should discount moved lines". The human confirmed it
  is already known upstream (#719).

Open Act items (owner: the human; revisit at the next review):

- Carried from earlier reviews, unchanged:
  - 918: confirm a clean full T3 run on the publish host.
  - Codex reviewer family question (`pdca.toml:352`), if a reviewer fails before #1126
    lands.
  - The empty `pr_url` in 893 / 894.
  - Instance #123 / #124.
  - The design item #1118, now proceeding as proposals 0009 / 0010.
- Carried, open upstream, no new filing: #575, #636, #719, #761, #1093–#1095, #1105,
  #1117, #1126–#1130, #1132, #1180, #1191.

## How effectiveness will be judged

- #719: the size backstop does not fire on a verbatim-move patch that passes in 0 rounds.
- #1210 / #1211: later #1059 extraction children reuse the shared boundary check, and no
  adversary finds a lazy or run-time path to `leaves`.
- #1095: `publish.json` carries follow-up issue numbers, and neither Act nor the human
  files any by hand.
- #1180: no plan-advisory NEEDS-HUMAN row says the instance's `run-verify.sh` is missing
  from the target.

# Act review — 2026-12-24 — cycles considered: issue_642, issue_710, issue_898, issue_909, issue_933, issue_957, issue_981, issue_1006, issue_1252, issue_1253

Twenty-seventh Act review (held 2026-12-25 against the index frozen 2026-12-24). Ten
bundles, all `merged-wider`. 642 is a split close with no patch (children 1252 and 1253).
PRs on eduralph/pdca-harness: 909 → #1239, 957 → #1245, 898 → #1248, 1006 → #1254, 1252 →
#1262, 1253 → #1264 (all merged); 710 → #1265 and 933 → #1274 (open), 981 → #1275 (draft).
The index lists 210 bundles; the other 200 were handled at earlier reviews. **No process
delta.** Nine issues filed upstream and six comments.

## What the cycles' records exposed

- **Reading free Markdown keeps costing rounds (710, 1252).** All three of 710's
  auto-iterate rounds hit fences, comments or quoted headings in `SUMMARY.md`, and its PR
  review added #1267, #1268, #1270 and #1273. 1252's Markdown lookahead drove most of the
  findings in rounds 1–3 and was dropped at the re-plan. The harness has no shared reader:
  seven places parse the bundle files with their own regexes. Known upstream as #607, with
  #712 as the planned fix. 898 had the same trouble with bash until it moved to bashwalker.
- **Publish can push a fix straight onto the base branch (933's build notes).** With
  `push.default = upstream`, the push at `publish.py:360` updates the base and creates no
  fix branch. Act reproduced it in a scratch repo with the same git commands. This machine
  does not set that option. Filed as #1276.
- **The longest cycles were brief problems.** 642, 898, 909, 957 and 1252 took 4–8 rounds
  and were sent back to Plan eight times in total: a contradictory brief (957), a stale
  premise (909), decisions left open (898, 909), a slice too big (642), a rule not worth its
  code (1252). #1093, #1151 and #1152 cover part of this.
- **Deferred findings outlive the brief they were raised against.** 957 carried 47 into its
  final §6, 909 carried 31 and 898 carried 24. 957's sign-off calls them mostly stale.
- **The codex reviewer was refused by the vendor's content filter on 933's final round.**
  The bundle was accepted with the placeholder review, after an ad-hoc re-run of the same
  prompt completed with no FAIL.
- **Correction to the 2026-12-15 entry.** It says there were no codex reviewer failures and
  no `*.error.log` that wave. 1127 had three (`iteration-v1`, `-v5`, `-v6`), all
  content-filter refusals according to the codex session logs.
- **The adversary was killed at its 16 GB memory bound twice (898 final, 957 v4).** 898's
  run executed generated shell that recursed. Already handled by pdca-pdca#191 (`f8bfb0d`).
- **Sign-off follow-ups are still not filed at publish (eighth review in a row).** Only 957
  (#1244) and 642 (a comment on #712) had theirs on the tracker.
- **Rounds to pass:** 1006: 1, 981: 2, 1253: 2, 710: 3, 933: 3, 642: 4 (split), 957: 6,
  909: 7, 898: 8, 1252: 8. Median 3.5 (2026-12-15: 1.5).
- **Size backstop:** it fired on 1252 at 18 KB, on rounds alone. It also fired on 710, 933
  and 981, which were large and were accepted whole.
- **Expected repeats, no action:** T5 / C1 prior-art rows (#575, #913), fitness-to-purpose
  rows, plan-advisory benefit lines, and "tracker record is missing" rows on split children
  (#761).

## Process deltas

None, agreed with the human. Considered and not taken: a brief-template and `plan-cases`
rule on how a slice may read a text format. bashwalker already covers bash, and the Markdown
readers are harness code, so the fix belongs upstream (#607, #712).

Revisited and not taken: moving `[leaves.reviewer]` (`pdca.toml:460`) off `codex`. The cause
is now known, a re-run was enough on 933, and a Claude reviewer would share the builder's
vendor. The fix is the retry in #1105, with #1126 for the missing cause.

## Follow-ups routed (not process deltas — work handed to an owner)

Filed on eduralph/pdca-harness, no milestone set (the human sets it):

- 933: publish pushes onto the base branch with `push.default = upstream` →
  https://github.com/eduralph/pdca-harness/issues/1276
- 933: publish's stash and staging defects →
  https://github.com/eduralph/pdca-harness/issues/1277
- 933: the driver's other git in a refused checkout →
  https://github.com/eduralph/pdca-harness/issues/1278
- 710: a session can delete an open §6 row and accept passes; two smaller gaps →
  https://github.com/eduralph/pdca-harness/issues/1279
- 981: managed approval settings, `network_access` docs, repeated `--json` →
  https://github.com/eduralph/pdca-harness/issues/1280
  - Upgrade entry for users whose codex reviewer bypasses the sandbox, to ship with PR
    #1275: https://github.com/eduralph/pdca-harness/issues/1280#issuecomment-8070990427
- 909: docs overclaims, `_open_tree` through a link, `host_ci` cells and the rest →
  https://github.com/eduralph/pdca-harness/issues/1281
- 1006: the builder's own denies are not compared with a carried `allowRead` →
  https://github.com/eduralph/pdca-harness/issues/1282
- 957 / 909 / 898: findings deferred against an old brief return after a re-plan →
  https://github.com/eduralph/pdca-harness/issues/1283
- 898 / 1252 / 1253: P3 roll-up → https://github.com/eduralph/pdca-harness/issues/1284

Evidence added:

- #607 (Markdown readers, with a table of them):
  https://github.com/eduralph/pdca-harness/issues/607#issuecomment-8070712939
- #712: https://github.com/eduralph/pdca-harness/issues/712#issuecomment-8070713252
- #719: https://github.com/eduralph/pdca-harness/issues/719#issuecomment-8070713565
- #1095: https://github.com/eduralph/pdca-harness/issues/1095#issuecomment-8070713896
- #1105: https://github.com/eduralph/pdca-harness/issues/1105#issuecomment-8070714180
- #1126: https://github.com/eduralph/pdca-harness/issues/1126#issuecomment-8070714511

Decided: 1006's fix (PR #1254) is **not** backported to `release/0.60` (human, 2026-12-25).

Open Act items (owner: the human; revisit at the next review):

- **981: change the reviewer's `argv` (`pdca.toml:466`) when this instance upgrades to a
  release that includes PR #1275.** That release refuses a reviewer that bypasses the
  sandbox.
- **Codex reviewer:** revisit the family if refusals continue once #1105's retry has landed.
- Carried from earlier reviews: 918's clean full T3 run on the publish host; the empty
  `pr_url` in 893 / 894 (the status display is now #1231).
- Closed: instance #123 and #124 (both done).
- Carried, open upstream, no new filing: #575, #636, #761, #1093, #1094, #1117, #1128–#1130,
  #1132, #1180, #1191, #1210–#1216, #1244.

## How effectiveness will be judged

- #1276: publish with `push.default = upstream` creates the fix branch and leaves the base
  where it was.
- #712: no build round is spent on reading §6 or §9 out of Markdown.
- #1283: after a re-plan, the final §6 holds no finding about a superseded brief.
- #1105 / #1126: no bundle reaches sign-off with a placeholder review caused by a refusal,
  and an error log names the cause when one happens.
- #1095: `publish.json` carries follow-up issue numbers, and neither Act nor the human files
  any by hand.

# Act review — 2026-12-26 — cycles considered: issue_982, issue_1129, issue_1287, issue_1294, issue_1295, issue_1296, issue_1297

Twenty-eighth Act review (held 2026-12-29 against the index frozen 2026-12-26). Seven
bundles, all `merged-wider`. 1287 is a split close with no patch (children 1294–1297). PRs on
eduralph/pdca-harness: 1129 → #1291, 1294 → #1305, 1295 → #1307, 1296 → #1308, 1297 → #1311
(all open), 982 → #1314 (draft). The index lists 217 bundles; the other 210 were handled at
earlier reviews. **No process delta.** Six issues filed upstream and five comments.

## What the cycles' records exposed

- **The rounds were spent on real defects.** 17 rounds were rejected, 11 by the human and 6
  by auto-iterate. In 1287 and 1294–1297, most of the human's were for ways a hold could be
  lost, or for a hold line that misled the operator. The design stood throughout.
- **Rounds to pass:** 982: 1, 1287: 2 (split), 1295: 2, 1129: 3, 1294: 3, 1296: 3, 1297: 3.
  Median 3 (2026-12-24: 3.5).
- **The size backstop fired on all six patches, and all six were accepted whole.** Four of
  them were already the children of a split. Evidence added to #719.
- **Sign-off follow-ups are still not filed at publish (ninth review in a row).** All six
  bundles with a patch had some. One was serious: after a driver kill, an open §6 row can be
  lost and a queued accept completes the bundle (1296, now #1315).
- **The worktree-creation failure of #1218 came back in another test.** It failed T3 in
  1296's round 2, this time on the first lane.
- **1296's criterion "No existing assertion changes" contradicted its own Case.** The plan
  advisory had said so, and the sign-off had to waive it. 1294 and 1297 carried the same
  criterion without trouble.
- **No codex reviewer refusal and no `*.error.log` this wave.**
- **Expected repeats, no action:** T5 / C1 prior-art rows (#575 was closed 2026-12-25; this
  instance still runs v0.60.0), fitness-to-purpose rows, plan-advisory benefit lines (8–14
  findings, every brief revised), and "tracker record is missing" rows on split children
  (#761).

## Process deltas

None. Act proposed this; the human approved the filings below and raised no delta.
Considered and not taken: a planner rule against a blanket "no existing assertion changes"
criterion. It cost one waiver in one bundle, so it is not recurring yet.

## Follow-ups routed (not process deltas — work handed to an owner)

Filed on eduralph/pdca-harness, no milestone set (the human sets it):

- 1296: after a driver kill, an open §6 row the session hid is lost and a queued accept
  completes the bundle → https://github.com/eduralph/pdca-harness/issues/1315
- 1296: an alias in another sign-off chunk is not stopped, and Ctrl-C before the session
  starts is not rolled back → https://github.com/eduralph/pdca-harness/issues/1316
- 1294: a swapped test directory is refused, but no hold remains →
  https://github.com/eduralph/pdca-harness/issues/1317
- 1297: `conflict_map` believes the brief of a bundle held on disk →
  https://github.com/eduralph/pdca-harness/issues/1318
- 982: stuck record, unlistable bundle, failed wrapper, outdated Gemini text →
  https://github.com/eduralph/pdca-harness/issues/1319
- 1129 / 1294 / 1295 / 1296 / 1297: P3 roll-up →
  https://github.com/eduralph/pdca-harness/issues/1320

Comments added:

- #1289 (1297: a second `publish` can force-push a changed patch):
  https://github.com/eduralph/pdca-harness/issues/1289#issuecomment-8194216417
- #1078 (1129: steps for a native Windows run):
  https://github.com/eduralph/pdca-harness/issues/1078#issuecomment-8194216959
- #1218: https://github.com/eduralph/pdca-harness/issues/1218#issuecomment-8194217478
- #1095: https://github.com/eduralph/pdca-harness/issues/1095#issuecomment-8194218178
- #719: https://github.com/eduralph/pdca-harness/issues/719#issuecomment-8194218643

Open Act items (owner: the human; revisit at the next review):

- **1296: watch the "no existing assertion changes" criterion.** If it contradicts a Case in
  another bundle, take the planner rule.
- Carried from earlier reviews, unchanged:
  - 981: change the reviewer's `argv` in `pdca.toml` when this instance upgrades to a release
    that includes PR #1275 (now merged).
  - Codex reviewer: revisit the family if refusals continue once #1105's retry has landed.
  - 918's clean full T3 run on the publish host; the empty `pr_url` in 893 / 894 (#1231).
- Carried, open upstream, no new filing: #607, #636, #712, #761, #1093, #1094, #1105, #1117,
  #1126, #1180, #1191, #1244, #1276–#1284.

## How effectiveness will be judged

- #575: after the upgrade to 0.61, no §6 row asks the human to confirm prior art only because
  the target has one synthetic commit.
- #1315: no bundle reads `COMPLETE` after a driver kill while a §6 row the session hid is
  still open.
- #719: the split advice does not fire on a child of a split that the human keeps whole.
- #1095: `publish.json` carries follow-up issue numbers, and neither Act nor the human files
  any by hand.
