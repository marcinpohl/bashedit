#!/usr/bin/env python3
"""Migrate configs/**/*.json files in place."""

import json
from pathlib import Path


def migrate_nested(obj):
    if not isinstance(obj, dict):
        return
    if "legacy_port" in obj:
        obj["port"] = obj.pop("legacy_port")
    enabled = obj.get("enabled")
    if enabled == "yes":
        obj["enabled"] = True
    elif enabled == "no":
        obj["enabled"] = False
    obj.pop("deprecated", None)


def migrate_config(data):
    if not isinstance(data, dict):
        return data

    if "legacy_port" in data:
        data["port"] = data.pop("legacy_port")
    data["schema_version"] = 2
    enabled = data.get("enabled")
    if enabled == "yes":
        data["enabled"] = True
    elif enabled == "no":
        data["enabled"] = False
    data.pop("deprecated", None)

    routing = data.get("routing")
    if isinstance(routing, dict):
        migrate_nested(routing)
        fallbacks = routing.get("fallback_endpoints")
        if isinstance(fallbacks, list):
            for endpoint in fallbacks:
                migrate_nested(endpoint)

    return data


def main():
    root = Path(__file__).resolve().parent.parent
    for path in sorted((root / "configs").rglob("*.json")):
        with path.open("r", encoding="utf-8") as f:
            data = json.load(f)
        migrate_config(data)
        with path.open("w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
            f.write("\n")


if __name__ == "__main__":
    main()
