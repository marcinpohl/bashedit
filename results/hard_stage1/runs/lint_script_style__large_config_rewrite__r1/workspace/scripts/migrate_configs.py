"""Migrate JSON configuration files in place to schema version 2."""

import json
from pathlib import Path
from typing import Any


def transform_nested(obj: dict[str, Any]) -> None:
    """Apply the nested transform to a routing or fallback endpoint object."""
    if "legacy_port" in obj:
        obj["port"] = obj.pop("legacy_port")
    if obj.get("enabled") == "yes":
        obj["enabled"] = True
    elif obj.get("enabled") == "no":
        obj["enabled"] = False
    obj.pop("deprecated", None)


def migrate(data: dict[str, Any]) -> None:
    """Apply the top-level migration rules to a config object."""
    if "legacy_port" in data:
        data["port"] = data.pop("legacy_port")
    data["schema_version"] = 2
    if data.get("enabled") == "yes":
        data["enabled"] = True
    elif data.get("enabled") == "no":
        data["enabled"] = False
    data.pop("deprecated", None)

    routing = data.get("routing")
    if isinstance(routing, dict):
        transform_nested(routing)
        fallback_endpoints = routing.get("fallback_endpoints")
        if isinstance(fallback_endpoints, list):
            for endpoint in fallback_endpoints:
                if isinstance(endpoint, dict):
                    transform_nested(endpoint)


def main() -> None:
    """Migrate every JSON config under configs/** in place."""
    for path in sorted(Path("configs").rglob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            migrate(data)
            path.write_text(
                json.dumps(data, indent=2, sort_keys=True) + "\n",
                encoding="utf-8",
            )


if __name__ == "__main__":
    main()
