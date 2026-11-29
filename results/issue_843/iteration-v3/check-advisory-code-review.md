# Advisory code review — issue #843 (wave_mode = "none")

No correctness bugs found on either lens. Nothing here needs a human or a rebuild. The
round-1 and round-2 carry-forward findings are fixed in the current tree:

- The (f) lookup now matches the PR's base. `baseRefName` is requested and compared at
  `template/src/pdca_harness/publish.py:615-639` and `:663`. gh's own stderr is printed
  before the lookup (`publish.py:436`), and the lookup cannot raise
  (`_open_pr_holding`, try/except around `_existing_pr`).
- `_publish_stacked` writes `patch_digest` (`publish.py:597`), and a test covers it
  (`test_an_onto_branch_commit_records_its_digest_and_an_iterate_of_it_is_held`).
- The `same_wave` guard (`flow.py:4121-4124`, now `== "stack"`) is covered: the stub
  records `same_wave` and the Conflicts-with test asserts `[None, None]` over two waves,
  which would fail with the old `!= "merge"` test.
- In-run, the no-PR check reads `pushed` before the record (`flow.py:2730-2732`,
  called at `:4281-4283`), so a stale record with no digest no longer hides a failed
  publish. `pushed` and `published` are both fresh per run (`flow.py:3869`, `:3872`).
  The legacy no-digest trust path is tested on the re-run side
  (`test_a_record_with_no_digest_is_trusted_with_one_note`).

Other paths I checked and found correct: the found-PR branch leaves `pr_failed` False,
so `publish()` returns 0 and the record is written with that URL and the digest
(`publish.py:449-471`). A `gh pr create` that raises still goes through the same branch
and writes the record (`publish.py:429-433`). `_no_pr_why` returns `""` for close/no-fix
and no-target bundles before it reads `pushed` (`flow.py:2725-2729`). `_publish_bundle`
counts a written record as pushed even when publish returns 1, so a PR-less record ends
on the `pr_url == ""` hold, as intended. Under "none", stale `stack-base` markers are
cleared by `_point_at_integration` (`flow.py:4108`, `integ` is empty), and every
cfg-taking reader ignores them through `_wave_marker` (`publish.py:832`) or the
`gates.py:570` guard.

Minor cleanups (advisory, no action required):

- `template/src/pdca_harness/waves.py:197-200`: `_DEP_FIELDS` lists the same three brief
  readers that `declared_deps` (`waves.py:49-58`) concatenates. The new list needs the
  field names for the refusal message, so the copy has a reason. Building `declared_deps`
  from `_DEP_FIELDS` would keep the two from drifting if a fourth prerequisite field is
  ever added.
- `template/src/pdca_harness/waves.py:202`: `none_mode_edges` takes `cfg` but never uses
  it. This is harmless and matches the `merge_groups(cfg, …)` signature next to it.

<!-- pdca:leaf-complete -->
