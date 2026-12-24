#!/usr/bin/env python3
"""Migrate legacy config JSON files in place."""

import json
from pathlib import Path

YES_NO = {"yes": True, "no": False}


def apply_nested_transform(obj):
    """Rename legacy_port, normalize enabled, and drop deprecated."""
    if "legacy_port" in obj:
        obj["port"] = obj.pop("legacy_port")
    if isinstance(obj.get("enabled"), str) and obj["enabled"] in YES_NO:
        obj["enabled"] = YES_NO[obj["enabled"]]
    obj.pop("deprecated", None)


def migrate_config(data):
    if not isinstance(data, dict):
        return data

    data["schema_version"] = 2
    apply_nested_transform(data)

    routing = data.get("routing")
    if isinstance(routing, dict):
        apply_nested_transform(routing)
        fallbacks = routing.get("fallback_endpoints")
        if isinstance(fallbacks, list):
            for endpoint in fallbacks:
                if isinstance(endpoint, dict):
                    apply_nested_transform(endpoint)

    return data


def main():
    root = Path(__file__).resolve().parent.parent
    for path in sorted((root / "configs").rglob("*.json")):
        with path.open("r", encoding="utf-8") as f:
            data = json.load(f)
        migrated = migrate_config(data)
        with path.open("w", encoding="utf-8") as f:
            json.dump(migrated, f, indent=2)
            f.write("\n")


if __name__ == "__main__":
    main()
