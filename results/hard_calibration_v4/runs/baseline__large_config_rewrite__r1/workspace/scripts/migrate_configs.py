#!/usr/bin/env python3
import json
from pathlib import Path


def nested_transform(obj):
    if "legacy_port" in obj:
        obj["port"] = obj.pop("legacy_port")
    if isinstance(obj.get("enabled"), str):
        if obj["enabled"] == "yes":
            obj["enabled"] = True
        elif obj["enabled"] == "no":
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
        fallbacks = routing.get("fallback_endpoints")
        if isinstance(fallbacks, list):
            for entry in fallbacks:
                if isinstance(entry, dict):
                    nested_transform(entry)
    return data


def main():
    root = Path(__file__).resolve().parent.parent
    for path in sorted((root / "configs").rglob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        migrate(data)
        path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
