# Build notes — issue 920, iteration 5 (Do)

These notes are for the human at sign-off; the reviewer does not see them.
Line references:

- **`leaves.py:N`**: `template/src/pdca_harness/leaves.py` on the patched tree. That tree is base + `patch.diff`, and the base is `71eeff3`, the bundle's `stack-base` `pdca-integration/main-rb17cae9d7f76`.
- **"base :N"**: the same file on `71eeff3` before the patch.
- **"fold :N"**: the local #1029 fold with this patch ported onto it (§0).

Tests are cited as `test_do_input_hold.py:N` (new) and `test_evidence_provenance.py:N` (one cell changed).

---

## 0. Base, and what I could not do

The brief builds this slice on `$PDCA_VERIFY_BASE`, the wave fold holding #1029's accepted result (brief: Success criterion, Depends on: 1029, Citations expected). That fold does not exist:

- **#1029 is accepted but unpublished.** `pdca status` shows `COMPLETE issue_1029 [unpublished]`, and `results/issue_1029/SUMMARY.md` §9 was signed 2026-11-30.
- **No remote ref holds it.** None of `origin/main` @ `cb3131b` or the five `origin/pdca-integration/*` refs has `template/tests/test_builder_sandbox.py`, which #1029 adds. I checked the live remote today with `git ls-remote`, without fetching: it lists exactly those six heads, at the same commits as the local remote-tracking refs.

**What I did:**

- **`patch.diff` is against `71eeff3`.** That is the tree the driver gave me (`$PDCA_WORKTREE` HEAD, the bundle's `stack-base`), and the tree Check rebuilds. C4, T2, T3 and C5 all ran on it (§9).
- **I built a local fold and ported the patch onto it.** The fold is `71eeff3` + `results/issue_1029/patch.diff`, which applies cleanly; its tree object is `6121cac`. The port is `.scratch/patch-on-1029-fold.diff` (numstat: docs +56/−25, leaves.py +443/−71, test_do_input_hold.py +837, test_evidence_provenance.py +5/−2). It applies cleanly to the fold. Results on the fold are in §9.
- **`patch.diff` itself does NOT apply to the fold.** `git apply --check` fails at `docs/04-do.md:398` and `leaves.py:3048`. #1029 rewrote the same launch block and the same docs paragraph.

**Conflict resolution in the port (fold :N):**

- `_bring_in` takes both new parameters: `(…, hold: _Hold, *, refuse_with: str = "")` (fold :3395-3396). My refusal is checked first, then #1029's `refuse_with`.
- #1029's inner `try/finally: redirects = _after_builder(…)` stays as it is. My `except _RetryHalt` follows it (fold :4550). So #1029's git-redirect check still runs once per Do, before the halt is handled.
- The hold is taken right after the fold's own `before = _bundle_listing(…)`, as the brief asks (fold :4515). On the fold that is after #1029's moved `_record_loop_attempt`.
- Docs 04 keeps #1029's "#977 lands in four parts" structure, with my wording changes applied.

NEEDS-HUMAN external dependency: issue_1029-folded — the brief's base (`$PDCA_VERIFY_BASE` = the wave fold holding #1029's accepted result) does not exist on origin, because #1029 is COMPLETE but unpublished. This patch was built and gated on `stack-base` 71eeff3 (no #1029). Its port to a local fold (71eeff3 + results/issue_1029/patch.diff) is `.scratch/patch-on-1029-fold.diff`, verified there (§9). C4 has not run on the real fold, and `patch.diff` does not apply to it. Once #1029 is folded, either re-run this Do on that fold, or use the port as `patch.diff` and re-run Check.

```toml
[[doctor.checks]]
id    = "issue_1029-folded"   # #920's `Depends on: 1029` — its stack-base must hold #1029's accepted result
cmd   = "git -C ../pdca-harness cat-file -e \"origin/$(cat results/issue_920/stack-base):template/tests/test_builder_sandbox.py\" 2>/dev/null"
hint  = "#920 builds on a fold holding #1029's accepted result (brief: Depends on 1029). Publish #1029, fold it into the wave's integration branch, record that branch in results/issue_920/stack-base, then re-run #920's Do (or apply results/issue_920/.scratch/patch-on-1029-fold.diff there)."
level = "MISSING"
```

