import json
from pathlib import Path


def convert_enabled(obj):
    if obj.get("enabled") == "yes":
        obj["enabled"] = True
    elif obj.get("enabled") == "no":
        obj["enabled"] = False


def nested_transform(obj):
    if "legacy_port" in obj:
        obj["port"] = obj.pop("legacy_port")
    convert_enabled(obj)
    obj.pop("deprecated", None)


def migrate(data):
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


def main():
    for path in sorted(Path("configs").rglob("*.json")):
        with path.open("r", encoding="utf-8") as f:
            data = json.load(f)
        migrate(data)
        with path.open("w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
            f.write("\n")


if __name__ == "__main__":
    main()
