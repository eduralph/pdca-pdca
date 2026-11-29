<!-- pdca:split-proposal v1 -->
# Split proposal — issue 843

<!-- Each child is a COMPLETE brief, not a sketch. A filled Slug alone makes `state.state`
     classify the materialised file as PLANNED, so `pdca flow` skips Plan and sends it
     straight to Do — a child missing `Repo + branch target` then builds successfully and
     has nowhere to publish. Fill every field. -->

<!-- Delimiters are HTML comments, not headings, DELIBERATELY: each child body is a full
     draft brief and may contain arbitrary headings and fenced code blocks, so anything
     that could also appear inside a child cannot be its boundary. `pdca split --accept`
     parses these markers; keep them exactly as written. -->

## Why this slice is oversized

This is a second split (843 is already a child of #464), so the inherited-size caveat was
weighed first. It does not apply. The size here is this brief's own scope, not sibling
`Conflicts with` lines: four build rounds, a 126 KB patch over 17 files, and every Check
round found new implementation-level defects in a different part of the patch (round 1:
the (f) lookup and the `same_wave` guard; round 2: the in-run no-digest case; round 3: the
off-target record in the no-PR check; round 4: `gates.py:570` and the adopted-child
re-run). The round-4 sign-off asked for this split.

The brief bundled three outcomes that each have their own defect and their own test:

1. **The "no-pr" hold.** An accepted bundle whose work is on no PR must never count as a
   clean run, in any mode. It needs the patch digest to tell a stale PR from a current one.
   #865 (PR #925) writes the digest on the new-PR path; what is left is the `Onto branch`
   writer (`_publish_stacked`) and the legacy no-digest note, too small for its own cycle,
   and the hold is its only consumer, so it goes in this child.
2. **`wave_mode = "none"` itself.** The config value, the mode-explicit wave-boundary
   checks, the stack-base marker gating (including the `gates.py` verify-base defect found
   in round 4), the up-front dependency refusal, the `pdca waves` line, and the docs. The
   refusal cannot be split off: `"none"` without it would silently drop dependency order.
3. **Adopting an already-open PR under `"none"` (old leg (f)).** Its own defect (an
   iterated bundle held as "no-pr" forever) and its own test; also where most review
   findings landed, so isolating it keeps that churn out of child 2's cycle.

## Rulings (decided by the human at re-plan, 2026-11-11)

- **R1 (child-1):** a run that knows it pushed nothing for an accepted bundle holds it as
  "no-pr" even when an old no-digest record has a `pr_url`. The 2026-10-30 "trust a
  no-digest record" ruling now applies only where the run has no evidence of its own (a
  re-run).
- **R2 (child-3):** when an existing open PR is adopted, warn on stderr that its title/body
  come from the earlier attempt and name the command that updates them. No `gh pr edit`.
- **R3 (child-1, child-2):** the hold reason is worded neutrally (also right for a
  `--no-pr` record); under `"none"` the failure advice names `pdca publish <id>`, not
  "open the draft PR by hand".
- **R4 (child-1):** the "no-pr" hold applies in every mode, so a stack/merge run whose
  accepted bundle ends with no PR exits 3 instead of 0. This overrides the old 843 brief's
  "no change to stack/merge behaviour".
