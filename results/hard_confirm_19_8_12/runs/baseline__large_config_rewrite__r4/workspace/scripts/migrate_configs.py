#!/usr/bin/env python3
"""Migrate configs/**/*.json in place. Idempotent."""

import json
from pathlib import Path


def nested_transform(obj):
    if not isinstance(obj, dict):
        return obj
    if "legacy_port" in obj:
        obj["port"] = obj.pop("legacy_port")
    if obj.get("enabled") == "yes":
        obj["enabled"] = True
    elif obj.get("enabled") == "no":
        obj["enabled"] = False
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
                nested_transform(entry)
    return data


def main():
    root = Path("configs")
    for path in sorted(root.rglob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        migrated = migrate(data)
        path.write_text(
            json.dumps(migrated, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )


if __name__ == "__main__":
    main()
