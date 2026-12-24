#!/usr/bin/env python3
"""Migrate all configs/**/*.json files in place (idempotently)."""

import json
from pathlib import Path


def transform_nested(obj):
    if not isinstance(obj, dict):
        return
    if "legacy_port" in obj:
        obj["port"] = obj.pop("legacy_port")
    if obj.get("enabled") == "yes":
        obj["enabled"] = True
    elif obj.get("enabled") == "no":
        obj["enabled"] = False
    obj.pop("deprecated", None)


def transform_config(data):
    if not isinstance(data, dict):
        return data
    transform_nested(data)
    data["schema_version"] = 2

    routing = data.get("routing")
    if isinstance(routing, dict):
        transform_nested(routing)
        fallback = routing.get("fallback_endpoints")
        if isinstance(fallback, list):
            for entry in fallback:
                transform_nested(entry)
    return data


def main():
    root = Path("configs")
    if not root.is_dir():
        return
    for path in sorted(root.rglob("*.json")):
        if not path.is_file():
            continue
        with path.open("r", encoding="utf-8") as f:
            data = json.load(f)
        data = transform_config(data)
        with path.open("w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
            f.write("\n")


if __name__ == "__main__":
    main()
