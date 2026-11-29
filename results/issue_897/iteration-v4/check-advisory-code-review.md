# Advisory code review — issue_897 (publisher spawn holds no host credential)

Overall, I found no correctness bug that blocks this patch. I checked the four places most likely to hide one, and all four are sound:

- **Env drop in `_invoke`** (`template/src/pdca_harness/leaves.py:657`). The drop runs before the overlay. When neither `env` nor `drop_env` is given, it still passes `None`, so the other leaves see no change.
- **`commit_base_ref` refactor** (`template/src/pdca_harness/publish.py:752`). It gives the same answer as the old inline code in `publish.publish` and `_publish_stacked`, branch by branch: onto, then wave tip outside merge mode, then `origin/<stack_branch>`, then `<base_remote>/<base>` taken from the same `_resolve_target`.
- **Copy cleanup** (`leaves.py:4764-4797`, `:4831-4835`). Every path is covered: a failed step, Ctrl-C while the copy is built, and Ctrl-C while the session runs.
- **Scrub env** (`leaves.py:4682-4711`). The leaf gets `GIT_ALLOW_PROTOCOL=none`, which closes the push-to-a-local-path hole from round 1. Only the copy build gets `file`.

The tests drive the real spawn. Every carry-forward item from rounds 1–3 has a test for it (push into the primary by path, diff of added and renamed files, Ctrl-C during the build and during the session, sweep).

Findings. All are minor and none blocks accept:

- `template/src/pdca_harness/leaves.py:4766` — The copy assumes `git clone <primary>` copies **every** object in the primary, including the ones only `refs/remotes/origin/*` points to. A normal local clone does this, because it hardlinks the whole objects directory. A **shallow** primary is different. git prints "source repository is shallow, ignoring --local" and falls back to the `file` transport. That transport only brings over objects reachable from branches and tags, so the `origin/<base>` commit can be missing. When that happens the copy fails closed: the leaf is not grounded and the stderr note says why. Nothing leaks, so this only loses grounding on CI-style shallow checkouts. Not worth a round on its own. If it matters later, one more step would cover it: fetch `sha` from the primary into the copy before `checkout`.
- `template/src/pdca_harness/sweep.py:120` / `:273` — If the driver is killed after `mkdtemp`/`clone` (`leaves.py:4764-4766`) but before the marker is written (`leaves.py:4769`), the copy has no marker. Every later sweep then reports it as "not a marked publisher copy — not ours to remove", and it is never reclaimed. The same message also shows, wrongly, for a live driver's copy while it is still mid-clone. The window is short, and keeping an unmarked directory is the safe choice. Just be aware the message may be wrong in that one case.
- `template/src/pdca_harness/publish.py:261` vs `:768` — Two places still decide whether a bundle is cut from the recorded line tip. `cut_from_tip` in `publish.publish` decides it for the host-CI and line-tip-refusal logic, and the wave-tip branch in `commit_base_ref` decides it for the ref. The rules match today. If one changes without the other, `checkout_base` and `cut_from_tip` would disagree. Optional fix: have `publish.publish` derive `cut_from_tip` from the same place, for example `checkout_base == wave_tip`, or a helper that returns both values.

No NEEDS-HUMAN items. Nothing here needs an architecture decision, and none of the three is worth sending back to Do on its own.

<!-- pdca:leaf-complete -->