I tested the row today: it exits 128 (missing), and a control path that exists exits 0. It parses with `tomllib`. The row covers this one bundle's dependency; drop it once #1029 is folded.

### `_put_back`: why mine is not #1029's, and why it is renamed

The brief allows reusing #1029's `leaves._put_back` "only if the fold has it with the stated contract; otherwise Do writes its own and says so". I wrote my own. Here is why.

#1029's accepted patch defines `_put_back(p, want: bytes | None)` (`results/issue_1029/patch.diff:917`; fold :4201). It is not usable here:

1. It is not on the base the driver gave me (`71eeff3`).
2. It does not restore permission bits. A held `0o600` `notes.json` would come back at `0o666 & ~umask`.
3. It has no tree put-back (criterion (a), "a directory is put back with its full tree").
4. It renames a directory aside and **deletes it before** `os.replace(tmp, p)`. A failed replace, or a Ctrl-C in between, leaves `p` missing. That is the very hazard of the iteration-4 `_swap_in` P3.
5. It catches only `Exception`, so a Ctrl-C leaves its temp file behind.

Mine is `_put_back_file(p, want, mode=None)` (`leaves.py:2937-2959`). It keeps the stated contract:

- a short random temp name, `.pdca-put-back-` plus 12 hex characters, never derived from `p`;
- `open(…, "xb")`;
- `os.replace`, through `_swap_in`;
- it never raises an `Exception`.

It adds three things: the mode (`_give_mode`), a swap that never leaves the entry missing (`_swap_in`), and re-raising a `KeyboardInterrupt` once its temp file is gone.

**The rename.** In iteration 4 mine was also called `_put_back`. The two patches touch different hunks, so a fold merges them with **no textual conflict**, leaving two `def _put_back` in one module, and the later one wins. Either way the failure is silent:

- If #1029's call `_put_back(f, None)` reached mine, it would hit `fh.write(None)`. The TypeError would be swallowed and False returned, so the entry is not put back or removed, without a word.
- If my 3-argument call reached #1029's, a TypeError would surface inside `_clean_after_builder`, whose `except Exception: pass` hides it.

Renaming cost two lines: the def at `:2937` and the one call at `:3092`, plus the docstring at `:3090`. On the fold both functions now live side by side (fold :2945 and :4201).

---

## 1. What changed, where (base → patched)

**`template/src/pdca_harness/leaves.py`** (+443/−70; all hunks start at `:2587`, so the retry wrapper `:837-949` is untouched):

| What | patched | base | fold |
|---|---|---|---|
| Section comment: put back from bytes held in memory; other bundles are #1038's | `:2587-2591` | `:2587-2589` | — |
| `_PUT_BACK_PREFIX`; `_HOLD_FILE_MAX = 1<<20`, `_HOLD_TOTAL_MAX = 64<<20` | `:2600`, `:2604-2605` | after `:2597` | `:2608`, `:2612-2613` |
| `_RetryHalt(BaseException)` | `:2622-2632` | after `DoRefused` `:2604` | `:2630` |
| `_content`: `O_BINARY` (Windows reads bytes, not text) | `:2725` | `:2700` | `:2733` |
| `_Audit.changed` / `_audit_bundle` docstring: changed entries are now put back | `:2789`, `:2798-2801` | `:2767`, `:2776-2778` | — |
| `_audit_known` (by-name audit of an unlistable bundle) and `_audit_or_known` | `:2815-2837` | new | `:2823`, `:2838` |
| `_scrub_planted` uses `_delete_aside` (same behaviour, deduplicated) | `:2859` | `:2811-2819` | — |
| Put-back block | `:2877-3160` | new, after `_odd_past_plan` (`:2836`) | `:2914-3168` |
| `_planted_line`: the not-put-back wording becomes `_put_back_said`; adds the unlisted clause and its next step | `:3163-3213` (`:3174-3177`, `:3187`, `:3203-3205`) | `:2837-2876` (`:2852-2856`) | `:3171` |
| `_bring_in(…, hold)`: by-name audit, carried take-outs, `hold.settle`, refusal when unlisted; the read-back undo puts back too | `:3387-3458` (`:3405-3409`, `:3419-3422`, `:3439-3446`) | `:3051-3121` | `:3395` |
| `_clean_after_builder` → `_after_builder_line` (put back, carry, unlisted) | `:3461-3488` | `:3124-3143` | `:3474`, `:3488` |
| `_do_build_command`: hold after the listing; `prompt_for` retry check; `except _RetryHalt`; `hold` passed to every clean-up | `:3625`, `:3631-3639`, `:3652-3668`, `:3675`, `:3684-3685`, `:3690`, `:3695-3697`, `:3706` | `:3193`; listing `:3273`, `prompt_for` `:3279` | `:4413`; `:4515`, `:4525`, `:4550` |

