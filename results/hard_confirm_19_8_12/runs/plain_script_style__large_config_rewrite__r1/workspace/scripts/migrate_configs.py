import json
from pathlib import Path


def nested_transform(obj):
    if "legacy_port" in obj:
        value = obj.pop("legacy_port")
        if "port" not in obj:
            obj["port"] = value
    if "enabled" in obj:
        val = obj["enabled"]
        if val == "yes":
            obj["enabled"] = True
        elif val == "no":
            obj["enabled"] = False
    obj.pop("deprecated", None)


def migrate(data):
    nested_transform(data)
    data["schema_version"] = 2

    routing = data.get("routing")
    if isinstance(routing, dict):
        nested_transform(routing)
        fallback = routing.get("fallback_endpoints")
        if isinstance(fallback, list):
            for entry in fallback:
                if isinstance(entry, dict):
                    nested_transform(entry)
    return data


def main():
    for path in sorted(Path("configs").rglob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            migrate(data)
            path.write_text(
                json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8"
            )


if __name__ == "__main__":
    main()
