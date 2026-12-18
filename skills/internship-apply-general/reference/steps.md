# Steps (rules each phase follows)

Paths are relative to the workspace. `<JOBS_MCP>` = `policy.yaml → tools.jobs_mcp_path`.

## 0. Reply watch (if `mail.reply_watch`)
- Outlook desktop (Windows): `powershell -NoProfile -ExecutionPolicy Bypass -File scripts/mail/outlook_com/recent_mail.ps1 -Hours 96`
  (read-only JSON). Gmail / Outlook connector: search the last 96 h for job replies (subjects and
  senders of companies in tracker.md, "application", "interview", "assessment", "next steps").
- Match replies to tracker rows: rejection → REJECTED ("rejection email <date>"); interview / OA /
  scheduling → SCREEN or OA and list the deadline in the report; document requests or account
  verification → PENDING. Ignore unrelated mail entirely. Never reply.

## 1. Scan + triage (ATS boards)
```
uv run --quiet --with <JOBS_MCP> --with pyyaml python -I scripts/scan.py
uv run --quiet --with <JOBS_MCP> --with pyyaml python -I scripts/triage.py
python -I scripts/carryover.py
```
- scan.py writes `career/reports/SCAN-<date>.md` (new postings only) and updates seen.txt.
- triage.py applies the hard constraints from profile.yaml, picks a resume version, applies the
  per-company cap, and writes `queue-<date>.json`, `linkedin-<date>.json`, `TRIAGE-<date>.md`.
- carryover.py recovers postings from the last 14 days that were never handled.
- Every posting handled without a tracker row (skipped, low fit, over cap, manual portal, CAPTCHA)
  → `python -I scripts/carryover.py --mark <source:id> "<reason>"`.
- Fit score 1–5 against facts.md (role family, required skills the user truly has, degree / season /
  location / work-auth fit). Work in score order; skip < 2.5.

## 2. LinkedIn (if `channels.linkedin_easy_apply`)
- Search `https://www.linkedin.com/jobs/search/?keywords=<kw>&location=<loc>&f_AL=true&f_JT=I&f_TPR=r2592000`
  for the keywords in targets.yaml. Read each JD for hard constraints before applying.
- At most `limits.linkedin_easy_apply_per_run`; a few seconds between applications; stop LinkedIn
  work at the first challenge / restriction page. Untick "follow company". Snapshots of the modal
  are large (phone-country list): save to a file and grep.
- Non-Easy-Apply postings (`linkedin-<date>.json`): open the JD, follow Apply (LinkedIn wraps it in
  `/safety/go/?url=` — use the decoded target). Greenhouse / Lever / Ashby → apply as in Step 1;
  login portals → SITTING list.

## 3. Handshake (if `channels.handshake`)
- Search with the Internship filter; read `/stu/jobs/<id>.json`. If
  `accepts_opt_cpt_candidates` is false and the user is on F-1: never apply on Handshake; read the
  JD — if it is silent on sponsorship, apply on the company's own posting instead; if the JD
  excludes sponsorship / F-1, skip.
- Direct apply → S2. "Apply externally" → follow the URL and route by portal.

## 3c. On-campus jobs (if `extras.on_campus.enabled`; report only)
Read the sources file (built in setup: the school's job board, Handshake on-campus filter,
department / lab pages). Keep postings the user can do (research / lab assistant, TA / grader,
technical roles); skip work-study-only roles for international students, citizenship-only roles and
remote-only roles. Dedupe against `career/on_campus_tracker.md`; list new ones in the report.

## 4. Browser rules
See rules.md (chrome-devtools MCP only, own tabs with markers, check the tab's URL in `list_pages`
before every action, fresh snapshots, never touch other tabs). Portal-specific tips: portal-tips.md.
Bot checks and the automatic fallback when a site blocks us: bot-checks.md.
Before any Submit run `form.checkValidity()` over the inputs; some forms mark an "If other, please
specify" box required even when Other is not chosen (fill "N/A").

## 4b. Cover letters
Only when a form REQUIRES one and `policy.cover_letter` is `only_if_required`: ≤ 250 words, specific
to the JD, every claim from facts.md; save as a 1-page PDF in the archive folder; paste the text
into answers.md.

## 5. Archive every submission immediately
Right after the success page, write every field and essay verbatim to a temp UTF-8 markdown file and run
```
python scripts/save_applied.py --date <YYYY-MM-DD> --company "<Company>" --role "<Role>" --resume <resume id|none> --answers <tmp.md> [--resume-pdf <exact pdf>]
```
It creates `applications/<date>_<company>_<role>/answers.md` plus a copy of the exact PDF sent.
Use the LOCAL date.

## 6. Tracker
Append one row to `career/tracker.md` (Company | Role | Req | Location | Source:ID | URL | Resume |
Applied | Status | Next step | Folder). Status APPLIED, Next step "follow up <date+14d> if no reply".
Re-read the file before each edit.

## 7. QA file
`reports/QA-<date>.md` in the report language: submitted list; all questions and answers merged
with which applications used them; full text of any essay; ⚠ anything uncertain; skipped with
reasons. Propose new answers for question_bank.md in the PENDING file (never add them silently).

## 8. Mail archive (if `mail.archive_confirmations`)
Outlook desktop: `scripts/mail/outlook_com/archive_apply_mail.ps1 -Hours 96 -DryRun`, check that the
list holds only confirmation / code / "application received" emails, then run without -DryRun.
Gmail / connector: apply the same subject patterns and move to the archive label/folder.

## 8b. Referral drafts (if `extras.referral_drafts`)
Drafts only for companies applied to this run — never connect, message or send.

## 8d. Home-country track (if `extras.home_country_track.enabled`; once a week; report only)
Check the target companies' careers pages and the country's main job boards for the season;
append new postings to `career/home_country_tracker.md`; list them in the report.
