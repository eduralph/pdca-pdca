# Plan cases: issue 929 / publisher-commands-hold-no-operator-secret

**Default rule: stated.** The last item in Cases reads: "a claude-family publisher the driver cannot show it confined is not started; a variable not on the keep-list is withheld from commands". It decides *start / don't start* and *which names*. It does not decide a leaf that is started confined and can still write code that runs outside the sandbox, or one that is started and cannot do its work. Most of the cells below are of those two kinds.

**Enumerated:** family, argv, flow environment, environment names, instance / local / user settings, writable paths, denied paths against the paths the leaf needs, host, target copy, bundle root, opt-out, doctor.

Code refs are the target source, under `template/` unless they start with `docs/`. No CLI was run: points marked "to check" are vendor behaviour I could not confirm from the source.

## Findings, most important first

- NEEDS-HUMAN — **Writable files that later run unsandboxed (instance `.venv/`, `src/pdca_harness/`, `scripts/`).** Leg (h) denies writes only on the policy file, `.claude/` and `pdca.toml`. The leaf's cwd stays the instance root, and the brief relies on cwd being writable ("a write in the cwd worked").
  - *Same session:* the publisher agent's PreToolUse guard is a hook, and the harness itself says a hook runs outside the sandbox (`src/pdca_harness/leaves.py:4209`). It can re-run under `$PDCA_GUARD_PYTHON` or `<root>/.venv/bin/python3` (`.claude/hooks/builder_guard.py:640-674`) and imports `bashwalker` from there. The driver sets that variable to its own interpreter (`leaves.py`, `_with_guard_python`), which `make install` puts in the instance `.venv`. A leaf that edits that package gets code run with the full environment at its next Bash call.
  - *Later:* the next `pdca` run imports the instance's `src/pdca_harness`.
  - Both defeat the Invariant ("no operator secret in anything it can run or read") while (a)–(i) stay green. The claude builder is denied the whole instance root (`leaves.py:4585`).
  - Decide: deny the instance root except this bundle's directory and the `/handoff` state file, or list the further denied paths, or record it as remaining. Other bundles' directories are the same cell.

- NEEDS-HUMAN — **Tracked `.claude/settings.json`: keys other than the two named.** Cases refuses `excludedCommands` and `filesystem.allowRead`, then says "Its other keys load as today", and discusses only network *domains*. Unsaid:
  - `hooks`: runs outside the sandbox. The builder refuses an instance that registers one (`leaves.py:4244-4248`).
  - `env`: a variable set there is not in "the environment the leaf is started with", so rule (b) never denies it. This is the shell-profile case by another route, and unlike that one it is not documented as remaining.
  - `sandbox.network.allowUnixSockets`: reaches a local daemon such as Docker, not a domain.
  - `sandbox.filesystem.allowWrite` and `permissions.defaultMode`: widen writes or change the mode.
  - Present but the wrong type (`"sandbox": []`, `"hooks": null`), or a dangling link: only "missing" and "unparseable" are listed; `_instance_rules` (`leaves.py:4199-4258`) already tells these apart.
  - Decide one rule for the file: an allow-list of keys that may load, or a refusal list that covers these.

- NEEDS-HUMAN — **The leaf's own saved tool outputs may be denied to it.** Leg (d) reuses `_deny_credentials`, which denies by name every folder already under `~/.claude/projects`. That is safe only because "the leaf's cwd is a fresh temp dir, so its own folder is made only once it runs" (`src/pdca_harness/leaf_confine.py:254-262`, `:531-536`). The publisher runs in the instance root, whose folder exists after any earlier Claude session there. So its Read tool would be refused its own oversized outputs, for example a large `git diff`: the failure #916 round 5 fixed. The brief names the function as the peer to mirror and does not mention this. Decide: except this cwd's folder (while keeping other sessions' transcripts denied), or accept and document it.

- NEEDS-HUMAN — **Argv values and flow variables the builder screen refuses but the brief's list allows.** Cases takes "the shapes of `_unconfinable_argv`", which checks option *names* only (`leaf_confine.py`, `_CLAUDE_VALUE_OPTIONS`). The builder needed more (`leaves.py:3782-3786`, `:3794`, `:3877-3909`). Unsaid for the publisher:
  - `--permission-mode bypassPermissions`. The builder refuses it because the listed modes are those that keep the seeded denies in force.
  - `--agent` / `agent` naming something other than `publisher`, or neither set: the guard hook lives on that agent.
  - an `mcp__…` entry in `--allowedTools`.
  - a `model` / `effort` / `agent` key opening with `-`.
  - `CLAUDE_CODE_SIMPLE` / `CLAUDE_CODE_SAFE_MODE` (`_UNHOOKED_ENV`). Cases names only `_REFUSED_ENV`.
  - The default rule arguably refuses the first, but Do and Check could read it differently. Say which builder checks apply.

- NEEDS-HUMAN — **Environment names that are not plain identifiers.** Rule (b) writes every inherited name into `sandbox.credentials.envVars`. Real environments hold names such as `BASH_FUNC_module%%` (exported bash functions) or `npm_config_//registry…:_authToken`. Until now that list held only fixed names plus names the operator had already put in their own settings (`leaf_confine.py:227-237`, `_operator_denies`). To check: whether Claude Code's schema accepts such a name. If it does not, the whole file could be invalid, and (f) itself says the CLI ignores an unloadable file silently under `-p`. The read-back compares bytes, so it would pass. Decide: refuse, skip with a line, or show at Plan that they are accepted; add a test cell with one such name.

- NEEDS-HUMAN — **A denied path that covers something the leaf needs.** Leg (d) carries the operator's own `denyRead` and `Read(...)` rules (`leaf_confine.py`, `_carry_operator_denies`). Check leaves run in a temp dir; this leaf needs the instance root, the bundle and the target copy. An operator denying `~/development` gets a leaf that starts and cannot read its brief, with no driver message naming the cause. An `allowRead` that would reopen it is dropped in several cases. The builder refuses its equivalent, a needed path inside a denied one (`leaves.py:4575-4583`). Decide: refuse and name the path, or start anyway and say so.

- NEEDS-HUMAN — **Doctor has no criterion leg.** Difficulty lists doctor as touched, and External dependencies says it "already checks" the host. It does so only when `_sandbox_expected` finds a leaf that needs the sandbox, and that covers Check leaves, the plan reviewer and the builder (`src/pdca_harness/doctor.py:429-491`), not a publisher. Unsaid for doctor: a claude publisher as the only sandboxed leaf; the opt-out set; an argv, variable or settings key that (f) would refuse; an unconfined codex or gemini publisher (OK, WARN or no row). Without this the operator first learns of the refusal at publish, after sign-off.

- NEEDS-HUMAN — **Native Windows without the opt-out.** Cases says only that "the opt-out is the documented way". `_sandbox_host_problem` returns `""` on every non-Linux platform (`leaves.py:3934-3946`), so the driver would start the leaf and leave the refusal to `failIfUnavailable`. Then (f)'s promise of "one stderr line gives the reason and the ways out" is not kept by the driver. Say whether the driver refuses there. Small.

## Cells checked and covered

No `family` set; other families; headless and interactive; the opt-out and its non-boolean values; `[families.claude]` overrides; local and user settings; a login held in user settings; Linux without a working sandbox; macOS; bundle root outside the instance; no target copy; `/handoff`; old git; stub mode; policy that cannot be written or read back. Texts already present never reach this code (`src/pdca_harness/publish.py`, `_has_texts`).

<!-- pdca:leaf-complete -->
