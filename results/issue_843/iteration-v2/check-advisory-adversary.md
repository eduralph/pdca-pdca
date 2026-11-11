# Adversarial review — issue #843 (`wave_mode = "none"`)

**Evidence re-run.** I re-ran the bundle tests on a scratch copy of `$PDCA_TARGET`, once with the
patch and once with `template/src` reverted to the base. With the patch: 27/27 pass. Reverted:
21 failures and 4 errors. That matches `gate-logs/C4-verify.log`, and the guard legs (e2, e3, h,
the stack-mode (f) guard) pass both times, as the brief says they should. The tests drive the
real `cli.main` → `flow.flow_ids` → real `publish.publish` over real git. Only `_drive_wave`,
`draft_texts` and `gh` are stubbed, and the `gh pr list` stub answers only the `--json` fields
it is asked for, so the base check in (f) is really exercised. I found no tautology and no
copy of production code.

**What I tried and could not break:**
- Every `wave_mode` check in `src/`. The leftover `!= "merge"` tests at `publish.py:258` and
  `:852` can no longer fire under `"none"`, because `_wave_marker` (`publish.py:832-842`)
  returns `""` there.
- All four marker readers, which the tests cover.
- `same_wave` is `None` under `"none"`, now asserted.
- `_open_pr_holding` (`publish.py:627-639`): it is exception-safe and matches `baseRefName`.
- A `gh pr create` that returns rc 0 with no URL: the bundle is held at exit 3, and
  `pdca publish` fixes it through the lookup.
- The `issue_`-prefixed id keys in `holds` / `skipped`.
- Whether the Act step moves bundles before the end-of-run check: archiving is manual only.

None of these failed.

## Findings

- NEEDS-HUMAN [human] — `template/src/pdca_harness/flow.py:2731-2735` with `:4161-4163` and
  `:4268`. A run can exit 0 even though it knows it did not publish the accepted work. **Case
  (I ran it):** A has an earlier attempt's record with a `pr_url` and no `patch_digest`. That
  means a record from before #865, or **any `Onto branch` record written before this change**,
  since none of those has a digest. A is rebuilt and accepted, and its publish texts fail this
  run. The run prints `issue_A — … NOT published this run`, then
  `note — issue_A's publish record carries no patch digest … it counts as published`, and
  **exits 0**. That breaks the goal "never reported as a clean run by the `pdca flow <ids>`
  command that drove it". The builder followed the brief's binding rule that a record with no
  digest is trusted, so the two rules in the brief collide. The cheap fix is to not trust a
  no-digest record for an accepted bundle of *this* run that is not in `pushed`
  (`flow.py:3862`, `:4159`). That changes the 2026-10-30 ruling, so a human has to decide.
- NEEDS-HUMAN [human] — `template/src/pdca_harness/publish.py:451-455`. The (f) path records
  the branch's old open PR as the bundle's PR and returns 0. But it never updates that PR's
  title or body. No `gh pr edit` exists in `publish.py`. So the PR shows the **rejected
  attempt's** description over the accepted rebuild's code, while the rebuild's
  `pr-description.md` (the one T4 just passed) is never posted. Any review or approval already
  on that PR now sits on different code, with nothing on the PR saying so. The brief rules
  that the PR is recorded but says nothing about its text. Updating the PR text would add a
  new write to the host, so this is a scope call.
- NEEDS-HUMAN [human] — `template/src/pdca_harness/publish.py:458-462` with `flow.py:2728`.
  Under `"none"` the failure text still says "Open the draft PR by hand, or re-run
  `pdca publish`". A user who opens the PR by hand is held at exit 3 on every re-run of
  `pdca flow <ids>`: the record keeps `pr_url == ""`, and `_no_pr_why` only reads files. The
  hold line does name `pdca publish <id>`, which finds the hand-opened PR through the (f)
  lookup, so there is a way out. But the printed advice leads to a hold that never clears on
  its own. The brief told the builder to keep this text as it is ("the existing text … stand"),
  so changing the wording under `"none"` needs a human's OK. Low severity.

Apart from the three items above, I could not break the fix: the red→green proof, the
production path, the mode checks, the marker readers, and the (f) base and exception handling
all held up. The reviewer's pass is justified on the implementation. The open questions are
about the brief's rules, not the code.

<!-- pdca:leaf-complete -->
