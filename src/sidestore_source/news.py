"""News items for upstream releases that SideStore cannot see as version bumps."""

from __future__ import annotations

from typing import Any


def release_tag_from_download_url(url: str) -> str | None:
    """Parse .../releases/download/<tag>/<asset> → tag."""
    parts = url.rstrip("/").split("/")
    try:
        i = parts.index("download")
    except ValueError:
        return None
    if i + 1 >= len(parts):
        return None
    return parts[i + 1] or None


def stale_embedded_version_news(
    *,
    app_name: str,
    bundle_identifier: str,
    previous_version: dict[str, Any] | None,
    new_version: dict[str, Any],
    release: dict[str, Any],
    channel: str,
) -> dict[str, Any] | None:
    """If upstream shipped a new IPA with the same Info.plist version+build, emit news.

    Does not change or invent IPA version metadata — only notifies via source news.
    """
    if not previous_version:
        return None

    if str(previous_version.get("version")) != str(new_version.get("version")):
        return None
    if str(previous_version.get("buildVersion") or "") != str(
        new_version.get("buildVersion") or ""
    ):
        return None
    if previous_version.get("downloadURL") == new_version.get("downloadURL"):
        return None

    tag = (
        release.get("tag_name")
        or release_tag_from_download_url(str(new_version.get("downloadURL") or ""))
        or "unknown"
    )
    version = new_version.get("version")
    build = new_version.get("buildVersion")
    html_url = release.get("html_url") or ""
    date = new_version.get("date") or release.get("published_at") or ""

    return {
        "title": f"{app_name}: upstream {tag}",
        "identifier": f"upstream-stale-{bundle_identifier}-{tag}",
        "caption": (
            f"Upstream published {tag} ({channel}) but the IPA Info.plist is still "
            f"version {version} (build {build}). SideStore will not offer a normal "
            f"update — reinstall from this source to get the new binary."
        ),
        "date": date,
        "notify": True,
        "appID": bundle_identifier,
        "url": html_url or None,
        "tintColor": None,
    }
