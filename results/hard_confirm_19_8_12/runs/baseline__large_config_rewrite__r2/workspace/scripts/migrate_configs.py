"""Migrate JSON config files under configs/ in place."""

import json
from pathlib import Path


def parse_enabled(value):
    if value == "yes":
        return True
    if value == "no":
        return False
    return value


def nested_transform(obj):
    if "legacy_port" in obj:
        obj["port"] = obj.pop("legacy_port")
    if "enabled" in obj:
        obj["enabled"] = parse_enabled(obj["enabled"])
    obj.pop("deprecated", None)
    return obj


def migrate(data):
    if not isinstance(data, dict):
        return data
    if "legacy_port" in data:
        data["port"] = data.pop("legacy_port")
    if "enabled" in data:
        data["enabled"] = parse_enabled(data["enabled"])
    data.pop("deprecated", None)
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


def main():
    root = Path("configs")
    for path in sorted(root.rglob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        migrated = migrate(data)
        path.write_text(
            json.dumps(migrated, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )


if __name__ == "__main__":
    main()
