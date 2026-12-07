- **Slug:** doctor-sandbox-deps-linux-gate
- **Defect / goal:** `pdca doctor` emits the `bwrap` and `socat` REQUIRED rows (`template/src/pdca_harness/doctor.py:966-971` on `main` @ `0304352`, from `_SANDBOX_DEPS` at `:187`) whenever `_sandbox_expected` (`:361`) holds, on every platform. Only the nested-userns probe is Linux-gated (`:978`). Claude Code's macOS sandbox uses neither bwrap nor socat. So a macOS instance where the sandbox is expected (a confined claude Check leaf, an exemption, or a claude plan-advisory) gets two false REQUIRED MISSING rows, and doctor fails.
  - **Goal.** The bwrap/socat rows are not emitted on macOS (`sys.platform == "darwin"`). They stay on every other platform, Linux and native Windows included.
  - **Why not "Linux only".** On native Windows Claude Code's sandbox does not run at all (`docs/05-check.md:962-963`), so every seeded `failIfUnavailable` claude leaf refuses to start. Today's REQUIRED MISSING rows at least fail doctor there. A Linux-only gate would drop them and let doctor pass while every claude leaf refuses: the false-security outcome the comment at `doctor.py:959-965` says the rows exist to prevent. Their apt hint is wrong for Windows, but that hint is unchanged here (out of scope).
- **Success criterion:** In the gated suite (`template/tests/test_doctor.py`):
  - **darwin (red).** With `sys.platform` faked to `"darwin"`, `_have` faked False for both tools, and an instance where `_sandbox_expected` is true (a claude plan-advisory leaf), doctor's output holds no `bwrap (` row, no `socat (` row, and no REQUIRED MISSING from either. The `== leaf sandbox ==` header is still printed: it is NOT gated by this change, and no row replaces the dropped ones.
  - **linux (guard).** With `sys.platform` faked to `"linux"` and `_have` faked False for both, both rows are REQUIRED MISSING with the existing apt hint, as today.
  - **win32 (guard).** With `sys.platform` faked to `"win32"` and `_have` faked False for both, both rows are REQUIRED MISSING, as today.
  - The nested-userns row is unchanged on all three platforms: still only on Linux with a `bwrap` present (`:978`).
  - **Existing cells stay host-independent.** Every existing cell asserting the bwrap/socat rows goes through the `_deps` helper (`test_doctor.py:302-313`), which `_ready` (`:351-358`) also calls. None of them pins the platform today: `:383-384`, `:398`, `:408-409`, `:497-498`, `:629`, `:714` and `:741-742` don't, and only `:506` and `:521` patch it themselves. `_deps` pins `doctor.sys.platform` to `"linux"` by default, through a `platform: str = "linux"` parameter that the new cells set to `"darwin"` / `"win32"`. The existing cells then assert the Linux behaviour on any host, macOS included. The `test_doctor.py` suite passes.
