# Handoff

Current state only. Overwrite stale content instead of appending; history lives in git and CHANGELOG.md.

Updated: 2026-12-09 01:22 HKT. Uncommitted changes left behind: none after the accompanying commit.

## Goals

1. Keep the personal SideStore source deployable and automatically follow official upstream iOS release assets.
2. Surface upstream IPA refreshes when Info.plist version/build do not change.

## State

- Repo: https://github.com/AndyZHENG0715/sidestore-source
- SideStore URL (unchanged): https://andyzheng0715.github.io/sidestore-source/source.json
- Pages uses Actions deployment; scheduled refresh every 6 hours.
- Generated source has DSH Go (v1.7.0, embedded 1.7.0/build 1, bundle `io.github.ccch1mneyyy.dshgo`), iCTRL Runner and iCTRL.
- DSH Go tracks the newest stable release that has exactly one matching iOS asset; no Android-only releases or DSH Run previews. The source points directly to upstream IPAs.
- Existing stale-version notices for iCTRL and Runner remain unchanged.

## Verification

- `uv sync --locked` — OK
- `uv run python -m sidestore_source.github_test` — OK (versioned filename, Android-only release, draft/prerelease, ambiguity, exact name)
- `uv run python -m sidestore_source.news_test` — OK
- `uv run generate-source --root .` — OK (3 apps, 2 news)
- `uv run validate-source docs/source.json` — OK
- DSH Go IPA SHA-256 matches upstream asset digest; metadata and icon extracted from actual IPA.
- Actions run https://github.com/AndyZHENG0715/sidestore-source/actions/runs/48117416182 — build and deploy success.
- Live Pages source JSON and DSH Go icon match the verified generated files.
- On-device DSH Go installation remains unverified.

## Recent changes

- Added DSH Go stable iOS config with versioned asset matching.
- Added push-triggered refresh/deploy and regression checks to the existing Actions workflow.

## Next steps

- Test DSH Go installation in SideStore; iOS capabilities may differ from Android.

## Open questions and blockers

- Free Apple ID app/extension limits may affect installation.
- Node 20 deprecation warnings on Actions runners (cosmetic for now).
