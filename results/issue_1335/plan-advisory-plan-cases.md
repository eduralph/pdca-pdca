# Plan cases: unsaid cells

Enumerated: which bundle changed (own / existing sibling / new / archived), the two texts, the
scaffold's place, how the session ends, the record's state, the kind of publish (direct / flow
wave / dry-run / unconfined), and what a later command does. Most cells are covered. `notes.json`
and `sources/` were not in my inputs, so nothing here is checked against the tracker thread.
#1334's patch and v2 were not available either: code refs are to the target at `0c5b5d8`, and a
cell v2 already handles is still unsaid in the brief.

Default rule: stated once (last item of **Cases**), and it fails closed. It speaks only of "a bundle
[...] that was signed off", so it does not decide the first finding.

- NEEDS-HUMAN — **A sibling bundle that was already there at launch.** The brief covers the session's own bundle ((a), (c)) and an `issue_*` "that was not there at launch" ((e)). It never says whether an existing sibling is recorded and compared, though **Scope** says "anything of the bundles". By the brief's own Defect, a deny by name cannot cover a new name, so these stay open:
  - A new `stack-base` in an accepted sibling. In a wave, all drafts run first and the pushes follow (`flow.py`, `drafted` / `ready` / `_publish_bundle`), and the comment there says "a later bundle's leaf can touch an earlier bundle's artifacts". Bundle A's own comparison is over when B's session writes to A.
  - An existing PLANNED sibling given a new `patch.diff`, `check-gates.json` and `SUMMARY.md`. It then reads COMPLETE (`state._state` goes by which files exist), but it is not new, so (e) misses it.
  - The same in two sessions: the first makes `issue_7` unsigned, which (e) ignores; the second signs it off, when it was "there at launch".
  - A new `publish.json` in a `Stacks on` parent. Publish takes the child's PR branch base from it (`publish.py:1114-1127`), with the child's own bundle unchanged.

  Decide: which existing bundles are recorded, which one stops (the changed one, the publishing one, or both), and what happens when a parallel run legitimately writes to one of them. Recording all of them stops publish on every parallel run; recording none leaves the listed holes.

- NEEDS-HUMAN — **After a forged bundle (e): the publishing bundle, the batch, and the other commands.** (e) stops "this publish" and makes a later publish of the forged bundle refuse. Unsaid:
  - Does the publishing bundle publish on its next run, or does its record stay until a person acts?
  - In a flow wave, do the other bundles go on? The batch case names only "a changed bundle" and "a moved bundle root".
  - Does the forged bundle read `HELD` for every command, as (c) says for (a), or does only `publish` refuse? `merged.py:66` and `flow` read other bundles' state too.
  - What lifts it when the operator deletes the forged directory and not the record?
  - Does "signed off" mean `COMPLETE` only? `state()` answers `HELD` before it looks at the files (`state.py`, `state`), so a new entry that is held needs a stated answer.

- NEEDS-HUMAN — **The scaffold in a directory below the bundle, not at its top.** (f) tolerates `.claude/.cc-writes` only as an entry of the bundle, and **Cases** says a changed "directory's content" stops publish. The **Verification posture** reports that Claude Code left the scaffold inside a `.git/objects` "it had only changed into". So a session that runs `cd` into the bundle's `gate-logs/` or an `iteration-v<N>/` could leave it there, and would be stopped: the same false stop (f) exists to remove. Decide: tolerate the same exact shape at any depth, or stop there on purpose and say so. The sign-off check by hand only changes into the bundle itself.

- NEEDS-HUMAN — **A text that is a link, when no session is opened.** **Cases** puts (d) "after the session" and (h) "before it". When both texts exist, `_ensure_texts` starts no session (`publish.py:94`), and `_has_texts` / `_read_texts` follow links (`publish.py:79-88`). Unsaid:
  - The second publish after (d) stopped the first one, or after a driver killed once the link was planted. (c) promises persistence for (a) and (b) only, and the texts are the two entries the comparison leaves out.
  - The flow's validation pass (`draft=False`) and T4, which read the texts after a later bundle's session (`publish.py:1610-1628`).
  - A link the operator made, and one under an unconfined publisher, where (i) says "as before".

  Decide: check at every read of the texts, or only around a confined session with the finding kept on record.

- NEEDS-HUMAN — **Which bundles the "way to the bundle" record stops.** (c) says that after (b) "a later publish refuses before it reads anything of a bundle". It does not say whether that is any bundle under the root or only the one whose session ran. The two (b) cases differ: a swapped `results/` misleads every bundle, a renamed bundle directory only one. Also unsaid: two live publishes of different bundles under one root. The live-driver case is written for "that bundle", so if this record is shared per root, one publish could refuse or clear the other's; (g) tests only two publishes of the same bundle.

- NEEDS-HUMAN — **(h) under `--dry-run`.** Today a dry run whose checkout record cannot be written starts no leaf and still goes on without texts (`publish.py:101-107`). (h) says only that "the leaf is not started", and the dry-run case only "compared the same". Say whether a dry run goes on when the bundle cannot be put on record, or returns non-zero.

<!-- pdca:leaf-complete -->
