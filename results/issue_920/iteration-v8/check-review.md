# Advisory review — SKIPPED (builder-declared external dependency confirmed, #341)

The builder declared an unmet external dependency in build-notes.md and the claim was CONFIRMED deterministically (the named [[doctor.checks]] row's detect cmd exited non-zero), so the Check beat was not spent adjudicating a patch already stated to be unverifiable. Gates are recorded N/A; no reviewer or adversary ran. The bundle is resumable.

- NEEDS-HUMAN — External dependency `windows-python-3.11` confirmed absent (detect cmd `py.exe -3.11 -c "import os, sys; sys.exit(0 if sys.platform == 'win32' and not hasattr(os, 'fchmod') else 1)"` exited 127). Install hint: run template/tests/test_do_input_hold.py on native Windows with Python 3.11 or 3.12 (a Windows host or VM with the py launcher, or a windows-latest CI job): cd template && set PYTHONPATH=src && py -3.11 -m unittest -v tests.test_do_input_hold. Provide it and answer iterate-do to resume the full Do+Check band, or discontinue at sign-off.
