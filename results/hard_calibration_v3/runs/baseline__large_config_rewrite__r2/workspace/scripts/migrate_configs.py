#!/usr/bin/env python3
"""Migrate JSON config files in configs/ in place."""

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
    if "legacy_port" in data:
        data["port"] = data.pop("legacy_port")
    data["schema_version"] = 2
    if data.get("enabled") == "yes":
        data["enabled"] = True
    elif data.get("enabled") == "no":
        data["enabled"] = False
    data.pop("deprecated", None)

    routing = data.get("routing")
    if isinstance(routing, dict):
        transform_nested(routing)
        fallback = routing.get("fallback_endpoints")
        if isinstance(fallback, list):
            for entry in fallback:
                if isinstance(entry, dict):
                    transform_nested(entry)


def main():
    for path in sorted(Path("configs").rglob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        migrate(data)
        path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