The put-back block (`:2877-3160`) contains:

- `_is_snapshot` `:2888`
- `_delete_aside` `:2893`
- `_swap_in` `:2906-2924`
- `_give_mode` `:2927-2934`
- `_put_back_file` `:2937`
- `_put_back_tree` `:2962`
- `_entry_nodes` `:2994`
- `_read_held` `:3019` (`O_NOFOLLOW`, `O_NONBLOCK`, `O_BINARY`)
- `_Hold` `:3041`, with `settle` `:3055` and `before_retry` `:3069`
- `_put_back_entry` `:3089`
- `_take_hold` `:3095-3140`
- `_put_back_said` `:3143`

**`docs/04-do.md`** (+56/−25), §"Where the builder writes, and what holds Do back (issue #976)" (`:333`; fold :494):

- **`:373-395`**: the hold intro (the driver now also reads the bytes into memory, `:376-379`); the put-back bullet replaces "named, not put back (#920)"; the rubric bullet.
- **`:397-405`**: the retry paragraph.
- **`:407-415`**: "What is named but not put back" (the limits, a put-back that fails, unreadable at launch).
- **`:417-426`**: the one line, Do's own files, and "the same clean-up and put-back" on failure or Ctrl-C.
- **`:428-456`**: "What this does not cover yet":
  - "(and before each retry)";
  - the siblings are "#1038's" (base `:413` said "go to #920");
  - kill -9, plus a second Ctrl-C;
  - an unlistable bundle;
  - an unwritable bundle;
  - the over-limit residual.

The docs file has no template twin.

**Tests:**

- `template/tests/test_do_input_hold.py`: new, 28 cells.
- `template/tests/test_evidence_provenance.py:703-714`: exactly one cell changed, `test_a_survivor_changed_during_do_is_named_and_do_raises`. It now asserts that `tracker-comment.md` reads its launch bytes and that the line says "was put back" and not "not put back".

---

## 2. Iteration-4 carry-forward: how each item is addressed

### C5 — recover known entries when listing fails, and name any failed recovery

**Cause.** v4 audited with `os.listdir`. When the builder left the bundle unlistable, `_audit_bundle` raised. `_bring_in` then refused without putting anything back, and `_clean_after_builder` swallowed the error, so `notes.json` stayed forged and unnamed.

**Fix.** `_audit_known` (`:2815-2827`) re-reads by name every entry of the pre-launch listing `before`, plus the Do-owned paths and the close marker. Reading by name needs only search permission on the directory. `_audit_or_known` (`:2830-2837`) falls back to it whenever the listing raises. Every audit after the builder now goes through it:

- `_bring_in` `:3405`, and the read-back undo `:3439`;
- `_after_builder_line` `:3481`, which covers a failed or raised builder, a Ctrl-C, and the retry halt `:3661`.

Each changed entry then goes through the normal `_Hold.settle` and is named put back or NOT put back.

**Why a bundle that cannot be listed is always refused.** A plant under an unknown name, or a Check file, cannot be ruled out. So:

- `_bring_in` refuses whenever `unlisted` (`:3419`);
- the line says "the bundle could not be listed (…)" (`:3174-3177`);
- the line's next step is to "make … listable again and look in it by hand" (`:3203-3205`).

