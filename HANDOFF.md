# Handoff

Current state only. Overwrite stale content instead of appending; history lives in git and CHANGELOG.md.

Updated: 2026-12-08 15:32 HKT. Uncommitted changes left behind: none

## Goals

1. Publish a personal SideStore source for iCTRL + Runner that links upstream release IPAs.
2. Keep generation config-driven and auto-refreshed via GitHub Actions.

## State

- Project at `~/Developer/projects/sidestore-source`.
- Generator + validation work; `docs/source.json` targets OpenMinis/iCTRL `v1.98.16` assets.
- `project-template` applied (`ff2ea5f`, 2026-12-08).
- Publishing public repo + GitHub Pages.

## Verification

- `uv run validate-source docs/source.json` — OK
- Live SideStore install from Pages URL — pending after Pages deploy
- Upstream Info.plist versions vs GitHub tag `v1.98.16` — documented in version notes

## Recent changes

- Scaffolded generator, app YAML, Actions workflow, docs site files.
- Applied project-template structure.

## Next steps

- Confirm Pages serves `source.json`.
- Add the URL in SideStore and install Runner (+ optional iCTRL).

## Open questions and blockers

- Free Apple ID still limits concurrent sideloaded apps to 3 (SideStore + Runner + optional iCTRL).
