import json
import os


def main():
    events = {}
    for filename in sorted(os.listdir("records")):
        if not filename.endswith(".json"):
            continue
        path = os.path.join("records", filename)
        if not os.path.isfile(path):
            continue
        with open(path, encoding="utf-8") as handle:
            batch = json.load(handle)
        for event in batch:
            trimmed_id = event["id"].strip()
            normalized_id = trimmed_id.casefold()
            retained = dict(event)
            retained["id"] = trimmed_id
            events[normalized_id] = retained

    total = len(events)
    ok = sum(1 for event in events.values() if event["status"] == "ok")
    error = sum(1 for event in events.values() if event["status"] == "error")
    skipped = sum(1 for event in events.values() if event["status"] == "skipped")
    errors_by_code = {}
    error_duration_ms = 0
    for event in events.values():
        if event["status"] == "error":
            if event["code"] is not None:
                errors_by_code[event["code"]] = errors_by_code.get(event["code"], 0) + 1
            error_duration_ms += event["duration_ms"]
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
