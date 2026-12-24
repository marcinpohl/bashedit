#!/usr/bin/env python3
"""Migrate configs/**/*.json files in place (idempotent)."""

import json
from pathlib import Path


def transform_nested(obj):
    if "legacy_port" in obj:
        obj["port"] = obj.pop("legacy_port")
    if obj.get("enabled") == "yes":
        obj["enabled"] = True
    elif obj.get("enabled") == "no":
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
    for path in sorted(Path("configs").rglob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            data = migrate(data)
            path.write_text(
                json.dumps(data, indent=2, sort_keys=True) + "\n",
                encoding="utf-8",
            )


if __name__ == "__main__":
    main()
