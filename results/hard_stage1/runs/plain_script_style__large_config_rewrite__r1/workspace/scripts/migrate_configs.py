#!/usr/bin/env python3
"""Idempotently migrate configs/**/*.json files in place."""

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


def migrate(data):
    transform_nested(data)
    data["schema_version"] = 2
    routing = data.get("routing")
    if isinstance(routing, dict):
        transform_nested(routing)
        fallback = routing.get("fallback_endpoints")
        if isinstance(fallback, list):
            for endpoint in fallback:
                transform_nested(endpoint)
    return data


def main():
    for path in sorted(Path("configs").rglob("*.json")):
        with path.open("r", encoding="utf-8") as fh:
            data = json.load(fh)
        migrate(data)
        with path.open("w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2, sort_keys=True)
            fh.write("\n")


if __name__ == "__main__":
    main()
