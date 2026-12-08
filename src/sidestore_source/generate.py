"""Generate docs/source.json from source.yaml + apps/*.yaml."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import yaml

from .github import find_asset, list_releases, resolve_channel_release
from .ipa import fetch_and_inspect
from .news import stale_embedded_version_news
from .permissions import sidestore_permissions
from .validate import load_schema, validate_source

ROOT = Path(__file__).resolve().parents[2]
CHANNEL_ORDER = ("nightly", "beta", "stable")


def load_yaml(path: Path) -> dict:
    data = yaml.safe_load(path.read_text())
    if not isinstance(data, dict):
        raise ValueError(f"{path} must be a mapping")
    return data


def load_previous_source(path: Path) -> dict | None:
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text())
    except json.JSONDecodeError:
        return None
    return data if isinstance(data, dict) else None


def previous_app_version(previous: dict | None, bundle_identifier: str) -> dict | None:
    if not previous:
        return None
    for app in previous.get("apps") or []:
        if app.get("bundleIdentifier") == bundle_identifier:
            versions = app.get("versions") or []
            return versions[0] if versions else None
    return None


def load_app_configs(apps_dir: Path) -> list[dict]:
    configs = []
    for path in sorted(apps_dir.glob("*.yaml")):
        cfg = load_yaml(path)
        cfg["_path"] = str(path)
        if cfg.get("enabled", True) is False:
            continue
        if cfg.get("hasOfficialSideStoreSource"):
            print(f"skip {path.name}: hasOfficialSideStoreSource=true", file=sys.stderr)
            continue
        configs.append(cfg)
    return configs


def release_date(release: dict) -> str:
    raw = release.get("published_at") or release.get("created_at")
    if not raw:
        from datetime import datetime, timezone

        return datetime.now(timezone.utc).strftime("%Y-%m-%d")
    return raw.replace("Z", "+00:00") if raw.endswith("Z") else raw


def build_version_entry(
    *, meta: dict, asset: dict, release: dict, channel: str, include_release_notes: bool = True
) -> dict:
    tag = release.get("tag_name") or ""
    body = (release.get("body") or "").strip()
    parts = [f"Upstream {tag} ({channel})."]
    if body and include_release_notes:
        first = next((ln.strip() for ln in body.splitlines() if ln.strip()), "")
        if first:
            parts.append(first[:240])
    if tag.lstrip("v") and tag.lstrip("v") != meta["version"]:
        parts.append(
            f"Info.plist version is {meta['version']} "
            f"(build {meta['buildVersion']}); GitHub tag is {tag}."
        )
    entry = {
        "version": meta["version"],
        "buildVersion": meta["buildVersion"],
        "date": release_date(release),
        "localizedDescription": " ".join(parts),
        "downloadURL": asset["browser_download_url"],
        "size": int(asset["size"]),
    }
    if meta.get("minOSVersion"):
        entry["minOSVersion"] = meta["minOSVersion"]
    return entry


def build_app(
    cfg: dict,
    *,
    root: Path,
    pages_base: str,
    token: str | None,
    cache_dir: Path,
    previous_source: dict | None,
) -> tuple[dict, list[dict[str, Any]]]:
    owner = cfg["github"]["owner"]
    repo = cfg["github"]["repo"]
    releases = list_releases(owner, repo, token=token)

    versions: list[dict] = []
    news_items: list[dict[str, Any]] = []
    latest_meta: dict | None = None
    latest_release: dict | None = None
    latest_channel: str | None = None
    channels = cfg.get("channels") or {}
    expected = cfg.get("expectedBundleIdentifier")

    for channel in CHANNEL_ORDER:
        ch = channels.get(channel) or {}
        if not ch.get("enabled"):
            continue
        kind = ch.get("kind", "latest")
        if kind == "latest_compatible" and not expected:
            raise ValueError(f"{cfg['id']}: latest_compatible requires expectedBundleIdentifier")
        candidates = releases
        while True:
            release = resolve_channel_release(
                candidates,
                kind=kind,
                tag_prefix=ch.get("tagPrefix"),
                asset_pattern=ch.get("assetPattern"),
            )
            asset = find_asset(release, ch.get("asset"), asset_pattern=ch.get("assetPattern"))
            asset_name = asset["name"]
            tag = release.get("tag_name") or "unknown"
            cache_path = cache_dir / owner / repo / tag / asset_name
            tmp_icon = cache_path.with_suffix(cache_path.suffix + ".icon.png")
            meta = fetch_and_inspect(
                asset["browser_download_url"], cache_path, token=token, icon_out=tmp_icon
            )
            if kind != "latest_compatible" or meta["bundleIdentifier"] == expected:
                break
            # A different app is not an update, even if the filename matches.
            print(
                f"skip {cfg['id']} {tag}: expected bundle id {expected}, "
                f"got {meta['bundleIdentifier']}",
                file=sys.stderr,
            )
            tmp_icon.unlink(missing_ok=True)
            candidates = [r for r in candidates if r is not release]
        release_channel = (
            "preview" if release.get("prerelease") else "stable"
        ) if kind == "latest_compatible" else channel
        icon_path = root / "docs" / "assets" / "icons" / f"{meta['bundleIdentifier']}.png"
        icon_path.parent.mkdir(parents=True, exist_ok=True)
        if tmp_icon.exists():
            tmp_icon.replace(icon_path)
        versions.append(
            build_version_entry(
                meta=meta, asset=asset, release=release, channel=release_channel,
                include_release_notes=cfg.get("includeReleaseNotes", True),
            )
        )
        if latest_meta is None:
            latest_meta = meta
            latest_release = release
            latest_channel = release_channel

    if not versions or latest_meta is None or latest_release is None or latest_channel is None:
        raise RuntimeError(f"{cfg['id']}: no enabled channels produced versions")

    deduped: list[dict] = []
    seen: set[tuple] = set()
    for v in versions:
        key = (v["version"], v["downloadURL"], v.get("buildVersion"))
        if key in seen:
            continue
        seen.add(key)
        deduped.append(v)
    versions = deduped

    bundle_id = latest_meta["bundleIdentifier"]
    if expected and expected != bundle_id:
        raise RuntimeError(f"{cfg['id']}: expected bundle id {expected}, got {bundle_id}")

    prev = previous_app_version(previous_source, bundle_id)
    item = stale_embedded_version_news(
        app_name=str(cfg.get("name") or latest_meta["name"]),
        bundle_identifier=bundle_id,
        previous_version=prev,
        new_version=versions[0],
        release=latest_release,
        channel=latest_channel,
    )
    if item:
        news_items.append({k: v for k, v in item.items() if v is not None})
        print(
            f"news: {bundle_id} same Info.plist "
            f"{versions[0]['version']}/{versions[0]['buildVersion']} "
            f"but new upstream asset → notify",
            file=sys.stderr,
        )

    info = latest_meta["info"]
    app = {
        "name": cfg.get("name") or latest_meta["name"],
        "bundleIdentifier": bundle_id,
        "developerName": cfg["developerName"],
        "subtitle": cfg.get("subtitle"),
        "localizedDescription": str(cfg["localizedDescription"]).strip(),
        "iconURL": f"{pages_base.rstrip('/')}/assets/icons/{bundle_id}.png",
        "tintColor": cfg.get("tintColor"),
        "category": cfg.get("category", "other"),
        "versions": versions,
        "permissions": sidestore_permissions(info),
        "version": versions[0]["version"],
        "versionDate": versions[0]["date"],
        "versionDescription": versions[0].get("localizedDescription"),
        "downloadURL": versions[0]["downloadURL"],
        "size": versions[0]["size"],
    }
    if cfg.get("beta"):
        app["beta"] = True
    return {k: v for k, v in app.items() if v is not None}, news_items


def merge_news(static_news: list, generated: list[dict], previous: dict | None) -> list[dict]:
    """Static YAML news + new stale-version notices; keep prior auto notices for current tags."""
    by_id: dict[str, dict] = {}
    for item in static_news or []:
        if isinstance(item, dict) and item.get("identifier"):
            by_id[str(item["identifier"])] = item
    # Retain previous auto-generated stale notices so identifiers stay stable
    for item in (previous or {}).get("news") or []:
        ident = str(item.get("identifier") or "")
        if ident.startswith("upstream-stale-"):
            by_id[ident] = item
    for item in generated:
        by_id[str(item["identifier"])] = item
    # Prefer generated/current order: static first, then auto by date desc
    static_ids = {str(i.get("identifier")) for i in (static_news or []) if isinstance(i, dict)}
    static_out = [by_id[i] for i in static_ids if i in by_id]
    auto_out = [v for k, v in by_id.items() if k not in static_ids]
    auto_out.sort(key=lambda n: str(n.get("date") or ""), reverse=True)
    return static_out + auto_out


def generate(root: Path, *, token: str | None = None, previous_path: Path | None = None) -> dict:
    source_cfg = load_yaml(root / "source.yaml")
    pages_base = source_cfg["pagesBaseURL"]
    out_path = previous_path or (root / "docs" / "source.json")
    previous = load_previous_source(out_path)

    apps = []
    generated_news: list[dict] = []
    cache_dir = root / ".cache" / "ipas"
    for cfg in load_app_configs(root / "apps"):
        print(f"building {cfg['id']} ...", file=sys.stderr)
        app, news = build_app(
            cfg,
            root=root,
            pages_base=pages_base,
            token=token,
            cache_dir=cache_dir,
            previous_source=previous,
        )
        apps.append(app)
        generated_news.extend(news)

    news = merge_news(source_cfg.get("news") or [], generated_news, previous)

    source = {
        "name": source_cfg["name"],
        "identifier": source_cfg["identifier"],
        "subtitle": source_cfg.get("subtitle"),
        "description": (source_cfg.get("description") or "").strip() or None,
        "website": source_cfg.get("website"),
        "tintColor": source_cfg.get("tintColor"),
        "sourceURL": source_cfg.get("sourceURL"),
        "apps": apps,
        "news": news,
    }
    return {k: v for k, v in source.items() if v is not None}


def atomic_write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    tmp.replace(path)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--out", type=Path, default=None)
    parser.add_argument("--preserve-on-error", action="store_true", default=True)
    parser.add_argument("--no-preserve-on-error", action="store_false", dest="preserve_on_error")
    args = parser.parse_args(argv)

    root = args.root.resolve()
    out = (args.out or (root / "docs" / "source.json")).resolve()

    try:
        data = generate(root, previous_path=out)
        schema = load_schema(root / ".cache" / "sidestore-schema.json")
        errors = validate_source(data, schema)
        if errors:
            raise RuntimeError("validation failed:\n  - " + "\n  - ".join(errors))
        atomic_write_json(out, data)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        if args.preserve_on_error and out.exists():
            print(f"preserved previous {out}", file=sys.stderr)
            return 2
        return 1

    print(f"wrote {out} ({len(data['apps'])} apps, {len(data.get('news') or [])} news)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
