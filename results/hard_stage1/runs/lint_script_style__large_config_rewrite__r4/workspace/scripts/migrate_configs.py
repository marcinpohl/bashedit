"""Migrate JSON configuration files under configs/ in place."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def _transform_nested(obj: dict[str, Any]) -> None:
    if "legacy_port" in obj:
        obj["port"] = obj.pop("legacy_port")

    enabled = obj.get("enabled")
    if enabled == "yes":
        obj["enabled"] = True
    elif enabled == "no":
        obj["enabled"] = False

    obj.pop("deprecated", None)


def migrate(data: dict[str, Any]) -> None:
    _transform_nested(data)
    data["schema_version"] = 2

    routing = data.get("routing")
    if isinstance(routing, dict):
        _transform_nested(routing)

        fallback = routing.get("fallback_endpoints")
        if isinstance(fallback, list):
            for endpoint in fallback:
                if isinstance(endpoint, dict):
                    _transform_nested(endpoint)


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    for path in sorted((root / "configs").rglob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            continue
        migrate(data)
        path.write_text(
            json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )


if __name__ == "__main__":
    main()
