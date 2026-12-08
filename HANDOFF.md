# Handoff

Current state only. Overwrite stale content instead of appending; history lives in git and CHANGELOG.md.

Updated: 2026-12-09 01:30 HKT. Uncommitted changes left behind: none after the accompanying commit.

## Goals

1. Keep the personal SideStore source deployable and automatically follow official upstream iOS release assets.
2. Surface upstream IPA refreshes when Info.plist version/build do not change.

## State

- Repo: https://github.com/AndyZHENG0715/sidestore-source
- SideStore URL (unchanged): https://andyzheng0715.github.io/sidestore-source/source.json
- Pages uses Actions deployment; scheduled refresh every 6 hours.
- Generated source has DSH Go (v1.7.0, embedded 1.7.0/build 1, bundle `io.github.ccch1mneyyy.dshgo`), iCTRL Runner and iCTRL.
- DSH Go tracks the newest Go release (stable or preview) with a matching iOS asset and the original embedded bundle ID; Android-only builds, DSH Run assets and mismatched app identities are skipped. Currently the newest compatible release is still v1.7.0. The source points directly to upstream IPAs.
- Existing stale-version notices for iCTRL and Runner remain unchanged.

## Verification

- `uv sync --locked` — OK
- `uv run python -m sidestore_source.github_test` — OK (versioned filename; stable/preview ordering; Android-only, separate Run and mismatched bundle-ID skipping; draft, ambiguity and exact-name behavior)
- `uv run python -m sidestore_source.news_test` — OK
- `uv run generate-source --root .` — OK (3 apps, 2 news)
- `uv run validate-source docs/source.json` — OK
- DSH Go IPA SHA-256 matches upstream asset digest; metadata and icon extracted from actual IPA.
- Actions run https://github.com/AndyZHENG0715/sidestore-source/actions/runs/48118893176 — build and deploy success.
- Live Pages JSON matches the locally verified generated source; the current iOS IPA and other apps remain unchanged.
- On-device DSH Go installation remains unverified.

## Recent changes

- Enabled newest compatible DSH Go release (including previews); added bundle-ID fallback and regression tests.
- Added push-triggered refresh/deploy and regression checks to the existing Actions workflow.

## Next steps

- Test DSH Go installation in SideStore; iOS capabilities may differ from Android.

## Open questions and blockers

- Free Apple ID app/extension limits may affect installation.
- Node 20 deprecation warnings on Actions runners (cosmetic for now).
