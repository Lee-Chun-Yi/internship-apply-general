"""Deterministic JD pre-screen, driven by career/profile.yaml.

Reads one job description (plain text) and prints JSON:
  {"decision": "BLOCK" | "OK", "blocks": [{"rule", "phrase"}], "sponsorship_clause": "<sentence or ''>",
   "sponsorship": "negative" | "positive" | "silent", "season_unstated": bool, "notes": [...]}

BLOCK only when the JD itself says something that makes THIS user ineligible (rules are switched on by the
profile: work authorization, degree level, GPA, driver's licence, clearance, target season).
Every block quotes the matched sentence so the run can log it (carryover.py --mark <id> "<rule>: <phrase>").
A "reliable transportation" question is not a block; only "driver's licence + own vehicle" is (when the
profile says the user lacks either).

Usage:
  python -I scripts/prescreen.py --jd path/to/jd.txt [--title "Role title"]
  python -I scripts/prescreen.py --self-test        (built-in examples against a sample F-1 master's profile)
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # python -I does not add the script folder
import wsconfig  # noqa: E402

FLAGS = re.I | re.S
SEASONS = ("summer", "spring", "fall", "autumn", "winter")

# (rule, regex, applies(profile) -> bool). Regexes are matched per sentence so the quoted phrase stays short.
def _status(p):
    return str((p.get("work_auth") or {}).get("status", "")).lower()


def _needs_sponsor(p):
    w = p.get("work_auth") or {}
    return bool(w.get("needs_sponsorship_now") or w.get("needs_sponsorship_future"))


def _student_visa(p):
    return _status(p) in ("f-1", "f1", "j-1", "j1")


def _not_citizen(p):
    return _status(p) != "citizen"


def _not_us_person(p):
    return _status(p) not in ("citizen", "permanent_resident")


def _no_clearance(p):
    return not (p.get("other") or {}).get("clearance_eligible")


def _no_license_or_car(p):
    o = p.get("other") or {}
    return not (o.get("drivers_license") and o.get("car"))


def _level(p):
    ed = p.get("education") or [{}]
    return str(ed[0].get("degree_level", "")).lower()


BLOCK_RULES = [
    ("no_sponsorship", r"\b(?:not|unable to|cannot|can ?not|won'?t|will not|do(?:es)? not|no)\b[^.]{0,60}\bsponsor", _needs_sponsor),
    ("no_sponsorship", r"\bsponsorship\b[^.]{0,40}\b(?:not (?:be )?(?:available|provided|offered|considered)|unavailable)", _needs_sponsor),
    ("no_sponsorship", r"\bwithout (?:the need for |requiring )?(?:current or future |now or in the future )?(?:visa |employer |immigration )?sponsorship\b", _needs_sponsor),
    ("no_sponsorship", r"\b(?:must|need to|required to)\b[^.]{0,40}\bnot require\b[^.]{0,40}\bsponsorship", _needs_sponsor),
    ("no_opt_cpt", r"\b(?:not|unable to|cannot|do(?:es)? not)\b[^.]{0,40}\b(?-i:CPT|OPT|F-?1|J-?1)\b", _student_visa),
    ("no_opt_cpt", r"\b(?-i:CPT|OPT|F-?1|J-?1)\b[^.]{0,40}\b(?:not eligible|ineligible|not accepted|not considered)", _student_visa),
    ("unrestricted_work_auth", r"\b(?:permanent|indefinite|unrestricted)\b[^.]{0,30}\b(?:right|authori[sz]ation|eligib\w*) to work\b", _not_us_person),
    ("us_citizen_only", r"\b(?:must|required to) be (?:a )?U\.?S\.? citizen", _not_citizen),
    ("us_citizen_only", r"\bU\.?S\.? citizenship\b[^.]{0,60}\b(?:required|must|only)", _not_citizen),
    ("us_person_itar", r"\b(?:U\.?S\.? persons?|green card|lawful permanent resident)\b[^.]{0,80}\b(?:required|must|only|eligib)", _not_us_person),
    ("us_person_itar", r"\bITAR\b[^.]{0,60}\b(?:required|must|eligib)", _not_us_person),
    ("clearance", r"\b(?:security clearance|secret clearance|clearance is required)\b[^.]{0,60}\b(?:required|must|eligib|obtain)?", _no_clearance),
    ("drivers_license_vehicle", r"\bdriver'?s licen[cs]e\b[^.]{0,80}\b(?:vehicle|car|own transportation)\b", _no_license_or_car),
    ("drivers_license_vehicle", r"\b(?:vehicle|car)\b[^.]{0,60}\bdriver'?s licen[cs]e\b", _no_license_or_car),
    ("bachelors_only", r"\b(?:undergraduate|bachelor'?s) (?:students )?only\b", lambda p: _level(p) != "bachelors"),
    ("bachelors_only", r"\bgraduate students? (?:are )?not (?:eligible|considered)", lambda p: _level(p) in ("masters", "phd")),
    ("phd_only", r"\b(?:currently )?(?:pursuing|enrolled in) (?:a )?(?:Ph\.?D|doctoral)\b[^.]{0,40}\b(?:required|only)\b", lambda p: _level(p) != "phd"),
    ("phd_only", r"\bPh\.?D\.? (?:students? |candidates? )?only\b", lambda p: _level(p) != "phd"),
]
CLOSED_RE = re.compile(r"\b(?:no longer accepting applications|this (?:job|position|posting) (?:has been|is) (?:closed|filled)|job (?:has )?expired)\b", re.I)
SPONSOR_RE = re.compile(r"[^.\n]*\b(?:sponsor\w*|visa|work authori[sz]ation|authori[sz]ed to work|CPT|OPT|F-?1|U\.?S\.? citizen\w*|U\.?S\.? person)\b[^.\n]*[.\n]?", re.I)
POSITIVE_RE = re.compile(
    r"\b(?:will|can|may|able to|does|do|happy to|open to|we)\b(?:(?!\b(?:not|unable|cannot|can't|won't|no)\b)[^.]){0,30}\bsponsor"
    r"|\bsponsorship (?:is )?(?:available|provided|offered)"
    r"|\bwelcom\w*[^.]{0,25}\b(?:CPT|OPT|F-?1|international)"
    r"|\b(?:CPT|OPT)\b[^.]{0,30}\b(?:are |is )?(?:welcome|accepted)\b"
    r"|\b(?:CPT|OPT)\b[^.]{0,30}(?<!not )(?<!not be )\beligible\b", re.I)
USA_RE = re.compile(r"\bU\.\s?S\.(?:\s?A\.)?")   # "U.S." must not end a sentence
SEASON_RE = re.compile(r"\b(?:summer|spring|fall|autumn|winter)\b|\b(?:May|June|July|August|Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Sep(?:tember)?)\b[^.]{0,20}\b20\d\d\b|\b\d{1,2}[-/]\d{1,2}[-/]20\d\d\b|\b(?:10|11|12)[- ]week", re.I)


def target_season(p) -> str:
    s = str((p.get("target") or {}).get("season", "")).lower()
    return next((w for w in SEASONS if w in s), "")


def user_gpa(p):
    ed = p.get("education") or [{}]
    m = re.match(r"\s*([0-4]\.\d{1,2})", str(ed[0].get("gpa") or ""))
    return float(m.group(1)) if m else None


def sentences(text: str):
    text = re.sub(r"[ \t]+", " ", text)
    for s in re.split(r"(?<=[.!?])\s+|\n+", text):
        s = s.strip()
        if s:
            yield s


def screen(jd: str, title: str = "", profile: dict | None = None) -> dict:
    p = wsconfig.profile() if profile is None else profile
    jd = USA_RE.sub("US", jd)
    blocks, notes = [], []
    sents = list(sentences(jd))
    done = set()
    for rule, rx, applies in BLOCK_RULES:
        if rule in done or not applies(p):
            continue
        r = re.compile(rx, FLAGS)
        for s in sents:
            if not r.search(s):
                continue
            if rule in ("no_sponsorship", "no_opt_cpt") and POSITIVE_RE.search(s):
                continue   # a positive sponsorship sentence is never a block
            if rule == "no_sponsorship" and re.search(r"\bnot all\b|\bsome (?:roles|positions)\b|\bmay not\b", s, re.I):
                notes.append("ambiguous sponsorship wording (not a block): " + s[:180])
                continue
            blocks.append({"rule": rule, "phrase": s[:220]})
            done.add(rule)
            break

    gpa = user_gpa(p)
    for s in sents:
        if not re.search(r"\bGPA\b", s) or re.search(r"\bprefer", s, re.I):
            continue   # a preferred GPA is not a gate
        nums = [float(n) for n in re.findall(r"(?<![/\d.])([234]\.\d{1,2})(?!\d)(?!\s*(?:/|-point|point|scale))", s)]
        if nums and re.search(r"\b(?:minimum|min|at least|required|or (?:higher|above|better))\b", s, re.I):
            if gpa is None:
                notes.append("JD has a GPA minimum but profile has no GPA: " + s[:180])
            elif min(nums) > gpa:
                blocks.append({"rule": f"gpa_above_{gpa}", "phrase": s[:220]})
            break

    m = CLOSED_RE.search(jd)
    if m:
        blocks.append({"rule": "posting_closed", "phrase": m.group(0)})
    season = target_season(p)
    if season:
        others = "|".join(w for w in SEASONS if w != season and not (season in ("fall", "autumn") and w in ("fall", "autumn")))
        not_target = re.compile(rf"\b(?:{others}) (?:20\d\d|semester|co-?op|term)\b|\bco-?op\b|\b6[- ]month\b", re.I)
        if not_target.search(title or "") and season not in (title or "").lower():
            blocks.append({"rule": f"not_{season}_title", "phrase": title})
        if not_target.search(jd) and season not in (jd + " " + title).lower():
            notes.append(f"mentions another term and never says {season}: check the season by hand")

    clauses = [c.strip() for c in SPONSOR_RE.findall(jd) if c.strip()]
    neg = [b for b in blocks if b["rule"] in ("no_sponsorship", "no_opt_cpt", "unrestricted_work_auth", "us_citizen_only", "us_person_itar")]
    if neg:
        sponsorship, clause = "negative", neg[0]["phrase"]
    elif any(POSITIVE_RE.search(c) for c in clauses):
        sponsorship, clause = "positive", next(c for c in clauses if POSITIVE_RE.search(c))[:220]
    else:
        sponsorship, clause = "silent", (clauses[0][:220] if clauses else "")
    season_unstated = not SEASON_RE.search(jd + " " + (title or ""))
    if season_unstated:
        notes.append("JD states no season or dates: apply and flag season_unstated")
    return {"decision": "BLOCK" if blocks else "OK", "blocks": blocks, "sponsorship_clause": clause,
            "sponsorship": sponsorship, "season_unstated": season_unstated, "notes": notes}


SAMPLE = {"work_auth": {"status": "F-1", "needs_sponsorship_now": False, "needs_sponsorship_future": True},
          "education": [{"degree_level": "masters", "gpa": "3.2/4.0"}], "other": {"drivers_license": False, "car": False},
          "target": {"season": "Summer 2027"}}
CITIZEN = {"work_auth": {"status": "citizen"}, "education": [{"degree_level": "bachelors", "gpa": "3.8"}],
           "other": {"drivers_license": True, "car": True, "clearance_eligible": True}, "target": {"season": "Summer 2027"}}
SELF_TESTS = [
    (SAMPLE, "We are unable to sponsor visas for this position. Summer 2027 internship.", "BLOCK", "negative"),
    (SAMPLE, "Applicants must be U.S. citizens due to ITAR requirements. Summer 2027.", "BLOCK", "negative"),
    (SAMPLE, "Students on F-1 visas (CPT/OPT) are not eligible for this role. Summer 2027.", "BLOCK", "negative"),
    (SAMPLE, "Candidates must have permanent and unrestricted right to work in the US. Summer 2027.", "BLOCK", "negative"),
    (SAMPLE, "A minimum GPA of 3.5 is required. Summer 2027 internship.", "BLOCK", "silent"),
    (SAMPLE, "Must have a valid driver's license and access to a vehicle. Summer 2027.", "BLOCK", "silent"),
    (SAMPLE, "Do you have reliable transportation? Summer 2027 internship, May to August.", "OK", "silent"),
    (SAMPLE, "We sponsor visas and welcome CPT students. Summer 2027 internship.", "OK", "positive"),
    (SAMPLE, "Build robots with us. Work on perception and controls.", "OK", "silent"),
    (SAMPLE, "Minimum GPA 3.0. Summer 2027.", "OK", "silent"),
    (CITIZEN, "We are unable to sponsor visas. Must be a U.S. citizen. Summer 2027.", "OK", "silent"),
    (CITIZEN, "A minimum GPA of 3.5 is required. Must have a driver's license and a car. Summer 2027.", "OK", "silent"),
]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--jd")
    ap.add_argument("--title", default="")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        bad = 0
        for prof, text, want, spons in SELF_TESTS:
            r = screen(text, profile=prof)
            ok = r["decision"] == want and r["sponsorship"] == spons
            bad += not ok
            print(("PASS" if ok else "FAIL"), want, spons, "|", r["decision"], r["sponsorship"], [b["rule"] for b in r["blocks"]], "|", text[:60])
        return 1 if bad else 0
    if not a.jd:
        ap.error("--jd is required")
    jd = Path(a.jd).read_text(encoding="utf-8", errors="replace")
    print(json.dumps(screen(jd, a.title), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
