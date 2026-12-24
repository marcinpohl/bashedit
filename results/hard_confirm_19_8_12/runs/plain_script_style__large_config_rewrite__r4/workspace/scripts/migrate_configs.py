import json
from pathlib import Path


def nested_transform(obj):
    if "legacy_port" in obj:
        obj["port"] = obj.pop("legacy_port")
    enabled = obj.get("enabled")
    if enabled == "yes":
        obj["enabled"] = True
    elif enabled == "no":
        obj["enabled"] = False
    obj.pop("deprecated", None)


def transform(data):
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
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            transform(data)
            path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
