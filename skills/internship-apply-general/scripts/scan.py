"""Scan job boards listed in career/targets.yaml (jobs-mcp, no MCP server needed).

    uv run --quiet --with <path-to-jobs-mcp> --with pyyaml python -I scripts/scan.py [--no-seen]

Writes career/reports/SCAN-YYYY-MM-DD.md (new postings only, best-first) and appends their source:id to
career/seen.txt. The report starts with a health block (per-source counts and errors) so silent failures show.
jobs-mcp comes from https://github.com/comedianhhh/job-agent-skills (MIT).
"""
import collections
import concurrent.futures as cf
import datetime as dt
import logging
import re
import sys
import time
from pathlib import Path

import yaml
from jobs_mcp import boards

sys.path.insert(0, str(Path(__file__).resolve().parent))  # python -I does not add the script folder
import wsconfig  # noqa: E402

logging.disable(logging.INFO)
cfg = wsconfig.targets()
flt = cfg["filters"]
INC = re.compile(flt.get("include_regex") or ".", re.I)
EXC = re.compile(flt.get("exclude_regex") or r"(?!x)x", re.I)
NON_US = re.compile(flt.get("location_exclude_regex") or r"(?!x)x", re.I)
RANK_TERMS = [t.lower() for t in flt.get("rank_query", "").split()]
seen_path = wsconfig.CAREER / "seen.txt"
seen_path.touch()
seen = {l.strip() for l in seen_path.read_text(encoding="utf-8").splitlines() if l.strip() and not l.startswith("#")}

health = collections.OrderedDict()
found = []


def fetch(spec):
    try:
        js = boards.fetch_board(spec)  # titles/locations only: fast (no full descriptions)
        return spec, js, None
    except Exception as e:  # noqa: BLE001 - report, keep scanning
        return spec, [], f"{type(e).__name__}: {str(e)[:80]}"


with cf.ThreadPoolExecutor(8) as pool:
    for spec, js, err in pool.map(fetch, cfg.get("boards", [])):
        health[spec] = (len(js), err)
        found.extend(js)

for i, q in enumerate(cfg.get("linkedin", [])):
    if i:
        time.sleep(12)  # LinkedIn guest search rate-limits after ~6 rapid queries
    label = f"linkedin:{q['keywords']}"
    try:
        args = (q["keywords"], q.get("location", ""), int(flt.get("linkedin_hours", 168)), int(q.get("limit", 50)))
        js = boards.linkedin_guest_jobs(*args)
        if not js:  # likely throttled: back off once and retry
            time.sleep(60)
            js = boards.linkedin_guest_jobs(*args)
        health[label] = (len(js), None if js else "0 results (possible rate limit)")
        found.extend(js)
    except Exception as e:  # noqa: BLE001
        health[label] = (0, f"{type(e).__name__}: {str(e)[:80]}")


def score(j):
    title = j["title"].lower()
    return sum(1 for t in RANK_TERMS if t in title)


new, dropped = [], collections.Counter()
keys_this_run = set()
for j in found:
    key = f"{j['source']}:{j['id']}"
    if key in seen or key in keys_this_run:
        dropped["already seen"] += 1
        continue
    keys_this_run.add(key)
    if not INC.search(j["title"]):
        dropped["not intern"] += 1
        continue
    if EXC.search(j["title"]):
        dropped["excluded title"] += 1
        continue
    if NON_US.search(j.get("location") or ""):
        dropped["excluded location"] += 1
        continue
    new.append(j)

new.sort(key=lambda j: (-score(j), j["company"] or j["board"], j["title"]))
today = dt.date.today().isoformat()
wsconfig.REPORTS.mkdir(parents=True, exist_ok=True)
out = wsconfig.REPORTS / f"SCAN-{today}.md"
lines = [f"# Scan {today}", "", "## Health", "| Source | Postings | Error |", "|---|---|---|"]
for src, (n, err) in health.items():
    flag = " ⚠" if (n == 0 or err) else ""
    lines.append(f"| {src}{flag} | {n} | {err or ''} |")
lines += ["", f"Scanned {len(found)}; new eligible {len(new)}; dropped {dict(dropped)}", "",
          "## New postings (best-first by title keyword match)", "",
          "| # | Score | Company | Title | Location | Source:ID | URL |", "|---|---|---|---|---|---|---|"]
for i, j in enumerate(new, 1):
    comp = (j["company"] or j["board"]).replace("|", "/")
    lines.append(f"| {i} | {score(j)} | {comp} | {j['title'].replace('|', '/')} | {(j.get('location') or '').replace('|', '/')} "
                 f"| {j['source']}:{j['id']} | {j.get('url', '')} |")
out.write_text("\n".join(lines) + "\n", encoding="utf-8")

if "--no-seen" not in sys.argv:
    with seen_path.open("a", encoding="utf-8") as f:
        for key in sorted(keys_this_run):
            f.write(key + "\n")

warn = [s for s, (n, e) in health.items() if n == 0 or e]
print(f"wrote {out} | scanned {len(found)} | new {len(new)} | sources with warnings: {len(warn)}")
