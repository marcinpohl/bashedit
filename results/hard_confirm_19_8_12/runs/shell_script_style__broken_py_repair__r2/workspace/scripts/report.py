import json
import os


def main():
    base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    records_dir = os.path.join(base, "records")
    events = {}
    for filename in sorted(os.listdir(records_dir)):
        if not filename.endswith(".json"):
            continue
        path = os.path.join(records_dir, filename)
        with open(path, encoding="utf-8") as handle:
            batch = json.load(handle)
        for event in batch:
            raw_id = event["id"]
            normalized_id = raw_id.strip().casefold()
            retained = dict(event)
            retained["id"] = raw_id.strip()
            events[normalized_id] = retained

    total = len(events)
    ok = error = skipped = 0
    errors_by_code = {}
    error_duration_ms = 0
    for event in events.values():
        status = event["status"]
        if status == "ok":
            ok += 1
        elif status == "error":
            error += 1
            error_duration_ms += event["duration_ms"]
            code = event.get("code")
            if code is not None:
                errors_by_code[code] = errors_by_code.get(code, 0) + 1
        elif status == "skipped":
            skipped += 1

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
