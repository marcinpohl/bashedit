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
    return obj


def migrate_config(data):
    apply_nested_transform(data)
    data["schema_version"] = 2
    routing = data.get("routing")
    if isinstance(routing, dict):
        apply_nested_transform(routing)
        fallback_endpoints = routing.get("fallback_endpoints")
        if isinstance(fallback_endpoints, list):
            for entry in fallback_endpoints:
                if isinstance(entry, dict):
                    apply_nested_transform(entry)
    return data


def main():
    for path in sorted(Path("configs").rglob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            migrate_config(data)
        path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
