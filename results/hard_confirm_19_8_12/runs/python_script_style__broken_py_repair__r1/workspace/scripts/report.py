import os
import json


def main():
    events = {}
    records_dir = "records"
    for filename in sorted(os.listdir(records_dir)):
        if not filename.endswith(".json"):
            continue
        with open(os.path.join(records_dir, filename), encoding="utf-8") as handle:
            batch = json.load(handle)
        for event in batch:
            trimmed = event["id"].strip()
            events[trimmed.casefold()] = {
                **event,
                "id": trimmed,
            }

    total = len(events)
    ok = sum(1 for event in events.values() if event["status"] == "ok")
    error = sum(1 for event in events.values() if event["status"] == "error")
    skipped = sum(1 for event in events.values() if event["status"] == "skipped")

    errors_by_code = {}
    error_duration_ms = 0
    for event in events.values():
        if event["status"] != "error":
            continue
        error_duration_ms += event["duration_ms"]
        code = event["code"]
        if code is not None:
            errors_by_code[code] = errors_by_code.get(code, 0) + 1

    report = {
        "total": total,
        "ok": ok,
        "error": error,
        "skipped": skipped,
        "errors_by_code": errors_by_code,
        "error_duration_ms": error_duration_ms,
    }
    print(json.dumps(report))


if __name__ == "__main__":
    main()
