"""Post-submit answer linter. Read-only.

Scans applications/*/answers.md (Markdown tables: | Question | Answer |) and checks standing answers against
career/profile.yaml: EEO choices (gender, race, hispanic, veteran, disability; "decline" means any decline
wording), sponsorship now / in the future (work_auth), and that a GPA answer never claims more than the profile.
It also flags fields answered differently between applications to the SAME company.

Usage:
  python -I scripts/lint_answers.py [--since 2027-01-01] [--out report.md]
Exit code 0 always; the report lists findings (none = clean).
"""
import argparse
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # python -I does not add the script folder
import wsconfig  # noqa: E402

ROW = re.compile(r"^\|\s*(?P<q>[^|]+?)\s*\|\s*(?P<a>[^|]+?)\s*\|", re.M)
FIELDS = {
    "gender": re.compile(r"\bgender\b|\bsex\b", re.I),
    "race": re.compile(r"\brace\b|\bethnic", re.I),
    "hispanic": re.compile(r"hispanic|latino", re.I),
    "disability": re.compile(r"disabilit", re.I),
    "veteran": re.compile(r"veteran", re.I),
    "sponsor": re.compile(r"sponsor", re.I),
    "gpa": re.compile(r"\bGPA\b", re.I),
}
DECLINE = re.compile(r"decline|prefer not|not wish|don't wish|do not want|undeclared|not to (?:say|answer|disclose)", re.I)


def norm(a: str) -> str:
    return re.sub(r"\s+", " ", a.strip().strip("*")).lower()


def yes(a: str) -> bool:
    return bool(re.match(r"\s*\**yes", a, re.I))


def check(field: str, q: str, a: str, prof: dict):
    eeo = prof.get("eeo") or {}
    w = prof.get("work_auth") or {}
    a_l = a.lower()
    if field in ("gender", "race", "hispanic", "disability", "veteran"):
        want = str(eeo.get(field, "")).strip()
        if not want:
            return None
        if want.lower() == "decline":
            return None if DECLINE.search(a) else f"{field}: profile says decline"
        if DECLINE.search(a):
            return f"{field}: answered decline, profile says '{want}'"
        if field == "gender" and want.lower() == "male" and "female" in a_l:
            return "gender: profile says Male"
        if field in ("hispanic", "disability") and want.lower().startswith("no") and not re.search(r"\bno\b|not|do not have", a_l):
            return f"{field}: profile says '{want}'"
        if field in ("race", "gender") and not set(re.findall(r"[a-z]{4,}", want.lower())) & set(re.findall(r"[a-z]{4,}", a_l)):
            return f"{field}: profile says '{want}'"
        if field == "veteran" and "not" in want.lower() and not re.search(r"not|^\s*no\b", a_l):
            return f"veteran: profile says '{want}'"
    elif field == "sponsor":
        if re.search(r"without", q, re.I):
            return None
        future = bool(re.search(r"future|at any point|now or", q, re.I))
        need = bool(w.get("needs_sponsorship_future") or w.get("needs_sponsorship_now")) if future else bool(w.get("needs_sponsorship_now"))
        if yes(a) != need and not re.search(r"in the future|future: yes", a_l):
            return f"sponsorship ({'future' if future else 'now'}) should be {'Yes' if need else 'No'} per profile"
    elif field == "gpa":
        ed = (prof.get("education") or [{}])[0]
        m = re.match(r"\s*([0-4]\.\d{1,2})", str(ed.get("gpa") or ""))
        if not m:
            return None
        mine = float(m.group(1))
        nums = [float(x) for x in re.findall(r"(?<![\d.])([0-4]\.\d{1,2})(?!\d)", a) if float(x) not in (4.0,)]
        lo = min(nums) if nums else None
        if lo is not None and lo > mine and "or under" not in a_l and "below" not in a_l:
            return f"GPA answer ({a.strip()[:30]}) above profile GPA {mine}"
    return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--since", default="")
    ap.add_argument("--out")
    a = ap.parse_args()
    prof = wsconfig.profile()
    findings, by_company = [], defaultdict(lambda: defaultdict(set))
    folders = sorted(p for p in wsconfig.APPS.iterdir() if p.is_dir() and p.name >= a.since) if wsconfig.APPS.is_dir() else []
    for d in folders:
        md = d / "answers.md"
        if not md.is_file():
            continue
        company = d.name.split("_")[1].lower() if "_" in d.name else d.name
        for m in ROW.finditer(md.read_text(encoding="utf-8", errors="replace")):
            q, ans = m.group("q"), m.group("a")
            if set(q) <= set("-: ") or q.lower() in ("question", "field"):
                continue
            for field, rx in FIELDS.items():
                if rx.search(q):
                    msg = check(field, q, ans, prof)
                    if msg:
                        findings.append((d.name, q, ans, msg))
                    by_company[company][field].add(norm(ans)[:60])
                    break

    lines = [f"# Answer lint ({len(folders)} archive folders{', since ' + a.since if a.since else ''})", ""]
    lines.append(f"## Rule mismatches ({len(findings)})")
    lines += [f"- {f} | {q[:60]} | **{ans[:60]}** → {msg}" for f, q, ans, msg in findings] or ["- none"]
    lines += ["", "## Same-company differences"]
    diffs = [(c, f, v) for c, fs in by_company.items() for f, v in fs.items() if len(v) > 1 and f != "sponsor"]
    lines += [f"- {c} / {f}: " + " ≠ ".join(sorted(v)) for c, f, v in diffs] or ["- none"]
    text = "\n".join(lines) + "\n"
    if a.out:
        Path(a.out).write_text(text, encoding="utf-8")
    sys.stdout.buffer.write(text.encode("utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
