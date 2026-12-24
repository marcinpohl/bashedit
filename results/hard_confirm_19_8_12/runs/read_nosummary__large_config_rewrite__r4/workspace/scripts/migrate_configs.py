"""Migrate configs/**/*.json files in place to schema version 2."""

import json
from pathlib import Path


def _convert_enabled(value):
    if value == "yes":
        return True
    if value == "no":
        return False
    return value


def _transform_nested(obj):
    """Apply the nested transform shared by routing and fallback endpoints."""
    if not isinstance(obj, dict):
        return obj
    if "legacy_port" in obj:
        obj["port"] = obj.pop("legacy_port")
    if "enabled" in obj:
        obj["enabled"] = _convert_enabled(obj["enabled"])
    obj.pop("deprecated", None)
    return obj


def migrate_config(data):
    if not isinstance(data, dict):
        return data
    data = _transform_nested(data)
    data["schema_version"] = 2
    routing = data.get("routing")
    if isinstance(routing, dict):
        _transform_nested(routing)
        fallbacks = routing.get("fallback_endpoints")
        if isinstance(fallbacks, list):
            for entry in fallbacks:
                _transform_nested(entry)
    return data


def migrate_file(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    migrated = migrate_config(data)
    path.write_text(json.dumps(migrated, indent=2) + "\n", encoding="utf-8")


def main():
    root = Path("configs")
    for path in sorted(root.rglob("*.json")):
        migrate_file(path)


if __name__ == "__main__":
    main()
