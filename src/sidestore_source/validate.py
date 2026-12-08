"""Validate generated source.json against SideStore schema (+ practical AltStore fields)."""

from __future__ import annotations

import argparse
import copy
import json
import sys
from pathlib import Path
from urllib.request import urlopen

import jsonschema

SCHEMA_URL = (
    "https://raw.githubusercontent.com/SideStore/sidestore-source-types/main/schema.json"
)


def load_schema(cache: Path) -> dict:
    cache.parent.mkdir(parents=True, exist_ok=True)
    if not cache.exists():
        with urlopen(SCHEMA_URL, timeout=60) as resp:
            cache.write_bytes(resp.read())
    return json.loads(cache.read_text())


def relax_schema(schema: dict) -> dict:
    """SideStore clients accept many AltStore fields the published schema rejects."""
    schema = copy.deepcopy(schema)
    for name, node in (schema.get("definitions") or {}).items():
        if isinstance(node, dict) and node.get("additionalProperties") is False:
            node["additionalProperties"] = True
        if name == "Version":
            props = node.setdefault("properties", {})
            props.setdefault("buildVersion", {"type": "string"})
            props.setdefault("marketingVersion", {"type": "string"})
        if name == "App":
            props = node.setdefault("properties", {})
            props.setdefault("category", {"type": "string"})
            props.setdefault("appPermissions", {"type": "object"})
        if name == "Source":
            props = node.setdefault("properties", {})
            for key in ("subtitle", "description", "website", "tintColor", "iconURL", "headerURL"):
                props.setdefault(key, {"type": "string"})
    return schema


def validate_source(data: dict, schema: dict) -> list[str]:
    errors: list[str] = []
    validator = jsonschema.Draft7Validator(relax_schema(schema))
    for err in sorted(validator.iter_errors(data), key=lambda e: list(e.path)):
        path = ".".join(str(p) for p in err.path) or "<root>"
        errors.append(f"{path}: {err.message}")

    apps = data.get("apps") or []
    if not apps:
        errors.append("apps: must not be empty")
    seen_ids: set[str] = set()
    for i, app in enumerate(apps):
        bid = app.get("bundleIdentifier")
        if bid in seen_ids:
            errors.append(f"apps[{i}].bundleIdentifier: duplicate {bid}")
        seen_ids.add(bid)
        versions = app.get("versions") or []
        if not versions:
            errors.append(f"apps[{i}].versions: empty")
            continue
        for j, ver in enumerate(versions):
            url = ver.get("downloadURL") or ""
            if not url.startswith("https://"):
                errors.append(f"apps[{i}].versions[{j}].downloadURL: must be https")
            if int(ver.get("size") or 0) <= 0:
                errors.append(f"apps[{i}].versions[{j}].size: must be > 0")
            # Prefer official GitHub release assets for this personal source policy
            if "github.com/" not in url and "objects.githubusercontent.com" not in url:
                errors.append(
                    f"apps[{i}].versions[{j}].downloadURL: expected GitHub release asset URL"
                )
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", nargs="?", default="docs/source.json", type=Path)
    parser.add_argument("--schema-cache", type=Path, default=Path(".cache/sidestore-schema.json"))
    args = parser.parse_args(argv)

    data = json.loads(args.source.read_text())
    schema = load_schema(args.schema_cache)
    errors = validate_source(data, schema)
    if errors:
        print(f"INVALID: {args.source} ({len(errors)} issue(s))", file=sys.stderr)
        for e in errors:
            print(f"  - {e}", file=sys.stderr)
        return 1
    print(f"OK: {args.source} ({len(data.get('apps', []))} apps)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