**Before a retry.** An unlistable bundle halts the retry (`before_retry` `:3079-3082`). The halt's clean-up then recovers by name.

**Cells.** `AnUnlistableBundleIsStillPutBack` (`test_do_input_hold.py:760-833`) makes the bundle mode `0o333`: it can be entered and written but not listed. It stays that way through the whole clean-up and is made listable again only in `_check` (`:784`), after `driver.advance` has returned. The cells:

- after exit 0 (`:791`);
- after the builder raises (`:794`);
- when it stops a retry, on the real wrapper (`:798`);
- a put-back that fails there is named NOT put back (`:817`).

### T3 — confirm coverage on the accepted #1029 fold, including its sandbox suite

There is no accepted fold on origin (§0), so I built the local fold and ran there:

- the focused suites, including #1029's `test_builder_sandbox.py` (56 tests);
- the red leg;
- the full T3 run.

Results are in §9.

The one T3 failure on this host is pre-existing. It is `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets (family='claude', interactive=True)`, failing with `Lists differ: ['PATH'] != []`:

- It fails identically with **base** `leaves.py`. I reverted the patch's leaves.py hunks and ran the module today: 62 tests, 1 failure, the same one.
- It is the failure in v4's frozen Check log (`iteration-v4/gate-logs/T3-suite.log:3483`).
- The root suite's `test_render_then_slice` fails only because it runs that same driver suite inside the rendered instance.

v4's local run had instead stopped at `test_leaf_sandbox_install.py:1295`. Today that module passes in every full local run I made (base + patch, and fold + port). The local and frozen runs now fail on the same single, unrelated check. Nothing in this diff touches the publisher's environment.

### T5 — Windows Python 3.11–3.12 has no `os.fchmod`

- **`_give_mode`** (`:2927-2934`) sets the mode through the open file when `os.fchmod` exists, else through `os.chmod(path)`. Both file writers use it (`:2950`, `:2981`). Directories already used `os.chmod` (`:2983`).
- **`O_BINARY`** is added where the driver reads held bytes (`_read_held` `:3024-3025`) and where it hashes them (`_content` `:2725`). On Windows, `os.open` without it opens in text mode, which rewrites CRLF and stops at Ctrl-Z, so held bytes would not be the file's bytes.
- **Cell** `:453` deletes `os.fchmod` for the test. It asserts that `notes.json` and the `sources/` tree are put back byte for byte, and that both files keep their launch modes (`notes.json` at `0o600`).

### `_swap_in` (P3) — a Ctrl-C between rename-aside and replace leaves the entry missing

`_swap_in` (`:2906-2924`) now does the rename-aside inside the `try`. `except BaseException` renames the aside back when `p` is missing, then re-raises. `_put_back_tree`'s clean-up (`:2986-2990`) then deletes only its own `tmp`, the rebuilt copy. The entry stays as the builder left it but is never missing. Docs `:442-444` say so.

Cell `:478` lands a `KeyboardInterrupt` exactly in the window: the second `os.replace` onto `sources`, after the aside rename. It asserts three things:

- the window was hit;
- `sources/` is still a real directory holding `issue.json`;
- no `.pdca-*` leftover remains.

**Rejected alternative:** "skip deleting `tmp` once the aside rename happened". It leaves `p` missing, with the good copy under an unowned `.pdca-put-back-…` name. A missing `iteration-v*/` still changes the iteration number (`driver.py:363`) until a human renames it by hand. The chosen fix changes 5 code lines against v4. The 3-line rename-aside moves inside the `try`, `except OSError` becomes `except BaseException`, and the rename-back is guarded by `os.path.lexists(aside) and not os.path.lexists(p)`.

### `before_retry` (P3) — put back only changed entries, not plants and held files

I took the carry-forward's second option, to take plants out before the retry and carry them to the end-of-Do line, rather than narrowing the wording. The invariant (brief, Invariant to restore) covers "every point a later attempt … reads it". Attempt 2 would otherwise read a `plan-advisory-cleared.json` that was absent at launch.

