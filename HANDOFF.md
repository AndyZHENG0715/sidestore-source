# Handoff

Current state only. Overwrite stale content instead of appending; history lives in git and CHANGELOG.md.

Updated: 2026-12-08 15:34 HKT. Uncommitted changes left behind: none

## Goals

1. Publish a personal SideStore source for iCTRL + Runner that links upstream release IPAs.
2. Keep generation config-driven and auto-refreshed via GitHub Actions.

## State

- Public repo: https://github.com/AndyZHENG0715/sidestore-source
- Pages: https://andyzheng0715.github.io/sidestore-source/ (source.json live)
- Icons served from `docs/assets/icons/` (Pages root is `/docs`).
- SideStore add URL: https://andyzheng0715.github.io/sidestore-source/source.json

## Verification

- `uv run validate-source docs/source.json` — OK
- Pages `source.json` HTTP 200 — OK
- Pages icons — fixing path under docs/
- SideStore client install — not verified on device yet

## Recent changes

- Published public repo + GitHub Pages from `/docs`.
- Moved icons under `docs/assets/icons/` so Pages can serve them.

## Next steps

- Add the source URL in SideStore and install Runner (+ optional iCTRL).
- Confirm icons render in SideStore after Pages rebuild.

## Open questions and blockers

- Free Apple ID 3-app limit (SideStore + Runner + optional iCTRL).
