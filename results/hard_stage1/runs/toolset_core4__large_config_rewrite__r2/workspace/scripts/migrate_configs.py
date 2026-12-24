#!/usr/bin/env python3
"""Migrate configs/**/*.json in place to schema version 2."""

import json
from pathlib import Path


def transform_nested(obj, include_schema=False):
    if include_schema:
        obj["schema_version"] = 2
    if "legacy_port" in obj:
        obj["port"] = obj.pop("legacy_port")
    if isinstance(obj.get("enabled"), str):
        if obj["enabled"] == "yes":
            obj["enabled"] = True
        elif obj["enabled"] == "no":
            obj["enabled"] = False
    obj.pop("deprecated", None)
    return obj


def transform_config(data):
    transform_nested(data, include_schema=True)

    routing = data.get("routing")
    if isinstance(routing, dict):
        transform_nested(routing)
        fallbacks = routing.get("fallback_endpoints")
        if isinstance(fallbacks, list):
            for entry in fallbacks:
                if isinstance(entry, dict):
                    transform_nested(entry)
    return data


def main():
    repo_root = Path(__file__).resolve().parent.parent
    for path in sorted((repo_root / "configs").rglob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            transform_config(data)
        path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
