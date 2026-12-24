#!/usr/bin/env python3
"""Migrate configs/**/*.json in place."""

import json
from pathlib import Path


def migrate(data):
    if "legacy_port" in data:
        data["port"] = data.pop("legacy_port")

    data["schema_version"] = 2

    if "enabled" in data:
        enabled = data["enabled"]
        if enabled == "yes":
            data["enabled"] = True
        elif enabled == "no":
            data["enabled"] = False

    data.pop("deprecated", None)
    return data


def main():
    root = Path("configs")
    for path in sorted(root.rglob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            data = migrate(data)
        path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
