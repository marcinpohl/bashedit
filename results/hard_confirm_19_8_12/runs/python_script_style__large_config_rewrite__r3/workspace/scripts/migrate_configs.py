"""Migrate JSON config files under configs/ in place."""

import json
from pathlib import Path

ENABLED_MAP = {"yes": True, "no": False}


def _migrate_nested(obj):
    if "legacy_port" in obj:
        obj["port"] = obj.pop("legacy_port")
    if obj.get("enabled") in ENABLED_MAP:
        obj["enabled"] = ENABLED_MAP[obj["enabled"]]
    obj.pop("deprecated", None)


def migrate_config(data):
    if not isinstance(data, dict):
        return data
    _migrate_nested(data)
    data["schema_version"] = 2
    routing = data.get("routing")
    if isinstance(routing, dict):
        _migrate_nested(routing)
        fallbacks = routing.get("fallback_endpoints")
        if isinstance(fallbacks, list):
            for entry in fallbacks:
                if isinstance(entry, dict):
                    _migrate_nested(entry)
    return data


def main():
    for path in sorted(Path("configs").rglob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        migrated = migrate_config(data)
        path.write_text(
            json.dumps(migrated, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )


if __name__ == "__main__":
    main()
