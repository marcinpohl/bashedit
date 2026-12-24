import json
from pathlib import Path


def convert_enabled(obj):
    value = obj.get("enabled")
    if value == "yes":
        obj["enabled"] = True
    elif value == "no":
        obj["enabled"] = False


def transform_nested(obj):
    if "legacy_port" in obj:
        value = obj.pop("legacy_port")
        if "port" not in obj:
            obj["port"] = value
    convert_enabled(obj)
    obj.pop("deprecated", None)


def transform_config(data):
    transform_nested(data)
    data["schema_version"] = 2

    routing = data.get("routing")
    if isinstance(routing, dict):
        transform_nested(routing)
        fallbacks = routing.get("fallback_endpoints")
        if isinstance(fallbacks, list):
            for entry in fallbacks:
                if isinstance(entry, dict):
                    transform_nested(entry)


def main():
    for path in sorted(Path("configs").rglob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            transform_config(data)
        path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
