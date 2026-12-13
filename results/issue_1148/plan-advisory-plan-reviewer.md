# Plan advisory — plan-reviewer (issue 1148, template-integration-release-candidate-rule)

Target checked: `$PDCA_TARGET` HEAD `832a5cc` = `origin/release/0.60`. The two template
files are byte-identical on `release/0.60` and `origin/main` (`git diff --stat` shows only
`README.md` differs), so that claim in the brief holds. No `dependency-state.json` was given
and the brief declares no `Depends on`. No new render test is needed: `tests/` and
`template/tests/` don't check any §2 label. The faults below are about grounding and a
contradiction the brief smooths over. They are not about the core change.

- NEEDS-HUMAN — **The README citation is from `main`; it isn't on the target branch.** The
  brief says the release model has this case "(README §Releases, `README.md:237-241`)" and
  makes it the **Invariant** source ("Source: … the target README §Releases"). It also says
  "Do must cite path:line on `release/0.60` for every change". On `release/0.60`,
  `README.md` has only 226 lines. Its §Releases (`README.md:196-208`) has no release
  candidates: `git grep -i -E 'rc[0-9N]|candidate' origin/release/0.60 -- README.md` finds
  nothing. The text the brief quotes is `origin/main:README.md:237-241`. The planner should
  cite `origin/main:README.md:237-241` explicitly, or ground the invariant on ADR-0020 §4,
  which is on the target. Otherwise Do and Check will look for the quote on `release/0.60`
  and won't find it.

- NEEDS-HUMAN — **The way the scope reconciles "Live lines" with §Maintenance isn't in the
  source.** Scope says a live-lines update "records a release step and lands with that
  step's change; it is not a mid-cycle rule edit." But
  `template/PCDA/quality-cycle/05-repository-integration.md:181-185` says the integration
  "is process-baseline material maintained by Act. Updates land as act-log entries (A6
  append-only)." The rendered doc's header says the same
  (`template/docs/INTEGRATION.md.jinja:11`: "Maintained by Act (append changes; don't
  silently rewrite)"). Rewriting the branch map at each release step, outside an Act
  act-log entry, is the kind of edit §Maintenance rules out. Criterion (b), "without
  contradicting that file's §Maintenance", can't be met with the brief's wording unless one
  of two things happens. Either the brief says the release-step update goes through Act (an
  act-log entry), or the patch also changes §Maintenance. Changing §Maintenance would be a
  second, unscoped edit. Choose one in the brief. As written, criterion (b) is a judgment
  call the brief has already decided in a way the source doesn't support.

- NEEDS-HUMAN — **"Live lines" may settle an open ADR question as a side effect.**
  `docs/design/adr/0020-bug-track.md:382-383` lists as **[OPEN]**: "Where the list of
  supported releases lives and who declares one: release branches only become candidates
  once an instance declares them". ADR-0020 §4 (`:130-131`) says the supported release
  branches are declared "in `pdca.toml`". `template/pdca.toml.jinja` has no such key today
  (no match for `supported|release`). A §2 prompt asking for "the branches that are live
  now" and when they're updated could be taken as that declaration. Then INTEGRATION §2
  becomes a second source of truth next to the planned `pdca.toml` list. The brief should
  say the prompt is informational and does not answer ADR-0020's open item, and it should
  link to it. Or the human should decide that this issue answers it.

- NEEDS-HUMAN — **ADR-0020 and the README disagree on when `release/X.Y` is created, and
  the brief leans on both.** ADR-0020 §4 (`0020-bug-track.md:130-131`): a release branch
  is "created when that release ships, not when its milestone opens". `origin/main:README.md:238`:
  "The first candidate cuts `release/X.Y` from `main`". The brief cites ADR-0020 §4 for its
  target and the README for the candidate model. The new 05 guidance ("cutting a candidate"
  as a release step that updates the branch map) agrees with the README and silently goes
  past the ADR. This is minor for a prompt that says "cite the project's own statement".
  Still, the brief should say which source the guidance follows, so Check doesn't flag the
  05 text as contradicting the ADR.

- NEEDS-HUMAN — (minor, scope completeness) **A third list of §2 items is left out.**
  `docs/01-render-and-integrate.md:94` summarizes item 2 as "per-area branch map, override
  convention, cross-version cherry-pick rules". The brief lists every touched file and
  doesn't mention this one. This line already leaves out master-vs-maintenance, so it's a
  partial summary and not a contract. Leaving it unchanged is defensible, but the brief
  should list it under out of scope so a reviewer doesn't count it as a missed edit.

I tried to fault the root cause, the success criterion's verifiability and the branch
target. They hold. The defect matches the issue body word for word. The repro (`sed -n
22,26p` and a `grep` for `candidate` with no matches) checks out on `release/0.60`. Criterion
(a) can be checked with a render-and-grep before and after the patch.

<!-- pdca:leaf-complete -->
