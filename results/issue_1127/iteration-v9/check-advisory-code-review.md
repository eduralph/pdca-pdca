# Advisory code review — issue 1127 (flow-hold-publish-of-do-named-sibling)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. This review is advisory and does not gate. Every `path:line` below is on the patched target (`$PDCA_TARGET`).

Gate evidence I read: `gate-logs/C4-verify.log` shows 47 tests green with the fix and 43 FAIL + 3 ERROR on the reverted tree. The only cell that passes on the reverted tree is the (g) control, as the brief requires.

## Findings

- NEEDS-HUMAN [impl] — **A named prerequisite outside the run holds unrelated bundles too.** In `template/src/pdca_harness/hold.py:327-338` (`Run._close`), the partner check treats `theirs is None` as "an edge the run never read: held". But `capture` only records edges for bundles on the run's schedule (`hold.py:600-602`, `_members()` + `wave`). So a named bundle that is outside the run (cell j: `issue_B` or `completed/issue_B`, which `_reach` adds to `_seen` at `hold.py:308-312`) always has `theirs is None`. As a result, **every** not-yet-held bundle in the current wave and in later waves is held "with" it, whatever its edges.
  - I reproduced this offline against `hold.Run`. A = 1 names out-of-run B = 2, C = 3 declares `Depends on: 2`, and D = 4 is unrelated with no edges, in A's wave. The result is `holds == {'2': 'named by issue_1', '3': 'held with issue_2', '4': 'held with issue_2'}`. D gets a hold line saying it "may depend on or `Conflicts with` issue_2", which is false.
  - `waves.conflict_map` (`template/src/pdca_harness/waves.py:330-331`) calls a `Conflicts with` edge to a bundle outside the batch "moot", so an out-of-run named bundle cannot be anyone's partner. It can only be a prerequisite, and the second loop (`hold.py:340-353`) already handles prerequisites.
  - The same entry also turns C's label into "may depend on or `Conflicts with`" instead of "depends on": the first loop catches C before the dependency loop runs.
  - Fix: in the first loop, skip `n` when it has no captured edges because it was never on the schedule (`n not in self._edges`). Keep "held" only for a scheduled bundle whose brief did not read (`self._edges[n] is None`).
  - Test gap: the cell (j) fixture (`template/tests/test_flow_forged_sibling_publish.py:1062-1079`) only runs `["1", "3"]`. It has no unrelated bundle that should still build and publish, so it cannot catch this. Add one.
- NEEDS-HUMAN [human] — **Merge and none modes refuse every publish and merge for the rest of the run once anything is held.** `publish.held_base_refusal` (`template/src/pdca_harness/publish.py:1175-1190`) returns a refusal whenever `hold.holding()` is non-empty. It does not check whether the held bundle relates to `d`. `_batch_branch_producer` and `_branch_producer` (`publish.py:1197-1198`, `:1327-1328`) and `merge._target_base` (`template/src/pdca_harness/merge.py:771-773`) therefore refuse the base of **every** later bundle the run publishes or merges, including bundles that are clean and unrelated.
  - This is fail-closed, and `docs/04-do.md:1061-1064` documents it. The test pins it: `APublishAfterTheNaming._mode` (`template/tests/test_flow_forged_sibling_publish.py:~1330-1357`) asserts that an unrelated C's publish is refused.
  - The brief's wave-mode cases only ask that B is "never readied or merged". Cell (i)/(g) expects unrelated work to still be published, and that is shown only under the stub publisher.
  - A human should confirm whether blocking unrelated publishes in merge and none modes is acceptable. The alternative is to judge `branch` against the scheduled `pushed` set or other records, skipping only the held bundles' records.
- **Low (efficiency, no action required):** `state.state` (`template/src/pdca_harness/state.py:506-514`) now calls `hold.held` and `hold.read` on every read. Once any hold exists, `Run.cause` (`hold.py:180-196`) does an `os.path.realpath` (syscalls per path component) for every bundle that is not lexically held. `state.state` is the hottest call in the driver loops. This is cheap enough at today's bundle counts, so it is not worth a round on its own. If it ever matters, a per-run cache of key → realpath would make it cheap.

## Clean on this lens

- Lane threads run under `contextvars.copy_context().run` (`template/src/pdca_harness/flow.py:1073`). No other thread spawn site reaches `hold` (only `progress.py`'s pipe drains). So names recorded from a lane reach the run, and queries from a lane see the hold.
- `_drive_wave`'s progress check now keys by name (`flow.py:4220`, `:4282`). If the wave is pruned to empty, `all(...)` is True and the wave returns cleanly. No spin.
- Every caller of `_batch_branch_producer` and `_branch_producer` checks `HeldProducer` before it would put the refusal text into a "the branch {producer} produced" message (`merge.py:772`, `publish.py:1136`, `:1219`).
- `@hold.scoped` reads `holds` from kwargs. Every caller passes it by keyword (`cli.py:691`, `:708`, `flow.py:5286`, `:5467`), and all three decorated functions return `dict[str, str]`, as `Run.report` needs.
- `flow.py`'s production delta is small (about +60 lines), well under v7's +568/−56 bar. The per-bundle checks sit at choke points (`_isolate`, `state.state`, `_publish_record`, `declared_deps` / `conflict_map`, `_child`), not at individual call sites in `_drive_wave` or `_drive_and_act`.

<!-- pdca:leaf-complete -->
