#!/usr/bin/env python3
"""Migrate configs/**/*.json in place to schema version 2.

Idempotent: already-migrated or absent fields are left alone.
"""

import json
from pathlib import Path

SCHEMA_VERSION = 2


def _as_bool(value):
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        lowered = value.strip().lower()
        if lowered in ("yes", "true"):
            return True
        if lowered in ("no", "false"):
            return False
    return value


def _transform_nested(obj):
    """Rename legacy_port, normalize enabled, drop deprecated.

    Does not touch schema_version.
    """
    if "legacy_port" in obj:
        legacy = obj.pop("legacy_port")
        # If already migrated (port already present), keep existing port.
        obj.setdefault("port", legacy)
    if "enabled" in obj:
        obj["enabled"] = _as_bool(obj["enabled"])
    obj.pop("deprecated", None)
    return obj


def migrate(data):
    if not isinstance(data, dict):
        return data
    _transform_nested(data)
    routing = data.get("routing")
    if isinstance(routing, dict):
        _transform_nested(routing)
        fallbacks = routing.get("fallback_endpoints")
        if isinstance(fallbacks, list):
            for entry in fallbacks:
                if isinstance(entry, dict):
                    _transform_nested(entry)
    data["schema_version"] = SCHEMA_VERSION
    return data


def main():
    root = Path(__file__).resolve().parent.parent
    config_dir = root / "configs"
    if not config_dir.is_dir():
        return
    for path in sorted(config_dir.rglob("*.json")):
        if not path.is_file():
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        migrated = migrate(data)
        path.write_text(
            json.dumps(migrated, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )


if __name__ == "__main__":
    main()
