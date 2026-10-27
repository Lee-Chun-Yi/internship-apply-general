# Report and user files (end of every `run`)

Write in `profile.report_language`. Everything the user must do goes into ONE report; files are
references.

## a) `reports/PENDING-<date>.md` — decision sheet
Line 1: "Needs you: N decisions, about M minutes". Sections:
1. ⏰ Deadlines (assessments, verification links, recruiter deadlines), soonest first.
2. ✅ Decisions — one row each: `- [ ] disagree (default = suggested) | <company/role or question> | exact question | suggested answer | how many applications`.
3. ⚠ Answer check (lint findings).
4. Unknown status (UNKNOWN packets).
5. "Already decided by rules (no reply needed)" — listed once with the rule name.
Carry still-open rows from older PENDING files; do not repeat closed ones.

## b) `reports/SITTING-<date>.md` — things that need the user at the computer
Grouped by WHAT THE USER MUST DO, in this order:
① only press Submit / pass a CAPTCHA (form already filled) · ② pass a CAPTCHA, then the agent
fills · ③ answer a few questions, then the agent continues · ④ click an email link (verify account)
· ⑤ sign in to an existing account (password typed in chat) → agent fills · ⑥ create a new account
→ agent fills · ⑦ do not apply, just close. Within a group: by portal, best fit first (★).
Per row: company / role, link, portal, what to do, prepared answers (or packet path), resume file,
estimated minutes. Top line: total count + minutes + "say `resume <number>` or `sitting` when ready".

## c) Chrome cleanup
Close every job tab that does not need the user (this run's finished tabs, confirmation / blank
pages, postings already APPLIED / SKIPPED). Keep parked tabs. Never close the window, non-job tabs,
or tabs another session uses.

## d) The report message
Send it to the chat the user chose (`policy.report.destination`), or put it at the top of the
PENDING file. Readable on a phone. Structure:
```
[Application report <date>] Needs you: about <M> min
This run: submitted <n> (ATS <a>, LinkedIn <b>, Handshake <c>, other <d>) | skipped <s> | cut off <k> | unknown <u>
⏰ Deadlines: 1. <company> <item>: before <date time> (<link or "in your inbox">)
✅ Decide (default = suggested; reply only the numbers you disagree with): 1. <company/question> → suggested: <answer>
🖥️ Needs your hands (grouped by action; [open] = tab already open): ①…⑦ as in SITTING
🏫 On-campus (if enabled): new postings or "none this run"
🌏 Home-country track (if enabled, weekly): new postings or "none this week"
⚠ Other: lint issues, mis-sent applications, work-authorization reminders (e.g. internship_auth unknown)
↩️ To continue: answer, then say "resume <number>" or "resume all"
Files: PENDING-<date>, SITTING-<date>
```
Omit a section only when empty (write "none"). Number every item so the user can reply "2: answer X".

## e) Snapshot
If the workspace is a git repo: commit locally ("round <date> — <n> submitted"). Never push.
