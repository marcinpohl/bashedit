#!/usr/bin/env python3
"""Migrate configs/**/*.json files in place."""

import json
from pathlib import Path


def convert_enabled(value):
    if value == "yes":
        return True
    if value == "no":
        return False
    return value


def apply_nested_transform(obj):
    if not isinstance(obj, dict):
        return
    if "legacy_port" in obj:
        obj["port"] = obj.pop("legacy_port")
    if "enabled" in obj:
        obj["enabled"] = convert_enabled(obj["enabled"])
    obj.pop("deprecated", None)


def migrate_config(data):
    if not isinstance(data, dict):
        return data

    apply_nested_transform(data)
    data["schema_version"] = 2

    routing = data.get("routing")
    if isinstance(routing, dict):
        apply_nested_transform(routing)
        fallback = routing.get("fallback_endpoints")
        if isinstance(fallback, list):
            for endpoint in fallback:
                apply_nested_transform(endpoint)

    return data


def main():
    for path in sorted(Path("configs").rglob("*.json")):
        with path.open("r", encoding="utf-8") as fh:
            data = json.load(fh)
        migrated = migrate_config(data)
        with path.open("w", encoding="utf-8") as fh:
            json.dump(migrated, fh, indent=2, sort_keys=True)
            fh.write("\n")


if __name__ == "__main__":
    main()
