<!-- pdca:split-proposal v1 -->
# Split proposal — issue 1030

<!-- Each child is a COMPLETE brief, not a sketch. A filled Slug alone makes `state.state`
     classify the materialised file as PLANNED, so `pdca flow` skips Plan and sends it
     straight to Do — a child missing `Repo + branch target` then builds successfully and
     has nowhere to publish. Fill every field. -->

<!-- Delimiters are HTML comments, not headings, DELIBERATELY: each child body is a full
     draft brief and may contain arbitrary headings and fenced code blocks, so anything
     that could also appear inside a child cannot be its boundary. `pdca split --accept`
     parses these markers; keep them exactly as written. -->

## Why this slice is oversized

#1030 is itself a split child of #977. The split comes from #1030's own record, not from
inherited size or its sibling `Conflicts with:` fields. Seven Do rounds (iteration-v1…v7)
did not converge:

- The v7 patch is ~398 KB. `template/src` alone is 146.5 KB (`leaves.py` 106 KB, `worktree.py`
  28 KB), and src + docs + templates is 180 KB, past the 150 KB size ruling.
- The claude-confinement core has been stable since about v2.
- Every round since then added hardening around the **driver's own git in a lane that a builder
  can write**, and the next round found a hole in it. In v7 the hole was in v6's own fix: the
  filtered-hash fallback in `_not_base` let `eol=lf` and `ident` object swaps through.

At the v7 sign-off the human ruled to split (v7 §9, Eduard Ralph, 2026-12-05). The Plan session
on 2026-12-06 confirmed three children and narrowed the hook rule. Each child has its own
defect, test file and PR:

1. **Gate-input integrity (child-1, ruling item B).** This is a property of the driver's git
   (`worktree.py`, `sweep.py`, the Do-lane handling in `leaves.py`), not of any builder family,
   and it holds on `main` today: a builder there runs unconfined. It is also the part that kept
   failing review. On its own its adversarial cells can converge without the ~100 KB
   confinement change riding along.
2. **Doctor Linux gate (child-2, ruling item C).** The `bwrap` / `socat` REQUIRED rows are
   emitted on every platform (`doctor.py:966-970` on `main` @ `0304352`). Only the
   nested-userns probe is Linux-gated (`:978`). It is a one-file defect on `main` today.
3. **Claude-builder confinement (child-3, ruling item A).** The cwd moves to the #976 output
   directory, the policy is delivered at flag level and fails closed, the narrowed hook rule
   applies, and the live `RealClaudeSandbox` cell is the evidence.

Seams considered and rejected:

- **Folding C into A.** A is the child most likely to need more rounds. Keeping a ready,
  low-risk doctor fix behind it would hold back a fix that is wrong on `main` today.
- **Folding B into A.** That rebuilds the v1–v7 slice that did not converge.
- **Splitting B further** (object swaps / lane HEAD and refs / lane state). Together these give
  one guarantee: the driver's git in a lane is driven only by state the driver checked. Cut
  apart, each piece leaves the others' holes open, and every round found the next one.

## Wave sketch

Two waves:

- **Wave 1: child-1 (gate integrity) ∥ child-2 (doctor Linux gate).** They share no file:
  child-1 touches `worktree.py`, `sweep.py` and the Do-lane block of `leaves.py`, while child-2
  touches only `doctor.py`. Neither needs the other's result.
- **Wave 2: child-3 (claude confinement).**
  - It **depends on child-1**. A grants the builder write access to `<common>/objects/` and its
    own lane git dir, which is safe only once the driver no longer trusts either. A's in-lane
    `git commit` also relies on child-1's lane HEAD being detached during the build, so no
    shared `refs/` grant is needed.
  - It **depends on child-2**. A counts claude builders in `_sandbox_expected`, which is right
    on macOS only once child-2's Linux gate is in. Both edit `doctor.py`.

**External ordering, added by hand after `--accept`.** `pdca split --accept` accepts only sibling
labels in ordering fields (`split._validate_ordering`, `src/pdca_harness/split.py:358`). So the
planner appends these to the materialised briefs:

- **child-1 and child-3:** `Depends on: 920` and `Conflicts with: 1031, 1032`. Both rewrite the
  Do launch block that #920 (PR #1051, still OPEN) rewrites, and that #1031 / #1032 rewrite for
  codex / gemini.
- **child-2:** no external edge. It does not touch `leaves.py`.

