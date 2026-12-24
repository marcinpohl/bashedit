#!/usr/bin/env python3
"""Migrate config JSON files in place to the v2 schema (idempotent)."""

import json
from pathlib import Path

ENABLED_MAP = {"yes": True, "no": False}


def transform(obj):
    """Apply the nested transform to a single object."""
    if "legacy_port" in obj:
        if "port" not in obj:
            obj["port"] = obj.pop("legacy_port")
        else:
            # Preserve an already-migrated port, drop the legacy key.
            obj.pop("legacy_port")
    if isinstance(obj.get("enabled"), str) and obj["enabled"] in ENABLED_MAP:
        obj["enabled"] = ENABLED_MAP[obj["enabled"]]
    obj.pop("deprecated", None)


def migrate(data):
    transform(data)

    routing = data.get("routing")
    if isinstance(routing, dict):
        transform(routing)
        fallbacks = routing.get("fallback_endpoints")
        if isinstance(fallbacks, list):
            for entry in fallbacks:
                if isinstance(entry, dict):
                    transform(entry)

    data["schema_version"] = 2
    return data


def main():
    root = Path("configs")
    for path in sorted(root.rglob("*.json")):
        original = path.read_text(encoding="utf-8")
        data = json.loads(original)
        migrated = migrate(data)
        path.write_text(json.dumps(migrated, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
