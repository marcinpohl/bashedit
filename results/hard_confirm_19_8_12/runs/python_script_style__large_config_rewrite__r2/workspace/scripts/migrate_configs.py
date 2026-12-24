#!/usr/bin/env python3
"""Migrate configs/**/*.json files in place."""

import json
from pathlib import Path


def transform_common(obj):
    if not isinstance(obj, dict):
        return
    if "legacy_port" in obj:
        obj["port"] = obj.pop("legacy_port")
    if "enabled" in obj and isinstance(obj["enabled"], str):
        if obj["enabled"] == "yes":
            obj["enabled"] = True
        elif obj["enabled"] == "no":
            obj["enabled"] = False
    obj.pop("deprecated", None)


def migrate(data):
    if not isinstance(data, dict):
        return data
    transform_common(data)
    data["schema_version"] = 2
    routing = data.get("routing")
    if isinstance(routing, dict):
        transform_common(routing)
        fallbacks = routing.get("fallback_endpoints")
        if isinstance(fallbacks, list):
            for endpoint in fallbacks:
                transform_common(endpoint)
    return data


def main():
    root = Path.cwd()
    for path in sorted((root / "configs").rglob("*.json")):
        with path.open("r", encoding="utf-8") as fh:
            data = json.load(fh)
        migrated = migrate(data)
        with path.open("w", encoding="utf-8") as fh:
            json.dump(migrated, fh, indent=2, sort_keys=True)
            fh.write("\n")


if __name__ == "__main__":
    main()
