#!/usr/bin/env python3
"""Migrate configs/**/*.json in place (idempotent)."""

import json
from pathlib import Path


def transform_nested(obj):
    if "legacy_port" in obj:
        obj["port"] = obj.pop("legacy_port")
    if isinstance(obj.get("enabled"), str):
        if obj["enabled"] == "yes":
            obj["enabled"] = True
        elif obj["enabled"] == "no":
            obj["enabled"] = False
    obj.pop("deprecated", None)


def migrate(data):
    transform_nested(data)
    data["schema_version"] = 2
    routing = data.get("routing")
    if isinstance(routing, dict):
        transform_nested(routing)
        fallback = routing.get("fallback_endpoints")
        if isinstance(fallback, list):
            for endpoint in fallback:
                if isinstance(endpoint, dict):
                    transform_nested(endpoint)


def main():
    for path in sorted(Path("configs").rglob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            continue
        migrate(data)
        path.write_text(
            json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )


if __name__ == "__main__":
    main()
