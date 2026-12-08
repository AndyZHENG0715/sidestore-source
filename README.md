# sidestore-source

Personal [SideStore](https://sidestore.io/) / AltStore-compatible app source for apps that do not ship their own official source.

- Hosts **only** `source.json` + icons on GitHub Pages.
- IPA `downloadURL`s point at official upstream GitHub Release assets (no IPA redistribution).
- App list is configuration-driven under `apps/`.
- Generator extracts bundle id, version, build, size and privacy usage strings from the real IPA.

## Install (SideStore)

After Pages is live:

```text
https://andyzheng0715.github.io/sidestore-source/source.json
```

SideStore → Sources → ＋ → paste that URL.

## Current apps

| App | Bundle ID | Upstream asset |
| --- | --- | --- |
| iCTRL Runner | `com.openminis.ictrl.uitests.xctrunner` | [OpenMinis/iCTRL](https://github.com/OpenMinis/iCTRL) `iCTRLUITests-Runner.ipa` |
| iCTRL | `com.openminis.ictrl` | same repo `iCTRL.ipa` |
| DSH Go | `io.github.ccch1mneyyy.dshgo` | [ccch1mneyyy/dsh-Go](https://github.com/ccch1mneyyy/dsh-Go) `dsh-go-*-ios-unsigned.ipa` |

Per-app channels (`stable` / `beta` / `nightly`) live in YAML. iCTRL uses the stable channel; DSH Go uses the newest compatible Go release, including previews. It keeps the same bundle ID and never switches to the separate DSH Run app.

## Setup / run / check

Requires [uv](https://github.com/astral-sh/uv).

```bash
cd ~/Developer/projects/sidestore-source
uv sync
uv run generate-source
uv run validate-source docs/source.json
```

## Add an app

1. Confirm it has **no** official SideStore source (or set `hasOfficialSideStoreSource: true` to skip).
2. Add `apps/<id>.yaml` (copy an existing file).
3. Set `github.owner/repo`, channel `asset` (exact name) or `assetPattern` (case-sensitive glob for versioned names), and optionally `expectedBundleIdentifier`.
   Pattern channels select the newest matching release of the requested kind; releases without the matching platform asset are skipped, and ambiguous matches fail safely.
   The `latest_compatible` kind includes prereleases and requires `expectedBundleIdentifier`: candidates with a different embedded bundle ID are skipped, so the newest matching app can be selected without replacing its identity.
4. Optionally set `includeReleaseNotes: false` when the upstream release notes are not applicable to iOS.
5. Run `uv run generate-source`.

## Automation

`.github/workflows/update-source.yml` runs every 6 hours, on `workflow_dispatch`, and on pushes to main that change app configs or generator code. It:

1. Regenerates `docs/source.json` (keeps the previous file if upstream fails)
2. Commits only when the output changes
3. Deploys `docs/` with **GitHub Actions Pages** (`upload-pages-artifact` + `deploy-pages`)

Branch-based Pages is not used: commits made with `GITHUB_TOKEN` do not trigger those builds.

### Stale Info.plist versions

Some upstreams (including iCTRL) bump the GitHub release tag without changing `CFBundleShortVersionString` / `CFBundleVersion`. The generator never invents IPA version metadata. When it sees a new release asset with the same embedded version+build as the previous source entry, it adds a SideStore **news** item with `notify: true` so clients can surface a reinstall hint.

## Notes

- Upstream iCTRL release tags (e.g. `v1.98.16`) may not match `CFBundleShortVersionString` inside the IPA. SideStore update detection follows the Info.plist version; version notes record both.
- Free Apple ID + SideStore still has the 3-app limit; Runner is required, companion iCTRL is optional if you mount the DDI another way.

## License

[MIT](LICENSE). Upstream IPA binaries remain under their own licenses; this repo does not redistribute them.
