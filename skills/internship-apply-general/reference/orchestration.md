# Orchestration (mode `run`)

One MAIN agent runs phases; inside a phase, work is split across subagents (Agent tool,
general-purpose) that run in parallel. If the Agent tool is unavailable, do the same phases yourself
sequentially. Unfinished postings carry over to the next run (scripts/carryover.py); nothing is
retried blindly.

## Clock (scheduled runs; shift by the start delay, never past the hard stop)
Default for a 5.5-hour window starting at `policy.schedule.time`:
P0 0:00–0:10 · P1 0:10–0:30 · P2 0:30–1:00 · P3+P4 1:00–4:00 (no new submission after 3:45) ·
P4b 4:00–4:30 · RECONCILE 4:30–4:40 · MERGE 4:40–4:55 · P5 4:55–5:15 · REPORT 5:15–5:30.
Hard stop = `policy.schedule.hard_stop`: stop stragglers (TaskStop), then RECONCILE on what exists.
On-demand runs use the same order without the clock unless the user gives a time budget.

## Checkpoints
Create `run/<date>/state.json` at the start of P0 and mark each phase running / done / timed_out
(format in checkpoint-resume.md). Blocked applications are PARKED, never silently dropped.

## Mechanics
- Launch a phase's subagents in one message (run_in_background) plus a watchdog
  (`sleep <seconds to phase end>` in the background). Load TaskStop at the start.
- While waiting, read only packet `status` fields and file mtimes under `run/<date>/`, not transcripts.
- Every subagent gets: current time and its return-by time (phase end − 3 min), exact inputs, its one
  output file, the reference files and sections to follow (full paths under this skill folder),
  `Skill("chrome-mcp")` or the browser rules in rules.md, and the parking rule. Subagents never ask
  the user and never receive passwords.
- Shared files written ONLY by the main agent: `career/tracker.md`, `career/processed.txt`,
  `career/reports/applied-<date>.md`, `reports/PENDING-*`, `reports/SITTING-*`, `question_bank.md`
  (only with user approval). Subagents write: their packets `run/<date>/packets/<id>.json`, their own
  archive folders via `scripts/save_applied.py`, their own report file under `run/<date>/`.
- At most 5 subagents at once, ~15 per run; at most 2 browser agents typing into forms at once.
- Browser freeze list: at P0 write `run/<date>/frozen_tabs.json` (pageIds open before the run);
  subagents never touch those tabs and record their own pageId right after `new_page`.

## Packet (one JSON per posting)
`{source, company, title, location, url, apply_url, canonical_key, portal
(greenhouse|lever|ashby|smartrecruiters|linkedin_easy|handshake_direct|guest_portal|login_portal|captcha_portal),
jd_path, prescreen, sponsorship_clause, resume_id, fit_score, quota_ok,
decision (APPLY|SKIP|PENDING|MANUAL), reason, answers_needed:[{question, options, proposed, source}],
status (NEW|READY|CLAIMED|SUBMITTED|HANDOFF_S1|FAILED|PENDING|MANUAL|SKIPPED|NOT_REACHED|UNKNOWN),
claimed_by, page_id, archive_folder, submitted_at, notes,
blocked_on, resume_step, resume_hint, parked_at, parked_by}`.

## Phases
- **P0** (main): mail reply watch if allowed (Step 0); read older PENDING files — rows the user
  answered become APPLY packets; run carryover.py; write frozen_tabs.json; warn in the report if
  `work_auth.internship_auth` is `unknown`.
- **P1 Discovery**: D1 runs scan.py + triage.py (Step 1); D2 LinkedIn / Handshake search if enabled
  (Steps 2–3, no applying); D3 extras if enabled (Step 3c on-campus, Step 8d home-country), report-only.
- **P2 Evaluate**: batches of ~10 postings per subagent (ATS via API, LinkedIn one agent only,
  Handshake one agent). For each: save JD to `run/<date>/jd/<id>.txt`; run
  `python -I scripts/prescreen.py --jd <file> --title "<title>"` (reads profile.yaml); BLOCK → SKIP
  with the quoted phrase; then fit score 1–5 (< 2.5 → SKIP); map every visible question to approved
  answers; classify the portal: guest ATS → P4; other guest portals → P4b (mode `auto` only);
  login / account / CAPTCHA portals → MANUAL (SITTING list).
- **Dedupe + quota** (main, end of P2): canonical_key = lower(company) + normalized title (drop
  "intern", season, punctuation, ids) + city; collapse duplicates (a LinkedIn id and its ATS id are
  one posting — keep the ATS route); drop keys already in tracker.md or `applications/`; per-company
  slots = `limits.max_per_company` minus existing tracker rows; give slots to the best fit.
- **P3+P4 Prepare + submit** (streaming): pick the resume (`profile.resumes[].use_for`, first match),
  set READY. Submitters CLAIM a READY packet before opening the form (re-read; only if still READY).
  - S1 = Greenhouse, Lever, Ashby, SmartRecruiters (also when reached from LinkedIn/Handshake).
    Only S1 reads Greenhouse security codes (one shared mailbox).
  - S2 = LinkedIn Easy Apply + Handshake direct (if enabled). If S2 lands on a Greenhouse form it sets
    HANDOFF_S1 and moves on.
  - What happens at the Submit button depends on `policy.mode`: `manual` → never opens forms (P3
    only prepares answers); `review` → fill and PARK as `review`; `auto-safe` / `auto` → submit when
    every field has an approved answer, else PARK.
- **P4b Guest portals** (mode `auto`, after S1/S2 stop): ≤ 3 workers, one portal family each; never
  sign in; stop at any login/account screen and PARK.
- **RECONCILE** (main): for packets CLAIMED / FAILED / NOT_REACHED / missing after a stop, check the
  archive folder, the tab's success page, and confirmation mail (if allowed). Confirmed → SUBMITTED;
  clearly not → NOT_REACHED (carries over); cannot tell → UNKNOWN (listed, never retried).
- **MERGE** (main): tracker rows (Step 6), applied log, `scripts/lint_answers.py` → PENDING,
  PENDING + SITTING files, `carryover.py --mark` for every SKIP / MANUAL / PENDING posting.
- **P5 Wrap-up**: QA file (Step 7); optional referral drafts (Step 8b, drafts only); mail archive if
  allowed (Step 8); report (report.md); local git snapshot of the workspace if it is a git repo
  (never push).