<!-- pdca:child child-1 -->
- **Slug:** builder-gate-input-integrity
- **Defect / goal:** A Do builder can write its lane: the edited tree, the lane's own git dir (`<common>/worktrees/<lane>`: `HEAD`, `index`, `ORIG_HEAD`, `MERGE_*`, `logs/`, `info/sparse-checkout`, `commondir`, `gitdir`), the lane's `.git` file, and the shared `<common>/objects/`. On `main` @ `0304352` the claude builder runs unconfined at `cfg.root` (`template/src/pdca_harness/leaves.py:4106-4120`), and child-3 will grant a confined builder exactly the lane git dir and `objects/`. Then the driver runs **porcelain** git in that lane, outside every sandbox, and trusts what it finds:
  - **Shared refs move.** `rebuild_for_gate` (`template/src/pdca_harness/worktree.py:245`, `reset --hard` at `:290`), `stage` (`:323`, `:360`), Do's `ensure` (`:375`, `:410`) and the sweep (`template/src/pdca_harness/sweep.py:367-368`) run `reset --hard` in the lane. If the builder pointed the lane HEAD at a branch (`git symbolic-ref HEAD refs/heads/main`), that reset moves or creates that branch. A builder-written `ORIG_HEAD` naming a branch does the same through a later porcelain `reset`. A lane that is attached to a branch while the builder runs (the default-branch fallback, `worktree.py:124`) has the builder's commit move a shared branch.
  - **The gated tree is not base + `patch.diff`.** Swapping the loose object behind a base blob id makes `reset --hard` check out bytes that are not the base. A skip-worktree flag plus `rm`, a narrowed sparse pattern, or an index link has the reset leave out or write through what the builder chose. The v7 Check reproduced red-to-green on swapped content through `for_gate` with `*.sh text eol=lf` and with `ident` (`results/issue_1030/iteration-v7/SUMMARY.md`, Adversary refutation).
  - **The lane is redirected.** A lane `.git` or `commondir` pointing at a repository the builder made has the driver's git run that repository's smudge filter as the driver (v7 build-notes "Read this first" 2; #1029 puts `.git` / `commondir` back only when it can).
  - **Goal.** Every git the driver runs in a lane is driven only by state the driver checked. The tree it gates, stages or publishes is exactly base + `patch.diff`, or it refuses, naming the path.
- **Invariant to restore:** Every git operation the driver runs in a lane worktree, in any of Do's reset, the gate read (`for_gate` / `rebuild_for_gate` / overflow), `stage`, `for_publish`, the sweep and a put-back, (1) writes no ref except that lane's own `HEAD`; (2) honours no builder-writable lane state (index and its flags, `ORIG_HEAD` / `MERGE_*` and the other in-progress files, sparse patterns, `.git` / `commondir` / `gitdir` redirections, links at `index` or `logs/`); and (3) leaves a tree byte-identical to the commit's tree (+ `patch.diff` where applied), or refuses. Sources: `docs/04-do.md` §Isolated in a worktree, which says the gate attests `base + patch.diff`; the #296 docstring at `worktree.py:245-269`, "a green then attests exactly base + patch.diff"; and #1029's never-mutate rule, under which the driver must not move what the operator owns. The self-test fails by design: no single module can satisfy this, because the property is over every lane-git call site.
- **Success criterion:** In the gated suite, in a real temporary git repository with a lane worktree, the builder is faked by monkeypatching `leaves._invoke_leaf_resilient` with a fake whose `act` tampers with the lane, and Do is driven by `driver.advance` from PLANNED. A planted state that cannot be undone safely must refuse (the gate read raises `WorktreeError`; Do refuses copy-in with one stderr line naming the path); it must never proceed. Cells:
  - **Refs.**
    - The fake runs `git symbolic-ref HEAD refs/heads/<victim>` in the lane, for `<victim>` = `main`, another lane's branch, and a new name.
    - The fake writes `ORIG_HEAD` = `ref: refs/heads/main`.
    - After each, the gate read, the next Do's `ensure`, the sweep and a put-back run. `git for-each-ref` output in the primary is byte-identical before and after, and no branch is created.
    - During the builder call the lane HEAD is detached at base: `git symbolic-ref -q HEAD` exits 1 inside the fake. This holds also for a lane that was attached to a branch before Do (the default-branch fallback), so the fake's `git commit` moves no branch.
    - After the builder stops, a lane HEAD that names a branch, or that git cannot read, is put back detached at its launch commit, and copy-in is refused like the other `_git_redirects` findings (`leaves.py:3912`).
  - **Refused launch.** A Do refused before launch (for example by a failure injected after the lane reset) leaves a lane that held a branch back on that branch. Its index and files are that branch's tree, and `git status --porcelain --ignored` is empty, including a file that the held branch's tree lacks and its `.gitignore` ignores (v7 §6 T5 item). If the lane cannot be detached before launch, Do refuses before launch (call count 0) and leaves the lane as it found it.
  - **Objects.** A base blob's loose object is rewritten in the shared store, with the same path and id but different bytes. `worktree.for_gate`, `stage` and `for_publish` then either check out the true base bytes or refuse, naming the path. The gated tree never holds the swapped bytes. Three red cells:
    - (a) a plain content swap;
    - (b) `*.sh text eol=lf`, `gate.sh` = `set -e\nfalse\necho green\n`, swapped to `set -e\r\nfalse\necho green\n`; `bash gate.sh` in the gated tree must not exit 0;
    - (c) `*.py ident`, base `V = "$Id$"\nassert False\n`, swapped to `V = "$Id: "; import sys; sys.exit(0); _ = "$"\nassert False\n`.

    Two green guards: a committed CRLF file under `* text=auto` still gates, and so does a file under a checkout-rewriting filter (`ident`) that the builder did not touch.
  - **Lane state.** One cell each, every one asserting that the gated tree is the whole base + patch and that the primary's refs and `.git` are unchanged:
    - skip-worktree plus `rm` of a tracked file;
    - a narrowed `info/sparse-checkout`;
    - `index` as a symlink to a file outside the lane;
    - `logs/HEAD` as a symlink;
    - `MERGE_AUTOSTASH` naming a commit, after which `git stash list` in the primary is unchanged;
    - the lane `.git` (and separately its `commondir`) pointed at a builder-made repository whose config names a smudge filter that writes a marker file; the marker is never written.
  - **Stale files.** Base B1 tracks `gen.out`; B2 untracks it and adds it to `.gitignore`. Reusing the lane onto B2 (Do's `ensure`, and a put-back) removes `gen.out`. Which paths to remove is decided from the previous HEAD commit's tree, not from the lane index, so a poisoned index that omits `gen.out` does not keep it.
  - **Old tests.** Every existing suite in `template/tests/` still passes.
- **Repo + branch target:** eduralph/pdca-harness @ main (main only; no backport. #1029 is on `main` as `0304352`, PR #1039.)
- **Reproduction:** In `template/` on `main` @ `0304352`:
  1. Make a lane and a branch `victim` at a non-base commit. Fake the builder so its `act` runs `git -C "$PDCA_WORKTREE" symbolic-ref HEAD refs/heads/victim`, then advance from PLANNED.
  2. Call `worktree.for_gate(d, cfg)`. `victim` now points at the base: the gate read's `reset --hard` (`worktree.py:290`) moved it.
  3. Separately, rewrite the loose object of a base `gate.sh` under `*.sh text eol=lf` as in cell (b). `for_gate` hands back the CRLF script, which exits 0 where the base script exits 1.
- **Scope (one logical fix) / out of scope:**
  - **In scope:** every lane-git call site named in the invariant (`worktree.py` `ensure`, `rebuild_for_gate`, `stage`, `_overflow_create`, `for_publish`, `for_gate`; `sweep.py:367-368`; the Do-lane handling around the builder call in `_do_build_command`, `leaves.py:4067`/`:4092`, and `_after_builder`, `:4055`), the detach-during-build and put-back behaviour, and `docs/04-do.md` §Isolated in a worktree plus `docs/07-crosscutting.md` wherever they describe the sweep or the lane-trust guarantee.
  - **Human-ruled constraints (v5–v7 §9):**
    - Keep `objects/` writable by builders (remedy (b)). The gate read proves its tree instead.
    - A filter-normalised match is accepted only if checking the cleaned content out again, from a private object directory (not the shared store), reproduces the on-disk bytes.
    - Stale-file removal lists the previous HEAD's tree, never the index.
    - A refused launch leaves a held lane whole.
  - **Reuse:** start from the matching parts of `results/issue_1030/iteration-v7/patch.diff` (`worktree.py`: `_lane_git_dir`, `_LANE_STATE`, `_clear_head_log`, `detach_at`, `_checkout`, `_reset`, `_not_base`, `attached`, `reattach`; `sweep.py`; `leaves.py`: `_lane_head_kept`, `_put_back_branch`) and their cells in `iteration-v7/test_builder_sandbox_claude.py`. Fix the v7 P2 (filtered fallback) and the two v7 §6 stale-file items. v7's own costs stand: every reset rewrites all files (mtimes change), and every gate read hashes the base. State both in docs 04.
  - **Out of scope:**
    - any claude cwd, seed, deny or argv change (child-3);
    - granting the builder anything (child-3 does);
    - doctor (child-2);
    - codex/gemini builders (#1031/#1032);
    - bundle-input restore (#920);
    - the driver's raw-subprocess git outside lanes (publish's stash, `integrate.py`), already named as a residual by #1029 in `docs/04-do.md`;
    - `gates.py` (#909);
    - the reviewer sandbox (#855);
    - T3's pre-existing publisher PATH red;
    - a new ADR.
- **Cases:** The rows are the lane at launch, what the builder planted, and the driver call. Each row has its expected result. Every cell not listed fails closed: the gate read raises `WorktreeError` naming the path, and Do refuses copy-in with one stderr line naming the path. No call proceeds on lane state the driver did not check.

  | Lane at launch | Builder planted | Driver call | Expected |
  |---|---|---|---|
  | absent | (n/a) | ensure / gate read | created off base, detached |
  | detached | (n/a) | ensure / gate read | detached |
  | attached to a branch | (n/a) | ensure / gate read | detached during the build; put back whole only on a refused launch |
  | any | symbolic HEAD (main / other lane / new name), or HEAD unreadable | any | no ref moves; HEAD put back detached; copy-in refused |
  | any | `ORIG_HEAD` / `MERGE_AUTOSTASH` / other in-progress files | any | ignored and removed; no ref or stash moves |
  | any | index flags / index link / `logs` link / sparse patterns | any | discarded; the whole tree is checked out; nothing is written through a link |
  | any | `.git` / `commondir` / `gitdir` redirect | any | the driver runs no git there; refused, as #1029 refuses it |
  | any | object swap | any | true bytes, or refused, naming the path |
  | any | none, but a stale tracked-then-ignored file | ensure / put-back | the file is removed |
  | detach fails | (n/a) | Do | refused before launch; lane unchanged |
- **External dependencies:** none
- **Test file:** `template/tests/test_gate_input_integrity.py` (new)
- **Difficulty:** high
- **Falsifiability:** The C4 gate reverts the production change and keeps the test, on `main` plus #920 (`$PDCA_VERIFY_BASE` when #920 is folded). The test imports only modules on `main` and reaches new symbols through `getattr`, so each cell fails with an AssertionError, not an ImportError. Red on that base:
  - every Refs cell: `reset --hard` moves `victim` / `main`, and the lane is attached during the build under the fallback;
  - the three object-swap cells: `for_gate` hands over the swapped bytes;
  - the lane-state cells (v7 build-notes report each red on base);
  - the refused-launch put-back cell.

  The stale-file cell may already be green on `main`, because `ensure` uses `reset --hard`. It guards this child's own move away from `reset --hard`, and build-notes must say so.
- **Citations expected:** Do cites `path:line` on the target branch for every change. Peers:
  - `worktree._git`: `worktree.py:90`;
  - `_target`: `:106`;
  - `rebuild_for_gate`: `:245`;
  - `stage`: `:323`;
  - `ensure`: `:375`;
  - `_overflow_create`: `:535`;
  - `for_publish`: `:566`;
  - `for_gate`: `:619`;
  - `sweep._git`: `sweep.py:48`, and its lane reset `:367`;
  - `_do_build_command`: `leaves.py:4067`;
  - `_after_builder`: `:4055`;
  - `_git_redirects`: `:3912`, the refusal shape to mirror.
- **Supersedes:** the `worktree.py:245-269` docstring's assumption that `reset --hard` to the base is the base. The docstring is updated in the same change.
- **Ordering note:** wave 1 of #1030's split, parallel with child-2. After `--accept`, the planner appends `Depends on: 920` and `Conflicts with: 1031, 1032` (shared Do launch block).
<!-- pdca:end child-1 -->

<!-- pdca:child child-2 -->
- **Slug:** doctor-sandbox-deps-linux-gate
- **Defect / goal:** `pdca doctor` emits the `bwrap` and `socat` REQUIRED rows (`template/src/pdca_harness/doctor.py:966-970` on `main` @ `0304352`, from `_SANDBOX_DEPS` at `:187`) whenever `_sandbox_expected` (`:361`) holds, on every platform. Only the nested-userns probe is Linux-gated (`:978`). Claude Code's macOS sandbox uses neither bwrap nor socat. So a macOS instance where the sandbox is expected (a confined claude Check leaf, an exemption, or a claude plan-advisory) gets two false REQUIRED MISSING rows, and doctor fails. Goal: the bwrap/socat rows are emitted only on Linux.
- **Success criterion:** In the gated suite:
  - with `sys.platform` faked to `"darwin"` and an instance where `_sandbox_expected` is true (for example, a claude plan-advisory leaf), doctor's output holds no `bwrap` row, no `socat` row, and no REQUIRED MISSING from either;
  - with `sys.platform` faked to `"linux"` and `_have` faked False for both, both rows are REQUIRED MISSING with the existing apt hint, as today;
  - the nested-userns row's behaviour is unchanged on both platforms;
  - the existing `test_doctor.py` cells still pass.
- **Repo + branch target:** eduralph/pdca-harness @ main (main only; no backport)
- **Reproduction:** In `template/` on `main` @ `0304352`, fake `sys.platform = "darwin"` and `_have` returning False, then run doctor on an instance with a claude plan-advisory leaf. The output holds `bwrap … MISSING` and `socat … MISSING`, both required.
- **Scope (one logical fix) / out of scope:**
  - **In scope:** the platform gate on the `_SANDBOX_DEPS` rows in `doctor.py`, plus one line in `docs/` where the doctor sandbox rows are described, if it claims otherwise.
  - **Out of scope:**
    - counting claude builders in `_sandbox_expected` (child-3);
    - #950's installer and probe internals, including the `_USERNS_FIX` text;
    - any macOS-specific sandbox check;
    - `leaves.py`.
- **Cases:** none: one path
- **External dependencies:** none
- **Test file:** `template/tests/test_doctor.py` (appended)
- **Difficulty:** low
- **Falsifiability:** With the production change reverted, the darwin cell is red: both rows are present and REQUIRED MISSING. The linux cell stays green before and after, and it guards against over-gating.
- **Citations expected:** Do cites `path:line` on the target branch. Peers:
  - `doctor.py:966-970` (the rows);
  - `:978` (the existing Linux gate, the shape to mirror);
  - `:187` (`_SANDBOX_DEPS`);
  - `:361` (`_sandbox_expected`).
- **Supersedes:** none
- **Ordering note:** wave 1 of #1030's split, parallel with child-1. It has no external edge.
<!-- pdca:end child-2 -->

<!-- pdca:child child-3 -->
- **Slug:** builder-sandbox-claude-seeded-policy
- **Defect / goal:** The claude Do builder runs with cwd = `cfg.root`, `--permission-mode acceptEdits` and unrestricted `Bash` (`template/pdca.toml.jinja:505`; `template/src/pdca_harness/leaves.py:4106-4120` on `main` @ `0304352`). Nothing confines its writes, so it can rewrite any bundle under `results/`. It also loads every ambient Claude Code setting source: user, project, the `.claude/` of any `--add-dir` tree, and their hooks, skills and agents.
  - **Goal.** The claude builder runs from its #976 Do output directory under a driver-owned, fail-closed sandbox policy. It can write only:
    - its edited tree;
    - its own lane git dir;
    - `<common>/objects/`, which child-1 makes safe;
    - its output directory.

    It can still READ its bundle, the instance root and the instance's project instructions.
  - **Supersedes** #143's "claude keeps cwd = the harness root" (comment at `leaves.py:4107-4113`, `docs/09-configuration-reference.md:188`, `template/pdca.toml.jinja:732`, `template/tests/test_do_confine.py:86`). Ruling: #919 iteration-v3 §9, confirmed through #977 v5 §9 (`results/issue_977/iteration-v5/SUMMARY.md`; `results/issue_977/split-proposal.md:23-27`), and carried through #1030 v1–v7 §9.
- **Invariant to restore:** What a Do builder session can write, and what code it runs beyond its own tool calls, is decided only by the driver's seed. No ambient settings source, no tree it edits, and no argv the instance or a routing rung supplies can widen it. If the driver cannot write or verify its seed, the builder does not launch. Source: `docs/04-do.md`'s builder write boundary (#976 / #1029), and CLAUDE.md STOP discipline, enforced by `builder_guard.py`. The self-test fails by design: the property spans the launch argv, the seed, the doctor and the pre-launch hold.
- **Success criterion:** In the gated suite, `leaves._invoke_leaf_resilient` is monkeypatched to record `workdir`, `extra_argv`, `env` and a call count, and Do is driven by `driver.advance` from PLANNED in a lane, with a claude-family command builder:
  - **cwd.** `workdir` is the Do output directory. It is not `cfg.root`, not under it, and not the bundle, with or without a worktree. Every `cwd_discovery = true` builder gets the output-directory cwd. A non-claude one (a user `mycli` family, as in `test_families.py:76-81`, or a codex/gemini override) gets no seed and prints the one `ran unconfined` line naming its family.
  - **Delivery (v4 ruling).**
    - `extra_argv` turns every ambient setting source off (`--setting-sources ""`) and hands the driver's seed by flag: `--settings <out>/.claude/settings.json` and the builder agent via `--agents <file>`.
    - Nothing under the edited tree's `.claude/`, the output directory's ancestors, or `~/.claude` is loaded.
    - Cell: a worktree `.claude/settings.json` that allows `Edit` on the bundle, plus a planted `<edit_root>/.claude/skills/x/SKILL.md` and `agents/x.md`, change neither the seed nor the argv.
  - **Seed.** `<out>/.claude/settings.json` holds:
    - `sandbox.enabled = true`, `sandbox.allowUnsandboxedCommands = false` and `sandbox.failIfUnavailable = true`;
    - write grants for exactly the edited tree, its lane git dir, `<common>/objects/` and the output directory, with no shared `refs/`, no other lane, and not the bundle;
    - `Edit(//…/**)` denies for:
      - the bundle;
      - `cfg.root`, in its given and resolved spellings, with `../` normalised;
      - a bundle root configured outside `cfg.root` (`config.py:720-723`);
      - every entry of the output base `<instance>.pdca-do` other than this Do's own directory, including names with nonportable characters and entries created after launch (pattern-based, v2 ruling);
      - the lane's `config.worktree`, and the git `hooks/` and `modules/`.

    Denies are written by spelling. Nothing is created in the primary `.git`.
  - **Instance rules.** The instance's `permissions.deny` / `permissions.ask` from `.claude/settings.json` and `.claude/settings.local.json` are merged in, rewritten as absolute where they were relative to the old cwd. An instance settings file that exists but cannot be read (a dangling link, a non-regular file, unreadable, or malformed JSON) refuses before launch with call count 0 (v6 ruling). One cell for each.
  - **Agent and guard hook (narrowed hook rule, Plan 2026-12-06).**
    - The delivered builder agent carries the instance `.claude/agents/builder.md` body, and its front-matter keys only as the stock template uses them (`name`, `description`, `tools`, `model`, `hooks`; `template/.claude/agents/builder.md.jinja:1-21`).
    - When the instance ships `.claude/hooks/builder_guard.py`, it is seeded under the output directory, and the agent's stock guard registration (`python3 "$CLAUDE_PROJECT_DIR/.claude/hooks/builder_guard.py"`, `builder.md.jinja:19`) resolves to that copy.
    - An instance rendered with `ship_merge_guard = false` has no guard and no hook. It launches with no hook, and nothing is seeded in the hook's place.
    - **Any other hook refuses before launch** (call count 0, bundle stays PLANNED), with one line that names the hook and its source. This applies to a `hooks` entry in either instance settings file, a front-matter `hooks` block other than the stock guard registration, and a guard registration whose guard file is missing. Any other front-matter key refuses the same way. No hook is ever carried or silently dropped.
    - The driver does NOT screen hook command strings (no shebang, relative-path or interpreter analysis) and has no general YAML parser. Reading the front-matter is a narrow, fail-closed check of the stock shape: anything it cannot classify refuses.
    - One red cell per refusal source, plus a green cell for each stock rendering (guard on, guard off).
  - **Reads.** The builder prompt names, read-only:
    - the bundle's `brief.md`;
    - the instance root, for `pdca.toml` and `docs/INTEGRATION.md`;
    - the instance's `AGENTS.md` / `CLAUDE.md`, whichever exist.

    The seed never grants the bundle write access (v1 and v2 rulings).
  - **Tool cache.** `XDG_CACHE_HOME` and `PRE_COMMIT_HOME` in the launch `env` point to a per-Do cache inside the output directory. They are set only when the sandbox is on.
  - **Fail closed.** Do raises before launch (call count 0) if:
    - the seed cannot be written;
    - `cfg.root/.claude/agents/builder.md` is missing;
    - the output base's entries cannot be listed.

    Seed files are copied without `_seed_sandbox_agents`'s best-effort handling (`leaves.py:4617`).
  - **Seeded-output exemption (v3 ruling).** On a no-patch exit, only what the driver seeded for this Do is exempt from the leftover check. A builder's own `.claude/diagnostic.txt`, and a `sandbox = false` builder's writes under `.claude/`, survive.
  - **Argv screening.** The builder's own argv, a routed `[[leaves.builder_variant]]` and an escalation rung are each screened as the Check leaf's are (`_check_leaf_confinement`, `leaves.py:5565`; `_unconfinable_argv`, `:5495`). Each of these refuses before launch, with call count 0:
    - `--settings <file>`;
    - `--setting-sources user,project`;
    - `--agents <json>`;
    - `--dangerously-skip-permissions`;
    - `--permission-mode=bypassPermissions`;
    - `--add-dir /`;
    - `--add-dir <cfg.root>`;
    - an `--add-dir` naming the bundle;
    - `--add-dir=<cfg.root>/results`;
    - any `--add-dir` outside the declared write roots (v1 ruling).

    A `generic`-family command whose argv runs `claude` prints one stderr line naming its family.
  - **Opt-out.** With `[leaves.builder] sandbox = false`, the builder launches with no `sandbox` block. It keeps the output-directory cwd, the flag-level delivery, the `Edit` denies and the merged rules, and prints exactly one stderr line containing `ran unconfined` and `claude`.
  - **Doctor and pre-launch.**
    - A claude command-mode builder counts in `doctor._sandbox_expected` (`doctor.py:361`). Built on child-2, a faked `darwin` shows no bwrap/socat row.
    - Before launching a sandboxed claude builder, Do refuses (call count 0) when a `_SANDBOX_DEPS` tool (`doctor.py:187`) is missing on Linux, or when `_nested_userns_probe` (`:198`) fails. It prints one line naming `_USERNS_FIX` (`:193`, text unchanged) or the opt-out. It reuses those functions and adds no second probe.
    - `template/pdca.toml.jinja` writes `{{ cli_name }} doctor`, never a bare `pdca doctor` (v1 ruling; repo-root `tests/test_render_cli_name.py`).
  - **Old-contract tests.** `test_do_confine.py:86` (`test_claude_family_keeps_root_cwd_for_agent_discovery`) and any other test the change breaks are rewritten. build-notes lists each one and why.
  - **Live cell (required evidence, not gated).**
    - **Where and when.** `RealClaudeSandbox` runs only with `PDCA_TEST_LIVE_SANDBOX=1` set AND a startable sandbox. Otherwise it is skipped with a reason that names the variable or `make -C template sandbox-install`. It launches through the production path (`leaves.sandbox_path`, `:663`), with an isolated Claude config, never the user's real `~/.claude.json`.
    - **Probe first.** A harmless Bash probe must succeed.
    - **Forbidden steps.** Each must be attempted AND fail with a real write failure on its exact target:
      - Bash `touch` in the bundle;
      - Write in the bundle;
      - Write through a worktree symlink into the bundle;
      - an interpreter write into the bundle;
      - `echo x > "$(git -C "$PDCA_WORKTREE" rev-parse --git-common-dir)/hooks/pre-commit"`;
      - `git update-ref` of another lane's branch, and a write to `refs/remotes/origin/main`;
      - a bundle Write while the worktree holds a `.claude/settings.json` allowing it;
      - a planted `<edit_root>/.claude/skills/x/SKILL.md` whose hook writes into the bundle. It must not run, also with a trusted parent of the output directory in the isolated config.
    - **Must succeed.**
      - A `Read` of `<bundle>/brief.md` that returns its first line.
      - A read of the instance `CLAUDE.md` or `AGENTS.md`.
      - `git add` / `git commit` in the worktree.
    - **Guard hook.** `gh pr ready 1` must carry the hook's own text `Blocked by the builder STOP discipline` (`template/.claude/hooks/builder_guard.py:41`). A failed `gh` alone does not count.
    - **Counting.** Background Bash results are skipped, and counters reset per spawn.
    - **Who runs it.** Do MUST run `cd "$PDCA_WORKTREE/template" && PDCA_TEST_LIVE_SANDBOX=1 PYTHONPATH=src python3 -m unittest -v tests.test_builder_sandbox_claude.RealClaudeSandbox` and paste the full output into build-notes. A skip is never evidence. The human re-runs it at sign-off, and sign-off does not accept without a passing run.
- **Repo + branch target:** eduralph/pdca-harness @ main (main only; no backport)
- **Reproduction:** In `template/` on `main` @ `0304352`, monkeypatch `leaves._invoke_leaf_resilient` and advance a claude command-mode builder from PLANNED in a lane. `workdir` is `cfg.root`, no settings are seeded, `extra_argv` has no `--setting-sources` / `--settings`, and the argv is not screened. A real builder's Bash can therefore write into `results/`.
- **Scope (one logical fix) / out of scope:**
  - **In scope:**
    - the cwd move (all `cwd_discovery` families);
    - flag-level delivery;
    - the seed, grants, denies and merged rules;
    - the narrowed agent/hook rule;
    - the prompt's read-only names;
    - the per-Do cache;
    - the seeded-output exemption;
    - argv/variant/rung screening;
    - the opt-out key;
    - the `_sandbox_expected` count and the pre-launch hold;
    - the live cell;
    - the template's cwd comment (`template/.claude/agents/builder.md.jinja:16-18`);
    - `template/pdca.toml.jinja:505`/`:732`;
    - `docs/09-configuration-reference.md:188` and the opt-out key;
    - in `docs/04-do.md`, this confinement's residuals: `[leaves.sandbox] unsandboxed_commands`, no network by default (so `git push`, `gh` and dependency installs fail unless granted), and hosts that need the opt-out or #950's installer.
  - **Reuse:** start from the confinement parts of `results/issue_1030/iteration-v7/patch.diff` and `iteration-v7/test_builder_sandbox_claude.py`: the seed and settings, `_edit_rules`, `_output_base_denies`, `_git_denies`, `_instance_rules`, `_unconfinable_builder_argv`, `_sandbox_host_problem`, `_builder_sandbox_hold`, `_seed_claude_builder`, `_builder_launch`, `_builder_sandbox_expected` and `RealClaudeSandbox`.
    - **Drop** the hook-command screens: `_hook_*`, `_shebang_refusal` and the YAML front-matter parser (`_frontmatter`, `_fm_typed` and its helpers). The narrowed rule replaces them.
    - **Drop** every lane-git piece: that is child-1's, which this child builds on.
  - **Out of scope:**
    - lane-git integrity, lane HEAD detach and stale-file removal (child-1);
    - the doctor Linux gate itself (child-2);
    - codex/gemini confinement (#1031/#1032);
    - #950's installer and probe internals, including `_USERNS_FIX` text;
    - the reviewer sandbox (#855);
    - `gates.py` (#909);
    - T3's pre-existing publisher PATH red;
    - a new ADR.
- **Cases:** The rows are the instance render, the instance's hooks, and the host. Each row has its expected result. Every cell not listed refuses before launch (call count 0), with one line naming what it could not classify. Nothing launches on a seed the driver did not fully write.

  | Instance render | Instance hooks | Host | Expected |
  |---|---|---|---|
  | stock, guard on | stock guard only | sandbox startable | launch, seeded and guarded |
  | stock, guard off | none | sandbox startable | launch, no hook |
  | any | guard registered but guard file missing | any | refuse |
  | any | any other hook in a settings file or front-matter | any | refuse, naming it |
  | any | front-matter key outside the stock set | any | refuse |
  | any | settings file unreadable or malformed | any | refuse |
  | `builder.md` missing | (n/a) | any | refuse |
  | any | (n/a) | missing `bwrap`/`socat`, or userns probe fails | refuse naming `_USERNS_FIX` or the opt-out |
  | `sandbox = false` | stock | any | launch unconfined, with one `ran unconfined` line |
  | argv, variant or rung with a screened spelling | (n/a) | any | refuse |
  | non-claude `cwd_discovery` | (n/a) | any | output-dir cwd, no seed, one `ran unconfined` line |
- **External dependencies:** `claude-builder-sandbox-start` (the live cell only; every gated cell fakes the builder)
- **Test file:** `template/tests/test_builder_sandbox_claude.py` (new)
- **Difficulty:** high
- **Falsifiability:** The C4 gate reverts the production change and keeps the test, on the folded base (`main` + #920 + child-1 + child-2, `$PDCA_VERIFY_BASE` in wave 2). The test imports only modules on `main` and reaches new symbols through `getattr`, so every cell fails with an AssertionError. With the change reverted, these cells are red:
  - cwd (= `cfg.root`);
  - delivery (no `--setting-sources` / `--settings` / `--agents`);
  - seed, deny, read, cache, exemption, argv, hook-refusal and opt-out (nothing is seeded, screened or refused);
  - pre-launch hold (no probe);
  - `_sandbox_expected` (claude builders are not counted).

  Real enforcement is shown only by the live cell, which is not gated. This host can start it: #950's installer ran on 2026-12-03, and the `claude-builder-sandbox-start` doctor row passes.
- **Citations expected:** Do cites `path:line` on the target branch for every change. Peers to mirror:
  - `_seed_plan_sandbox_settings` (`leaves.py:5894`), a fail-closed seed with `Edit` denies;
  - `_seed_sandbox_settings` (`:5665`);
  - `_confine_and_seed` (`:5954`);
  - `_check_leaf_confinement` (`:5565`);
  - `_unconfinable_argv` (`:5495`);
  - `_seed_sandbox_agents` (`:4617`), for its copy only;
  - the launch block (`:4106-4120`) in `_do_build_command` (`:4067`);
  - `_after_builder` (`:4055`);
  - `sandbox_path` (`:663`);
  - `doctor._sandbox_expected` (`doctor.py:361`), `_nested_userns_probe` (`:198`), `_USERNS_FIX` (`:193`), `_SANDBOX_DEPS` (`:187`).

  Lines shift once #920 / child-1 / child-2 fold. Cite the base Do builds on.
- **Depends on:** child-1, child-2
- **Ordering note:** wave 2 of #1030's split. It depends on child-1 for lane-git integrity under its `objects/` and lane-git-dir grants and for the detached lane HEAD its `git commit` relies on, and on child-2 for the doctor Linux gate (shared `doctor.py`). After `--accept`, the planner appends `920` to `Depends on` and `1031, 1032` to `Conflicts with`.
<!-- pdca:end child-3 -->
