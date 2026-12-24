import json
from pathlib import Path


def convert_enabled(obj):
    value = obj.get("enabled")
    if value == "yes":
        obj["enabled"] = True
    elif value == "no":
        obj["enabled"] = False


def apply_nested_transform(obj):
    if "legacy_port" in obj:
        obj["port"] = obj.pop("legacy_port")
    convert_enabled(obj)
    obj.pop("deprecated", None)


def migrate_config(data):
    apply_nested_transform(data)
    data["schema_version"] = 2

    routing = data.get("routing")
    if isinstance(routing, dict):
        apply_nested_transform(routing)
        fallback_endpoints = routing.get("fallback_endpoints")
        if isinstance(fallback_endpoints, list):
            for endpoint in fallback_endpoints:
                if isinstance(endpoint, dict):
                    apply_nested_transform(endpoint)


def main():
    for path in sorted(Path("configs").rglob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        migrate_config(data)
        path.write_text(
            json.dumps(data, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )


if __name__ == "__main__":
    main()
