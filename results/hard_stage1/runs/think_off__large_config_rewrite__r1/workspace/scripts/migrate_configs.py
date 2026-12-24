#!/usr/bin/env python3
"""Migrate every configs/**/*.json file in place (idempotent)."""

from __future__ import annotations

import json
from pathlib import Path

CONFIG_GLOB = "configs/**/*.json"
ENABLED_MAP = {"yes": True, "no": False}


def _rename_port(obj: dict) -> None:
    if "legacy_port" in obj:
        obj["port"] = obj.pop("legacy_port")


def _normalize_enabled(obj: dict) -> None:
    enabled = obj.get("enabled")
    if isinstance(enabled, str) and enabled in ENABLED_MAP:
        obj["enabled"] = ENABLED_MAP[enabled]


def _apply_nested_transform(obj: dict) -> None:
    _rename_port(obj)
    _normalize_enabled(obj)
    obj.pop("deprecated", None)


def migrate_config(data: dict) -> dict:
    _apply_nested_transform(data)
    data["schema_version"] = 2

    routing = data.get("routing")
    if isinstance(routing, dict):
        _apply_nested_transform(routing)
        fallbacks = routing.get("fallback_endpoints")
        if isinstance(fallbacks, list):
            for entry in fallbacks:
                if isinstance(entry, dict):
                    _apply_nested_transform(entry)
    return data


def migrate_file(path: Path) -> bool:
    original = path.read_text(encoding="utf-8")
    data = json.loads(original)
    if not isinstance(data, dict):
        return False
    migrate_config(data)
    for key in ("legacy_port", "deprecated"):
        data.pop(key, None)
    migrated = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    if migrated != original:
        path.write_text(migrated, encoding="utf-8")
        return True
    return False


def main() -> None:
    files = sorted(Path(".").glob(CONFIG_GLOB))
    changed = 0
    for path in files:
        if path.is_file() and migrate_file(path):
            changed += 1
    print(f"Migrated {changed} of {len(files)} config files.")


if __name__ == "__main__":
    main()
