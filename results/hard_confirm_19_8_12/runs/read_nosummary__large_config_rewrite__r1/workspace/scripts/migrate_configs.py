#!/usr/bin/env python3
"""Migrate configs/**/*.json files in place to the v2 schema."""

import json
from pathlib import Path


ENABLED_MAP = {"yes": True, "no": False}


def transform_nested(obj):
    """Apply the nested routing/fallback transform to a dict in place."""
    if "legacy_port" in obj:
        obj["port"] = obj.pop("legacy_port")
    if "enabled" in obj and isinstance(obj["enabled"], str):
        if obj["enabled"] in ENABLED_MAP:
            obj["enabled"] = ENABLED_MAP[obj["enabled"]]
    obj.pop("deprecated", None)
    return obj


def migrate(data):
    if not isinstance(data, dict):
        return data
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
    root = Path("configs")
    if not root.is_dir():
        return
    for path in sorted(root.rglob("*.json")):
        text = path.read_text(encoding="utf-8")
        data = json.loads(text)
        migrated = migrate(data)
        path.write_text(
            json.dumps(migrated, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )


if __name__ == "__main__":
    main()
