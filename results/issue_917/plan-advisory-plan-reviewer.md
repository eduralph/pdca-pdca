Bash was unavailable in this run (every command failed with `apply-seccomp: write /proc/self/setgroups … Permission denied`); this review used Read, Grep and Glob only.

# Plan advisory — plan-reviewer (issue 917 / reviewer-sandbox-posture-visible)

What I checked and could not fault:
- **Root cause.** It matches the target. `_sandbox_expected` still requires an exemption before it emits reviewer/advisory rows (`doctor.py:255-259`). Every confined Check leaf is seeded `enabled` + `failIfUnavailable` whether or not an exemption is set (`leaves.py:4880-4886`).
- **Codex widening.** Codex `network_access` widening rides on argv (`leaves.py:4723-4724`).
- **Plan advisories.** They take no Check grant (`leaves.py:6051-6069`).
- **Descope.** Dropping the tracker's (a)/(d)/`DOWNSTREAM_OF_BRIEF` items is declared and attributed to a human ruling. The brief also requires annotating the tracker before publish.
- **Target and dependencies.** No `Depends on` is declared, and no `dependency-state.json` is present.
- **Citations.** Function citations resolve, but most `leaves.py` line numbers are about 3 lines early. For example, `_check_leaf_confinement` is at `:4651`, not `:4648`. `_advisory_leaf` is at `:5364`, `_REFUSED_ENV` at `:4541`, and the network append at `:4723`.

The remaining faults are below.

- NEEDS-HUMAN — **`--strict` does not fit the "WARN unblocks" design.** `doctor.run` escalates every non-OK row under `--strict`: `doctor.py:881` `if strict and r.non_ok`. Docs 01:492 say this is "for CI". So a recorded `posture_reason` gives WARN, and `pdca doctor --strict` still exits 1. In CI the reason can never unblock the run. The brief only says the WARN row is "rc unaffected" and `required=False` (brief line 21, Cases "WARN quoting it, rc unaffected"). It never says what `--strict` should do. The planner should either state that `--strict` failing on a recorded posture is intended, and add a test for it, or say how a WARN row is kept out of `non_ok`.

- NEEDS-HUMAN — **Existing test `:320` stops proving what it was written to prove, and the brief does not list it.** `test_an_exemption_on_a_bounded_leaf_makes_the_deps_required` (`test_doctor.py:320-327`) uses a claude reviewer with an exemption and no reason, and asserts `rc == 1` "a sandbox that cannot start is a REQUIRED failure". After the change, the new required MISSING posture row (unsandboxed_commands, no reason) makes rc 1 on its own. The test still passes, but it no longer shows that the `bwrap`/`socat` rows are required. The brief's rewrite list (brief lines 86-91) covers `:342/:352/:365/:390/:409` and leaves this one out. It should be rewritten to add a `posture_reason`, which isolates the deps rows, so the deps rows still have a red→green test.

- NEEDS-HUMAN — **The brief does not say what the widened `_sandbox_expected` does with a refused leaf.** The brief says the `bwrap`/`socat` rows fire "whenever any command-mode Check reviewer or advisory is confined" and must use `leaves._check_leaf_confinement` (brief lines 23, 97). That function raises `_LeafNotSpawned` in three cases (`leaves.py:4671-4672`, `:4679-4684`):
  - a claude argv outside the allowed shapes;
  - a leaf value that opens with `-`;
  - `NODE_OPTIONS`/`CLAUDE_CODE_RESTRICTED` set in the doctor's own environment.

  The brief covers the refused case only for the posture row (MISSING). It does not say whether `_sandbox_expected` catches the exception and treats the leaf as needing deps, or as not needing them. If it does not catch it, doctor crashes. The planner should name the behaviour and add a case.

- NEEDS-HUMAN — **Calling the spawn's reader from doctor prints spawn-time stderr lines.** `_check_leaf_confinement` prints the `leaves: [families.X] … ignored for this Check leaf` line (`leaves.py:4639-4648`, called at `:4686`) and the "names Claude Code" warning (`:4674-4677`). The brief has doctor call it at least twice per leaf: once in `_sandbox_expected` and once for the posture row. The same operator warnings would then print twice in `pdca doctor` output. The brief should require one call per leaf, or accept and test the duplicate output, so Do does not have to make that choice during review.

- NEEDS-HUMAN — **The fail-closed rule says "un-widened" but never says whether seeded network grants count.** A confined claude leaf also receives the project's `allowedDomains` / `allowLocalBinding` / `deniedDomains` (`leaves.py:3771-3775`, `:4831-4838`). Docs 05:702 itself lists "a network grant (`allowLocalBinding`, `allowedDomains`)". The brief defines a confined leaf as widened "iff `unsandboxed_commands` is non-empty" (line 14). But line 81 says anything the doctor "cannot show is … un-widened is MISSING". A reviewer could read `allowedDomains` as a widening the doctor silently passes. The brief should state explicitly that the network-key grants are not a posture widening, and give the reason: they are domain-scoped, and docs 05 calls them strictly better.

- NEEDS-HUMAN — **One docs line that goes stale is not in scope.** `docs/09-configuration-reference.md:18` says "`[leaves.sandbox]` takes **both** of its keys under one header". Once `posture_reason` exists it is three keys. The docs item (brief line 25) lists only `:173`.

> **pdca:** Bash was unavailable to this reviewer. The vendor sandbox could not start on this host, so every Bash call it made failed before running (`apply-seccomp: write /proc/self/setgroups (nested userns is capability-restricted; caller must provide CAP_SYS_ADMIN): Permission denied`) and it ran no commands; this review was delivered without Bash.

<!-- pdca:leaf-complete -->
