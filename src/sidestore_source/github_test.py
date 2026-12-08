"""Regression checks for versioned assets and platform-specific releases."""

from __future__ import annotations

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from .generate import build_app
from .github import find_asset, resolve_channel_release


def release(tag: str, *assets: str, prerelease: bool = False, draft: bool = False) -> dict:
    return {
        "tag_name": tag,
        "prerelease": prerelease,
        "draft": draft,
        "created_at": "2026-12-08T12:00:00Z",
        "assets": [
            {"name": name, "size": 100,
             "browser_download_url": f"https://github.com/example/go/releases/download/{tag}/{name}"}
            for name in assets
        ],
    }


def main() -> None:
    pattern = "dsh-go-*-ios-unsigned.ipa"
    ios = release("v1.7.0", "dsh-go-1.7.0-arm64.apk", "dsh-go-1.7.0-ios-unsigned.ipa")
    releases = [
        release("v1.9.0", "dsh-go-1.9.0-ios-unsigned.ipa", draft=True),
        release("v1.8.0-run.1", "dsh-run-1.8.0-run.1-arm64.apk", prerelease=True),
        release("v1.8.0-beta", "dsh-go-1.8.0-beta-ios-unsigned.ipa", prerelease=True),
        release("v1.7.1", "dsh-go-1.7.1-arm64.apk"),
        ios,
    ]
    selected = resolve_channel_release(releases, kind="latest", asset_pattern=pattern)
    assert selected is ios
    assert find_asset(selected, asset_pattern=pattern)["name"] == "dsh-go-1.7.0-ios-unsigned.ipa"
    future = release("v1.8.0", "dsh-go-1.8.0-ios-unsigned.ipa")
    selected = resolve_channel_release([future, *releases], kind="latest", asset_pattern=pattern)
    assert find_asset(selected, asset_pattern=pattern)["name"] == "dsh-go-1.8.0-ios-unsigned.ipa"

    try:
        find_asset(release("v2.0.0", "dsh-go-2.0.0-ios-unsigned.ipa",
                           "dsh-go-other-ios-unsigned.ipa"), asset_pattern=pattern)
    except RuntimeError as exc:
        assert "ambiguous" in str(exc)
    else:
        raise AssertionError("Ambiguous glob must fail")

    try:
        resolve_channel_release(releases[:-1], kind="latest", asset_pattern=pattern)
    except RuntimeError as exc:
        assert "No stable" in str(exc)
    else:
        raise AssertionError("Missing iOS assets must fail")

    # Newest Go preview is chosen, but not drafts, other platforms or DSH Run.
    preview = releases[2]
    run_ios = release("v1.8.0-run.2", "dsh-run-1.8.0-run.2-ios-unsigned.ipa", prerelease=True)
    all_releases = [run_ios, *releases]
    selected = resolve_channel_release(all_releases, kind="latest_compatible", asset_pattern=pattern)
    assert selected is preview
    selected = resolve_channel_release([future, *all_releases], kind="latest_compatible", asset_pattern=pattern)
    assert selected is future
    assert resolve_channel_release([run_ios, releases[1], ios], kind="latest_compatible", asset_pattern=pattern) is ios

    # Even if a matching IPA is named like Go, a different identity cannot replace Go.
    expected = "io.github.ccch1mneyyy.dshgo"
    mismatched = release("v1.9.0-beta", "dsh-go-1.9.0-beta-ios-unsigned.ipa", prerelease=True)
    cfg = {
        "id": "dsh-go", "name": "DSH Go", "developerName": "Example",
        "github": {"owner": "example", "repo": "go"},
        "expectedBundleIdentifier": expected, "localizedDescription": "Go",
        "channels": {"stable": {"enabled": True, "assetPattern": pattern, "kind": "latest_compatible"}},
    }

    def inspect(url, cache_path, *, token=None, icon_out=None):
        bundle = expected + ".run" if "v1.9.0-beta" in url else expected
        return {
            "bundleIdentifier": bundle, "name": "DSH Go", "info": {},
            "version": "1.8.0" if "v1.8.0-beta" in url else "1.7.0",
            "buildVersion": "1",
        }

    with TemporaryDirectory() as directory:
        root = Path(directory)
        for offered, chosen, label in [
            ([mismatched, *all_releases], preview, "preview"),
            ([mismatched, run_ios, ios], ios, "stable"),
        ]:
            with patch("sidestore_source.generate.list_releases", return_value=offered), \
                 patch("sidestore_source.generate.fetch_and_inspect", side_effect=inspect):
                app, _ = build_app(cfg, root=root, pages_base="https://example.org",
                                   token=None, cache_dir=root / "cache", previous_source=None)
            assert app["bundleIdentifier"] == expected
            assert app["downloadURL"] == find_asset(chosen, asset_pattern=pattern)["browser_download_url"]
            assert f"({label})" in app["versionDescription"]

    # Existing exact-name configuration continues to work.
    ictrl = release("v1.98.16", "iCTRL.ipa", "iCTRLUITests-Runner.ipa")
    assert resolve_channel_release([ictrl], kind="latest") is ictrl
    assert find_asset(ictrl, "iCTRL.ipa")["name"] == "iCTRL.ipa"
    print("github_test: OK")


if __name__ == "__main__":
    main()
