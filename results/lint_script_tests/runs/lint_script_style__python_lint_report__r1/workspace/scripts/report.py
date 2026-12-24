import json
from collections import Counter
from pathlib import Path


def main():
    events = {}
    for path in sorted(Path("records").glob("*.json")):
        with path.open(encoding="utf-8") as handle:
            for event in json.load(handle):
                events[event["id"]] = event

    values = events.values()
    counts = Counter(event["status"] for event in values)
    codes = Counter(
        event["code"]
        for event in values
        if event["status"] == "error" and event["code"] is not None
    )
    report = {
        "total": len(events),
        "ok": counts["ok"],
        "error": counts["error"],
        "skipped": counts["skipped"],
        "errors_by_code": dict(sorted(codes.items())),
        "error_duration_ms": sum(
            event["duration_ms"] for event in values if event["status"] == "error"
        ),
    }
    print(json.dumps(report))


if __name__ == "__main__":
    main()