- **R5:** build on the open prerequisites instead of waiting: child-1 gets `Depends on: 865,
  782` added after `--accept` (the proposal's ordering fields take sibling labels only), so
  the chain builds on #925 and #915's accepted work.
- **844:** sibling 844's `Depends on: 843` is repointed at child-2's new id after `--accept`.

## Wave sketch

Fully serial, three waves, each child on the previous one's accepted result:

- **Wave 1: child-1** (the "no-pr" hold + the `Onto branch` digest), on #865 + #782.
- **Wave 2: child-2** (`wave_mode = "none"`), `Depends on: child-1`. The mode must not ship
  without the hold: a `"none"` bundle has no integration line, so a failed PR leaves
  accepted work on a bare branch, and without child-1 the run would exit 0.
- **Wave 3: child-3** (adopt the open PR under `"none"`), `Depends on: child-2`. Gated on
  `cfg.wave_mode == "none"` (child-2) and clears a child-1 hold.

No `Conflicts with` between children: the `Depends on` chain already keeps them apart.

<!-- pdca:child child-1 -->
- **Slug:** no-pr-hold
- **Kind:** bug
- **Defect:** An accepted (COMPLETE) bundle whose accepted work is on no PR is reported as a clean run. If its branch is pushed but `gh pr create` fails (`publish.py:424-432` on main 43b112c), or it is accepted in the final wave and never pushed (texts fail T4, `flow.py:3458-3461`), or an iterated bundle's rebuild is never published so its old PR still holds rejected work, `pdca flow <ids>` exits 0. Stack mode's existing `"unpushed"` hold (#593, `flow.py:3478-3491`) runs only at a non-final wave boundary and never looks at the PR. A re-run of the same command prints the terminal hint `already complete … To redo it: rm -rf <dir>` (`_terminal_hint`, `flow.py:2086`, printed at `:3851-3855`), pointing the operator at deleting accepted work when the fix is to publish it. The `Onto branch` record writer (`_publish_stacked`, `publish.py:472`, record at `:565-571`) writes no patch digest, so an iterated `Onto branch` bundle cannot be checked at all.
- **Definitions (binding):**
  - *Patch digest* = `publish.json["patch_digest"]` (`merged.PATCH_DIGEST`, added by #865), the SHA-256 hex of `patch.diff`'s bytes as published. #865 writes it on the new-PR path; this child adds it to `_publish_stacked`. A record whose digest equals the live `patch.diff`'s holds the accepted work; one whose digest differs does not. A record with no digest is trusted on a re-run, with one stderr line saying its contents cannot be confirmed.
  - *No PR of its accepted work* = a COMPLETE bundle with a non-empty `patch.diff` and a usable target where (i) this run accepted it and it is not in the run's `pushed` set (R1), or (ii) its `publish.json` is absent, has an empty `pr_url`, has a digest that differs from `patch.diff`, or names a repo/base other than the brief's current target (same shape test as `merged.counts_into`, `merged.py:130` on main; an `Onto branch` brief needs `mode "stacked"` and `<remote>/<branch>` as base). NOT a close/no-fix bundle (empty or no patch: `publish.py:175-179`) and NOT a no-target bundle (`skip_if_no_target=True`, `publish.py:183-188`, passed at `flow.py:659`). Both are clean.
- **Success criterion:** On the real-git fixture `StackFoldGit` with `gh` stubbed and the publisher in `command` mode, under `wave_mode = "stack"` unless a leg says otherwise:
  (a) a single-wave bundle whose branch is pushed but whose `gh pr create` fails exits 3 with hold kind `"no-pr"`, and so does the same `pdca flow <ids>` command re-run, including `pdca flow <id> <new-id>` (the terminal filter in `flow_ids`, `flow.py:3851-3855`, re-checks the record). The hold line contains `pdca publish <id>`; on a re-run it replaces `_terminal_hint`'s text, so `rm -rf` is not printed. The test asserts both. The hold reason is worded neutrally, so it is also correct for a record written by `--no-pr` (R3);
  (b) an iterated bundle whose rebuild is never published (its texts fail) is held the same way (digest differs), and so is the `Onto branch` variant;
  (c) a run that accepted a bundle but did not push it is held even if an old no-digest record has a `pr_url` (R1). On a later re-run the same no-digest record is trusted, the run exits 0, and stderr has exactly one note line;
  (d) a record with the right digest but an off-target repo/base (brief retargeted after publish) is held on re-run;
  (e) re-running `pdca flow <split parent>` holds an adopted COMPLETE child that has no PR (`_adoptable`, `flow.py:2399`, today never runs the check for a terminal child);
  (f) `_publish_stacked` writes `patch_digest` on a `mode: "stacked"` record, asserted directly; a test pins that `merged.merged_into` (`merged.py:84`) now digest-checks such a record;
  (g) a bundle the stack fold already holds as `"unpushed"` keeps that one hold kind and one message: no second `"no-pr"` line for it;
  (h) under `"merge"` the same failed-create bundle exits 3; `_merge_one` already stops the wave on the empty `pr_url` (`merge.py:787`), only the exit code is new (R4);
  (i) GUARDS: a close/no-fix bundle and a no-target bundle exit 0; a dry run (stub publisher or `--no-publish`) asks no host and reports no missing PRs; a `--from-csv` sweep re-run does not see a COMPLETE bundle (its resume set excludes terminal states), and the docs say the re-check belongs to the named-ids command; existing stack and merge suites stay green apart from (h).
- **Falsifiability:** RED on the gate's base (`$PDCA_VERIFY_BASE` = the fold of #865 + #782 on main): (a), (b), (c), (d), (e), (f), (h) each fail before the change (exit 0, `rm -rf` printed, no digest on the stacked record). (g) and (i) are GUARD legs, written as plain no-regression tests, not made artificially red. `StackFoldGit` has a bare `origin` and a stubbed `gh`, so a failed `gh pr create` after a real push is reproducible offline.
- **Invariant to restore:** A run's exit status never reports success while an accepted bundle's accepted patch is on no PR against its target (the one exit-code rule, `cli._results_rc`, `cli.py:707`, #468; docs 07's exit-status contract at `:796`).
- **Repo + branch target:** eduralph/pdca-harness @ main
- **Repro instruction:** On `StackFoldGit` under `"stack"`, one bundle A, stub `gh pr create` to fail, run `pdca flow A`: exit 0. Run it again: `rm -rf` hint, exit 0.
- **Scope (one logical fix) / out of scope:** The `"no-pr"` hold kind beside the existing ones (documented in `flow_ids`'s docstring, `flow.py:3150-3162`, collected at `:3567-3570`); its check, run at the end of a driven run (using the run's `pushed` set) and at the terminal-bundle filter on a re-run, replacing `_terminal_hint`'s text for that case; the `_adoptable` terminal branch; the `_results_rc` docstring's **3** bullet; the digest in `_publish_stacked`; the legacy-record note. Docs: the exit-status text of `docs/07-crosscutting.md` (around `:796`), `docs/08-command-reference.md:25` and `:88-93`, and `docs/11-troubleshooting.md:74-104`, which today define exit 3 only as a fold's hold. / out of scope: `wave_mode = "none"` (child-2); adopting an existing open PR (child-3); any change to when `"merge"` readies or merges; the `"unpushed"` hold's own behaviour.
- **Cases:** Bundle record: no `publish.json` → hold (a); `pr_url` empty → hold (a); digest matches + on target → clean; digest differs → hold (b); no digest + this run pushed nothing → hold (c, R1); no digest + re-run → clean with one note (c); off-target repo/base → hold (d); `mode "stacked"` record → same rules with `<remote>/<branch>` base (b, f). Bundle shape: close/no-fix → clean (i); no usable target → clean (i); already held `"unpushed"` → that hold only (g); adopted split child → checked as any named id (e). Run shape: named ids first run / re-run / `<id> <new-id>` → checked (a); `--from-csv` sweep re-run → COMPLETE not in its set, out of scope, documented (i); dry run / `--no-publish` → no check (i). Mode: stack → (a); merge → (h); none → child-2. Host: the check reads only files and the run's `pushed` set, never `gh`. **Fail-closed rule:** any accepted bundle with a non-empty patch and a usable target whose record cannot be read or parsed is held `"no-pr"`, never reported clean.
- **External dependencies:** none
- **Test file:** `template/tests/test_flow_no_pr_hold.py` (new). Import only modules (`from pdca_harness import cli, config, flow, merged, publish, state`), never a symbol the change adds, so the red leg fails on assertions, not on import. Load `StackFoldGit` by file path as `template/tests/test_flow_same_wave_conflict.py:36-39` does and drive the flow through `flow.flow_ids` / `cli.main` as that test does.
- **Citations expected:** path:line on the base Do builds on (main + #865 + #782; the lines above are main 43b112c, re-take them). Peer callsite for collecting a hold: the `"unpushed"` hold at `flow.py:3478-3491` and its `holds.update` at `:3567`. Record writers `publish.py:437-451`, `:565-571`; close/no-fix and no-target exits `:175-188`; flow publish report `_publish_bundle`, `flow.py:642-665`; terminal filter `:3851-3855`; `_terminal_hint` `:2086`; `_adoptable` `:2399`; `cli.py:707`; `merged.py:84`, `:130`; `merge.py:787`.
- **Prior-art check (triage cycles):** Merged history on the affected paths (`git log origin/main -- publish.py flow.py waves.py config.py`): #593's `"unpushed"` hold and #860 exist; no no-PR hold. Closed-unmerged PRs touching publish/flow/waves/config/gates/merged.py: #649, #648, #639, #638, #600, #599, #598, none a no-PR hold. Open: #925 (#865, the digest this builds on); #910 (#864, merge mode holds a bundle this run did not push, at the merge wave boundary) overlaps leg (c) under `"merge"` at non-final waves: whichever lands second keeps one hold per bundle, as (g) rules for `"unpushed"`.
- **Supersedes:** (1) #843's issue body: "an older record with no digest is trusted with a one-line stderr note" (also `results/issue_464/split-proposal.md:26`), narrowed by R1 to re-runs only. (2) #843's issue body: out of scope "any change to `"stack"` or `"merge"` behaviour", overridden by R4. New rulings recorded in `results/issue_843/split-proposal.md` (Rulings, 2026-11-11) and this child's issue body. Annotate #843 with a comment naming both before publish.
- **Surfaces:** data
- **Difficulty:** high
- **Disposition hint:** likely-fix
- **Ordering note:** Builds on #865 (the new-PR digest, PR #925) and #782 (the same-wave accept check, PR #915; its publish-block edits in `flow.py` overlap this hold's). `Depends on: 865, 782` is added after `--accept`. Outside this split, overlaps #864 / PR #910 (no bundle here), and 839 / 840 (`publish.py`).
<!-- pdca:end child-1 -->

<!-- pdca:child child-2 -->
- **Slug:** wave-mode-none
- **Kind:** enhancement
- **Defect:** `wave_mode` has no value that does nothing at the wave boundary. `"stack"` folds onto a pushed integration line, and `"merge"` readies and merges PRs nobody has looked at. Add `"none"`: each accepted bundle has a draft PR against its real target base, as in a single-bundle run. No integration line is created or pushed, nothing is folded, readied or merged, the carry of finished ids (#646) does not run, and no bundle gets a base of its own (#727). Waves still set build order, including `Conflicts with` pairs, whose later member is built on the plain base. A batch with dependency edges is refused, because nothing under `"none"` puts a prerequisite's unmerged work on the dependent's base (844 later replaces the refusal with a hold).
- **Success criterion:** On `StackFoldGit` with `gh` stubbed and the publisher in `command` mode, under `wave_mode = "none"`, driven through `flow.flow_ids` unless a leg says otherwise:
  (a) independent A and C publish with `gh pr create --base <target base>`; no `pdca-integration/*` branch reaches origin; no bundle has a `stack-base` file; `_base_plans` / `_bundle_bases` and `_carry_finished` do not run; neither `gh pr ready` nor `gh pr merge` is called; the run exits 0. The `same_wave` value #782 passes to sign-off is `None` on every wave under `"none"` (the #782 accept check must not fire for a fold that never runs; round-1 finding), asserted by recording what the drive receives, not by discarding it;
  (b) `Config.load` accepts `"none"` with nothing on stderr and `cfg.wave_mode == "none"`. `"bogus"` still raises `ValueError` as #860 made it, with `stack`, `merge` and `none` named in the message. #860's `template/tests/test_config_wave_mode.py` moves `"none"` from the refused to the accepted case;
  (c) `pdca flow <ids>` over a batch where any bundle declares `Depends on`, `Depends on (merged)` or `Stacks on`, to an in-batch bundle OR to an out-of-batch COMPLETE/archived one, is refused before anything is built: exit 2, with a message naming the bundle, the edge, and `"stack"` or `"merge"` as the way out (`waves.check_dep_graph` raises `DependencyGraphError`, exit 2 at `cli.py:673-679`). No carve-out for a satisfied prerequisite. (c2) The `--from-csv` sweep and split-child adoption, through `waves.partition_schedulable`, HOLD such a bundle with the same reason instead of raising, and keep their existing exit rule for held bundles. (c3) `pdca waves` prints `unschedulable:` + the same message and exits 1 (`cli.py:1096-1098`);
  (d) `pdca publish` of a bundle with a leftover `stack-base` file cuts from and opens its PR against the target base. Every other reader of the marker ignores it under `"none"`: the Do worktree base (`worktree.py:96-98`), `$PDCA_VERIFY_BASE` (`gates.py:568-570`) and the drift base (`drift.py:67-69`) resolve to `<base_remote>/<base>`. ONLY the marker file is ignored: the one-argument accessors `read_stack_base` / `_read_stack_base` (`publish.py:694`, `:688`) keep their signature, and the mode is gated at the callers (`publish.py:236`, `gates.py:568`, the `_read_stack_base` term of `_stack_base_branch` at `publish.py:755`). The `_stacks_on_branch` fallback (`publish.py:767`) is kept everywhere, **including verify**: for a `Stacks on` bundle driven outside the flow, the Do base, `$PDCA_VERIFY_BASE`, drift base and direct-publish base are the same branch, and the test asserts Do and verify agree (round-4 defect: `gates.py:570` dropped the fallback, so Do used `origin/fix/P` and verify `origin/main`). `integrate.py`'s fold-path reader is unchanged;
  (e) a bundle whose `gh pr create` fails is child-1's `"no-pr"` hold (exit 3) under `"none"`, first run and re-run, and under `"none"` the failure advice names `pdca publish <id>`, not "Open the draft PR by hand" (`publish.py:429-430`, R3);
  (f) `pdca waves` prints `none mode` and not "each wave builds on the prior's accepted work" (`cli.py:1099-1100`);
  (g) GUARD: `"stack"` and `"merge"` suites stay green.
- **Falsifiability:** RED on the gate's base (child-1's fold): `Config.load` raises on `"none"` (`config.py:738-740`), so (b) fails. For the flow legs, build the `Config` directly (as `StackFoldGit` does at `template/tests/test_integrate_stack_bases.py:62-67`) so the run starts; there every boundary check reads `!= "merge"` (`flow.py:3271`, `:3285-3289`, the `else` at `:3478`), so the run folds and pushes a line and (a) fails. RED: (a), (b), (c), (c2), (c3), (d), (e)'s wording, the second half of (f). GUARD: (g).
- **Invariant to restore:** Under `"none"` the driver writes nothing to the host beyond each bundle's own branch and draft PR, and every reader of a bundle's base (Do worktree, verify, drift, publish) resolves the same base (`gates.py:528-530`: the tested base is the deployed base; STOP discipline, CLAUDE.md: nothing readied or merged unattended).
- **Repo + branch target:** eduralph/pdca-harness @ main
- **Repro instruction:** Build a `Config` with `wave_mode = "none"` over `StackFoldGit`, run two independent bundles through `flow.flow_ids`, and list origin's branches: a `pdca-integration/*` branch is there.
- **Scope (one logical fix) / out of scope:** The value in `config.py` (`:738-740`); the wave-boundary checks made mode-explicit (`== "stack"` where today `!= "merge"` means stack): the carry (`flow.py:3271`), `hold_unmerged` / `own_bases` (`:3285-3289`), fold-or-merge (`:3472`), and #782's same-wave guard; the stack-base marker gating at the callers; the dependency refusal, strict (`waves.py:149`) and tolerant (`waves.py:379`); the `pdca waves` line; the `"none"` failure advice. Docs: `template/pdca.toml.jinja:115-140`, the `wave_mode` section of `docs/07-crosscutting.md` (`:690` onward), the `wave_mode` row of `docs/09-configuration-reference.md:54`, `template/PCDA/quality-cycle/08-glossary.md:290`, `template/PCDA/quality-cycle/09-parallel-lanes.md:67` onward. / out of scope: the "no-pr" hold itself (child-1); adopting an open PR when `gh pr create` refuses a second one (child-3; until then that case is held, exit 3); any dependency hold (844); making `"none"` the default; `Stacks on` under `"none"` outside the flow (844); `Onto branch` under `"none"` is allowed and unchanged.
- **Cases:** Batch shape: independent bundles → (a); `Conflicts with` pair → different waves, later one on the plain base (a); any `Depends on` / `Depends on (merged)` / `Stacks on` edge, in-batch or to an out-of-batch COMPLETE/archived bundle → refused exit 2 (c), held in sweep/adoption (c2), `unschedulable` exit 1 in `pdca waves` (c3); `Onto branch` bundle → allowed, published as today. Bundle record: leftover `stack-base` marker → ignored by every reader (d); `Stacks on` bundle outside the flow → fallback kept, bases agree (d). Publish outcome: PR opened → clean (a); `gh pr create` fails → `"no-pr"` hold (e). Run: dry run / `--no-publish` → nothing folded, no host write. **Fail-closed rule:** under `"none"`, any path not listed that would create, push, fold onto, ready or merge anything other than the bundle's own branch and draft PR is a defect; a dependency edge in any form not listed is refused, never silently dropped.
- **External dependencies:** none
- **Test file:** `template/tests/test_flow_wave_mode_none.py` (new). Import only modules (`from pdca_harness import cli, config, flow, gates, integrate, publish, state, waves`). Load `StackFoldGit` by file path as `template/tests/test_flow_same_wave_conflict.py:36-39` does. Because `template/pdca.toml.jinja` changes, also run the root suites (`python3 -m unittest discover -s tests`, needs copier) per INTEGRATION §3.
- **Citations expected:** path:line on child-1's accepted fold (lines above are main 43b112c; re-take them). Peer callsite for the refusal: the merge-mode group check, `waves.py:149` (strict) and `:379` (tolerant), mirrored for `"none"`. `cli.py:673-679`, `:1096-1100`; `publish.py:236-238`, `:688`, `:694`, `:755`, `:767`; `worktree.py:96`; `drift.py:67`; `gates.py:528-530`, `:568-570`.
- **Prior-art check (triage cycles):** Merged history on `config.py`, `flow.py`, `publish.py`, `waves.py`: no third mode was ever added; #860 (842) validates the value against `stack | merge`; #619 opens stack-mode PRs against the real base but still folds. Closed-unmerged PRs on those paths (#649, #648, #639, #638, #600, #599, #598) add no mode. Open PRs (#925, #915, #914, #910, #907, #906): none adds a mode.
- **Supersedes:** none (R4's override of the 843 brief is recorded on child-1).
- **Surfaces:** data
- **Difficulty:** high
- **Disposition hint:** new-feature
- **Ordering note:** Builds on child-1 and through it #865 and #782 (the same-wave guard it edits). Outside this split, overlaps 654 and 626 (the carry), 839 and 840 (the merge branch and `publish.py`), all COMPLETE. Sibling 844 depends on this child.
- **Depends on:** child-1
<!-- pdca:end child-2 -->

<!-- pdca:child child-3 -->
- **Slug:** wave-mode-none-adopt-open-pr
- **Kind:** enhancement
- **Defect:** Under `wave_mode = "none"`, an iterated bundle whose old draft PR is still open is held as `"no-pr"` forever. Its rebuild is force-pushed to the same branch, `gh pr create` refuses a second PR from that head, `publish.json` records `pr_url == ""`, and every re-run exits 3, even though the open PR now holds exactly the accepted work. A direct `pdca publish <id>` fails the same way.
- **Success criterion:** Under `"none"` ONLY. When `gh pr create` fails (`publish.py:424-432` on main 43b112c), `publish()` prints `gh`'s own stderr first, then looks up the branch's open PR as `_existing_pr` does (`publish.py:585`, with the `pr_list` command built in `_publish_stacked` at `:494`), asking for `baseRefName` too:
  (a) found, with `baseRefName == pr_base`: `publish.json` records its URL and the digest; `publish()` prints one stderr line naming that PR as the one now holding the pushed work, plus one line saying its title and body come from the earlier attempt and naming the command that updates them (R2: no `gh pr edit`). It does NOT print the "`gh pr create` FAILED — no draft PR was opened … This is NOT done" text. It returns 0, the flow prints no "publish did not complete" line (`flow.py:662-663`), a direct `pdca publish <id>` exits 0, and the run exits 0;
  (b) an open PR from the same head but against another base (brief retargeted, create failed for another reason, e.g. HTTP 502) is NOT adopted: rc 1, `pr_url == ""`, child-1's hold;
  (c) `gh pr list` returns no match: rc 1, `pr_url == ""`, child-1's hold;
  (d) `gh pr create` AND `gh pr list` both raise `FileNotFoundError`: `publish.json` still exists with `pr_url == ""`, rc 1. `_existing_pr` calls `subprocess.run` unguarded (`publish.py:593`); losing the record write (`:451`) is the #632 failure;
  (e) under `"stack"` and `"merge"` a refused `gh pr create` still records `""` and returns 1: `_merge_one` (`merge.py:762`) reads a recorded `pr_url` as permission to ready and merge, and `merge_wave` (`merge.py:161`) never sees publish's return code. A test pins `"merge"`. `template/tests/test_publish_slice.py:379` and `template/tests/test_flow_publish_raise_after_push.py:134` stay as they are.
- **Falsifiability:** RED on the gate's base (child-2's fold): (a) fails (rc 1, hold, the "no draft PR was opened" text); (d) fails if the lookup is added unguarded. (b), (c), (e) are GUARD legs there (no lookup exists yet, nothing is adopted), written as plain no-regression tests.
- **Invariant to restore:** A publish record names a PR only if that PR is open from the bundle's branch against the brief's target base and holds the accepted patch (the record shape `merged.counts_into` checks, `merged.py:130`).
- **Repo + branch target:** eduralph/pdca-harness @ main
- **Repro instruction:** Under `"none"` on `StackFoldGit`, publish A, iterate and rebuild it, stub `gh pr create` to refuse ("a pull request for branch … already exists") and `gh pr list` to return the open PR, then run `pdca flow A`: exit 3.
- **Scope (one logical fix) / out of scope:** The failed-create path in `publish()` under `"none"`: printing `gh`'s stderr, the guarded lookup with the base check, the record, the two stderr lines, the return code; the `"none"` paragraph in `docs/07-crosscutting.md` that describes this case. / out of scope: editing the adopted PR's title/body (R2); any change in `"stack"` or `"merge"`; the hold itself (child-1).
- **Cases:** Open PR on the branch: none → (c); one, same base → adopted (a); one, other base → not adopted (b); closed or merged PR → not returned by an `--state open` list, so (c). Host read: `gh pr list` fails or raises → (d), record written, rc 1; unparseable output → as no match (c). Mode: `"none"` → this leg; stack/merge → (e). **Fail-closed rule:** any lookup outcome other than exactly one open PR from the bundle's head and owner against `pr_base` is "no PR": record `pr_url == ""`, rc 1, child-1's hold.
- **External dependencies:** none
- **Test file:** `template/tests/test_publish_none_adopt_pr.py` (new). Import only modules. Drive `publish.publish` directly for (a)–(e), plus one `flow.flow_ids` run over `StackFoldGit` for the run-level exit 0 in (a).
- **Citations expected:** path:line on child-2's accepted fold (lines above are main 43b112c; re-take them). Peer callsite: `_existing_pr` (`publish.py:585`) and how `_publish_stacked` builds and uses its `pr_list` command (`:494`). Also `publish.py:424-432`, `:437-451`; `flow.py:642-665`; `merge.py:161`, `:762-787`.
- **Prior-art check (triage cycles):** `_existing_pr` serves only the stacked path today; nothing reuses it on the failed-create path. Closed-unmerged PRs on `publish.py` (#649, #648, #639, #638, #600, #599, #598) and open PRs (#925, #915, #914, #910, #907, #906): none adopts an existing PR.
- **Supersedes:** none
- **Surfaces:** data
- **Difficulty:** medium
- **Disposition hint:** new-feature
- **Ordering note:** Builds on child-2 (the `"none"` gate) and through it child-1 (the hold it clears). Outside this split, overlaps 839 and 840 (`publish.py`).
- **Depends on:** child-2
<!-- pdca:end child-3 -->
