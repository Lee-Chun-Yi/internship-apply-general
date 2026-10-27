"""Hard-constraint triage for Greenhouse/Lever/Ashby postings in today's SCAN report.

    uv run --quiet --with <path-to-jobs-mcp> --with pyyaml python -I scripts/triage.py [SCAN-YYYY-MM-DD.md]

Fetches each posting's description, runs prescreen.screen() (rules from career/profile.yaml), picks a resume
version (profile.resumes[].use_for, first match on the title, then on the JD), caps roles per company
(policy.limits.max_per_company, counting tracker rows already sent), and writes to career/reports/:
  TRIAGE-<date>.md     human-readable: AUTO queue, exceptions (with reason), skipped (with reason)
  queue-<date>.json    machine-readable AUTO queue for the apply phase
  linkedin-<date>.json LinkedIn rows (no JD here; the run opens each and follows its Apply link)
"""
import collections
import concurrent.futures as cf
import datetime as dt
import json
import logging
import re
import sys
from pathlib import Path

from jobs_mcp import boards

sys.path.insert(0, str(Path(__file__).resolve().parent))  # python -I does not add the script folder
import prescreen  # noqa: E402
import wsconfig  # noqa: E402

logging.disable(logging.INFO)
profile = wsconfig.profile()
pol = wsconfig.policy()
flt = wsconfig.targets().get("filters") or {}
MAX_PER_CO = int((pol.get("limits") or {}).get("max_per_company", 3))
RELEVANT = re.compile(flt.get("relevant_regex") or ".", re.I)
LOC_EXC = re.compile(flt.get("location_exclude_regex") or r"(?!x)x", re.I)
grad = str((profile.get("education") or [{}])[0].get("graduation", ""))
GRAD_YEAR = grad[:4]
today = dt.date.today().isoformat()
scan = wsconfig.REPORTS / (sys.argv[1] if len(sys.argv) > 1 else f"SCAN-{today}.md")

rows = []
for line in scan.read_text(encoding="utf-8").splitlines():
    m = re.match(r"\| (\d+) \| (\d+) \| (.*?) \| (.*?) \| (.*?) \| (\w+):(\S+) \| (\S*) \|$", line)
    if m:
        rows.append(dict(n=int(m[1]), score=int(m[2]), company=m[3], title=m[4], location=m[5],
                         source=m[6], id=m[7], url=m[8]))

ats_rows = [r for r in rows if r["source"] in ("greenhouse", "lever", "ashby")]
li_rows = [r for r in rows if r["source"] == "linkedin"]

# descriptions: Lever/Ashby come with the board listing; Greenhouse needs one call per job
board_cache = {}


def describe(r):
    try:
        if r["source"] == "greenhouse":
            return boards.greenhouse_job(r["company"], r["id"]).get("description") or ""
        key = f"{r['source']}:{r['company']}"
        if key not in board_cache:
            board_cache[key] = {j["id"]: j for j in boards.fetch_board(key)}
        return (board_cache[key].get(r["id"]) or {}).get("description") or ""
    except Exception as e:  # noqa: BLE001
        return f"__ERROR__ {type(e).__name__}"


for r in ats_rows:  # prefill lever/ashby caches serially (few boards), greenhouse in parallel
    if r["source"] != "greenhouse":
        r["desc"] = describe(r)
with cf.ThreadPoolExecutor(8) as pool:
    gh = [r for r in ats_rows if r["source"] == "greenhouse"]
    for r, d in zip(gh, pool.map(describe, gh)):
        r["desc"] = d

GRAD_REQ = re.compile(r"graduat\w*[^.\n]{0,60}?\b(20\d\d)\b", re.I)


def classify(r):
    d, t = r.get("desc", ""), r["title"]
    if d.startswith("__ERROR__") or not d:
        return "exception", "JD not retrievable"
    if LOC_EXC.search(r.get("location", "")):
        return "skip", "excluded location"
    res = prescreen.screen(re.sub(r"<[^>]+>", " ", d), t, profile)
    if res["decision"] == "BLOCK":
        b = res["blocks"][0]
        return "skip", f"{b['rule']}: {b['phrase'][:90]}"
    years = set(GRAD_REQ.findall(d))
    if GRAD_YEAR and years and GRAD_YEAR not in years:
        return "exception", f"graduation-date wording ({', '.join(sorted(years))}) may exclude {grad}"
    if not RELEVANT.search(t):
        return "exception", "low fit (title outside your role families)"
    return "auto", ""


