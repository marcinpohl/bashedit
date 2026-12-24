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
    nested_transform(data)
    data["schema_version"] = 2
    routing = data.get("routing")
    if isinstance(routing, dict):
        nested_transform(routing)
        fallbacks = routing.get("fallback_endpoints")
        if isinstance(fallbacks, list):
            for item in fallbacks:
                if isinstance(item, dict):
                    nested_transform(item)
    return data


def main():
    for path in sorted(Path("configs").rglob("*.json")):
        with path.open(encoding="utf-8") as f:
            data = json.load(f)
        migrate(data)
        with path.open("w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
            f.write("\n")


if __name__ == "__main__":
    main()