`_Hold.before_retry` (`:3069-3086`):

- takes out every plant except the snapshot (`_scrub_planted`) and records it in `hold.removed` (`:3053`, `:3084`);
- puts back what changed (`:3085`);
- returns False, so no retry, when anything is lost or stuck, or a Check/sign-off file is there (`:3086`).

A Check/sign-off file is **not** taken out. #976 keeps it as the hold of every later Do (`_hold_before_do` `:2642`), so the retry stops instead.

At the end of Do, `removed += hold.removed` (`:3408`, `:3483`). The carried names are named "taken out again", and they refuse the Do (`:3420`, `any(n not in replaced for n in removed)`).

Cells:

- `:562`: attempt 1 plants `plan-advisory-cleared.json` and `plan-advisory-forged.md`. Attempt 2 is spawned without them, and the end line names both "taken out".
- `:584`: attempt 1 writes `check-review.md`. The retry is not spawned (count 1), the log stays unsettled, and the file stays.

### Also from v4's advisory code review

- **Test gap, P3: `_drop_output_dir(only_if_empty=True)` on the halt path.** The failing-put-back retry cell (`:533`) now notes the output directory from the spawn's environment and asserts it is gone (`:558-560`).
- **"Base", NEEDS-HUMAN:** §0.

---

## 3. How the retry refusal gets past the wrapper's `:919`

The wrapper is unchanged (`leaves.py:837-949`; no hunk before `:2587`):

- `prompt(attempt)` is evaluated inside the `try` at `:900-901`;
- `except Exception` sits at `:919`;
- a failed attempt's record is flushed **unsettled** at `:934`;
- the **settled** write happens only after the loop (`:945-946`).

1. **`prompt_for` (`:3631-3639`)** calls `hold.before_retry` before it builds attempt N's prompt (N ≥ 2). On False it raises `_RetryHalt(attempt)` (`:3634`).
2. **`_RetryHalt` subclasses `BaseException`** (`:2622-2632`), so `except Exception` at `:919` does not catch it. It leaves the `for` loop and the wrapper without reaching `:945-946`. Attempt N−1's record stays as flushed at `:934`, unsettled, and attempt N is never spawned, because `_invoke` at `:901` is never called with its prompt.
3. **`_do_build_command` catches it first** (`except _RetryHalt` `:3652`, ahead of `except OSError` `:3669` and `except BaseException` `:3680`):
   - `_after_builder_line` (`:3661`) does the clean-up and put-back and *returns* the line; it prints nothing;
   - `_drop_output_dir(cfg, out, only_if_empty=True)` (`:3664`);
   - `raise _refuse(d, line or <fallback>) from None` (`:3665-3668`), which prints exactly one line and raises `DoRefused`.

   `_clean_after_builder` is not called on this path, so there is no second line. The fallback line is for when `_after_builder_line` finds nothing left to name, or itself fails. That happens when the bundle that could not be listed before the retry can be listed again by the time the clean-up runs, and holds nothing else to name.

Against brief (b):

| Requirement | Where it holds | Cells |
|---|---|---|
| `DoRefused`, not `LeafError` | `:3665` | `:551`, `:596`, `:811` (`_run(…, raises=REFUSED)` fails on any other exception) |
| `state.leaf_ran_and_failed(build.error.log)` is False | `:945-946` skipped | `:554`, `:599`, `:813` |
| Exactly one line naming the entry | `_one_line` | `:556-557`, `:602`, `:815` |
| Output directory handled as on other refusals | `:3664` | `:558-560` |
| Attempt N not spawned | `:3634` | `:552`, `:597`, `:812` |

On the fold, #1029's inner `finally: _after_builder(…)` runs before the halt is handled (fold :4550), as it does for every way the builder stops.

---

## 4. Interpretation choices

