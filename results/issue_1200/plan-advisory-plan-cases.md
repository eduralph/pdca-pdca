# Plan cases — advisory review of `installable-package-proposal-core` (#1200, re-plan 2026-12-16)

Lens: coverage. Dimensions enumerated:

- **(A) the deliverable's own inputs on Do's base:** 0009 free or taken; #1199 open or merged, so the 0008 row is absent or present; #1201 open, closed or merged; PyPI names free or registered; base facts drifted or not.
- **(B) the inputs of the four DECIDED invariants the proposal must state:**
  - the hash record: matches / mismatches / absent / unreachable / deleted;
  - the install source: PyPI wheel / sdist / editable or source checkout / ejected render;
  - the install mode: user / service account / root-owned / cannot be determined;
  - the release sequence: first-ever release is an RC / a final exists / last final yanked by the project / removed by PyPI.

Dimension (A) is fully covered:
- Numbering covers 0009 being taken ("take the next free number above it … Never hold").
- Criterion 4 and the Ordering note cover #1199 merging ("after the highest-numbered row on Do's base").
- Criterion 3 covers #1201 in any state, because the companion is linked by issue only.
- "Facts that moved" covers drift and PyPI registration, and its "A moved fact never blocks Do" is a stated default rule. On the base, `3192c44` is HEAD, the index ends at the 0007 row (`docs/design/proposals/README.md:27`), and no 0008 or 0009 file exists.

For anything not decided, the brief also has a stated document-level default: an undecided point goes to Open questions with options (brief lines 403–406). The findings below are all in (B). In each one, an input cell falls *inside* one of the four points that "must be DECIDED, never deferred" (lines 44–55). That means the generic default (defer to Open questions) collides with the P1 rule, and the brief does not say which one wins.

- NEEDS-HUMAN — **No default rule where the Open-questions fallback meets the four DECIDED points.**
  - Line 55 makes deferring any of the four a P1. Lines 150–185, though, put several cells *of those same invariants* into "Deferred to implementation":
    - "what happens offline";
    - "how the driver detects which install mode it is in";
    - "an initial RC must not reach plain installs".
  - The brief never says whether a deferred *cell* of a decided invariant counts as deferring the invariant.
  - Without one rule, two things are left to chance: Do picks a policy for each cell, and the Check reviewer can call any of those choices a P1 "deferral" or a P1 "overclaim" (line 142). That is the pattern that has cost rounds before.
  - Suggested rule for the brief: *"Every case an invariant does not name fails closed in the hardened modes and keeps today's behaviour in user mode; the mechanism that gets there is deferred."* Or any other single rule the human names.

- NEEDS-HUMAN — **Hash-record state beyond "mismatch" is unsaid (item 4's DECIDED tamper invariant).**
  - The brief decides only one state: "A mismatch fails closed in every mode" (line 297).
  - Three record states are left open:
    - **absent**: the GitHub release has no record, or the release was deleted. The brief's own cited source says "the release deletable" (`docs/design/proposals/draft/0006-least-privilege-agent-identity.md:567-570`).
    - **unreachable**: offline, or the GitHub API fails.
    - **unverifiable**: no attestation or signature (line 165 lists this only as "whether").
  - The brief's nearest precedent points the *other* way: the `doctor` PyPI-index warning "warns and fails open when the index cannot be reached" (lines 183–185). A builder may copy that onto the hash record.
  - The target's own precedent is fail-closed: `template/src/pdca_harness/leaves.py:668-670` (`_root_owned_unwritable`: "Any error ⇒ False: an unprovable path is not trusted").
  - The brief should state the invariant-level answer: does an absent or unreachable record fail, warn, or fail only in the hardened modes? Only the fetch and cache mechanism should be left deferred.

- NEEDS-HUMAN — **Install source vs the release hash record: only the PyPI wheel and the eject are covered.**
  - Line 316 exempts rendered (ejected) source from the record.
  - Nothing is said for:
    - a local sdist build in user mode (line 318 forbids sdists only in the privileged modes);
    - an editable or source-checkout install (`pip install -e`, how contributors and the target's own `tests/` run the driver);
    - a wheel built locally from a tag.
  - None of these has a release record that is guaranteed to match. Under "a mismatch fails closed in every mode" they either stop every cycle or need an exemption that the brief has not granted. An exemption by install source would also reopen the "positively identify the driver location" cell (line 159).
  - The brief should name which install sources tamper detection applies to, and what a non-release install does: refused, warned, or treated as an eject.

- NEEDS-HUMAN — **Install mode "cannot be determined" has no rule.**
  - The confinement row fails closed in the hardened modes and warns in user mode (lines 302–306). Mode detection itself is deferred (lines 166–167).
  - Unsaid:
    - the cell where the driver cannot tell which mode it is in;
    - a mixed case, such as a service-account install whose venv a leaf user can still write.
  - The v1 brief (`notes.json` body) had "doctor fails closed when it cannot positively identify where the running driver was loaded from". The re-plan dropped that sentence without a replacement.
  - Under the line-142 "overclaim" rule, a draft that silently falls back to the user-mode WARN is a P1 candidate.
  - Related, smaller cell: `doctor --strict` already escalates WARN rows (`template/src/pdca_harness/doctor.py:287-289`). The brief does not say whether the user-mode confinement WARN is escalated under `--strict`.

- NEEDS-HUMAN — **Narrowed RC invariant: "first-ever release is an RC" is listed as deferred, but it is a cell of a DECIDED invariant.**
  - Lines 51–53 and 196–200 decide that nothing the project does may leave an RC as what a plain `pip install` selects.
  - Uploading an RC before any final exists is a project action. pip's default accepts a pre-release when no final release satisfies the requirement, so that upload would break the invariant directly.
  - Yet line 174 lists "an initial RC must not reach plain installs" under *Deferred to implementation*. Line 396 also rejects "keeping RCs off public PyPI".
  - The brief should say what the policy is (for example, no RC is published to PyPI before the first final, or the first release is a final) so that Do does not have to invent one. Otherwise the decided invariant and the rejected alternative contradict each other in the cell that matters most.
  - The yank and deletion cells are covered: the project's yank of the last final is inside the guarantee, and PyPI's own removal is outside it (lines 196–200).

<!-- pdca:leaf-complete -->
