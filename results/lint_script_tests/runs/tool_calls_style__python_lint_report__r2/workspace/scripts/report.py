import json
from collections import Counter
from pathlib import Path


def build_report():
    events = {}
    for path in sorted(Path("records").glob("*.json")):
        for event in json.loads(path.read_text()):
            events[event["id"]] = event

    counts = Counter(event["status"] for event in events.values())
    codes = Counter(
        event["code"]
        for event in events.values()
        if event["status"] == "error" and event["code"] is not None
    )
    return {
        "total": len(events),
        "ok": counts["ok"],
        "error": counts["error"],
        "skipped": counts["skipped"],
        "errors_by_code": dict(sorted(codes.items())),
        "error_duration_ms": sum(
            event["duration_ms"]
            for event in events.values()
            if event["status"] == "error"
        ),
    }


def main():
    print(json.dumps(build_report()))


if __name__ == "__main__":
    main()
