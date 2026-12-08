# Changelog

All notable changes to this project are documented here.
The format follows [Keep a Changelog 1.1.0](https://keepachangelog.com/en/1.1.0/),
and versions follow [SemVer 2.0.0](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- DSH Go stable iOS release feed, using unique versioned-asset matching and skipping Android-only releases and their installation directions.
- Regression checks for versioned asset resolution and unchanged exact-name configs.

- Published GitHub Pages site from `docs/` with live `source.json`.
- Personal SideStore / AltStore source generator (`uv run generate-source`).
- App configs for OpenMinis iCTRL companion + XCUITest runner (stable channel).
- GitHub Actions workflow: refresh every 6 hours / workflow_dispatch; preserve last valid source on upstream failure; commit only when output changes.
- Docs site files under `docs/` for GitHub Pages (`source.json`, icons, index).
- Applied [project-template](https://github.com/AndyZHENG0715/project-template) (`ff2ea5f`, 2026-12-08).
- SideStore news notifications when upstream ships a new IPA with unchanged Info.plist version/build.

### Changed

- DSH Go follows the newest compatible iOS build, including prereleases, while skipping Android-only releases, the separate DSH Run app and mismatched bundle IDs.

- Refresh/deploy on pushes that change app configs or generator code, in addition to scheduled/manual runs.

- Pages publishing moved from branch `/docs` to explicit Actions deployment (`configure-pages` / `upload-pages-artifact` / `deploy-pages`) so `GITHUB_TOKEN` commits still update the site.
