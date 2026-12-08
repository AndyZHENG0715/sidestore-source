# Handoff

Current state only. Overwrite stale content instead of appending; history lives in git and CHANGELOG.md.

Updated: 2026-12-08 15:40 HKT. Uncommitted changes left behind: none

## Goals

1. Keep the personal SideStore source deployable even when Actions commits with `GITHUB_TOKEN`.
2. Surface upstream IPA refreshes when Info.plist version/build do not change.

## State

- Public repo: https://github.com/AndyZHENG0715/sidestore-source
- SideStore URL: https://andyzheng0715.github.io/sidestore-source/source.json
- Pages `build_type`: `workflow` (Actions `upload-pages-artifact` + `deploy-pages`).
- Stale embedded-version news is live for iCTRL + Runner (`v1.98.16`, Info.plist still `1.0` / `1.0.0` build `1`).

## Verification

- `uv run python -m sidestore_source.news_test` — OK
- Seeded previous URLs as `v1.98.15`, regenerated — 2 news items; versions not fabricated — OK
- `uv run validate-source docs/source.json` — OK
- Actions run https://github.com/AndyZHENG0715/sidestore-source/actions/runs/48012571671 — build+deploy success
- Live Pages `source.json` shows 2 apps + 2 news — OK
- SideStore on-device install — not verified

## Recent changes

- Switched Pages publishing to Actions deployment.
- Added stale embedded-version news detection.

## Next steps

- Add the source URL in SideStore and install Runner (+ optional iCTRL).

## Open questions and blockers

- Free Apple ID 3-app limit (SideStore + Runner + optional iCTRL).
- Node 20 deprecation warnings on Actions runners (cosmetic for now).
