#!/usr/bin/env python3
"""Migrate JSON configuration files in place (idempotently)."""

import json
from pathlib import Path


def nested_transform(obj):
    if not isinstance(obj, dict):
        return
    if "legacy_port" in obj:
        obj["port"] = obj.pop("legacy_port")
    if obj.get("enabled") == "yes":
        obj["enabled"] = True
    elif obj.get("enabled") == "no":
        obj["enabled"] = False
    obj.pop("deprecated", None)


def migrate(data):
    if not isinstance(data, dict):
        return data
    nested_transform(data)
    data["schema_version"] = 2

    routing = data.get("routing")
    if isinstance(routing, dict):
        nested_transform(routing)
        fallbacks = routing.get("fallback_endpoints")
        if isinstance(fallbacks, list):
            for endpoint in fallbacks:
                nested_transform(endpoint)
    return data


def main():
    for path in sorted(Path("configs").rglob("*.json")):
        with path.open("r", encoding="utf-8") as f:
            data = json.load(f)
        data = migrate(data)
        with path.open("w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
            f.write("\n")


if __name__ == "__main__":
    main()
