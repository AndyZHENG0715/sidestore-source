"""Generate docs/source.json from source.yaml + apps/*.yaml."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import yaml

from .github import find_asset, list_releases, resolve_channel_release
from .ipa import fetch_and_inspect
from .permissions import sidestore_permissions
from .validate import load_schema, validate_source

ROOT = Path(__file__).resolve().parents[2]
CHANNEL_ORDER = ("nightly", "beta", "stable")


def load_yaml(path: Path) -> dict:
    data = yaml.safe_load(path.read_text())
    if not isinstance(data, dict):
        raise ValueError(f"{path} must be a mapping")
    return data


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


def build_version_entry(*, meta: dict, asset: dict, release: dict, channel: str) -> dict:
    tag = release.get("tag_name") or ""
    body = (release.get("body") or "").strip()
    parts = [f"Upstream {tag} ({channel})."]
    if body:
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


def build_app(cfg: dict, *, root: Path, pages_base: str, token: str | None, cache_dir: Path) -> dict:
    owner = cfg["github"]["owner"]
    repo = cfg["github"]["repo"]
    releases = list_releases(owner, repo, token=token)

    versions: list[dict] = []
    latest_meta: dict | None = None
    channels = cfg.get("channels") or {}

    for channel in CHANNEL_ORDER:
        ch = channels.get(channel) or {}
        if not ch.get("enabled"):
            continue
        release = resolve_channel_release(
            releases,
            kind=ch.get("kind", "latest"),
            tag_prefix=ch.get("tagPrefix"),
        )
        asset_name = ch["asset"]
        asset = find_asset(release, asset_name)
        tag = release.get("tag_name") or "unknown"
        cache_path = cache_dir / owner / repo / tag / asset_name
        # Inspect once; icon path uses bundle id from IPA metadata.
        tmp_icon = cache_path.with_suffix(cache_path.suffix + ".icon.png")
        meta = fetch_and_inspect(
            asset["browser_download_url"], cache_path, token=token, icon_out=tmp_icon
        )
        icon_path = root / "docs" / "assets" / "icons" / f"{meta['bundleIdentifier']}.png"
        icon_path.parent.mkdir(parents=True, exist_ok=True)
        if tmp_icon.exists():
            tmp_icon.replace(icon_path)
        versions.append(build_version_entry(meta=meta, asset=asset, release=release, channel=channel))
        if latest_meta is None:
            latest_meta = meta

    if not versions or latest_meta is None:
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
    expected = cfg.get("expectedBundleIdentifier")
    if expected and expected != bundle_id:
        raise RuntimeError(f"{cfg['id']}: expected bundle id {expected}, got {bundle_id}")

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
    return {k: v for k, v in app.items() if v is not None}


def generate(root: Path, *, token: str | None = None) -> dict:
    source_cfg = load_yaml(root / "source.yaml")
    pages_base = source_cfg["pagesBaseURL"]
    apps = []
    cache_dir = root / ".cache" / "ipas"
    for cfg in load_app_configs(root / "apps"):
        print(f"building {cfg['id']} ...", file=sys.stderr)
        apps.append(
            build_app(cfg, root=root, pages_base=pages_base, token=token, cache_dir=cache_dir)
        )

    source = {
        "name": source_cfg["name"],
        "identifier": source_cfg["identifier"],
        "subtitle": source_cfg.get("subtitle"),
        "description": (source_cfg.get("description") or "").strip() or None,
        "website": source_cfg.get("website"),
        "tintColor": source_cfg.get("tintColor"),
        "sourceURL": source_cfg.get("sourceURL"),
        "apps": apps,
        "news": source_cfg.get("news") or [],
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
        data = generate(root)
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

    print(f"wrote {out} ({len(data['apps'])} apps)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
