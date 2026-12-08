"""Download and inspect IPA metadata without redistributing binaries."""

from __future__ import annotations

import hashlib
import plistlib
import shutil
import tempfile
import zipfile
from pathlib import Path
from urllib.request import Request, urlopen


def download(url: str, dest: Path, *, token: str | None = None) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    headers = {"User-Agent": "sidestore-source-generator"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = Request(url, headers=headers)
    with urlopen(req, timeout=120) as resp, dest.open("wb") as fh:
        shutil.copyfileobj(resp, fh)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _find_app_plist(zf: zipfile.ZipFile) -> tuple[str, dict]:
    candidates = [
        n
        for n in zf.namelist()
        if n.startswith("Payload/")
        and n.endswith(".app/Info.plist")
        and n.count("/") == 2
    ]
    if not candidates:
        raise ValueError("IPA has no Payload/*.app/Info.plist")
    # Prefer the host app (shortest path / non-PlugIns)
    candidates.sort(key=lambda n: (0 if "/PlugIns/" in n else 1, len(n)), reverse=True)
    # Actually prefer non-PlugIns
    candidates.sort(key=lambda n: ("/PlugIns/" in n, len(n)))
    name = candidates[0]
    with zf.open(name) as fh:
        info = plistlib.load(fh)
    return name, info


def _best_icon_member(zf: zipfile.ZipFile, app_dir: str) -> str | None:
    icons = [
        n
        for n in zf.namelist()
        if n.startswith(app_dir)
        and "AppIcon" in n
        and n.lower().endswith(".png")
        and "/PlugIns/" not in n
    ]
    if not icons:
        return None

    def score(n: str) -> tuple[int, int]:
        # Prefer 60@3x / 60@2x phone icons
        preference = 0
        if "60x60@3x" in n:
            preference = 3
        elif "60x60@2x" in n:
            preference = 2
        elif "76x76" in n:
            preference = 1
        return (preference, zf.getinfo(n).file_size)

    icons.sort(key=score, reverse=True)
    return icons[0]


def inspect_ipa(path: Path, *, icon_out: Path | None = None) -> dict:
    size = path.stat().st_size
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    with zipfile.ZipFile(path) as zf:
        plist_name, info = _find_app_plist(zf)
        app_dir = plist_name.rsplit("/", 1)[0] + "/"
        if icon_out is not None:
            member = _best_icon_member(zf, app_dir)
            if member:
                icon_out.parent.mkdir(parents=True, exist_ok=True)
                with zf.open(member) as src, icon_out.open("wb") as dst:
                    shutil.copyfileobj(src, dst)

    bundle_id = info.get("CFBundleIdentifier")
    version = info.get("CFBundleShortVersionString")
    build = info.get("CFBundleVersion")
    min_os = info.get("MinimumOSVersion")
    if not bundle_id or not version or not build:
        raise ValueError(f"IPA Info.plist missing required identity fields: {plist_name}")

    return {
        "bundleIdentifier": str(bundle_id),
        "version": str(version),
        "buildVersion": str(build),
        "minOSVersion": str(min_os) if min_os else None,
        "size": size,
        "sha256": digest,
        "info": info,
        "name": str(info.get("CFBundleDisplayName") or info.get("CFBundleName") or bundle_id),
    }


def fetch_and_inspect(
    url: str,
    cache_path: Path,
    *,
    token: str | None = None,
    icon_out: Path | None = None,
    force: bool = False,
) -> dict:
    if force or not cache_path.exists():
        tmp = cache_path.with_suffix(cache_path.suffix + ".partial")
        download(url, tmp, token=token)
        tmp.replace(cache_path)
    return inspect_ipa(cache_path, icon_out=icon_out)
