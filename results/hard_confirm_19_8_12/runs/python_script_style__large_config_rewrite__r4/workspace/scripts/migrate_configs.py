#!/usr/bin/env python3
"""Migrate configs/**/*.json in place (idempotently)."""

import json
from pathlib import Path


def nested_transform(obj):
    if not isinstance(obj, dict):
        return obj
    if "legacy_port" in obj:
        obj["port"] = obj.pop("legacy_port")
    if obj.get("enabled") in ("yes", "no"):
        obj["enabled"] = obj["enabled"] == "yes"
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
            for item in fallback:
                nested_transform(item)
    return data


def main():
    for path in sorted(Path("configs").rglob("*.json")):
        original = path.read_text(encoding="utf-8")
        data = migrate(json.loads(original))
        migrated = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
        if migrated != original:
            path.write_text(migrated, encoding="utf-8")


if __name__ == "__main__":
    main()
