# Plan advisory — plan-reviewer — issue 1181

I checked the brief's root cause against bb9d9ec. All the line references are right:
`_printable_path` is at `doctor.py:654-661`, the raw hints are at `:857-858`, `:870` and
`:883`, and the peer call site is at `:842-846`. The defect matches the issue thread. The
brief widens the scope from the issue's "git directory" wording to cover two more hints,
says so openly, and leaves the choice to the human. The faults below are in the **success
criterion**: it promises more than these three f-strings can deliver.

- NEEDS-HUMAN — **The "not UTF-8 → `\xNN`" promise cannot be met for the `core.hooksPath` hint (`:858`). That case crashes doctor before any hint is built.** The criterion says "a byte that is not UTF-8 appears as `\xNN`", and the invariant says "No name read from the clone … can put a raw control … into a doctor report line". But `hooks_path` is read through `_git_raw` (`doctor.py:641-644`), which runs `subprocess.run(..., text=True)` and so decodes strictly. I tested this on bb9d9ec: with `hooksPath = rel\377hooks` in `.git/config`, `_git_raw(repo, 'config', '--get', 'core.hooksPath')` raises `UnicodeDecodeError: 'utf-8' codec can't decode byte 0xff`. That happens at `:849`, before `:858` is reached. The call at `:962` has no exception handler, so the whole doctor run fails. Escaping the f-string cannot produce `\xNN` here. Either narrow the criterion for this hint to control and format characters only, or name the read through `_git_raw` as a second, separate fix (switching to `_git_bytes`). That second fix would be a real scope change for the human to decide.

- NEEDS-HUMAN — **The same claim is false for the "recorded" pre-commit path (`:883`).** In the loop over `("recorded", recorded)`, `recorded` comes from `_read_bytes(...).decode(errors="replace")` (`doctor.py:879`). A byte that is not UTF-8 has already become U+FFFD before the hint is built. U+FFFD is printable, so `_printable_path` leaves it as it is. The hint can never contain `\xNN` for that name. Only the `on PATH` value (`shutil.which`, which uses surrogateescape) can produce it. The criterion should say which inputs the `\xNN` clause covers. As written, a Check reviewer would find it false for half of the `:883` hint.

- NEEDS-HUMAN — **"Escaped as `_printable_path` escapes it" conflicts with "a name that needs no escaping prints byte-identical to today" for the two values held as `str`.** `_printable_path` takes a `Path`. `hooks_path` (`:851`) and `exe` (`:881`) are plain `str`. The obvious change, `_printable_path(Path(hooks_path))` or `_printable_path(hp)`, also normalizes the text. I checked: `Path('hooks/')` gives `hooks`, `Path('./hooks')` gives `hooks`, and `Path('a//b')` gives `a/b`. A relative `core.hooksPath = ./hooks/` contains nothing that needs escaping, yet the hint would then print `hooks`. That breaks the byte-identity clause. The brief should either require escaping the original string with the same rule (`os.fsencode` accepts a `str`), or drop the byte-identity promise for these two hints. It should also add a test case with a trailing slash or `./`, so Check can tell which one Do chose.

- NEEDS-HUMAN — **The invariant claims more than the scope fixes.** The invariant says "a property of every hint of the row". But the same row's label at `doctor.py:964` (`f"secret guard ({repo.name})"`) inserts a filesystem name without escaping it. The brief puts "any other doctor row" out of scope, but this is the same row. Either list `:964` in the scope, or word the invariant as "the three hints" so it does not promise a property that the patch leaves broken.

- NEEDS-HUMAN — **Check the target and the conflict on the record.** The repo + branch target is `main`, and bb9d9ec is its current head. Neither the thread nor `sources/` (empty) records `Conflicts with: 1182`, and there is no `dependency-state.json`. I could not confirm offline that #1182 is open and edits `:849-859`. It is not a declared prerequisite, so this cannot strand the bundle, but the wave split depends on it being true.

I could not fault the root cause, the line references, the falsifiability plan (the ESC-byte RED) or the out-of-scope exclusion of `:898`.

<!-- pdca:leaf-complete -->