- **"Every audited entry" in (a)** means each name in the pre-launch listing that Do does not own, bar the rubric snapshot (`_take_hold` `:3112`). That snapshot keeps #976's take-out and regenerate (human ruling 3): it is never byte-restored, and before a retry it is left alone, because each retry gets the rubric text read before attempt 1 (`:3610-3612`, `prompt_for` `:3638-3639`).
- **Before a retry:**
  - what changed is put back;
  - what was planted is taken out and carried;
  - a Check/sign-off file halts the retry;
  - a Do-owned file written straight into the bundle is left for the end of Do, where #976's rule replaces it with the staged copy or refuses (`_bring_in` docstring `:3389-3404`).
- **An unlistable bundle is refused even when nothing it can read by name changed.** It cannot be shown to hold no plant (brief Cases, "Fail-closed for anything not listed").
- **A put-back counts only once the entry reads as the pre-launch listing says** (`settle` `:3062-3063`). Otherwise it is "lost", named NOT put back, even when the write itself worked. That is what makes the hold's double read fail closed (§6, rejected 5). Cell `:724` pins it.
- **The 64 MiB cap is counted** as `brief.md`, then the other top-level files sorted by name, then directories sorted by name (`:3116-3121`). The entry that would cross the cap, and every entry after it, are held by fingerprint only (`full` stays True, `:3126-3128`). Over-1-MiB files never count (`_entry_nodes` returns None, `:3010-3013`). Cell `:624` runs in both listing orders.

---

## 5. Unchanged on purpose

- **The retry wrapper** (`:837-949`), and its retry and settlement rules for every caller.
- **Stub-mode Do, `_do_close`, the #341 external-dependency halt, iterate-do, and the #369 resume.** None is touched. `test_check_resume.py`, `test_gate_logs.py` and `test_cycle_evidence.py` pass unmodified (§9), and so does `test_builder_sandbox.py` on the fold.
- **#976's other cells,** including the rubric-snapshot cells, `test_an_unwritable_bundle_is_named_as_not_to_be_trusted` and `test_a_linked_rubric_snapshot_whose_target_changed_refuses`.
- **#976's `_new_copy`** (`:3283-3300`) also calls `os.open` without `O_BINARY`, so copy-in would write text mode on Windows. That is copy-in (#976), not this slice's put-back, so I left it alone. It is worth its own issue.

---

## 6. Alternatives I rejected, with their cost

1. **Raise `DoRefused` from `prompt_for`.** `:919` catches it as the leaf's failure and settles it (`:945-946`). `_do_build_command` would then print a second line from `_clean_after_builder` and re-raise the wrapper's error. That breaks three of (b)'s requirements. Making it work needs `except DoRefused: raise` ahead of `:919`: 2 lines, but in the wrapper, changing its rule for its other callers, which the brief forbids.
2. **A `before_attempt=` hook in `_invoke_leaf_resilient`.** That is about 8 lines in the wrapper (parameter, docstring, a call before `_invoke`) plus a new way to stop the loop without an `Exception`. It changes the wrapper's interface. The chosen route is an 11-line class (`:2622-2632`) plus a 17-line handler (`:3652-3668`), with the wrapper untouched.
3. **Return an empty or sentinel prompt.** The wrapper calls `_invoke(leaf, workdir, <prompt>)` whatever it gets (`:901`), so attempt N would be spawned.
4. **Unlistable bundle: chmod it back, or refuse without recovering.** chmod is ruled out (brief, Out of scope: "chmod (ruled out at the #919 sign-off)"). Refusing without recovering is v4's behaviour, rejected under C5. The chosen route costs 23 lines (`:2815-2837`) plus 3 call sites.
5. **`_take_hold` deriving the listing from the held bytes** (v4 code-review P3, a double read). This would need:
   - `_content` and `_fingerprint` (`:2721-2775`) to accept pre-read bytes per node;
   - `_bundle_listing` (`:2777`) built from the hold for held entries and from disk for the rest;
   - the hold taken before the listing.

   That is about 40 lines across #976's three readers, shared with `_audit_bundle` and `_copy_in_left_unsafe`. The window it closes already fails closed (cell `:724`). Keeping it costs one extra read of the held bytes per Do launch, at most 64 MiB (`_HOLD_TOTAL_MAX` `:2605`), not per attempt.
