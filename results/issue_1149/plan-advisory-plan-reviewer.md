# Plan advisory — plan-reviewer — issue 1149 / doctor-worktree-hookspath-v11-rule

I checked the brief against the issue thread and the target source (`main` @ 24f0f38). The diagnosis is sound. I found these points to hold:

- The root cause is right. `_worktree_overrides` (`doctor.py:718-731`) returns early unless `extensions.worktreeConfig` is true, and it reads only `config --worktree`. The v11 loop at `template/.secret-guard/activate.sh:186-209` is the same in both copies.
- Every cited line resolves: 622, 687, 718, 747, 799, 806, 914, and `test_doctor.py:1004`, `:1049`, `:1158`.
- The target is right. `main` matches the issue's "Target: `main`. This is new behaviour". There are no `Depends on` ids, and no other doc describes the old rule.
- The scope is one function, its hint and its tests.

The faults below are in how the criterion and the fail-closed rule turn into code and tests.

- NEEDS-HUMAN — **The fail-closed rule can't be built with the helper the brief points Do at, and no test checks it.** The brief says: "Fail-closed rule for every unlisted cell, including a git directory whose config cannot be read: report that git directory as differing (WARN …). Never return OK for a worktree whose effective value doctor could not establish." Doctor's only git helper is `_git_raw` (`doctor.py:640-643`). It returns `None` for any non-zero exit, so "key unset" (`git config --get` exit 1) and "config unreadable / git failed" (exit 128 etc.) come back the same. With `_git_raw`, an unreadable worktree config reads as "unset". When R is unset, that counts as a match, and doctor returns OK: the opposite of fail-closed. Building the rule as written means a second change: a return-code-aware git call, or a new helper. The brief doesn't name that, and no listed test covers it. The guard isn't fail-closed here either. At `activate.sh:197-201`, a failing `config --get` is treated as unset. So this goes beyond mirroring the peer. Either:
  - name the helper change and add a test for it, or
  - narrow the rule to "a set value whose `--path` read fails counts as differing", which matches the guard's `|| hpv=""` and works with `_git_raw` plus `--get`.

- NEEDS-HUMAN — **Two of the issue's "Done when" requirements have no test, so Check can't verify them.** The issue's Done-when lists "read through each git directory, including dot-prefixed `worktrees/` entries" and "compare literally". The brief's test list covers only `includeIf "gitdir:"`, `includeIf "onbranch:"`, the existing `:1158` worktreeConfig case, and bare. The Cases table also lists dot-prefixed `worktrees/.topic`, the trailing-slash/symlink literal compare, R=X with W unset, a missing `gitdir` file, and a moved checkout. No test is required for any of them, so a Do that uses `Path.glob("*")`/`iterdir` wrongly, or normalises paths, would pass every gate. Two cheap tests would close this, and both fail on today's code because v10 ignores anything outside worktreeConfig:
  - a worktree added at `<tmp>/.topic` with an `includeIf` divergence;
  - R=`<abs>/ext-hooks`, with W=`<abs>/ext-hooks/` through `includeIf "gitdir:"`.

  Add both to the Success criterion's test list.

- NEEDS-HUMAN — **"Every clone" is a for-all claim; only the listed tests can show it.** The Success criterion says doctor "returns `WARN` for every clone where at least one worktree git directory's effective `core.hooksPath` differs". A gate can only check named fixtures. The Falsifiability section shows red→green only for the `includeIf` legs, and it calls the bare leg green-before-and-after. Restate the criterion as the list of red→green tests (with the two above added). Otherwise Check is judging a universal claim it can't falsify.

- NEEDS-HUMAN — **A set-but-empty reference is handled differently from the guard, and the brief doesn't say so.** The guard flags a worktree only if `[ "$hooks_set" = yes ] && [ -n "$hpv" ] && [ "$hpv" = "$hooks_path" ]` fails (`activate.sh:199`). With R set to `""`, every worktree differs. The brief's "compared literally" treats W=`""` (inherited) as equal to R=`""`, so the worktree finding stays silent. The row still WARNs, because the later empty-`core.hooksPath` check (`doctor.py:809-811`) catches it. So the result is safe, but the hint differs from what the brief says the guard does. State in Cases that R set-empty falls through to the existing empty check. Then Do won't add a special case, and a reviewer won't flag the gap.

There is no ignored load-bearing comment in the thread: the only comment is the automated triage. The milestone conflict (0.60.0 vs a `main` target) is already raised for the human in the brief.

<!-- pdca:leaf-complete -->
