#!/usr/bin/env python3
"""Migrate configs/**/*.json files in place to the current schema."""

import json
from pathlib import Path


def migrate(data):
    if not isinstance(data, dict):
        return data

    if "legacy_port" in data:
        data["port"] = data.pop("legacy_port")

    data["schema_version"] = 2

    if "enabled" in data:
        value = data["enabled"]
        if value == "yes":
            data["enabled"] = True
        elif value == "no":
            data["enabled"] = False

    data.pop("deprecated", None)
    return data


def main():
    root = Path("configs")
    for path in sorted(root.rglob("*.json")):
        text = path.read_text(encoding="utf-8")
        data = json.loads(text)
        migrated = migrate(data)
        path.write_text(json.dumps(migrated, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
