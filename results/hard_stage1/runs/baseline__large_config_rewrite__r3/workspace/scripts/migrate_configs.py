#!/usr/bin/env python3
"""Migrate configs/**/*.json files in place."""

import json
from pathlib import Path


def transform_nested(obj):
    if "legacy_port" in obj:
        obj["port"] = obj.pop("legacy_port")
    enabled = obj.get("enabled")
    if enabled == "yes":
        obj["enabled"] = True
    elif enabled == "no":
        obj["enabled"] = False
    obj.pop("deprecated", None)


def migrate(data):
    transform_nested(data)
    data["schema_version"] = 2

    routing = data.get("routing")
    if isinstance(routing, dict):
        transform_nested(routing)
        fallbacks = routing.get("fallback_endpoints")
        if isinstance(fallbacks, list):
            for entry in fallbacks:
                if isinstance(entry, dict):
                    transform_nested(entry)

    return data


def main():
    root = Path(__file__).resolve().parent.parent
    for path in sorted((root / "configs").rglob("*.json")):
        with path.open(encoding="utf-8") as f:
            data = json.load(f)
        migrated = migrate(data)
        with path.open("w", encoding="utf-8") as f:
            json.dump(migrated, f, indent=2)
            f.write("\n")


if __name__ == "__main__":
    main()
