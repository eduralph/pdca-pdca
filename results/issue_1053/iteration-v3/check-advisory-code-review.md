# Advisory code review — issue_1053 (doctor bwrap/socat rows skipped on macOS)

**Verdict: clean on both lenses.** I found no correctness bug introduced by the patch and no NEEDS-HUMAN item. The notes below are optional and need no decision.

## Correctness (checked, no defect)

- `template/src/pdca_harness/doctor.py:970`: `deps = {} if sys.platform == "darwin" else _SANDBOX_DEPS` drops only the two rows. The `== leaf sandbox ==` header (`:958`) still prints, and the userns probe gate (`:983`, `startswith("linux")`) is unchanged, so darwin never probed and still doesn't. `sys.platform` is exactly `"darwin"` on macOS, so the exact comparison is correct. win32 and every other value keep the REQUIRED rows, as the brief's Cases table requires.
- `template/tests/test_doctor.py:314-335`: `_deps` changed from returning a `mock.patch.object` patcher to a `@contextlib.contextmanager` generator. Every call site on the head uses it as `with self._deps(...)` or `stack.enter_context(self._deps(True))` (`:377`, `:403`…`:801`). None calls `.start()` or uses it as a decorator, so the change breaks no caller. The `"linux"` default pins every existing bwrap/socat assertion to Linux behaviour on any host.
- `template/tests/test_doctor.py:38-46`: `_PlatformSys` forwards every attribute except `platform` to the real `sys`. That covers `doctor.py:861` (`sys.version_info`), and `print` still reaches the `redirect_stdout` target. Only the doctor module's `sys` binding is swapped, so `shutil.which` (used by the real `_have` for non-sandbox tools) keeps the real POSIX branch. This avoids the win32 crash described in the docstring.
- `template/tests/test_doctor.py:930-948`: the darwin cell can fail, and it is not tied to host tooling. The section must be empty both in printed lines and in spied `_Report.row` calls under the header, which closes iteration 1's finding. It compares the REQUIRED-failure set and rc against a `present=True` run instead of a fixed exit code, which closes iteration 2's finding. `gate-logs/C4-verify.log` shows it, and the darwin subTest of the userns cell, red with the production hunk reverted and green with it applied.
- The T3 failures in `gate-logs/T3-suite.log` are `test_render_then_slice` (`:83`, an `overloaded_error 529` from a live leaf) and `PublisherLeafEnvironment…` (`:1466`, `:3495`). Neither imports the changed `doctor` code path, and no `test_doctor` failure appears. They are not caused by this diff.

## Reuse / simplification (optional, no decision needed)

- `template/tests/test_doctor.py:528` and `:543`: these two pre-existing cells still add `mock.patch.object(doctor.sys, "platform", "linux")` next to `self._ready()` / `self._deps(True)`. That patch now has no effect, because `_deps` already pins `"linux"`. It only patches the `_PlatformSys` instance's attribute. It is harmless and could be dropped in a later cleanup. This is P3-level and outside the lines the diff touches.
- `template/tests/test_doctor.py:945-948`: the darwin cell runs `doctor.run` twice, once to get a baseline from the host. A run is cheap and this is what makes the exit-code check host-independent, so I see nothing to simplify.

No finding on the docs edits (`docs/05-check.md:976`, `docs/08-command-reference.md:406`). Both state the macOS exception, and 05 keeps "prints `== leaf sandbox ==`" true. No `template/` copy of either doc exists, so the template-sync convention is not triggered.
<!-- pdca:leaf-complete -->
