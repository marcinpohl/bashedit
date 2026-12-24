#!/usr/bin/env python3
"""Migrate JSON configuration files under configs/ in place."""

import json
from pathlib import Path

CONFIG_ROOT = Path("configs")


def apply_field_transform(obj):
    """Rename legacy_port, normalize enabled, and drop deprecated."""
    if "legacy_port" in obj:
        obj["port"] = obj.pop("legacy_port")
    enabled = obj.get("enabled")
    if enabled == "yes":
        obj["enabled"] = True
    elif enabled == "no":
        obj["enabled"] = False
    obj.pop("deprecated", None)


def migrate_config(data):
    if not isinstance(data, dict):
        return data

    apply_field_transform(data)
    data["schema_version"] = 2

    routing = data.get("routing")
    if isinstance(routing, dict):
        apply_field_transform(routing)
        fallbacks = routing.get("fallback_endpoints")
        if isinstance(fallbacks, list):
            for entry in fallbacks:
                if isinstance(entry, dict):
                    apply_field_transform(entry)
    return data


def main():
    config_root = CONFIG_ROOT
    if not config_root.is_dir():
        return

    for path in sorted(config_root.rglob("*.json")):
        with path.open("r", encoding="utf-8") as fh:
            data = json.load(fh)
        migrated = migrate_config(data)
        with path.open("w", encoding="utf-8") as fh:
            json.dump(migrated, fh, indent=2)
            fh.write("\n")


if __name__ == "__main__":
    main()
