#!/usr/bin/env python3
"""Migrate configs/**/*.json files in place to schema version 2."""

import json
from pathlib import Path


def migrate_nested(obj: dict) -> None:
    if "legacy_port" in obj:
        obj["port"] = obj.pop("legacy_port")
    enabled = obj.get("enabled")
    if enabled == "yes":
        obj["enabled"] = True
    elif enabled == "no":
        obj["enabled"] = False
    obj.pop("deprecated", None)


def migrate_config(data: dict) -> dict:
    migrate_nested(data)
    data["schema_version"] = 2

    routing = data.get("routing")
    if isinstance(routing, dict):
        migrate_nested(routing)
        fallbacks = routing.get("fallback_endpoints")
        if isinstance(fallbacks, list):
            for entry in fallbacks:
                if isinstance(entry, dict):
                    migrate_nested(entry)
    return data


def main() -> None:
    root = Path(".")
    for path in sorted(root.glob("configs/**/*.json")):
        with path.open(encoding="utf-8") as fh:
            data = json.load(fh)
        if not isinstance(data, dict):
            continue
        migrate_config(data)
        with path.open("w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2, sort_keys=True)
            fh.write("\n")


if __name__ == "__main__":
    main()