RESUMES = [(r, re.compile(r.get("use_for") or ".*", re.I)) for r in wsconfig.resumes()]


def version(r):
    if not RESUMES:
        return "none"
    for res, rx in RESUMES:
        if rx.pattern != ".*" and rx.search(r["title"]):
            return str(res["id"])
    head = r.get("desc", "")[:3000]
    for res, rx in RESUMES:
        if rx.pattern != ".*" and rx.search(head):
            return str(res["id"])
    return str(RESUMES[-1][0]["id"])


def co_key(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", name.lower())


# seed the per-company count with everything already sent
per_co = collections.Counter()
for c in wsconfig.tracker_rows():
    if c[8] not in ("DRAFT", "BLOCKED", "WITHDRAWN"):
        per_co[co_key(c[0])] += 1

groups = collections.defaultdict(list)
for r in ats_rows:
    r["status"], r["reason"] = classify(r)
    r["version"] = version(r)
for r in sorted(ats_rows, key=lambda r: -r["score"]):
    if r["status"] == "auto":
        if per_co[co_key(r["company"])] >= MAX_PER_CO:
            r["status"], r["reason"] = "exception", f"over {MAX_PER_CO}-per-company cap (pick manually)"
        else:
            per_co[co_key(r["company"])] += 1
    groups[r["status"]].append(r)


def resume_path(v):
    try:
        return str(wsconfig.resume_file(v))
    except KeyError:
        return ""


queue = [dict(company=r["company"], title=r["title"], location=r["location"], source=r["source"], id=r["id"],
              url=r["url"], version=r["version"], resume=resume_path(r["version"])) for r in groups["auto"]]
wsconfig.REPORTS.mkdir(parents=True, exist_ok=True)
(wsconfig.REPORTS / f"queue-{today}.json").write_text(json.dumps(queue, indent=1, ensure_ascii=False), encoding="utf-8")
li_queue = [dict(company=r["company"], title=r["title"], location=r["location"], id=r["id"], url=r["url"]) for r in li_rows]
(wsconfig.REPORTS / f"linkedin-{today}.json").write_text(json.dumps(li_queue, indent=1, ensure_ascii=False), encoding="utf-8")

L = [f"# Triage {today}", "", f"ATS postings: {len(ats_rows)} → AUTO {len(groups['auto'])}, exceptions {len(groups['exception'])}, "
     f"skipped {len(groups['skip'])}. LinkedIn (open each, follow Apply link): {len(li_rows)}.", ""]
for name, key in [("AUTO queue", "auto"), ("Exceptions (need you)", "exception"), ("Skipped", "skip")]:
    L += [f"## {name}", "", "| # | Company | Title | Location | Resume | Reason | URL |", "|---|---|---|---|---|---|---|"]
    for i, r in enumerate(groups[key], 1):
        L.append(f"| {i} | {r['company']} | {r['title']} | {r['location']} | {r['version']} | {r['reason'].replace('|', '/')} | {r['url']} |")
    L.append("")
L += ["## LinkedIn (no JD here → linkedin-<date>.json)", "", "| # | Company | Title | Location | URL |", "|---|---|---|---|---|"]
for i, r in enumerate(li_rows, 1):
    L.append(f"| {i} | {r['company']} | {r['title']} | {r['location']} | {r['url']} |")
out = wsconfig.REPORTS / f"TRIAGE-{today}.md"
out.write_text("\n".join(L) + "\n", encoding="utf-8")
print(f"wrote {out}: auto {len(groups['auto'])}, exception {len(groups['exception'])}, skip {len(groups['skip'])}, linkedin {len(li_rows)}")
print("skip reasons:", collections.Counter(r["reason"].split(":")[0] for r in groups["skip"]))
print("exception reasons:", collections.Counter(r["reason"] for r in groups["exception"]))
