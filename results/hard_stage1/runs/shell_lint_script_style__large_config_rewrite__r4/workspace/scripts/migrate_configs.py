#!/usr/bin/env python3
"""Migrate all configs/**/*.json files in place to schema version 2."""

import json
from pathlib import Path


def convert_enabled(value):
    if value == "yes":
        return True
    if value == "no":
        return False
    return value


def nested_transform(obj):
    if "legacy_port" in obj:
        obj["port"] = obj.pop("legacy_port")
    if "enabled" in obj:
        obj["enabled"] = convert_enabled(obj["enabled"])
    obj.pop("deprecated", None)
    return obj


def migrate(data):
    if not isinstance(data, dict):
        return data

    nested_transform(data)
    data["schema_version"] = 2

    routing = data.get("routing")
    if isinstance(routing, dict):
        nested_transform(routing)
        fallback = routing.get("fallback_endpoints")
        if isinstance(fallback, list):
            for entry in fallback:
                if isinstance(entry, dict):
                    nested_transform(entry)
    return data


def main():
    root = Path(__file__).resolve().parent.parent
    for path in sorted(root.glob("configs/**/*.json")):
        if not path.is_file():
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        migrated = migrate(data)
        path.write_text(
            json.dumps(migrated, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )


if __name__ == "__main__":
    main()