- **Repo + branch target:** eduralph/pdca-harness @ main (main only; no backport)
- **Provenance (thread):** this bundle has no `notes.json`. The defect and the darwin red cell come from the human's #1030 v7 sign-off ruling, item (c): "the doctor bwrap/socat rows gated on Linux (…), with its darwin red cell". The ruling is in `/home/eddie/development/pdca-harness/pdca-pdca/results/issue_1030/iteration-v7/SUMMARY.md` §9, `:189` onwards. The split is confirmed at the Plan of 2026-12-06 (`/home/eddie/development/pdca-harness/pdca-pdca/results/issue_1030/split-proposal.md`, child-2). The ruling's "gated on Linux" is narrowed here to "skipped on macOS" for the win32 reason above. That is a Plan decision for the human to confirm at sign-off.
- **Reproduction:** In `template/` on `main` @ `0304352`, fake `sys.platform = "darwin"` and `_have` returning False, then run doctor on an instance with a claude plan-advisory leaf. The output holds `bwrap … MISSING` and `socat … MISSING`, both required.
- **Scope (one logical fix) / out of scope:**
  - **In scope:**
    - the platform gate on the `_SANDBOX_DEPS` rows in `doctor.py` (`:966-971`);
    - the `platform` parameter on `test_doctor.py`'s `_deps` helper (default `"linux"`);
    - **both** docs that describe the rows without a platform qualifier (required edits):
      - `docs/05-check.md:972-975`, "There it looks up `bwrap` and `socat`": say it is not done on macOS, whose sandbox needs neither, and keep "It prints `== leaf sandbox ==`" true;
      - `docs/08-command-reference.md:405-410`, "the leaf sandbox's dependencies (`bubblewrap`, `socat`) …": add "(not on macOS)".
  - **Out of scope:**
    - counting claude builders in `_sandbox_expected` (#1054);
    - #950's installer and probe internals, including the `_USERNS_FIX` text;
    - any macOS-specific sandbox check, or any row in place of the dropped ones;
    - gating the `== leaf sandbox ==` header;
    - a Windows-specific hint or row;
    - `leaves.py`.
- **Cases:** One row per `sys.platform` value; every value not listed behaves like `linux`.

  | `sys.platform` | `_sandbox_expected` | bwrap/socat rows | userns row |
  |---|---|---|---|
  | `darwin` | true | none (header only) | none |
  | `linux` | true | as today (REQUIRED) | as today |
  | `win32` | true | as today (REQUIRED) | none |
  | any | false | no section, as today | none |
- **External dependencies:** none
- **Test file:** `template/tests/test_doctor.py` (new cells appended, plus the `_deps` helper's `platform` parameter)
- **Difficulty:** low
- **Falsifiability:** The C4 gate (`engine/scripts/run-verify.sh`) reverts only the production hunks and keeps the test file, with the helper change, in place. On revert the darwin cell is red: both rows are present and REQUIRED MISSING. The linux and win32 cells, and the existing cells with the helper's `"linux"` pin, are green before and after. They guard against over-gating. The base is `main` @ `0304352`: this bundle has no prerequisite, so no `$PDCA_VERIFY_BASE` is set.
- **Citations expected:** Do cites `path:line` on the target branch. Peers:
  - `doctor.py:966-971` (the rows);
  - `:978` (the existing platform gate, the shape to mirror);
  - `:187` (`_SANDBOX_DEPS`);
  - `:361` (`_sandbox_expected`);
  - `test_doctor.py:302-313` (`_deps`), `:506` (an existing `doctor.sys.platform` patch).
- **Supersedes:** none
- **Ordering note:** wave 1 of #1030's split, parallel with #1052. They share no file: #1052 touches `worktree.py`, `sweep.py`, `leaves.py`, `docs/04-do.md` and `docs/07-crosscutting.md`, not `doctor.py`, `test_doctor.py`, docs 05 or docs 08. It has no external edge. #1054 depends on it (both edit `doctor.py`).

Plan-review response (2nd pass): (1) existing cells are made host-independent by a `"linux"` default pin in `_deps`, covering every bwrap/socat assertion (all go through `_deps` / `_ready`); the C4 gate keeps test files in place on revert, so the helper edit is safe; (2) both docs (05 `:972-975`, 08 `:405-410`) are now required edits; (3) win32 is kept as a REQUIRED-MISSING guard by gating on darwin only, with a cell, and that narrowing of the ruling's wording is flagged for sign-off; (4) the header stays on darwin, with no row and no header gate, stated in the criterion and the Cases table; (5) provenance now cites the #1030 v7 §9 ruling item (c) and the split proposal by absolute instance path, and the parallel claim is checked against #1052's file set.

## Iteration 1 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 1): rebuilding for the implementation-level findings — C5 Causal adequacy — Protect the header-only contract in the Darwin test — the patch removes the false requirement at its source, but the test still passed when I inserted a differently named REQUIRED MISSING row under that header (`template/src/pdca_harness/doctor.py:970`, `template/tests/test_doctor.py:895`).; T3 Runtime — Decide whether to refresh the broad runtime evidence on a clean host — both frozen legs failed the publisher PATH assertion, while the local suite failed only an untrusted host `bwrap` check that also fails on the unpatched base (`template/tests/test_leaf_workspace_admission.py:1462`, `template/tests/test_leaf_sandbox_install.py:1299`, `gate-logs/T3-suite.log:3519`).. Deferred, not addressed here: 6 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Failing gate: T3 runtime: render/update-compat + offline driver suites (advisory) — root suite FAILED (rc 1), driver suite FAILED (rc 1)
- Full previous attempt preserved in `iteration-v1/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 2 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 2): rebuilding for the implementation-level findings — T3 Runtime — Decide whether to refresh the broad runtime evidence on a clean host — both frozen legs failed the Claude publisher PATH assertion, and both local suite legs failed only the optional real-bwrap check, which also failed on the production base (`gate-logs/T3-suite.log:3519`, `template/tests/test_leaf_workspace_admission.py:1462`, `template/tests/test_leaf_sandbox_install.py:1299`).; T5 Judgment — Isolate the Darwin test from unrelated REQUIRED core checks — making only `make` unavailable left the sandbox section correctly empty but broke the whole-command exit-code assertion, so test success depends on host tooling unrelated to this contract (`template/tests/test_doctor.py:948`, `template/src/pdca_harness/doctor.py:870`).. Deferred, not addressed here: 6 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Failing gate: T3 runtime: render/update-compat + offline driver suites (advisory) — root suite FAILED (rc 1), driver suite FAILED (rc 1)
- Full previous attempt preserved in `iteration-v2/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 3 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 3): rebuilding for the implementation-level findings — T3 Runtime — Decide whether to refresh the broad runtime evidence on a clean, release-tagged Linux checkout. Both frozen legs failed the Claude publisher PATH assertion, while both local legs failed only a host `bwrap` trust check reproduced without the fix (`gate-logs/T3-suite.log:1466`, `gate-logs/T3-suite.log:3495`, `template/tests/test_leaf_sandbox_install.py:1299`).. Deferred, not addressed here: 6 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Failing gate: T3 runtime: render/update-compat + offline driver suites (advisory) — root suite FAILED (rc 1), driver suite FAILED (rc 1)
- Full previous attempt preserved in `iteration-v3/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).
