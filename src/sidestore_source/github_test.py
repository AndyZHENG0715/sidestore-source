"""Regression checks for versioned assets and platform-specific releases."""

from __future__ import annotations

from .github import find_asset, resolve_channel_release


def release(tag: str, *assets: str, prerelease: bool = False, draft: bool = False) -> dict:
    return {
        "tag_name": tag,
        "prerelease": prerelease,
        "draft": draft,
        "assets": [{"name": name} for name in assets],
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

    # Existing exact-name configuration continues to work.
    ictrl = release("v1.98.16", "iCTRL.ipa", "iCTRLUITests-Runner.ipa")
    assert resolve_channel_release([ictrl], kind="latest") is ictrl
    assert find_asset(ictrl, "iCTRL.ipa")["name"] == "iCTRL.ipa"
    print("github_test: OK")


if __name__ == "__main__":
    main()
