import json
from collections import Counter
from pathlib import Path


def build_report(records_dir):
    events = {}
    for path in sorted(records_dir.glob("*.json")):
        for event in json.loads(path.read_text()):
            events[event["id"]] = event

    status_counts = Counter(event["status"] for event in events.values())
    errors_by_code = Counter(
        event["code"]
        for event in events.values()
        if event["status"] == "error" and event["code"] is not None
    )

    return {
        "total": len(events),
        "ok": status_counts["ok"],
        "error": status_counts["error"],
        "skipped": status_counts["skipped"],
        "errors_by_code": dict(sorted(errors_by_code.items())),
        "error_duration_ms": sum(
            event["duration_ms"]
            for event in events.values()
            if event["status"] == "error"
        ),
    }


def main():
    print(json.dumps(build_report(Path("records"))))


if __name__ == "__main__":
    main()
