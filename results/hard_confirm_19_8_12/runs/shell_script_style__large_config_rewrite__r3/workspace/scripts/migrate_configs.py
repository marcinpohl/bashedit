#!/usr/bin/env python3
"""Migrate config JSON files in place."""

import json
from pathlib import Path


def transform_common(obj):
    if not isinstance(obj, dict):
        return obj
    if "legacy_port" in obj:
        obj["port"] = obj.pop("legacy_port")
    enabled = obj.get("enabled")
    if enabled == "yes":
        obj["enabled"] = True
    elif enabled == "no":
        obj["enabled"] = False
    obj.pop("deprecated", None)
    return obj


def migrate_config(data):
    if not isinstance(data, dict):
        return data
    transform_common(data)
    data["schema_version"] = 2
    routing = data.get("routing")
    if isinstance(routing, dict):
        transform_common(routing)
        fallbacks = routing.get("fallback_endpoints")
        if isinstance(fallbacks, list):
            for entry in fallbacks:
                transform_common(entry)
    return data


def main():
    root = Path("configs")
    if not root.is_dir():
        return
    for path in sorted(root.rglob("*.json")):
        if not path.is_file():
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        migrated = migrate_config(data)
        path.write_text(
            json.dumps(migrated, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )


if __name__ == "__main__":
    main()
