#!/usr/bin/env python3
"""Migrate configs/**/*.json in place (idempotent)."""

import json
from pathlib import Path

ENABLED_MAP = {"yes": True, "no": False}


def nested_transform(obj: dict) -> None:
    if "legacy_port" in obj:
        obj["port"] = obj.pop("legacy_port")
    if isinstance(obj.get("enabled"), str) and obj["enabled"] in ENABLED_MAP:
        obj["enabled"] = ENABLED_MAP[obj["enabled"]]
    obj.pop("deprecated", None)


def migrate(data: dict) -> dict:
    nested_transform(data)
    data["schema_version"] = 2

    routing = data.get("routing")
    if isinstance(routing, dict):
        nested_transform(routing)
        fallbacks = routing.get("fallback_endpoints")
        if isinstance(fallbacks, list):
            for entry in fallbacks:
                if isinstance(entry, dict):
                    nested_transform(entry)
    return data


def main() -> None:
    for path in sorted(Path("configs").rglob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            migrate(data)
        path.write_text(
            json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )


if __name__ == "__main__":
    main()
