"""Offline support-ticket SLA reporting."""
import argparse
import csv
import json
import sys
from collections import defaultdict
from datetime import datetime, timezone

TARGETS = {"urgent": (15, 120), "high": (60, 480), "normal": (240, 1440)}
ORDER = {"opened": 0, "responded": 1, "resolved": 2}
COLUMNS = {"ticket_id", "priority", "event", "timestamp"}


def stamp(value):
    point = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if point.utcoffset() is None:
        raise ValueError("timestamp must include a UTC offset")
    return point.astimezone(timezone.utc)


def metric(start, completed, cutoff, target):
    elapsed = ((completed or cutoff) - start).total_seconds()
    status = "breached" if elapsed > target * 60 else ("met" if completed else "pending")
    return {"elapsed_minutes": round(elapsed / 60, 2), "target_minutes": target, "status": status}


def report(source, cutoff):
    reader = csv.DictReader(source)
    if not reader.fieldnames or len(reader.fieldnames) != 4 or set(reader.fieldnames) != COLUMNS:
        raise ValueError("CSV must contain ticket_id, priority, event, timestamp")
    tickets = defaultdict(list)
    for row in reader:
        try:
            if None in row or any(v is None for v in row.values()):
                raise ValueError("wrong number of fields")
            key, priority, event, raw = (row[k].strip() for k in
                                         ("ticket_id", "priority", "event", "timestamp"))
            if not key or priority not in TARGETS or event not in ORDER:
                raise ValueError("invalid ticket ID, priority, or event")
            when = stamp(raw)
            if when <= cutoff:
                tickets[key].append((when, ORDER[event], priority, event))
        except ValueError as exc:
            raise ValueError(f"line {reader.line_num}: {exc}") from exc
    result = []
    for key in sorted(tickets):
        entries = sorted(tickets[key])
        lifecycle = [e[3] for e in entries]
        if lifecycle not in (["opened"], ["opened", "responded"], ["opened", "responded", "resolved"]):
            raise ValueError(f"{key}: expected opened, then optional responded and resolved")
        priority = entries[0][2]
        if any(e[2] != priority for e in entries):
            raise ValueError(f"{key}: inconsistent priorities")
        opened = entries[0][0]
        response = entries[1][0] if len(entries) > 1 else None
        resolution = entries[2][0] if len(entries) > 2 else None
        a, b = TARGETS[priority]
        result.append({"ticket_id": key, "priority": priority,
                       "response": metric(opened, response, cutoff, a),
                       "resolution": metric(opened, resolution, cutoff, b)})
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv")
    parser.add_argument("--as-of", required=True, help="ISO-8601 timestamp with UTC offset")
    args = parser.parse_args(argv)
    try:
        with open(args.csv, encoding="utf-8-sig", newline="") as file:
            data = report(file, stamp(args.as_of))
        print(json.dumps(data, indent=2))
    except (ValueError, OSError, csv.Error) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