6. **Set the mode at creation** (`os.open(tmp, O_CREAT|O_EXCL, mode)`) instead of `fchmod`/`chmod`. The umask masks that mode, so a held `0o777` directory or `0o666` file would come back narrower. Fixing that needs `os.umask` changes, which are process-wide and unsafe beside the heartbeat thread.
7. **`os.chmod(path)` everywhere.** `chmod` by path follows a link put at the path. `fchmod` on the open file cannot be redirected, so it stays wherever it exists.
8. **Reuse #1029's `_put_back`.** See §0.

---

## 7. Refuting my own test

**(a) Genuine red? Yes.** The C4 red leg reverts only `patch.diff`'s production hunks and keeps the tests:

- `test_do_input_hold`: 29 failures, **0 errors**, across 23 of 28 cells. Sub-tests count separately: 3 archive changes, 3 ways to stop, 2 unreadable paths, 2 listing orders.
- `test_evidence_provenance`: 1 failure, the updated cell, as the brief expects.

Five cells are green on base **by design**. They pin behaviour the base already has and the fix must keep, and are not claimed as red→green evidence:

| Cell | What it pins |
|---|---|
| `:261` | a clean builder builds |
| `:659` | a link is named and never written through |
| `:708` | a failing put-back is never claimed |
| `:744` | a read-only bundle claims no put-back |
| `:724` | a hold that disagrees with the listing is named NOT put back |

I bound the new behaviour with one-site mutations of the patched tree. Each was restored afterwards and `leaves.py` checked equal (`cmp`). Every mutation turned exactly the intended cells red:

| Mutation | Red cells |
|---|---|
| M-T5: `_give_mode` always calls `os.fchmod` | `:453` |
| M-KI: `_swap_in` catches only `OSError` | `:478` |
| M-C5: `_audit_or_known` re-raises instead of reading by name | `:791`, `:794`, `:798`, `:817` |
| M-plants: `before_retry` takes no plants out | `:562` |
| M-held: `before_retry` ignores a Check/sign-off file | `:584` |
| M-carry: the end of Do drops `hold.removed` | `:562` |
| M-halt: the halt path keeps the output directory | `:533` |
| M-recheck: `settle` trusts the put-back without re-reading it | `:724` |

The first seven ran before the `_put_back` → `_put_back_file` rename, which changes no behaviour (§0). C4 ran again after the rename and after cell `:724` was added. On the local #1029 fold the red leg is 29 + 1 failures, 0 errors.

**(b) Production path? Yes.**

- Every cell drives `driver.advance` from PLANNED in command mode on a temp instance with a real local git target (`_Case`, `:162-217`). That runs the real `do_build` → `_do_build_command` → `_take_hold` / `prompt_for` / `_bring_in` / `_after_builder_line`.
- Single-attempt cells fake only `leaves._invoke_leaf_resilient` (`_Fake` `:139-159`).
- **Every retry cell fakes only the spawn, `leaves._invoke`** (`patch="_invoke"`: `:526`, `:551`, `:576`, `:596`, `:811`). So the real wrapper calls the real `prompt_for` at `:901`.
- Faults are injected only around OS calls:
  - `leaves.os.replace` (`:537`, `:712`, `:821`);
  - `leaves.os.listdir` (`:652`);
  - deleting `os.fchmod` (`:462`);
  - bundle modes `0o333` (`:781`) and `0o555` (`:750`);
  - mode `000` on a file (`:698`);
  - or around the one pre-launch listing call, `leaves._bundle_listing` (`:729-739`), which the base has too.
- Nothing from production is copied or re-implemented.
- The test imports only modules on the base and reaches new behaviour through the driver. C5 gate: "1 added driver-suite test(s) import the production package 'pdca_harness'".

**(c) Fixture includes the fault? Yes.**

