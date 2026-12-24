import json
from pathlib import Path
from typing import Any


def migrate_nested(obj: dict[str, Any]) -> None:
    if "legacy_port" in obj:
        obj["port"] = obj.pop("legacy_port")
    if obj.get("enabled") == "yes":
        obj["enabled"] = True
    elif obj.get("enabled") == "no":
        obj["enabled"] = False
    obj.pop("deprecated", None)


def migrate_config(data: dict[str, Any]) -> None:
    migrate_nested(data)
    data["schema_version"] = 2

    routing = data.get("routing")
    if isinstance(routing, dict):
        migrate_nested(routing)
        fallbacks = routing.get("fallback_endpoints")
        if isinstance(fallbacks, list):
            for entry in fallbacks:
                if isinstance(entry, dict):
                    migrate_nested(entry)


def main() -> None:
    for path in sorted(Path("configs").rglob("*.json")):
        with path.open(encoding="utf-8") as fh:
            data = json.load(fh)
        if isinstance(data, dict):
            migrate_config(data)
        with path.open("w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2)
            fh.write("\n")


if __name__ == "__main__":
    main()
