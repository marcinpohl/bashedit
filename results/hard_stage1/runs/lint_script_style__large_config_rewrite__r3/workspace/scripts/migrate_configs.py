"""Migrate JSON configuration files in place."""

import json
from pathlib import Path
from typing import Any


def transform_common(data: dict[str, Any]) -> None:
    """Apply the shared nested transform to a config object."""
    if "legacy_port" in data:
        data["port"] = data.pop("legacy_port")
    if data.get("enabled") == "yes":
        data["enabled"] = True
    elif data.get("enabled") == "no":
        data["enabled"] = False
    data.pop("deprecated", None)


def migrate(data: dict[str, Any]) -> None:
    """Apply all migration rules to a parsed top-level config object."""
    transform_common(data)
    data["schema_version"] = 2

    routing = data.get("routing")
    if isinstance(routing, dict):
        transform_common(routing)
        fallbacks = routing.get("fallback_endpoints")
        if isinstance(fallbacks, list):
            for fallback in fallbacks:
                if isinstance(fallback, dict):
                    transform_common(fallback)


def main() -> None:
    """Migrate every configs/**/*.json file in place."""
    for path in sorted(Path("configs").rglob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            migrate(data)
        path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
