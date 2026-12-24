#!/usr/bin/env python3
"""Migrate every configs/**/*.json file in place (idempotent)."""

import json
from pathlib import Path

CONFIGS_DIR = Path(__file__).resolve().parent.parent / "configs"


def _apply_nested_transform(obj):
    """Apply the nested object transform (port rename, enabled bool, drop deprecated)."""
    if not isinstance(obj, dict):
        return
    if "legacy_port" in obj:
        value = obj.pop("legacy_port")
        if "port" not in obj:
            obj["port"] = value
    enabled = obj.get("enabled")
    if enabled == "yes":
        obj["enabled"] = True
    elif enabled == "no":
        obj["enabled"] = False
    obj.pop("deprecated", None)


def migrate_config(data):
    """Apply the config migration rules to a single parsed config dict."""
    if not isinstance(data, dict):
        return data

    # Top-level transform.
    if "legacy_port" in data:
        value = data.pop("legacy_port")
        if "port" not in data:
            data["port"] = value
    enabled = data.get("enabled")
    if enabled == "yes":
        data["enabled"] = True
    elif enabled == "no":
        data["enabled"] = False
    data.pop("deprecated", None)
    data["schema_version"] = 2

    # Nested routing object.
    routing = data.get("routing")
    if isinstance(routing, dict):
        _apply_nested_transform(routing)
        fallback_endpoints = routing.get("fallback_endpoints")
        if isinstance(fallback_endpoints, list):
            for entry in fallback_endpoints:
                _apply_nested_transform(entry)

    return data


def migrate_file(path):
    text = path.read_text(encoding="utf-8")
    data = json.loads(text)
    migrated = migrate_config(data)
    path.write_text(json.dumps(migrated, indent=2) + "\n", encoding="utf-8")


def main():
    for path in sorted(CONFIGS_DIR.rglob("*.json")):
        migrate_file(path)


if __name__ == "__main__":
    main()
