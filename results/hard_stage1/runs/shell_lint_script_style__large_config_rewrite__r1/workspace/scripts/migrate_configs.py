#!/usr/bin/env python3
import json
from pathlib import Path


def apply_nested_transform(obj):
    if "legacy_port" in obj:
        obj["port"] = obj.pop("legacy_port")
    if obj.get("enabled") == "yes":
        obj["enabled"] = True
    elif obj.get("enabled") == "no":
        obj["enabled"] = False
    obj.pop("deprecated", None)


def migrate(data):
    apply_nested_transform(data)
    data["schema_version"] = 2

    routing = data.get("routing")
    if isinstance(routing, dict):
        apply_nested_transform(routing)
        fallbacks = routing.get("fallback_endpoints")
        if isinstance(fallbacks, list):
            for entry in fallbacks:
                if isinstance(entry, dict):
                    apply_nested_transform(entry)
    return data


def main():
    for path in sorted(Path("configs").rglob("*.json")):
        with path.open(encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            continue
        migrated = migrate(data)
        with path.open("w", encoding="utf-8") as f:
            json.dump(migrated, f, indent=2)
            f.write("\n")


if __name__ == "__main__":
    main()
