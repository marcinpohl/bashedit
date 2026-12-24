#!/usr/bin/env python3
"""Migrate every configs/**/*.json file in place (idempotent)."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIGS = ROOT / "configs"


def transform_common(obj):
    """Apply the shared nested transform to an object."""
    if "legacy_port" in obj:
        obj["port"] = obj.pop("legacy_port")
    if obj.get("enabled") == "yes":
        obj["enabled"] = True
    elif obj.get("enabled") == "no":
        obj["enabled"] = False
    obj.pop("deprecated", None)


def migrate(data):
    transform_common(data)
    data["schema_version"] = 2

    routing = data.get("routing")
    if isinstance(routing, dict):
        transform_common(routing)
        fallbacks = routing.get("fallback_endpoints")
        if isinstance(fallbacks, list):
            for entry in fallbacks:
                if isinstance(entry, dict):
                    transform_common(entry)
    return data


def main():
    for path in sorted(CONFIGS.rglob("*.json")):
        with path.open(encoding="utf-8") as fh:
            data = json.load(fh)
        migrate(data)
        with path.open("w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2, sort_keys=True)
            fh.write("\n")


if __name__ == "__main__":
    main()
