# Advisory code review — issue 933 (iteration 4)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. I focused on what iteration 3 asked for (refuse files that are only staged, exempt `vscode-merge-base`, update the docs) and on the `publish.py` call-order changes. Rows the gates and earlier rounds already settled are not raised again. All gating rows pass (C4, host-ci-docs); T4 is deferred to publish by design.

The diff has no P1 or P2 correctness defects that I could find. What I checked:

- `template/src/pdca_harness/publish.py:1676-1711`, `_only_staged_refusal`: this does what sign-off asked. It refuses on a file that is staged but missing from the work tree (`A?` entries, and `M `/`T ` entries under skip-worktree), names the files, and leaves the index alone. Nothing calls `update-index --force-remove` any more. The `status` call comes after `checkout_baseline.refusal` inside `_check_repo` (`publish.py:1637-1652`), so a planted fsmonitor cannot run before the comparison. `pdca revert` calls `_check_repo` without `cfg` (`revert.py:126`), so it skips this check and keeps the base behaviour. The test at `template/tests/test_publish_planted_git.py:1210-1226` covers that.
- `template/src/pdca_harness/checkout_baseline.py:82` and `:295`: `_VSCODE_KEY` is applied with `fullmatch`. Only `branch.<name>.vscode-merge-base` is exempt. The negative test (`test_publish_planted_git.py:1282-1288`) shows that near-miss keys are still reported.
- `publish.py:456-457`: on a `cut_from_tip` publish, the step is now also pinned to `wave_tip^0` when no host CI runs. `_checkout_base` already returns `wave_tip` as the base (`publish.py:980-981`), so this changes only how git reads the name (`^0` cannot resolve to a branch), not which commit is used. `base=""` for that path at `:393` matches this.
- `publish.py:1663-1673`, `_current_ref`: both callers only pass the value to `_restore_worktree`'s `checkout` (`publish.py:463/480`, `:651/664`, `revert.py:129`), so `<sha>^0` and the full branch name (with `refs/heads/` removed) are safe there.

Minor items (P3, none blocking):

- `template/src/pdca_harness/publish.py:1705`: `entry[0] == "A" or entry[0] in "MT" and entry[1] == " "` gives the intended result only because `and` binds tighter than `or`. Explicit parentheses, `entry[0] == "A" or (entry[0] in "MT" and entry[1] == " ")`, would make the intent clear to the next reader. Readability only; the behaviour is correct.
- `template/src/pdca_harness/publish.py:1727`: `_stash_worktree` runs a second `git status --porcelain` right after `_only_staged_refusal` ran one inside `_check_repo`. Each run starts the operator's fsmonitor. The cost is small and the helper is shared with `revert`, so I am not asking for a change.
- `template/tests/test_publish_planted_git.py:1247-1252`: the test asserts that a staged change to a file the work tree then deleted (`MD`) comes back as ` D` after publish, so the staged blob is lost. The base behaves the same way (`stash pop` without `--index`), so the patch did not cause this, and the stated scope excludes it. The test does now lock that loss in as expected behaviour, though. If someone later changes the restore to `pop --index`, this assertion will flag it. That is acceptable, but it is worth knowing. No action is needed in this PR.

There are no NEEDS-HUMAN findings. The diff is clean on both lenses apart from the P3 notes above.

<!-- pdca:leaf-complete -->
