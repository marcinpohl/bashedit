import json
from pathlib import Path


def nested_transform(obj):
    if not isinstance(obj, dict):
        return
    if "legacy_port" in obj:
        obj["port"] = obj.pop("legacy_port")
    if obj.get("enabled") == "yes":
        obj["enabled"] = True
    elif obj.get("enabled") == "no":
        obj["enabled"] = False
    obj.pop("deprecated", None)


def transform(data):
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
                nested_transform(entry)
    return data


def main():
    root = Path("configs")
    for path in sorted(root.rglob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        transformed = transform(data)
        path.write_text(
            json.dumps(transformed, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )


if __name__ == "__main__":
    main()
