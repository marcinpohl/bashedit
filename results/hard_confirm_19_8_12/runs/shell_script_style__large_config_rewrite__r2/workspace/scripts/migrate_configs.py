#!/usr/bin/env python3
"""Migrate configs/**/*.json files in place to schema version 2."""

import json
from pathlib import Path


def nested_transform(data):
    if "legacy_port" in data:
        data["port"] = data.pop("legacy_port")
    enabled = data.get("enabled")
    if enabled == "yes":
        data["enabled"] = True
    elif enabled == "no":
        data["enabled"] = False
    data.pop("deprecated", None)
    return data


def migrate(data):
    nested_transform(data)
    data["schema_version"] = 2
    routing = data.get("routing")
    if isinstance(routing, dict):
        fallbacks = routing.get("fallback_endpoints")
        nested_transform(routing)
        if isinstance(fallbacks, list):
            for endpoint in fallbacks:
                if isinstance(endpoint, dict):
                    nested_transform(endpoint)
    return data


def main():
    root = Path("configs")
    for path in sorted(root.rglob("*.json")):
        with path.open("r", encoding="utf-8") as fh:
            data = json.load(fh)
        if not isinstance(data, dict):
            continue
        migrate(data)
        with path.open("w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2)
            fh.write("\n")


if __name__ == "__main__":
    main()
