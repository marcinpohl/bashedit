#!/usr/bin/env python3
"""Migrate configs/**/*.json files in place (idempotently)."""

import json
from pathlib import Path


def _convert_enabled(obj):
    value = obj.get("enabled")
    if value == "yes":
        obj["enabled"] = True
    elif value == "no":
        obj["enabled"] = False


def nested_transform(obj):
    if "legacy_port" in obj:
        obj["port"] = obj.pop("legacy_port")
    _convert_enabled(obj)
    obj.pop("deprecated", None)
    return obj


def migrate_config(data):
    nested_transform(data)
    data["schema_version"] = 2
    routing = data.get("routing")
    if isinstance(routing, dict):
        nested_transform(routing)
        fallbacks = routing.get("fallback_endpoints")
        if isinstance(fallbacks, list):
            for entry in fallbacks:
                if isinstance(entry, dict):
                    nested_transform(entry)
    return data


def main():
    root = Path(__file__).resolve().parent.parent
    for path in sorted((root / "configs").rglob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            migrate_config(data)
        path.write_text(
            json.dumps(data, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )


if __name__ == "__main__":
    main()
