"""Local checks for stale-version news detection (run: uv run python -m sidestore_source.news_test)."""

from __future__ import annotations

from .news import release_tag_from_download_url, stale_embedded_version_news


def main() -> None:
    assert (
        release_tag_from_download_url(
            "https://github.com/OpenMinis/iCTRL/releases/download/v1.98.16/iCTRL.ipa"
        )
        == "v1.98.16"
    )

    prev = {
        "version": "1.0",
        "buildVersion": "1",
        "downloadURL": "https://github.com/OpenMinis/iCTRL/releases/download/v1.98.15/iCTRLUITests-Runner.ipa",
    }
    new = {
        "version": "1.0",
        "buildVersion": "1",
        "date": "2026-10-26T15:06:32+00:00",
        "downloadURL": "https://github.com/OpenMinis/iCTRL/releases/download/v1.98.16/iCTRLUITests-Runner.ipa",
    }
    release = {
        "tag_name": "v1.98.16",
        "html_url": "https://github.com/OpenMinis/iCTRL/releases/tag/v1.98.16",
        "published_at": "2026-10-26T15:06:32Z",
    }
    item = stale_embedded_version_news(
        app_name="iCTRL Runner",
        bundle_identifier="com.openminis.ictrl.uitests.xctrunner",
        previous_version=prev,
        new_version=new,
        release=release,
        channel="stable",
    )
    assert item is not None
    assert item["notify"] is True
    assert item["identifier"] == "upstream-stale-com.openminis.ictrl.uitests.xctrunner-v1.98.16"
    assert "1.0" in item["caption"] and "build 1" in item["caption"]

    # Same asset → no news
    assert (
        stale_embedded_version_news(
            app_name="iCTRL Runner",
            bundle_identifier="com.openminis.ictrl.uitests.xctrunner",
            previous_version=new,
            new_version=new,
            release=release,
            channel="stable",
        )
        is None
    )

    # Real version bump → no stale news (SideStore can update normally)
    bumped = dict(new, version="1.1")
    assert (
        stale_embedded_version_news(
            app_name="iCTRL Runner",
            bundle_identifier="com.openminis.ictrl.uitests.xctrunner",
            previous_version=prev,
            new_version=bumped,
            release=release,
            channel="stable",
        )
        is None
    )

    print("news_test: OK")


if __name__ == "__main__":
    main()
