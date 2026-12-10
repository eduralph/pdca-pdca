# gemini-cli source excerpts (copied in at the plan-review revision, 2026-12-09)

These are full copies of the three gemini-cli files read for #1032's ruling (`../rulings.md`,
"gemini-cli source facts"). The cited lines were re-checked against these copies on 2026-12-09:

- `config.ts`: `:124` (`coerceCommaSeparated`: split on `,`, trim, drop empty entries),
  `:337` (`--sandbox`), `:469-476` (`--include-directories`), `:681` (`GEMINI_SANDBOX='true'`),
  `:717-720` (include directories `.map(resolvePath)`).
- `settings.ts:789`: `if (!Object.hasOwn(process.env, key))`. The `.env` loader checks whether
  the key is **present**, not whether it is truthy.
- `sandbox.ts` (`packages/cli/src/utils/sandbox.ts`): the re-launched child gets its own `SANDBOX`.
  Seatbelt sets `SANDBOX=sandbox-exec` (`:381`); docker/podman pass `--env SANDBOX=${containerName}` (`:983`, `:1404`).

Not copied, because no local copy was available: `gemini.tsx` (`:618`, `:706`, `:710`),
`sandboxConfig.ts` (`:47-57`), `resolvePath.ts` (`:10-26`), `settings.ts:618-656`
(`findEnvFile`, which is inside the copied settings file). Do re-reads these from gemini-cli
v0.73.0 and quotes them in build-notes.

The provenance pin (v0.73.0, tag date 2026-12-08) is carried from `../rulings.md`. The copies
were not hashed against the tag.
