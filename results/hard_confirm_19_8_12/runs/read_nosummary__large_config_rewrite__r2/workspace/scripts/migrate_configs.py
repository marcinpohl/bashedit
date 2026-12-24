#!/usr/bin/env python3
import json
from pathlib import Path


def nested_transform(obj):
    if not isinstance(obj, dict):
        return
    if "legacy_port" in obj:
        obj["port"] = obj.pop("legacy_port")
    enabled = obj.get("enabled")
    if enabled == "yes":
        obj["enabled"] = True
    elif enabled == "no":
        obj["enabled"] = False
    obj.pop("deprecated", None)


def migrate(data):
    if not isinstance(data, dict):
        return data
    nested_transform(data)
    data["schema_version"] = 2
    routing = data.get("routing")
    if isinstance(routing, dict):
        nested_transform(routing)
        fallback = routing.get("fallback_endpoints")
        if isinstance(fallback, list):
            for endpoint in fallback:
                nested_transform(endpoint)
    return data


def main():
    for path in sorted(Path("configs").rglob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        migrated = migrate(data)
        path.write_text(
            json.dumps(migrated, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )


if __name__ == "__main__":
    main()
