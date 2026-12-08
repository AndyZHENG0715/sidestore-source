"""Resolve GitHub Releases for configured channels."""

from __future__ import annotations

import json
import os
from fnmatch import fnmatchcase
from typing import Any
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


API = "https://api.github.com"


def _headers(token: str | None) -> dict[str, str]:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "sidestore-source-generator",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    token = token or os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def api_get(path: str, *, token: str | None = None, query: dict | None = None) -> Any:
    url = f"{API}{path}"
    if query:
        url = f"{url}?{urlencode(query)}"
    req = Request(url, headers=_headers(token))
    try:
        with urlopen(req, timeout=60) as resp:
            return json.load(resp)
    except HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"GitHub API {exc.code} for {url}: {body[:300]}") from exc


def list_releases(owner: str, repo: str, *, token: str | None = None, per_page: int = 30) -> list[dict]:
    return api_get(f"/repos/{owner}/{repo}/releases", token=token, query={"per_page": per_page})


def find_asset(
    release: dict, asset_name: str | None = None, *, asset_pattern: str | None = None
) -> dict:
    if bool(asset_name) == bool(asset_pattern):
        raise ValueError("Specify exactly one of asset or assetPattern")
    assets = release.get("assets") or []
    matches = [
        asset for asset in assets
        if (
            fnmatchcase(asset.get("name") or "", asset_pattern)
            if asset_pattern else asset.get("name") == asset_name
        )
    ]
    if len(matches) == 1:
        return matches[0]
    names = [a.get("name") for a in assets]
    selector = asset_pattern or asset_name
    if matches:
        raise RuntimeError(
            f"Release {release.get('tag_name')!r} has ambiguous asset selector {selector!r}: "
            f"{[a.get('name') for a in matches]}"
        )
    raise RuntimeError(
        f"Release {release.get('tag_name')!r} has no asset {selector!r}. Assets: {names}"
    )


def resolve_channel_release(
    releases: list[dict],
    *,
    kind: str,
    tag_prefix: str | None = None,
    asset_pattern: str | None = None,
) -> dict:
    published = [r for r in releases if not r.get("draft")]
    if asset_pattern:
        # Multi-platform projects may release a version without an iOS asset.
        published = [
            r for r in published
            if any(
                fnmatchcase(a.get("name") or "", asset_pattern)
                for a in (r.get("assets") or [])
            )
        ]
    if kind == "latest_compatible":
        if published:
            return published[0]
        raise RuntimeError("No published release with matching asset found")
    if kind == "latest":
        for r in published:
            if not r.get("prerelease"):
                return r
        raise RuntimeError("No stable (non-prerelease) release found")
    if kind == "prerelease":
        for r in published:
            if r.get("prerelease"):
                return r
        raise RuntimeError("No prerelease found")
    if kind == "tag_prefix":
        if not tag_prefix:
            raise ValueError("tag_prefix required for kind=tag_prefix")
        for r in published:
            tag = r.get("tag_name") or ""
            if tag.startswith(tag_prefix):
                return r
        raise RuntimeError(f"No release with tag prefix {tag_prefix!r}")
    raise ValueError(f"Unknown channel kind: {kind}")
