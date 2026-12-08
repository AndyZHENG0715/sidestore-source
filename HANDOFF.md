# Handoff

Current state only. Overwrite stale content instead of appending; history lives in git and CHANGELOG.md.

Updated: 2026-12-08 15:42 HKT. Uncommitted changes left behind: none

## Goals

1. Keep the personal SideStore source deployable even when Actions commits with `GITHUB_TOKEN`.
2. Surface upstream IPA refreshes when Info.plist version/build do not change.

## State

- Public repo: https://github.com/AndyZHENG0715/sidestore-source
- SideStore URL: https://andyzheng0715.github.io/sidestore-source/source.json
- Pages `build_type` set to `workflow` (Actions deploy, not branch builds).
- Generator emits `news` with `notify: true` when downloadURL/tag advances but embedded version+build stay the same.
- Current `docs/source.json` includes stale-version news for iCTRL + Runner at upstream `v1.98.16`.

## Verification

- `uv run python -m sidestore_source.news_test` — OK
- Seeded previous URLs as `v1.98.15`, regenerated — 2 news items, versions still `1.0` / `1.0.0` build `1` — OK
- `uv run validate-source docs/source.json` — OK
- Workflow end-to-end deploy — pending after push + `workflow_dispatch`
- SideStore on-device install — not verified

## Recent changes

- Switched Pages publishing to `upload-pages-artifact` + `deploy-pages`.
- Added stale embedded-version news detection (`news.py`).

## Next steps

- Confirm Actions Pages deploy succeeds after this push.
- Add the source URL in SideStore and install Runner (+ optional iCTRL).

## Open questions and blockers

- Free Apple ID 3-app limit (SideStore + Runner + optional iCTRL).
