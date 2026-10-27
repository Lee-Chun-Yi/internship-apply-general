"""List postings from recent runs that were scanned (so seen.txt hides them) but never handled.

scan.py marks every new posting in seen.txt at scan time. If a run stops early, those postings never come back.
This script re-collects them from career/reports/queue-<date>.json and linkedin-<date>.json of the last N days,
minus anything already in career/tracker.md (Source:ID or URL) or career/processed.txt (handled elsewhere).

Usage:
    python -I scripts/carryover.py [--days 14]                → writes reports/carryover-<today>.json, prints counts
    python -I scripts/carryover.py --mark <source:id> <reason> → append one handled id to processed.txt
"""
import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # python -I does not add the script folder
import wsconfig  # noqa: E402

PROCESSED = wsconfig.CAREER / "processed.txt"


def tracker_keys() -> set[str]:
    keys = set()
    for c in wsconfig.tracker_rows():
        keys.add(c[4].lower())
        keys.add(c[5].split("?")[0].rstrip("/").lower())
    return keys


def processed_keys() -> set[str]:
    if not PROCESSED.exists():
        return set()
    return {l.split("\t")[0].strip().lower() for l in PROCESSED.read_text(encoding="utf-8").splitlines() if l.strip()}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=14)
    ap.add_argument("--mark", nargs=2, metavar=("SOURCE_ID", "REASON"))
    a = ap.parse_args()
    today = dt.date.today()
    if a.mark:
        with PROCESSED.open("a", encoding="utf-8") as f:
            f.write(f"{a.mark[0]}\t{today}\t{a.mark[1]}\n")
        print("marked", a.mark[0])
        return
    done = tracker_keys() | processed_keys()
    out, seen = [], set()
    wsconfig.REPORTS.mkdir(parents=True, exist_ok=True)
    for p in sorted(wsconfig.REPORTS.glob("*-20*.json")):
        m = re.match(r"(queue|linkedin)-(\d{4}-\d{2}-\d{2})\.json$", p.name)
        if not m:
            continue
        d = dt.date.fromisoformat(m.group(2))
        if d == today or (today - d).days > a.days:
            continue
        for r in json.loads(p.read_text(encoding="utf-8")):
            key = (f"{r['source']}:{r['id']}" if m.group(1) == "queue" else f"linkedin:{r['id']}").lower()
            url = (r.get("url") or "").split("?")[0].rstrip("/").lower()
            if key in done or url in done or key in seen:
                continue
            seen.add(key)
            out.append(dict(r, list=m.group(1), from_run=m.group(2), key=key))
    target = wsconfig.REPORTS / f"carryover-{today}.json"
    target.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"carryover: {len(out)} unhandled ({sum(r['list'] == 'queue' for r in out)} ATS queue, "
          f"{sum(r['list'] == 'linkedin' for r in out)} LinkedIn) -> {target}")


if __name__ == "__main__":
    main()
