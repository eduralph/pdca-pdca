# Plan cases — issue 933 / publish-git-runs-nothing-the-publisher-planted

I enumerated these dimensions against `main` @ `3047b92`:

- **Session provenance:** no session, this bundle's session, a sibling's session, a session in an earlier or crashed process, or a stub.
- **Checkout set:** published this run, or reached by a session but not published this run.
- **Persisted record:** absent, unreadable, valid, forged, or an acceptance.
- **Change kind:** none, planted, the operator's own, or written by the driver (`branch.*`).
- **Checkout shape:** main checkout, a linked worktree, or with submodules.
- **Path:** new-PR, `Onto branch`, or dry-run.
- **Batch:** one checkout, or several.

The brief **does state a fail-closed rule** ("if the driver cannot tell … it refuses to publish into it, before its first git command there"). That is the right shape. The findings below are cells where a *listed* case overrides that rule in a state where the driver cannot actually tell, or where the brief stops short.

- NEEDS-HUMAN — **"Texts exist and no refusal stands → no session ran → publish as today" is inferred per bundle, but a plant comes from any session.** The brief says: *"Publisher is a stub, or the texts already exist and no earlier refusal stands → no session ran, so nothing to compare: publish as today."* Code: `_ensure_texts` starts the leaf only when this bundle's texts are missing (`publish.py:64-67`). The flow drafts every bundle's texts before publishing any (`flow.py:4937-4940`). The leaf keeps Bash and can reach any checkout by its path (`publisher_confine.py:36-41`). In three states the texts are present, no refusal is on record, and a plant still exists:
  - (i) A session ran in an earlier process that died or was killed (an unsandboxed leaf can kill its parent) before the comparison wrote anything. This contradicts the brief's own case *"Session failed, was interrupted … → the change still counts at the next publish"*.
  - (ii) In a standalone `pdca publish A`, A's session planted into checkout Y, which no bundle in that run publishes to. Later, B (texts already drafted) publishes into Y.
  - (iii) Same as (ii), but B's later run *does* start a session. The baseline "before the FIRST publisher session of the run" is then taken after the plant, so the plant becomes part of the baseline.

  The brief needs to say two things. First, which checkouts get a baseline: those the run's bundles target, or every configured `[publisher.checkouts]` path and sibling (`targets.py:41-49`)? Second, that the "a session started" fact is persisted *before* the session starts, not at refusal time. Only then is "a publisher session is known to have run" decidable after a crash.

- NEEDS-HUMAN — **The persisted record's forged and acceptance states are not covered.** The brief handles the record being *"absent, truncated or unreadable … once a publisher session is known to have run"*. But the publisher leaf is unsandboxed and can write any file the driver can (`publisher_confine.py:33-41`, "a narrowing of default reach, not a sandbox"). It can therefore:
  - delete the record, which removes the knowledge that a session ran;
  - rewrite it as a valid baseline that already includes the plant;
  - run the human's "accept the current state" action itself. The brief says only that accepting *"is an explicit human action, never something a re-run does by itself"*, and nothing stops the leaf from performing it.

  Out-of-scope already lists "the harness's own files" for *code*, not for this new record. Either name these as accepted residuals in docs 03, or say what protects them (for example, a record kept outside the leaf's reach, or a session marker written where the leaf has no write access).

- NEEDS-HUMAN — **Git commands before the refusal point, and dry-run.** The rule says the refusal comes *"before its first git command there"*. But `_fork_owner` runs `git -C <checkout> remote get-url` before `_check_repo` and before the `dry_run` branch, on both paths (`publish.py:365`, `publish.py:561`). The brief's dry-run case says *"nothing is run or refused; it prints its plan as today"*, and today that includes this git call. The comparison will also need its own git read in the checkout (`git config --list --show-origin` or similar). The brief should name which reads count as allowed before the check (pure config reads, with no `include` side effects), or move `_fork_owner` after the check. Without that, Do picks an order on its own and Check finds it.

- NEEDS-HUMAN — **"What counts as changed" leaves three checkout shapes unsaid.**
  - (1) The configured checkout is *itself* a linked worktree. `_check_repo` accepts a `.git` file (`publish.py:1598`, `(repo / ".git").exists()`). The hooks dir and `info/attributes` are then in the common dir, and its own `config.worktree` *is* read when `extensions.worktreeConfig` is set. The brief only covers "a linked worktree **of** the checkout".
  - (2) Submodules. A planted `submodule.recurse` is caught as config, but an existing operator `submodule.recurse=true` makes `checkout -B` run git in `.git/modules/*`, with that module's own `config` and `hooks`. Those are not in the listed set.
  - (3) Hook entries that are symlinks or subdirectories: the brief doesn't say whether "contents" means the link or its target.

  All three probably fall under the default rule, but only if the brief says the comparison refuses when the shape is one it does not model.

- NEEDS-HUMAN — **Concurrency on one checkout.** Two driver processes (two flow runs, or two instance repos whose sibling convention resolves to the same checkout, `targets.py:49`) each keep their own in-memory baseline and both write the cross-process record. The brief doesn't say whose baseline wins, or whether a second process's session start invalidates the first one's "nothing changed" verdict. One sentence would settle it: record the session start per checkout, and refuse if a session started that this process did not baseline.

Not findings: the batch hold (exit 3 through #926, other checkouts still publish), a missing checkout, the operator's pre-existing hooks (d), the `branch.<name>.remote` / `.merge` exclusion (e), the `Onto branch` path, and the post-refusal fold or merge (explicitly out of scope with a docs-03 obligation). Each is covered by a named leg or an explicit scope line.
<!-- pdca:leaf-complete -->
