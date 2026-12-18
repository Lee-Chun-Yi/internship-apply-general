# Checkpoints, parking and resume 

Goal: a run never waits for the user, but nothing is lost. When an application is blocked, the run
PARKS it and moves on; when the user replies (minutes or days later), `/internship-apply-general resume`
continues that application from the exact step where it stopped. A run that was cut off
(HARD STOP, crash, computer asleep) also continues from the last finished phase.

## 1. Run state file: `run/<date>/state.json`
Written ONLY by the main agent. Create it at the start of P0; update it at the start and end of
every phase (re-read, change, write back; never rewrite other runs' files).

```json
{
  "run_date": "2027-01-15",
  "mode": "run",                       // run | resume | sitting
  "started_at": "2027-01-15T05:00:12",
  "phases": {
    "P0":  {"status": "done", "started": "...", "ended": "..."},
    "P1":  {"status": "done", ...},
    "P2":  {"status": "running", ...},  // pending | running | done | timed_out | skipped
    "P3P4": {"status": "pending"}, "P4b": {"status": "pending"}, "RECONCILE": {"status": "pending"},
    "MERGE": {"status": "pending"}, "P5": {"status": "pending"}, "REPORT": {"status": "pending"}
  },
  "parked": ["linkedin_1234567890", "handshake_9876543"],   // packet ids waiting for the user
  "notes": "free text: what was stopped, why"
}
```

## 2. Packet fields for parking (added to the packet schema in orchestration.md)
- `blocked_on`: one of `question` (a field with no approved answer), `captcha`, `login`
  (existing account), `new_account`, `email_code`, `email_link`, `user_decision`
  (e.g. eligibility doubt), `review` (form complete, waiting for the user's OK), `bot_block`
  (site blocked us and the fallback ladder in `reference/bot-checks.md` §3 ran out).
- `resume_step`: the next thing to do when unblocked, in plain words and tied to the portal flow,
  e.g. `"Workday step 3/6 Application Questions: answer Q 'current immigration status', then Save
  and Continue, then steps 4–6, Review, Submit, archive"`.
- `resume_hint`: `{page_id, url, portal, account_email, filled: {field: value…}, remaining:
  [field…], answers_needed: [{question, options, proposed}], tailored_pdf, archive_ready: bool}` —
  enough to rebuild the form from scratch if the tab is gone.
- `parked_at`, `parked_by` (subagent name), and the packet `status` becomes `PENDING` (question /
  decision / review) or `MANUAL` (captcha / login / account / email / bot_block).

## 3. How to PARK (any agent, any phase)
1. Fill every field you can answer from the sources; do not submit.
2. Leave the tab open on the blocking screen if fewer than `policy.park_tab_limit` (default 10) parked tabs are already open in
   this run (count `state.parked` entries with a live page_id); otherwise close it and rely on
   resume_hint.
3. Write the packet fields above; the main agent adds the id to `state.parked`, the PENDING /
   SITTING files and the report (each parked item gets a number the user can reply with).
4. Continue with the next posting.

## 4. `/internship-apply-general resume` (attended; the user is talking to you)
Arguments: `resume` (all open parked items, newest run first), `resume <date>`, `resume <company
or packet id or report number>`, plus any answers the user typed ("2: F-1", "code 123456").
1. Read `state.json` of the given run (default: the newest run that has parked items, then older
   ones still open). Also read the PENDING/SITTING files of those runs for the user's answers.
2. For each target packet: re-read it; if `status` is SUBMITTED or an archive folder already exists
   for its canonical_key, mark it done and skip (never submit twice).
3. Find its tab: `list_pages`, match `resume_hint.page_id` AND url; confirm the URL in `list_pages`
   before typing. If the tab is gone or the session expired, open `resume_hint.url` in a new tab
   (with a marker), sign in if needed (attended mode: password only if the user gives it in this
   chat; never store it), and re-fill from `resume_hint.filled`.
4. Apply the user's answer to the blocking field (a new answer the user gives is ALSO proposed for
   question_bank.md in the PENDING file; the main agent of the next run adds it if confirmed), then
   follow `resume_step` to the end: remaining steps → read Review → Submit → success page.
5. After success: archive (steps.md Step 5), tracker row (Step 6), set packet SUBMITTED, remove the
   id from `state.parked`, tick the item in PENDING/SITTING, close the tab.
6. If blocked again (new question, CAPTCHA): park again with the new resume_step and tell the user
   exactly what is needed.

## 5. Resuming a cut-off run: `/internship-apply-general resume-run [<date>]`
Read `state.json`; skip phases with status `done`; for a phase that is `running` / `timed_out`,
run RECONCILE logic first (orchestration.md) and then redo only the packets that are not
SUBMITTED / SKIPPED / PARKED. Then continue with the next pending phase. Respect the clock only if
the user asks for it; otherwise run to the end and write the report.

## 6. Attended differences
In `resume` and `sitting` modes the user is present: you may ask the user, sign in with a password
the user gives in chat (never written to files or given to subagents), and enter email codes the
user gives. CAPTCHAs are still the user's to solve. All other rules stay the same.