- The fake builder makes the real tampering in the real bundle while it "runs": it rewrites `brief.md`, `notes.json` and `loop-telemetry.json`, appends to `plan-advisory-cleared.json`, deletes, edits or removes `iteration-v1/` content, swaps `sources` for a link, plants Check and plan files, and makes the bundle read-only or unlistable.
- Retry cells tamper in attempt 1 and then raise a real transient `LeafError(1, ["builder"], output="", produced=False)`, so the real wrapper retries.
- The interrupt cell lands its `KeyboardInterrupt` inside the put-back's own rename window, and asserts it was hit (`:499`).
- Nothing is curated out. The unlistable bundle stays unlistable through the whole clean-up, and the read-only bundle stays read-only until `driver.advance` returns.

---

## 8. Residuals (also in docs 04 `:428-456`)

- A driver killed with `kill -9` mid-Do; a background process the builder left running; a second Ctrl-C during the clean-up. That last one leaves the entry as the builder left it, never missing, and prints no line.
- An entry past the limits is named once, at the Do that changed it.
- A plant under an unknown name in a bundle that cannot be listed: the line says the bundle could not be listed and asks for a look by hand.
- Other bundles: #1038.
- A permission-only change (same bytes, new mode) is not part of #976's fingerprint, so it is not seen. A held file the builder made unreadable makes the next Do refuse before launch (cell `:692`), which fails closed.
- **Real Windows is not exercised.** No CI job runs Windows (`.github/workflows/*`: all `ubuntu-latest`), and the suite's sibling #976 file calls `os.geteuid()` unguarded (`test_evidence_provenance.py:436`, `:636`). The no-`fchmod` path is simulated on Linux (cell `:453`). `O_BINARY` is 0 on POSIX, so on this host it changes nothing, and its effect is not checked here.
- Wording edge: in a bundle with no permissions at all (mode `000`), a rubric snapshot the builder changed reads as "went". It cannot be told from gone there.

---

## 9. Evidence

All runs used the project's wrappers from the instance root, with `timeout`.

| Gate | Tree | Result |
|---|---|---|
| **C4** `engine/scripts/run-verify.sh` (final `patch.diff`) | base + patch | **PASS**. Green: evidence_provenance 48 OK, do_input_hold 28 OK. Red: 1 + 29 failures, 0 errors. `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it` |
| **T2** `run-docs-check.sh` | base + patch | **PASS**: `lint_docs: OK`; `render_site: wrote 72 page(s)`; link audit OK |
| **C5** `run-prod-path.py` | base + patch | **PASS**: 1 added test imports `pdca_harness` |
| **T3** `run-suite.sh` | base + patch | Driver suite 3339 tests, 1 failure (the pre-existing PATH check, §2 T3). Root suite 52 tests, 1 failure (`test_render_then_slice`, the same check inside the rendered instance). Before cell `:724` was added: 3338 and 52, the same single failures. |
| Focused suites | **local fold + port** | do_input_hold 28 OK · evidence_provenance 48 OK · **builder_sandbox (#1029) 56 OK** · check_resume 10 OK · gate_logs 15 OK · cycle_evidence 12 OK · builder_retry 12 OK · build_error_log 12 OK |
| Red leg | **local fold + port** | do_input_hold 29 failures, evidence_provenance 1, 0 errors |
| T3 `run-suite.sh` | **local fold + port** | Driver 3394 tests (3338 + #1029's 56), root 52; the same single host failure each. Run before cell `:724`; that cell was then run on the fold in the focused suite above. |

**Commit hooks.** These are the target's own, from `.pre-commit-config.yaml`. I staged the four files temporarily, ran `pre-commit run --files`, then unstaged them:

- forbid-machine-local-files: skipped (no matching path);
- gitleaks v8.30.1 (pinned rev `83d9cd6`): Passed;
- gitleaks on staged blobs: Passed.

Separately:

- local gitleaks over each file and `patch.diff`: no leaks;
- `git diff --check`: clean;
- no formatter is configured in the target.

**Artifacts.**

- `patch.diff` was regenerated from the worktree and checked with `cmp` against `git diff` of the worktree. It reverse-applies cleanly to the worktree.
- The bundle copies `template/tests/test_do_input_hold.py` and `template/tests/test_evidence_provenance.py` are `cmp`-identical to the worktree.
- `.scratch/patch-on-1029-fold.diff` is the fold port (§0).
- Nothing was pushed, and no PR was opened.
