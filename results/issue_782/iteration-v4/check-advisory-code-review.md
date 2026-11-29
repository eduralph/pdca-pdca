# Advisory code review — issue_782 (same-wave conflict refused at accept)

Lens: bugs the patch introduces, plus reuse / simplification / efficiency. Advisory only.
Line numbers are on the patched target at `$PDCA_TARGET`.

## Findings

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/integrate.py:926` — the C2 carve-out's third test (`git apply --check <patch>` with no `--index`/`--cached`) reads the working tree, and the integration worktree keeps ignored files on purpose (`_reset_tree` runs `clean -ffd` with no `-x`, integrate.py:2580-2593, so re-gate build caches survive). If a sibling's patch creates a file at a path where an ignored leftover sits in that worktree, `--check` fails with "already exists in working directory". That raises `_Unbuildable`, and the sibling is dropped from the trial (integrate.py:922-925 of the diff) even though publish, which works in a different checkout, can still push it and the fold will merge it. So the candidate is accepted without being checked against that sibling. This is the "tree health read as the sibling's own fault" case the brief rules out (Definitions, *Trial partner*; leg e6). I reproduced it in scratch: with an ignored `build/gen.txt` present after `clean -ffd`, `git apply --check p.diff` gives rc=1 and `git apply --check --cached p.diff` gives rc=0. Suggested fix: run the check as `git apply --check --cached` (after the clean detached checkout, the index is exactly the ref's tree, so this tests only the patch against the ref). The real `git apply` that follows would then still fail on the leftover and raise a plain `IntegrationError`, which refuses the candidate (fail-closed). This is unlikely in practice (the patch has to add a file under an ignored path), but it is the one way the carve-out can grow past the three tests the brief allows.

- Reuse nit (no action needed to accept) — `template/src/pdca_harness/signoff.py:218-251` — `reopen_needs_human_item` repeats the row scan of `ensure_needs_human_item` (signoff.py:192-205): the same `_section_span(..., last=True)`, the same whitespace- and case-folded match, the same box prefixes. `flow._row_state` (flow.py:367) is a third copy of that match rule. One shared helper, e.g. "find the §6 row index and box for `item`", would keep the three from drifting apart. That matters here because the retry rule needs all three to agree on whether a row is "the same row".

## Checked and clean

- `publish._checkout_base` / `cut_base` (publish.py, diff hunk at :257 and :762): behaves the same as the inline code it replaces. `wave_stacked and bool(wave_tip)` matches `wave_mode != "merge" and wave_base and wave_tip`. The fallback ref and the fetched remote (`origin` when there is a stack branch, else `base_remote`) match publish's `steps`. The `Onto branch` ref matches `_publish_stacked`'s `base_ref` (publish.py:483-484).
- The `same_wave` condition at flow.py:3886-3889 matches the fold's non-dry `held_out` condition (flow.py:3947-3985): not the last wave, `do_publish`, stack mode, non-stub publisher. `pre` starts from `folded_tips[(repo, base)]` (same key shape as flow.py:2362/4001), else `<base_remote>/<base>`, like the fold's `start_ref`.
- Tree reset and error chaining in `same_wave_clash` / `_trial` / `_put_back_after`: every raising path after `pre` is read goes through `_put_back_after`. A `^C` is not replaced. A failed cleanup is chained with `from` to the first error.
- Re-offer bound: after the first refusal the open §6 row makes C6 block every later re-apply of the stale `accept`, so the refusal record's `offered` count is not reset by re-refusals. It reaches 1 after one session that ran, and `_parked` then takes the bundle out of `pending`. No spin.
- `test_flow_slice.py` stub of `same_wave_clash` (`create=True`, returns None) only keeps the existing non-dry slice tests off real git. It does not hide the new code path, which the new real-git suite drives through `flow_ids` → `_drive_wave`.

Nothing else found on either lens. The one [impl] item above is a narrow edge case, not a blocker to the design.

<!-- pdca:leaf-complete -->
